## Stage 4.621 — offline format selection and searchable PDF

The file and folder selectors derive supported extensions from the offline engine, including DRM-free MOBI/AZW/KF8. Structure analysis uses the same importer as conversion. EPUB audit and repair recognize EPUB 2/3 filename aliases. PDF output is selectable without a server; PDF-to-PDF works offline when searchable PDF is enabled and OCR is set to auto/all with Russian, English or both. Other book-to-PDF routes require a compatible server.

## Current Android status — version 0.4.443, Stage 4.443 / build 4443

Android uses local conversion by default. Server access requires explicit opt-in in Settings. Legacy default-enabled settings are reset once; the server address remains available. The optional server deployment archive is documented in [the server guide](../packaging/api-server/SERVER-README.RU.md).

## Current Android status — version 0.4.442, Stage 4.442 / build 4442

Android file selection uses the Storage Access Framework and filters compound extensions by document name. Selected documents are copied to app cache before queueing. Folder imports retain relative paths and cache cleanup preserves files still in the queue.

Physical-device document-provider verification remains outstanding.

## Current Android status — version 0.4.441, Stage 4.441 / build 4441

Stage 4.441 adds offline DOCX footnote and endnote import through OPC relationships, keeps repeated references and note bodies in the book model, and carries them into HTML, EPUB 2/3, FB2, DOCX, ODT, RTF, TXT and Markdown output.

Built-in reader profile dimensions are enforced by Android conversion and preview, as well as native, Desktop and Web image optimization; custom mode retains a square maximum-side setting. KEPUB exports include Kobo reading-location spans. CI validates native and Android-generated EPUB 2, EPUB 3 and KEPUB packages with pinned EPUBCheck 5.4.0, builds all Android APK variants, and installs and launches the universal APK in an emulator. Android has on-device PDF OCR for Russian and English. Off mode preserves selectable page text without OCR; auto OCRs pages with fewer than 24 non-whitespace selectable characters; all OCRs every page. PDF-to-PDF can preserve original page artwork and add an invisible searchable text layer when OCR mode is auto or all. PDF-to-EPUB can retain each full-page image with selectable or OCR text in the same section; users can disable image preservation to reflow text. The build metadata follows the synchronized project version. Physical-device SAF-provider and TalkBack checks remain outstanding; the emulator smoke verifies installation and app launch only. See [PDF OCR across platforms](PDF_OCR.md) for mode behavior and limits.

## Stage 4.396 — localize Android lazy-read source errors

- Product version: 0.4.295; web stage: 4.396; Android build: 4396.
- Path-backed queue reads now show their size and source-change errors in the selected Russian or English language.

## Stage 4.395 — verify Android lazy-read source identity

- Product version: 0.4.294; web stage: 4.395; Android build: 4395.
- Reject queued files whose size changes before conversion and detect same-size content changes by recomputing the queue identity during the bounded read.

## Stage 4.394 — localize native image preview size-limit errors

- Product version: 0.4.293; web stage: 4.394; Android build: 4394.
- Native API image preview response-limit errors now follow the selected Russian or English language for both declared and streamed response sizes.

## Stage 4.393 — localize native image preview errors

- Product version: 0.4.292; web stage: 4.393; Android build: 4393.
- Native API image-inventory and image-preview validation messages now follow the selected Russian or English language; the missing-source UI error is localized too.

## Stage 4.392 — preview images through the native API

- Product version: 0.4.291; web stage: 4.392; Android build: 4392.
- For source formats unsupported by the offline image importer, Android uses the connected API's image inventory and bounded PNG/JPEG preview responses. Remote resource paths can be used for native-server cover edits.

## Stage 4.391 — send supported cover edits to the native API

- Product version: 0.4.290; web stage: 4.391; Android build: 4391.
- When the connected API advertises book-image support, Android sends the selected cover override with a supported native-server conversion. Calibre and older APIs without that feature are not used for cover edits.

## Stage 4.390 — keep folder structure in batch output

- Product version: 0.4.289; web stage: 4.390; Android build: 4390.
- Android SAF, browser folder selection and Desktop folder imports preserve relative subdirectories when output is saved to a selected destination. Android requires the batch destination for nested imports and stops with an error if that destination is revoked.

## Stage 4.389 — preserve folder paths when batch saving

- Product version: 0.4.288; web stage: 4.389; Android build: 4389.
- Folder imports preserve the source-relative path separately from the displayed label and leaf filename. SAF batch output recreates subfolders under the selected destination and permits identical filenames in different subfolders. A destination folder is required for nested-folder imports.

## Stage 4.388 — clean Android analyzer output

- Product version: 0.4.287; web stage: 4.388; Android build: 4388.
- Remove redundant interpolation braces that caused the Flutter CI analysis step to stop before tests and APK builds.

## Stage 4.387 — preserve same-run outputs in all save flows

- Product version: 0.4.286; web stage: 4.387; Android build: 4387.
- Repeated output basenames receive collision-safe suffixes before saving, including file-picker fallback after output-folder access is lost.

## Stage 4.386 — show actual names from Android save pickers

- Product version: 0.4.285; web stage: 4.386; Android build: 4386.
- After both folder saves and individual Android save dialogs, use the saved content document’s display name in the completion message when available.

## Stage 4.385 — report saved SAF output names

