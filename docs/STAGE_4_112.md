## Stage 4.112 — preserve nested inline styles in browser DOCX export

The browser DOCX writer previously converted each strong/emphasis/strikethrough node to a single run using its text content, which discarded nested inline formatting. The writer now recursively propagates run properties so a nested italic phrase inside bold text receives both properties, and nested strike-through retains its inherited bold state.

Browser integration creates DOCX from explicitly nested HTML formatting and inspects OOXML run properties for the expected combinations.

Package version: 0.4.74.
