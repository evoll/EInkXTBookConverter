## Stage 4.339 — align Desktop layout and Android launcher identity

- Match the Desktop vertical splitter to the supplied reference: the book queue and lower settings region start at equal proportions, while the output-format row, advanced-settings toggle and conversion footer retain their positions.
- Preserve the resizable splitter, minimum settings height, scrollable advanced settings and footer outside the advanced-settings scroll area in both collapsed and expanded states.
- Replace Android's green launcher artwork with the same dark document-and-arrow visual identity used by the Desktop SVG, including the matching navy, paper, slate, teal and blue palette for legacy and adaptive launcher assets.
- Add regression coverage for the reference splitter proportions, control visibility in both advanced-settings states and Android icon palette/shape contracts.
- Keep package version 0.4.256; advance the synchronized project stage to 4.339 and Android build number to 4339. GitHub Pages KFX remains disabled.
- Automated Python, Desktop Qt, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android launcher rendering and manual Windows high-DPI layout verification remain manual validation items.