- Product version: 0.4.284; web stage: 4.385; Android build: 4385.
- Completion status uses the display name returned by the selected SAF provider when available, including unique names allocated after collisions.

## Stage 4.384 — keep same-run outputs distinct

- Product version: 0.4.283; web stage: 4.384; Android build: 4384.
- With overwrite-existing enabled, the first same-name result may replace a file from an earlier run; later same-name results in the current run receive unique names.

## Stage 4.383 — display original folder paths

- Product version: 0.4.282; web stage: 4.383; Android build: 4383.
- Folder-import items show their source-relative paths in the queue and conversion results, while conversion output keeps the flattened filename.

## Stage 4.382 — preserve SAF paths in deduplication

- Product version: 0.4.281; web stage: 4.382; Android build: 4382.
- Folder-import identities use the source-relative path rather than the flattened queue label, so paths such as `a/b.epub` and `a__b.epub` remain distinct even when their bytes match.

## Stage 4.381 — stream identities for file selections

- Product version: 0.4.280; web stage: 4.381; Android build: 4381.
- Path-backed file picks compute the same content key as SAF folder copies in bounded chunks. Queue deduplication now works across file and folder selection without retaining another copy of a book in memory.

## Stage 4.380 — content-aware folder imports

- Product version: 0.4.279; web stage: 4.380; Android build: 4380.
- SAF folder copies now carry a dual-fingerprint identity computed while streaming. Flutter can deduplicate against queued file selections without reading the cached book again.
- Validated temporary copies that are skipped or rejected are removed immediately; queued cache paths are preserved.

## Stage 4.379 — collision-safe cover assets

- Product version: 0.4.278; web stage: 4.379; Android build: 4379.
- Cover copies now use unique resource IDs and markers even when source books already contain matching values.

## Stage 4.378 — browser EPUB cover resource alignment

- Product version: 0.4.277; web stage: 4.378; Android build: 4378.
- The browser-local EPUB exporter receives a distinct manifest resource when cover and inline optimization scopes create separate payloads. Android continues to use the Stage 4.377 Flutter implementation.

## Stage 4.377 — separate cover and interior image optimization

- Add independent cover and interior image optimization switches to Desktop, browser-local Web, self-hosted native conversion and offline Android.
- Preserve source image resources when cover and inline uses need different transforms; retain per-image exclusions and let each format exporter emit a distinct cover payload where required.
- Keep both scopes enabled by default and persist the scope choices in Desktop, Web and Android settings.
- Synchronize product version 0.4.276, web stage 4.377 and Android build number 4377.

- Product version: 0.4.276; web stage: 4.377; Android build: 4377.
- Android stores independent cover/interior optimization switches and applies a cover-specific transformed asset while preserving the original inline image payload when the selected scopes differ.

## Stage 4.376 — per-image optimization exclusions

- Product version: 0.4.275; web stage: 4.376; Android build: 4376.
- The image preview can retain or exclude each embedded resource from optimization. Offline conversion skips excluded paths while preserving the original image bytes; per-book state stores paths only.
- Native API conversion accepts the same exclusion list. Calibre does not implement these native image controls; offline supported jobs use the Flutter engine.
- The Android cover edit boundary from Stage 4.375 remains: offline cover edits apply to EPUB, FB2 and FB3; server-only formats do not.

## Stage 4.374 — offline Android cover controls

- Product version: 0.4.273; web stage: 4.374; Android build: 4374.
- The image preview can set an embedded image as the cover, remove the cover, or clear a pending edit. Offline EPUB, FB2 and FB3 exports apply the change to the queued book copy; the original file and image payloads remain unchanged.
- Cover-edited jobs use the Flutter converter where this output is supported. Server-only output formats remain unavailable for offline cover edits.

## Stage 4.373 — native API cover overrides

- Product version: 0.4.272; web stage: 4.373; Android build: 4373.
- The native conversion API accepts a per-book cover action referencing an imported image resource, so API-connected clients can select or remove the exported cover.
- The offline Flutter UI still needs controls for selecting an embedded image and removing the cover; no Android offline cover-parity claim is made for this stage.

## Stage 4.372 — mobile workflow assertion alignment

- Align the mobile browser integration's layout assertion with the conversion card's vertical stack.
- Product version: 0.4.271; web stage: 4.372; Android build: 4372.

## Stage 4.371 — grouped settings integration alignment

- Align the browser integration workflow with the task-based collapsible settings.
- Product version: 0.4.270; web stage: 4.371; Android build: 4371.

## Stage 4.370 — queue clarity and localized workflow labels

- Display localized queue guidance before selecting files and when the queue is cleared. Keep the local engine status centered in the output panel.
- Localize the output/settings region name and AZW8 format label in Russian and English.
- Product version: 0.4.269; web stage: 4.370; Android build: 4370.

## Stage 4.369 — workflow-first browser layout

- GitHub Pages groups book selection, output format and conversion into a visible workflow, with advanced settings grouped by task. The dark navy and lime visual language is retained, and the same controls stack for mobile screens.
- Queue steps, empty state and item count are localized in Russian and English.
- Product version: 0.4.268; web stage: 4.369; Android build: 4369.

## Stage 4.368 — edit metadata for MOBI and KF8 export

