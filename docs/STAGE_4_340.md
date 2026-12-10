## Stage 4.340 — stabilize Desktop reference proportions in collapsed and expanded settings

- Keep the Desktop book queue and lower settings region close to the supplied reference's 4:3 vertical split at startup and common window sizes.
- Prevent the hidden advanced-settings form from inflating the collapsed settings pane through the QScrollArea content-derived size hint by using an ignored vertical size policy.
- Install the central widget before applying initial splitter sizes so the ratio is applied against an active layout.
- Preserve user drag-resizing, the 190 px settings minimum, scrollable advanced options and the fixed output/advanced-toggle/footer positions in both collapsed and expanded states.
- Add Qt regression checks for the 4:3 pane ratio, collapsed advanced-scroll size policy and common window geometries.
- Keep package version 0.4.256; synchronize the project stage to 4.340 and Android build number to 4340. GitHub Pages KFX remains disabled.
- Automated Python, Desktop Qt, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and Pages validation is required before merge.
- Manual Windows high-DPI visual verification remains outstanding.

