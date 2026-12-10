## Stage 4.341 — Android interface rebuilt from the supplied two-screen mockup

- Replace the Android bottom navigation with the mockup's top Converter / Settings tabs and keep Converter selected at launch.
- Rebuild the Converter screen around a file/folder drop area, supported-file queue with format badges and per-file removal, output/profile selectors, advanced controls, and a fixed conversion action/status footer.
- Rebuild Settings into Server, Application and Conversion cards. Add server enable/disable, endpoint testing, optional API key, interface language and appearance selectors, default reader/output preferences, output-folder selection, overwrite and open-after-conversion controls.
- Use the Desktop violet brand palette instead of green Android accents.
- Persist API key and new conversion preferences in app-private settings. Send an optional key as X-API-Key on server capability and operation requests.
- Restore the persisted SAF output folder after restart. Support saving one or multiple outputs there, optional replacement of same-name files using a staged SAF rename, and opening saved results with a MIME-aware Android VIEW intent. Per-file save dialogs remain the fallback when no output folder is selected or its grant is revoked.
- Keep package version 0.4.256; synchronize the project stage to 4.341 and Android build number to 4341. GitHub Pages KFX remains disabled.
- Add Flutter widget and native API tests for the redesigned screens and optional API-key transport. CI must pass Python, Flutter analysis/unit tests, Android SAF JVM tests, emulator smoke, Desktop and Pages validation.
- Manual physical-device visual verification and provider-specific overwrite/open intent checks remain outstanding.

