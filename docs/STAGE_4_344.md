## Stage 4.344 — expose Android tab state to accessibility services

- Give the Converter and Settings tabs explicit semantic labels, button roles and selected-state announcements.
- Keep the visible tab layout and touch behavior unchanged; avoid duplicate semantics from nested InkWell labels.
- Extend Flutter widget coverage to assert the initial selected Converter tab and the selected-state transition when opening Settings.
- Keep package version 0.4.256; synchronize the project stage to 4.344 and Android build number to 4344. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.