- The metadata editor applies to MOBI, AZW, AZW3 and AZW8 when conversion uses a connected native server. Offline Android export continues to support metadata edits for EPUB, FB2 and FB3.
- Series and series index cannot be written to MOBI or KF8 by these adapters.

## Stage 4.367 — edit metadata for FB3 export

- Open a queued book’s **Edit metadata** action. Select the fields to change and export to EPUB 2, EPUB 3, KEPUB, FB2 or FB2.zip. An empty selected field clears the value where the target format permits it.
- Metadata changes remain associated with the selected book and apply to the exported copy.

- Path-backed books are read as a stream with a hard per-file ceiling; truncation or growth after queueing is reported as a changed source.

- Edit supported metadata fields for offline FB3/FB3.zip exports. Series and series index are unavailable in FB3.

## Stage 4.361 — image processing presets

- Choose an image preset in Advanced settings. Reader profile changes update the size limit and JPEG quality independently. Manual changes to brightness, contrast, whitening, grayscale or dithering select Custom.

## Stage 4.360 — offline book image previews

- Open a queued book's file menu and choose **Preview images** to inspect PNG and JPEG assets without a server. Images are loaded from the selected book; only the current asset is processed for display.
- Compare dimensions and encoded byte sizes under the current image settings. EPUB and FB2 covers are identified where the package declares them.

## Stage 4.358 — offline tonal image controls

- Advanced settings provide brightness, contrast, background whitening, 2/4/16/256 grayscale levels and optional Atkinson or Floyd–Steinberg dithering. Existing Atkinson preferences carry over.
- Offline conversion runs in worker isolates and applies image settings to EPUB 2 as well as EPUB 3, KEPUB, FictionBook and supported office exports. The optional native API receives the same settings.

## Stage 4.357 — lazy source queue and bounded workers

- Individual file selections retain the platform file path and measured size; Android SAF folder imports retain validated app-cache handoff paths. Neither path-backed flow loads all selected book payloads into Dart memory when books are added.
- Each active worker reads its source immediately before conversion or analysis. The persisted concurrency setting supports 1–4 simultaneous books (default 1); conversions run in bounded batches and SAF output writes are serialized within each batch.
- Folder cache handoffs remain available while their books stay queued. Removing a book or clearing the queue deletes only a validated `einkxt-folder-*.bin` file inside the canonical app cache; process-start orphan cleanup handles interrupted sessions.
- Folder import still stages provider content into private cache using bounded native streaming. Physical-device provider behavior and peak-memory measurements remain to be verified on Downloads, Files, cloud-backed providers and removable storage.

## Stage 4.356 — Desktop memory-bounded conversion queue

- The Desktop edition now schedules path-backed inputs through a bounded worker pool and persists the maximum concurrent-book setting (1–8, default 1).
- Android still reads selected inputs into byte-backed queue entries. A path-only Android queue is intentionally not claimed yet: SAF content URIs require persisted access and a provider-aware lazy stream/copy layer before this can safely replace the current cache-backed flow.

## Stage 4.355 — restrict Android SAF output to owned cache handoffs

- Validate the Android output bridge's temporary source against the canonical app cache root, requiring a top-level converter-owned `einkxt-output-*.bin` handoff and enforcing the 256 MiB transfer ceiling.
- Prevent accidental or compromised method-channel callers from exporting unrelated private app-cache files through the persisted SAF output destination.
- Add JVM regression tests for valid handoffs, unrelated/nested/outside-cache files, missing files and oversized payloads; extend Python source-contract coverage.
- Keep product version 0.4.256; synchronize the Android build number to 4355 and web stage metadata to 4.355.

## Stage 4.354 — reserve unique Android batch-output handoff files

- Replace timestamp-only temporary output names with atomically reserved names that include a random nonce. Overlapping batch-save calls can no longer overwrite one another's temporary payload before the SAF bridge reads it.
- Add a concurrency regression test that performs 32 simultaneous saves, verifies distinct live handoff paths and confirms cleanup after each transfer.
- Keep product version 0.4.256; synchronize the Android build number to 4354 and web stage metadata to 4.354.

## Stage 4.353 — cache Android queue content identities

- Avoid repeatedly hashing every already-queued book whenever another selection is added. Each selected book now computes and stores its content-aware deduplication key once at queue-entry creation.
- Carry the computed key from SAF folder-cache ingestion into the Flutter queue, avoiding a second full-file fingerprint pass for folder imports.
- Add a regression test for the cached queue identity. The Stage 4.352 collision/data-loss correction remains in place.
- Keep product version 0.4.256; synchronize the Android build number to 4353 and web stage metadata to 4.353.
- Validate Flutter analysis/tests, Android debug and release APK builds, emulator install/launch, Python/browser/Desktop/Pages CI. Physical-device SAF and accessibility checks remain outstanding.

## Stage 4.352 — deduplicate Android imports by file content

- Fix a queue-import data-loss bug: two distinct books with the same filename and byte length were previously treated as duplicates, so one could be silently omitted from file and folder imports.
- Build queue identity from the normalized filename, byte length and two independent 32-bit content fingerprints. Folder imports now read candidate bytes before deciding whether the content is already queued; exact same-name duplicates remain filtered.
- Add regression tests proving different same-size content is retained and identical content is skipped, including when imported through the Android folder cache.
- Keep product version 0.4.256; synchronize the Android build number to 4352 and web stage manifest to 4.352. No web conversion behavior or KFX policy changed.
- Run Flutter analysis, unit/widget tests, Android debug/release APK builds and emulator installation/launch smoke, plus the existing Python, browser, Desktop and Pages validation workflows.
- Physical-device SAF provider and TalkBack verification remain outstanding.

