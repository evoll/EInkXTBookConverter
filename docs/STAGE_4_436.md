# Stage 4.436 — enforce reader image profile dimensions

- Use each built-in profile's maximum width and height when native image optimization is called without an explicit `max_side`.
- Retain the caller-provided square `max_side` override for custom limits.
- Cover generic, Xteink X4/X3, Metalio, Kobo, PocketBook and Kindle profiles, plus legacy X4 aliases, in regression coverage.
- Synchronize package version 0.4.436, web stage 4.436 and Android build 4436.

## Validation

- Regression coverage added; CI validation is pending.
