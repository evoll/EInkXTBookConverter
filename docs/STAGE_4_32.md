# Stage 4.32 — native ATX heading attributes

## Scope

Add semantic support for the common trailing heading-attribute syntax used by Markdown extensions, while keeping the feature explicitly outside CommonMark/GFM core.

## Implemented

- ATX headings accept `{#id .class key="value"}` trailing attribute lists.
- ID, class and safe key/value attributes are stored on the heading node.
- Markdown export serializes attributes in deterministic order and retains links targeting the IDs.
- EPUB round-trip retains attributes on XHTML headings.
- FB2 round-trip retains supported attributes on its structural `<title>` element; Markdown export restores the heading-attribute syntax.
- Event-handler attributes and `style` are rejected. Malformed or duplicate attribute syntax is left in the visible heading text rather than partially applied.
- Fenced and indented code examples are not transformed.

## Limits

- Only ATX headings are covered; Setext headings and headings inside blockquote/list containers are not transformed.
- This is a project extension, not CommonMark or GFM syntax.
- The full pinned upstream CommonMark/GFM suite remains unrun locally and is still a release gate.

## Validation

- Python: 187 passed.
- Node.js: 17 passed.
- `compileall` and JavaScript syntax checks passed.
- ZIP integrity checked after packaging.