## Stage 4.351 — disable the Android conversion-status action when no details exist

- Disable the conversion-status information button while the status message list is empty, instead of exposing an enabled control that performs no action.
- Keep the localized tooltip and enable the action automatically whenever conversion details become available.
- Add Flutter widget regression coverage for the disabled state in Russian and English.
- Keep product version 0.4.256; synchronize the project stage to 4.351 and Android build number to 4351. Refresh browser cache keys and retain GitHub Pages KFX disabled.
- Run Flutter analysis/widget tests, Android APK signing and emulator smoke, Python, browser integration, Markdown conformance, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.350 — label Android app-bar overflow actions for accessibility

- Add localized tooltips to the Android app-bar overflow menu so its icon-only entry point has a meaningful screen-reader label in Russian and English.
- Disable the overflow menu's Clear list item while a conversion is running, matching the action's existing busy-state guard instead of presenting a misleading enabled command.
- Add Flutter widget regression coverage for the localized overflow-menu tooltip and menu-item enabled state.
- Keep package version 0.4.256; synchronize the project stage to 4.350 and Android build number to 4350. Refresh browser cache keys and retain GitHub Pages KFX disabled.
- Run Flutter analysis/unit tests, Android APK signing and emulator smoke, Python, browser integration, Desktop bundle, Markdown conformance and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.349 — expose descriptive Android queue actions to accessibility services

- Give the Clear queue action an explicit localized button label and enabled state, independent of its short visible caption.
- Include the affected filename in each queue item's remove-menu action text as well as its trigger tooltip, so assistive-technology users can distinguish which file will be removed.
- Add Flutter widget regression coverage for localized queue action labels and enabled state.
- Keep package version 0.4.256; synchronize the project stage to 4.349 and Android build number to 4349. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.348 — announce Android image-processing slider units to screen readers

- Add localized semantic value formatters to the JPEG quality and maximum image-side sliders so assistive technology announces meaningful units instead of bare numbers.
- Add a localized semantic value formatter to the long-chapter target-size slider.
- Extend Flutter widget regression coverage for Russian slider announcements and their units.
- Keep package version 0.4.256; synchronize the project stage to 4.348 and Android build number to 4348. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.347 — keep Android queue-count announcements available when the queue is empty

- Move the queue-count live region into the persistent Converter footer so it remains in the accessibility tree after the final book is removed.
- Keep the visible file-list heading unchanged and avoid duplicate live announcements while the queue card is shown.
- Extend Flutter widget coverage to verify queue-count announcements for two books, one book and an empty queue after Clear.
- Keep package version 0.4.256; synchronize the project stage to 4.347 and Android build number to 4347. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.346 — announce Android queue-count changes to screen readers

- Expose the number of queued books as a live region, with a concise localized announcement whenever the queue count changes.
- Keep the visible file-list heading unchanged and exclude its decorative duplicate from the accessibility tree.
- Extend Flutter widget coverage to verify the initial and updated queue-count announcement after removing a book and clearing the queue.
- Keep package version 0.4.256; synchronize the project stage to 4.346 and Android build number to 4346. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.345 — announce Android queue entries and conversion status to screen readers

- Give each queued book a named semantic container while preserving independently accessible title, size, format badge and remove action.
- Mark the conversion status as a live region so screen readers receive meaningful state changes without repeatedly reading decorative status text.
- Add Flutter widget regression coverage for queue-item semantics and the live status announcement.
- Keep package version 0.4.256; synchronize the project stage to 4.345 and Android build number to 4345. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.344 — expose Android tab state to accessibility services

- Give the Converter and Settings tabs explicit semantic labels, button roles and selected-state announcements.
- Keep the visible tab layout and touch behavior unchanged; avoid duplicate semantics from nested InkWell labels.
- Extend Flutter widget coverage to assert the initial selected Converter tab and the selected-state transition when opening Settings.
- Keep package version 0.4.256; synchronize the project stage to 4.344 and Android build number to 4344. GitHub Pages KFX remains disabled.
- Run Flutter analysis/unit tests, Android APK/emulator smoke, Python, browser integration, Desktop bundle and GitHub Pages validation.
- Physical-device TalkBack verification remains outstanding.

## Stage 4.343 — validate Android mockup layout on compact phone viewports

- Stack the upload actions vertically when the available width is below 400 logical pixels, preventing the two-button row from overflowing on compact phones.
- Add Flutter widget coverage for the Converter and Settings tabs at 360×800 and 320×720 logical-pixel viewports.
- Exercise the default Converter screen, file upload target and fixed conversion action, then scroll through Server, Application and Conversion settings and return to Converter.
- Treat any Flutter render/layout exception during these interactions as a regression.
- Keep package version 0.4.256; synchronize the project stage to 4.343 and Android build number to 4343. GitHub Pages KFX remains disabled.
- Physical-device layout and SAF provider validation remain outstanding; emulator/widget checks do not replace device testing.

## Stage 4.342 — refine Android mockup upload target and verify primary screen structure

