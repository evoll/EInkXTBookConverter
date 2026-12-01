## Stage 4.116 — unique DrawingML IDs for browser DOCX images

The browser DOCX exporter now allocates drawing IDs across the entire document rather than reusing fixed values for every image. Both the inline drawing properties and picture non-visual properties receive unique IDs, including when a resource is repeated in multiple chapters.

The browser fixture embeds the same valid image twice and verifies uniqueness of both OOXML ID sets.

Package version: 0.4.78.
