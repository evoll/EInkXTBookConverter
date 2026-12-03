# Stage 4.106 — unified Xteink profile name and browser chapter analysis

## Device profile label
- Renamed the consolidated X4 profile to **Xteink X4-X4 Pro** in Desktop and GitHub Pages.
- The serialized profile remains x4; prior X4 Classic, X4 Pro and CrossPoint settings still migrate to the shared profile.

## Browser chapter structure controls
- Added a configurable long-chapter word threshold (default 8,000) and a toggle for split recommendations.
- After conversion preparation, the local browser analyzer counts words in each chapter and reports chapters at or above the threshold and lists existing subheadings as candidate split points.
- This is advisory only: it does not automatically split chapters or alter source content. Existing heading-based chapter splitting remains controlled separately.
- Settings persist in localStorage and are passed to the browser conversion routine.
- Added a Playwright regression for a 125-word chapter with a 100-word threshold.

## Validation
- The previous CI run passed the Python test, desktop smoke, web smoke, package smoke, Markdown conformance and most platform bundle jobs; browser integration failed because Playwright's inner_text() returned an empty string for a select-option node in the test assertion. The assertion was corrected to read the option's DOM textContent.
- CI for Stage 4.106 is pending. No new test pass is claimed.
