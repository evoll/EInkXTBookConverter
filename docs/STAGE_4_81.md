# Stage 4.81 — KEPUB conversion integrity

## Changes
- Removed the exception that skipped native post-export chapter/body-count validation for `.kepub.epub` outputs.
- KEPUB output is now checked through the same native re-import validation as ordinary EPUB output. Invalid output is deleted and conversion raises a structural validation error.
- Added regression coverage for a re-imported KEPUB missing a chapter, plus a successful native FB2-to-KEPUB pipeline.
- Covered both `.kepub.epub` and `.kepub` destination naming conventions.
- Strengthened KEPUB tests to assert exact per-chapter text preservation, chunk length bounds, and preservation of actual newline characters inside protected `pre` content.

## Validation status
- GitHub Actions validation is pending. This stage must not be considered release-ready until the full Python, browser integration, Markdown conformance, desktop/web smoke, package, release archive, and platform bundle workflows pass on the same final commit.

## Scope
This stage improves conversion integrity. It does not claim complete proprietary Kobo KEPUB conformance or physical-device validation.
