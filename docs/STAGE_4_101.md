# Stage 4.101 — nested blockquote/list footnote definitions

## Scope
Cover GitHub-style footnote definitions placed in a list nested inside a
blockquote, including an indented continuation line.

## Changes
- Add an end-to-end importer/exporter regression for a reference in a quoted
  list item and its definition in a nested list item.
- Assert the note, noteref, definition label and continuation text survive
  Markdown import and export.
- Correct docs/TEXT_FORMATS.md: nested note references and common container
  definitions are implemented; the previous limitation statement was stale.
- Package version advanced to 0.4.63.

## Validation
The regression and documentation updates are committed. The connected GitHub
status/run queries have not exposed a workflow result for recent commits; no
test execution or CI success is claimed.
