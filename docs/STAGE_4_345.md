## Stage 4.345 — Android queue and conversion-status accessibility

- Give every queued book a named semantic container while retaining separate semantics for its title, file size, format badge and remove action.
- Expose the conversion status through a live region so TalkBack and other screen readers can announce changes when the queue or conversion state changes.
- Keep decorative status text out of the accessibility tree to avoid duplicate announcements.
- Add Flutter widget regression coverage for queue-item semantics and the live-region status label.
- Synchronize package version 0.4.256, Stage 4.345 and Android build number 4345 across the project; refresh browser cache keys and retain GitHub Pages KFX disabled.
- Automated CI covers Flutter analysis/tests, Android APK signing and emulator launch, Python, browser integration, Desktop bundles and web/version audits.
- Physical-device TalkBack verification remains outstanding.
