from __future__ import annotations

import json
import hmac
import mimetypes
import os
import re
import tempfile
import threading
import zipfile
import unicodedata
from dataclasses import asdict
from io import BytesIO
from pathlib import Path, PureWindowsPath

from . import __version__

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from .engine.resource_audit import (
    audit_epub_file,
    apply_css_resource_repairs,
    apply_content_resource_repairs,
)
from .engine.navigation_audit import audit_navigation
from .engine.book_images import book_images
from .engine.chapter_split import preview_chapter_splits
from .engine.cleanup import clean_book
from .engine.eink_optimize import image_optimization_settings, optimize_image
from .engine.native import import_native_book
from .engine.preservation import apply_preservation_options
from .importers.fb2 import import_fb2
from .importers.fb2_archive import import_fb2_zip
from .importers.fb3 import import_fb3
from .importers.epub import import_epub, validate_epub_archive
from .importers.mobi import import_mobi
from .importers.kfx import import_kfx, import_azw8
from .importers.kf8 import import_kf8
from .importers.pdf import import_pdf
from .importers.text import import_txt, import_markdown, import_html
from .importers.office import import_docx, import_odt, import_rtf
from .exporters.epub import export_epub

from .conversion.calibre import find_ebook_convert
from .conversion.dispatcher import convert_file
from .conversion_options import ConversionOptions

_NATIVE_FORMATS = {
    "fb2": ("fb2", "FictionBook 2"),
    "fb2zip": ("fb2.zip", "FictionBook 2 ZIP"),
    "fb3": ("fb3", "FictionBook 3"),
    "fb3zip": ("fb3.zip", "FictionBook 3 ZIP"),
    "epub3": ("epub", "EPUB 3"),
    "epub2": ("epub", "EPUB 2"),
    "kepub": ("kepub", "KEPUB"),
    "txt": ("txt", "Plain text"),
    "md": ("md", "Markdown"),
    "mobi": ("mobi", "MOBI6 (native)"),
    "azw": ("azw", "AZW (native MOBI6-compatible)"),
    "azw3": ("azw3", "AZW3 (native KF8)"),
    "azw8": ("azw8", "AZW8 (native KF8)"),
    "pdf": ("pdf", "PDF (native reflow)"),
    "rtf": ("rtf", "Rich Text Format (native)"),
    "odt": ("odt", "OpenDocument Text (native)"),
    "docx": ("docx", "Microsoft Word DOCX (native)"),
}
_INPUT_EXTENSIONS = {
    ".fb2", ".fb3", ".epub", ".epub2", ".epub3", ".kepub", ".azw3", ".azw8", ".azw", ".mobi",
    ".pdf", ".txt", ".md", ".markdown", ".html", ".htm", ".xhtml", ".docx", ".odt", ".rtf",
}


def _kfx_enabled() -> bool:
    return os.environ.get("EINKXT_ENABLE_KFX", "").strip().lower() in {"1", "true", "yes", "on"}


def _max_upload_bytes() -> int:
    try:
        value = int(os.environ.get("EINKXT_MAX_UPLOAD_MB", "128"))
    except ValueError:
        value = 128
    return max(1, min(value, 2048)) * 1024 * 1024


def _conversion_slots() -> threading.BoundedSemaphore:
    try:
        limit = int(os.environ.get("EINKXT_CONCURRENT_CONVERSIONS", "2"))
    except ValueError:
        limit = 2
    return threading.BoundedSemaphore(max(1, min(limit, 8)))


_CONVERSION_SLOTS = _conversion_slots()



async def _run_book_task(function, *args, **kwargs):
    """Run expensive book work off the event loop under the shared capacity limit."""
    if not _CONVERSION_SLOTS.acquire(blocking=False):
        raise HTTPException(status_code=503, detail="Conversion capacity is busy. Retry later.",
                            headers={"Retry-After": "5"})
    try:
        return await run_in_threadpool(function, *args, **kwargs)
    finally:
        _CONVERSION_SLOTS.release()


