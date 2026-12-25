# EInkXT Book Converter — format preservation and normalization policy

## Core rule

Treat book formatting as semantic structure, not decoration. The converter must
preserve meaning-bearing markup, order, metadata, links, images, footnotes,
language, and navigation unless the user explicitly chooses a transformation
that cannot preserve them. Never flatten chapter/section boundaries merely
to produce a simpler output tree. Record any unavoidable loss in a conversion
report.

## Internal semantic model

Represent a publication as:
- metadata (title, creators, language, identifiers, series, publisher, dates);
- ordered body/part/chapter/section hierarchy;
- semantic blocks (heading levels, paragraphs, quotations, epigraphs, poems,
  lists, tables, code, scene breaks, images);
- inline semantics (emphasis, strong emphasis, links, annotations, sub/superscript);
- footnotes/endnotes with backlinks;
- navigation/TOC;
- resources (cover, images, fonts, stylesheets);
- source-specific extensions that cannot be mapped losslessly.

Do not store a book as a flat list of paragraphs.

## Format-specific policy

### FB2
- Preserve the FictionBook XML namespace and schema-defined elements.
- Preserve `<body>`, nested `<section>`, `<title>`, `<subtitle>`, `<p>`,
  `<epigraph>`, `<cite>`, `<poem>`, `<stanza>`, `<v>`, `<empty-line>`,
  `<image>`, `<a>`, `<strong>`, `<emphasis>`, `<strikethrough>`,
  `<sub>`, `<sup>`, `<code>`, `<table>`, and metadata.
- A section title belongs to its section; do not turn it into an ordinary
  paragraph or flatten all sections into one.
- Preserve separate bodies such as main text, notes, and comments where present.
- Validate XML against the applicable FictionBook 2.0 schema before export.

### DOCX
- Treat DOCX as an Open Packaging Conventions ZIP package with WordprocessingML
  document content, styles, numbering, relationships, and core properties.
- Preserve paragraphs, heading levels, bold/italic/strike, code, super/subscript,
  tabs, explicit line breaks, hyperlinks, bookmarks, ordered/unordered lists,
  tables, and recognized embedded images where the semantic model can express them.
- Native DOCX import and export preserve semantic footnotes/endnotes and their
  references in addition to the supported text, list, table, link and image
  subset. Browser-local DOCX import carries both note kinds and their references
  into HTML and EPUB output. Browser DOCX export recreates explicitly marked
  footnotes and endnotes as Word note parts. This is not a full-fidelity Word serializer: advanced fields, tracked
  changes, comments, headers/footers, embedded fonts, and complex section/page
  layout are not currently emitted or guaranteed to survive conversion.
- Native, browser and Android DOCX import preserve nested tables and horizontal
  and vertical merges. DOCX, EPUB and HTML export retain these structures within
  the supported semantic subset. Android preserves cell spans in FB2/FB3;
  other Android output formats may flatten table cells to text. Complex Word table styling is not reproduced.
- Re-import generated DOCX packages and verify text retention; validate package
  relationships and image targets before reporting successful output.

### ODT

- Preserve referenced footnotes and endnotes as ODF note elements and repeated
  references as note references. Keep unreferenced note content readable.
- Wrap inline note content in paragraphs, retaining supported formatting.
- To check interoperability with an installed LibreOffice Writer, run
  `EINKXT_TEST_LIBREOFFICE=1 python -m pytest -q tests/test_odt_libreoffice.py`.
  The test uses an isolated LibreOffice profile and checks the resulting Word note.

### EPUB 2
- Preserve the OCF ZIP container, OPF package, manifest, spine order,
  metadata, XHTML content documents, CSS, images, and NCX navigation.
- Keep XHTML well-formed and references relative to their package locations.
- Maintain compatibility with EPUB 2.0.1 package/navigation requirements.

