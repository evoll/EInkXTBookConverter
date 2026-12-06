"""Optional image optimization for e-ink readers (Pillow required)."""
from __future__ import annotations
from io import BytesIO
from typing import Literal

Profile = Literal["generic", "x4", "xteink_x3", "x4_classic", "x4_pro", "crosspoint"]
PROFILES = {
    "generic": (1200, 1200),
    "x4": (800, 480),
    "xteink_x3": (792, 528),
}

def optimize_image(data: bytes, media_type: str, profile: Profile = "generic", *,
                  max_side: int | None = None, grayscale: bool = False,
                  atkinson_dither: bool = False, jpeg_quality: int = 84) -> tuple[bytes, str]:
    """Resize PNG/JPEG images within bounds; preserve their media type and alpha.

    `max_side` overrides the profile's largest dimension. Images are never stretched.
    """
    profile = {"x4_classic": "x4", "x4_pro": "x4", "crosspoint": "x4"}.get(profile, profile)
    mt = (media_type or "").lower().split(";", 1)[0].strip()
    if mt not in {"image/png", "image/jpeg"}:
        return data, media_type
    try:
        from PIL import Image, ImageOps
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
    if grayscale:
        image = ImageOps.grayscale(image)
        if atkinson_dither:
            image = _atkinson_dither(image)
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
    from PIL import Image

    gray = image.convert("L")
    width, height = gray.size
    values = [float(value) for value in gray.getdata()]
    for y in range(height):
        row = y * width
        for x in range(width):
            index = row + x
            old = max(0.0, min(255.0, values[index]))
            new = round(old / 17.0) * 17.0
            values[index] = new
            error = (old - new) / 8.0
            if error == 0:
                continue
            for nx, ny in ((x + 1, y), (x + 2, y), (x - 1, y + 1),
                           (x, y + 1), (x + 1, y + 1), (x, y + 2)):
                if 0 <= nx < width and ny < height:
                    values[ny * width + nx] += error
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
