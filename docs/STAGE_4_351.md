# Stage 4.351 — disable the Android conversion-status action when no details exist

## Change
The Converter footer's information icon previously remained enabled when the conversion message list was empty. Tapping it then performed no action because the callback contained an internal empty-list guard.

The action is now disabled at the widget level while there are no messages. When messages become available, the button is enabled and opens the existing localized details dialog. Its Russian and English tooltips are unchanged.

## Regression coverage
Flutter widget coverage checks that the information action is disabled in both Russian and English when the message list is empty.

## Release synchronization
- Product version: 0.4.256 (unchanged).
- Project stage: 4.351.
- Android build number: 4351.
- Browser asset cache keys: 4.351.0.
- GitHub Pages KFX remains disabled.

## Validation scope
Run Flutter analysis and widget tests, Android debug/release APK builds and signing checks, Android emulator smoke, Python tests, browser integration, Markdown conformance, Desktop bundle builds and GitHub Pages deployment.

Physical-device TalkBack verification remains outstanding.
