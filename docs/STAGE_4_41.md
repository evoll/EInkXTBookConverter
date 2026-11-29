# Stage 4.41 — GFM conformance fixes

Complete Stage 4.40 report retrieved from Actions run 46285912772. Audit valid; all 42 failure details present. CommonMark 652/652, GFM core 641/670, GFM extensions 17/30. Pinned upstream revisions: CommonMark 0.31.2 (9103e341a973013013bb1a80e13567007c5cef6f); cmark-gfm 0.29.0.gfm.13 (587a12bb54d95ac37241377e6ddc93ea0e45439b).

## Classification and changes
- Core HTML cases 140, 141, 142, 145, 147: intentional tagfilter/security difference; raw script/style blocks are escaped.
- Core case 199 and extension case 6: table alignment serialization corrected.
- Core cases 398, 426, 434, 435, 436, 473, 474, 475, 477: residual emphasis delimiter algorithm differences.
- Core 491 and extension 17: strikethrough output corrected to <del>; extension 18 complex tilde runs remain.
- Core 610, 616: invalid angle-autolink partial links corrected.
- Core 619, 620: runner now uses CommonMark mode for the core Autolinks section.
- Core 621–628, 631 and extension 19, 26, 27: autolinks improved; new CI needed for exact outcome.
- Extension 20: fixture includes upstream <ignore> sentinel.
- Extension 23, 24: project footnote preprocessor emits semantic EPUB-style references/backlinks, unlike cmark-gfm's HTML.
- Extension 25: hostile footnote label remains deliberately handled with generated safe IDs.
- Extension 28–30: renderer no longer adds project-only task classes/data attributes; importer still retains semantic task state.

GFM renderer compatibility added for <del>, align attributes and standard checkbox HTML. Autolinks cover www/http, FTP, mailto, XMPP, short email TLDs, URL normalization and punctuation trimming. Added runner control for disabling literal autolinks and regression tests.

Version 0.4.41. Local pytest: 236 passed. Updated upstream totals await GitHub Actions.
