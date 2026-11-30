# Stage 4.59 — complete PalmDOC expansion-bound coverage

## Finding
The Stage 4.58 output budget was checked for literal runs, back-reference copies and ordinary bytes. Review found two token classes that append output but did not yet check the budget: the zero-byte token and the PalmDOC space-plus-character token.

## Fix
Both token classes now enforce the same maximum decoded output length immediately after appending.

## Regression coverage
Parameterized tests verify that each token raises `MobiImportError` when its expansion exceeds the configured limit.
