## Stage 4.331 — preserve Android SAF output extensions for long filenames

- Extract the SAF filename and MIME policy into a framework-independent Kotlin component so the production logic can be tested on the JVM without an Android device.
- Preserve recognized compound ebook extensions (.kepub.epub, .fb2.zip, .fb3.zip) and valid simple extensions before applying the 512-code-point input-stem guard and 180-character output bound. Previously, a title exceeding the input scan limit could lose its trailing extension and be created by SAF with the wrong MIME type.
- Retain path/control/Unicode-format filtering, reserved device-name handling, Unicode-safe truncation and extension-derived MIME selection at the Android save boundary.
- Add JUnit regression tests for very long simple and compound ebook filenames, canonical MIME types, traversal/control characters, reserved device names and surrogate-safe truncation; retain Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.249, Stage 4.331 / Android build 4331; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, JVM unit, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

