## Stage 4.325 — bound Android SAF folder-import extension filters

- Normalize Android folder-import suffixes using a locale-independent lowercase conversion and remove one leading dot.
- Accept only bounded ASCII suffix tokens containing letters, digits, dots, plus signs or hyphens; legitimate compound ebook suffixes such as `fb2.zip` remain valid.
- Reject an empty or entirely invalid allowlist instead of treating an empty filter as permission to import every file in a selected tree.
- Reject raw allowlists containing more than 128 entries before normalization, preventing oversized method-channel arguments from reaching recursive traversal.
- Add Python regression guards for allowlist validation, compound suffix normalization and existing recursive import bounds.
- Synchronize package/runtime/Web/Android metadata to 0.4.243, Web stage 4.325 and Android build 4325. Preserve the GitHub Pages KFX-disabled feature flag.
- Automated Python, Flutter/Android, browser and release-bundle validation is required before merge. Physical-device SAF provider validation remains an explicit outstanding item.
