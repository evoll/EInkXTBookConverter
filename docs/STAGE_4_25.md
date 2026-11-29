# Stage 4.25 — EPUB internal navigation in consolidated Markdown

Markdown export now resolves internal EPUB spine links against the source XHTML paths and maps them into the consolidated Markdown output. Each spine document receives a stable generated chapter anchor (`epub-chapter-N`), and source element IDs / named anchors are preserved as chapter-namespaced HTML anchors (`epub-chapter-N--source-id`).

Cross-chapter links with fragments are rewritten to the corresponding namespaced fragment; links to a chapter without a fragment target its chapter anchor; same-document fragment links are mapped as well. This prevents fragment collisions when different EPUB chapters reuse IDs. The export works on a deep copy, so the original `BookDocument` and EPUB-relative paths remain unchanged.

External URLs, unmatched non-spine documents, and unresolved fragments are retained rather than guessed. Internal HTML/XHTML files are not copied as opaque downloads. Resource links such as PDFs continue through the existing resource-copy flow when they do not resolve to a spine document.

This remains a consolidated single-Markdown export: it does not recreate a multi-file chapter directory, fully implement CommonMark/GFM upstream conformance, or resolve links to documents absent from the imported spine.
