# Stage 4.18 — FB2 chapter titles in Markdown export

FB2 represents a chapter title structurally as a `title` node, commonly containing one or more paragraph nodes. The Markdown exporter previously treated that node as an unknown tag and emitted it as raw HTML/XML (`<title>…</title>`), which is not the intended Markdown representation and can be interpreted as an HTML document title by renderers.

The exporter now maps each paragraph in an FB2 structural title to a level-two Markdown heading (`##`). Inline emphasis, strong text, and other supported inline nodes are rendered through the existing Markdown inline serializer. Non-Markdown output behavior is unchanged.

## Validation

- Regression test for a chapter title with inline bold formatting.
- End-to-end Markdown → FB2 → Markdown regression test.
- The full local test suite and web/Node checks are run for this stage.
