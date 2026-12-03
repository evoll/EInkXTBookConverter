## Stage 4.124 — verify Windows release artifact separation

- Add a packaging integration regression test that runs the Windows packaging entry point with mocked installer compilation.
- Verify that the portable ZIP and the standalone installer are both produced as distinct release assets.
- Inspect the actual ZIP produced by the entry point and confirm it contains the executable and `data/` runtime but no installer executable.
- Package/runtime/README version: 0.4.86.

Validation: regression test committed; CI execution is pending.