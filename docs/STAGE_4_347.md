## Stage 4.347 — persistent Android queue-count accessibility

- Keep the localized queue-count live region mounted in the Converter footer, including when the queue is empty, so removing the final book can be announced.
- Preserve the visible file-list heading and avoid duplicate live-region nodes while the queue card is visible.
- Add Flutter widget coverage for queue counts of two, one and zero after clearing the queue.
- Synchronize package version 0.4.256, Stage 4.347 and Android build number 4347 across the project; refresh browser cache keys and retain GitHub Pages KFX disabled.
- Automated CI covers Flutter analysis/tests, Android APK signing and emulator launch, Python, browser integration, Desktop bundles and web/version audits.
- Physical-device TalkBack verification remains outstanding.
