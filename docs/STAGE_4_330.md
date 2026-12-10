## Stage 4.330 — test desktop splitter sizing across common window geometries

- Extend the Qt desktop UI regression suite to exercise the book-list/settings splitter at 800×600, 1024×768, 1366×768 and 1920×1080 window sizes.
- Verify the list remains usable, the settings pane respects its 190 px minimum, neither pane is collapsible, and dragging the splitter expands and contracts the settings pane without violating the minimum.
- Keep the Stage 4.312 2:1 initial splitter proportions and 8 px handle unchanged; this stage adds automated geometry coverage rather than changing layout behavior.
- Preserve the existing manual Windows Desktop verification item; offscreen Qt tests do not replace testing on physical Windows displays and high-DPI configurations.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.248, Stage 4.330 / Android build 4330; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit tests, Android APK/emulator smoke, browser integration, Desktop bundle and GitHub Pages validation is required before merge.