### EPUB 3
- Preserve the EPUB container and package document.
- Use valid XHTML content documents and the mandatory EPUB navigation document.
- Preserve semantic HTML headings and landmarks, reading order, metadata,
  media overlays and accessibility metadata when present.
- Validate against EPUB 3.3 and EPUBCheck.

### KEPUB
- Treat KEPUB as EPUB-derived, not as an unrelated text format.
- Preserve valid EPUB package/content structure and Kobo-specific attributes
  or markup when they are present and meaningful.
- Offer a standards-oriented EPUB export that removes only Kobo-specific
  enhancements, with a loss report.

### AZW3 / KF8
- Use a supported conversion backend; preserve HTML semantics and supported
  CSS rather than forcing font, alignment, line-height, or color on body text.
- Keep normal reading text responsive to the reader's font and layout settings.
- Validate output on a compatible Kindle renderer/device when possible.

### AZW8 / KFX
- Do not claim universal support based on extension alone. Identify the actual
  container/variant and backend capability first.
- KFX is a Kindle-specific format family; report unsupported variants and
  DRM limitations explicitly. Never silently rename an output to KFX.

### PDF
- Distinguish reflowable text PDFs from scanned/image PDFs.
- Preserve page geometry when PDF is the target.
- When converting PDF to reflowable formats, extract reading order, paragraphs,
  headings, footnotes, tables and images; report uncertain reconstruction.
- Native text import recognizes standalone bold headings when their font size
  is clearly larger than the dominant body text. This heuristic does not
  reconstruct the original page layout.
- OCR is an optional separate step for image-only pages. Never promise exact
  reflow reconstruction from arbitrary PDFs.
- Android filters text baselines outside the page CropBox. All three engines
  recognize some clear two-column layouts. Android falls back to PDFBox order
  for rotated, right-to-left, ambiguous or incomplete text geometry.

### TXT
- Detect encoding with confidence reporting; allow manual override.
- Provide paragraph modes: automatic, blank-line/block, one-line-per-paragraph,
  print-style indented, and unformatted line reflow.
- Reflow only when line-wrap detection confidence is high; preserve poetry,
  dialogue, lists, ASCII art and intentional line breaks.

### Markdown
- Parse Markdown according to a defined dialect (CommonMark/GFM selection).
- Map headings to semantic heading levels; preserve lists, blockquotes,
  code blocks, tables, links, images, emphasis and thematic breaks.
- Do not interpret arbitrary text as Markdown unless the user selects
  Markdown input or auto-detection has high confidence.

## Cleanup levels

1. **Preserve (default):** repair invalid container/XML and broken references
   only when safe; no semantic restructuring.
2. **Normalize:** remove redundant wrappers/styles and normalize equivalent
   markup while preserving hierarchy and visual intent.
3. **Repair structure:** detect likely headings/paragraphs and offer proposed
   changes with a preview and confidence score. Require review for ambiguous
   changes.
4. **Aggressive:** optional and explicitly confirmed; show a before/after
   preview and a loss report.

## Validation pipeline

1. Detect format by file signature/container, not extension alone.
2. Parse into source-aware model.
3. Run integrity checks (XML/HTML, links, images, metadata, reading order).
4. Apply selected cleanup rules.
5. Export through format-specific writer.
6. Validate target container/schema.
7. Compare source and output content counts and text hashes where applicable.
8. Produce a report of repaired, preserved, changed, and dropped elements.

## Standards and references

- W3C EPUB 3.3: https://www.w3.org/TR/epub-33/
- IDPF EPUB 2.0.1 specification directory: https://idpf.org/epub/dir/
- Amazon Kindle Publishing Guidelines: https://kdp.amazon.com/en_US/help/topic/GU72M65VRFPH43L6
- Calibre conversion pipeline and structure detection: https://manual.calibre-ebook.com/conversion.html
- Calibre ebook-convert CLI: https://manual.calibre-ebook.com/generated/en/ebook-convert.html