def _safe_filename(filename: str | None) -> str:
    raw = PureWindowsPath(filename or "book").name
    raw = Path(raw).name
    raw = unicodedata.normalize("NFC", raw).replace("\\", "_").replace("/", "_")
    raw = "".join("_" if ord(ch) < 32 or ord(ch) == 127 else ch for ch in raw)
    raw = raw.strip(" .") or "book"
    # Filesystems limit names in bytes. Preserve compound ebook extensions
    # when shortening long Unicode titles so format detection still works.
    limit = 180
    if len(raw.encode("utf-8")) <= limit:
        return raw
    compound = next((suffix for suffix in (".fb2.zip", ".fb3.zip", ".kepub.epub")
                     if raw.lower().endswith(suffix)), "")
    suffix = raw[-len(compound):] if compound else Path(raw).suffix
    if len(suffix.encode("utf-8")) > 32:
        suffix = ""
    stem = raw[:-len(suffix)] if suffix else raw
    budget = limit - len(suffix.encode("utf-8"))
    stem = stem.encode("utf-8")[:budget].decode("utf-8", errors="ignore").rstrip(" .")
    return (stem or "book") + suffix


def _public_exception_detail(error: Exception, *private_paths: str | Path) -> str:
    """Keep temporary server paths and OS filenames out of API error responses."""
    if isinstance(error, OSError):
        return "File access failed. Check the source file and server storage permissions."
    detail = str(error)
    for path in sorted((str(path) for path in private_paths if path), key=len, reverse=True):
        detail = detail.replace(path, "temporary file")
    return detail


def _web_directory() -> Path:
    configured = os.environ.get("EINKXT_WEB_DIR")
    if configured:
        path = Path(configured)
        if path.is_dir():
            return path
    repository_web = Path(__file__).resolve().parents[2] / "web"
    if repository_web.is_dir():
        return repository_web
    installed_web = Path(os.sys.prefix) / "share" / "einkxt-book-converter" / "web"
    if installed_web.is_dir():
        return installed_web
    raise RuntimeError("EInkXT web assets are not installed. Set EINKXT_WEB_DIR to the web/ directory.")


app = FastAPI(title="EInkXT Book Converter API", version=__version__)

_MULTIPART_OVERHEAD = 2 * 1024 * 1024


def _is_upload_path(path: str) -> bool:
    return path in {"/api/convert", "/api/chapter-split/preview", "/api/book-images",
                    "/api/book-metadata"} or path.startswith("/api/epub/")


