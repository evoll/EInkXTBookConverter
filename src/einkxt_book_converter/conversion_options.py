"""User-adjustable conversion settings shared by desktop, web and CLI layers."""
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from math import isfinite
import re

from .engine.metadata_edit import validate_metadata_overrides
from .engine.book_images import validate_cover_override, validate_image_optimization_exclusions

@dataclass
class ConversionOptions:
    cleanup: bool = True
    repair_resources: bool = False
    rebuild_toc: bool = True
    preserve_metadata: bool = True
    optimize_images: bool = False
    optimize_cover_images: bool = True
    optimize_interior_images: bool = True
    image_profile: str = "generic"
    image_max_side: int = 1200
    image_grayscale: bool = False
    atkinson_dither: bool = False
    jpeg_quality: int = 84
    split_chapters: bool = False
    split_target_kb: int = 30
    paragraph_detection: str = "auto"
    txt_encoding: str = "auto"
    txt_line_mode: str = "paragraphs"
    pdf_page_size: str = "A4"
    pdf_ocr_mode: str = "auto"
    pdf_ocr_language: str = "rus+eng"
    pdf_ocr_dpi: int = 300
    pdf_searchable_overlay: bool = False
    output_version: str = "auto"
    backend: str = "native"
    long_section_threshold_words: int = 8000
    suggest_chapter_splits: bool = True
    preserve_styles: bool = True
    preserve_internal_links: bool = True
    preserve_footnotes: bool = True
    preserve_cover: bool = True
    embed_fonts: bool = False
    output_compression: str = "standard"
    image_brightness: float = 1.0
    image_contrast: float = 1.0
    image_whiten_background: int = 0
    image_gray_levels: int | None = None
    image_dither: str | None = None
    metadata_overrides: dict[str, str | list[str]] = field(default_factory=dict)
    cover_override: dict[str, str] = field(default_factory=dict)
    image_optimization_exclusions: list[str] = field(default_factory=list)

    def validate(self) -> "ConversionOptions":
        # Canonicalize profiles saved by earlier versions. CrossPoint shared
        # the same 800x480 target as the X4 family; no separate profile remains.
        self.image_profile = {
            "x4_classic": "x4",
            "x4_pro": "x4",
            "crosspoint": "x4",
        }.get(self.image_profile, self.image_profile)
        if self.image_profile not in {"generic", "x4", "xteink_x3", "metalio_eink4", "metalio_eink4_plus", "kobo_clara_bw", "pocketbook_era", "kindle_paperwhite", "custom"}:
            raise ValueError("Invalid image profile")
        if not 64 <= int(self.image_max_side) <= 10000:
            raise ValueError("Image maximum side must be between 64 and 10000 px")
        if not isinstance(self.atkinson_dither, bool):
            raise ValueError('Atkinson dithering must be a boolean')
        if type(self.optimize_cover_images) is not bool or type(self.optimize_interior_images) is not bool:
            raise ValueError("Cover and interior image optimization settings must be booleans")
        for value in (self.image_brightness, self.image_contrast):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 4:
                raise ValueError("Invalid image brightness or contrast")
        if type(self.image_whiten_background) is not int or not 0 <= self.image_whiten_background <= 100:
            raise ValueError("Invalid image background whitening")
        if self.image_gray_levels is not None and (type(self.image_gray_levels) is not int or self.image_gray_levels not in (2, 4, 16, 256)):
            raise ValueError("Invalid image grayscale levels")
        if self.image_dither not in (None, "none", "atkinson", "floyd-steinberg"):
            raise ValueError("Invalid image dithering algorithm")
        if not 1 <= int(self.jpeg_quality) <= 100:
            raise ValueError("JPEG quality must be between 1 and 100")
        if not 1 <= int(self.split_target_kb) <= 5000:
            raise ValueError("Chapter split target must be between 1 and 5000 KB")
        if self.txt_line_mode not in {"paragraphs", "lines"}:
            raise ValueError("Invalid TXT line interpretation mode")
        if self.txt_encoding not in {"auto", "utf-8", "utf-8-sig", "cp1251", "cp1252", "latin-1", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be"}:
            raise ValueError("Unsupported TXT/Markdown encoding")
        if self.paragraph_detection not in {"auto", "blank-lines", "single-line", "none"}:
            raise ValueError("Invalid paragraph detection mode")
        if self.pdf_page_size not in {"A4", "A5", "A6", "LETTER", "LEGAL"}:
            raise ValueError("Invalid PDF page size")
        if type(self.pdf_searchable_overlay) is not bool:
            raise ValueError("Searchable PDF overlay must be a boolean")
        if self.pdf_searchable_overlay and self.pdf_ocr_mode == "off":
            raise ValueError("Searchable PDF output requires PDF OCR to be enabled")
        if self.pdf_ocr_mode not in {"off", "auto", "all"}:
            raise ValueError("Invalid PDF OCR mode")
        if not isinstance(self.pdf_ocr_language, str) or not re.fullmatch(r"[A-Za-z0-9_+-]{1,64}", self.pdf_ocr_language):
            raise ValueError("Invalid PDF OCR language code")
        if type(self.pdf_ocr_dpi) is not int or not 150 <= self.pdf_ocr_dpi <= 600:
            raise ValueError("PDF OCR resolution must be between 150 and 600 DPI")
        if self.output_version not in {"auto", "epub2", "epub3"}:
            raise ValueError("Invalid EPUB version")
        if self.backend not in {"native", "calibre", "auto"}:
            raise ValueError("Invalid conversion backend")
        if not 100 <= int(self.long_section_threshold_words) <= 100000:
            raise ValueError("Long section threshold must be between 100 and 100000 words")
        if self.output_compression not in {"standard", "maximum", "fast"}:
            raise ValueError("Invalid output compression mode")
        self.metadata_overrides = validate_metadata_overrides(self.metadata_overrides)
        self.cover_override = validate_cover_override(self.cover_override)
        self.image_optimization_exclusions = validate_image_optimization_exclusions(
            self.image_optimization_exclusions
        )
        return self

    @staticmethod
    def image_profile_defaults(profile: str) -> dict[str, int | bool]:
        """Return the complete built-in image defaults for a named device profile.

        The generic profile deliberately restores every profile-controlled
        setting instead of inheriting grayscale/quality values from the
        previously selected e-ink device.
        """
        profiles = {
            "generic": {"optimize_images": False, "image_max_side": 1200, "jpeg_quality": 84, "image_grayscale": False, "atkinson_dither": False},
            "x4": {"optimize_images": True, "image_max_side": 800, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False},
            "xteink_x3": {"optimize_images": True, "image_max_side": 792, "jpeg_quality": 86, "image_grayscale": False, "atkinson_dither": False},
            "metalio_eink4": {"optimize_images": True, "image_max_side": 800, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False},
            "metalio_eink4_plus": {"optimize_images": True, "image_max_side": 1216, "jpeg_quality": 90, "image_grayscale": False, "atkinson_dither": False},
            "kobo_clara_bw": {"optimize_images": True, "image_max_side": 1448, "jpeg_quality": 90, "image_grayscale": False, "atkinson_dither": False},
            "pocketbook_era": {"optimize_images": True, "image_max_side": 1680, "jpeg_quality": 90, "image_grayscale": False, "atkinson_dither": False},
            "kindle_paperwhite": {"optimize_images": True, "image_max_side": 1648, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False},
        }
        if profile not in profiles:
            raise ValueError(f"No built-in defaults for image profile: {profile}")
        return dict(profiles[profile])

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def preset(cls, name: str) -> "ConversionOptions":
        """Return a validated named settings preset."""
        aliases = {
            "eink_x4_classic": "eink_x4",
            "eink_x4_pro": "eink_x4",
            "crosspoint": "eink_x4",
        }
        name = aliases.get(name, name)
        presets = {
            "balanced": {},
            "eink_x4": {"optimize_images": True, "image_profile": "x4", "image_max_side": 800, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False},
            "xteink_x3": {"optimize_images": True, "image_profile": "xteink_x3", "image_max_side": 792, "jpeg_quality": 86, "image_grayscale": False, "atkinson_dither": False},
            "archive": {"cleanup": False, "optimize_images": False, "preserve_styles": True, "preserve_internal_links": True, "preserve_footnotes": True, "preserve_cover": True, "embed_fonts": True},
            "compact": {"cleanup": True, "optimize_images": True, "image_profile": "generic", "image_max_side": 1000, "jpeg_quality": 75, "image_grayscale": False, "atkinson_dither": False},
        }
        if name not in presets:
            raise ValueError(f"Unknown conversion preset: {name}")
        return cls(**presets[name]).validate()

    @classmethod
    def preset_names(cls) -> tuple[str, ...]:
        return ("balanced", "eink_x4", "xteink_x3", "archive", "compact")

    @classmethod
    def from_dict(cls, data: dict) -> "ConversionOptions":
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in data.items() if k in allowed}).validate()
