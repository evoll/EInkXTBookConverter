# Stage 4.24 — Export linked embedded resources to Markdown

Markdown export now handles local links (`a[href]`) that resolve to embedded book resources, in addition to images. Downloadable linked resources such as PDF files are copied to the sibling `<markdown-stem>_resources` directory and the link destination is rewritten to a relative path.

The exporter retains query strings and fragments, avoids overwriting existing files, uses safe resource filenames, and works on a deep copy so the source `BookDocument` is unchanged. External, absolute, fragment-only, and unresolved links remain untouched. Internal HTML/XHTML book documents are intentionally not copied as opaque files because this exporter emits a consolidated Markdown document; their original links remain as-is.

This is resource-aware Markdown export, not a multi-file chapter/anchor remapper. Internal EPUB navigation links may still require a future chapter-aware export mode.
