"""Raster image optimization for e-ink readers."""
from __future__ import annotations
from io import BytesIO
from typing import Literal
from math import isfinite

Profile = Literal["generic", "x4", "xteink_x3", "metalio_eink4", "metalio_eink4_plus", "kobo_clara_bw", "pocketbook_era", "kindle_paperwhite", "x4_classic", "x4_pro", "crosspoint"]
PROFILES = {
    "generic": (1200, 1200),
    "x4": (800, 480),
    "xteink_x3": (792, 528),
    "metalio_eink4": (800, 480),
    "metalio_eink4_plus": (684, 1216),
    "kobo_clara_bw": (1072, 1448),
    "pocketbook_era": (1264, 1680),
    "kindle_paperwhite": (1236, 1648),
}


def image_optimization_settings(options) -> dict:
    """Translate conversion options for export and preview, preserving panel bounds."""
    selected_profile = options.image_profile
    profile = selected_profile if selected_profile != "custom" else "generic"
    max_side = options.image_max_side
    profile_bounds = PROFILES.get(profile)
    if (
        selected_profile != "custom"
        and profile_bounds is not None
        and max_side == max(profile_bounds)
    ):
        # The matching side value is the preset default; let optimize_image use
        # the full panel bounds. A changed value remains a square override.
        max_side = None
    return {
        "profile": profile,
        "max_side": max_side,
        "grayscale": options.image_grayscale,
        "atkinson_dither": options.atkinson_dither,
        "jpeg_quality": options.jpeg_quality,
        "brightness": getattr(options, "image_brightness", 1.0),
        "contrast": getattr(options, "image_contrast", 1.0),
        "whiten_background": getattr(options, "image_whiten_background", 0),
        "gray_levels": getattr(options, "image_gray_levels", None),
        "dither": getattr(options, "image_dither", None),
    }


def optimize_image(data: bytes, media_type: str, profile: Profile = "generic", *,
                  max_side: int | None = None, grayscale: bool = False,
                  atkinson_dither: bool = False, jpeg_quality: int = 84,
                  brightness: float = 1.0, contrast: float = 1.0,
                  whiten_background: int = 0, gray_levels: int | None = None,
                  dither: str | None = None) -> tuple[bytes, str]:
    """Resize PNG/JPEG images within bounds; preserve their media type and alpha.

    `max_side` overrides the profile bounds with a square limit. Images are never stretched.
    """
    profile = {"x4_classic": "x4", "x4_pro": "x4", "crosspoint": "x4"}.get(profile, profile)
    mt = (media_type or "").lower().split(";", 1)[0].strip()
    if mt not in {"image/png", "image/jpeg"}:
        return data, media_type
    from PIL import Image, ImageOps, ImageEnhance

    try:
        image = Image.open(BytesIO(data))
        if getattr(image, "is_animated", False):
            return data, media_type
        image.load()
    except Exception as exc:
        raise ValueError(f"Unsupported or damaged image: {exc}") from exc
    if max_side is not None and max_side <= 0:
        raise ValueError("max_side must be positive")
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    if has_alpha:
        image = image.convert("RGBA")
    profile_bounds = PROFILES.get(profile, PROFILES["generic"])
    resize_bounds = (max_side, max_side) if max_side is not None else profile_bounds
    image.thumbnail(resize_bounds, Image.Resampling.LANCZOS)
    if not all(isfinite(v) and 0 <= v <= 4 for v in (brightness, contrast)):
        raise ValueError("Brightness and contrast must be between 0 and 4")
    if not isinstance(whiten_background, int) or not 0 <= whiten_background <= 100:
        raise ValueError("Background whitening must be between 0 and 100")
    if gray_levels not in (None, 2, 4, 16, 256):
        raise ValueError("Unsupported grayscale level count")
    if dither not in (None, "none", "atkinson", "floyd-steinberg"):
        raise ValueError("Unsupported dithering algorithm")
    if brightness != 1 or contrast != 1 or whiten_background or grayscale:
        alpha = image.getchannel("A") if has_alpha else None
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
    output = BytesIO()
    if has_alpha or mt == "image/png":
        image.convert("RGBA" if has_alpha else "RGB").save(output, format="PNG", optimize=True)
        return output.getvalue(), "image/png"
    image.convert("RGB").save(output, format="JPEG", quality=max(1, min(100, int(jpeg_quality))), optimize=True, progressive=False)
    return output.getvalue(), "image/jpeg"


