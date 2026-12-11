## Stage 4.346 — Android queue-count accessibility

- Expose the queued-book count through a localized live region so assistive technology can announce changes after files are added or removed.
- Keep the visible file-list heading unchanged and avoid duplicate semantics from the decorative heading text.
- Add Flutter widget regression coverage for the initial queue count and updates after removing a book and clearing the queue.
- Synchronize package version 0.4.256, Stage 4.346 and Android build number 4346 across the project; refresh browser cache keys and retain GitHub Pages KFX disabled.
- Automated CI covers Flutter analysis/tests, Android APK signing and emulator launch, Python, browser integration, Desktop bundles and web/version audits.
- Physical-device TalkBack verification remains outstanding.