- Retain the Stage 4.341 Android two-tab Converter/Settings redesign and its existing server, language/theme, default profile/output, output-folder, overwrite and open-after-conversion functionality.
- Match the supplied mockup more closely by rendering the file/folder upload target with a rounded dashed outline, while preserving the existing supported-file pickers and file queue.
- Add widget regression coverage for the dashed upload target, file/folder actions, default Converter tab, fixed conversion action and Settings navigation.
- Keep package version 0.4.256; synchronize the project stage to 4.342 and Android build number to 4342. GitHub Pages KFX remains disabled.
- Harden the Android emulator smoke test to recover transient ADB transport disconnects (including package-service broken pipes) before retrying APK installation.
- Physical-device layout verification across compact and large Android screens remains outstanding.

## Stage 4.337 — confine Android SAF cache cleanup to owned files

- Treat native folder-import cache paths as untrusted method-channel input before any file read or deletion.
- Obtain the canonical Android app cache root through the native directory channel and require every handoff path to resolve to a regular file directly inside that root.
- Restrict cleanup and ingestion to the exact native handoff filename pattern `einkxt-folder-<monotonic-id>-<file-index>.bin`; reject paths outside the cache, symlinks, directories and unrelated cache files without deleting them.
- Preserve Stage 4.336 cleanup for malformed display-name metadata only after the referenced cache file passes the ownership/path checks.
- Add Flutter regression coverage proving valid malformed handoffs are removed while outside-cache and unrelated files are preserved; add Python source-contract coverage for canonical-root acquisition and path validation.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.255, Stage 4.337 / Android build 4337; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.336 — clean malformed Android SAF folder handoffs

- Validate each native folder-import entry's cache path before accessing its display-name metadata.
- Count malformed names and invalid paths as read failures; when a valid cache path accompanies malformed metadata, still delete the owned temporary handoff file.
- Preserve the bounded 128 MiB per-book, 256 MiB aggregate queue and 1,000-book import policy.
- Add Flutter and Python regression coverage for malformed metadata and guaranteed cache cleanup.
- Harden the API 35 emulator smoke installer against transient package-verifier timeouts while retaining bounded subprocess calls and a real application-process launch assertion.
- Pin the Linux x64 Desktop bundle to Ubuntu 24.04 while keeping Linux ARM64 on Ubuntu 24.04 ARM.

## Stage 4.335 — clean orphaned Android SAF handoff files on process startup

- Remove only stale top-level cache files owned by folder-import and batch-output handoffs when the Flutter engine is first configured after process start.
- Preserve unrelated cache files, directories and nested contents; make cleanup best-effort and guard it with a synchronized process-wide one-time gate.
- Cover the cleanup policy with framework-independent Kotlin/JVM tests.

## Stage 4.334 — bound Android SAF folder-cache ingestion by the remaining Flutter queue

- Move the Dart-side SAF cache handoff into a dedicated, testable `FolderImportService`.
- Preflight each imported cache file's supported extension, reported size, duplicate key, remaining aggregate queue bytes and remaining queue slots before reading it into memory.
- Replace unbounded `File.readAsBytes()` calls with chunked reads that enforce the smaller of the per-file and remaining queue byte ceilings while the stream is consumed.
- Preserve the existing 128 MiB per-book, 256 MiB aggregate queue and 1,000-book limits; account for books already queued before importing another folder.
- Delete every handed-off cache file on success, duplicate/unsupported/oversized skips and read failures; surface aggregate skip/failure counts in the Android UI.
- Add Flutter unit tests for queue-budget preflight, duplicate suppression, unsupported files, missing cache entries, per-file limits, empty files and cache cleanup, plus Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.252, Stage 4.334 / Android build 4334; refresh browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Pin the Qt Desktop smoke job to Ubuntu 24.04 so the required EGL runtime package remains available during the rolling `ubuntu-latest` image migration.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.333 — close Android SAF output streams on every failure path

- Move the SAF destination copy into a framework-independent Kotlin writer that opens the provider output stream before opening the validated cache source and immediately scopes the destination with `use`.
- Ensure a source-open failure (including a cache file disappearing between validation and copy) closes the already-open provider stream before the existing partial-document cleanup runs.
- Preserve the 256 MiB cache-file bound, 64 KiB streaming copy buffer, provider-specific output mode, unique-name allocation and best-effort deletion of partially written documents.
- Add JVM tests for successful byte-for-byte copying and output-stream closure, plus a missing-source regression proving the provider stream is closed when source opening throws; add a Python source-contract guard for resource acquisition order.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.251, Stage 4.333 / Android build 4333; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, JVM unit, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.331 — preserve Android SAF output extensions for long filenames

- Extract the SAF filename and MIME policy into a framework-independent Kotlin component so the production logic can be tested on the JVM without an Android device.
- Preserve recognized compound ebook extensions (.kepub.epub, .fb2.zip, .fb3.zip) and valid simple extensions before applying the 512-code-point input-stem guard and 180-character output bound. Previously, a title exceeding the input scan limit could lose its trailing extension and be created by SAF with the wrong MIME type.
- Retain path/control/Unicode-format filtering, reserved device-name handling, Unicode-safe truncation and extension-derived MIME selection at the Android save boundary.
- Add JUnit regression tests for very long simple and compound ebook filenames, canonical MIME types, traversal/control characters, reserved device names and surrogate-safe truncation; retain Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.249, Stage 4.331 / Android build 4331; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, JVM unit, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.290 — offline EPUB 2 export

