# Native TXT and Markdown

## TXT import

`import_txt(path, encoding="auto", line_mode="paragraphs")` supports:

- BOM detection for UTF-8, UTF-16 and UTF-32.
- Strict UTF-8 detection when no BOM is present.
- Deterministic legacy fallback order: Windows-1251, Windows-1252, ISO-8859-1.
- Explicit codec override, e.g. `encoding="cp1251"` or `encoding="utf-8"`. Unknown codec names and decoding errors for an explicitly selected codec are surfaced.
- `line_mode="paragraphs"` (default): blank-line-separated paragraphs; wrapped lines within a paragraph are joined with spaces.
- `line_mode="lines"`: each non-empty source line becomes a separate paragraph.

The importer records the selected codec, line mode and paragraph-detection strategy in `BookDocument.properties` as `text_encoding`, `txt_line_mode` and `paragraph_detection`. Paragraph detection supports automatic/blank-line boundaries, one paragraph per non-empty line, or treating the entire input as one paragraph. Auto-detection of legacy single-byte encodings is inherently ambiguous when the byte stream is valid in more than one code page; select an explicit encoding when the result is incorrect.

## Markdown import

The importer uses `markdown-it-py`'s CommonMark parser, not a regular-expression Markdown parser. The currently implemented GFM import features are tables, strikethrough, task lists, autolink literals (HTTP(S), `www` and email), and the GFM raw-HTML tag filter. The parser also handles fenced code, nested lists, reference links, blockquotes, escaped punctuation and nested inline emphasis.

## Markdown export limitations

The exporter maps supported semantic nodes back to Markdown and retains GFM task status and table alignment. Conversion through `BookDocument` can still be lossy for source constructs not represented in the model (for example, some raw HTML attributes, original reference-link definitions, exact source formatting, and extension-specific syntax). It is not a byte-preserving Markdown editor.

## GFM autolink literal checks

The native Markdown importer recognizes HTTP(S) URL literals, `www.` host
literals, and email literals in ordinary text. Scheme and host matching is
case-insensitive; original display text is retained. Trailing punctuation
such as commas and sentence periods is not included in the link, and balanced
parentheses inside a URL are retained. Inline code and existing Markdown links
are not linkified a second time. This is a focused behavior test set, not a
claim that the complete upstream GFM specification suite has been run.

## GitHub-style Markdown footnotes

The native Markdown adapter supports `[^label]` references and `[^label]: definition` blocks with indented continuation lines. Labels are matched case-insensitively after whitespace normalization. References are modeled as noteref anchors and definitions as footnote nodes with backlinks; Markdown export restores the syntax, and EPUB/FB2 round-trips preserve the semantic IDs and links. Footnotes are a GitHub-style extension, not CommonMark core. References inside note definitions are resolved transitively, including cyclic dependencies (each definition is processed once). Definition extraction supports arbitrarily nested blockquote, list and mixed container paths, while respecting continuation indentation and sibling-list boundaries. Fenced, indented and inline code are excluded from extraction and reference rewriting; fenced-code state is scoped to its blockquote/list container so an unclosed nested fence does not hide following top-level content. Focused tests cover nested/mixed containers and Markdown/EPUB/FB2 semantic round trips. This is a tested project implementation of GitHub-style footnotes, not a claim of complete GFM footnote grammar or byte-preserving source round trips.

Browser Markdown conversion preserves fenced code language and blank lines, nested lists, ordered-list starts, hard breaks and simple table alignment. Literal punctuation and inline code delimiters are escaped on export. The browser uses the bundled markdown-it parser for CommonMark, tables, strikethrough and autolinks. Raw HTML is disabled. Native-only extensions such as footnotes and task-list state are not guaranteed in the browser.

## Markdown front matter

The native converter recognizes YAML front matter at the beginning of a
Markdown file when it contains supported book metadata. Supported fields include
`title`, `author`/`authors`, `language`/`lang`, identifiers, subjects,
description, publisher, date and series fields. String values remain strings,
including dates and identifiers with leading zeroes. A native Markdown round trip
preserves the recognized fields. Unknown fields are not exported.

The parser rejects YAML tags, anchors and aliases and limits the header size
and token count. Unrecognized or invalid headers remain in the document text.
The browser recognizes a simple subset of YAML scalar fields and lists. Complex
headers remain text in the browser. Android does not yet interpret front matter.
