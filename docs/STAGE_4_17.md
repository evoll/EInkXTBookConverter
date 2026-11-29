# Stage 4.17 — inferred TXT filename title

TXT import uses the filename stem as book metadata so a converted ebook has a useful title. That value is inferred metadata, not text from the source file.

The importer now sets `book.properties["title_inferred_from_filename"] = True`. Plain-text and Markdown renderers omit that inferred value from the rendered body. Explicit metadata titles are still emitted where the exporter normally includes them.

This change prevents:

- TXT → TXT from adding the input filename as a new first paragraph;
- TXT → Markdown from adding an artificial `# filename` heading.

It does not remove the inferred title from the document metadata, so conversion from TXT to an ebook format can still use it as the ebook title.

## Validation

- TXT → TXT through the native conversion dispatcher: source body preserved without filename injection.
- TXT → Markdown: no synthetic filename heading.
- Explicit ebook title → TXT: title remains present.
- Full local Python suite: 138 passed.
- Node.js ZIP/report suite: 17 passed.
- `compileall` and JavaScript syntax checks passed.
