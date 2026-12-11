## Stage 4.350 — label Android app-bar overflow actions for accessibility

- Add localized tooltips to the Android app-bar overflow menu so its icon-only entry point has a meaningful screen-reader label in Russian and English.
- Disable the overflow menu's Clear list item while a conversion is running, matching the action's existing busy-state guard instead of presenting a misleading enabled command.
- Add Flutter widget regression coverage for the localized overflow-menu tooltip and menu-item enabled state.
- Keep package version 0.4.256; synchronize the project stage to 4.350 and Android build number to 4350. Refresh browser cache keys and retain GitHub Pages KFX disabled.
- Run Flutter analysis/unit tests, Android APK signing and emulator smoke, Python, browser integration, Desktop bundle, Markdown conformance and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

