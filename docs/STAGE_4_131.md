# Stage 4.131 — release ZIP directory-entry consistency

## Scope

Reject inconsistent or malformed directory entries in release ZIPs and ensure their payloads cannot bypass archive size and CRC checks.

## Changes

- Reject a directory-name entry whose Unix mode indicates a regular file.
- Reject directory entries with non-empty payloads.
- Count declared directory entry bytes toward archive size limits.
- Stream every ZIP member for actual decompressed size and CRC validation instead of skipping entries named as directories.
- Add tests for directory name/mode mismatch and directory payload data.

## Validation

Regression tests have been added. CI validation is pending.

## Version

Package version: `0.4.93`.
