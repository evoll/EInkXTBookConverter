# Android signing

EInkXT Book Converter keeps development and production signing identities separate.

## Keystores

| Purpose | File | Alias | SHA-256 certificate fingerprint |
| --- | --- | --- | --- |
| Debug | `EInkXTBookConverter-debug-key.p12` | `einkxt-debug` | `FDFDF542A13FD646805EC63B2AEC22C98CE0FAD9636A366722BA72517C2F94AD` |
| Release | `EInkXTBookConverter-release-key.p12` | `einkxt-release` | `683A8857B7D6F72A5BD4B1BEC5FEB104DDFFBC463D0631D0F9426526B4511307` |

Both files are PKCS#12 keystores. Keep the P12 files and their passwords in encrypted offline storage or an approved secrets vault. Never commit a keystore, password file, private key, or Base64-encoded keystore to Git.

## GitHub Actions repository secrets

Configure these eight secrets under **Settings → Secrets and variables → Actions**.

### Production release identity

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Base64-encoded contents of `EInkXTBookConverter-release-key.p12` |
| `ANDROID_KEYSTORE_PASSWORD` | Release keystore store password |
| `ANDROID_KEY_ALIAS` | `einkxt-release` |
| `ANDROID_KEY_PASSWORD` | Release key password |

### Development/debug identity

| Secret | Value |
| --- | --- |
| `ANDROID_DEBUG_KEYSTORE_BASE64` | Base64-encoded contents of `EInkXTBookConverter-debug-key.p12` |
| `ANDROID_DEBUG_KEYSTORE_PASSWORD` | Debug keystore store password |
| `ANDROID_DEBUG_KEY_ALIAS` | `einkxt-debug` |
| `ANDROID_DEBUG_KEY_PASSWORD` | Debug key password |

On Windows PowerShell, copy the Base64 value for each keystore to the clipboard:

```powershell
[Convert]::ToBase64String(
    [IO.File]::ReadAllBytes("C:\Keys\EInkXTBookConverter-release-key.p12")
) | Set-Clipboard
```

For the debug key, replace the filename with `EInkXTBookConverter-debug-key.p12`.

Obtain the two passwords from the separately supplied credentials file. Do not put that file in the repository or upload it as a workflow artifact.

## CI behavior

- `.github/workflows/flutter-android.yml` builds a separate debug APK and three release APK variants.
- When the debug secrets are present, CI checks that the debug APK signer fingerprint matches the debug certificate. If they are absent, local Gradle debug signing remains available for contributor builds.
- When production secrets are present, CI checks the ARM64, ARMv7 and universal release APK fingerprints against the release certificate.
- Tagged release publishing is stricter: `.github/workflows/release.yml` requires all four production secrets and fails before publishing if the keystore is missing, invalid, or any APK has a different signer.
- The private signing files are created in the runner's temporary directory and are not included in build artifacts. Both certificate fingerprints above are pinned in CI; a different but otherwise valid keystore is rejected until the documented fingerprint and workflow pin are intentionally rotated together.

## Key rotation and app updates

Do not replace the release key after distributing signed APKs unless you have a planned signing-key migration. Android normally requires an update to be signed by the same signing identity as the installed app. If Google Play App Signing is enabled, distinguish the upload key from the app-signing key and use Play Console's upload-key reset process when appropriate.

The debug key is not a substitute for the release key. Never publish debug-signed APKs.