Android can now export EPUB 2.0 packages without a server. The writer emits an EPUB 2 OPF package, XHTML 1.1 chapter documents, a DAISY NCX navigation file, and the required NCX manifest/spine references. EPUB 3 and KEPUB output remain on their existing EPUB 3 path. EPUB 2 export is available from the Android format selector and uses the standard `.epub` filename.

## Stage 4.289 — offline FB2 ZIP / FBZ compatibility

Android imports single-book `.fb2.zip` and `.fbz` archives and can export `.fb2.zip` without a server. The adapter applies ZIP preflight, path and symlink checks, entry/expansion limits, duplicate-path rejection and a single-FB2 requirement. Archives containing multiple FB2 books are rejected rather than choosing an arbitrary entry. This is bounded single-book compatibility, not a general-purpose archive extractor.

## Stage 4.281 — offline structure preview

Android now offers a local, read-only structure preview for every format supported by the offline Flutter importer. The analysis runs in a worker isolate and reports recognized sections, estimated text sizes, word/paragraph counts, missing-heading warnings, long sections, image assets and links. When the connected native API supports the selected input format, Android uses the same native structure/chapter planner as Desktop; otherwise, it falls back to the offline Flutter analyzer. The local analyzer is deliberately an approximation based on the Flutter book model and does not claim node-for-node parity with the Python structural planner. No source file is uploaded for offline analysis.

## Stage 4.278 — offline FB3 OPC import/export

Android now imports `.fb3` and `.fb3.zip` packages locally without a server. The importer resolves the OPC root Book relationship, description-to-body relationship and body image relationships rather than assuming a fixed package layout. It preserves title, author names, language, annotation/description, subjects, publication date, publisher, document identifier, section hierarchy and supported validated raster images. FB3 export writes the OPC content-types and relationship parts, description/body parts and linked image resources; `.fb3.zip` wraps the generated FB3 package.

The adapter reuses bounded ZIP preflight and local-record validation, rejects duplicate or unsafe archive paths, symlinks, relationship traversal and malformed package references, and validates image signatures/dimensions before import. This is a safe, format-aware compatibility adapter, not a claim of full FB3 specification coverage: uncommon extension namespaces, arbitrary binary resources and vendor-specific FB3 constructs require broader corpus testing. Third-party corpus and physical-device validation remain outstanding.

## Stage 4.277 offline KEPUB compatibility

The offline Flutter importer accepts Kobo `.kepub` and `.kepub.epub` files through the EPUB 3 package parser. The output selector includes KEPUB and writes an EPUB 3 ZIP package using the `.kepub.epub` extension and `application/epub+zip` MIME type. Existing EPUB ZIP preflight, CRC checks, metadata, chapter structure, links, lists and supported images are retained. Stage 4.433 added Kobo `koboSpan` reading-location markers to Android KEPUB output. Full proprietary KEPUB feature coverage and physical Kobo firmware validation remain outstanding.

## Stage 4.276 offline RTF text conversion

Android now imports and exports bounded RTF text documents without a server. The importer handles Unicode `\u` escapes, ANSI hex escapes for Windows-1251/Windows-1252, paragraph/line/tab controls and skips metadata, font-table and embedded-object destinations. The exporter escapes RTF delimiters and writes Unicode as UTF-16 control words, including surrogate pairs. This is a text/structure adapter: advanced character/paragraph styling, tables, floating objects and embedded media are not represented. RTF inputs larger than 32 MiB and excessively nested groups are rejected. The broader Desktop format matrix remains available through the optional self-hosted native API.

## Stage 4.274 EPUB navigation audit parity

The connected Android EPUB audit now receives the native navigation-integrity report from the self-hosted API. The report summarizes internal links, footnotes, backlinks, duplicate IDs, missing fragments, orphan footnotes and broken backlink relationships alongside resource findings. A structured summary is shown in the app, with the complete JSON report available for diagnostics. Audit remains read-only; resource repairs still require explicit user approval and are verified after export.

## Stage 4.273 shared image processing controls

Android's server-assisted conversion requests now pass the Atkinson dithering option to the native image optimizer, matching Desktop and browser-local conversion. Dithering is applied only when grayscale is enabled; it quantizes to 16 gray levels and is off by default. The offline Flutter pipeline already offered Atkinson dithering for grayscale assets from Stage 4.271.

## Stage 4.272 optional server backend parity

Android reads the `available_backends` capability list from the self-hosted API and exposes a persisted Native / Calibre / Auto selector only when the server reports multiple installed engines. Conversion requests pass the selected backend explicitly. KFX input and output are restricted to Native; the Android client rejects Calibre KFX requests before upload. GitHub Pages remains independent of this server-only feature.

## Stage 4.271 offline image-processing parity

The offline Flutter image pipeline now applies to embedded DOCX and ODT assets as well as FB2 and EPUB exports. The custom maximum image side, JPEG quality and chapter-split settings use the Desktop ranges; TXT/Markdown encoding choices include explicit UTF-16 and UTF-32 byte orders. Image transforms preserve PNG when the source image is PNG, and can resize, grayscale and apply Atkinson dithering before writing the Office package.

