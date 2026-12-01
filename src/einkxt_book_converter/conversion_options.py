"""User-adjustable conversion settings shared by desktop, web and CLI layers."""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass
class ConversionOptions:
    cleanup: bool = True
    repair_resources: bool = False
    rebuild_toc: bool = True
    preserve_metadata: bool = True
    optimize_images: bool = False
    image_profile: str = "generic"
    image_max_side: int = 1200
    image_grayscale: bool = False
    jpeg_quality: int = 84
    split_chapters: bool = False
    split_target_kb: int = 30
    paragraph_detection: str = "auto"
    txt_encoding: str = "auto"
    txt_line_mode: str = "paragraphs"
    pdf_page_size: str = "A4"
    output_version: str = "auto"
    backend: str = "native"
    # Structure and output controls (shared by GUI, web and CLI consumers).
    long_section_threshold_words: int = 8000
    suggest_chapter_splits: bool = True
    preserve_styles: bool = True
    preserve_internal_links: bool = True
    preserve_footnotes: bool = True
    preserve_cover: bool = True
    embed_fonts: bool = False
    output_compression: str = "standard"

    def validate(self) -> "ConversionOptions":
        if self.image_profile not in {"generic", "x4_classic", "x4_pro", "crosspoint", "custom"}:
            raise ValueError("Invalid image profile")
        if not 64 <= int(self.image_max_side) <= 10000:
            raise ValueError("Image maximum side must be between 64 and 10000 px")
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
        if self.output_version not in {"auto", "epub2", "epub3"}:
            raise ValueError("Invalid EPUB version")
        if self.backend not in {"native", "calibre", "auto"}:
            raise ValueError("Invalid conversion backend")
        if not 100 <= int(self.long_section_threshold_words) <= 100000:
            raise ValueError("Long section threshold must be between 100 and 100000 words")
        if self.output_compression not in {"standard", "maximum", "fast"}:
            raise ValueError("Invalid output compression mode")
        return self

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def preset(cls, name: str) -> "ConversionOptions":
        """Return a validated named settings preset."""
        presets = {
            "balanced": {},
            "eink_x4_classic": {"optimize_images": True, "image_profile": "x4_classic", "image_max_side": 800, "image_grayscale": True},
            "eink_x4_pro": {"optimize_images": True, "image_profile": "x4_pro", "image_max_side": 800, "image_grayscale": True},
            "crosspoint": {"optimize_images": True, "image_profile": "crosspoint", "image_max_side": 800, "image_grayscale": True},
            "archive": {"cleanup": False, "optimize_images": False, "preserve_styles": True, "preserve_internal_links": True, "preserve_footnotes": True, "preserve_cover": True},
            "compact": {"cleanup": True, "optimize_images": True, "image_profile": "generic", "image_max_side": 1000, "jpeg_quality": 75, "image_grayscale": False},
        }
        if name not in presets:
            raise ValueError(f"Unknown conversion preset: {name}")
        return cls(**presets[name]).validate()

    @classmethod
    def preset_names(cls) -> tuple[str, ...]:
        return ("balanced", "eink_x4_classic", "eink_x4_pro", "crosspoint", "archive", "compact")

    @classmethod
    def from_dict(cls, data: dict) -> "ConversionOptions":
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in data.items() if k in allowed}).validate()
