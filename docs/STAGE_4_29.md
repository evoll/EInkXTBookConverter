# Stage 4.29 — Native GitHub-style Markdown footnotes

## Scope

Implemented the GitHub-style footnote extension in the native Markdown importer and exporter. Footnotes are not part of CommonMark core; this implementation does not change the pinned upstream CommonMark/GFM conformance claim.

## Behavior

- Recognizes `[^label]` references and top-level `[^label]: definition` definitions.
- Labels are matched case-insensitively with repeated whitespace normalized; the spelling from the first definition is retained for export.
- Supports indented continuation lines in a definition.
- Generates stable note IDs and distinct IDs for repeated references.
- Stores references as semantic noteref anchors and definitions as semantic footnote nodes, with explicit backlinks.
- Markdown export emits footnote syntax again; EPUB/FB2 retain IDs, noteref/footnote roles, and backlink relationships.
- Does not parse reference/definition syntax inside fenced, indented, or inline code.
- Warns about undefined references and duplicate definitions. Definitions without references are omitted.

## Known limitations

- Nested footnote references inside a footnote definition are not expanded recursively.
- Footnote definitions nested inside blockquotes or list containers are not recognized by the top-level definition scanner.
- Exact source whitespace and original reference numbering are normalized; semantic links and labels are preserved.
- FB2 has no native footnote element. The converter preserves the EPUB semantics and IDs as FB2 attributes; validate generated FB2 with the target reader if strict schema interoperability is required.

## Tests

- Multiple references to one note.
- Case-insensitive labels and inline formatting in definitions.
- Code-span/fenced-code exclusion and undefined-reference diagnostics.
- Markdown round-trip.
- EPUB and FB2 import/export round-trip with backlink audit.
