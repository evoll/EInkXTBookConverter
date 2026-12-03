# Android application

The Android edition packages the existing static browser converter in a native Android WebView shell. It does not embed CPython, PySide6, Calibre, or a conversion server. The same Java/Kotlin APK is architecture-independent and can run on supported 32-bit ARM (armeabi-v7a) and 64-bit ARM (arm64-v8a) Android devices; the operating system supplies the matching native WebView implementation. This avoids maintaining two native conversion engines.

## Runtime design

- Android 9 (API 28) or newer.
- Kotlin Activity with AndroidX WebKit WebViewAssetLoader; bundled files are served through the local https://appassets.androidplatform.net/ origin rather than unrestricted file:// access.
- The web application, JavaScript conversion modules, WebAssembly format policy, and pinned PDF.js runtime are copied into the APK at build time.
- Conversion, EPUB audit, repair and verification remain on-device. No book content is uploaded and no network permission or remote conversion endpoint is required.
- The Android document picker supplies input books through the Storage Access Framework.
- Converted files are streamed in bounded Base64 chunks to a temporary app-cache file, then saved through ACTION_CREATE_DOCUMENT. This avoids keeping an additional full-size Base64 copy in the Java bridge.
- Settings continue to use browser local storage inside the WebView.
- Temporary export files are removed on normal Activity teardown; stale files from process termination are purged at next launch.

## CPU architecture coverage

The application contains no JNI libraries or architecture-specific native binaries. Therefore one universal APK is installable on both armeabi-v7a and arm64-v8a devices. The Android CI job verifies that the package embeds the full offline web engine and does not accidentally acquire ABI-specific native libraries. It also launches the app in an API 35 x86_64 emulator, verifies the local WebView assets and chunked JavaScript download bridge, and performs a real offline TXT-to-FB2 conversion inside WebView. WebAssembly execution is provided by Android System WebView.

This is deliberately different from a PySide6 Android port. The current PySide6 deployment toolchain and its Android Python runtime have a separate Python/Qt compatibility matrix; directly embedding the desktop PySide6 application would also require validating every native dependency and the ebook-rs extension for Android. The WebView shell reuses the already-tested browser conversion path instead.

## Build outputs

The Android Actions workflow builds APKs by default. A Play Store App Bundle (AAB) remains available as an explicit manual opt-in: run the **Android application** workflow with `build_aab=true`. Push and pull-request builds, as well as tagged releases, remain APK-only while the project is in active development. This keeps the Play Store package path available without spending CI time or publishing AAB files before release readiness.

Default APK outputs:

- `EInkXTBookConverter-android-release.apk` — signed release APK when all four Android signing secrets are configured.
- `EInkXTBookConverter-android-release-unsigned.apk` — release APK when no production signing secrets are configured; it must be signed with the project release key before distribution.
- `EInkXTBookConverter-android-debug.apk` — debug-signed APK for development and device testing.

Android CI stages APKs at the artifact root. When the manual `build_aab` option is enabled, it also stages either `EInkXTBookConverter-android-release.aab` or `EInkXTBookConverter-android-release-unsigned.aab`. The tagged release workflow intentionally remains APK-only for now; AAB publishing can be enabled when Play Store delivery becomes part of the release plan.

The workflow vendors the same pinned PDF.js version used by browser integration tests. Release signing is enabled only when all four secrets are present: `EINKXT_ANDROID_KEYSTORE_BASE64`, `EINKXT_ANDROID_KEYSTORE_PASSWORD`, `EINKXT_ANDROID_KEY_ALIAS` and `EINKXT_ANDROID_KEY_PASSWORD`. If none are set, CI intentionally produces unsigned release outputs; if only some are set, the build fails rather than silently publishing an unsigned package. Never commit the keystore to Git or use the debug certificate for production. Device-farm testing and optional 32-bit device compatibility certification remain separate release-readiness tasks. A successful emulator smoke test validates the WebView conversion path on the emulator architecture; it is not a substitute for physical ARMv7/ARM64 device validation.

## Configure release signing

Generate and back up a dedicated release keystore outside the repository:

```bash
keytool -genkeypair -v -keystore einkxt-release.p12 -storetype PKCS12 \
  -keyalg RSA -keysize 4096 -validity 10000 -alias einkxt-release
base64 -w0 einkxt-release.p12
```

Add the Base64 output and the three corresponding passwords/aliases as GitHub Actions repository secrets named:

- `EINKXT_ANDROID_KEYSTORE_BASE64`
- `EINKXT_ANDROID_KEYSTORE_PASSWORD`
- `EINKXT_ANDROID_KEY_ALIAS`
- `EINKXT_ANDROID_KEY_PASSWORD`

The regular Android workflow and tagged release workflow both run the API 35 WebView instrumentation smoke test before artifact publication and use the same signing configuration. When no project key is configured, CI creates a short-lived test keystore after uploading the unsigned artifacts and verifies signed APK generation; the test-signed outputs are not distributed. Keep a secure offline backup of the production keystore and passwords: losing the signing key prevents publishing compatible updates to an existing Android installation. If the secrets are absent, CI deliberately leaves release outputs unsigned.

## Local build

Install JDK 17, Android SDK platform 35, build-tools 35.0.0, and Gradle 8.9. From the repository root:

```bash
mkdir -p android/app/src/main/assets/www
cp -a web/. android/app/src/main/assets/www/
npm pack --ignore-scripts --pack-destination /tmp pdfjs-dist@6.5.438
mkdir -p android/app/src/main/assets/www/vendor/pdfjs
tar -xzf /tmp/pdfjs-dist-6.5.438.tgz \
  -C android/app/src/main/assets/www/vendor/pdfjs \
  --strip-components=1 \
  package/build/pdf.mjs package/build/pdf.worker.mjs \
  package/cmaps package/standard_fonts package/wasm package/LICENSE
cd android
gradle :app:assembleDebug :app:assembleRelease :app:assembleDebugAndroidTest
# Optional Play Store package, when needed:
gradle :app:bundleRelease
```

The Android app version is read directly from pyproject.toml to prevent release version drift.
