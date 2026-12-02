## Stage 4.117 — valid block structure in browser DOCX table cells

The browser DOCX exporter now distinguishes block-level cell content from inline-only content. Paragraphs, headings and list blocks are emitted as separate cell-level paragraphs, avoiding invalid nested Word paragraphs. Header cells inherit bold run properties. Integration coverage inspects the OOXML structure and checks multi-paragraph cells.

Package version: 0.4.79.
