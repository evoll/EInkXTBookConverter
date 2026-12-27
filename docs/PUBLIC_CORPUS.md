# Public-book smoke tests

The opt-in native smoke test downloads four Project Gutenberg EPUB editions:
[Alice's Adventures in Wonderland](https://www.gutenberg.org/ebooks/11),
[Pride and Prejudice](https://www.gutenberg.org/ebooks/1342),
[Three Hundred Aesop's Fables](https://www.gutenberg.org/ebooks/21), and
[War and Peace](https://www.gutenberg.org/ebooks/2600).

Project Gutenberg identifies its collection primarily according to US copyright
law. Check local law and the [Gutenberg license](https://www.gutenberg.org/policy/license.html)
before redistributing editions. The repository contains only source IDs and
SHA-256 hashes, not the books. The downloaded editions retain their notices.

From an installed development environment run

```sh
python tools/corpus_smoke.py --download --cache /path/to/cache --report /path/to/report.json
python tools/corpus_smoke.py --cache /path/to/cache
```

The first command downloads missing editions over HTTPS, retries transient HTTP and
interrupted-download failures, limits each download
to 32 MiB and verifies its pinned hash. A changed upstream edition fails the
check and requires review before updating the manifest. The second command
uses only the cache. Neither command modifies source books. Temporary
conversions are removed after the run. The report records failures and elapsed
time without including book text.

Each EPUB is converted to FB2, FB2.zip, FB3, FB3.zip and EPUB with cleanup
enabled and disabled. All FictionBook outputs are converted back to EPUB.
The report compares non-whitespace text, title, authors and the SHA-256 hashes
of distinct source images, including the cover. Native conversion also performs
its structural and text validation. Image placement, link targets, styling and
visual fidelity require separate checks. Android and browser parity are outside
this native corpus test.
The extended corpus below adds Russian TXT editions and public DOCX/PDF
format fixtures. Use the [public release checklist](PUBLIC_RELEASE.md) for
the remaining acceptance checks.

## Russian and multi-format sources

Run the extended native corpus with

```sh
python -m pip install -e ".[kfx]"
python tools/extended_corpus_smoke.py --download --diagnostics --cache /path/to/cache --report /path/to/extended.json
```

Omit `--download` to use the verified cache. The manifest
`tests/corpus/extended_sources.json` pins source files and archives by SHA-256.
Downloads are limited to 64 MiB per file. A changed upstream edition fails
verification. The sources are

- [RusLit](https://github.com/d0rj/RusLit) supplies Russian originals by
  Dostoevsky, Pushkin and Tolstoy in TXT. Review local copyright rules and
  editorial material before redistribution.
- [sample_reading_media](https://github.com/clach04/sample_reading_media)
  supplies LGPL-licensed generated format samples for DOCX, ODT, PDF, RTF,
  FB2, FB2.zip, EPUB, HTML, Markdown and TXT. These are small format fixtures,
  not independently published books.
- [Standard Ebooks](https://standardebooks.org/ebooks/jane-austen/pride-and-prejudice)
  supplies public-domain US editions of Pride and Prejudice in EPUB, KEPUB
  and DRM-free AZW3, plus Castle Rackrent in EPUB with endnotes. See its [copyright statement](https://standardebooks.org/about).

No downloaded books are committed. The Russian text is also used to generate
and reimport EPUB 2/3, KEPUB, FictionBook, Kindle and office formats. Generated
files exercise our writers and readers and do not replace independent samples.
The report compares non-whitespace text, available title and authors, and
distinct image hashes after import. A missing source title or author is marked
as unchecked. It does not measure image placement, links, notes, typography
or visual fidelity. The optional diagnostic routes for PDF, KFX and Markdown
report mismatches without failing the main check. PDF preserves explicit title headings, KFX uses the optional ebook-rs engine,
and Markdown does not retain all metadata. Filename-derived titles are kept
as PDF metadata without being inserted into the body. Inspect these results separately. The workflow is manually
triggered under **Public book corpus** or by a main commit containing
`[public-corpus]`. Ordinary pushes skip the corpus job. It uploads JSON reports. The combined
summary lists optional diagnostic failures separately from required checks.

Physical Android tests, browser-specific checks, scanned PDFs and OCR remain
separate acceptance tasks.


## Navigation and notes

```sh
python tools/navigation_corpus_smoke.py --download --cache /path/to/cache --report /path/to/navigation.json
```

This checks internal link resolution and explicit note/reference/backlink
relationships for four Gutenberg editions and Standard Ebooks' Castle Rackrent.
Each source is converted to EPUB, FB2 and FB3.zip with cleanup on and off,
then returned to EPUB. The report compares link counts and note identities
against the source. It does not validate visual layout or external URLs.


## Browser navigation

Run with Playwright and its Chromium browser installed

```sh
python -m pip install playwright
python -m playwright install chromium
python tools/browser_navigation_corpus.py --download --fictionbook-diagnostics --cache /path/to/cache --report /path/to/browser-navigation.json
```

This checks the pinned Standard Ebooks EPUB and KEPUB editions through browser-local
EPUB 3 export. Castle Rackrent must contain 50 explicit notes and backlinks.
The optional FictionBook round trips check note and backlink counts and
fragment issues through FB2 and FB3.zip. With this option, regressions also
fail the check. The check does not compare visual layout or every link identity.

## Independent DOCX and PDF acceptance

The extended manifest includes two DOCX examples from
[docx-a11y](https://github.com/ThirstyHead/docx-a11y) (MIT repository license)
and a two-column PDF from [Sample-PDF-files](https://github.com/fynepdf/Sample-PDF-files)
(CC0). Downloads are hash-verified and are not committed. The DOCX checks
require tables and images in the imported source. The PDF check requires
extractable text. These are sample documents, not a substitute for review of
arbitrary production files.

Run just these sources with

```sh
python tools/extended_corpus_smoke.py --download --cache /path/to/cache \
  --id bread-docx --id bread-accessibility-docx --id two-column-pdf \
  --report /path/to/office-pdf.json
```

For visual review of a local PDF, install the `pdf-ocr` extra and run

```sh
python tools/render_conversion_review.py input.pdf --output new-review-directory --pages 6
```

Open `index.html` in the output directory. It compares rendered source pages
with PDF pages produced through EPUB reflow. Page counts and images can
differ. The report does not assign a visual-fidelity score. The source remains
unchanged. Review links, notes, reading order and tables manually.

Stages 4.615–4.617: inspected both pages of the pinned two-column PDF reflow and
the two pinned DOCX samples through EPUB to PDF. Visual paragraph spacing and
raster inclusion improved; PDF footer text is retained, simple tables render as grids while merged-cell
tables remain linearized, and the original DOCX rendering was not compared in Microsoft Word
or LibreOffice. Stage 4.619: the pinned merged-cell DOCX reflow now displays a grid with a vertically merged notes cell; its rendered first page was inspected. This is partial visual acceptance, not full layout parity.

Stage 4.626: inspected all four generated pages from direct native DOCX-to-PDF conversion of the two pinned bread samples. Images, both rectangular/merged tables and all numbered instructions are visible, without clipped text in these pages. Metadata titles can repeat the source heading or expose a filename fallback; this remains a separate layout issue. Original DOCX rendering was not compared on this pass.

Stage 4.627: rendered both DOCX samples again; each has one visible source heading, and the filename fallback is no longer printed. Inspected both revised first pages; image and table remain visible and numbered items continue in reading order.

## Native PDF navigation

Stage 4.629: the five A4 conversions and an additional Castle Rackrent A6 conversion produced 1,431 internal annotations in total, with zero invalid page references, out-of-page annotation rectangles or destination coordinates. This checks geometric validity, not complete visual or semantic equivalence. Visual comparison of the A6 chapter and linked first endnote before and after the margin change shows a wider text column and readable underlined reference. The same source takes 222 pages instead of 377.

Stage 4.623 adds an independent PDF destination check on the four pinned
Gutenberg EPUBs and Standard Ebooks Castle Rackrent. Run it against the
already verified caches:

```sh
python tools/pdf_navigation_corpus.py --gutenberg-cache /path/to/corpus   --extended-cache /path/to/extended-corpus --report pdf-navigation-report.json
```

The check requires the source's pinned minimum resolved links and at least
as many PDF internal annotations, with every destination referencing an
actual output page. A wrapped or nested link can generate multiple annotations;
this does not prove that every link has the right semantic target. Targeted
regression fixtures also verify exact destination pages, scoped IDs, and
footnote backlinks. Manual reader and layout verification remains separate.

## Combined acceptance summary

After producing the four reports, validate coverage and summarize failures with

```sh
python tools/summarize_corpus_reports.py \
  --corpus corpus-report.json --extended extended-report.json \
  --navigation navigation-report.json --browser-navigation browser-navigation-report.json \
  --report corpus-summary.json
```

The summary checks pinned book IDs, required conversion routes and browser
FictionBook diagnostics. Optional diagnostic conversions do not fail the
summary. The command exits unsuccessfully for missing reports, incomplete
coverage or failed required checks. The public corpus workflow uploads the
summary with the individual reports.

The extended corpus also checks selected DOCX and PDF inputs through MOBI6 and KF8.
Use `--kindleunpack` with `tools/extended_corpus_smoke.py` and install
`mobi==0.4.1` to validate extraction with the independent KindleUnpack reader.
This check supplements native round-trip comparisons.
