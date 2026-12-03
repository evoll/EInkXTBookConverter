# Stage 4.26 — Markdown ↔ EPUB/FB2 resource and link round-trip audit

This stage closes several connected resource-flow gaps across the native text-format adapters.

## Markdown import

- Relative local hyperlinks to downloadable files are resolved against the Markdown file's directory and embedded in `BookDocument.resources`, in the same way as local images.
- Query strings and fragments are retained in the node URL while the resource bytes are stored under the path-only key.
- Remote, data, absolute, fragment-only, HTML/XHTML, and Markdown document links are not fetched or packaged as opaque files.
- The resolved local target must remain inside the Markdown source directory. Parent traversal and symlink escapes are rejected with diagnostics.

## EPUB export/import

- EPUB export maps both `href` and `src` resource references to package-relative manifest paths, preserving query and fragment suffixes.
- EPUB import normalizes relative links to manifest resources so the common model can identify and re-export the resource bytes.
- Relative links to XHTML spine documents remain in their original chapter-relative form; this is required for the consolidated Markdown exporter to resolve them against the source chapter directory.
- Internal spine navigation and resource links are tested together in real import/export paths.

## FB2 and Markdown

- FB2 `<image href="#binary-id">` resources are normalized to Markdown image syntax during Markdown export.
- Embedded FB2 image bytes are copied into the Markdown sibling resource folder.
- The source model is not mutated by Markdown export.
- Markdown → FB2 → Markdown image-resource round-trip tests verify that the binary payload remains intact.

## Validation

- Python: 163 tests passed.
- Node.js ZIP-security and repair-report tests: 17 passed.
- Python compileall and JavaScript syntax checks passed.

This stage does not claim full CommonMark/GFM upstream conformance. The upstream fixture runner still requires a network-enabled run and review of its complete report.
