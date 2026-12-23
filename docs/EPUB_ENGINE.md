# Native EPUB adapter — Stage 2.1

## Implemented

- Reads EPUB ZIP/OCF and `META-INF/container.xml`.
- Reads OPF metadata, manifest, spine and item references in reading order.
- Imports XHTML body nodes and retains manifest resources (images, CSS, fonts and other non-content resources).
- Imports EPUB 2 and EPUB 3 package versions.
- Exports EPUB 2 with NCX and EPUB 3 with a Navigation Document.
- Writes `mimetype` as the first ZIP entry with no compression.
- Generates Kobo `koboSpan` reading-location markers for KEPUB exports in the Python/Desktop, browser-local Web and Flutter/Android exporters; ordinary EPUB output is not modified.
- Generates navigation entries from marked FB2 titles and XHTML heading elements.
- Rewrites FB2 image binary references into EPUB resource paths and re-embeds image resources when converting back to FB2.
- Rejects archive packages above 512 MiB total uncompressed data and individual members above 128 MiB; rejects unsafe resolved paths.

## Native mapping notes

FB2 elements without exact XHTML equivalents are represented using XHTML elements plus `data-einkxt-fb2-tag` markers. The marker is removed during FB2 export and restores the original FB2 element. This currently covers title, subtitle, empty-line, image and selected inline/poem elements.

EPUB 3 output includes the required title, identifier, language and `dcterms:modified` metadata, one navigation document, and a manifest/spine. EPUB 2 output includes the NCX table of contents.

## Known limitations

- EPUB 3/2 navigation hierarchy is imported and emitted as nested navigation entries. Heading-derived navigation uses document heading depth when no source TOC is available.
- Each readable XHTML spine item is retained as a separate ordered body and emitted as a separate XHTML spine document. Resolvable cross-spine links are rewritten to the generated relative chapter path; unresolved target repair remains the navigation audit's responsibility.
- CSS is retained and linked, but selector pruning, full URL rewriting and style conflict resolution are not implemented.
- Pull request and release CI validate generated native EPUB 2, EPUB 3 and KEPUB sample packages with pinned official EPUBCheck 5.4.0. This smoke check does not certify every possible export or platform-specific exporter.

## Cross-spine internal links

The EPUB exporter indexes preserved element IDs by their output spine XHTML file. A source link of the form `#target-id` remains a local fragment when the target is in the same XHTML document; if the target is in another spine document, it is rewritten to a relative link such as `chapter-0002.xhtml#target-id`. Resource fragment references are resolved before navigation fragments. Links whose targets cannot be found are left unchanged and are reported by the separate navigation audit rather than guessed.
