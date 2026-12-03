## Stage 4.109 — EPUB navigation fallback correctness

The browser importer previously treated every link in an EPUB 3 navigation document as a TOC link when the document had no `epub:type="toc"` nav. This could incorrectly turn landmarks or page-list links into chapter navigation.

The importer now collects links only from a recognized TOC nav. If none exists, the NCX navigation map remains the fallback for source labels and hierarchy. The regression fixture includes EPUB 3 landmarks and page-list entries plus a valid NCX TOC, and asserts that the exported navigation retains the NCX editorial label without importing landmark/page labels.

Package version: 0.4.71.