class UploadStreamLimit:
    """Bound multipart data as it arrives, including requests without Content-Length."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not _is_upload_path(scope["path"]):
            return await self.app(scope, receive, send)
        limit = _max_upload_bytes() + _MULTIPART_OVERHEAD
        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(status_code=413, detail="Upload exceeds the configured size limit.")
            return message

        await self.app(scope, limited_receive, send)


app.add_middleware(UploadStreamLimit)

# Browser requests are same-origin: the UI and native API are served by this app.

@app.middleware("http")
async def enforce_upload_content_length(request: Request, call_next):
    # Optional authentication for self-hosted deployments. Keep the key out of URLs and logs.
    key = os.environ.get("EINKXT_API_KEY", "").strip()
    if key and request.url.path.startswith("/api/"):
        supplied = request.headers.get("x-api-key", "")
        if not hmac.compare_digest(supplied.encode("utf-8"), key.encode("utf-8")):
            return JSONResponse(status_code=401, content={"detail": "A valid API key is required."})
    if _is_upload_path(request.url.path):
        length = request.headers.get("content-length")
        if length:
            try:
                if int(length) < 0:
                    return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
                if int(length) > _max_upload_bytes() + _MULTIPART_OVERHEAD:
                    return JSONResponse(status_code=413, content={"detail": "Upload exceeds the configured size limit."})
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
    return await call_next(request)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version,
            "features": {"kfx": _kfx_enabled(), "book_images": True, "book_metadata": True}}


@app.get("/api/formats")
def formats():
    result = [{"id": key, "extension": ext, "label": label, "backend": "native"}
              for key, (ext, label) in _NATIVE_FORMATS.items()]
    input_extensions = set(_INPUT_EXTENSIONS) | {".fb2.zip", ".fb3.zip", ".fbz", ".kepub.epub"}
    if _kfx_enabled():
        result.append({"id": "kfx", "extension": "kfx", "label": "KFX (native)", "backend": "native"})
        input_extensions.add(".kfx")
    available_backends = ["native"]
    if find_ebook_convert():
        available_backends.extend(["calibre", "auto"])
    return {
        "formats": result,
        "input_extensions": sorted(input_extensions),
        "available_backends": available_backends,
        "max_upload_bytes": _max_upload_bytes(),
    }


def _epub_upload_name(file: UploadFile) -> str:
    name = _safe_filename(file.filename)
    lower = name.lower()
    if not (lower.endswith(".epub") or lower.endswith(".kepub")):
        raise HTTPException(status_code=415, detail="EPUB files only are accepted by this endpoint.")
    return name


async def _save_epub_upload(file: UploadFile, workdir: Path) -> Path:
    name = _epub_upload_name(file)
    return await _save_upload(file, workdir / name, empty_message="Uploaded EPUB is empty.")


async def _save_upload(file: UploadFile, target: Path, *, empty_message: str = "Uploaded book is empty.") -> Path:
    size = 0
    limit = _max_upload_bytes()
    try:
        with target.open("wb") as stream:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > limit:
                    raise HTTPException(status_code=413, detail="Upload exceeds the configured size limit.")
                await run_in_threadpool(stream.write, chunk)
    finally:
        await file.close()
    if size == 0:
        raise HTTPException(status_code=400, detail=empty_message)
    return target


async def _preview_request(file: UploadFile, options: str) -> tuple[str, ConversionOptions]:
    name = _safe_filename(file.filename)
    suffix = Path(name).suffix.lower()
    if (suffix not in _INPUT_EXTENSIONS and not name.lower().endswith((".fb2.zip", ".fb3.zip", ".fbz"))
            and not (suffix == ".kfx" and _kfx_enabled())):
        await file.close()
        raise HTTPException(status_code=415, detail="Unsupported preview input.")
    try:
        settings = json.loads(options)
        if not isinstance(settings, dict):
            raise ValueError("Options must be a JSON object.")
        return name, ConversionOptions.from_dict(settings)
    except (TypeError, ValueError) as error:
        await file.close()
        raise HTTPException(status_code=400, detail=f"Invalid conversion options: {error}") from error


@app.post("/api/book-metadata")
async def inspect_metadata_upload(file: UploadFile = File(...), options: str = Form("{}")):
    """Read normalized source metadata for a single uploaded book."""
    name, selected = await _preview_request(file, options)
    with tempfile.TemporaryDirectory(prefix="einkxt-metadata-", dir=_temporary_root()) as directory:
        source = await _save_upload(file, Path(directory) / name)
        try:
            book = await _run_book_task(import_native_book, source, selected)
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as error:
            raise HTTPException(
                status_code=422,
                detail=f"Metadata inspection failed: {_public_exception_detail(error, directory, source)}",
            ) from error
        return {"file": source.name, "metadata": asdict(book.metadata)}


def _render_book_image_preview(
    source: Path, options: ConversionOptions, index: int | None, processed: bool,
) -> Response:
    from PIL import Image

    assets = book_images(import_native_book(source, options))
    raster_mime_types = {"image/png", "image/jpeg"}
    if index is None:
        images = [
            {"index": position, "path": asset.path, "media_type": asset.media_type,
             "size_bytes": len(asset.data), "cover": asset.cover,
             "previewable": asset.media_type.lower().split(";", 1)[0].strip() in raster_mime_types}
            for position, asset in enumerate(assets)
        ]
        return JSONResponse({"file": source.name, "images": images})
    if not 0 <= index < len(assets):
        raise HTTPException(status_code=404, detail="Image index is out of range.")
    asset = assets[index]
    media = asset.media_type.lower().split(";", 1)[0].strip()
    if media not in raster_mime_types:
        raise HTTPException(status_code=415, detail="Only PNG and JPEG support image preview.")
    data = asset.data
    excluded = set(options.image_optimization_exclusions)
    excluded_key = asset.path or "@cover"
    scope_enabled = options.optimize_cover_images if asset.cover else options.optimize_interior_images
    if processed and options.optimize_images and scope_enabled and excluded_key not in excluded:
        data, media = optimize_image(data, media, **image_optimization_settings(options))
    try:
        with Image.open(BytesIO(data), formats=["PNG" if media == "image/png" else "JPEG"]) as image:
            width, height = image.size
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"Unable to read image: {error}") from error
    return Response(
        data, media_type=media,
        headers={"X-Image-Width": str(width), "X-Image-Height": str(height),
                 "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )


@app.post("/api/book-images")
async def inspect_images_upload(
    file: UploadFile = File(...),
    options: str = Form("{}"),
    index: int | None = Form(None),
    processed: bool = Form(False),
):
    """Inspect an uploaded book's images or render one native raster preview."""
    name, selected = await _preview_request(file, options)
    with tempfile.TemporaryDirectory(prefix="einkxt-images-", dir=_temporary_root()) as directory:
        source = await _save_upload(file, Path(directory) / name)
        try:
            return await _run_book_task(_render_book_image_preview, source, selected, index, processed)
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as error:
            raise HTTPException(
                status_code=422,
                detail=f"Image preview failed: {_public_exception_detail(error, directory, source)}",
            ) from error