## Stage 4.270 chapter preview presentation

Android renders the native API chapter-split analysis as a structured report with a chapter count, target size, chapter titles, source node boundaries, estimated text sizes, word counts and warnings for over-target sections. The active custom image-side limit is shown in the device profile controls. Physical-device validation against a deployed native server remains part of release validation.

## Stage 4.269 chapter split preview

When connected to the optional native API, Android can request a read-only chapter split preview for the first queued book. The endpoint uses the same native importers and heading-boundary planner as Desktop, returns estimated section sizes and over-target sections, and never modifies the uploaded source. The offline Flutter subset remains available without the server.

# Android application

The repository has one Android application: the native Flutter client in `mobile/flutter/`. The former root-level `android/` WebView wrapper and its Gradle project, instrumentation tests and packaging workflow have been removed. There is no parallel legacy Android implementation.

## Current Flutter client

- Native Flutter interface; no embedded WebView and no hosted website dependency.
- Offline file import/export using Android's document picker.
- Offline conversion: BOM-aware UTF-8/UTF-16/UTF-32 TXT, Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown, bounded RTF text import/export, FB2/FB2.zip/FBZ, FB3/FB3.zip, bounded EPUB 2/3 and KEPUB, HTML5/XHTML, and native DOCX/ODT import/export. The mobile engine preserves core metadata, chapter structure, semantic nested lists, composite Word numbering, preformatted code, safe hyperlinks and bounded raster-image resources; static PNG/JPEG assets support reader-profile resizing, grayscale and Atkinson dithering.
- Unsupported formats are rejected explicitly rather than silently converted with data loss.
- Flutter Android CI runs static analysis, Dart unit tests and separate release APK builds for ARM64 (`android-arm64`) and 32-bit ARM (`android-arm`). Tagged GitHub releases publish both architecture-specific APKs with the synchronized package version in their filenames.

The TXT importer detects Unicode BOMs, uses strict UTF-8 decoding and falls back to Windows-1251 only when a BOM-less byte stream is invalid UTF-8. EPUB and Office ZIP imports preflight ZIP End of Central Directory, central-directory records and corresponding local headers before decompression. The importer enforces 10,000-entry, 64 MiB per-entry and 256 MiB aggregate declared expansion limits; validates local names, flags, methods, CRC/size declarations, data descriptors and payload boundaries; and rejects overlapping records, malformed archives, multi-disk, ZIP64 and encrypted entries. EPUB import validates the first uncompressed mimetype entry and exact application/epub+zip declaration, ZIP paths, duplicate names, entry counts and declared expanded sizes, verifies every ZIP entry CRC during import, reads package metadata and follows OPF spine order while retaining each spine document as a separate top-level chapter; EPUB export creates separate XHTML chapter resources, OPF spine entries and navigation links. FB2 and Markdown/TXT exports preserve those chapter boundaries and available chapter titles. EPUB 3 nested navigation hierarchy is preserved on import and export, with regression coverage for nested navigation and corresponding OPF spine entries (Stage 4.221). CSS styling, footnote content and some extended metadata/resource relationships remain incomplete. Stage 4.225 preserves manifest-declared PNG/JPEG/GIF/WebP resources and inline positions through EPUB → FB2 → EPUB conversion; FB2 binaries are imported and re-embedded in generated EPUB packages, while text exports use image alt text. Stage 4.226 preserves core EPUB/FB2 identifier, description, publisher, subjects, date and rights metadata across the same conversion path. Stage 4.227 imports corresponding metadata fields from HTML, DOCX and ODT sources, including repeated subject/keyword entries. Stage 4.231 applies reader-specific maximum image dimensions, optional grayscale conversion, 16-level Atkinson dithering and JPEG quality to static PNG/JPEG assets; animated GIF, WebP and APNG remain untouched, and decoding is capped at 16 megapixels. External, unsafe, missing and unsupported image resources are not fetched. Wrapped text lines are joined within blank-line-delimited paragraphs. Markdown import parses headings, paragraphs, nested lists, blockquotes, fenced code blocks and tables into book text, retains image alternative text without fetching remote images, and keeps nested list items separate; Markdown-to-Markdown preserves source markup. FB2 import reads title/author from title-info, recursively retains nested section titles and paragraph order; DOCX import retains built-in Heading 1–9 section boundaries and their reading order, and extracts content from the main body while excluding annotations and named notes bodies. Batch conversion reports per-file failures and continues with subsequent books. The offline Flutter engine remains a subset of the Python Desktop and browser engines. Its offline input/output matrix includes TXT, Markdown, FB2/FB2.zip/FBZ, FB3/FB3.zip, EPUB 2/3, KEPUB, PDF input through on-device OCR, RTF, DOCX, ODT and HTML/XHTML. Stage 4.579 adds offline input for unencrypted MOBI6/AZW with uncompressed or PalmDOC text, UTF-8 or Windows-1252 encoding, and supported raster images. KF8/AZW3, HUFF/CDIC, DRM, KFX and MOBI output remain unavailable offline. Supported non-DRM variants can be routed through the optional native API described below; select the server explicitly for MOBI variants outside the offline subset. Android PDF-to-book and PDF-to-document conversion extracts selectable page text first. `off` keeps that text without OCR, `auto` OCRs only pages with fewer than 24 non-whitespace selectable characters, and `all` OCRs every page. The optional PDF-to-PDF route preserves original page artwork and adds an invisible OCR text layer when mode is `auto` or `all`. OCR supports the Russian and English models bundled in the APK, a maximum 128 MiB Flutter input, 1,000 source pages, 1,000 OCR pages, 10 megapixels per rendered page and 16 Mi characters of extracted and recognized text. See [PDF OCR across platforms](PDF_OCR.md) for the full capability matrix. Offline limitations remain in advanced page/layout fidelity, full specification coverage for complex source formats, arbitrary CSS fidelity, some extended metadata/resource relationships and complete footnote semantics. These boundaries are format-specific and should not be interpreted as a claim of full node-for-node parity with Desktop. DOCX/ODT import/export preserves heading hierarchy, semantic nested lists, composite numbering, core metadata and supported embedded raster images, but does not reproduce every advanced Office style, floating object or page-layout feature. HTML/XHTML import extracts title/author/language, maps heading boundaries to sections/chapters, preserves safe hyperlinks and bounded inline raster-image data, and extracts paragraphs, blockquotes, preformatted text, nested lists and table rows; it discards active-content subtrees, rejects HTML larger than 32 MiB and DOM nesting deeper than 256 levels, and does not fetch remote images or preserve arbitrary CSS.

