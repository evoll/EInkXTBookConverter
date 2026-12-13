"""Optional image optimization for e-ink readers (Pillow required)."""
from __future__ import annotations
from io import BytesIO
from typing import Literal
from math import isfinite

Profile = Literal["generic", "x4", "xteink_x3", "x4_classic", "x4_pro", "crosspoint"]
PROFILES = {
    "generic": (1200, 1200),
    "x4": (800, 480),
    "xteink_x3": (792, 528),
}

def optimize_image(data: bytes, media_type: str, profile: Profile = "generic", *,
                  max_side: int | None = None, grayscale: bool = False,
                  atkinson_dither: bool = False, jpeg_quality: int = 84,
                  brightness: float = 1.0, contrast: float = 1.0,
                  whiten_background: int = 0, gray_levels: int | None = None,
                  dither: str | None = None) -> tuple[bytes, str]:
    """Resize PNG/JPEG images within bounds; preserve their media type and alpha.

    `max_side` overrides the profile's largest dimension. Images are never stretched.
    """
    profile = {"x4_classic": "x4", "x4_pro": "x4", "crosspoint": "x4"}.get(profile, profile)
    mt = (media_type or "").lower().split(";", 1)[0].strip()
    if mt not in {"image/png", "image/jpeg"}:
        return data, media_type
    try:
        from PIL import Image, ImageOps, ImageEnhance
    except ImportError as exc:
        raise RuntimeError("Image optimization requires Pillow: pip install Pillow") from exc
    try:
        image = Image.open(BytesIO(data))
        image.load()
    except Exception as exc:
        raise ValueError(f"Unsupported or damaged image: {exc}") from exc
    bound = max_side or max(PROFILES.get(profile, PROFILES["generic"]))
    if bound <= 0:
        raise ValueError("max_side must be positive")
    image.thumbnail((bound, bound), Image.Resampling.LANCZOS)
    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    alpha = image.convert("RGBA").getchannel("A") if has_alpha else None
    if not all(isfinite(v) and 0 <= v <= 4 for v in (brightness, contrast)):
        raise ValueError("Brightness and contrast must be between 0 and 4")
    if not isinstance(whiten_background, int) or not 0 <= whiten_background <= 100:
        raise ValueError("Background whitening must be between 0 and 100")
    if gray_levels not in (None, 2, 4, 16, 256):
        raise ValueError("Unsupported grayscale level count")
    if dither not in (None, "none", "atkinson", "floyd-steinberg"):
        raise ValueError("Unsupported dithering algorithm")
    if brightness != 1 or contrast != 1 or whiten_background or grayscale:
        image = image.convert("RGB")
        image = ImageEnhance.Brightness(image).enhance(brightness)
        image = ImageEnhance.Contrast(image).enhance(contrast)
        if whiten_background:
            threshold = 255 - round(127 * whiten_background / 100)
            image = image.point([255 if v >= threshold else v for v in range(256)] * 3)
        if grayscale:
            image = ImageOps.grayscale(image)
            algorithm = dither or ("atkinson" if atkinson_dither else "none")
            levels = gray_levels or (16 if algorithm != "none" else 256)
            if levels != 256:
                image = _quantize_gray(image, levels, algorithm)
        if alpha is not None:
            image.putalpha(alpha)
    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    output = BytesIO()
    if has_alpha or mt == "image/png":
        image.convert("RGBA" if has_alpha else "RGB").save(output, format="PNG", optimize=True)
        return output.getvalue(), "image/png"
    image.convert("RGB").save(output, format="JPEG", quality=max(1, min(100, int(jpeg_quality))), optimize=True, progressive=False)
    return output.getvalue(), "image/jpeg"


def _atkinson_dither(image):
    """Quantize grayscale pixels to 16 levels using the Atkinson error kernel."""
    return _quantize_gray(image, 16, "atkinson")


def _quantize_gray(image, levels, algorithm):
    from PIL import Image

    gray = image.convert("L")
    width, height = gray.size
    step = 255 / (levels - 1)
    if algorithm == "none":
        return gray.point([round(round(v / step) * step) for v in range(256)])
    from array import array
    values = array("f", gray.getdata())
    for y in range(height):
        row = y * width
        for x in range(width):
            index = row + x
            old = max(0.0, min(255.0, values[index]))
            new = round(old / step) * step
            values[index] = new
            error = old - new
            if error == 0:
                continue
            kernel = ((1, 0, 7/16), (-1, 1, 3/16), (0, 1, 5/16), (1, 1, 1/16)) if algorithm == "floyd-steinberg" else ((1, 0, 1/8), (2, 0, 1/8), (-1, 1, 1/8), (0, 1, 1/8), (1, 1, 1/8), (0, 2, 1/8))
            for dx, dy, weight in kernel:
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and ny < height:
                    values[ny * width + nx] += error * weight
    result = Image.new("L", (width, height))
    result.putdata([max(0, min(255, round(value))) for value in values])
    return result


def optimize_document_images(document, profile: Profile = "generic", **options) -> int:
    """Optimize embedded raster resources and cover in-place; return changed count."""
    changed = 0
    cover_resource_key = next(
        (key for key, (_, payload) in document.resources.items()
         if document.cover_bytes is not None and payload is document.cover_bytes),
        None,
    )
    for key, (media_type, payload) in list(document.resources.items()):
        result, result_type = optimize_image(payload, media_type, profile, **options)
        if result != payload or result_type != media_type:
            document.resources[key] = (result_type, result)
            changed += 1
    if cover_resource_key is not None:
        document.cover_media_type, document.cover_bytes = document.resources[cover_resource_key]
    elif document.cover_bytes and document.cover_media_type:
        result, result_type = optimize_image(document.cover_bytes, document.cover_media_type, profile, **options)
        if result != document.cover_bytes or result_type != document.cover_media_type:
            document.cover_bytes, document.cover_media_type = result, result_type
            changed += 1
    return changed
