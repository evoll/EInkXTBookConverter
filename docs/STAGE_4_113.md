## Stage 4.113 — preserve DOCX hyperlinks and local bookmarks in browser export

The browser DOCX writer now emits external hyperlink relationships for HTTP(S) and mailto targets. Same-document fragment links become Word anchor hyperlinks, and elements with matching HTML IDs receive bookmark start/end markers after any paragraph properties and inside paragraph boundaries, as required by OOXML. Inline styles remain recursively propagated through hyperlink content.

Browser integration verifies the external relationship target, hyperlink relationship reference, fragment anchor and bookmark name.

Package version: 0.4.75.
