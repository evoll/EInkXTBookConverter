# Stage 4.161 — browser srcset tokenization correction

## Root cause

The browser srcset tokenizer used an over-escaped whitespace regular expression. It searched for the literal characters backslash and s instead of whitespace, so a complete srcset attribute could be treated as one URL token. The audit therefore missed the local URL after a data-URL candidate, and the repair path never received a corresponding proposal.

## Changes

- Correct both whitespace checks in the browser tokenizer.
- Preserve data URL commas, URL token spans, and width/density descriptors.
- Keep repairs limited to the exact selected candidate URL.
- Update the browser integration fixture's expected counts: six missing references, five unique suggestions, and one ambiguous suggestion.

## Validation

GitHub Actions validation pending for package version 0.4.121.
