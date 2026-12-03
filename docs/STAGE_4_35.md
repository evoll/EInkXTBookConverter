# Stage 4.35 — Markdown HTML active-content filtering

The Markdown importer retains ordinary raw HTML for semantic conversion, but
applies a conservative active-content filter to the parsed tree before
resource embedding or EPUB/FB2 export.

## Behavior

- Removes event-handler attributes (`on*`), `srcdoc`, `srcset`, `ping`, form
  submission attributes, and `<base href>`.
- Removes `meta http-equiv=refresh`.
- Removes URL attributes with unsafe schemes, including `javascript:`,
  `vbscript:`, `file:`, `filesystem:`, and `blob:`.
- Allows relative references, fragments, and ordinary `http`, `https`,
  `mailto`, `tel`, and `ftp` destinations.
- Allows raster `data:` image sources; rejects SVG and other data URLs.
- Removes inline CSS containing script-capable URL schemes, CSS expressions,
  imports, `-moz-binding`, or `behavior`.
- Reports removed attribute categories and rejected Markdown link targets.
- Prevents markdown-it normalization of nested schemes such as `blob:https:`
  from turning the suffix into an active link.

The filter is idempotent and does not fetch remote resources. It is not a
complete browser-grade HTML sanitizer and is applied to Markdown-derived
content; other importers retain their own format-specific handling.

## Validation

Added tests for dangerous URL schemes, control/entity obfuscation, raw HTML
event attributes, unsafe CSS, data-URI MIME handling, meta refresh, base URL
overrides, safe link preservation, idempotence, and EPUB serialization.
