## Stage 4.125 — portable ZIP Unix metadata regression coverage

- Add a POSIX regression test for `zip_bundle()` confirming executable permission bits survive archive creation.
- Verify symbolic links are stored as symbolic-link entries with their link target text, rather than dereferenced into regular files.
- Package/runtime/README version: 0.4.87.

Validation: regression test committed; CI execution is pending.