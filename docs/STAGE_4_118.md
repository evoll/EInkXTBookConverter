## Stage 4.118 — single-pass browser DOCX table cell rendering

The DOCX renderer now handles `td` and `th` nodes before eagerly rendering generic children. This prevents table cell contents from being rendered twice and avoids duplicate side effects such as consuming DrawingML image IDs for discarded output. Multi-paragraph cells and bold table headers remain supported.

Package version: 0.4.80.
