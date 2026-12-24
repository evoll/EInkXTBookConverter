# EPUB navigation audit

The browser audit is read-only and runs locally on the selected EPUB.

It checks:
- EPUB 3 manifest items marked `properties="nav"`, including duplicate nav declarations and missing nav documents;
- TOC anchors in EPUB 3 navigation XHTML;
- EPUB 2 NCX referenced by the spine `toc` attribute (or the NCX media type fallback);
- navigation target file existence and fragment IDs (`id` and legacy `name`);
- XHTML navigation destinations that are not present in the package spine.

External URLs and non-hierarchical schemes are ignored. A missing file, missing fragment, malformed navigation document, or destination outside the spine is reported; the audit does not edit the EPUB. Fragment-only links are resolved against the current navigation document.

This is an EPUB navigation consistency check, not a complete EPUBCheck replacement. It does not validate all EPUB accessibility, metadata, CSS, scripting, or specification conformance rules.

Web and offline Android also check explicit footnotes, noterefs and backlinks.
IDs are scoped to their XHTML document. Relative cross-document targets are
resolved before comparing references and backlinks. The audit reports missing
or ambiguous fragments and unmatched note relationships.