def _quantize_gray(image, levels, algorithm):
    from PIL import Image

    width, height = image.size
    step = 255 / (levels - 1)
    if algorithm == "none":
        return image.point([round(round(v / step) * step) for v in range(256)])
    if algorithm == "floyd-steinberg":
        kernel = ((1, 0, 7/16), (-1, 1, 3/16), (0, 1, 5/16), (1, 1, 1/16))
    else:
        kernel = ((1, 0, 1/8), (2, 0, 1/8), (-1, 1, 1/8),
                  (0, 1, 1/8), (1, 1, 1/8), (0, 2, 1/8))
    values = bytearray(image.tobytes())
    # Both kernels diffuse only as far as the second following scanline.
    errors = [[0.0] * width for _ in range(3)]
    for y in range(height):
        row = y * width
        current = errors[0]
        for x in range(width):
            index = row + x
            old = max(0.0, min(255.0, values[index] + current[x]))
            new = round(round(old / step) * step)
            values[index] = new
            error = old - new
            if error == 0:
                continue
            for dx, dy, weight in kernel:
                nx = x + dx
                if 0 <= nx < width:
                    errors[dy][nx] += error * weight
        errors.append([0.0] * width)
        errors.pop(0)
    return Image.frombytes("L", image.size, bytes(values))


def _set_coverpage_resource(document, old_key: str, new_key: str) -> None:
    """Point FictionBook coverpage images at the cover-specific resource copy."""
    def visit(node, in_coverpage=False):
        tag = node.tag.rsplit("}", 1)[-1].lower()
        current = in_coverpage or tag == "coverpage"
        if current and tag == "image":
            for attribute in ("href", "{http://www.w3.org/1999/xlink}href"):
                value = node.attributes.get(attribute)
                if value == old_key:
                    node.attributes[attribute] = new_key
                elif value == "#" + old_key:
                    node.attributes[attribute] = "#" + new_key
        for child in node.children:
            visit(child, current)
    roots = list(document.bodies)
    if document.source_metadata_tree is not None:
        roots.append(document.source_metadata_tree)
    for root in roots:
        visit(root)


def optimize_document_images(document, profile: Profile = "generic", **options) -> int:
    """Optimize embedded raster resources and cover in-place; return changed count."""
    excluded_paths = set(options.pop("excluded_paths", ()) or ())
    optimize_cover = options.pop("optimize_cover", True)
    optimize_interior = options.pop("optimize_interior", True)
    changed = 0
    cover_resource_key = next(
        (key for key, (_, payload) in document.resources.items()
         if document.cover_bytes is not None and payload is document.cover_bytes),
        None,
    )
    # A shared cover resource can appear both in the cover metadata and in the
    # reading order. Split it before applying unequal scopes so each use keeps
    # its own bytes. Exporters already support an independent cover payload.
    if cover_resource_key is not None and optimize_cover != optimize_interior:
        media_type, original = document.resources[cover_resource_key]
        if cover_resource_key not in excluded_paths:
            interior, interior_type = original, media_type
            if optimize_interior:
                interior, interior_type = optimize_image(original, media_type, profile, **options)
            cover, cover_type = original, media_type
            cover_excluded = "@cover" in excluded_paths
            if optimize_cover and not cover_excluded:
                cover, cover_type = optimize_image(original, media_type, profile, **options)
            document.resources[cover_resource_key] = (interior_type, interior)
            if interior != original or interior_type != media_type:
                changed += 1
            clone_key = cover_resource_key + ".einkxt-cover"
            suffix = 2
            while clone_key in document.resources:
                clone_key = f"{cover_resource_key}.einkxt-cover-{suffix}"
                suffix += 1
            document.resources[clone_key] = (cover_type, cover)
            document.cover_media_type, document.cover_bytes = cover_type, cover
            _set_coverpage_resource(document, cover_resource_key, clone_key)
            if cover != original or cover_type != media_type:
                changed += 1
            if optimize_interior:
                for key, (resource_type, payload) in list(document.resources.items()):
                    if key in {cover_resource_key, clone_key} or key in excluded_paths:
                        continue
                    result, result_type = optimize_image(payload, resource_type, profile, **options)
                    if result != payload or result_type != resource_type:
                        document.resources[key] = (result_type, result)
                        changed += 1
        elif optimize_interior:
            for key, (resource_type, payload) in list(document.resources.items()):
                if key == cover_resource_key or key in excluded_paths:
                    continue
                result, result_type = optimize_image(payload, resource_type, profile, **options)
                if result != payload or result_type != resource_type:
                    document.resources[key] = (result_type, result)
                    changed += 1
        return changed

    for key, (media_type, payload) in list(document.resources.items()):
        if not optimize_interior or key in excluded_paths:
            continue
        result, result_type = optimize_image(payload, media_type, profile, **options)
        if result != payload or result_type != media_type:
            document.resources[key] = (result_type, result)
            changed += 1
    if cover_resource_key is not None and optimize_cover and optimize_interior:
        document.cover_media_type, document.cover_bytes = document.resources[cover_resource_key]
    elif (optimize_cover and document.cover_bytes and document.cover_media_type
          and "@cover" not in excluded_paths
          and cover_resource_key not in excluded_paths):
        result, result_type = optimize_image(document.cover_bytes, document.cover_media_type, profile, **options)
        if result != document.cover_bytes or result_type != document.cover_media_type:
            document.cover_bytes, document.cover_media_type = result, result_type
            changed += 1
    return changed