def _navigation_audit_payload(book) -> dict:
    navigation = audit_navigation(book)
    return {
        "ids": sorted(navigation.ids),
        "duplicate_ids": sorted(navigation.duplicate_ids),
        "duplicate_id_locations": navigation.duplicate_id_locations,
        "internal_links": navigation.internal_links,
        "footnotes": navigation.footnotes,
        "backlinks": navigation.backlinks,
        "note_backlinks": navigation.note_backlinks,
        "orphan_footnotes": sorted(navigation.orphan_footnotes),
        "missing_backlinks": sorted(navigation.missing_backlinks),
        "broken_backlinks": [
            {"note": note, "target": target}
            for note, target in sorted(navigation.broken_backlinks)
        ],
        "missing_fragments": sorted(navigation.missing_fragments),
        "repair_suggestions": [
            {"missing_fragment": item.missing_fragment,
             "candidates": list(item.candidates), "reason": item.reason}
            for item in navigation.repair_suggestions
        ],
        "issues": [
            {"kind": issue.kind, "location": issue.location, "target": issue.target,
             "message": issue.message, "severity": issue.severity}
            for issue in navigation.issues
        ],
        "healthy": not navigation.issues,
    }


def _audit_payload(book, report, suggestions) -> dict:
    unique = [item for item in suggestions if item.replacement]
    ambiguous = [item for item in suggestions if item.candidates and not item.replacement]
    unmatched = [item for item in suggestions if not item.candidates]
    navigation = _navigation_audit_payload(book) if book is not None else None
    return {
        "navigation": navigation,
        "checked": report.checked,
        "content_checked": report.content_checked,
        "css_checked": report.css_checked,
        "missing": report.missing,
        "missing_content": report.missing_content_references,
        "missing_css": report.missing_css_references,
        "missing_manifest": report.missing_manifest_resources,
        "unique_repairs": [
            {"source": item.source, "target": item.target, "replacement": item.replacement,
             "body_index": item.body_index, "attribute": item.attribute,
             "kind": "css" if item.body_index is None else "content", "reason": item.reason}
            for item in unique
        ],
        "ambiguous_repairs": [
            {"source": item.source, "target": item.target, "candidates": list(item.candidates),
             "body_index": item.body_index, "attribute": item.attribute,
             "kind": "css" if item.body_index is None else "content"}
            for item in ambiguous
        ],
        "unmatched": [
            {"source": item.source, "target": item.target, "reason": item.reason}
            for item in unmatched
        ],
        "repairable": bool(unique or ambiguous),
        "healthy": not report.missing and not report.missing_manifest_resources,
    }


