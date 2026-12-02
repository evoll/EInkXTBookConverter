# Stage 4.156 — interactive ambiguous resource repair

## Changes

- Desktop audit now offers an explicit candidate picker for each ambiguous CSS/content resource suggestion.
- GitHub Pages renders candidate selectors using DOM APIs and text nodes; no candidate is selected by default.
- Unique suggestions remain available as before; ambiguous suggestions are skipped unless the user chooses one.
- The browser repair API accepts only exact approval records that match a current ambiguous audit result and one of its listed package paths.
- The repair function performs a fresh audit before applying unique and explicitly selected ambiguous proposals.

## Regression coverage

Browser integration selects one of two same-basename image resources and verifies that the repaired XHTML points to the chosen resource. Existing ZIP CRC and round-trip checks remain in place.

## Validation

Pending GitHub Actions for package version 0.4.116.
