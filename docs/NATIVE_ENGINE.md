# Native conversion engine — design contract

## Core principle

A converter must preserve semantic book structure, not merely visual appearance. Importers map source-format structures into `BookDocument`; transformations operate on this model; exporters map it to the target format.

## Model

- `BookMetadata`: title, authors, language, identifiers, subjects, description, publisher, date, series.
- `ContentNode`: element name, text, tail text, attributes and child nodes. The generic node form intentionally preserves format-specific semantic tags until a stable cross-format mapping is defined.
- `BookDocument`: metadata, ordered bodies, resources, cover, source metadata tree and diagnostics.

## Adapter contract

Each importer/exporter must:
1. Validate the container/document before parsing.
2. Preserve reading order.
3. Preserve nested sections and semantic headings.
4. Preserve inline emphasis, links, images, notes and tables where representable.
5. Keep metadata and resources connected to the content.
6. Report unsupported or lossy constructs.
7. Re-open generated output and validate structural invariants.

## Cleanup contract

- No automatic section merge.
- No automatic conversion of headings into paragraphs or vice versa without explicit evidence.
- Do not remove unknown structural elements by default.
- CSS removal must be based on selector/reference analysis, not broad deletion.
- Cleanup produces a report of changes and warnings.

## Native versus optional backend

Native adapters are the default. Calibre is an optional compatibility backend for formats/routes not yet implemented natively. Native mode must fail clearly on unsupported routes rather than silently delegating.

## FB2 Stage 2 invariants

For FB2 → FB2, regression validation checks counts of body, section, title, subtitle, paragraph, image and binary elements. The real sample `Kovalchuk_Tehnomagiya_RuLit_Net_1.fb2` passed the integration check with identical counts before and after native round-trip:

- body: 1
- section: 5
- title: 5
- subtitle: 8
- p: 13,475
- image: 1
- binary: 1

Counts do not prove every semantic detail is preserved; they are baseline structural regression checks. Future tests must additionally compare text, attributes, links, binary payloads and metadata.


## Stage 2.1: EPUB

The native EPUB adapter reads the OCF ZIP container, locates the package document through `META-INF/container.xml`, reads OPF metadata/manifest/spine, then parses the XHTML documents in spine order. EPUB 2 NCX and EPUB 3 navigation resources are recognized as package resources; current export regenerates navigation from semantic title/headings.

EPUB 2 output uses an OPF 2 package and NCX. EPUB 3 output uses an OPF 3 package, Navigation Document and `dcterms:modified`. The ZIP `mimetype` entry is first and uncompressed. Import rejects unsafe member paths and packages exceeding configured uncompressed size limits.

Cross-format FB2-to-EPUB mapping keeps `title`, `subtitle`, `empty-line`, image and selected inline semantics using `data-einkxt-fb2-tag` markers. These markers are removed when exporting back to FB2. The markers are a compatibility aid, not a substitute for the native EPUB semantic structure.

Current EPUB boundaries: source spine items remain separate ordered bodies and output XHTML files, and supported hierarchical navigation is retained or reconstructed from heading depth. Resolvable cross-spine links are rewritten to generated chapter paths. CSS is retained but not pruned or fully rewritten; links whose target cannot be resolved are left unchanged and reported by the navigation audit.

## PDF OCR

The PDF importer uses selectable text where available and can OCR scanned or nearly empty pages with Tesseract. `pdf_ocr_mode` accepts `off`, `auto` (default) or `all`; `pdf_ocr_language` is a `+`-joined list of Tesseract model codes and `pdf_ocr_dpi` is clamped to 150–600. OCR uses PDFium page rendering and a system Tesseract executable. The PDF importer bounds source bytes, page count, rendered page pixels, OCR page count, aggregate text and per-page execution time. Native OCR does not preserve the page’s scan image or layout in the `BookDocument`; recognized text enters the normal book conversion pipeline.