def _temporary_root() -> str | None:
    root = os.environ.get("EINKXT_TEMP_DIR")
    if root:
        Path(root).mkdir(parents=True, exist_ok=True)
    return root or None


def _audit_epub_response(source: Path, temporary):
    try:
        book, report, suggestions = audit_epub_file(source)
        return JSONResponse(_audit_payload(book, report, suggestions))
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"EPUB audit failed: {_public_exception_detail(exc, temporary.name, source)}",
        ) from exc


@app.post("/api/epub/audit")
async def audit_epub_upload(file: UploadFile = File(...)):
    """Validate EPUB structure and report broken package resources on the server."""
    temporary = tempfile.TemporaryDirectory(prefix="einkxt-epub-audit-", dir=_temporary_root())
    try:
        source = await _save_epub_upload(file, Path(temporary.name))
        return await _run_book_task(_audit_epub_response, source, temporary)
    finally:
        temporary.cleanup()


def _repair_epub(source: Path, workdir: Path, approvals: str, temporary):
    try:
        book, report, suggestions = audit_epub_file(source)
        try:
            requested_approvals = json.loads(approvals)
        except (TypeError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400, detail="Invalid EPUB repair approvals JSON.") from exc
        if not isinstance(requested_approvals, list):
            raise HTTPException(status_code=400, detail="EPUB repair approvals must be a JSON array.")
        css_approved = {}
        content_approved = {}
        ambiguous = {
            (item.source, item.target, item.body_index, item.attribute): item
            for item in suggestions if item.candidates and not item.replacement
        }
        for item in suggestions:
            if item.replacement:
                if item.body_index is None:
                    css_approved[(item.source, item.target)] = item.replacement
                elif item.attribute is not None:
                    content_approved[(item.body_index, item.attribute, item.target)] = item.replacement
        for approval in requested_approvals:
            if not isinstance(approval, dict):
                raise HTTPException(status_code=400, detail="Each EPUB repair approval must be an object.")
            approval_source, target, candidate = (approval.get(key) for key in ("source", "target", "candidate"))
            body_index, attribute = approval.get("body_index"), approval.get("attribute")
            if not all(isinstance(value, str) and value for value in (approval_source, target, candidate)):
                raise HTTPException(status_code=400, detail="EPUB repair approval is missing source, target or candidate.")
            if ((body_index is not None and (type(body_index) is not int or body_index < 0))
                    or (attribute is not None and not isinstance(attribute, str))):
                raise HTTPException(status_code=400, detail="Invalid EPUB repair approval location.")
            suggestion = ambiguous.get((approval_source, target, body_index, attribute))
            if suggestion is None or candidate not in suggestion.candidates:
                raise HTTPException(status_code=409, detail="EPUB repair approval is stale or not an audited candidate.")
            if body_index is None:
                css_approved[(approval_source, target)] = candidate
            else:
                content_approved[(body_index, attribute, target)] = candidate
        applied_css = apply_css_resource_repairs(book, css_approved)
        applied_content = apply_content_resource_repairs(book, content_approved)
        applied = applied_css + applied_content
        if not applied:
            raise HTTPException(status_code=409, detail="No unique, applicable EPUB resource repairs were found.")
        output = workdir / f"{source.stem}_repaired.epub"
        export_epub(book, output, version="3.0")
        # Re-import the exact emitted package and verify ZIP CRCs plus EPUB resource findings.
        with zipfile.ZipFile(output) as archive:
            bad_member = archive.testzip()
            names = archive.namelist()
            if bad_member:
                raise RuntimeError(f"ZIP checksum failure in {bad_member}")
            if not names or names[0] != "mimetype" or archive.getinfo("mimetype").compress_type != zipfile.ZIP_STORED:
                raise RuntimeError("EPUB mimetype must be the first uncompressed ZIP member.")
            if archive.read("mimetype") != b"application/epub+zip":
                raise RuntimeError("Invalid EPUB mimetype.")
        _verified_book, verified_report, _verified_suggestions = audit_epub_file(output)
        if verified_report.missing_manifest_resources:
            raise RuntimeError("Repaired EPUB still has missing manifest resources.")
        response_name = output.name
        return FileResponse(
            output,
            filename=response_name,
            media_type="application/epub+zip",
            background=BackgroundTask(temporary.cleanup),
            headers={"X-EInkXT-Repairs-Applied": str(applied),
                     "X-EInkXT-Remaining-Resource-Issues": str(len(verified_report.missing))},
        )
    except HTTPException:
        raise
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, KeyError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"EPUB repair failed: {_public_exception_detail(exc, temporary.name)}",
        ) from exc


