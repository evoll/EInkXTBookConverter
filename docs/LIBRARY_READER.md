# Local library and reader

The library is a separate, optional source of books for conversion. It owns
copies of imported files and does not change originals. Android uses private
application storage, and Desktop uses the platform data directory. These stores
are local to their respective devices/profiles; they do not sync yet.

**Scope:** Library, built-in reading, collections, OPDS and other reading
features are Android/Desktop only. Web is a conversion and book preparation
tool, including conversion-related inspections, editing and repair. As of
Stage 4.684 the Web library UI, reader, IndexedDB access and automatic result
copies were removed. The update does not erase any legacy browser-stored
library data. That data is no longer accessed by this application; users may
remove it themselves through the browser's site-data controls.

## Current foundation

- Import files directly or copy books from the conversion queue.
- Grid/list views with bounded local cover thumbnails (up to 320 pixels), plus fallback tiles for unsupported or missing covers.
- Mark books as favorites, filter the shelf to favorites, and show PDF page progress independently from text progress.
- Search by title, author or file name, sort by recent/title/author, and send a
  stored file back to conversion.
- Read a text representation using the existing format importer; the source
  file is untouched. Reading positions are section indices (maximum 4,000 Unicode
  scalars, preferring line breaks after 1,800). Android now lays out each section
  in viewport-sized pages and saves the UTF-16 character anchor in the section.
  Older records without an anchor reopen at the section start. Desktop still
  uses section scrolling, with Page Up/Down crossing section boundaries and
  Alt+Left/Right navigating text sections or PDF pages. This remains a text representation, not full styled EPUB rendering.
- Jump to any section and adjust text size on Android and Desktop. Android
  supports edge taps, horizontal swipes, center tap for reading controls, and
  persistent text size, margins, line spacing, typeface, justification and paper colors. PDF uses
  the same gestures at fit-to-page scale; pinch and zoomed panning are not page turns.
  Both native Android readers optionally turn pages with physical volume keys.
  The text reader provides chapter contents from the import engine with exact
  anchors in the existing text representation, rather than fabricated headings.
- Android uses a paper-themed native interface with serif section headings,
  a More tab for existing settings, tablet side navigation at 900 logical px,
  and an input dialog for pasted text. Android emulator smoke uploads actual
  screens when accessible; it does not fabricate design mockups.
- Search for a literal word or phrase without case sensitivity and jump to a
  matching text section, with a short excerpt for each matching section.
  Matches across section boundaries and in-section highlighting are not yet
  implemented.
- PDF files open in an offline page-preserving viewer on Android/Desktop.
  Only the requested page is rendered, with zoom and page navigation; the
  page position is independent from the prior text-reader position.
  PDF text selection, search, OCR inside the viewer and page bookmarks
  are not implemented yet.
- Create, list, navigate to and remove persistent section bookmarks on
  Android/Desktop. Bookmarks are saved in an independent atomic sidecar and
  do not overwrite the reading position or source book. A malformed sidecar
  does not prevent reading; bookmarks currently identify text sections.
- Keep a result copy after conversion if enabled (Android on by default,
  Desktop opt-in). An unsuccessful library write must not invalidate an
  otherwise successful external save.
- Duplicate detection uses the original file name plus full content. A
  duplicate does not reset reading position.
- Remove library copies independently of files outside the library.
- Existing input size safety limits apply. No paid features or usage quotas.

## Next work

Semantic navigation, reading settings, richer page and
image rendering, annotations, collection management, backups, OPDS, website
imports, file sharing, and cross-platform portability of reading records.
The reader does not yet support API-only formats.
