# Stage 4.105 — extended preservation and structure controls

## Native conversion
- Added a shared pre-export preservation transform for metadata, stylesheets, internal links, footnotes, cover declarations and embedded font resources.
- Metadata removal retains the required publication title and language, while clearing optional descriptive metadata and source EPUB metadata passthrough.
- Removing styles deletes imported CSS resources and inline styles. Removing fonts filters font resources and strips CSS @font-face declarations; enabling font embedding preserves existing source font resources and does not install system fonts.
- Removing internal navigation links strips intra-book anchor destinations but retains external URLs and relative downloadable resources. Footnote links remain protected when footnote preservation is enabled.
- Disabling footnote preservation removes recognized note bodies and flattens noteref/backlink anchors to visible content.
- Disabling cover preservation removes cover designation and cover payload metadata. A cover image still referenced as ordinary content remains an ordinary resource.
- EPUB compression levels are fast (DEFLATE 1), standard (DEFLATE 6) and maximum (DEFLATE 9). The EPUB mimetype member remains first and stored without compression.
- The TOC setting selects regenerated heading-derived navigation or retained imported navigation data where available. If no source navigation map exists, the exporter still creates navigation from available headings to keep the EPUB package usable.

## Desktop and browser controls
- Desktop exposes the preservation switches, compression level, TOC behavior, long-section word threshold and chapter-split recommendation toggle. Settings persist through QSettings.
- GitHub Pages exposes metadata/styles/links/footnotes/cover/font switches and the TOC policy, and persists them in localStorage. Browser EPUB import now reads EPUB 3 navigation or the EPUB 2 NCX map, preserving labels, fragments and hierarchy when TOC rebuilding is disabled. Enabling rebuild uses current chapter headings; after chapter splitting it always regenerates links against the new chapter sequence.
- Browser output compression is not exposed because the browser ZIP writer currently emits stored members only.
- Desktop chapter preview includes long-section warnings and optional split proposals. CLI --analyze reports heading/section counts, issues and optional split proposals; --long-section-threshold-words changes the threshold.

## Validation
- Added unit coverage for metadata clearing, stylesheet/font filtering, cover handling, local versus external link behavior, footnote removal and EPUB compression metadata.
- GitHub Actions status has not been returned for the final commit; no test/CI success is claimed.