@app.post("/api/epub/repair")
async def repair_epub_upload(
    file: UploadFile = File(...),
    approvals: str = Form("[]"),
):
    """Apply deterministic repairs and only explicitly approved ambiguous matches."""
    temporary = tempfile.TemporaryDirectory(prefix="einkxt-epub-repair-", dir=_temporary_root())
    workdir = Path(temporary.name)
    try:
        source = await _save_epub_upload(file, workdir)
        return await _run_book_task(_repair_epub, source, workdir, approvals, temporary)
    except Exception:
        temporary.cleanup()
        raise


def _verify_epub(source: Path, temporary):
    try:
        with zipfile.ZipFile(source) as archive:
            validate_epub_archive(archive)
            bad_member = archive.testzip()
            if bad_member:
                raise HTTPException(status_code=422, detail=f"ZIP checksum failure in {bad_member}")
            if not archive.namelist() or archive.namelist()[0] != "mimetype":
                raise HTTPException(status_code=422, detail="EPUB mimetype is not the first ZIP member.")
            if archive.getinfo("mimetype").compress_type != zipfile.ZIP_STORED or archive.read("mimetype") != b"application/epub+zip":
                raise HTTPException(status_code=422, detail="Invalid EPUB mimetype member.")
        book, report, suggestions = audit_epub_file(source)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"EPUB verification failed: {_public_exception_detail(exc, temporary.name, source)}",
        ) from exc
    payload = _audit_payload(book, report, suggestions)
    payload["zip_crc_verified"] = True
    return JSONResponse(payload)


@app.post("/api/epub/verify")
async def verify_epub_upload(file: UploadFile = File(...)):
    """Re-validate a repaired EPUB server-side, including ZIP checksums."""
    temporary = tempfile.TemporaryDirectory(prefix="einkxt-epub-verify-", dir=_temporary_root())
    try:
        source = await _save_epub_upload(file, Path(temporary.name))
        return await _run_book_task(_verify_epub, source, temporary)
    finally:
        temporary.cleanup()


