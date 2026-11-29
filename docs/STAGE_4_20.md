# Stage 4.20 — Embed local Markdown image resources

- Markdown import now resolves relative image references against the Markdown file's directory.
- Existing local files are embedded in `BookDocument.resources`; image `src` values are normalized to the resource key (preserving SVG fragments) so EPUB export can package and remap them.
- Remote URLs, data URLs, fragment-only references, and absolute paths are not fetched or changed.
- Missing or unreadable local image files remain referenced and produce a diagnostic rather than aborting import.
- Added regression coverage for a local image whose filename contains a space, EPUB export/import resource preservation, remote image references, and missing assets.

This change makes Markdown-to-EPUB output self-contained when local image assets are present. It does not download remote images.
