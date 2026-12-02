# Stage 4.153 — actionable EPUB resource repair proposals

## Changes
- Expose missing CSS and content resource repair suggestions in the shared cleanup properties and CLI `--analyze` JSON report.
- Retain exact source location, attribute, original URL, proposed replacement, candidate set and reason.
- Keep proposals advisory and read-only; no references or package resources are modified during analysis.
- Add regression coverage for unique CSS/content filename matches and source immutability.
- Package version 0.4.113; CI validation pending.