def _import_book_for_preview(source: Path, options: ConversionOptions):
    name = source.name.lower()
    suffix = source.suffix.lower()
    if name.endswith((".fb2.zip", ".fbz")):
        book = import_fb2_zip(source)
    elif name.endswith(".fb3.zip") or suffix == ".fb3":
        book = import_fb3(source)
    elif suffix == ".fb2":
        book = import_fb2(source)
    elif suffix == ".pdf":
        book = import_pdf(source)
    elif suffix in {".html", ".htm", ".xhtml"}:
        book = import_html(source)
        for body in book.bodies:
            while len(body.children) == 1 and body.children[0].tag.rsplit("}", 1)[-1].lower() in {"html", "body"}:
                wrapper = body.children[0]
                if wrapper.tag.rsplit("}", 1)[-1].lower() == "html":
                    html_body = next((node for node in wrapper.children
                                      if node.tag.rsplit("}", 1)[-1].lower() == "body"), None)
                    body.children = list(html_body.children) if html_body is not None else [
                        node for node in wrapper.children
                        if node.tag.rsplit("}", 1)[-1].lower() != "head"
                    ]
                else:
                    body.children = list(wrapper.children)
    elif suffix == ".docx":
        book = import_docx(source)
    elif suffix == ".odt":
        book = import_odt(source)
    elif suffix == ".rtf":
        book = import_rtf(source)
    elif suffix == ".txt":
        book = import_txt(source, encoding=options.txt_encoding,
                          line_mode=options.txt_line_mode,
                          paragraph_detection=options.paragraph_detection)
    elif suffix in {".md", ".markdown"}:
        book = import_markdown(source, encoding=options.txt_encoding)
    elif suffix in {".mobi", ".azw"}:
        book = import_mobi(source)
    elif suffix == ".kfx" and _kfx_enabled():
        book = import_kfx(source)
    elif suffix == ".azw3":
        book = import_kf8(source)
    elif suffix == ".azw8":
        book = import_azw8(source)
    elif suffix in {".epub", ".epub2", ".epub3", ".kepub"} or name.endswith(".kepub.epub"):
        book = import_epub(source)
    else:
        raise HTTPException(status_code=415, detail=f"Unsupported preview input: {suffix or '(none)'}")
    apply_preservation_options(book, options)
    if options.cleanup:
        report = clean_book(book)
        book.diagnostics.extend(report.changes)
        book.diagnostics.extend(report.warnings)
    return book


def _chapter_preview(source: Path, name: str, options: str, temporary):
    try:
        option_data = json.loads(options)
        if not isinstance(option_data, dict):
            raise ValueError("Conversion options must be a JSON object.")
        selected_options = ConversionOptions.from_dict(option_data)
        book = _import_book_for_preview(source, selected_options)
        plan = preview_chapter_splits(book, target_kb=selected_options.split_target_kb)
    except HTTPException:
        raise
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Chapter preview failed: {_public_exception_detail(exc, temporary.name, source)}",
        ) from exc

    def node_text(node):
        return (node.text or "") + "".join(node_text(child) + (child.tail or "") for child in node.children)

    entries = []
    for item in plan:
        body = book.bodies[item.source_body_index] if item.source_body_index < len(book.bodies) else None
        nodes = body.children[item.first_node_index:item.last_node_index + 1] if body else []
        text_content = " ".join(node_text(node) for node in nodes)
        words = len(re.findall(r"\w+", text_content))
        entries.append({
            "source_body_index": item.source_body_index,
            "first_node_index": item.first_node_index,
            "last_node_index": item.last_node_index,
            "title": item.title,
            "estimated_text_bytes": item.estimated_text_bytes,
            "estimated_kb": round(item.estimated_text_bytes / 1024, 1),
            "words": words,
            "exceeds_target": item.exceeds_target,
        })
    return JSONResponse({
        "file": name,
        "chapter_count": len(entries),
        "target_kb": selected_options.split_target_kb,
        "proposed_splits": entries,
        "long_sections": [item for item in entries if item["exceeds_target"]]
            if selected_options.suggest_chapter_splits else [],
    })


@app.post("/api/chapter-split/preview")
async def preview_chapter_split_upload(
    file: UploadFile = File(...),
    options: str = Form("{}"),
):
    """Return a read-only chapter split preview using existing heading boundaries."""
    temporary = tempfile.TemporaryDirectory(prefix="einkxt-chapter-preview-", dir=_temporary_root())
    try:
        name = _safe_filename(file.filename)
        source = Path(temporary.name) / name
        size = 0
        try:
            with source.open("wb") as stream:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > _max_upload_bytes():
                        raise HTTPException(status_code=413, detail="Upload exceeds the configured size limit.")
                    await run_in_threadpool(stream.write, chunk)
        finally:
            await file.close()
        if size == 0:
            raise HTTPException(status_code=400, detail="Uploaded book is empty.")
        return await _run_book_task(_chapter_preview, source, name, options, temporary)
    finally:
        temporary.cleanup()


