# Stage 4.140 — FB3 publisher and identifier round-trip

## Changes

- Read the FB3 document-info identifier into the shared metadata identifiers list.
- Write publisher metadata through the FB3 paper-publish-info title element.
- Write a stable document identifier, preferring a preserved source document-info ID and otherwise using the first metadata identifier.
- Add importer and export/import round-trip tests.

## Validation

Automated GitHub Actions validation pending.

## Version

Package version: 0.4.102.