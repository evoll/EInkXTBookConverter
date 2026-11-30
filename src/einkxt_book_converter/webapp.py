from __future__ import annotations

import json
import mimetypes
import os
import re
import tempfile
import unicodedata
from pathlib import Path, PureWindowsPath

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from .conversion.calibre import BackendUnavailable, find_ebook_convert
from .conversion.dispatcher import convert_file
from .conversion_options import ConversionOptions

_NATIVE_FORMATS = {
    "fb2": ("fb2", "FictionBook 2"),
    "epub3": ("epub", "EPUB 3"),
    "epub2": ("epub", "EPUB 2"),
    "kepub": ("kepub", "KEPUB"),
    "txt": ("txt", "Plain text"),
    "md": ("md", "Markdown"),
    "mobi": ("mobi", "MOBI6 (native)"),
    "azw3": ("azw3", "AZW3 (native KF8)"),
    "azw8": ("azw8", "AZW8 (native KF8)"),
    "pdf": ("pdf", "PDF (native reflow)"),
    "kfx": ("kfx", "KFX (native)"),
}
_CALIBRE_FORMATS = {
    "azw3_calibre": ("azw3", "AZW3 (Calibre)"),
    "azw_calibre": ("azw", "AZW (Calibre)"),
    "mobi_calibre": ("mobi", "MOBI (Calibre)"),
    "pdf_calibre": ("pdf", "PDF (Calibre)"),
    "kfx_calibre": ("kfx", "KFX (Calibre)"),
}
_INPUT_EXTENSIONS = {
    ".fb2", ".epub", ".kepub", ".azw3", ".azw8", ".azw", ".mobi", ".kfx",
    ".pdf", ".txt", ".md", ".markdown",
}


def _max_upload_bytes() -> int:
    try:
        value = int(os.environ.get("EINKXT_MAX_UPLOAD_MB", "128"))
    except ValueError:
        value = 128
    return max(1, min(value, 2048)) * 1024 * 1024


def _safe_filename(filename: str | None) -> str:
    raw = PureWindowsPath(filename or "book").name
    raw = Path(raw).name
    raw = unicodedata.normalize("NFC", raw).replace("\\", "_").replace("/", "_")
    raw = "".join("_" if ord(ch) < 32 or ord(ch) == 127 else ch for ch in raw)
    raw = raw.strip(" .")[:180]
    return raw or "book"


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


app = FastAPI(title="EInkXT Book Converter API", version="0.4.43")


@app.middleware("http")
async def enforce_upload_content_length(request: Request, call_next):
    if request.url.path == "/api/convert":
        length = request.headers.get("content-length")
        if length:
            try:
                if int(length) > _max_upload_bytes() + 2 * 1024 * 1024:
                    return JSONResponse(status_code=413, content={"detail": "Upload exceeds the configured size limit."})
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
    return await call_next(request)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


@app.get("/api/formats")
def formats():
    result = [{"id": key, "extension": ext, "label": label, "backend": "native"}
              for key, (ext, label) in _NATIVE_FORMATS.items()]
    if find_ebook_convert():
        result.extend({"id": key, "extension": ext, "label": label, "backend": "calibre"}
                      for key, (ext, label) in _CALIBRE_FORMATS.items())
    return {"formats": result, "max_upload_bytes": _max_upload_bytes()}


@app.post("/api/convert")
async def convert(
    file: UploadFile = File(...),
    output_format: str = Form(...),
    options: str = Form("{}"),
    backend: str = Form("auto"),
):
    source_name = _safe_filename(file.filename)
    source_ext = Path(source_name).suffix.lower()
    if source_ext not in _INPUT_EXTENSIONS:
        await file.close()
        raise HTTPException(status_code=415, detail=f"Unsupported input extension: {source_ext or '(none)'}")
    output_format = output_format.lower().strip()
    selected = _NATIVE_FORMATS.get(output_format) or _CALIBRE_FORMATS.get(output_format)
    if selected is None:
        await file.close()
        raise HTTPException(status_code=400, detail="Unsupported output format.")
    if backend not in {"native", "calibre", "auto"}:
        await file.close()
        raise HTTPException(status_code=400, detail="Invalid conversion backend.")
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
    output_name = f"{Path(source_name).stem or 'book'}.{extension}"
    destination = workdir / output_name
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
                stream.write(chunk)
        await file.close()
        if size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        try:
            convert_file(
                source_path,
                destination,
                clean=conversion_options.cleanup,
                backend=backend,
                options=conversion_options,
            )
        except (BackendUnavailable, OSError, RuntimeError, ValueError, NotImplementedError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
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