@app.post("/api/convert")
async def convert(
    file: UploadFile = File(...),
    output_format: str = Form(...),
    options: str = Form("{}"),
    backend: str = Form("native"),
):
    source_name = _safe_filename(file.filename)
    source_ext = Path(source_name).suffix.lower()
    if source_ext not in _INPUT_EXTENSIONS and not (_kfx_enabled() and source_ext == ".kfx") and not source_name.lower().endswith((".fb2.zip", ".fb3.zip", ".fbz")):
        await file.close()
        raise HTTPException(status_code=415, detail=f"Unsupported input extension: {source_ext or '(none)'}")
    output_format = output_format.lower().strip()
    selected = (("kfx", "KFX (native)") if _kfx_enabled() else None) if output_format == "kfx" else _NATIVE_FORMATS.get(output_format)
    if selected is None:
        await file.close()
        raise HTTPException(status_code=400, detail="Unsupported output format.")
    if backend not in {"native", "calibre", "auto"}:
        await file.close()
        raise HTTPException(status_code=400, detail="Unsupported conversion backend.")
    if backend in {"calibre", "auto"} and not find_ebook_convert():
        await file.close()
        raise HTTPException(status_code=503, detail="Calibre is not installed on this conversion server.")
    if (source_ext == ".kfx" or output_format == "kfx") and backend != "native":
        await file.close()
        raise HTTPException(status_code=400, detail="KFX conversion requires the native backend.")
    try:
        option_data = json.loads(options)
        if not isinstance(option_data, dict):
            raise ValueError("Options must be a JSON object.")
        conversion_options = ConversionOptions.from_dict(option_data)
        conversion_options.backend = backend
        if output_format in {"epub2", "epub3"}:
            conversion_options.output_version = output_format
        conversion_options.validate()
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        await file.close()
        raise HTTPException(status_code=400, detail=f"Invalid conversion options: {exc}") from exc

    temp_root = os.environ.get("EINKXT_TEMP_DIR")
    if temp_root:
        Path(temp_root).mkdir(parents=True, exist_ok=True)
    temporary = tempfile.TemporaryDirectory(prefix="einkxt-convert-", dir=temp_root or None)
    workdir = Path(temporary.name)
    source_path = workdir / source_name
    extension, _label = selected
    output_base = re.sub(r"\.(?:fb2|fb3)\.zip$|\.fbz$", "", source_name, flags=re.IGNORECASE)
    output_base = Path(output_base).stem or "book"
    output_name = f"{output_base}.{extension}"
    destination = workdir / "output" / output_name
    size = 0
    limit = _max_upload_bytes()
    try:
        with source_path.open("wb") as stream:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise HTTPException(status_code=413, detail="Upload exceeds the configured size limit.")
                await run_in_threadpool(stream.write, chunk)
        await file.close()
        if size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        try:
            destination.parent.mkdir()
            if not _CONVERSION_SLOTS.acquire(blocking=False):
                raise HTTPException(status_code=503, detail="Conversion capacity is busy. Retry later.",
                                    headers={"Retry-After": "5"})
            try:
                await run_in_threadpool(
                    convert_file, source_path, destination,
                    clean=conversion_options.cleanup, backend=backend, options=conversion_options,
                )
            finally:
                _CONVERSION_SLOTS.release()
        except (OSError, RuntimeError, ValueError, NotImplementedError) as exc:
            raise HTTPException(
                status_code=422,
                detail=_public_exception_detail(exc, temporary.name, source_path, destination),
            ) from exc
        if not destination.is_file() or destination.stat().st_size == 0:
            raise HTTPException(status_code=500, detail="Converter produced no output.")
        media_type = mimetypes.guess_type(output_name)[0] or "application/octet-stream"
        return FileResponse(
            destination,
            filename=output_name,
            media_type=media_type,
            background=BackgroundTask(temporary.cleanup),
        )
    except Exception:
        await file.close()
        temporary.cleanup()
        raise


def run() -> int:
    import uvicorn

    host = os.environ.get("EINKXT_HOST", "127.0.0.1")
    port = int(os.environ.get("EINKXT_PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
    return 0


app.mount("/", StaticFiles(directory=str(_web_directory()), html=True), name="web")