## Stage 4.268 EPUB repair and preferences

- Android displays audited ambiguous EPUB resource references and lets the user approve only a candidate returned by the current audit; unique repairs remain automatic.
- The native API re-verifies repaired EPUB packages, including ZIP CRC and resource checks.
- Android stores conversion settings, output format, reader profile and image options in app-private preferences.

## DOCX numbering fidelity

Flutter DOCX import now resolves composite Word `w:lvlText` placeholders (`%1`–`%9`) against the correct ancestor/current list counters and per-level numbering formats. Decimal, zero-padded decimal, alphabetic and Roman components are formatted independently, preserving compound markers such as `1.a)` and `2.b)` in text exports.

## Build

From `mobile/flutter/`:

```bash
flutter pub get
flutter analyze
flutter test
flutter build apk --release --target-platform android-arm64
flutter build apk --release --target-platform android-arm
```

The version and build number are synchronized with the Python package and website manifest by `tools/audit_web_version.py`. CI and tagged release artifacts are named `EInkXTBookConverter-<version>-android-arm64.apk` and `EInkXTBookConverter-<version>-android-arm.apk`. The Android CI and release workflows use separate debug and production PKCS#12 identities. The validation workflow can build with the local Gradle debug key when optional signing secrets are absent; when configured, it verifies the debug and production certificate fingerprints against the pinned project identities. A tagged GitHub release is stricter: it requires all four production signing secrets and fails rather than publishing a debug-signed release. Tagged releases include universal, ARM64 and ARMv7 APKs; CI verifies APK signatures, application ID and ABI payloads, and installs/launches the universal APK in an Android emulator.

The authoritative secret names, certificate fingerprints, key-rotation rules and PowerShell Base64 instructions are maintained in [Android signing](ANDROID_SIGNING.md). Configure all eight repository secrets listed there under Settings → Secrets and variables → Actions. Never commit keystores, passwords, credentials files or Base64-encoded keystores to the repository.

## Stage 4.267 safety follow-up

- Public server URLs require HTTPS. Cleartext HTTP is accepted only for validated loopback, RFC 1918 IPv4, IPv4 link-local, IPv6 loopback, IPv6 unique-local and IPv6 link-local literals; domain names are never treated as private merely by prefix.
- Android file selection supports multiple files per picker invocation. Failed Storage Access Framework folder imports clean partial cache files.

## Release criteria

Before claiming offline mobile feature parity, the Flutter engine must implement the documented offline format matrix and pass cross-format round-trip, security and physical-device tests. Server-assisted parity must be validated on a physical Android device against a deployed native API; the static GitHub Pages site cannot supply that API. The release process must include production signing, offline dependency auditing, ARM device coverage and reproducible artifact checks.


## Optional native server mode (Stage 4.266)

The Android app can connect to an explicitly configured self-hosted EInkXT FastAPI server. It discovers the server's advertised input/output formats and upload limit rather than assuming that every Desktop feature is installed. Supported server outputs include FB2/FB3, EPUB 2/3, KEPUB, MOBI/AZW, AZW3/AZW8, PDF, RTF, DOCX and ODT; KFX is shown only when the server's opt-in feature flag is enabled. The client supports native conversion plus EPUB audit, deterministic resource repair, explicit user-approved ambiguous resource repair and CRC/resource verification. Server URLs and conversion settings are stored in app-private preferences. Public URLs require HTTPS; HTTP is accepted only for loopback and private LAN addresses. Offline Flutter conversion remains available for its existing format subset.

This provides functional access to the shared native backend without embedding Python or claiming that GitHub Pages can host a Python service. Full server-backed parity requires a running self-hosted API; the static GitHub Pages site itself remains browser-only and KFX-disabled.


Android folder import uses the Storage Access Framework tree picker and recursively enumerates the selected tree. Traversal is capped at 32 directory levels and 1000 supported files, with 128 MiB per file and 256 MiB aggregate cached input limits. Selected files are copied into app cache for bounded processing and deleted after Flutter reads them; source documents are not modified.
