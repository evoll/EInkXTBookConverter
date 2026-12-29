# Local library and reader

The library is a separate, optional source of books for conversion. It owns
copies of imported files and does not change originals. Android uses private
application storage, Desktop uses the platform data directory, and Web uses
IndexedDB within the site's origin. The three stores are local to their
respective devices/profiles; they do not sync across platforms yet.

## Current foundation

- Import files directly or copy books from the conversion queue.
- Grid/list views with bounded local cover thumbnails (up to 320 pixels), plus fallback tiles for unsupported or missing covers.
- Search by title, author or file name, sort by recent/title/author, and send a
  stored file back to conversion.
- Read a text representation using the existing format importer; the source
  file is untouched. Reading positions are section indices (maximum 4,000 Unicode
  scalars, preferring line breaks after 1,800). This is a basic reader, not
  typeset pagination or full EPUB rendering.
- Jump to any section and adjust text size on all three platforms.
- Keep a result copy after conversion if enabled (Android on by default,
  Web/Desktop opt-in). An unsuccessful library write must not invalidate an
  otherwise successful external save.
- Duplicate detection uses the original file name plus full content. A
  duplicate does not reset reading position.
- Remove library copies independently of files outside the library.
- Existing input size safety limits apply. No paid features or usage quotas.

## Next work

Semantic navigation, reading settings, richer page and
image rendering, annotations, collection management, backups, OPDS, website
imports, file sharing, and cross-platform portability of reading records.
The browser's storage quota and eviction policy remain browser-controlled.
The Android reader does not yet support PDF page rendering or API-only formats.
