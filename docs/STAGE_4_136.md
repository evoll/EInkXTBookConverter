# Stage 4.136 — FictionBook ZIP variants and FB3 package support

## Scope

Restore support for compressed FictionBook 2 and FictionBook 3 variants across the native converter and user interfaces.

## FB2 ZIP

- Import .fb2.zip and .fbz by reading the single enclosed FB2 document without extracting archive paths.
- Export .fb2.zip with a canonical book.fb2 member.
- Enforce ZIP member, size, path, compression and symbolic-link checks.

## FB3

- Import FB3 OPC ZIP packages, including .fb3.zip wrappers that contain a nested .fb3 package.
- Read description/body parts and image relationship targets; retain metadata and linked image resources in the format-neutral model.
- Export FB3 and FB3 ZIP packages with description/body parts, OPC relationships, content types and embedded resources.

## Integration

- Native conversion dispatcher and compound-extension handling.
- CLI --analyze.
- Desktop output format choices.
- Web API and local browser input/output controls.

## Validation

Full GitHub Actions run 46868688382 passed for commit e19af80cd20d360fd80f91dbc2b881898cf250f0: 441 tests passed, 1 skipped; browser-level FB2 ZIP, FB3 and FB3.zip round-trips passed, along with web smoke, release archive checks, and all Windows/Linux/macOS bundles.

## Version

Package version: 0.4.98.
