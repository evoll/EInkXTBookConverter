## Stage 4.420 — offline Android PDF OCR

- Add on-device Android OCR for PDF pages using Android's PDF renderer and Tesseract4Android 4.9.0. Bundle reproducibly pinned Russian and English language data, with their Apache-2.0 notices, into debug and release APKs.
- Route recognized UTF-8 text through the existing offline conversion pipeline; preserve source-page boundaries with localized page headings.
- Enforce Android's 128 MiB per-file read limit, 1,000 PDF pages, 20 megapixels per rendered page and 16 Mi characters of OCR output; the native OCR bridge also rejects inputs above 256 MiB. Validate DPI and language inputs.
- Keep server-based OCR routing intact for its broader language catalog. Android offline OCR supports Russian and English and reflows recognized text; it does not reproduce scan layout or add a hidden text layer to the source PDF.
- Pin model source revision and Git object identifiers; use the same verified preparation script for local builds, CI and tagged release builds.
- Synchronize package version 0.4.319, web stage 4.420 and Android build number 4420.

**Follow-up:** add selectable invisible-text overlays to the original scanned PDF while preserving page images and geometry.

## Stage 4.419 — OCR for scanned PDF conversion

- Add bounded native PDF OCR with selectable `off`, `auto` and `all` modes, configurable language codes and DPI, using PDFium for rendering and the installed Tesseract executable for recognition.
- Expose OCR controls in Desktop and pass the same options through the self-hosted API. Keep selectable text as the normal import path and OCR pages with no or very little extracted text in `auto`. If OCR is unavailable on a short text-bearing page, retain its existing text and report a diagnostic.
- Add browser-local OCR for image-only/scanned PDFs on GitHub Pages. The Pages build vendors pinned Tesseract.js 6.0.1 and its WebAssembly core 6.1.2 and Russian/English language models; browser OCR is limited to Russian/English and does not upload PDF pages.
- Expose recognized text to supported ebook and document exporters. Browser-local import retains one chapter per source page; the native importer places text in its normal body flow.
- Bound browser file size, page count, OCR page count, per-page render pixels and extracted text. Offer 200/300/400 DPI and show page-level OCR progress.
- OCR extracts text, but does not reconstruct the original page layout, tables, columns or embedded scans. Native PDF export produces reflowed selectable text; browser-local PDF export remains image-based.
Android exposes OCR mode, language and DPI through a configured self-hosted native API; offline Android OCR and an invisible text overlay on the original scan remain follow-up work.
- Synchronize product version 0.4.318, web stage 4.419 and Android build number 4419.

## Stage 4.418 — bound PDF parsing complexity

- Limit native PDF input to 256 MiB, 20,000 pages and 16 Mi characters of extracted text.
- Reject page-count or aggregate-text overages with stable import errors; keep the PDF file stream open throughout parsing and extraction.
- Synchronize product version 0.4.317, web stage 4.418 and Android build number 4418.

## Stage 4.417 — bound native PDF input

- Reject PDF inputs larger than 256 MiB before parsing and use the already-open file stream for parsing and extraction.
- Keep PDF streams open for the full import and remove local filesystem paths from parser and extraction errors.
- Document the PDF input ceiling in import diagnostics.
- Synchronize product version 0.4.316, web stage 4.417 and Android build number 4417.

## Stage 4.416 — bound local Markdown and HTML resources

- Limit each locally linked resource to 128 MiB and the total embedded resource bytes to 256 MiB.
- Enforce both limits during reads as well as during size preflight; report skipped resources without exposing absolute source paths.
- Synchronize product version 0.4.315, web stage 4.416 and Android build number 4416.

## Stage 4.415 — bound text and Markdown source reads

- Reject TXT/Markdown files over 256 MiB before parsing and enforce the same cap during reads, including files that grow after the initial size check.
- Return a generic source-access error instead of including local filesystem paths.
- Synchronize product version 0.4.314, web stage 4.415 and Android build number 4415.

## Stage 4.414 — cap MOBI and AZW3 source reads

- Retain the 512 MiB file-size preflight and enforce the same limit while reading MOBI/AZW3 sources, so files that grow after `stat()` cannot bypass the memory bound.
- Synchronize product version 0.4.313, web stage 4.414 and Android build number 4414.

## Stage 4.413 — bound FB3 input reads

- Check the source size before loading an FB3 package and enforce the existing 512 MiB cap during reading to prevent oversized inputs from being fully allocated in memory.
- Keep source-access failures free of raw filesystem paths.
- Synchronize product version 0.4.312, web stage 4.413 and Android build number 4413.

## Stage 4.412 — sanitize self-hosted API error paths

- Keep server filesystem paths and raw OS access errors out of self-hosted API responses while preserving application-generated format and validation details.
- Synchronize product version 0.4.311, web stage 4.412 and Android build number 4412.

## Stage 4.411 — localize malformed FB3 XML errors

- Replace raw parser exception details in FB3 conversion failures with a localized Russian or English message.
- Synchronize product version 0.4.310, web stage 4.411 and Android build number 4411.

## Stage 4.410 — localize Android EPUB audit warnings

- Remove raw parser and URI exception text from offline EPUB audit results and show Russian or English warnings in Android.
- Synchronize product version 0.4.309, web stage 4.410 and Android build number 4410.

## Stage 4.409 — clarify Android AZW8 metadata support

- Include AZW8 in the Android metadata editor's supported-output and unsupported-series guidance, matching native MOBI/KF8 export capabilities.
- Add Russian and English widget coverage for localized edits, list fields, series validation and the supported-format copy.
- Product version 0.4.308; web stage 4.409; Android build 4409.

## Stage 4.408 — test cross-format metadata and image references

- Extend native metadata round-trip regression coverage from EPUB to FB2, FB2.zip, FB3, FB3.zip, MOBI, AZW3 and AZW8.
- Use an embedded PNG fixture and verify exported image references still resolve to retained resource bytes after metadata edits; confirm the source EPUB remains unchanged.
- Verify native preview/export payload equivalence across cover scopes, reject unsafe FB2 ZIP paths and test localized Android metadata editing.
- Keep the broader preview-equivalence, malformed-input and bounded-memory fixture backlog open.
- Product version 0.4.307; web stage 4.408; Android build 4408.

## Stage 4.407 — retry transient Android SDK archive failures

- Retry the Android SAF JVM Gradle check when SDK Manager reports a corrupt ZIP/archive or transient Android SDK package install failure, alongside existing throttling retries.
- Keep unrelated compiler or test failures fail-fast; cap retries at three with increasing waits.
- Add workflow contract coverage for the archive failure patterns and retry limit.
- Product version 0.4.306; web stage 4.407; Android build 4407.

## Stage 4.406 — hide unexpected Android conversion errors

- Keep actionable app-generated format messages for individual books.
- Replace raw platform, network and unexpected conversion exceptions with Russian or English recovery text so filesystem paths and server details do not leak into status messages.
- Add unit coverage for both languages, hidden exception details and preserved format errors.
- Product version 0.4.305; web stage 4.406; Android build 4406.

## Stage 4.405 — clear Android analyzer warnings

- Fix Flutter analyzer flow-control diagnostics in the Android analysis and repair handlers.
- Keep the image-preview widget test compatible with Flutter 3.50's deprecated legacy Material import while the application still uses that library.
- Product version 0.4.304; web stage 4.405; Android build 4405.

## Stage 4.404 — localize Android book analysis errors

- Show Russian or English recovery text for metadata reading, chapter analysis, EPUB audit and EPUB repair instead of raw exception details.
- Keep provider paths and server exception text out of these interface messages; add source-contract regression checks.
- Product version 0.4.303; web stage 4.404; Android build 4404.

## Stage 4.403 — localize Android image preview failures

- Show a localized recovery message for image inventory and image rendering errors instead of displaying exception text or internal paths in the Android preview sheet.
- Add Flutter widget coverage for Russian and English messaging and hidden exception details.
- Product version 0.4.302; web stage 4.403; Android build 4403.

## Stage 4.402 — localize Android server connection errors

- Keep server-provided exception text and full endpoint details out of the persistent connection status. Show a localized message with the checks relevant to address, API key and network access.
- Add regression coverage for Russian and English status text.
- Product version 0.4.301; web stage 4.402; Android build 4402.

## Stage 4.401 — localize Android output errors

- Keep raw file-provider exceptions and internal URIs out of Android save/open status messages. Give localized next steps for selecting another save destination or opening a saved book manually.
- Preserve app-generated state and format messages and add source-contract regression checks.
- Product version 0.4.300; web stage 4.401; Android build 4401.

## Stage 4.400 — handle Android picker failures safely

- Catch failures from the Android file and folder pickers, keep exception internals out of the interface, and show localized permission and retry guidance.
- Add source-contract regression checks for file and folder picker error handling.
- Product version 0.4.299; web stage 4.400; Android build 4400.

## Stage 4.399 — localize Android file-picker source errors

- Pass the selected language to bounded queue-identity reads, translate file-access and source-change errors, and avoid surfacing raw platform exceptions when file-picker access fails.
- Add Russian and English regression coverage for missing and changed path-backed files.
- Product version 0.4.298; web stage 4.399; Android build 4399.

## Stage 4.398 — test localized Android source read errors

- Add Flutter regression coverage for Russian and English messages when a path-backed queued source has disappeared.
- Product version 0.4.297; web stage 4.398; Android build 4398.

## Stage 4.397 — localize Android source file access failures

- Convert file-system errors while measuring or streaming a queued Android source into localized recovery messages, without exposing raw operating-system details or paths.
- Product version 0.4.296; web stage 4.397; Android build 4397.

## Stage 4.396 — localize Android lazy-read source errors

- Localize the size-limit, missing-source, changed-size and changed-content errors produced while loading path-backed queued books.
- Pass the selected Android language to each lazy-read operation and synchronize product version 0.4.295, web stage 4.396 and Android build number 4396.

## Stage 4.395 — detect Android source changes before lazy conversion reads

- Check the queued file size before reading a path-backed Android book. Recompute the existing dual fingerprint while streaming into the bounded conversion buffer and reject same-size content changes.
- Synchronize product version 0.4.294, web stage 4.395 and Android build number 4395.

## Stage 4.394 — localize Android image preview size-limit errors

- Localize the native API preview-response size-limit error for both declared content lengths and streamed responses, matching the selected Android language.
- Keep the 32 MiB preview response ceiling and synchronize product version 0.4.293, web stage 4.394 and Android build number 4394.

## Stage 4.393 — localize Android native image preview errors

- Localize native API image-inventory and preview validation errors in the selected Android language, including the missing-source UI state.
- Synchronize product version 0.4.292, web stage 4.393 and Android build number 4393.

## Stage 4.392 — native API image previews on Android

- For source formats outside the offline Flutter importer, use the connected API's `book_images` feature to list resources and preview PNG/JPEG payloads.
- Enforce bounded preview responses, retain native resource paths for cover edits, and report unsupported remote image formats without downloading them.
- Synchronize product version 0.4.291, web stage 4.392 and Android build number 4392.

## Stage 4.391 — route supported Android cover edits through the native API

- Android detects the native API's `book_images` capability and sends per-book cover overrides with server conversions for formats implemented by the native exporter.
- Keep offline cover editing on EPUB, FB2 and FB3 adapters. Do not send cover edits to Calibre or to older APIs that do not advertise image support.
- Synchronize product version 0.4.290, web stage 4.391 and Android build number 4391.

## Stage 4.390 — preserve folder structure in batch conversion

- Keep relative source paths for Android SAF, browser folder imports and Desktop folder imports, separate from each book's leaf filename.
- Recreate nested directories under the selected output folder on Android, Web and Desktop. Scope output-name collision handling to the corresponding directory. Require an output folder for browser and Android folder imports with nested paths; report revoked Android destination access instead of flattening output into per-file dialogs.
- Synchronize product version 0.4.289, web stage 4.390 and Android build number 4390.

## Stage 4.389 — preserve Android folder structure in batch output

- Keep the leaf filename for conversion while retaining the folder-relative path for queue identity and output placement.
- Create nested directories below the user-selected SAF output folder, reuse matching directories, and scope collision handling to each relative directory. Require a selected output folder for nested imports.
- Synchronize product version 0.4.288, web stage 4.389 and Android build number 4389.

## Stage 4.388 — Android analyzer cleanup

- Remove two analyzer info diagnostics from the SAF output-fallback message so CI analysis can proceed to Android tests and builds.
- Synchronize product version 0.4.287, web stage 4.388 and Android build number 4388.

## Stage 4.387 — disambiguate Android batch outputs before saving

- Reserve output basenames per conversion run and apply a bounded suffix to repeated names before both batch-folder writes and Android save dialogs. Keep simple and compound extensions intact, skip suffixes already reserved by another output, and retain overwrite-existing only for the first same-name result.
- Synchronize product version 0.4.286, web stage 4.387 and Android build number 4387.

## Stage 4.386 — query actual names for Android save destinations

- Query a saved content URI from both batch-folder output and the Android save dialog, so completion status reflects the provider’s final document name. Keep the requested filename as fallback for non-content paths and providers without queryable names.
- Synchronize product version 0.4.285, web stage 4.386 and Android build number 4386.

## Stage 4.385 — report actual Android batch output names

- After saving into a selected SAF output folder, query the created document's display name and show it in the per-book completion status.
- Fall back to the requested output name when a provider cannot return a display name.
- Synchronize product version 0.4.284, web stage 4.385 and Android build number 4385.

## Stage 4.384 — prevent output collisions within Android batches

- Track output basenames during each conversion run. Preserve the user’s overwrite choice for the first result and route later case-insensitive duplicates through the existing unique-name path.
- Synchronize product version 0.4.283, web stage 4.384 and Android build number 4384.

## Stage 4.383 — show source paths for Android folder imports

- Carry the source-relative label separately from the safe output base name in Android queue entries.
- Display source paths in the queue, screen-reader labels and per-book conversion status so duplicate flattened names are distinguishable.
- Synchronize product version 0.4.282, web stage 4.383 and Android build number 4383.

## Stage 4.382 — retain folder paths in Android queue identities

- Use the original relative SAF path for folder-import identity, separate from the flattened filename displayed and exported by the queue.
- Preserve cross-import deduplication for root-level files while distinguishing nested paths that share the same flattened display name.
- Synchronize product version 0.4.281, web stage 4.382 and Android build number 4382.

## Stage 4.381 — stream content identities for Android file selections

- Calculate path-backed file identities in bounded chunks and cache each key when the file is queued.
- Reuse the identity format from SAF folder imports and byte-backed selections, so repeat picks deduplicate across both Android import paths without buffering the file.
- Synchronize product version 0.4.280, web stage 4.381 and Android build number 4381.

## Stage 4.380 — content-aware Android folder deduplication

- Hash folder-import payloads during the existing bounded SAF-to-cache copy and pass the content identity to Flutter with the cached path.
- Reuse the same filename, byte length and dual 32-bit fingerprints as individual-file selections. This avoids duplicate same-content queue entries while preserving distinct same-size books.
- Delete validated cache handoffs that do not remain in the queue, preventing repeated duplicate or over-limit imports from accumulating temporary copies.
- Synchronize product version 0.4.279, web stage 4.380 and Android build number 4380.

## Stage 4.379 — collision-safe cover assets in Android exports

- Generate distinct identifiers for the cover-specific copy of a shared image, avoiding collisions with source asset IDs and inline markers.
- Preserve the original marker for chapter references and apply the cover transform only to the uniquely identified cover asset.
- Synchronize product version 0.4.278, web stage 4.379 and Android build number 4379.

## Stage 4.378 — register independent cover payloads in browser EPUB exports

- Add a collision-safe EPUB resource when browser-local cover processing produces bytes that differ from the shared inline image resource.
- Keep EPUB 2 cover metadata and EPUB 3 cover-image properties aligned with the actual processed cover payload.
- Synchronize product version 0.4.277, web stage 4.378 and Android build number 4378.

## Stage 4.377 — separate cover and interior image optimization

- Add independent cover and interior image optimization switches to Desktop, browser-local Web, self-hosted native conversion and offline Android.
- Preserve source image resources when cover and inline uses need different transforms; retain per-image exclusions and let each format exporter emit a distinct cover payload where required.
- Keep both scopes enabled by default and persist the scope choices in Desktop, Web and Android settings.
- Synchronize product version 0.4.276, web stage 4.377 and Android build number 4377.

## Stage 4.376 — per-image optimization controls

- Add a per-book image preview toggle to opt individual embedded images out of export optimization in Desktop, browser-local Web, self-hosted native conversion and offline Android.
- Preserve excluded resource bytes and show the original instead of a misleading processed preview. Store per-book edits as source paths only.
- Reject the native-only exclusion option when Calibre is explicitly selected; keep GitHub Pages conversion local.
- Synchronize product version 0.4.275, web stage 4.376 and Android build number 4376.

## Stage 4.375 — format-aware cover edit controls

- Disable browser cover selection/removal when the selected output cannot embed a cover, and show a localized explanation while retaining the ability to clear a pending edit.
- Mark per-book cover inspection/replacement/removal and the Desktop, browser-local, native API and Android offline paths complete in the project checklist. Record the current Android offline output boundary.
- Synchronize product version 0.4.274, web stage 4.375 and Android build number 4375.

## Stage 4.374 — offline Android cover controls

- Add per-book cover selection, removal and reset to the Android image preview sheet. Keep edits in the queue item and apply them to offline EPUB, FB2 and FB3 exports without copying image payloads.
- Use offline conversion for edited covers so source asset identities remain consistent and never send a mismatched path to the native API.
- Synchronize product version 0.4.273, web stage 4.374 and Android build number 4374.

## Stage 4.373 — per-book cover selection and removal

- Add output-only per-book cover replacement/removal by selecting an embedded image. Native/Desktop, browser-local conversion and the self-hosted API resolve the selection against the imported image resource path; source book bytes remain unchanged.
- Keep the existing browser image dialog and navy/lime visual style, with RU/EN controls and clear native-engine/output-format constraints.
- Synchronize product version 0.4.272, web stage 4.373 and Android build number 4373. Android offline UI parity remains on the roadmap.

## Stage 4.372 — mobile workflow assertion alignment

- Update browser integration to verify the conversion controls use a vertical flex stack on mobile, matching the new workflow card layout.
- Synchronize product version 0.4.271, web stage 4.372 and Android build number 4372.

## Stage 4.371 — grouped settings integration alignment

- Update browser integration setup to expand visible grouped settings before manipulating their controls. Preserve the collapsed-by-default production layout.
- Synchronize product version 0.4.270, web stage 4.371 and Android build number 4371.

## Stage 4.370 — queue clarity and localized workflow labels

- Add the localized empty queue message to the initial page state and keep it available after clearing selected books. Center the local engine status in the output panel.
- Translate the output/settings accessibility region and AZW8 label in Russian and English.
- Synchronize product version 0.4.269, web stage 4.370 and Android build number 4370.

## Stage 4.369 — workflow-first browser layout

- Reorganize the web workflow into a source queue, output panel and task-based collapsible settings, retaining the current dark navy and lime visual style. The layout places the primary conversion action next to the queue on desktop and stacks the panels on mobile.
- Add RU/EN labels for workflow steps, queue count and the empty state. All conversion options remain available in grouped settings.
- Synchronize product version 0.4.268, web stage 4.369 and Android build number 4369.

## Stage 4.368 — per-book metadata edits for MOBI and KF8

- Apply metadata overrides to native MOBI, AZW, AZW3 and AZW8 output, browser-local MOBI/KF8 output and Android server-assisted native conversion.
- Support title, authors, language, identifiers, subjects, description, publisher and date. Reject series edits because these adapters do not represent them.
- Synchronize product version 0.4.267, web stage 4.368 and Android build number 4368.

## Stage 4.367 — per-book metadata edits for FB3 export

- Apply selected metadata edits to native FB3 and FB3.zip, browser-local FB3 and FB3.zip, and offline Android FB3 and FB3.zip. Desktop, self-hosted Web and server-assisted Android use the native FB3 adapter.
- Support title, authors, language, subjects, description, publisher, date and identifiers; reject series fields because the FB3 adapter does not currently represent them. Keep source books unchanged.
- Synchronize product version 0.4.266, web stage 4.367 and Android build number 4367.

## Stage 4.366 — bound Android lazy source reads

- Stream path-backed queued books into a bounded buffer. Stop immediately if a source grows beyond the configured per-file ceiling, and reject it if the byte count no longer matches the original size.
- Apply the same size ceiling to byte-backed selections passed through the shared loader. This keeps changes between queueing and conversion from causing an oversized in-memory read.
- Synchronize product version 0.4.265, web stage 4.366 and Android build number 4366.

## Stage 4.365 — per-book metadata edits for FB2 export

- Apply selected metadata edits to native FB2 and FB2.zip output, browser-local FB2 and FB2.zip, and offline Android FB2 and FB2.zip. Self-hosted Web and Android can pass the same edits through the native API.
- Preserve source books; write title, authors, language, series and index, subjects, description, publisher, date and identifiers through each FB2 adapter. Keep unrelated EPUB behavior unchanged.
- Synchronize product version 0.4.264, web stage 4.365 and Android build number 4365.

## Stage 4.364 — offline Android EPUB metadata editing

- Edit title, authors, language, series, series index, subjects, description, publisher, date and identifiers from a queued book’s file menu.
- Apply selected changes during offline EPUB 2, EPUB 3 and KEPUB export, or pass them to the connected native API. Keep the source file untouched and preserve unrelated EPUB metadata.
- Recognize the explicit EPUB2 and EPUB3 filename extensions as EPUB inputs. Synchronize product version 0.4.263 and Android build number 4364.

## Stage 4.363 — browser-local EPUB metadata editing

- Edit per-book metadata on GitHub Pages and export it to EPUB 2, EPUB 3 or KEPUB without uploading the source.
- Preserve the source identifier and unrelated EPUB metadata. Remove outdated refinements when a field is replaced or cleared, and write the resulting series and index in the target EPUB format.
- Synchronize product version 0.4.262 and Android build number 4363.

## Stage 4.362 — native EPUB metadata editing

- Edit title, authors, series, series index, language, subjects, description, publisher, date and identifiers per queued book in Desktop and self-hosted Web.
- Apply changes only to native EPUB export, including EPUB 2, EPUB 3 and KEPUB. Preserve the source book and unrelated package metadata. Omit a field to retain its value or select it and leave it blank to clear it.
- Expose the source metadata through the native API and accept validated `metadata_overrides` in conversion options.
- Synchronize product version 0.4.261 and Android build number 4362.

## Stage 4.361 — image processing presets

- Add Original, Photo, 4 gray levels, 16 gray levels, Monochrome engraving, Document and Custom presets to Desktop, Web and Android image settings.
- Keep an explicit image preset when switching reader profiles, while updating image size and JPEG quality. Manual tonal adjustments select Custom.
- Honor the native EPUB 2 output selection when the destination uses the standard `.epub` extension.
- Synchronize product version 0.4.260 and Android build number 4361.

## Stage 4.360 — Android offline and native API image previews

- Add per-book image navigation to the Android file menu. Display source dimensions, source and processed sizes, and the result of the configured offline raster transform.
- Recognize declared EPUB covers even when omitted from the reading order. Preserve supported EPUB and FB2 cover references during Android export.
- Add a native API image inventory and preview endpoint. Self-hosted Web uses the connected native engine for previews on its conversion routes. GitHub Pages continues to process previews locally.
- Synchronize product version 0.4.259 and Android build number 4360.

## Stage 4.359 — book image previews for Desktop and Web

- Inspect the cover and embedded resources of an individual queued book. Browse original and processed PNG and JPEG images with dimensions and encoded byte sizes, and identify unsupported image formats.
- Use the actual image export transform for previews. Keep EPUB 2 cover metadata tied to the regenerated manifest ID, and preserve a standalone cover in native EPUB export.
- Open the FBZ alias through the same importer as FB2.zip and route EPUB2/EPUB3 suffixes through the browser EPUB importer.
- Synchronize product version 0.4.258 and Android build number 4359.

## Stage 4.358 — cross-platform tonal image settings

- Add brightness, contrast, background whitening, 2/4/16/256 gray levels and optional Atkinson or Floyd–Steinberg dithering to Desktop, browser-local Web, Android offline and the native API. Preserve the previous Atkinson selection when loading preferences.
- Keep animated PNGs intact and preserve PNG transparency. Apply JPEG quality even when an image fits its size limit.
- Run Android offline conversion in worker isolates and apply image processing to EPUB 2 exports. Keep server-side input and output in separate paths so books can be re-exported in the same format. Regenerate the browser format policy from its checked-in WAT source.
- Synchronize product version 0.4.257, browser stage and Android build number 4358.

## Stage 4.357 — lazy Android source loading and bounded conversion workers

- Android queue entries retain source paths and sizes; source bytes are loaded only for the active conversion/analysis operation. Folder-import handoffs stay in private cache while queued and are cleaned on removal/clear, with startup orphan cleanup as a crash-recovery fallback.
- Add persisted 1–4-book conversion concurrency (default 1), bounded batches, and sequential SAF output writes.
- Physical-device checks for Downloads, Files, Drive, removable SD storage, provider revocation and memory pressure remain open.

## Planned — cross-platform metadata and embedded-image editor

Requested 2026-12-13. This is a new feature backlog, not an implemented stage.

- [x] Support per-book EPUB metadata edits on Desktop, browser-local Web, self-hosted Web and offline Android (Stages 4.362–4.364).
- [x] Extend output-only metadata overrides to native, browser-local and Android offline FB2/FB2.zip output, with self-hosted Web and Android native API support (Stage 4.365).
- [x] Extend metadata edits to FB3 and FB3.zip across native, browser-local and Android offline adapters. Reject series edits on FB3 because those fields are not represented by the adapter (Stage 4.367).
- [x] Extend output-only metadata overrides to FB3, MOBI and KF8 according to each adapter’s capabilities (Stages 4.367–4.368).
- [x] Add per-book cover inspection, replacement, removal and reset with consistent resource references (Stages 4.373–4.374).
- [x] Extend the image preview to Android offline and the optional native API (Stage 4.360).
- [x] Reuse the export image transform for PNG/JPEG and report unsupported preview formats.
- [x] Add Original, Photo, 4 gray levels, 16 gray levels, Monochrome engraving, Document and Custom image processing presets independent of device profiles (Stage 4.361).
- [x] Support independent cover and interior image settings across Desktop, browser-local Web, self-hosted API and offline Android (Stage 4.377); per-image opt-out applies within the enabled scope.
- [x] Implement Desktop, browser-local Web, Android offline and optional native API paths; keep GitHub Pages independent of a server (Stages 4.373–4.374). Offline Android applies cover edits to EPUB, FB2 and FB3; Stage 4.391 passes edits through the native API for its supported output formats.
- [ ] Add broader cross-platform fixtures for metadata round trips, preview/export equivalence, resource references, bounded memory and malformed inputs. Stage 4.408 adds native EPUB-to-FB2/FB3 and ZIP-wrapper metadata/resource-reference round trips. Stage 4.409 aligns the Android metadata editor's AZW8 guidance with native export support.
- [x] Keep Android image-preview validation errors localized and verify analysis, tests and platform builds in CI (Stages 4.392–4.393).
- [ ] Continue existing SAF URI lazy-read, queue memory, format parity and physical-device validation backlog.

## Stage 4.356 — bounded concurrent path-based Desktop conversion

- Desktop queue entries remain filesystem paths rather than preloaded book payloads. Each conversion worker opens its source only after acquiring one of the configured worker slots.
- Add a persisted 1–8 concurrent-book setting (default 1), bounded execution, collision-free output naming, and per-book failure isolation.
- Android currently retains its byte-backed queue; migrate it to durable document references and lazy reads in a dedicated follow-up so SAF provider access, permission persistence, folder imports and server uploads remain correct.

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
- Run the Python, Flutter analysis/unit, Android SAF JVM/APK/emulator, browser integration, Desktop bundle and Pages workflows before merge.
- Harden the Android emulator smoke test to recover transient ADB transport disconnects (including package-service broken pipes) before retrying APK installation.
- Physical-device layout verification across compact and large Android screens remains outstanding.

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

## Stage 4.340 — stabilize Desktop reference proportions in collapsed and expanded settings

- Keep the Desktop book queue and lower settings region close to the supplied reference's 4:3 vertical split at startup and common window sizes.
- Prevent the hidden advanced-settings form from inflating the collapsed settings pane through the QScrollArea content-derived size hint by using an ignored vertical size policy.
- Install the central widget before applying initial splitter sizes so the ratio is applied against an active layout.
- Preserve user drag-resizing, the 190 px settings minimum, scrollable advanced options and the fixed output/advanced-toggle/footer positions in both collapsed and expanded states.
- Add Qt regression checks for the 4:3 pane ratio, collapsed advanced-scroll size policy and common window geometries.
- Keep package version 0.4.256; synchronize the project stage to 4.340 and Android build number to 4340. GitHub Pages KFX remains disabled.
- Automated Python, Desktop Qt, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and Pages validation is required before merge.
- Manual Windows high-DPI visual verification remains outstanding.

## Stage 4.339 — align Desktop layout and Android launcher identity

- Match the Desktop vertical splitter to the supplied reference: the book queue and lower settings region start at equal proportions, while the output-format row, advanced-settings toggle and conversion footer retain their positions.
- Preserve the resizable splitter, minimum settings height, scrollable advanced settings and footer outside the advanced-settings scroll area in both collapsed and expanded states.
- Replace Android's green launcher artwork with the same dark document-and-arrow visual identity used by the Desktop SVG, including the matching navy, paper, slate, teal and blue palette for legacy and adaptive launcher assets.
- Add regression coverage for the reference splitter proportions, control visibility in both advanced-settings states and Android icon palette/shape contracts.
- Keep package version 0.4.256; advance the synchronized project stage to 4.339 and Android build number to 4339. GitHub Pages KFX remains disabled.
- Automated Python, Desktop Qt, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android launcher rendering and manual Windows high-DPI layout verification remain manual validation items.

## Stage 4.338 — reject truncated Android SAF folder-cache reads

- Treat the native handoff file length observed before streaming as an integrity boundary: a cache file that shrinks or otherwise yields fewer bytes during the read is rejected instead of being queued as a silently truncated ebook.
- Preserve the existing incremental upper-bound check for cache files that grow while being read; successful imports must now match the original reported byte length exactly.
- Keep per-file and aggregate queue limits, canonical app-cache ownership checks, supported-extension filtering, duplicate detection and unconditional cleanup of validated handoff files.
- Add a deterministic Flutter regression test for a file changing between the size check and the stream read, proving that no partial book is queued and the temporary handoff is removed; add a Python source-contract guard.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.256, Stage 4.338 / Android build 4338; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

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

- Resolve each native folder-import cache path before validating its accompanying display-name metadata.
- If the native handoff contains a missing/invalid name but a valid cache path, count the entry as a read failure and still remove its temporary file in the existing `finally` cleanup path.
- Count entries with a missing or invalid cache path as read failures instead of silently dropping them.
- Preserve the existing supported-extension filter, per-book 128 MiB ceiling, aggregate 256 MiB queue budget, 1,000-book limit, bounded streaming reader and duplicate checks.
- Add Flutter regression coverage for malformed name/path metadata and prove that a cache file referenced by a malformed entry is removed; add Python source-contract coverage for the cleanup ordering.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.254, Stage 4.336 / Android build 4336; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Pin the Linux x64 Desktop bundle to Ubuntu 24.04 after the rolling `ubuntu-latest` image moved to Ubuntu 26.04, where the existing Qt runtime package set is no longer available; keep the Linux ARM64 target on Ubuntu 24.04 ARM.
- Harden the API 35 Android emulator smoke installer against transient package-integrity verification timeouts: disable the verifier and its ADB install gate, set an allow-on-timeout response, and retry only the specific verification-timeout failure while preserving bounded subprocess timeouts and the final process-launch assertion.
- Add Python source-contract coverage for the verifier configuration, bounded retry policy and application process check.
- Pin the WebAssembly tool audit to Ubuntu 24.04 because the rolling Ubuntu 26.04 runner image does not currently provide the `wabt` package required by the `wat2wasm` conformance check.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.335 — clean orphaned Android SAF handoff files on process startup

- Remove stale top-level cache files owned by the SAF folder-import and batch-output handoff when the Android Flutter engine is first configured after process start.
- Restrict cleanup to regular files using the dedicated `einkxt-folder-` and `einkxt-output-` prefixes; preserve unrelated cache files, directories and nested contents.
- Guard startup cleanup with a process-wide synchronized one-time gate so Activity/FlutterEngine reconfiguration cannot delete a handoff created later in the same process.
- Keep cleanup best-effort so an inaccessible cache entry cannot prevent the Android application from starting.
- Add framework-independent Kotlin/JVM tests for owned-file deletion, preservation of unrelated files/directories and missing/non-directory cache roots, plus Python source-contract checks for the startup gate and cleanup policy.
- Replace deprecated Kotlin `createTempDir` usage in the new JVM test with `kotlin.io.path.createTempDirectory` to keep current Kotlin compiler diagnostics clean.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.253, Stage 4.335 / Android build 4335; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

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

## Stage 4.332 — bound Android SAF collision filenames

- Keep collision-generated output names within the same 180 UTF-16-unit SAF filename limit as the original sanitized name; suffixes no longer push long filenames beyond the policy bound.
- Preserve recognized compound ebook extensions (.kepub.epub, .fb2.zip, .fb3.zip) when adding collision suffixes, so the resulting document keeps the correct extension-derived MIME type.
- Truncate collision stems by Unicode code point, never splitting a surrogate pair, and keep the suffix before the original extension.
- Add framework-free JVM regression tests for long simple and compound extensions, canonical MIME types and supplementary Unicode characters; extend Python source-contract coverage for the production collision path.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.250, Stage 4.332 / Android build 4332; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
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

## Stage 4.330 — test desktop splitter sizing across common window geometries

- Extend the Qt desktop UI regression suite to exercise the book-list/settings splitter at 800×600, 1024×768, 1366×768 and 1920×1080 window sizes.
- Verify the list remains usable, the settings pane respects its 190 px minimum, neither pane is collapsible, and dragging the splitter expands and contracts the settings pane without violating the minimum.
- Keep the Stage 4.312 2:1 initial splitter proportions and 8 px handle unchanged; this stage adds automated geometry coverage rather than changing layout behavior.
- Preserve the existing manual Windows Desktop verification item; offscreen Qt tests do not replace testing on physical Windows displays and high-DPI configurations.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.248, Stage 4.330 / Android build 4330; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit tests, Android APK/emulator smoke, browser integration, Desktop bundle and GitHub Pages validation is required before merge.

## Stage 4.329 — harden Android SAF output names and MIME types

- Sanitize every output filename at the native Android Storage Access Framework boundary, including filenames produced by local/offline conversion and method-channel callers.
- Replace path separators, platform-reserved filename characters, ISO controls and Unicode formatting/bidirectional controls; trim trailing dots/spaces, protect reserved Windows device names, and bound the result without splitting Unicode surrogate pairs.
- Derive the SAF document MIME type from the sanitized filename extension inside Android rather than trusting a MIME string supplied over the Flutter method channel.
- Preserve compound EPUB/KEPUB and FB2/FB3 ZIP extensions, plain FB3 packages and the FBZ alias and map supported document formats to their canonical MIME types; unknown formats use `application/octet-stream`.
- Add Python source-contract regression tests for sanitization order, path/control/format filtering, reserved names, Unicode-safe length bounds, extension-based MIME selection and rejection of the caller-provided MIME field.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.247, Stage 4.329 / Android build 4329; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit tests, Android APK/emulator smoke, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.328 — validate Android native API response filenames

- Decode RFC 5987 response filenames defensively; malformed percent-encoding falls back to a safe source-derived filename instead of aborting conversion.
- Reject response filenames containing path separators, control/format characters, platform-reserved filename characters, reserved device names, empty or dot-only stems, and excessive lengths.
- Require the server-provided filename extension to match the selected output format, including compound extensions such as `.fb2.zip` and `.kepub.epub`.
- Derive the output MIME type from the selected output format rather than trusting an unverified server response header before creating a document through Android SAF.
- Add Flutter regression coverage for traversal attempts, mismatched extensions, malformed RFC 5987 values, Unicode filenames, compound extensions and MIME spoofing, plus Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.246, Stage 4.328 / Android build 4328; refresh every audited browser cache key and retain GitHub Pages KFX disabled.
- Automated Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.327 — bound Android native API response bodies

- Bound Android native API JSON responses to 8 MiB and binary conversion/repair responses to a configurable 256 MiB default.
- Reject oversized responses using both Content-Length preflight checks and incremental streamed-byte accounting, including chunked responses without a declared length.
- Preserve the existing response idle timeout while preventing an untrusted or misconfigured server from growing the Android app's response buffer without limit.
- Add Dart regression coverage for oversized binary responses and extend Python source-contract checks for bounded readers.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.245, Stage 4.327 / Android build 4327; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- [x] Automated release validation completed: Python workflow [48491200918](https://github.com/evoll/EInkXTBookConverter/actions/runs/48491200918), Flutter/Android workflow [48491200912](https://github.com/evoll/EInkXTBookConverter/actions/runs/48491200912), and GitHub Pages build/deploy [48491200903](https://github.com/evoll/EInkXTBookConverter/actions/runs/48491200903) all passed. The Android emulator smoke installed and launched the universal APK successfully; Desktop smoke, browser integration, Markdown conformance, release archive/package checks, Python version audit and all five Desktop bundle targets passed in post-merge Python workflow [48492239304](https://github.com/evoll/EInkXTBookConverter/actions/runs/48492239304).

## Stage 4.326 — fail closed on Android SAF provider query failures

- Treat a null child-document cursor as a provider enumeration failure instead of reporting an apparently successful empty folder import.
- Require a successful output-folder listing before selecting a collision-free output filename; never assume a folder is empty when its provider query failed.
- Keep provider exceptions visible to the existing folder-import/output-save error paths and preserve cursor cleanup with `use`.
- Add source-contract regression tests for both input traversal and output-name collision checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.244, Stage 4.326 / Android build 4326; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.325 — bound Android SAF folder-import extension filters

- [x] Normalize folder-import suffixes and accept only bounded ASCII extension tokens; compound ebook suffixes remain supported.
- [x] Reject empty/invalid extension allowlists instead of interpreting them as an unrestricted file filter.
- [x] Reject raw method-channel allowlists with more than 128 entries before normalization or recursive traversal.
- [x] Add Python regression guards for extension filtering, compound suffix normalization and recursive import safety limits.
- [x] Synchronize Python/runtime/Web/Android metadata to 0.4.243, Stage 4.325 / Android build 4325, and refresh every audited browser module cache key; keep GitHub Pages KFX disabled.
- [ ] Run and record Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.324 — enforce Android native API upload limits consistently

- [x] Centralize the server-advertised upload-size ceiling in the shared Android multipart transport.
- [x] Apply the same preflight check to conversion, chapter-split preview, EPUB audit, repair and verification.
- [x] Reject oversized payloads before opening an HTTP request; retain the documented 64 MiB fallback until a successful capability handshake provides a server limit.
- [x] Add an integration regression covering all five operations and asserting that no POST request is sent for oversized input.
- [x] Synchronize Python/runtime/Web/Android metadata to 0.4.242, Stage 4.324, Android build 4324 and all versioned browser assets; keep GitHub Pages KFX disabled.
- [x] Execute and record Python, Flutter/Android and GitHub Pages release-validation workflows.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

### Stage 4.324 validation record

- Pull-request Python workflow [48301441065](https://github.com/evoll/EInkXTBookConverter/actions/runs/48301441065) and post-merge Python workflow [48303712623](https://github.com/evoll/EInkXTBookConverter/actions/runs/48303712623) passed: 591 tests passed, 3 skipped, 5 warnings. Browser integration, web smoke, package/release archive smoke, Python version audit, Markdown conformance, Desktop smoke and all five Desktop bundle targets passed.
- Pull-request Flutter workflow [48301441241](https://github.com/evoll/EInkXTBookConverter/actions/runs/48301441241) and post-merge Flutter workflow [48303712546](https://github.com/evoll/EInkXTBookConverter/actions/runs/48303712546) passed: Dart analysis reported no issues, all 134 Flutter tests passed, debug/ARM64/ARM32/universal APK builds and certificate verification passed, and Android emulator universal-APK install/launch smoke passed.
- GitHub Pages workflow [48303712633](https://github.com/evoll/EInkXTBookConverter/actions/runs/48303712633) completed build and deployment successfully with the Web manifest at version 0.4.242 / Stage 4.324.

## Stage 4.323 — align Android API upload bounds and sanitize Unicode labels

- [x] Raise the validated native API upload ceiling to 2048 MiB, matching the server's configurable maximum rather than rejecting the exact 2 GiB boundary.
- [x] Reject C0/C1 control characters, invisible formatting marks and bidirectional control characters in server-advertised format labels; fall back to the normalized format ID.
- [x] Add Flutter tests for the 2 GiB maximum, over-limit values, C1 controls and bidi spoofing.
- [x] Synchronize package/runtime/Web/Android metadata to 0.4.241, Stage 4.323, Android build 4323, and all versioned browser assets; keep GitHub Pages KFX disabled.
- [x] Execute and record Python, Flutter/Android and GitHub Pages release-validation workflows.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

### Stage 4.323 validation record

- Python push workflow [48291360443](https://github.com/evoll/EInkXTBookConverter/actions/runs/48291360443) passed: 591 tests passed, 3 skipped, 5 warnings; package/release smoke, browser integration, web smoke, Markdown conformance, Python version audit, Desktop smoke and all five Desktop bundle targets passed.
- Flutter Android push workflow [48291360341](https://github.com/evoll/EInkXTBookConverter/actions/runs/48291360341) passed: Dart analysis reported no issues, all 132 Flutter tests passed, APK build/signing checks completed, and Android emulator install/launch smoke passed.
- GitHub Pages workflow [48291360437](https://github.com/evoll/EInkXTBookConverter/actions/runs/48291360437) completed build and deployment successfully.

## Stage 4.322 — validate Android native API capability metadata

- [x] Validate server-advertised output-format identifiers and display labels before exposing them to the Flutter converter.
- [x] Filter input suffixes to bounded, safe dotted extensions while retaining compound extensions such as `.fb2.zip`.
- [x] Reject invalid advertised upload limits; use 64 MiB only when the server omits the field.
- [x] Expose KFX only when the server health feature flag and KFX output catalog entry are both present.
- [x] Add Flutter tests for malformed format IDs, control characters, unsafe suffixes, invalid upload-size values and KFX feature gating.
- [x] Synchronize package/runtime/Web/Android version to 0.4.240, Web stage 4.322, Android build 4322 and all versioned browser assets. Keep KFX disabled on GitHub Pages.
- [ ] Execute and record Python, Flutter/Android and GitHub Pages release-validation workflows.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.321 — synchronize release versions across platforms

- [x] Bump Python package/runtime and Web manifest version from 0.4.238 to 0.4.239.
- [x] Update the visible Web badge, HTML version/stage metadata and all versioned browser module/WASM cache keys to Stage 4.321.
- [x] Synchronize Flutter Android versionName 0.4.239 and build number 4321.
- [x] Keep GitHub Pages KFX disabled; no conversion capability or format policy changed in this metadata-only release.
- [ ] Execute and record Python, Flutter/Android and GitHub Pages release-validation workflows.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.320 — validate restored Android output formats against runtime catalogs

- [x] Keep the converter's initial output selection inside the known local format catalog while saved settings are being restored.
- [x] Preserve a server-only saved output ID and restore it only after the configured server successfully advertises that format.
- [x] Add pure Dart tests for local formats, server-only formats before/after capability discovery, unknown IDs and malformed value types.
- [x] Extend Python source-contract regression coverage to verify validation happens before the UI can build and server-only restoration happens after capability discovery.
- [x] Synchronize Android build 4320, Web stage 4.320, browser cache keys and package version 0.4.238.
- [x] Execute and record Python regression, Dart analysis/unit tests, Android APK/emulator workflows and GitHub Pages deployment.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.319 — reject non-finite Android restored preferences

- [x] Extract strict persisted-value readers for booleans, allowlisted strings and bounded integers into a pure Dart helper.
- [x] Reject non-numeric, NaN and infinite numeric values before conversion; clamp finite values before rounding.
- [x] Add executable Flutter unit tests for numeric bounds, non-finite values, fallback handling, booleans and allowlisted choices.
- [x] Synchronize Android build 4319, Web stage 4.319, browser cache keys and package version 0.4.238.
- [x] Execute Python regression, Dart analysis/unit tests, Android APK builds/emulator smoke and GitHub Pages deployment; validation results are recorded below.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

### Stage 4.319 validation record

- Pull-request Python workflow [48185657020](https://github.com/evoll/EInkXTBookConverter/actions/runs/48185657020) completed successfully: 591 passed, 3 skipped, 5 warnings. Version audit, browser integration, web smoke, Desktop smoke/bundles, package/release archive smoke, Python version audit and Markdown conformance passed; all five Desktop bundle targets passed.
- Pull-request Flutter workflow [48185656904](https://github.com/evoll/EInkXTBookConverter/actions/runs/48185656904) completed successfully: version audit, Dart analysis, 124 Flutter tests (including the new preference-value tests), debug/ARM64/ARM32/universal APK builds, certificate verification and Android emulator install/launch smoke all passed.
- Post-merge Pages workflow [48188188427](https://github.com/evoll/EInkXTBookConverter/actions/runs/48188188427) completed build and deployment successfully.
- Post-merge Python workflow [48188188308](https://github.com/evoll/EInkXTBookConverter/actions/runs/48188188308) completed successfully: 591 passed, 3 skipped, 5 warnings; browser integration, web smoke, Desktop smoke, package/release smoke, Python version audit, Markdown conformance and all five Desktop bundle targets passed.
- Post-merge Flutter workflow [48188188520](https://github.com/evoll/EInkXTBookConverter/actions/runs/48188188520) passed version audit, Dart analysis, 124 Flutter tests, debug/ARM64/ARM32/universal APK builds and certificate verification. Post-merge Android emulator install/launch smoke also completed successfully.
- The first Stage 4.319 Flutter attempt [48185359207](https://github.com/evoll/EInkXTBookConverter/actions/runs/48185359207) failed Dart analysis on a dangling library documentation comment; replacing it with a normal source comment resolved the lint, and the final pull-request/post-merge workflows passed.

## Stage 4.318 — complete transitive browser cache-key synchronization

- [x] Update MOBI and KF8 browser modules so all transitive imports use Stage 4.318 cache keys.
- [x] Extend the package/web version audit to inspect the MOBI and KF8 modules as well as HTML, app.js and local-converter.js.
- [x] Make the browser cache-busting regression test compare the shared key against the Web manifest stage.
- [x] Synchronize Android build 4318, Web stage 4.318 and package version 0.4.238.
- [x] Execute Python regression, browser integration, Desktop smoke/bundle, Pages build/deploy and Android validation workflows; full results are recorded below.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

### Stage 4.318 validation record

- Pull-request Python workflow [48180990143](https://github.com/evoll/EInkXTBookConverter/actions/runs/48180990143) completed successfully: 591 passed, 3 skipped, 5 warnings. Web version audit, browser integration, web smoke, desktop smoke, package/release archive smoke, Python version audit and Markdown conformance all passed; all five Desktop bundle targets (Windows, Linux x64/ARM64, macOS Intel/ARM64) passed.
- Pull-request Flutter workflow [48180991734](https://github.com/evoll/EInkXTBookConverter/actions/runs/48180991734) completed successfully: synchronized-version audit, Dart analysis, conversion unit tests, debug APK, ARM64/ARM32/universal release APKs and certificate verification passed. Its Android emulator installation/launch smoke also passed.
- Post-merge Pages workflow [48182548066](https://github.com/evoll/EInkXTBookConverter/actions/runs/48182548066) completed build and deployment successfully.
- Post-merge Python workflow [48182548107](https://github.com/evoll/EInkXTBookConverter/actions/runs/48182548107) passed the full test suite, browser integration, Desktop smoke, package/release smoke, Python version audit, Markdown conformance and web smoke. All five Desktop bundle targets (Windows, Linux x64/ARM64, macOS Intel/ARM64) passed.
- Post-merge Flutter workflow [48182548131](https://github.com/evoll/EInkXTBookConverter/actions/runs/48182548131) passed analysis, conversion tests, debug/ARM64/ARM32/universal APK builds and certificate verification. The post-merge emulator install/launch smoke also completed successfully.

### Stage 4.317 validation record

- Stage 4.317 Python pull-request workflow run [48180530356](https://github.com/evoll/EInkXTBookConverter/actions/runs/48180530356) exposed a transitive cache-key regression: 589 tests passed, 3 skipped and `tests/test_web_asset_cache_busting.py::test_web_runtime_assets_share_a_cache_busting_version` failed because MOBI/KF8 imports still referenced 4.315.0. This was not a successful validation; Stage 4.318 corrected the stale transitive imports.

## Stage 4.317 — synchronize browser cache keys and stage metadata

- [x] Align the browser HTML generator metadata, application-stage meta tag and footer tooltip with the Web manifest.
- [x] Advance CSS, app entrypoint, local-converter module, MOBI/KF8 imports and WebAssembly cache-busting keys to Stage 4.317.
- [x] Extend the automated web version audit and regression tests to detect stale cache-busting tokens.
- [x] Synchronize Android build 4317, Web stage 4.317 and package version 0.4.238.
- [x] Execute Python tests, browser integration, web smoke, GitHub Pages build/deploy and Android validation; the entrypoint metadata audit passed after Stage 4.317 corrected the stale HTML stage label.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

## Stage 4.316 — audit Android restored preference contracts

- [x] Extend regression coverage to the complete persisted preference restore boundary: language, appearance, reader profile, backend, processing preset, dropdown choices, strict booleans and bounded numeric values.
- [x] Guard the post-restore output-format reconciliation for offline and connected-server catalogs so stale or unsupported saved output IDs cannot remain selected.
- [x] Keep runtime behavior unchanged; this stage strengthens source-contract regression coverage for malformed, stale and forward-incompatible saved preferences.
- [x] Synchronize Android build 4316, Web stage 4.316 and package version 0.4.238.
- [x] Execute Python and Android workflows; the shared version audit failed because the HTML application-stage and footer tooltip remained at 4.315 while the manifest/package stage was 4.316. Stage 4.317 synchronized the HTML metadata and cache keys.
- [ ] Physical-device SAF provider validation from Stages 4.313–4.315 remains open; this source-contract audit does not replace device testing.

## Stage 4.315 — preserve shared Android input/output SAF grants

- [x] Detect when the selected input tree URI is also the active persisted batch-output destination.
- [x] Skip re-taking the read grant for that active output tree; preserve its already validated read/write grant pair.
- [x] Skip releasing the active output tree's read grant after folder import, while continuing to release temporary grants for other input trees.
- [x] Add source-contract regression coverage for conditional acquisition and release of shared SAF permissions.
- [x] Synchronize Android build 4315, Web stage 4.315 and package version 0.4.238.
- [ ] Verify same-folder input and batch-output behavior with real DocumentsUI providers on physical Android devices; emulator smoke does not emulate provider-specific permission semantics.

### Stage 4.315 validation record

- Implementation merged to main: commit `6db7425f41c9237d8b3ad4c20c98514f2c3ea3c2` (PR #117).
- Pull-request Python workflow: run [48145098851](https://github.com/evoll/EInkXTBookConverter/actions/runs/48145098851), completed successfully. Python tests, browser integration, Markdown conformance, desktop smoke, all five desktop bundle targets, package smoke, release archive smoke, Python version audit and source checkpoint passed.
- Pull-request Android workflow: run [48145098850](https://github.com/evoll/EInkXTBookConverter/actions/runs/48145098850), completed successfully. Flutter analysis, conversion tests, debug/ARM64/ARM32/universal APK builds, signing checks and Android emulator install/launch smoke passed.
- Physical-device SAF permission behavior remains open.

## Stage 4.314 — Android SAF input permission lifecycle

- [x] Release the persistable read grant for a selected input tree in a `finally` block after the recursive copy to app cache completes.
- [x] Release the temporary grant on both successful imports and traversal failures.
- [x] Preserve cleanup of partially copied cache files on failed traversal.
- [x] Keep the separately persisted batch output-tree grant intact; it remains necessary for subsequent writes.
- [x] Add source-contract regression coverage for permission acquisition, persisted-grant validation, recursive copy, failure cleanup and unconditional release.
- [x] Synchronize Android build 4314, Web stage 4.314 and package version 0.4.238.
- [ ] Verify normal existing-subfolder selection and import on physical Android devices with multiple DocumentsUI providers; protected roots remain OS-restricted by design.

### Stage 4.314 validation record

- Implementation merged to main: commit `4492cbdce0e28241fe27f1fd28e9df02200b5827` (PR #114).
- Pull-request Python workflow: run [48126706103](https://github.com/evoll/EInkXTBookConverter/actions/runs/48126706103), completed successfully. Python tests, browser integration, Markdown conformance, desktop smoke, all five desktop bundle targets, package smoke, release archive smoke, Python version audit and source checkpoint passed.
- Pull-request Android workflow: run [48126706010](https://github.com/evoll/EInkXTBookConverter/actions/runs/48126706010), completed successfully. Flutter analysis, conversion tests, debug/ARM64/ARM32/universal APK builds, signing checks and Android emulator install/launch smoke passed.
- Android artifact: `EInkXTBookConverter-0.4.238-android` (ID `16196528771`), SHA-256 `841c0f7483fdcbbe7a457eeff8d941df1e32ff3339be4f5868a64fb5d32480aa`.
- Post-merge main commit: `caea682ece3a3ef91f3e76f8388451489792cf2e` (PR #115 metadata synchronization).
- Post-merge Python / Desktop / Web workflow: run [48136118094](https://github.com/evoll/EInkXTBookConverter/actions/runs/48136118094), completed successfully. Python tests, web smoke, Chromium browser integration, Markdown conformance, desktop smoke, package/release archive smoke, Python version audit, and Windows x64, Linux x64/ARM64, macOS x64/ARM64 bundle jobs passed.
- Post-merge GitHub Pages workflow: run [48136118176](https://github.com/evoll/EInkXTBookConverter/actions/runs/48136118176), build and deploy completed successfully. Artifact `github-pages` (ID `16200868217`), SHA-256 `54c8e69dd429eaeac882da235227f774cfa3c25fc381a2ab271115e54ecd26eb`.
- Post-merge Android workflow: run [48136118096](https://github.com/evoll/EInkXTBookConverter/actions/runs/48136118096), completed successfully. Flutter analysis, conversion tests, debug/ARM64/ARM32/universal APK builds, signing checks and Android emulator install/launch smoke passed.
- Post-merge Android artifact: `EInkXTBookConverter-0.4.238-android` (ID `16200899339`), SHA-256 `ded41d31039160c39e82aba1f16863d4901b913412c5a17f3fcf9ed6b9685c21`.
- Post-merge desktop/source artifacts and SHA-256:
  - `EInkXTBookConverter-0.4.238-osx-arm64` — `18690c4e409c635ee1d9dffcdebe8027d47c111413b403d6836bfc27a20ae1d4`
  - `EInkXTBookConverter-0.4.238-osx-x64` — `c2697dd333efd758a2b4fc4547c38eee0903a670fa39749e5201cf8f798ec160`
  - `EInkXTBookConverter-0.4.238-linux-arm64` — `5afd7cd835d141d5f1ff8e14d46c9a7a92c1bb88bebc87c608b3d940ba98158e`
  - `EInkXTBookConverter-0.4.238-linux-x64` — `fa723d14d4bba31bb8f5394f37a49ba504c564a80807c268096103c2f3559c44`
  - `EInkXTBookConverter-0.4.238-win-x64-installer` — `f03e64f919ec146f9a8cc21dd0f33d5825a6aa90be38486a7b2c23c77b81087f`
  - `EInkXTBookConverter-0.4.238-win-x64-portable` — `3a2e299c2e2a1b70f4e03019c60149bf3f918f0788cad00335e4ee9801611294`
  - `EInkXTBookConverter-source-caea682ece3a3ef91f3e76f8388451489792cf2e` — `4bc14f8ed96534ead532c397803eea22f8df7eb1d18d7510dd0ec4a1848598fc`
  - `markdown-conformance-report` — `ee2d496f704ab7137342a6243b2c3874de605a44b85a8793860e1fb391e1a90c`
- Android SAF import grants are released after copying selected-folder contents into the app cache. Emulator validation passed; physical-device DocumentsUI/provider behavior remains unverified.

## Stage 4.313 — Android navigation, appearance and SAF folder access

- [x] Add a persistent two-destination bottom navigation bar: Converter and Settings. The Converter queue is the default landing tab on every app launch.
- [x] Move server connection settings and backend preference controls out of the conversion queue and into Settings.
- [x] Move application language selection out of the AppBar into Settings; remove the overlapping language control from the converter screen.
- [x] Add System / Light / Dark appearance modes, with a proper light theme and readable semantic text colors. Persist the selected theme alongside app preferences.
- [x] Keep the selected-book queue, conversion options, EPUB tools and conversion actions in the Converter tab.
- [x] Explain Android Storage Access Framework restrictions in the folder picker UI. Require a persisted read grant for selected trees and fail clearly if the provider does not grant access.
- [x] Keep recursive import of supported ebook files from user-selected existing folders through DocumentsContract; Android 11+ protected roots (including storage root and Downloads root) remain OS-restricted and must not be bypassed.
- [x] Add widget coverage for default Converter landing, bottom navigation, and the relocated language/theme/server controls.
- [x] Synchronize Android build 4313 and Stage 4.313; package version remains 0.4.238.
- [ ] Verify on a physical Android device that a normal existing subfolder can be selected and recursively imported through its DocumentsUI/provider. OS-protected roots cannot be selected by design.

### Stage 4.313 post-merge validation record

- Main commit: `491f2639cfb7905795085183eb2d4ce3710772c8` (PR #111 squash merge).
- Python / Desktop / Web validation: workflow run [48087967841](https://github.com/evoll/EInkXTBookConverter/actions/runs/48087967841) completed successfully. Python tests, desktop smoke, browser integration, web smoke, Markdown conformance, package and release archive smoke, Python version audit, and Windows x64, Linux x64/ARM64, macOS x64/ARM64 desktop bundles all passed.
- GitHub Pages: workflow run [48087967680](https://github.com/evoll/EInkXTBookConverter/actions/runs/48087967680) completed successfully; build and deploy passed. Artifact `github-pages` (ID `16180522222`), SHA-256 `9012026b1bbbb89f9c642f9640453677741bbaf5ac38dfc5222e7b0b52ae145b`.
- Android: workflow run [48087967627](https://github.com/evoll/EInkXTBookConverter/actions/runs/48087967627) completed successfully. Flutter analysis, conversion unit tests, debug/ARM64/ARM32/universal APK builds, signing checks and Android emulator install/launch smoke all passed.
- Android artifact: `EInkXTBookConverter-0.4.238-android` (ID `16180967194`), SHA-256 `4a32e78a4769a16ab239f56839991d16e5565a2a9c3e17dff68826f4dee8890e`.
- Desktop artifacts and SHA-256:
  - `EInkXTBookConverter-0.4.238-osx-arm64` — `0a1639e4e6a7b9bc6f153440578b6d7807a842b7806555f9cb5e2e64fc2018e1`
  - `EInkXTBookConverter-0.4.238-osx-x64` — `5449afa21e0c50e6ba1033963a8ed656fa0e413d2a74ad4c902213af59c765e0`
  - `EInkXTBookConverter-0.4.238-linux-arm64` — `5104bcde832a4f2894b8b134d0503d67bd74b1e890fcdca0cadbc0646cf1d3e0`
  - `EInkXTBookConverter-0.4.238-linux-x64` — `0ccf54b11360f5f85899868282a1e4dc68ecb747ccdf22e4aa02f9decd4c9fd5`
  - `EInkXTBookConverter-0.4.238-win-x64-installer` — `6e68a74c483e76d151c4d89c40f46985313996425bbc463a01b2c61e18e718bc`
  - `EInkXTBookConverter-0.4.238-win-x64-portable` — `4b0198c95e8332423755403818efadc6bfec689c25922406441469a92a5b2191`
  - `EInkXTBookConverter-source-491f2639cfb7905795085183eb2d4ce3710772c8` — `8c962a3bb7da9e3f4d1f63af0eafa9032955f0a9740f67ea02a01186d95f0b10`
  - `markdown-conformance-report` — `6fdd6f68d7601198463fcb4df9acef28e9aedd3ed7de1c613dea2bfc4d6d1311`
- Android SAF folder selection and recursive import remain unverified on physical devices and real DocumentsUI providers. Emulator smoke does not close this item.

## Stage 4.312 — supported-input filtering and resizable desktop panes

- [x] Set the Desktop book-list/settings splitter to a 2:1 initial proportion with an 8 px handle and a 190 px settings minimum.
- [x] Hide the advanced-settings scroll viewport while collapsed; remove its fixed 285 px reservation and allow it to use available pane height when expanded.
- [x] Restrict Desktop file and folder queue insertion to supported ebook suffixes, including compound extensions; expose a supported-only file-dialog filter and retain the explicit KFX opt-in.
- [x] Restrict Web browse, folder and drag/drop ingestion to the local format catalog plus live self-hosted API input extensions; retain manifest/API KFX gating.
- [x] Revalidate Android picked and folder files at queue insertion against the local plus server-discovered extension catalog.
- [x] Add Desktop UI and Android extension-matching regression tests.
- [ ] Verify the new splitter proportions and dragging on Windows Desktop at common window sizes; user screenshot shows the previous pane consuming nearly half the available height.
- [ ] Physical-device Android picker/provider behavior remains a device validation item; queue-level validation is covered by code and unit tests.

## Stage 4.311 — cross-platform control-build checkpoint

- [x] Freeze the Stage 4.310 source baseline for a full validation pass; no conversion behavior is changed in this checkpoint.
- [x] Verify Python tests, web smoke and Chromium integration, pinned Markdown conformance/report audit, and all Windows/Linux/macOS desktop bundle jobs.
- [x] Verify Flutter analysis and unit tests, ARM64/ARM32/universal APK builds, signing checks, and Android emulator install/launch smoke.
- [x] Rebuild and deploy GitHub Pages; verify synchronized version metadata and that KFX remains disabled.
- [x] Record the exact main commit, workflow run IDs, artifact names and SHA-256 digests after successful post-merge runs.
- [ ] Keep physical-device SAF provider testing open; emulator smoke does not replace it.


### Stage 4.311 post-merge validation record

- Main commit: `436d3e460160a22f1f98073d7fb85b0c013717d6` (PR #106 squash merge).
- Python / Desktop / Web validation: workflow run [48049819527](https://github.com/evoll/EInkXTBookConverter/actions/runs/48049819527) completed successfully. Passed Python tests, browser integration, Markdown conformance and report audit, Desktop smoke, Windows x64 installer/portable bundles, Linux x64/ARM64 bundles, macOS x64/ARM64 bundles, package smoke, release archive smoke, Python version audit and Web smoke.
- GitHub Pages: workflow run [48049819616](https://github.com/evoll/EInkXTBookConverter/actions/runs/48049819616) completed successfully; build and deploy jobs passed. Pages artifact `github-pages` (ID `16163321067`), SHA-256 `3f33183d58ac35dc5ad69703cca8a94243ad8614733e756c9e0103fcc9fd63fd`.
- Android: workflow run [48049819628](https://github.com/evoll/EInkXTBookConverter/actions/runs/48049819628) completed successfully. Flutter analysis, conversion unit tests, debug/ARM64/ARM32/universal APK builds and certificate checks passed; Android emulator smoke installed the universal APK and confirmed the app process was running. The emulator needed a long cold boot; the first activity wait timed out, but the bounded retry returned `Status: ok` and the process check passed. This is emulator validation, not physical-device validation.
- Android artifact: `EInkXTBookConverter-0.4.238-android` (ID `16163621170`), SHA-256 `4580f21b17b097c8a20b1b1856081868a6e4ca7fb9c98488341b0b79b273bb9d`.
- Desktop artifacts and SHA-256:
  - `EInkXTBookConverter-0.4.238-osx-arm64` — `28d0e859bf93312078cba063c9b56fb474865982612322b9ea38c85e3c56e5c3`
  - `EInkXTBookConverter-0.4.238-osx-x64` — `81707ef07a7fc0acf6c3b33b2f9347f7248db075f39995fcfc3175a4a4b317bb`
  - `EInkXTBookConverter-0.4.238-linux-arm64` — `45052cc8b9c7cbbb1e3ba209012df2121c529ddcb5902848e51a25651d48adf7`
  - `EInkXTBookConverter-0.4.238-linux-x64` — `35cecfcc2a595d02ffda3fc08ca4c4c86d9e501209ddd7fdb24c786f4f8d5a4a`
  - `EInkXTBookConverter-0.4.238-win-x64-installer` — `a91cc15f7a0879d4a0271b995b3678348e1d90c734f331be2590d73d9f1fd702`
  - `EInkXTBookConverter-0.4.238-win-x64-portable` — `43ef885ce5733c23d27134a6fcc92002c8b4750fb49d3337ceb56e7df34b6fc6`
  - `EInkXTBookConverter-source-436d3e460160a22f1f98073d7fb85b0c013717d6` — `e576efafd1ec7fe90cc146ff403b79e3ce3c773083a98e93498604e99648416d`
  - `markdown-conformance-report` — `6989dc8a55a1bd5dd64defcb998599e768eae7ae4d65f2926ce7901631cc2679`
- Web manifest remains synchronized at version `0.4.238`, stage `4.311`; GitHub Pages KFX feature flag remains `false`.
- Physical-device SAF provider testing remains open. Emulator success does not close the outstanding Android permission/revocation, multi-provider or batch-folder validation.

## Stage 4.310 — make Android emulator launch smoke resilient

- [x] Launch the app through its explicit Android activity instead of Monkey, avoiding unrelated system-package startup failures.
- [x] Retry transient emulator launch failures and allow a longer application-process startup window before failing the smoke test.
- [x] Add workflow regression assertions for explicit launch and bounded retries.
- [ ] Continue physical-device validation of SAF batch-folder revocation and fallback behavior.

## Stage 4.309 — stop reusing a revoked Android batch destination

- [x] After a batch-folder write fails, clear the destination for the remainder of the current conversion run.
- [x] Continue with the per-file save dialog for the failed book and all remaining books instead of repeatedly retrying a revoked SAF grant.
- [x] Add regression coverage for the fallback transition.
- [ ] Validate grant revocation during a multi-book batch on physical Android devices and multiple SAF providers.

## Stage 4.308 — revalidate Android output-folder grants before writes

- [x] Recheck the persisted SAF read/write grant before every batch output document is created.
- [x] If a provider or user revokes access while the app remains open, clear the in-memory destination and persisted preference before returning a controlled save error.
- [x] Add regression coverage proving grant validation occurs before document creation.
- [x] Harden the Android emulator smoke install against slow streamed APK transfer and emulator package-verifier timeouts.
- [ ] Validate mid-session grant revocation and fallback behavior with multiple real SAF providers on physical Android devices.

## Stage 4.307 — validate restored Android output-folder grants

- [x] Restore the saved SAF output-tree URI only when Android still reports the matching persisted read and write grants.
- [x] Clear a stale saved destination when the provider or user has revoked either required grant.
- [x] Add regression coverage for URI-to-grant matching and stale-preference cleanup.
- [ ] Validate revocation and destination recovery with multiple real Storage Access Framework providers on physical Android devices.

## Stage 4.306 — atomic Android output-folder preference persistence

- [x] Commit the selected SAF output-tree URI synchronously before changing the active in-memory destination.
- [x] Release the previous folder grant only after the new URI has been committed successfully.
- [x] Roll back the newly acquired grant and retain the previous destination when preference persistence fails.
- [x] Add regression coverage for transaction ordering and rollback.
- [ ] Validate preference durability and grant rollback on physical Android devices and multiple Storage Access Framework providers.

## Stage 4.305 — persistent Android batch output destination

- [x] Persist the selected Storage Access Framework tree URI and restore it when the Flutter activity is recreated or the app restarts.
- [x] Preserve the previous output destination when the folder picker is cancelled.
- [x] Require and persist read/write permission grants before accepting a new destination.
- [x] Add regression coverage for URI persistence, cancellation and write-permission enforcement.
- [ ] Validate destination restoration and batch writes on physical Android devices and multiple Storage Access Framework providers.

## Stage 4.304 — manual Android build signing isolation

- [x] Make production keystore configuration conditional on a version-tag release.
- [x] Keep production certificate verification mandatory for tagged releases only.
- [x] Add regression coverage proving manual dispatch does not require production signing secrets.
- [ ] Execute the manual cross-platform build workflow and audit all resulting artifacts.

## Stage 4.303 — release workflow and cross-platform metadata

- [x] Synchronize the Web manifest, HTML metadata/footer and Android build number with the current stage.
- [x] Permit manual release workflow runs from the default branch for build validation while keeping publication tag-only.
- [x] Add regression coverage for manual dispatch and tag-only publication.
- [ ] Verify a complete tagged release end-to-end, including all platform assets and SHA-256 manifest.

## Stage 4.302 — Android offline capability documentation audit

- [x] Reconcile the Android offline input/output matrix with the implemented Flutter adapters: TXT, Markdown, FB2/FB2 ZIP/FBZ, FB3/FB3 ZIP, EPUB 2/3, KEPUB, RTF, DOCX, ODT and HTML/XHTML.
- [x] Remove stale claims that FB3 is unavailable offline; distinguish offline-supported formats from MOBI/AZW/KFX/PDF formats requiring the optional native API.
- [x] State format-specific fidelity boundaries explicitly; do not equate format selection support with complete specification or Desktop parity.
- [ ] Continue representative third-party corpus and physical-device validation; documentation alignment is not a substitute for runtime validation.

## Stage 4.301 — browser version tooltip synchronization

- [x] Keep the visible Web footer tooltip version and stage aligned with `pyproject.toml` and `web/version.json`.
- [x] Add an audit regression test that rejects stale footer tooltip metadata.
- [x] Validate Python tests, Flutter Android CI and GitHub Pages deployment.

## Stage 4.300 — cross-platform release metadata synchronization

- [x] Synchronize Python package/runtime/Desktop, self-hosted API, browser manifest/footer and Flutter/Android version to 0.4.238.
- [x] Derive Android build number 4300 from Stage 4.300 and retain the automated release-version audit.
- [x] Align all GitHub Pages runtime cache-busting keys to 4.300.0, including stylesheet, entry module, converter modules and WASM.
- [x] Document the current feature baseline, including Android offline EPUB audit/repair, EPUB 2, FB2 ZIP/FBZ and HTML export, chapter splitting, TXT/Markdown settings, batch output folders and RU/EN localization.
- [ ] Continue corpus and physical-device validation for Android format adapters; metadata synchronization does not imply complete format-level fidelity.

## Stage 4.299 — browser runtime asset cache-busting

- [x] Give all browser runtime modules, stylesheet, entry point and WASM payload a shared cache-busting key.
- [x] Add a regression test to prevent mixed cached runtime versions.

## Stage 4.281 — offline Android structure preview

- [x] Add an isolate-backed read-only structure analyzer for offline Flutter input formats.
- [x] Report chapter/section estimates, word and paragraph counts, missing-heading diagnostics, long-section warnings and target-size indicators.
- [x] Use the native API planner for supported server-only formats and local analysis for supported offline formats.
- [x] Add EPUB and plain-text analyzer regression tests.
- [ ] Validate analysis accuracy against the Desktop structural audit across representative EPUB, FB2, FB3, DOCX, ODT, HTML, Markdown and RTF corpora and physical Android devices.

## Stage 4.279 — browser structure audit and chapter-split parity

- [x] Match browser structure analysis to Desktop heading/section counts, missing-heading warnings, long-section warnings and heading-boundary split proposals.
- [x] Show chapter outline entries, estimated text sizes and over-target warnings in the browser preview.
- [x] Split browser output at existing heading-bearing top-level boundaries, retaining front matter and non-whitespace text nodes.
- [x] Add browser integration coverage for diagnostics and heading-based EPUB chapter splitting.
- [x] Keep static GitHub Pages KFX disabled and retain the explicit self-hosted reactivation path.
- [x] Synchronize package, runtime, browser and Flutter metadata to 0.4.236 / Stage 4.279 / Android build 4279.

## Stage 4.278 — Android offline FB3 OPC conversion

- [x] Import FB3 packages through the Flutter offline engine and resolve OPC root Book, description-to-body and body-to-image relationships.
- [x] Preserve title, authors, language, description, subjects, date, publisher, identifier, body hierarchy and supported validated raster images.
- [x] Export FB3 and FB3 ZIP wrappers using OPC content types and relationship parts.
- [x] Reuse bounded ZIP preflight, local-record validation, duplicate-path/symlink rejection, safe relationship resolution and image validation.
- [x] Add FB3 import/export, metadata, image, wrapper and unsafe-target regression tests.
- [ ] Validate against a representative corpus of third-party FB3 files and physical Android devices; unsupported extension-specific FB3 constructs remain documented limitations.

## Stage 4.277 — Android offline KEPUB compatibility

- [x] Accept `.kepub` and `.kepub.epub` inputs through the EPUB 3 importer and preserve safe package handling.
- [x] Expose KEPUB in the offline Android output catalog and write `.kepub.epub` packages.
- [x] Cover compound and short extension handling, MIME type and content round trips.
- [ ] Validate generated packages on Kobo firmware and a representative KEPUB fixture corpus; Kobo reading-statistics span generation remains outside this adapter.

## Stage 4.276 — Android offline RTF support

- [x] Add bounded RTF import with Unicode, ANSI codepage hex escapes, paragraph and line handling, and destination-group filtering.
- [x] Add RTF export with escaped control characters and Unicode/surrogate-pair encoding.
- [x] Expose RTF in Android offline input/output selection and add round-trip regression tests.
- [ ] Validate against a representative RTF corpus from Word, LibreOffice and WordPad on physical Android devices; advanced RTF styling, tables and embedded objects remain outside the plain-text adapter.

## Stage 4.275 — Browser FB3 OPC parity

- [x] Resolve root Book, description/body and body/image OPC relationships.
- [x] Resolve relationship targets relative to their source parts and reject unsafe/missing internal targets.
- [x] Support bounded nested FB3 packages in FB3 ZIP wrappers.
- [x] Preserve annotation, publisher, date, subjects, document ID, rights, author names and cover resources.
- [x] Add browser integration tests for relationship targets, metadata roundtrip and nested wrappers.
- [ ] Validate against a broader corpus of third-party FB3 files with non-canonical package layouts.

## Stage 4.274 — EPUB navigation audit parity

- [x] Include the native navigation audit in `/api/epub/audit` and `/api/epub/verify` responses.
- [x] Report duplicate IDs, missing fragments, footnote/noteref relationships, orphan footnotes and backlink errors without modifying the source package.
- [x] Render resource and navigation audit metrics/issues in the Android UI while retaining the complete report for diagnostics.
- [x] Add API tests for clean and broken navigation structures.
- [ ] Validate the report against a representative EPUB corpus on a physical Android device and a deployed self-hosted API.

## Stage 4.273 — cross-platform e-ink image dithering

- [x] Add an optional 16-level Atkinson grayscale quantizer to the native image optimizer.
- [x] Expose the setting in Desktop and GitHub Pages browser controls; preserve existing browser-local processing.
- [x] Send the option from Android to the native API and keep offline Flutter behavior intact.
- [x] Preserve PNG alpha and add regression coverage for native and browser dithering.
- [ ] Compare image output on representative Xteink X3/X4, Kobo and Kindle samples before enabling it in any preset.

## Stage 4.272 — optional self-hosted Calibre backend for web and Android

- [x] Discover `ebook-convert` on the API host and expose Native / Calibre / Auto only when the optional executable is installed.
- [x] Discover the same backend catalog in Android, persist the selected engine and route conversions through the chosen backend.
- [x] Reject Calibre routing for KFX inputs/outputs in both web and Android clients.
- [x] Add a self-hosted-only engine selector to the web UI; keep the GitHub Pages UI browser-local and hide server engine controls.
- [x] Keep KFX native-only and retain the explicit two-switch self-hosted opt-in.
- [x] Cover backend discovery, request routing, unavailable backend and KFX restrictions with API tests.
- [ ] Validate Calibre conversions against a real installed Calibre deployment and its supported format matrix.

## Stage 4.271 — Android image-processing parity

- [x] Optimize embedded DOCX and ODT images in offline Flutter conversions, preserving PNG encoding while applying resize and grayscale/dither transforms.
- [x] Expose Desktop-aligned custom image maximum, JPEG quality, chapter split and long-section threshold ranges.
- [x] Add DOCX/ODT image-processing regression tests and keep offline conversion independent from the optional native API.
- [ ] Validate converted DOCX/ODT images on physical Android devices and compare round trips against Desktop.

## Stage 4.270 — Android chapter preview presentation parity

- [x] Replace raw JSON preview output with a readable chapter list and summary metrics.
- [x] Show chapter titles, source node ranges, estimated size, word count and over-target warnings.
- [x] Display the active custom image-side limit in Android profile controls.
- [x] Document browser-local FB3 and FB3 ZIP routes and distinguish their basic package mapping from native FB3 relationship fidelity.
- [ ] Physical-device validation of the formatted preview remains a release validation task.

## Stage 4.269 — Android chapter split preview parity

- [x] Add a bounded `/api/chapter-split/preview` endpoint backed by the native importers and shared chapter-split planner.
- [x] Support HTML/XHTML, EPUB/KEPUB, FB2/FB3, MOBI/AZW, PDF, TXT/Markdown, DOCX/ODT and RTF previews; respect the configured KFX opt-in.
- [x] Expose the preview through Android's native API client and advanced settings when a self-hosted server is connected.
- [x] Return chapter titles, source boundaries, estimated text size, word count and over-target sections without modifying the input.
- [ ] Physical-device validation against a deployed native server remains a release validation task.

## Stage 4.268 — Android EPUB repair and preference parity

- [x] Extend the native API audit report with source attribute and body provenance for ambiguous resource matches.
- [x] Accept only explicitly approved candidates that are present in the current audit; retain automatic application of unique deterministic repairs.
- [x] Expose ambiguous EPUB resource choices in the Android UI and verify the repaired EPUB after saving.
- [x] Persist Android conversion presets, reader profile, image controls, conversion options and output selection in app-private preferences.
- [ ] Physical-device validation of ambiguous resource repair and persisted settings remains a release validation task.

## Stage 4.267 — Android API and folder-import hardening

- [x] Restrict cleartext server URLs to validated local IP ranges; reject deceptive DNS hostnames and cover IPv6 validation with tests.
- [x] Enable Android multi-file document selection and clean temporary SAF copies after failed recursive imports.
- [x] Verify explicit KFX exposure only when the configured native server advertises the feature.
- [ ] Physical-device validation against a deployed native server remains a release validation task.

## Stage 4.266 — Android native API parity (implemented with optional self-hosted service)

- [x] Add an optional Android native API client with persisted URL, health/capability discovery, dynamic input/output matrix, upload-limit handling and safe HTTP/HTTPS policy.
- [x] Preserve offline conversion and route additional Desktop/Web formats through the shared native backend when configured.
- [x] Expose Desktop conversion settings and shared presets in Flutter; add EPUB audit, deterministic repair and verification controls.
- [x] Add API client, multipart conversion, capability and URL-validation tests; update Android setup and parity documentation.
- [x] Keep static GitHub Pages KFX disabled and retain the explicit two-switch self-hosted reactivation path.
- [x] Implement browser-local safe markup cleanup and fast/standard/maximum ZIP compression; keep both controls active without a Python API and cover them in Chromium integration tests.
- [ ] Physical-device validation against a deployed native server and cross-platform fixture parity remains a release validation task.

## Stage 4.265 — web KFX opt-out and Desktop folder-import parity (implemented)

- [x] Disable KFX input and output in the web UI and API by default; preserve an explicit server environment + manifest feature-flag path to re-enable native KFX.
- [x] Keep static GitHub Pages KFX-free and require the same-origin API to advertise KFX before exposing it in self-hosted mode.
- [x] Add folder batch import, safe flattened relative paths, duplicate filtering and clear-selection controls for browsers supporting `webkitdirectory`.
- [x] Add API/frontend regression coverage and deployment documentation.

## Stage 4.264 — composite DOCX numbering in Flutter (implemented)

- [x] Resolve Word numbering placeholders `%1`–`%9` against the correct ancestor/current `w:lvl` definitions and counters.
- [x] Format each component independently (decimal, decimal-zero, alphabetic and Roman) and preserve composite markers through text exports.
- [x] Add nested multi-level DOCX regression coverage and synchronize package, web and Flutter metadata to 0.4.223 / Android build 4264.

## Stage 4.263 — native KFX support in self-hosted web (implemented)

- [x] Add KFX to the web file picker and route `.kfx` uploads through the same-origin FastAPI conversion API.
- [x] Expose KFX output in the web format selector and use the existing native DRM-free KFX adapter; do not advertise browser-only KFX support on GitHub Pages.
- [x] Add Desktop-aligned conversion presets, cleanup and EPUB compression controls, plus a pre-conversion chapter-split preview; keep server-only options disabled in static Pages mode.
- [x] Add frontend and API regression coverage and synchronize package, web and Flutter metadata to 0.4.222 / Android build 4263.

## Stage 4.262 — import preformatted DOCX and ODT code blocks (implemented)

- [x] Detect recognized preformatted paragraph styles in DOCX and ODT imports.
- [x] Preserve source whitespace, tabs and line breaks without applying normal paragraph trimming.
- [x] Add DOCX/ODT → Markdown regression round trips and update release metadata to 0.4.221 / Android build 4262.

## Stage 4.261 — preserve code block language metadata (implemented)

- [x] Import validated language identifiers from HTML/XHTML `<pre>` / `<code>` classes, EPUB XHTML and Markdown fenced-code info strings.
- [x] Export safe `language-*` classes in EPUB XHTML and language info strings in Markdown fences.
- [x] Preserve source code whitespace and support legacy internal preformatted markers.
- [x] Add round-trip regression tests and synchronize package, browser and Flutter metadata to 0.4.220 / Android build 4261.

## Stage 4.260 — preserve preformatted code blocks from EPUB imports (implemented)

- [x] Import EPUB XHTML `<pre>` blocks as preformatted content without trimming source whitespace.
- [x] Preserve indentation, tabs and line breaks when exporting EPUB code blocks to Markdown, TXT, FB2, DOCX and ODT.
- [x] Add regression coverage for EPUB round trips and ensure internal markers never leak into output.
- [x] Synchronize package, browser and Flutter metadata to 0.4.219; Android build 4260.

## Stage 4.259 — preserve preformatted code blocks in Flutter conversion (implemented)

- [x] Import HTML/XHTML `<pre>` blocks and Markdown fenced code blocks without trimming source indentation or line breaks.
- [x] Emit semantic EPUB XHTML `<pre><code>` blocks and Markdown fenced blocks with a fence longer than any backtick run in the code.
- [x] Preserve readable code in TXT/FB2, use a monospace paragraph style in DOCX, and retain line breaks in ODT.
- [x] Add regression coverage for HTML and Markdown source conversion to all supported mobile outputs.
- [x] Synchronize package, browser and Flutter metadata to 0.4.218; Android build 4259.

## Stage 4.258 — preserve horizontal rules in Flutter conversion (implemented)

- [x] Import HTML/XHTML `<hr>` and Markdown thematic breaks into a dedicated internal marker.
- [x] Emit semantic XHTML `<hr />` in EPUB output and Markdown `---` in Markdown output.
- [x] Render a readable divider in TXT, FB2, DOCX and ODT rather than exposing the internal marker.
- [x] Add regression coverage for HTML and Markdown source conversion to EPUB and text formats.
- [x] Synchronize package, browser and Flutter metadata to 0.4.217; Android build 4258.

## Stage 4.257 — semantic DOCX and ODT list import (implemented)

- [x] Read Word `numbering.xml`, `numId`, `abstractNum`, `ilvl`, `numFmt` and `startOverride` values.
- [x] Read ODT list styles and recursively import nested `text:list` / `text:list-item` structures.
- [x] Retain ordered marker types, per-list starts, nested indentation and bullet glyphs in the Flutter book model.
- [x] Add DOCX/ODT-to-Markdown round-trip regression tests.
- [x] Synchronize package, browser and Flutter metadata to 0.4.216; Android build 4257.

## Stage 4.256 — semantic DOCX and ODT list export (implemented)

- [x] Write Word numbering definitions and `w:numPr` paragraph properties for ordered and bullet list items.
- [x] Write OpenDocument `text:list` / `text:list-item` structures and corresponding list styles.
- [x] Preserve nested list levels, decimal/alphabetic/Roman styles and explicit item numbering values.
- [x] Add generated-package XML regression tests for DOCX and ODT.
- [x] Synchronize package, browser and Flutter metadata to 0.4.215; Android build 4256.

## Stage 4.255 — preserve inline text in HTML container imports

- Accumulate adjacent inline text and formatting nodes inside generic HTML containers into a single paragraph instead of splitting words and phrases at element boundaries.
- Flush inline runs only at semantic block boundaries, while retaining heading, list, table and paragraph handling.
- Add regression coverage for mixed text, nested inline formatting, line breaks and adjacent block containers.
- Synchronize package metadata to 0.4.214 / Stage 4.255 / Android build 4255.

## Stage 4.254 — explicit ordered-list type metadata

- Preserve source ol type metadata separately from visible list markers in the Flutter book-section model.
- Resolve ambiguous singleton alphabetic/Roman markers (i and I) deterministically during HTML/XHTML-to-EPUB conversion.
- Keep marker inference only as a backwards-compatible fallback for imported paragraphs without explicit metadata.
- Add regression coverage for lowercase/uppercase alphabetic and Roman singleton lists.
- Synchronize package metadata to 0.4.213 / Stage 4.254 / Android build 4254.

## Stage 4.253 — semantic EPUB list export

- Reconstruct imported Markdown-compatible list paragraphs as semantic XHTML `ol`/`ul` structures during EPUB export.
- Preserve nested list depth, decimal/alphabetic/Roman marker styles, non-default start values and per-item numbering overrides.
- Keep ordinary paragraphs and inline images/links on the existing safe rendering path.
- Add an HTML-to-EPUB regression covering nested unordered lists and alphabetic/Roman ordered lists.
- Synchronize package metadata to 0.4.212 / Stage 4.253 / Android build 4253.

## Stage 4.252 — preserve alphabetic and Roman ordered list styles in Flutter imports

- Retain HTML/XHTML and EPUB ordered-list `type` markers: decimal, lowercase/uppercase alphabetic, and lowercase/uppercase Roman numerals.
- Format alphabetic numbering beyond `z` using spreadsheet-style sequences (`aa`, `ab`, etc.).
- Preserve list style together with `start`, per-item `value`, reversed numbering and nested-list depth.
- Add EPUB and HTML regression coverage for all alphabetic and Roman marker styles.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.211; Android build number 4252.

## Stage 4.251 — honor ordered list numbering attributes in Flutter imports

- Respect ordered-list `start` values and per-item `value` overrides in EPUB XHTML and HTML/XHTML.
- Preserve reversed ordered lists, including their implicit initial number based on the list item count.
- Keep numbering consistent through nested lists and Markdown-compatible output.
- Add EPUB and HTML regression coverage for start, value and reversed numbering.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.210; Android build number 4251.

## Stage 4.250 — preserve ordered and nested list structure in Flutter imports

- Retain ordered and unordered list markers when importing EPUB XHTML and HTML/XHTML into the native Flutter book model.
- Preserve nested list depth with Markdown-compatible indentation and preserve ordered item numbering.
- Keep list content readable in FB2/EPUB/TXT exports and structurally recognizable in Markdown output.
- Add regression coverage for nested EPUB lists, nested ordered HTML lists and unordered HTML lists.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.209; Android build number 4250.

## Stage 4.249 — preserve safe EPUB and FB2 body hyperlinks in Flutter

- Import safe HTTP, HTTPS and mailto hyperlinks from EPUB XHTML spine content and FB2 inline anchors into the shared mobile book model.
- Preserve imported links as native EPUB/FB2 anchors and Markdown links; keep labels and destinations visible in TXT, DOCX and ODT exports.
- Reject active URI schemes, credential-bearing web URLs, control characters, unresolved fragment-only references and unsupported relative destinations.
- Add EPUB and FB2 import/export round-trip regressions, including unsafe URI rejection.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.208; Android build number 4249.

## Stage 4.248 — safe HTML hyperlink preservation in Flutter

- Preserve HTML/XHTML hyperlinks in the native mobile book model and render them as EPUB and FB2 anchors or Markdown links.
- Retain safe HTTP, HTTPS and mailto destinations; reject active URI schemes, credential-bearing web URLs, control characters, unresolved fragment-only links and unsupported relative destinations.
- Keep link labels and destination text visible in TXT, DOCX and ODT outputs without generating active Office relationships.
- Cover safe/unsafe URI handling, XML escaping, and EPUB, FB2, Markdown, TXT, DOCX and ODT output with regression tests.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.207; Android build number 4248.

## Stage 4.247 — bounded inline HTML image preservation in Flutter

- Import inline base64 data URI images for PNG, JPEG, GIF and WebP from HTML/XHTML into the shared mobile book asset model.
- Preserve embedded image markers and bytes through native EPUB and FB2 export, including repeated references to the same data URI without duplicating package assets when the source URI and alternative text match, while retaining distinct per-instance alternative text.
- Validate media type, magic signature, raster dimensions and the 16-megapixel ceiling; enforce per-resource and aggregate asset byte limits before retaining payloads.
- Treat malformed, unsupported, relative and remote image sources as alt-text-only content; never fetch network resources.
- Add regression coverage for repeated inline images, EPUB/FB2 round trips, malformed payload fallback and external URL non-fetching.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.206; Android build number 4247.

## Stage 4.246 — Markdown footnotes in nested container grammar

- Parse GitHub-style footnote definitions through arbitrarily nested blockquote, list and mixed container paths while preserving the original container structure.
- Respect CommonMark continuation indentation and source-map list boundaries so nested definitions do not consume sibling list items.
- Scope fenced-code state to the blockquote/list path where a fence opens; unclosed nested fences do not mask later top-level notes.
- Keep fenced, indented and inline code literal during reference rewriting; normalize labels case-insensitively and report duplicate/undefined references.
- Resolve references inside reachable footnote bodies through a cycle-safe dependency walk, preserving repeated reference anchors and backlinks.
- Add regression coverage for nested/mixed containers, nested notes, code boundaries and Markdown/EPUB/FB2 semantic round trips.
- Synchronize package, runtime, browser and Flutter versions to 0.4.205; Android build number 4246.

## Stage 4.245 — reproducible Flutter application dependency graph

- Generate `mobile/flutter/pubspec.lock` with the exact Flutter 3.50.1 / Dart 3.14 package solver result and commit every resolved hosted package version plus SHA-256 checksum.
- Enforce the committed lockfile with `flutter pub get --enforce-lockfile` in both Android CI and tagged Android release builds; dependency drift now fails instead of silently rewriting the dependency graph.
- Align tagged-release Gradle provisioning with Android CI at Gradle 9.9.3; retain Android Gradle Plugin 9.5.3 and Kotlin Gradle Plugin 2.4.10.
- Add regression checks for the committed lockfile, resolved direct dependency versions, SDK constraints and matching CI/release toolchain configuration.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.204 / Stage 4.245; Flutter build number 4245.

## Stage 4.244 — current Flutter dependencies and Office image round-trip fidelity

- Upgrade the mobile Dart dependencies to file_picker 13.4.1, xml 7.1.0, markdown 7.3.1 and flutter_lints 6.0.0; keep archive 4.7.1, html 0.15.7 and image 4.13.1 at their current compatible releases.
- Set the minimum Dart SDK to 3.13.0; the CI-pinned Flutter 3.50.1 toolchain provides Dart 3.14.
- Migrate file selection/saving to the current static FilePicker API and load selected data through PlatformFile.readAsBytes(), removing the deleted withData and allowMultiple arguments.
- Import embedded package-local PNG/JPEG/GIF/WebP assets from DOCX relationship parts and ODT manifest/content references. Validate OPC content-type declarations, ODF manifest media types, relationship identifiers, image signatures and image dimensions before retaining bytes; respect per-entry and aggregate image limits and never fetch remote targets.
- Export supported raster assets as real DOCX media parts and ODT Pictures entries with valid relationships/manifests, alt text and aspect-ratio-preserving inline extents. Unsupported assets degrade to their alternative text.
- Add native regression coverage for one and multiple images, import/export cross-format round trips, content-type conflicts, duplicate relationships, malformed image bytes, aspect ratios and external-resource non-fetching.
- Package version 0.4.203; Flutter build number 4244.

## Stage 4.243 — refresh Android build tooling and stabilize emulator smoke checks

- Upgrade the Android Gradle Plugin to 9.5.3 and the CI Gradle runtime to 9.9.3.
- Retain Kotlin Gradle plugin 2.4.10, the compatible plugin level for the selected AGP 9.5.3 and Flutter 3.50.1 combination.
- Let `android-emulator-runner` manage emulator readiness; remove shell loops that were split into individual `/bin/sh -c` invocations by the action runner.
- Add regression checks for the pinned toolchain and action-managed emulator smoke commands.
- Synchronize package version 0.4.202 and Flutter build 4243.

## Stage 4.242 — accept heading-only Office documents

- Treat DOCX and ODT documents containing valid heading structures as readable even when they have no body paragraphs.
- Preserve heading-only sections through conversion instead of incorrectly rejecting these structurally valid documents as empty.
- Add DOCX and ODT regression fixtures that verify heading-only import into FB2.
- Package version 0.4.200; Flutter build number 4242.

## Stage 4.241 — reliable Android emulator verification

- Move universal APK installation and launch smoke testing to a dedicated macOS Intel runner with hardware virtualization, avoiding unstable x86_64 TCG emulation on Linux hosted runners.
- Publish the synchronized Flutter package version as a job output and consume the versioned universal APK from the build artifact.
- Wait for Android boot completion and assert that the application process remains running after launch.
- Keep Linux build, debug/release certificate verification, ABI checks and APK artifact generation in the build job.
- Package version 0.4.199; Flutter build number 4241.

## Stage 4.240 — native Flutter DOCX and ODT export

- Add DOCX export as an Office Open XML OPC package with document relationships, styles, Heading 1–9, paragraphs, tabs, line breaks, core metadata and image alternative text.
- Add ODT export as an OpenDocument package with the required uncompressed first mimetype entry, manifest, content.xml, metadata and heading levels.
- Expose DOCX and ODT in the native Flutter output selector and report the correct MIME types.
- Add DOCX and ODT export/import round-trip tests for heading hierarchy and book metadata.
- Package version 0.4.198; Flutter build number 4240.

## Stage 4.239 — pin Android signing certificate identities

- Pin the independently generated debug and release SHA-256 certificate fingerprints in CI.
- Reject a configured PKCS#12 keystore if its certificate differs from the expected project identity, even when the keystore secrets are present and internally valid.
- Apply the release-certificate pin to both routine Android CI and tagged-release publication.
- Documented certificate fingerprints are now enforced rather than merely displayed.
- Package version 0.4.197; Flutter build number 4239.

## Stage 4.238 — enforce production signing for tagged Android releases

- Require all four production Android signing secrets before a tagged release can build or publish APK assets.
- Validate the configured PKCS#12 keystore and alias before building release artifacts.
- Compare the SHA-256 certificate fingerprint of ARM64, ARMv7 and universal APKs against the configured production certificate; fail the release job on any mismatch.
- Prevent tagged releases from silently falling back to the Gradle debug key.
- Package version 0.4.196; Flutter build number 4238.

## Stage 4.237 — separate and verify Android debug signing

- Build a versioned Android debug APK in CI independently of ARM64, ARMv7 and universal release APKs.
- When the dedicated debug keystore secrets are configured, verify the debug APK SHA-256 signer fingerprint against the debug PKCS#12 certificate.
- Keep debug and production release signing identities isolated; preserve the Gradle-generated debug fallback for local environments without debug secrets.
- Package version 0.4.195; Flutter build number 4237.

## Stage 4.236 — verify Android production signing identity

- Record whether all four production signing secrets are configured without exposing secret values.
- Derive the expected SHA-256 certificate fingerprint from the configured PKCS#12 keystore.
- Verify the signer fingerprint of ARM64, ARMv7 and universal APKs against the expected production certificate.
- Fail the Android release validation if any APK is signed with a different certificate; retain an explicit debug-signing fallback only when production secrets are absent.
- Package version 0.4.194; Flutter build number 4236.

## Stage 4.235 — cross-platform reader profiles and installable Android packages

- Synchronize the Generic, Xteink X4/X4C/X4 Pro, Xteink X3, Kobo Clara BW, PocketBook Era and Kindle Paperwhite profile identifiers and image defaults across the shared Python engine, Desktop, browser and Flutter Android client.
- Keep Custom as a manual profile; generic is the default in all clients. Align image maximum dimensions, optimization defaults and JPEG quality with the browser presets; grayscale remains opt-in.
- Replace the Android launcher placeholder with a branded native vector icon.
- Configure Android release signing: use the configured production PKCS#12 keystore when CI secrets are present, otherwise sign with the Gradle debug key so generated APKs remain installable for validation.
- Publish a universal Android APK in addition to ARM64 and ARMv7 APKs; verify its package ID, certificate, ABI payloads and installation/launch in an Android emulator.
- Keep Linux DEB/RPM/RUN and macOS DMG/PKG verification in the cross-platform release workflow.
- Package version 0.4.193; Flutter build number 4235.

## Stage 4.234 — stable maximized desktop layout and fully localized settings
- [x] Start the desktop application maximized by default.
- [x] Reserve the advanced-settings viewport while collapsed so footer and conversion button stay fixed.
- [x] Keep queue and settings panes resizable, with independent scrolling for the queue and advanced form.
- [x] Replace bilingual duplicate labels and localize settings choices for Russian and English.
- [x] Add regression coverage for maximized startup, stable viewport/footer geometry and localized labels.
- [x] Run Python tests, desktop smoke and cross-platform desktop release builds; publish v0.4.192 (all CI jobs passed after rerunning the cancelled macOS ARM64 bundle; 20 release assets and SHA256SUMS.txt published).

## Stage 4.233 — nested Markdown container semantics
- [x] Add nested blockquote → blockquote → list → nested ordered-list semantic fixtures.
- [x] Add list-item → blockquote → nested list and sibling nested-list fixtures.
- [x] Verify Markdown export/re-import preserves exact nested container ancestry.
- [x] Run Python/browser/desktop/Flutter CI and publish v0.4.191 (20 release assets, including Windows, macOS Intel/ARM, Linux x64/ARM64, Android ARM64/ARM32 and SHA256 checksums).

## Stage 4.232 — resizable desktop layout and scrollable settings
- [x] Add a draggable splitter to resize the book queue and conversion/settings area.
- [x] Put all advanced options in a scrollable, resizable viewport with scrollbars as needed.
- [x] Keep the book queue independently scrollable and adjustable in height.
- [x] Localize the language label and automatic option without duplicated bilingual captions.
- [x] Add Qt regression tests for desktop layout and language selection.
- [x] Run Python tests, desktop smoke and cross-platform desktop release builds; verify Flutter ARM64/ARM32 APKs and publish the complete `v0.4.190` release asset set (20 assets including SHA256 checksums).

## Stage 4.231 — native Flutter device-aware image preparation
- [x] Apply reader-specific maximum image dimensions while preserving aspect ratio.
- [x] Expose image preparation enable/disable, grayscale, Atkinson dithering and JPEG quality controls.
- [x] Process static PNG/JPEG resources for FB2/EPUB output while preserving animated GIF/WebP/APNG resources unchanged.
- [x] Bound image decoding to 16 megapixels and keep all processing offline.
- [x] Add regression coverage for device image resizing and grayscale/dither output.
- [x] Run Flutter analysis, native conversion tests and ARM64/ARM32 Android release builds in CI; verify Python/browser/desktop matrix and publish the complete `v0.4.189` release asset set.

## Stage 4.230 — reset Universal profile in browser settings
- [x] Add an explicit Universal browser profile preset.
- [x] Restore generic image dimensions, quality, optimization and grayscale defaults on profile selection.
- [x] Restore baseline preservation toggles so Universal does not retain reader-specific values.
- [x] Add regression coverage for Universal profile settings.
- [x] Fix release publisher shell continuations and guard the release command with a regression test.
- [x] Run Python, browser, desktop, Flutter and packaging CI; publish the complete versioned `v0.4.188` release asset set.

## Stage 4.229 — restore complete Universal image profile defaults
- [x] Define explicit Generic, X4 and X3 image-profile defaults for maximum dimension, JPEG quality and grayscale mode.
- [x] Restore all profile-controlled values on selection so Generic cannot inherit device-specific grayscale or quality settings.
- [x] Preserve Custom as a manual mode; restore the optimization toggle as part of each built-in profile.
- [x] Add regression coverage for built-in defaults and Custom behavior.
- [x] Run Python, desktop, browser, Flutter and platform packaging CI; verify the complete `v0.4.188` platform release.

## Stage 4.228 — versioned native release installers for every supported platform
- [x] Standardize versioned Windows installer and portable archive filenames.
- [x] Produce macOS versioned DMG and PKG installers for Apple Silicon and Intel builds.
- [x] Produce Linux versioned DEB, RPM and interactive self-installing RUN packages for x64 and ARM64.
- [x] Add ARM64 and 32-bit ARM Flutter APK builds to the tagged GitHub release pipeline.
- [x] Include OS, architecture and synchronized package version in release asset filenames and CI artifact labels.
- [x] Verify all package formats and architecture-specific APKs in GitHub Actions before release publication.

## Stage 4.227 — import bibliographic metadata from HTML and Office documents
- [x] Import core metadata fields from HTML meta tags.
- [x] Import DOCX core properties, including repeated subject/keyword values.
- [x] Import ODT metadata fields and repeated keywords.
- [x] Add HTML, DOCX and ODT metadata regression coverage.
- [x] Run Flutter analysis, unit tests and ARM64/ARM32 Android release builds in CI; run Python/browser/desktop and cross-platform packaging CI.

## Stage 4.226 — preserve core EPUB/FB2 bibliographic metadata
- [x] Add description, publisher, subjects, identifier, date and rights to the mobile book model.
- [x] Import core metadata from EPUB OPF and FB2 title/publish/document information.
- [x] Export metadata into generated FB2 and EPUB packages without replacing an existing identifier.
- [x] Add EPUB → FB2 → EPUB metadata regression coverage.
- [x] Run Flutter analysis, unit tests and ARM64/ARM32 Android release builds in CI; run Python/browser/desktop and cross-platform packaging CI.

## Stage 4.225 — preserve EPUB raster assets through FB2 conversion
- [x] Import manifest-declared PNG/JPEG/GIF/WebP assets referenced by local EPUB XHTML and retain inline positions.
- [x] Export raster assets as FB2 image references and base64 binary resources.
- [x] Import FB2 binary resources and embed them in generated EPUB output.
- [x] Keep text exports readable by substituting image alt text and avoid fetching external or unsupported resources.
- [x] Add EPUB → FB2 → EPUB asset and placement regression coverage.
- [x] Run Flutter analysis, unit tests and ARM64/ARM32 Android release builds in CI; run Python/browser/desktop and cross-platform packaging CI.

## Stage 4.224 — validate ZIP local records before mobile archive inflation
- [x] Match ZIP local headers against central-directory names, flags and compression methods.
- [x] Validate CRC/size declarations and optional data descriptors.
- [x] Bound local payloads before the central directory and reject overlapping local-record ranges.
- [x] Add EPUB and DOCX regression coverage for local-header mismatch and invalid payload offsets.
- [x] Run Flutter analysis, unit tests and ARM64/ARM32 Android release builds in CI; run Python/browser/desktop and cross-platform packaging CI.

## Stage 4.223 — preflight bounded Flutter ZIP imports before decompression
- [x] Parse ZIP End of Central Directory and central-directory records before decompression.
- [x] Reject malformed, multi-disk, ZIP64 and encrypted archive records in the bounded mobile import path.
- [x] Enforce per-entry and aggregate declared expansion limits before EPUB and DOCX/ODT inflation.
- [x] Add regression coverage for oversized EPUB and DOCX central-directory declarations.
- [x] Run Flutter analysis, unit tests and ARM64/ARM32 Android release builds in CI; run Python/browser/desktop and cross-platform packaging CI.

## Stage 4.222 — handle external and fragment-only EPUB navigation destinations
- Accept valid external HTTPS/mailto links in EPUB 3 Navigation Documents without attempting to resolve them as local archive paths; they remain navigation-only and are never fetched.
- Resolve fragment-only and query-only references relative to the current document instead of incorrectly resolving them to its parent directory.
- Add native Flutter EPUB regression coverage for external and fragment-only navigation entries alongside the nested internal TOC links.
- Synchronize package, website and Flutter versions to 0.4.180; Flutter build number 4222.
- CI validation pending.

## Stage 4.221 — verify nested EPUB navigation round trips
- Add an end-to-end Flutter conversion regression that imports an EPUB 3 Navigation Document with a nested table of contents, exports it back to EPUB, and verifies the nested navigation tree and corresponding OPF spine entries remain intact.
- Keep the existing desktop and browser conversion engines unchanged; this stage validates the native Android adapter's existing hierarchy support rather than claiming new cross-engine behavior.
- Synchronize package, website and Flutter versions to 0.4.179; Flutter build number 4221.
- CI validation passed: Flutter static analysis, native conversion tests and Android release APK build; Python version audit, package/release archive smoke tests, Python tests, Markdown conformance, desktop smoke, browser integration, web smoke, source checkpoint, and Linux x64/ARM64, Windows x64, macOS ARM64/x64 desktop bundles. All jobs completed successfully on commit 433934abf7d04536ea16f6d4f46f7cd8cdf8da6d.

## Stage 4.217 — retain all built-in DOCX heading boundaries
- Recognize WordprocessingML paragraph styles Heading 1 through Heading 9 as structural section boundaries, rather than preserving only Heading 1 and flattening lower-level headings into body paragraphs.
- Keep the heading text and following paragraph content in source reading order when exporting DOCX to Markdown, FB2 and EPUB.
- Add a DOCX regression fixture containing Heading 2 and Heading 3 styles between existing chapter headings; verify all heading/content fragments survive in order.
- Synchronize package, website and Flutter versions to 0.4.175; Flutter build number 4217.
- CI validation passed: Flutter analysis, native conversion unit tests, Android release APK build and artifact upload; Python test suite, pinned CommonMark/GFM conformance and report audit, browser integration, web and desktop smoke tests, Python-version audit, release archive audit, and Linux x64/ARM64, Windows x64, macOS ARM64/x64 desktop bundles. All jobs completed successfully on commit d89514cf41b1879fc51efc606a3a6081d5bdc7cf.

## Stage 4.216 — preserve nested FB2 section hierarchy and reading order
- Recursively import nested FB2 sections instead of stopping at the first nested section and silently dropping its text.
- Preserve the source reading order when parent-section paragraphs occur before and after nested sections by splitting the flattened section stream at nested-section boundaries.
- Keep parent and child section titles and all paragraph content when exporting to Markdown, FB2 and EPUB.
- Add a regression fixture with a parent section, nested chapter, nested subchapter and trailing parent paragraphs; assert every fragment appears in source order.
- Synchronize package, website and Flutter versions to 0.4.174; Flutter build number 4216.
- CI validation passed: Flutter analysis, native conversion tests (including nested FB2 hierarchy/reading-order regression), Android release APK, Python tests, Python version audit, Markdown conformance, release/package smoke tests, browser integration, web smoke tests, desktop smoke tests, and Linux/macOS/Windows x64/ARM64 desktop bundles.

## Stage 4.215 — preserve HTML heading boundaries in native Flutter conversions
- Convert HTML/XHTML heading boundaries (`h1`–`h6`) into explicit book sections instead of flattening headings into ordinary paragraphs.
- Keep text before the first heading as an unheaded introductory section and retain subsequent section content in source order.
- Export imported section boundaries as Markdown headings and separate EPUB spine chapters with matching navigation entries; retain FB2 section titles.
- Keep HTML active-content filtering, the 32 MiB input cap and 256-level DOM traversal bound unchanged.
- Add regression coverage for introductory content, heading-to-section mapping, Markdown output and EPUB chapter/navigation order.
- Synchronize package, website and Flutter versions to 0.4.173; Flutter build number 4215.
- CI validation passed: Flutter analysis, native conversion tests, Android release APK, Python tests, Markdown conformance, browser integration, web smoke tests, website deployment, and Linux/macOS/Windows desktop bundle jobs.

## Stage 4.214 — safe HTML and XHTML import in the native Flutter engine
- Add offline HTML5 parsing for `.html`, `.htm` and `.xhtml` inputs using the maintained Dart `html` package.
- Extract document title, author and language metadata; map heading boundaries to book sections/chapters for Markdown and EPUB output, and extract paragraphs, blockquotes, preformatted text, nested list items, table rows and image alternative text.
- Drop script/style/template, embedded objects, frames, SVG, MathML and canvas subtrees; never execute scripts, fetch remote resources or preserve active link targets.
- Bound HTML/XHTML input to 32 MiB and recursive DOM traversal to 256 levels to reject oversized or pathologically nested documents.
- Expose HTML/XHTML in the Android document picker and update the mobile supported-format documentation.
- Add regression coverage for structure, metadata and active-content filtering.
- Synchronize package, website and Flutter versions to 0.4.172; Flutter build number 4214.
- CI validation passed: Flutter analysis, native conversion tests, Android release APK, Python tests, browser integration, web smoke tests, and Linux/macOS/Windows desktop bundle jobs.

## Stage 4.213 — removable selected books in the native Flutter app
- Add an accessible per-book remove action to the Android/Flutter selection list; removing a book immediately updates the batch available for conversion.
- Add a clear-selection action and visible selected-book count; disable both removal paths while conversion is running.
- Expose an injectable initial selection for deterministic widget testing and add regression coverage for individual removal, count updates and clearing the list.
- Keep conversion local and leave the existing format support and conversion engine unchanged.
- Synchronize package, website and Flutter versions to 0.4.171; Flutter build number 4213.
- CI validation pending.

## Stage 4.212 — add removable book rows and replace-on-select file picking
- Add an accessible trash-icon action to every selected book row; removing a row updates the actual FileList used by conversion and EPUB tools.
- Keep the selected File objects in a single UI state and synchronize the native input FileList after removals, including the empty-selection state.
- Make every new file-picker selection replace the previous batch instead of accumulating earlier books; clear the native input before opening the picker so selecting the same file again still fires a change event.
- Keep drag-and-drop as a replace operation and reset stale EPUB audit/repair state whenever the selected batch changes.
- Add browser integration coverage for replacement selection, multi-file removal, and FileList synchronization.
- Correct the EPUB filename filter so `.epub`, `.kepub` and `.kepub.epub` selections expose the EPUB audit tools reliably.
- Prevent recursive chooser activation when the visible drop zone programmatically clicks its nested file input; cover the real file chooser in Chromium integration.
- Preserve keyboard focus after removing a book and refresh localized remove-button labels without discarding audit state on language changes.
- Synchronize package, website and Flutter versions to 0.4.170; Flutter build number 4212.
- CI validation pending after the final browser regression fixes.

## Stage 4.211 — add bounded native DOCX and ODT import to Flutter
- Add offline DOCX import using WordprocessingML body paragraphs, heading styles, hyperlinks, explicit line breaks, list markers, image alternative descriptions and core title/creator/language metadata.
- Add offline ODT import using content.xml and meta.xml, preserving headings, paragraphs, tabs, explicit line breaks and repeated spaces.
- Validate Office ZIP paths, duplicate entries, symbolic links, entry counts, compressed input size, expanded size and ZIP CRCs before conversion; require the DOCX content-types part and the ODT first uncompressed mimetype declaration.
- Expose DOCX and ODT in the native Android file picker while retaining the existing FB2, EPUB, TXT and Markdown output formats.
- Add regression tests for Office content extraction, metadata, chapter boundaries, malformed packages and unsafe ZIP paths.
- Synchronize package, website and Flutter versions to 0.4.169; Flutter build number 4211.
- CI validation passed: Flutter analysis, native conversion tests, Android release APK, Python tests, browser integration and Linux/macOS/Windows desktop bundles.

## Stage 4.210 — preserve EPUB chapter boundaries in native Flutter conversion
- Retain each XHTML document in EPUB spine order as an independent top-level book section, including its first chapter heading.
- Preserve chapter titles and section boundaries when exporting EPUB to FB2 and Markdown/TXT.
- Retain top-level FB2 section titles on import so FB2-to-EPUB round trips keep chapter boundaries.
- Generate separate XHTML chapter resources, OPF spine references and navigation entries when exporting multi-chapter EPUB content.
- Add native Flutter regression coverage for chapter order, chapter titles and multi-section EPUB output.
- Correct the web frontend source test to accept the cache-busted JavaScript entry point.
- Synchronize package, website and Flutter versions to 0.4.168; Flutter build number 4210.
- CI validation passed: Python tests, Flutter analysis/unit tests/Android release build, and website build/deploy.

## Stage 4.209 — fix live language switching and mobile conversion layout
- Refresh runtime-generated engine status text immediately when the language preference changes; retain the selected files and existing EPUB audit/repair results instead of reinitializing the file list.
- Refresh the locally saved-settings confirmation in the active language.
- Center the green local-conversion notice text consistently with the conversion panel.
- Correct the mobile CSS cascade so the conversion panel uses one full-width column after the desktop grid override; prevent narrow controls and excessive word wrapping.
- Add cache-busting version parameters for the browser JavaScript and stylesheet.
- Synchronize package, website and Flutter versions to 0.4.167; Flutter build number 4209.
- CI validation pending.

## Stage 4.208 — enforce EPUB mimetype conformance in the native Flutter engine
- Require the first ZIP file entry to be the EPUB mimetype declaration.
- Reject compressed mimetype entries and require the exact application/epub+zip media type.
- Extend regression tests for misplaced and invalid mimetype entries.
- Keep bounded ZIP validation and CRC verification for all package resources.
- Synchronize package, web and Flutter versions to 0.4.166; Flutter build number 4208.
- CI validation pending.

## Stage 4.207 — add bounded EPUB 3 import/export to the native Flutter engine
- Add EPUB input/output using ZIP and XML adapters without a server or WebView.
- Read container.xml, OPF metadata, manifest and spine order; extract readable XHTML blocks in reading order.
- Enforce ZIP path, duplicate-entry, file-count, input-size and expanded-size limits; verify every entry CRC; reject symbolic links and invalid package references.
- Export a minimal EPUB 3 package with stored-first mimetype, OPF metadata, navigation document, XHTML spine content and CSS.
- Preserve source EPUB bytes on EPUB-to-EPUB conversion and add import/export/security regression tests.
- Synchronize package, web and Flutter versions to 0.4.165; Flutter build number 4207.
- CI validation pending.

## Stage 4.206 — preserve nested Markdown structure and non-text block content
- Keep nested ordered and unordered list items as independent book paragraphs instead of flattening child-list text into the parent item.
- Preserve fenced code block line breaks during Markdown import.
- Import image alternative text as readable content without fetching or embedding remote image resources.
- Add Flutter regression tests for nested lists, fenced code and image alt text.
- Synchronize package, web and Flutter versions to 0.4.164; Flutter build number 4206.
- CI validation pending.

## Stage 4.205 — native CommonMark/GFM Markdown import
- Use the Dart Markdown parser with GitHub Flavored Markdown syntax in the native Flutter converter.
- Parse AST blocks into plain book structure without flattening list items, blockquotes, fenced code or table rows into a single paragraph.
- Extract the first H1 as book title, retain later headings, inline text, link labels and image alt text.
- Preserve original Markdown markup on Markdown-to-Markdown conversion.
- Add tests for headings, emphasis, links, lists, quotes, tables and no-loss Markdown passthrough.
- Synchronize package/web/Flutter version metadata to 0.4.163 and Flutter build number 4205.

## Stage 4.204 — FB2 body isolation and resilient mobile batch processing
- Limit FB2 title and author lookup to the title-info metadata block.
- Read text from the main body only, excluding annotation text and named notes bodies from the conversion stream.
- Add tests for FB2 content boundaries and UTF-16BE/UTF-32LE decoding plus malformed UTF-16.
- Isolate conversion/save errors per selected mobile book so a single invalid input no longer aborts the remaining batch.
- Mark mobile device profiles as descriptive only until their transformations are implemented.
- Synchronize package/web/Flutter version metadata to 0.4.162 and Flutter build number 4204.

## Stage 4.203 — harden Flutter TXT decoding and paragraph import
- Add BOM-aware UTF-8, UTF-16 LE/BE and UTF-32 LE/BE decoding to the native Flutter engine.
- Use strict UTF-8 decoding with deterministic Windows-1251 fallback for legacy Cyrillic TXT files rather than lossy malformed-byte replacement.
- Normalize line endings and reflow wrapped lines within paragraphs while retaining blank-line paragraph boundaries.
- Add regression tests for encoding variants and paragraph reconstruction.
- Synchronize package/web/Flutter version metadata to 0.4.161 and Flutter build number 4203.

## Stage 4.202 — fix engine status alignment and conversion control positions
- Remove the inherited .hero paragraph max-width from the live engine status as well as the conversion helper; center both rows against the full conversion panel width.
- Restore the conversion panel's original grid: auto label, flexible format selector and auto-sized convert button.
- Prevent duplicate CSS declarations from shifting the selector and action button to the right.
- Add regression coverage for the expected grid tracks and full-width centered status/helper rows.
- Synchronize package/web/Flutter version metadata to 0.4.160 and Flutter build number 4202.

## Stage 4.201 — fix the actual conversion helper width constraint
- Root cause identified: .hero p { max-width: 480px } also applied to the conversion helper because .convert-panel is nested inside .hero.
- Remove that inherited cap specifically for the helper paragraph, stretch it across the full conversion panel row, and center the text in the full available width.
- Use block layout rather than flex layout for predictable text wrapping.
- Add regression assertions for max-width:none, full-row stretching and centered text.
- Synchronize package/web/Flutter version metadata to 0.4.159 and Flutter build number 4201.

## Stage 4.200 — fix conversion helper alignment
- Render the browser conversion helper as a full-width flex row spanning the complete conversion panel.
- Center the text content independently of the conversion grid's column sizing and keep mobile wrapping intact.
- Add regression coverage for the full-width flex centering rule.
- Synchronize package/web/Flutter version metadata to 0.4.158 and Flutter build number 4200.

## Stage 4.199 — version the Android APK filename
- Derive the release APK filename from the Flutter package version.
- Publish as `EInkXTBookConverter-<version>.apk`, e.g. `EInkXTBookConverter-0.4.157.apk`.
- Upload the versioned file and test the workflow naming contract.
- Synchronize package/web/Flutter version metadata to 0.4.157 and Flutter build number 4199.

## Stage 4.198 — center conversion guidance and brand the Android APK
- Center the browser conversion helper paragraph across the conversion panel; keep the engine readiness status centered and retain responsive mobile layout.
- Publish the Flutter Android release as `EInkXTBookConverter.apk`, not the generic `app-release.apk`; use the product name for the downloadable artifact.
- Add regression coverage for CSS alignment and workflow artifact naming.
- Synchronize package/web/Flutter version metadata to 0.4.156 and Flutter build number 4198.

## Stage 4.197 — remove the retired Android WebView application and correct conversion status layout
- Remove the obsolete root `android/` Gradle/WebView application, its launcher resources and instrumentation test; keep the Flutter implementation under `mobile/flutter/` as the sole Android app.
- Delete the legacy Android Actions workflow and remove its APK assembly, signing, emulator and artifact dependencies from tagged release automation.
- Update regression tests, Android documentation and project status references so they no longer depend on the retired application.
- Keep Flutter Android analysis, unit tests and release APK CI intact.
- Keep the Russian conversion helper on one line on desktop-width layouts while allowing natural wrapping on narrow screens; center the local-engine readiness status across the full conversion panel.
- Package version 0.4.155; CI validation pending.

## Stage 4.196 — synchronized release versions and safe image fallback
- Align the native package, website, Kotlin Android shell and Flutter Android app on version 0.4.154. Flutter pubspec build metadata is Stage 4.196 (+4196), and the Android Gradle plugin derives versionName/versionCode from that single source.
- Add version-consistency enforcement to the audit tool, Python tests and Flutter Android CI so future website/mobile version drift fails before publishing.
- Preserve source image bytes when optional browser optimization cannot decode an image; a non-critical optimization failure must not block an otherwise valid EPUB/DOCX conversion.
- Keep Flutter's currently implemented TXT/Markdown/basic-FB2 conversion scope explicit; version synchronization does not imply format parity.
- Package version 0.4.154; verified on `main`: Python, browser integration, Pages deployment, legacy Android WebView smoke and Flutter Android release APK workflows all passed (runs 47181677000, 47181677120, 47181677204 and 47181677101).

## Stage 4.195 — responsive reader profiles and native Flutter Android foundation
- Fix conversion helper text wrapping, center the local-engine readiness status, and localize the TXT/Markdown Auto encoding option in Russian.
- Rename the combined Xteink profile to Xteink X4/X4C/X4 Pro and add Kobo Clara BW, PocketBook Era and Kindle Paperwhite presets with explicit image and preservation defaults; manual edits switch the profile to Custom.
- Add Android adaptive and legacy launcher icon resources and wire them into the transitional Android manifest.
- Begin a separate Flutter Android application with native Flutter UI and an offline Dart conversion service; the initial supported subset is TXT, Markdown and basic FB2, with explicit unsupported-format reporting. The legacy WebView target remains transitional until format parity is proven.
- Package version 0.4.153; CI validation pending.

## Stage 4.194 — DOCX image relationship de-duplication
- De-duplicate identical image payloads and media types into one OPC media part and one relationship while retaining all source aliases.
- Restore explicitly labelled cover drawings into dedicated document cover fields, eliminate duplicate cover drawings, and preserve inline image alt text.
- Extend cover round-trip tests to export an imported cover a second time and verify there is still one media part and one drawing.
- Package version 0.4.152; CI validation pending.

## Stage 4.193 — DOCX cover round-trip semantics
- Remove duplicate cover-page drawing generation from native DOCX export.
- Read DrawingML alternative text and restore explicitly marked cover images into `BookDocument.cover_bytes` and `cover_media_type` rather than treating them as inline chapter images.
- Add regression assertions for a single cover drawing, byte-for-byte cover restoration, and preservation of inline image alt text.
- Package version 0.4.151; CI validation pending.

## Stage 4.192 — DOCX cover-image preservation
- Validate DOCX image export using a structurally valid PNG fixture instead of opaque placeholder bytes.
- Add a dedicated cover-image package and import round-trip test, including relationship targets and byte-for-byte media retention.
- Verify both inline document images and the dedicated book-cover resource survive native DOCX export/import.
- Package version 0.4.150; CI validation pending.

## Stage 4.191 — preserve DOCX metadata collections
- Serialize multiple authors, subjects and identifiers using a semicolon-delimited core-property convention compatible with common Word metadata fields.
- Preserve publisher, series and series index in DOCX custom document properties and restore them during import.
- Add multi-value metadata round-trip coverage for native DOCX export/import.
- Package version 0.4.149; CI validation pending.

## Stage 4.190 — native DOCX export
- Add a native WordprocessingML DOCX writer with document/package relationships, core metadata, paragraph and heading styles, inline formatting, tabs and line breaks, hyperlinks, bookmarks, multilevel lists, tables and embedded images.
- Register DOCX as a native destination in the conversion engine, desktop format selector and self-hosted web API.
- Re-import generated DOCX files and enforce text-retention validation; add package, semantic round-trip, desktop mapping and API coverage.
- Package version 0.4.148; CI validation pending.

## Stage 4.189 — preserve DOCX tabs and explicit line breaks
- Map WordprocessingML `w:br` and `w:cr` controls to semantic break nodes instead of embedding raw newline characters in text spans.
- Retain `w:tab` as a literal tab character in its own inline span.
- Add DOCX importer regression coverage for tab, break and adjacent text ordering.
- Package version 0.4.147; CI validation pending.

## Stage 4.188 — browser ODT inline-style parity
- Parse text-style definitions from both `content.xml` automatic styles and `styles.xml`, resolving inherited parent styles.
- Preserve bold, italic, strike-through, superscript and subscript in browser ODT import and export.
- Extend Chromium integration coverage for inherited combined styles and native ODT round trips.
- Package version 0.4.146; CI validation pending.

## Stage 4.187 — preserve ODT inline text formatting on import
- Resolve named ODF text styles from content automatic styles and package styles, including inherited parent styles.
- Map bold, italic/oblique, strike-through, superscript and subscript properties to semantic inline nodes.
- Add native tests for inherited combined styles and exporter/importer formatting round trips.
- Package version 0.4.145; CI validation pending.

## Stage 4.186 — preserve tabs on native ODT export
- Serialize semantic tab spans as ODF `text:tab` elements rather than literal XML text characters.
- Preserve bookmark anchors around tab spans and retain explicit line-break elements.
- Add ODT package and import/export round-trip regression coverage for tab and line-break controls.
- Package version 0.4.144; CI validation pending.

## Stage 4.185 — preserve ODT tab characters
- Map ODF `text:tab` elements to literal tab characters so tabular alignment and intentional inline spacing are not lost on import.
- Keep ODF `text:line-break` as a semantic break node inside its paragraph.
- Add regression coverage for both controls in a minimal ODT package.
- Package version 0.4.143; CI validation pending.

## Stage 4.184 — preserve intentional empty RTF paragraphs
- Retain empty paragraphs between consecutive RTF \\par controls, preserving intentional scene spacing.
- Keep \\line soft breaks within paragraphs and ignore only leading/trailing empty document boundaries.
- Add a native RTF import regression test for empty interior paragraphs.
- Package version remains 0.4.142; CI validation pending.

## Stage 4.183 — strict native and browser RTF hyperlink target validation
- Permit only absolute HTTP(S), valid mailto targets and non-empty local fragment references in native and browser RTF hyperlink fields.
- Reject protocol-relative URLs, file/FTP/other schemes, URLs containing credentials, malformed percent escapes, control characters and backslashes.
- Preserve rejected link labels as ordinary text.
- Add native Python exporter and browser integration regression coverage for valid and invalid URL classes.
- Package version remains 0.4.142; CI validation pending.

## Stage 4.182 — Semantic browser RTF export
- Preserve book metadata (including HTML meta-author), chapter titles and semantic HTML formatting in browser-generated RTF instead of flattening content to plain text.
- Support Unicode, headings, inline emphasis, validated links (rejecting active or unsupported URI schemes), ordered/unordered lists, table text, line breaks and image alt-text placeholders.
- Validate browser-only offline RTF output and RTF-to-TXT round trips.
- Package version 0.4.142; full Python workflow run 47098402537 passed all 14 jobs (including Python tests, browser integration, web/Desktop smoke, Windows/Linux/macOS bundles, release/package audits and Python-version audit); Pages deployment run 47098402531 and Android emulator/build run 47098402666 also passed.

## Stage 4.181 — Native ODT export
- Add native ODT output with metadata, semantic paragraphs/headings, inline styles, hyperlinks, bookmarks, lists, tables and embedded images.
- Register ODT output in native conversion routing, desktop and self-hosted web API.
- Re-import generated ODT and verify text retention.
- Add exporter, package and API regression coverage.
- Package version 0.4.141; CI validation pending.

## Stage 4.180 — Native RTF export
- Add native RTF output with Unicode-safe text, metadata, semantic inline formatting and hyperlink fields.
- Register RTF output in native conversion routing, desktop and self-hosted web API.
- Re-import and verify native RTF output to detect text loss.
- Add exporter, dispatcher and API regression coverage.
- Package version 0.4.140; Python/browser and all Linux, macOS and Windows desktop CI jobs passed in run 47093356133. Pages and Android checks passed on the Stage 4.180 release commit.

## Stage 4.179 — ODT bookmark and internal-link preservation
- Preserve ODF text:bookmark-start markers as semantic anchors in native and browser importers.
- Retain fragment links to ODT bookmarks.
- Emit paired bookmark-start/bookmark-end markers when exporting browser ODT files.
- Add native and browser ODT bookmark round-trip coverage.
- Package version 0.4.139; full Python, browser, web, Android and cross-platform desktop CI run 47089825220 passed.

## Stage 4.178 — DOCX bookmark and internal-link preservation
- Preserve DOCX bookmark starts as semantic anchor elements.
- Preserve WordprocessingML internal hyperlinks that reference bookmarks through w:anchor.
- Distinguish RTF paragraph breaks from soft line breaks so document paragraph structure survives import.
- Add DOCX/ODT/RTF importer and native FB2 conversion regression fixtures, including metadata, headings, paragraphs and Unicode RTF text.
- Package version 0.4.138; covered by the successful full Stage 4.179 CI run 47089825220.

## Stage 4.177 — Office package archive hardening
- Validate DOCX/ODT ZIP metadata before parsing or extracting resources.
- Reject traversal/absolute/duplicate paths, symlinks, encryption, unsupported compression and archive expansion beyond bounded limits.
- Bound actual decompressed output as package XML and embedded resources are read.
- Constrain embedded image relationship resolution to the package root.
- Cap RTF input at 128 MiB before reading it into memory.
- Add malicious archive, unsafe relationship and RTF size regression tests.
- Package version 0.4.137; full Python, browser, web, desktop and Android CI run 47083771831 passed all jobs.

## Stage 4.176 — resilient PDF.js runtime loading
- Prefer same-origin pinned PDF.js assets for offline Pages/Android operation.
- Add a pinned jsDelivr fallback for wheel-installed self-hosted web deployments that do not package generated vendor files; PDF bytes remain browser-side.
- Resolve worker, CMaps, standard fonts and WASM resources against the selected asset base.
- Add local-first/fallback regression coverage.
- Package version 0.4.136; CI validation pending.

## Stage 4.175 — EPUB archive expansion-ratio guard
- Enforce a 1000:1 maximum expansion ratio for each EPUB ZIP member.
- Apply the check before reading archive resources, alongside existing size and member-count bounds.
- Add a generated high-expansion-ratio regression test.
- Package version 0.4.135; CI validation pending.

## Stage 4.174 — machine-readable web release metadata
- Expose application version and development stage in dedicated HTML meta tags.
- Validate HTML metadata against the package version and web manifest during Pages builds.
- Add tests proving version and stage mismatches fail the audit.
- Package version 0.4.134; CI validation pending.

## Stage 4.173 — restore optional Android App Bundle path
- Keep AAB generation available through a manual workflow dispatch input, disabled by default.
- Keep routine CI and tagged release publishing APK-only until Play Store release readiness.
- Verify signed and unsigned AAB artifacts when the optional path is selected.
- Package version 0.4.133; Android emulator and cross-platform CI validation pending.

## Stage 4.172 — APK-only Android packaging
- Build, verify and publish APK files only; do not generate or stage Android App Bundles.
- Preserve signed/unsigned release APK and debug APK outputs.
- Keep emulator runtime conversion coverage and optional keystore signing validation for release APK.
- Enforce the APK-only contract in workflow regression tests and documentation.
- Package version 0.4.132; CI validation pending.

## Stage 4.171 — Android release runtime gate
- Run Android WebView instrumentation in the tagged release workflow before APK/AAB staging.
- Reuse the API 35 emulator test that exercises the offline TXT-to-FB2 conversion path and download bridge.
- Prevent publishing Android artifacts when the release runtime smoke test fails.
- Add static regression coverage for the release workflow's emulator gate.
- Package version 0.4.131; CI validation pending.

## Stage 4.170 — flat Android release assets
- Stage Android APK and AAB outputs in a flat artifact directory before upload.
- Use explicit filenames that distinguish signed release packages, unsigned release packages and debug APKs.
- Ensure tagged release merging places Android files at the root consumed by release publishing and SHA-256 generation.
- Add regression coverage that flat Android packages are included in the release root and checksum manifest.
- Package version 0.4.130; Android emulator, flat APK/AAB staging and ephemeral signing smoke passed in CI run 47008825433; website build/deploy passed in run 47008825408; full cross-platform CI run 47009585982 passed all 14 jobs.

## Stage 4.169 — optional Android release signing
- Support release APK and AAB signing when a project-owned keystore and all required secrets are configured.
- Fail on partial signing configuration; retain clearly named unsigned outputs when no signing secrets are supplied.
- Apply the same conditional signing and verification to Android CI and tagged release workflows.
- When no production key is configured, use a short-lived CI-only key to test signed APK/AAB generation without replacing the uploaded unsigned artifacts.
- Document key generation, secret setup and long-term key custody; never store the private keystore in Git.
- Package version 0.4.129; Android emulator, unsigned artifact packaging and ephemeral signed-build smoke passed in CI run 47008253334; cross-platform CI pending.

## Stage 4.168 — Android release APK packaging
- Build and verify the release APK separately from the Play Store App Bundle.
- Include the release APK in Android CI artifacts and tagged release assets.
- Preserve explicit unsigned status until a project-owned Android release keystore is configured; never sign production builds with the debug key.
- Package version 0.4.128; Android build and emulator conversion smoke test passed in CI run 47005849095.

## Stage 4.167 — Android WebView conversion smoke test
- Exercise the actual browser conversion module from the Android WebView using a local TXT fixture.
- Convert TXT to FB2 entirely offline and assert the result filename, payload size, title and source text.
- Keep package asset, WebView origin, JavaScript bridge and temporary export cleanup checks in the emulator suite.
- Package version 0.4.127; Android emulator TXT-to-FB2 conversion smoke test passed in CI run 47005849095.

## Stage 4.166 — Android WebView runtime verification
- Launch the Android application in an API 35 x86_64 emulator during CI.
- Verify the offline converter, WebAssembly policy, PDF.js assets and injected download bridge at runtime.
- Exercise chunked export creation and cancellation cleanup.
- Keep physical ARMv7/ARM64 device certification and release signing as separate release-readiness tasks.
- Package version 0.4.126; CI validation pending.

## Stage 4.165 — Android interrupted-export cleanup
- Purge stale converted-file cache entries on app startup after process death.
- Clean active temporary exports and pending save copies when the Activity is destroyed.
- Preserve the existing chunked bridge and SAF export behavior.
- Package version 0.4.125; CI validation pending.

## Stage 4.164 — browser footnote relationship audit
- Add read-only footnote/endnote/noteref/backlink integrity checks to the local browser EPUB audit.
- Detect orphan notes, missing or broken backlinks, noterefs without IDs, duplicate IDs and missing local fragments.
- Scope fragment and note checks to the source XHTML document.
- Surface diagnostics in the browser report; no automatic semantic rewrites.
- Package version 0.4.124; CI validation pending.

## Stage 4.163 — complete Desktop navigation diagnostics
- Surface every navigation integrity issue in the Desktop EPUB audit details.
- Report missing internal fragments separately from missing package resources.
- Highlight the audit result when navigation or resource integrity problems exist.
- Clarify the dialog title as an EPUB audit rather than resource-only audit.
- Package version 0.4.123; CI run 46990403274 passed all 14 jobs.

## Stage 4.162 — footnote backlink integrity audit
- Detect orphaned footnote/endnote definitions without incoming noteref references.
- Validate that each noteref ID has a matching backlink inside the referenced note.
- Detect backlinks that target unrelated or missing noteref IDs.
- Support multiple noteref references to the same note.
- Surface relationship diagnostics in Desktop's EPUB audit; keep audit read-only.
- Package version 0.4.122; CI run 46989554044 passed all 14 jobs.

## Stage 4.161 — browser srcset tokenization correction
- Recognize whitespace between srcset URL candidates and descriptors.
- Preserve commas embedded in data URLs and retain candidate descriptors.
- Audit and repair only the exact selected responsive image URL token.
- Expand browser integration assertions to include the repaired srcset candidate.
- Package version 0.4.121; CI run 46988700540 passed all 14 jobs.

## Stage 4.160 — browser resource repair audit count regression
- Align browser integration assertions with the fixture's four unique and one ambiguous missing resource.
- Assert the aggregate missing-reference count separately from actionable unique and ambiguous repair counts.
- No production behavior changes.
- Package version 0.4.120; CI validation pending.

## Stage 4.159 — responsive image srcset resource repair
- Audit local srcset candidates in EPUB XHTML content.
- Preserve data URL commas, candidate descriptors and all non-selected candidates.
- Rewrite only the approved missing URL token after a fresh audit.
- Add native and browser regression coverage.
- Package version 0.4.119; CI validation pending.

## Stage 4.158 — inline CSS resource repair
- Audit local CSS url() references inside XHTML style attributes.
- Apply repairs only after fresh source-specific audit and explicit candidate approval.
- Preserve other declarations and inline CSS text while rewriting the exact missing URL.
- Add native and browser regression coverage.
- Package version 0.4.118; CI run 46985478221 passed all 14 jobs.

## Stage 4.157 — native ambiguous-repair regression coverage
- Prove ambiguous CSS/content repair accepts only an explicit current candidate.
- Verify correct relative URL generation for CSS imports and content attributes.
- Verify unapproved destinations are rejected without source mutation.
- Package version 0.4.117; CI run 46983663541 passed all 14 jobs.

## Stage 4.156 — interactive ambiguous resource repair
- Provide explicit candidate pickers for ambiguous EPUB resource references in Desktop and browser UIs.
- Skip ambiguous suggestions unless a user selects a concrete candidate.
- Revalidate each selection against a fresh audit and reject stale/unknown sources or destinations outside the candidate set.
- Add browser integration coverage for a manually selected ambiguous resource path.
- Package version 0.4.116; CI run 46982882152 passed all 14 jobs.

## Stage 4.155 — exact browser EPUB resource repair
- Audit CSS url() and @import dependencies with URL-aware local path resolution.
- Retain exact source and attribute/token context for repair proposals.
- Rewrite only matching references in the audited source document; avoid global text replacement across EPUB files.
- Preserve query and fragment suffixes and reject stale reference data.
- Package version 0.4.115; CI run 46981884197 passed all 14 jobs.

## Stage 4.154 — approval-bound EPUB resource repair
- Bind every CSS/content repair approval to a currently missing reference from the fresh audit.
- Validate the selected replacement against that reference's audited candidate list, rejecting stale proposals and arbitrary rewrites.
- Preserve explicit approval and allow manual selection only among the candidates identified for that exact missing path.
- Package version 0.4.114; included in successful CI run 46981884197.

## Stage 4.153 — actionable EPUB resource repair proposals
- Expose missing CSS/content resource suggestions through cleanup properties and CLI analysis JSON.
- Include unique replacement candidates and ambiguity details while preserving exact source/attribute context.
- Keep the entire analysis path read-only; actual repairs still require explicit approval through the repair API.
- Package version 0.4.113; CI validation pending.

## Stage 4.152 — transitive EPUB resource usage and prune preview
- Trace local package resource references from content nodes and recursively follow CSS @import and url() dependencies.
- Distinguish reachable resources, unreferenced resources, conservatively protected entries and prune candidates.
- Resource removal requires explicit approval and a fresh candidate validation; no automatic pruning.
- The CLI `--analyze` report includes the graph and candidates; OPF manifest inventories and cached reports are not treated as actual references.
- Approved removal also updates preserved OPF manifest entries and cached resource-analysis results.
- Package version 0.4.112; full GitHub Actions run 46955962592 passed all 13 jobs.

## Stage 4.151 corrective follow-up — heading boundary word accounting
- Fix segment estimates to measure at the start of a heading child; heading text belongs to the segment beginning at that heading, and child tails are counted once.
- Add regression coverage for multi-word boundary headings.

## Stage 4.151 — heading-aware chapter split proposals
- Structure analysis now proposes only existing direct-child heading boundaries near the target word count, with preview indices, labels and segment estimates.
- Oversized content without a safe heading boundary is explicitly marked for manual review; analysis remains read-only.
- Package version 0.4.111; CI validation pending.

## Stage 4.150 — ambiguous fragment target detection
- Navigation audit marks links to duplicate IDs as ambiguous, omits duplicate IDs from suggestions and rejects them as repair destinations.
- Unique target repairs remain available when unrelated duplicate IDs exist.
- Package version 0.4.110; CI validation pending.

## Stage 4.149 — safe approved navigation-fragment repair
- Fragment repairs are limited to currently missing IDs and existing audited targets; Unicode/reserved fragment characters are URI-encoded.
- External and cross-document links are never rewritten by this repair path.
- Package version 0.4.109; CI validation pending.

## Stage 4.148 — release/web version audit gate
- A shared audit now checks package/runtime/web manifest, visible web badge, API version comparison, installed asset inclusion and stage records.
- CI and manual desktop/installer build entry points run the audit before packaging/deployment; an installer version override that differs from the package is rejected.
- Package version 0.4.108; Stage 4.148 CI validation pending.

## Stage 4.147 — web/build version synchronization
- Add an explicit web version manifest and visible footer badge so GitHub Pages reports the exact version bundled with its assets.
- Compare the browser manifest with the self-hosted API runtime version and flag mismatches instead of silently treating mixed assets as current.
- Package version 0.4.108; Stage 4.147 CI validation pending.

## Stage 4.146 — package version and release-status consistency
- Synchronize package metadata, runtime version, README and stage notes to 0.4.108.
- Make the version consistency test cover the newest CHANGELOG and ROADMAP entries, preventing stale development-stage metadata.
- Stage 4.145 full CI run 46892050703 passed all 13 jobs. Package version 0.4.108; Stage 4.146 validation pending.

## Stage 4.145 follow-up — clean static API capability probe
- Static browser integration now mocks `/api/health` as unavailable to avoid a predictable static-server 404 console error while retaining the browser-local conversion path.
- The API guard still permits only same-origin capability probes; conversion requests remain forbidden.
- Version 0.4.107; corrective CI validation pending.

## Stage 4.145 — GitHub Pages API discovery regression
- The browser integration test now recognizes the two same-origin GET capability probes required by self-hosted mode.
- Any other API request remains a failure; the browser test still verifies the conversion and EPUB repair flow on the static server without a conversion API.
- Package version 0.4.107; CI validation pending.

## Stage 4.143 — FB3 truthful UTC creation metadata
- CI caught a test-fixture helper mix-up (the importer fixture was accidentally replaced with the exporter helper); the test now constructs an FB3 input fixture and exports the imported document correctly.

- Replace the fixed, misleading 2000 creation timestamp with the actual export time in UTC.
- Emit an ISO 8601 timestamp with an explicit UTC offset.
- Add a regression test that parses the generated FB3 document-info timestamp and verifies timezone awareness.
- Package version 0.4.105; Full GitHub Actions run 46881135250 passed for the corrected commit: 452 tests passed, 1 skipped; browser integration, web/package smoke, Markdown conformance, source checkpoint and Windows/Linux/macOS x64/arm64 bundles succeeded.

## Stage 4.142 — FB3 fragment image relationship references

- Resolve image relationship IDs written as fragment references (for example, `src="#coverRel"`) as well as bare IDs.
- Preserve the resolved package resource path in the semantic image node.
- Add an FB3 regression fixture verifying both resource extraction and image-node target resolution.
- Package version 0.4.104; CI validation pending.

## Stage 4.141 — FB3 relationship path case integrity

- Match normalized OPC relationship targets against actual ZIP member paths with exact case.
- Avoid false-positive target validation caused by a lowercased member-name set.
- Compare body relationship targets with the actual resolved body part path.
- Add regressions for case-mismatched body and image targets; malformed packages now raise FB3ImportError rather than leaking ZIP KeyError.
- Package version 0.4.103; CI validation pending.

## Stage 4.140 — FB3 publisher and identifier round-trip

- Import FB3 document-info identifiers into the shared metadata model.
- Export publisher metadata and document identifiers into FB3 description metadata.
- Preserve an existing source document ID when available; otherwise use the first model identifier.
- Add metadata import/export round-trip regression coverage.
- Package version 0.4.102; CI validation pending.

## Stage 4.139 — FB3 relationship target integrity
- Initial CI exposed a missed image-target validation insertion and runtime version mismatch; both were corrected in the follow-up commit.

- Reject internal body and image relationships whose normalized targets do not exist in the package.
- Reject unsupported OPC TargetMode values instead of silently treating them as internal resources.
- Add regression tests for missing body/image targets and invalid TargetMode.
- Package version 0.4.101; CI validation pending.

## Stage 4.138 — FB3 relationship integrity validation

- Validate OPC relationship roots and required Id/Type/Target attributes.
- Reject duplicate relationship IDs and ambiguous relationship-part candidates.
- Keep external targets out of internal resource resolution.
- Add regression tests for duplicate IDs and ambiguous package paths.
- Package version 0.4.100; full GitHub Actions run 46872612155 passed (445 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded).

## Stage 4.137 — FB3 OPC relationship resolution and nesting limits

- Resolve relationship targets from the source part location instead of assuming package-root-relative paths.
- Keep absolute package targets and prevent traversal outside the package root.
- Enforce a bounded nested FB3 wrapper depth.
- Add regression coverage for relative image resources and excessive nesting.
- Package version 0.4.99; full GitHub Actions run 46871471978 passed (443 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded).

## Stage 4.136 — FictionBook ZIP variants and FB3 package support

- Add native FB2 ZIP input/output (.fb2.zip, .fbz) with safe archive validation.
- Add native FB3 package and .fb3.zip wrapper input/output using OPC package relationships and image resources.
- Register compound extensions across desktop, CLI, web API and local browser converter.
- Add regression tests for import/export, metadata, resources and web dispatch.
- Package version 0.4.98; full GitHub Actions run 46868688382 passed (441 tests passed, 1 skipped; browser FB2 ZIP/FB3/FB3.zip round-trips and all platform bundles successful).

## Stage 4.135 — preserve attributes on semantic inline Markdown nodes

- Retain non-syntax attributes on semantic inline formatting, links, code and images using the safe raw-HTML serializer.
- Add serializer coverage for formatting, link and image attributes.
- Package version 0.4.97; full GitHub Actions run 46865444009 passed.

## Stage 4.134 — preserve attributes on inline HTML spans

- Retain non-empty attributes on inline `span` elements in Markdown export.
- Add round-trip coverage for span class/data attributes and nested emphasis.
- Package version 0.4.96; full GitHub Actions run 46863217200 passed.

## Stage 4.133 — strict ZIP end-of-directory handling

- Select the end-of-central-directory record only when its declared comment ends exactly at the archive boundary.
- Ignore fake EOCD signatures embedded in a valid comment and reject appended trailing bytes.
- Add browser integration tests for both cases.
- Package version 0.4.95; full GitHub Actions run 46861256855 passed.

## Stage 4.132 — browser ZIP extra-field validation

- Validate extra-field TLV structure in central-directory and local ZIP headers.
- Reject truncated extra-field records and payloads before resource extraction.
- Add browser integration coverage for malformed EPUB extra fields.
- Package version 0.4.94; validated by full GitHub Actions run 46861256855.

## Stage 4.131 — release ZIP directory-entry consistency

- Validate directory-name/mode consistency and reject directory entries carrying data.
- Apply declared and actual decompression limits and CRC verification to every ZIP member, including malformed directory entries.
- Add regression coverage for these archive metadata inconsistencies.
- Package version 0.4.93; validated by full GitHub Actions run 46861256855.

## Stage 4.130 — Unicode-normalized release ZIP path audit

- Reject non-NFC archive member names and detect NFC-normalized case-insensitive collisions.
- Cover composed/decomposed Unicode path variants with regression tests.
- Package version 0.4.92; validated by full GitHub Actions run 46861256855.

## Stage 4.129 — Python-version audit failure-path regression

- Preserve the test-backed mismatch message when setup-python steps do not all use the shared version file.
- Fail explicitly when CI/release workflows contain no setup-python steps.
- Add regression coverage for the empty setup-python case.
- Package version 0.4.91; CI validation pending.

## Stage 4.128 — portable release ZIP path hardening

- Harden the release archive auditor against Windows extraction ambiguities and non-canonical ZIP paths.
- Cover reserved device names, alternate data streams, control characters, trailing dot/space components, duplicate separators, and inconsistent directory entry names.
- Package version 0.4.90; automated validation pending.

## Stage 4.127 — strict conformance report count typing

- Reject booleans and non-integer/negative values in top-level conformance counters before comparing report totals.
- Add regression coverage for boolean count values.
- Package version 0.4.89; CI validation pending.

## Stage 4.126 — Markdown conformance report audit reconciliation

- Validate exact unique fixture and result-suite identities for CommonMark, GFM core, and GFM extensions.
- Reconcile the top-level skipped count against suite totals.
- Add regression tests for skipped-total tampering and duplicate suite identities.
- Package version 0.4.88; CI validation pending.

## Stage 4.125 — portable ZIP Unix metadata regression coverage

- Add a POSIX regression test for `zip_bundle()` confirming executable permission bits survive archive creation.
- Verify symbolic links are stored as symbolic-link entries with their link target text, rather than dereferenced into regular files.
- Package version 0.4.87; CI validation pending.

## Stage 4.124 — verify Windows release artifact separation

- Add a packaging integration regression test that runs the Windows packaging entry point with mocked installer compilation.
- Verify that the portable ZIP and the standalone installer are both produced as distinct release assets.
- Inspect the actual ZIP produced by the entry point and confirm it contains the executable and `data/` runtime but no installer executable.
- Package version 0.4.86; CI validation pending.

## Stage 4.123 — portable desktop bundle layout regression tests (implemented; CI pending)

- Add a portable archive layout test for executable + `data/` runtime, absence of `_internal/`, and exclusion of the installer.
- Mock the PyInstaller build invocation and assert `--contents-directory data`.
- Package version 0.4.85; see `docs/STAGE_4_123.md`.

## Stage 4.122 — Python-version audit YAML coverage and regression tests (implemented; CI pending)

- Scan both `.yml` and `.yaml` GitHub Actions workflow files in the Python-version audit.
- Add focused regression tests for shared pin use, hard-coded version rejection in both YAML extensions, and detection of setup-python steps that do not use `.python-version`.
- Package version 0.4.84; see `docs/STAGE_4_122.md`.

## Stage 4.121 — package and README version consistency guard (implemented; CI pending)

- Add a test that parses the authoritative project version from `pyproject.toml`.
- Verify runtime `__version__` and the README development-status version match exactly.
- Prevent the version/status drift found during Stage 4.120 from recurring.
- Package version 0.4.83.

## Stage 4.120 — document browser/native format parity accurately (implemented; CI pending)

- Update the README Pages feature summary to include the implemented browser MOBI6, AZW, AZW3/AZW8, HTML, DOCX, ODT, RTF and PDF routes.
- Distinguish browser-disabled KFX from the optional native DRM-free KFX backend.
- Preserve the local-only GitHub Pages architecture and PDF OCR/rasterization limitations.
- Package version 0.4.82.

## Stage 4.119 — reconcile browser format-policy documentation (implemented; CI pending)

- Correct the WebAssembly format-policy guide to match the verified output routes: browser MOBI6, AZW3/AZW8, PDF and AZW routes are enabled.
- Explicitly state that browser KFX output remains disabled; the native optional KFX backend is a separate capability.
- Add a route-level regression assertion that the browser never advertises KFX output.
- Package version 0.4.81.

## Stage 4.118 — single-pass browser DOCX table cell rendering (implemented; CI pending)

- Handle table cells before generic child rendering so block/inline cell content is rendered exactly once.
- Avoid duplicate side effects when cells contain images, hyperlinks or bookmarks; retain the multi-paragraph and bold-header behavior from Stage 4.117.
- Keep generated DrawingML IDs deterministic and avoid consuming unused IDs while traversing table cells.
- Package version 0.4.80.

## Stage 4.117 — valid block structure in browser DOCX table cells (implemented; CI pending)

- Render table-cell block children as independent Word paragraphs instead of nesting `w:p` elements inside another paragraph.
- Preserve multiple paragraphs and headings/lists within cells; use inline wrapping only when a cell has no block children.
- Apply bold run properties to table header cells.
- Add browser integration checks for paragraph counts, absence of nested paragraphs and header emphasis.
- Package version 0.4.79.

## Stage 4.116 — unique DrawingML IDs for browser DOCX images (implemented; CI pending)

- Allocate document-wide unique IDs for each emitted `wp:docPr` and `pic:cNvPr` drawing, including repeated uses of the same image across chapters.
- Add a second image occurrence to the EPUB fixture and verify that both OOXML drawing ID sets contain unique values.
- Package version 0.4.78.

## Stage 4.115 — preserve image aspect ratios in browser DOCX export (implemented; browser integration passed; full matrix pending)

- Decode embedded browser images before DOCX assembly and compute DrawingML extents from source pixel dimensions at 96 DPI.
- Constrain images to a 6 × 8.5 inch content box without distorting aspect ratio; retain a safe 1-inch square fallback when decoding is unavailable.
- Add a valid 800 × 400 EPUB image fixture and assert the emitted DOCX drawing extent preserves its 2:1 ratio.
- Package version 0.4.77.

## Stage 4.114 — DOCX cross-chapter fragment navigation (implemented; CI pending)

- Scope browser DOCX bookmarks per chapter so duplicate HTML IDs in different chapters remain unambiguous.
- Resolve relative EPUB spine links and convert cross-chapter fragment links into Word anchor hyperlinks when their target chapter contains the referenced ID.
- Extend the browser EPUB fixture with a second spine chapter and add EPUB → DOCX assertions for the cross-chapter hyperlink and target bookmark.
- Package version 0.4.76.

## Stage 4.113 — preserve DOCX hyperlinks and local bookmarks in browser export (implemented; CI pending)

- Generate OOXML hyperlink relationships for external HTTP(S) and mailto links in browser DOCX output.
- Preserve same-document fragment links as Word hyperlinks and emit matching bookmarks for elements carrying the referenced IDs.
- Retain nested inline formatting inside hyperlinks and add browser assertions for relationship targets, anchor references and bookmark targets.
- Package version 0.4.75.

## Stage 4.112 — preserve nested inline styles in browser DOCX export (implemented; CI pending)

- Replace flattened strong/emphasis/strike rendering with recursive run-property propagation in the browser DOCX writer.
- Preserve combined formatting on nested text, including bold+italic and bold+strikethrough, instead of flattening nested inline nodes to plain text.
- Add a Markdown → DOCX browser round-trip assertion that inspects the OOXML run properties.
- Package version 0.4.74.

## Stage 4.111 — browser ZIP compression fallback and package coverage (implemented; browser integration passed; full matrix pending)

- Add an integration path with `CompressionStream` disabled to verify graceful, valid stored-entry fallback rather than a failed browser conversion.
- Assert DEFLATE on EPUB navigation, DOCX document XML and ODT content XML; verify EPUB/ODT `mimetype` remains first and stored.
- Reconcile historical changelog notes that described browser ZIP output as store-only before Stage 4.110.
- Package version 0.4.73.

## Stage 4.110 — browser ZIP DEFLATE compression (implemented; browser integration passed; full matrix pending)

- Add standards-compliant raw DEFLATE compression to the browser ZIP writer for compressible document resources.
- Keep EPUB and ODT `mimetype` entries first and stored; avoid recompressing already-compressed image, media, archive and PDF payloads.
- Fall back to valid stored entries when the browser lacks raw DEFLATE support or compression does not reduce size.
- Convert package writers to asynchronous ZIP assembly and add browser assertions for entry order and compression methods.
- Package version 0.4.72.

## Stage 4.109 — EPUB navigation fallback correctness (implemented; browser integration passed; full matrix pending)

- Collect EPUB 3 navigation links only from a recognized `epub:type="toc"` nav; do not promote landmarks or page-list links into chapter TOC entries.
- When the EPUB 3 navigation document has no TOC nav, use the NCX navigation map for source labels and hierarchy.
- Add browser regression coverage with landmarks, page-list and NCX entries; verify that only the NCX editorial entry is retained.
- Package version 0.4.71.

## Stage 4.108 — Unicode-aware browser chapter analysis (implemented; CI passed)
- Count Unicode letters and numbers in browser chapter analysis, including Cyrillic; add localized 125-word integration coverage.
- Advisory only; chapter content and split boundaries are unchanged. Package version 0.4.70.

## Stage 4.103 — opt-in unique EPUB resource repair (implemented; CI pending)
- Add a persisted Desktop/Pages setting to apply unique EPUB resource repairs during conversion.
- Apply unique CSS/content matches only; preserve ambiguous/unresolved references and report them.
- Add native/browser regression coverage. See docs/STAGE_4_103.md.

## Stage 4.102 — restore extended conversion settings (implemented; CI pending)
- Restore Desktop presets, backend selection, persistence, paragraph detection and PDF page-size controls.
- Restore browser settings for device profiles, image optimization, chapter splitting, TXT handling and PDF page size; persist and apply them in the local browser converter.
- Add native TXT paragraph detection and configurable native/browser PDF page geometry.
- Package version 0.4.64; see docs/STAGE_4_102.md.

## Stage 4.101 — nested blockquote/list footnote definitions (implemented; CI pending)
- Add regression coverage for a footnote reference in a quoted list item and a definition in a nested list item, including continuation content.
- Reconcile TEXT_FORMATS.md with the implemented nested dependency and container behavior.
- Package version 0.4.63; see docs/STAGE_4_101.md.

## Stage 4.100 — nested-container Markdown footnote fence regression (implemented; CI pending)
- Add regression coverage for an unterminated fence in a list nested within a blockquote.
- Verify that leaving both containers restores top-level footnote parsing and keeps code examples literal.
- No production behavior change; package version 0.4.62. See docs/STAGE_4_100.md.

## Stage 4.99 — list-item-scoped Markdown footnote fences (implementation committed; CI pending)
- Track list-item content indentation for fences opened after list markers or on indented continuation lines.
- Stop protecting code when a nonblank line leaves the list item's content indentation; nested fences inherit the continuation indentation.
- Add regression coverage for an unclosed list fence followed by a valid top-level footnote.
- Package version 0.4.61; see docs/STAGE_4_99.md.

## Stage 4.98 — blockquote-scoped Markdown footnote fences (implementation committed; CI pending)
- Track the blockquote depth for Markdown fences during footnote extraction and reference masking.
- Stop protecting code when its blockquote container ends, preventing following top-level footnote definitions/references from being swallowed.
- Add regression coverage for an unclosed quoted fence and a real outside footnote.
- Package version 0.4.59; see docs/STAGE_4_98.md.

## Stage 4.97 — roadmap conformance-status reconciliation (completed)
- Corrected historical stage notes that still described the pinned upstream CommonMark/GFM execution as pending after Stage 4.94 had completed.
- Preserved historical implementation notes while distinguishing the closed upstream fixture gate from the still-open broader semantic round-trip audit.
- No runtime behavior or package version changed.

## Stage 4.96 — list-container fenced-code footnote isolation (completed; CI run 46644216949 passed)
- Added list-prefix-aware fence detection to protect footnote-like syntax inside fenced code in list items.
- Added regression coverage for literal list-code references and a real outside reference.
- Package version 0.4.58. All Python, browser, conformance, audit, smoke, packaging and Windows/Linux/macOS x64/ARM64 bundle jobs passed; see docs/STAGE_4_96.md.

## Stage 4.95 — blockquote fenced-code footnote isolation (completed; CI run 46641188195 passed)
- Updated code masking so footnote references inside fenced/indented code nested in blockquotes remain literal.
- Added regression test contrasting a quoted-code reference with a real reference.
- CI: 387 Python tests passed, 1 skipped; browser integration, web smoke, pinned Markdown conformance, package/archive smoke, version audit, desktop smoke, and all platform bundles passed.

## Stage 4.94 — pinned CommonMark/GFM conformance report audited (completed)
- Retrieved and audited CI artifact 15464975647 from workflow run 46601996381; report schema v2 is valid.
- CommonMark 652/652 and GFM core 670/670 passed; GFM extensions 29/29 scanned passed; 1,351 passed, 0 failed, 1 skipped overall.
- Recorded exact upstream revisions and report fingerprint in docs/STAGE_4_94.md.
- Closed the upstream fixture execution gate. Broader converter semantic round-trip review remains a release-readiness task.

## Stage 4.93 — AZW8 cover metadata round-trip regression (completed)
- Added EPUB cover fixture → AZW8 → FB2 browser assertions for the PalmDB signature and retained coverpage/binary image.
- Package version 0.4.56.
- GitHub Actions run 46601996381 passed all tests, audits, browser integration, and Windows/Linux/macOS x64/ARM64 bundles; rerun of macOS ARM64 passed.
- The unchanged web assets remain covered by successful Pages deployment 46601230333. See docs/STAGE_4_93.md.

## Stage 4.92 — browser AZW8/KF8 output (completed)
- Enabled native KF8 writer as a separate AZW8 browser output option (route ID 8) with .azw8 extension.
- Added WebAssembly route-policy and TXT → AZW8 → FB2 integration assertions.
- KFX route ID 10 remains unsupported; KFX is not a KF8 alias.
- Package version 0.4.55. See docs/STAGE_4_92.md.
- CI and GitHub Pages deployment succeeded (workflow run 46601230289; Pages run 46601230333).

## Stage 4.91 — browser cover metadata preservation (completed)
- Preserve cover image declared by EPUB3 manifest `cover-image` or EPUB2 `meta name="cover"`.
- Extract FB2 `coverpage` image and carry it through the browser book model.
- Preserve cover images through FB2, MOBI6/AZW and AZW3/KF8 round-trips using embedded image resources and EXTH cover metadata.
- Add a dedicated EPUB cover fixture and browser integration assertions for MOBI and AZW3 cover round-trips.
- Package version advanced to 0.4.54.
- GitHub Actions run 46543935661 passed: 386 Python tests, 1 skipped; browser integration, web/desktop smoke, packaging, conformance, version audit and all platform bundles succeeded.

## Stage 4.90 — native browser AZW3/KF8 output (completed)
- Added a static AZW3 writer producing PalmDB/KF8 records, FDST, SKEL/FRAG/INDX/TAGX/CNCX, common EXTH metadata, chapter skeletons and embedded images.
- Added AZW3 output route ID 7, UI option and text/image AZW3→FB2 round-trip coverage.
- Package version 0.4.52; GitHub Actions run 46542536444 passed all Python, browser, packaging, conformance and platform jobs; Pages deployment 46542536463 succeeded.
- Non-image resources and KFX remain unsupported in this browser writer.

## Stage 4.89 — browser HUFF/CDIC text decompression (completed)
- Added a bounded HUFF/CDIC decoder shared by MOBI6 and KF8/AZW3 import paths.
- Safety limits: 16 MiB dictionary, 64 KiB phrase expansion, 32 recursive phrase levels, and caller-bounded output.
- Added decoder unit tests and a synthetic HUFF-compressed MOBI6 browser conversion fixture.
- Package version 0.4.51; CI run 46540437290 passed all 13 jobs; Pages deployment 46539877833 succeeded.

## Stage 4.88 — browser-local KF8/AZW3/AZW8 import (completed)
- Added standalone and combo KF8/AZW3 parsing with PalmDB bounds checks, uncompressed/PalmDOC text, FDST primary flow, INDX/TAGX skeleton/fragment reconstruction and embedded image references.
- Added AZW3/AZW8 input routes, synthetic browser fixture and text/image extraction assertions.
- HUFF/CDIC, DRM, KFX, native TOC and AZW3 output remain outside this stage.
- Package version 0.4.50; GitHub Actions run 46538944295 passed all 13 jobs; Pages deployment 46538048963 succeeded.

## Stage 4.87 — browser-local MOBI-compatible AZW (completed)
- Added AZW input and AZW output using the browser's unencrypted MOBI6-compatible adapter.
- Enabled AZW format IDs in the WebAssembly route policy and added synthetic AZW import plus output round-trip tests.
- Package version 0.4.49; GitHub Actions run 46536905040 passed all 13 jobs; Pages deployment 46536905046 succeeded.

## Stage 4.86 — browser-local native MOBI6 adapter (completed)
- Browser-local unencrypted MOBI6/PalmDB import and output are implemented with text, common EXTH metadata and recognized image records.
- Supports uncompressed and PalmDOC text; HUFF/CDIC, DRM and KF8/AZW3 are not included in this stage.
- Pages route policy and browser format catalog include native MOBI6; version 0.4.48.
- CI run 46534771106 passed all 13 jobs; 386 Python tests passed, 1 skipped; browser text/image round-trips and independent fixture passed.

## Stage 4.85 — enforce the browser-only conversion boundary (completed)
- Browser integration records outbound requests and fails if the Pages converter contacts any external HTTP(S) host.
- Keeps the existing no-API assertion and adds an explicit no-third-party-server regression.
- Package version advanced to 0.4.47.
- GitHub Actions run 46530800538 passed all 13 jobs; Python suite 386 passed, 1 skipped; browser integration and all packaging/smoke/conformance jobs passed.

## Stage 4.84 — browser-local PDF import/export and Pages deployment (completed)
- Added same-origin PDF.js assets to the Pages build for selectable-text PDF import.
- Added image-page PDF export and explicit limitations for scanned/OCR and searchable/reflowable output.
- Browser integration and Pages deployment passed; CI validated the Windows portable and installer artifacts separately.

## Stage 4.83 — native text/PDF output integrity and release-candidate CI (completed)
- Native TXT/Markdown/PDF outputs are re-imported and checked for retained text; checks tolerate reflow and source-format-specific normalization while rejecting substantial truncation.
- Regression coverage exercises text-loss rejection and PDF/TXT/Markdown conversion paths.
- Fixed Unicode word tokenization and preserved native format capability dispatch during the integrity audit.
- Full CI for release-candidate commit `ed2fba0677dcf4e5619bf7dd5d75734ae59ff9c5` passed: Python 3.14, browser integration, Markdown conformance, web and desktop smoke, package/release archive checks, and Windows/macOS/Linux bundles.

## Stage 4.82 — verified atomic output publication (completed)
- Native and Calibre conversions now write to a unique staging file beside the requested destination.
- The staged filename retains the complete target name, so format detection (including `.kepub.epub`) remains correct.
- The destination is replaced atomically only after native export and re-import validation succeeds; failed conversions clean up the staging file and leave an existing destination untouched.
- Added tests for partial-output failure, preservation of the previous destination, successful native publication, and staging-file cleanup; Calibre failure preservation is also covered.
- Native EPUB/KEPUB and FB2 exports now compare per-body text signatures after re-import, in addition to chapter/body-count validation; text loss rejects and removes the staged output.
- Validation passed in full CI run 46601230289: Python suite, browser integration, package smoke, platform builds and release archive audit succeeded.

## Stage 4.81 — KEPUB conversion integrity (completed)
- Native conversion now reparses KEPUB output and validates the expected chapter/body count instead of skipping structural validation for the `.kepub.epub` filename.
- A structural validation failure removes the invalid generated output and raises a clear error.
- Regression tests cover malformed/truncated chapter output, exact chapter text preservation, maximum span chunk length, actual newlines in protected regions, and the native FB2-to-KEPUB pipeline for both `.kepub` and `.kepub.epub` naming conventions.
- Full CI validation passed in run 46601230289, including Python, browser integration, conformance, packaging and platform bundles.

## Stage 4.80 — Kobo KEPUB reading-location markup (completed)
- Exporter recognizes `.kepub.epub` and `.kepub` output names and emits EPUB 3.
- Adds Kobo `koboSpan` reading-location spans with chapter-scoped IDs and sentence/length-based text segmentation.
- Preserves XHTML mixed-content order and whitespace when wrapping text and tails.
- Avoids wrapping code/pre/script/style text and avoids nesting already marked Kobo spans.
- Added tests for chapter IDs, span uniqueness, long text segmentation, regular EPUB remaining unchanged and re-export of existing spans.
- This is Kobo-optimized reflowable EPUB output; complete vendor-specific behavior and physical Kobo device validation remain outside the test environment.

## Stage 4.79 — correct MOBI/KF8 record-0 field offsets (completed)
- MOBI6 import now reads full-title offset/length, EXTH flags and first-image record from the documented record-0 offsets.
- MOBI6 export writes those fields at the corresponding record-0 positions while keeping their values relative to record 0.
- KF8 export now writes full-title offset/length at record-0 offsets 0x54/0x58.
- Updated synthetic fixtures and added byte-level header assertions so importer/exporter agreement cannot mask malformed headers.

## Stage 4.78 — import MOBI/KF8 combo files (completed)
- Detects EXTH 121 KF8 boundary metadata and validates the following BOUNDARY sentinel/KF8 record-0 header.
- Slices the PalmDB at the KF8 record-0 segment so KF8-relative record indexes remain valid.
- MOBI6 importer dispatches combo files to the native KF8 reconstruction path rather than silently exporting the legacy KF7 text.
- Added synthetic hybrid PalmDB fixtures covering direct AZW3 import and `.mobi` dispatch.

## Stage 4.77 — native DRM-free KFX adapter (completed)
- Added native KFX import/export through the optional MIT-licensed `ebook-rs` Python extension (pinned to the 0.20.x API line).
- KFX import normalizes the KFX book through an in-memory EPUB 3 package and the existing native EPUB importer.
- KFX export uses the native EPUB 3 writer as the interchange and validates the resulting CONT container.
- `.azw8` input dispatches by magic: CONT KFX or standalone KF8/AZW3.
- Added KFX native output to desktop and web catalogs; Calibre KFX options remain separate.
- Desktop and web extras install the engine; added PyInstaller hidden import and third-party MIT notice.
- DRM, KFX-ZIP, Kindle in Motion and specialized notebook variants remain unsupported.

## Stage 4.76 — expose native outputs in web converter (completed)
- Web API native format catalog now includes MOBI6, AZW3, AZW8 and reflowed PDF.
- Web output selector distinguishes native options from explicit Calibre options.
- Client sends the native backend for native format IDs and the Calibre backend for Calibre-specific IDs.
- Corrected fallback download extensions for Calibre-specific IDs.
- API tests exercise TXT-to-AZW3/AZW8/MOBI/PDF conversion and native re-import.

## Stage 4.75 — expose native MOBI6 in desktop (completed)
- Added the native MOBI6 output option to the desktop format selector.
- Maps `MOBI (Native)` to the `.mobi` extension independently of Calibre availability.
- Added desktop output-label mapping regression coverage.
- MOBI6 native output is distinct from optional Calibre MOBI/KFX formats.

## Stage 4.74 — native MOBI6 export (completed)
- Added a native unencrypted MOBI6 writer using UTF-8 and uncompressed PalmDOC text records.
- Emits PalmDB record tables, MOBI6 headers, common EXTH metadata, recognized image records and cover metadata.
- Maps local image references to MOBI record indexes and validates generated files by native re-import.
- Adds .mobi destination support to the native engine.
- Round-trip tests cover text, metadata, image, cover, PalmDB/MOBI6 headers and native TXT-to-MOBI pipeline.
- MOBI6 output is not KF8/AZW3 or KFX output.

## Stage 4.72 — validate native conversion pipeline to AZW3 (completed)
- Added an end-to-end native conversion test from TXT through the dispatcher/cleanup/export/verification path to AZW3.
- The test confirms the produced KF8 package is re-importable and retains the source text.

## Stage 4.73 — preserve KF8 multi-body structure and harden output (completed)
- KF8 export now writes one skeleton/fragment pair per source body and maps NCX targets to the corresponding reconstructed body.
- Large text flows are split into PalmDOC records of 4096 bytes; FDST/SKEL/FRAG/NCX/resource record indexes are computed from the actual text-record count.
- Added validation for recognized image signatures, automatic inclusion of a valid cover image, and rejection of referenced local non-image resources the writer cannot yet package.
- Enforces the 256 MiB complete output limit and correct PalmDB record-table attributes/unique IDs.
- Regression tests cover multiple bodies, multi-record text and unsupported resource rejection.

## Stage 4.71 — expose native AZW3/AZW8 in desktop and analysis CLI (completed)
- Desktop output selector now offers AZW3 and AZW8 as native formats independent of Calibre availability.
- Output mapping routes both labels to the native writer; Calibre AZW3 remains an optional separate choice.
- CLI `--analyze` now recognizes AZW3/AZW8 and uses the native KF8 importer.
- Added desktop output mapping tests.

## Stage 4.70 — native basic KF8/AZW3 export (completed)
- Added a standalone KF8 writer that packages XHTML into FDST/SKEL/FRAG/INDX/CNCX records, emits EXTH metadata and NCX navigation, and writes recognized image resources.
- Native conversion now accepts AZW3/AZW8 as destination formats and validates the produced file by re-importing it.
- Added a round-trip regression covering metadata, chapter navigation, image resource and cover.
- Output is a basic standalone KF8 package; advanced Kindle typography, fonts, DRM, KFX and combo-file features are not included.

## Stage 4.70 — enforce declared MOBI/KF8 decoded text length (completed)
- Native MOBI6 and KF8 import now require the decoded text stream to match the PalmDOC header's declared byte length exactly.
- Truncated or malformed record sequences that previously could be silently accepted now raise a format-specific import error.
- Added regression tests for truncated MOBI6 and KF8 text records.
- README status updated to reflect navigation/cover/resource improvements through Stage 4.69 and the current integrity work.

## Stage 4.69 — preserve KF8 navigation labels in EPUB output (completed)
- Parses the KF8 NCX INDX record and CNCX label pool, maps fragment IDs to reconstructed section bodies, and inserts stable target anchors.
- EPUB export now uses imported native KF8 navigation entries when available, preserving chapter labels rather than relying only on heading text.
- Added a synthetic NCX/CNCX fixture and an EPUB navigation output regression test.

## Stage 4.68 — resolve KF8 embeds, auxiliary flows, and cover (completed)
- KF8 import now maps recognized 1-based `kindle:embed` references, extracts auxiliary FDST flows, and resolves `kindle:flow` links using the MIME query.
- EXTH 201 cover offsets are mapped to recognized image records and populate the document cover.
- Added an end-to-end KF8 fixture containing an embedded PNG reference.

## Stage 4.67 — correct PalmDOC header field offsets (completed)
- Corrected MOBI and KF8 PalmDOC header parsing to use the format's actual field offsets: compression @0, text length @4, text record count @8, record size @10, encryption @12.
- Updated all synthetic MOBI/KF8 fixtures to write spec-layout headers rather than matching the prior parser's incorrect packed layout.
- This fixes real-file text length and DRM detection behavior; the encrypted KF8 regression now exercises the correct field.

## Stage 4.66 — initial native standalone KF8/AZW3 XHTML reconstruction (completed)
- Added bounded PalmDB, FDST, INDX/TAGX/CNCX and skeleton/fragment parsing for standalone KF8/AZW3.
- Reconstructs primary XHTML sections from skeleton and fragment records; maps recognized image resources and Kindle embed references.
- Added .azw3 and .azw8 native source routing and version-8 dispatch from .mobi.
- Synthetic end-to-end fixtures verify fragment insertion, MOBI version-8 dispatch and extension routing.
- This is an initial native KF8 reader, not complete Kindle support: combo-file edge cases, full navigation/resource/font fidelity, KFX and DRM remain outside scope.

## Stage 4.65 — document current native Kindle/MOBI scope (completed)
- Updated README project status to reflect the completed HUFF/CDIC and EXTH stages rather than the older PDF milestone.
- Explicitly documented supported MOBI6 compression types and remaining KF8/AZW3, KFX, DRM, and resource/font limitations.
- No format is marked fully supported before its native implementation and regression coverage are complete.

## Stage 4.64 — complete common MOBI EXTH metadata mapping (completed)
- Native MOBI import now reads EXTH ISBN/identifier (104), publishing date (106), ASIN (113), updated title (503), and language (524).
- Updated title metadata takes precedence over the PalmDB full-title string.
- Added an end-to-end EXTH metadata regression fixture.

## Stage 4.63 — validate complete HUFF/CDIC dictionary boundaries (completed)
- HUFF/CDIC import now verifies that its record indices fit within the declared MOBI header.
- CDIC records must agree on phrase count, provide the full declared dictionary, and keep phrase data outside the offset table.
- Added malformed dictionary regression tests.

## Stage 4.62 — native HUFF/CDIC text decompression (completed)
- Added a clean-room HUFF/CDIC decoder for compression type 17480, with bounded dictionary size, phrase length, recursive phrase depth, and output length.
- MOBI6 import now reads HUFF/CDIC records and decodes text records incrementally using the declared text-length budget.
- Added synthetic canonical-code tests and an end-to-end PalmDB/MOBI fixture.
- This adds HUFF/CDIC text support for the existing MOBI6 path; it does not reconstruct KF8/AZW3 skeleton/fragment content or support KFX/DRM.

## Stage 4.61 — bounded FB2 XML and binary import (completed)
- FB2 import rejects source files larger than 256 MiB before XML parsing.
- Embedded base64 resources are limited to 128 MiB decoded, and malformed base64 is rejected instead of silently accepted.
- Added sparse-file and malformed-resource regression tests.

## Stage 4.60 — cap native MOBI input size (completed)
- Added a 512 MiB file-size limit checked with filesystem metadata before reading the MOBI into memory.
- Oversized files are rejected with a clear importer error; the regression test uses a sparse file to avoid allocating the full test payload.
- This input cap complements the 256 MiB declared text and bounded PalmDOC expansion limits.

## Stage 4.59 — complete PalmDOC expansion-bound coverage (completed)
- Closed a second-order edge in the Stage 4.58 decompression guard: single-byte control tokens (zero and the space-pair range) now also check the output ceiling.
- Added parameterized regression tests for both token classes.
- The full Python 3.14 test job and all packaging/smoke jobs passed on the preceding Stage 4.58 commit; this follow-up is covered by the next CI run.

## Stage 4.58 — bounded MOBI6/PalmDOC decompression (completed)
- PalmDOC decoding now accepts an output ceiling and checks it after literal, ordinary-byte and back-reference expansion.
- MOBI6 import decodes text records incrementally, capped by the declared text length, instead of joining attacker-controlled records before truncation.
- Added regression tests for direct decoder expansion limits and a malformed MOBI whose compressed stream exceeds its declared output length.
- This is a memory-safety hardening for the supported MOBI6/PalmDOC path; it does not add KF8/AZW3 or KFX support.

# Stage 4.57 — preserve semantic table cell content in Markdown export

## Findings

The Markdown exporter could still reinterpret malformed HTML table headers as GFM headers, and it flattened block-level or multiline cell content into inline text. GFM pipe tables cannot represent these structures without changing their meaning.

## Fix

- A `thead` row is eligible for GFM output only when it contains at least one cell and every header cell is a `th`.
- Cells containing block-level descendants (paragraphs, lists, preformatted blocks, nested tables, etc.) fall back to raw HTML.
- Cells whose rendered inline content contains line breaks fall back to raw HTML.
- Raw HTML serialization preserves the source table structure and escaped text/attributes.

## Regression coverage

Added tests for a `thead` containing `td` cells and for a table with a paragraph in a header cell plus multiline data-cell text.

## Boundary

This prevents these specific lossy GFM conversions; it does not claim complete semantic equivalence for all HTML table constructs across every output format.
\n## Stage 4.56 — preserve non-GFM table structure in Markdown export (completed)
- Markdown pipe-table output is now limited to tables with exactly one explicit header row (a single `thead` row or a first row of `th` cells) and no unsupported table/group/row/cell attributes.
- Tables without a header row or with layout attributes such as `rowspan`, `colspan`, `scope`, IDs/classes on structural elements, or multiple header rows are emitted as escaped raw HTML instead of being flattened or having a data row promoted to a header.
- Added regression coverage for a headerless table with a class and merged cell.
- This closes the audited table-structure edge; full cross-format semantic fidelity remains in progress.

## Stage 4.55 — Markdown superscript/subscript semantic preservation (completed)
- Fixed native Markdown export for semantic `sup` and `sub` nodes: because CommonMark has no dedicated syntax, the exporter now retains them as escaped raw HTML instead of flattening them to plain text. Parser-generated superscript wrappers around footnote references retain native `[^label]` syntax.
- Added a regression test for superscript/subscript markup, including a class attribute, through Markdown import → export → import → export.
- This closes only the audited superscript/subscript edge; the broader Stage 4.52 cross-format semantic-fidelity audit remains open.

# Roadmap

## Stage 4.53 — cross-platform packaging and release automation (completed)
- Added distribution audit for wheel and source archive assets and console entry points; fixed the audit after CI exposed a variable-shadowing defect.
- CI builds wheel and sdist, installs the wheel in an isolated virtual environment, and validates the packaged static web UI/API and CLI.
- Added PyInstaller standalone desktop builds for Windows, Linux and macOS, with a noninteractive executable smoke test on each platform.
- Added tag-driven release automation that checks the tag against the project version, rebuilds platform bundles, and publishes desktop archives, source archive and SHA-256 checksums.
- Updated GitHub Actions to Node 24-compatible action releases.
- Expanded core tests to Python 3.10, 3.11, 3.12 and 3.13; all four environments passed **315 tests, 2 skipped**.
- Added a release-source archive smoke job that creates the exact Git archive root and validates required files, project version, paths, symlinks, size limits and ZIP integrity before release publication.
- Full CI on commit `a6cc2f82d79b831ff90573116ccd5ca4b59d30a4` (run `46329482138`): browser integration, web and desktop smoke, wheel/sdist packaging, source archive audit, Windows/Linux/macOS standalone builds, Markdown conformance and source checkpoint all passed.
- EPUB 3 landmarks/page-list and EPUB 2 NCX page-list/guide semantics are preserved; targets resolve to regenerated spine documents or retained non-spine XHTML resources.
- Development version: `0.4.44`; release tag has not yet been created.


## Stage 4.44 — CommonMark/GFM conformance closure (completed)
- Resolved the remaining emphasis delimiter behavior against the pinned cmark-gfm fixtures.
- Corrected GFM tagfilter behavior for ordinary HTML blocks while preserving opaque CommonMark HTML block types 1–5.
- Routed GFM footnote extension fixtures through the converter's semantic footnote adapter and fixed blank-line continuation parsing.
- Latest pinned upstream report: CommonMark 652/652, GFM core 670/670, GFM extensions 29/29 scanned; 1351/1351 scanned examples passed, with one upstream crash-only sentinel skipped (1352 total).
- Python tests, Markdown conformance, and browser integration jobs passed on the Stage 4.44 head.

## Stage 4.45 — Markdown link and heading-anchor semantics (completed)
- Added cross-format regression coverage for Markdown fragment links targeting explicit heading IDs through EPUB and FB2 export/import.
- Verified heading ID/class/data attributes and link fragment remain associated after round-trip.
- Verified external link destinations with percent-encoding/query parameters and quoted title attributes survive EPUB and FB2.
- Python tests, Markdown conformance and browser integration passed on the Stage 4.45 commit.

## Stage 4.46 — safe HTML and nested block semantics (completed)
- Added cross-format regression coverage for safe raw inline HTML and its `data-label` attribute through Markdown ↔ EPUB/FB2.
- Verified a blockquote with nested unordered and ordered lists retains hierarchy and text through EPUB and FB2 round trips.
- Existing security boundary tests continue to verify that active subtrees and unsafe attributes/schemes are removed from native output.
- Python tests, Markdown conformance and browser integration passed on commit `03b45c7ba2d3c581e41e82766f936b980a96c8f0`.

## Stage 4.47 — TXT BOM cross-format round-trip (completed)
- Added UTF-8, UTF-16 and UTF-32 BOM coverage, including explicit little-/big-endian byte sequences.
- Verified mixed-script Unicode text survives TXT → FB2 → EPUB with exact paragraph text.
- GitHub Actions Python tests, Markdown conformance and browser integration passed on commit `28b23add517f475a76c7df4c62ba527cec718a75`.

## Stage 4.48 — legacy TXT encoding diagnostics (completed)
- Added a Windows-1252 ambiguity fixture showing why automatic legacy fallback is not definitive charset detection.
- Verified explicit `cp1252` selection decodes the same text correctly.
- Verified low-confidence fallback diagnostics count control characters; existing CP1251 fallback coverage remains.
- Python tests, Markdown conformance and browser integration passed on commit `1b53858e58d7cbbdc3ca6eadafdf2b25a61c9c5a`.

## Stage 4.49 — TXT wrapped-paragraph normalization (completed)
- Normalized CRLF/CR before paragraph parsing and treated whitespace-only blank lines as paragraph separators.
- Fixed wrapped paragraph joins to use one space rather than retaining trailing/leading wrap whitespace.
- Added a mixed-newline regression fixture; Python tests, Markdown conformance and browser integration passed on commit `5de4b46587c9cd481ea23a97fa32f853f45b26ac`.

## Stage 4.50 — TXT line and paragraph mode cross-format audit (completed)
- Added native TXT → FB2 → EPUB tests for both `line_mode="lines"` and `line_mode="paragraphs"`, including mixed CRLF/CR and whitespace-only separators.
- Verified paragraph sequence through EPUB/FB2 and TXT export/re-import; accounted for the existing behavior that TXT export includes the ebook's actual metadata title.
- Python tests, Markdown conformance and browser integration passed on commit `cad4db77e912d1c8d7532bbed5e951d96fafe866`.

## Stage 4.51 — FB2 poetry and empty-line semantics through EPUB (completed)
- Added FB2 → EPUB → FB2 regression coverage for `title`, `subtitle`, `poem`, `stanza`, `v`, `text-author`, `date` and `empty-line`.
- Verified structural counts, verse text order and text following the empty-line node.
- Python tests, Markdown conformance and browser integration passed on commit `ca78836623e76836b2ae3e750c031bc414e88ccc`.

## Stage 4.52 — remaining native text semantic fidelity audit (in progress)
- Continue checking Markdown/EPUB/FB2 semantic edges not covered by parser conformance.
- Distinguish unsupported constructs from supported syntax that becomes lossy in a target format.
- Found and fixed a concrete FB2 loss: the exporter dropped XML mixed-content text stored in the `tail` immediately after `<empty-line/>`.
- Added an FB2 → FB2 regression fixture asserting exact tail text and surrounding text order.
- Found and fixed a second concrete FB2 semantic issue: FB2 requires XLink-qualified `href` on links and images. The exporter now writes the namespace, while the importer normalizes it to format-neutral `href` in the internal model.
- Added a regression test for external links and embedded image references across FB2 → EPUB → FB2, asserting the output XML uses XLink and preserves targets.
- Found and fixed another semantic loss in EPUB export: meaningful text stored directly in the XHTML `<body>` was emitted after its child elements, reversing mixed-content order. The exporter now writes that text before child nodes.
- Added a regression test for direct body text preceding a paragraph.
- Completed a focused EPUB package/navigation/link audit: retain EPUB3 nav and EPUB2 NCX labels/hierarchy, package identifiers and compatible metadata, spine/resource properties and fallback relationships; remap encoded/cross-spine links and preserve non-spine XHTML resources. Unsafe or ambiguous ZIP/manifest paths are rejected, and malformed `mimetype` placement/value is diagnosed.
- Extended native FB2 metadata mapping for generated documents: subjects/keywords, annotation, date, publisher, ISBN, primary document ID and identifier ordering now have round-trip coverage.
- Added bundled FictionBook 2.1 XSD validation for generated metadata-rich/minimal FB2, TXT → FB2 and EPUB → FB2 routes, plus root stylesheet output. This surfaced and corrected the schema-invalid `other` genre fallback; the exporter now emits the allowed `unrecognised` genre sentinel.
- FB2 body paragraph output is grouped into schema-required sections; nested lists, task states, ordered-list starts, tables, horizontal rules, blockquotes, footnotes and common XHTML blocks use schema-valid structures and restore supported model semantics on import.
- FB2 note/reference IDs, backlink/noteref semantics and ordinary link titles survive schema-valid export/import.
- EPUB active content, event handlers, unsafe URL schemes, script resources, SVG and CSS are sanitized during import.
- Headless CLI installation no longer pulls Qt; the PySide6 desktop interface is an explicit `desktop` extra and has a dedicated offscreen launch smoke test in CI.
- Detailed checkpoint: [Stage 4.52 EPUB and FB2 audit](STAGE_4_52.md).
- Full CI on commit `245a4934b96e05310814b174a84a6180ebb4c170`: **312 Python tests passed, 2 skipped**; browser integration, Markdown conformance/report audit, web API, desktop UI, wheel/sdist package smoke, Windows/Linux/macOS standalone bundle builds and source checkpoint all passed.
- Continue the broader audit; this checkpoint does not close Stage 4.52.

## Stage 1 — Foundation (completed)
- Repository layout and packaging.
- Cross-platform desktop shell.
- Optional Calibre subprocess wrapper.
- GitHub Pages frontend scaffold.

## Stage 1.1 — Conversion safety (completed)
- Same-format copy safety.
- Removed misuse of `--pretty-print` as semantic cleanup.
- Initial format-preservation policy.

## Stage 2 — Internal book model + native FB2 (completed in this release)
- Format-neutral `BookDocument`, `BookMetadata`, `ContentNode` and resources.
- Native FB2 XML importer/exporter.
- Preserve FB2 metadata tree, body/section hierarchy, inline nodes and binary resources.
- Conservative cleanup that does not merge or demote structural elements.
- Native FB2 round-trip validation and regression tests.
- Calibre moved to optional compatibility backend.

## Stage 2.1 — Native EPUB container support (completed in this release)
- EPUB ZIP/container reader with bounded uncompressed-size checks and path traversal rejection.
- Parse `META-INF/container.xml`, OPF metadata/manifest/spine and XHTML; regenerate navigation from semantic headings.
- Import spine XHTML and retain stylesheets/images/fonts as resources.
- Native EPUB 2/3 package generation, including `mimetype`, OPF, XHTML, CSS, EPUB 3 nav or EPUB 2 NCX.
- Generate TOC entries from FB2 title semantics and XHTML headings.
- Preserve FB2 title/subtitle/empty-line semantics using round-trip markers.
- Native FB2 → EPUB 2/3 → FB2 integration tests, including image binary resources.
- Calibre remains optional; it is not used by native FB2/EPUB paths.

## Stage 3 — Cleanup and repair (next)
- Safe XHTML normalization.
- CSS pruning with reference analysis.
- Chapter/title detection with preview and user override.
- TOC rebuilding and link validation.

## Stage 4 — Native text formats (in progress)

- Stage 4.3: Markdown exporter preserves nested ordered/unordered list hierarchy, ordered-list start values, and quote prefixes for lists inside blockquotes.
- Stage 4.2: preserve fenced-code language identifiers and choose safe longer fences for embedded backticks.
- TXT import now supports BOM-aware UTF-8/UTF-16/UTF-32 detection, explicit encoding selection, and paragraph-vs-line interpretation. Remaining: expose options in desktop/CLI and broaden encoding tests.
- Markdown import uses the markdown-it-py CommonMark parser; tested GFM features include tables (including alignment), task lists, strikethrough, autolink literals, tagfilter and semantic alert blocks. Remaining: exporter edge cases, semantics audit, and explicit unsupported-feature reporting.
- Preserve semantics through the internal book model; do not treat Markdown as plain text with regex substitutions.
- Format-specific round-trip and edge-case tests. Stage 4.1 adds table-alignment round-trip coverage.
- Complete in meaningful milestones rather than many micro-stages.

## Stage 5 — Other adapters
- KEPUB and AZW3 compatibility investigation and adapter implementation.
- Investigate AZW8/KFX compatibility, tooling constraints and licensing.

## Stage 6 — PDF
- Text extraction and reading-order heuristics.
- OCR as optional capability for scanned documents.
- PDF-to-reflowable conversion warnings and preview.

## Stage 7 — Desktop release
- Windows, Linux and macOS packaging through CI.
- Runtime dependency strategy and license review.

## Stage 8 — Browser conversion
- Web Workers and local-file processing.
- Implement only formats supported by browser-compatible libraries/WASM.
- No book upload to a server by default.

## Stage 3 — Native cleanup and book repair

### Stage 3.0 implemented
- Structural element inventory before/after safe cleanup.
- Detection of unresolved FB2 image/resource targets.
- CLI analysis without output conversion: `einkxt-book-converter --analyze input.fb2 --report audit.json`.
- Cleanup change/warning report.

### Remaining in Stage 3
- CSS selector/reference analysis and pruning.
- Resource-link repair with preview and confidence levels.
- Chapter/title detection and nested TOC model.
- Footnote/backlink validation.
- Interactive cleanup preview and apply/undo.

## Stage 3.2 — Nested navigation
- EPUB3 navigation is generated as nested XHTML ordered lists from FB2 section depth.
- EPUB2 NCX navPoints are nested to reflect the same hierarchy.
- Heading levels are bounded to avoid malformed/deep navigation structures.
- Regression test covers Part → Chapter → Scene plus a sibling section.

## Stage 3.6 — MOBI safety and flexible conversion controls
- Validate Palm record offsets against the database header and record table.
- Validate text record count and declared text size before decompression.
- Treat the MOBI no-image sentinel correctly.
- Shared `ConversionOptions` schema for desktop, browser settings and future CLI presets.
- Desktop controls for image optimization, device profile, maximum dimension, grayscale and JPEG quality; settings persist via QSettings.
- Browser settings panel in Russian/English with system language default and manual override; settings persist locally.
- Image optimization settings are passed into native conversion. Browser conversion itself remains explicitly marked as not yet implemented.

## Stage 3.22 — Heading-based EPUB chapter splitting
- Read-only preview API for existing heading boundaries and estimated text size.
- Apply split plan without modifying the source document model.
- Native EPUB output can create separate spine documents when the split option is enabled.
- Desktop has split toggle, target size and preview dialog.
- Remaining: recursive split points inside a single large section, undo/apply preview UI, and functional browser-side conversion/preview.

## Stage 3.23 — Cross-chapter links
- Build a target ID index for generated EPUB spine documents.
- Rewrite fragment-only links to relative XHTML chapter links when chapter splitting moves the target into another content document.
- Keep same-document links local and preserve resource fragment resolution precedence.
- Validate split EPUB cross-chapter links in unit and FB2 integration tests.

## Stage 3.32 — EPUB navigation audit (implemented)
- Read-only validation of EPUB 3 nav XHTML and EPUB 2 NCX targets, fragments, and spine membership.
- Findings integrated into the browser audit report; no automatic navigation mutation.
- See `docs/EPUB_NAVIGATION_AUDIT.md`. Stage 3 browser audit/repair milestone closed for this iteration.

## Stage 4 — Native text formats (active)

### Stage 4.4 — TXT configuration surfaces (implemented)
- Shared options for TXT/Markdown encoding and TXT line interpretation.
- CLI: `--txt-encoding` and `--txt-line-mode`.
- Desktop controls with saved preferences and Russian/English labels.
- Native TXT/Markdown conversion consumes the configured encoding; TXT consumes the selected line mode.

### Remaining global Stage 4 work
- Upstream CommonMark 0.31.2 and GFM 0.29-gfm.13 conformance is complete for the pinned CI fixtures: 1351/1351 scanned passed; one upstream crash-only sentinel is skipped and reported.
- Continue the semantic Markdown import/export audit; parser HTML conformance does not guarantee EPUB/FB2 round-trip fidelity.
- Add comprehensive TXT decoding and round-trip fixtures, and document the deterministic encoding fallback (not probabilistic charset detection).
- Clearly separate unsupported constructs from lossy conversions in diagnostics and documentation.


### Stage 4.5 — Markdown raw HTML preservation (implemented)
- Markdown export retains unknown inline HTML tags and attributes rather than dropping the tags.
- Raw HTML block elements such as `details` and `summary` are preserved through Markdown import/export; attributes are escaped safely on serialization.
- Regression fixtures cover custom inline elements and block HTML round-trip.
- Remaining Stage 4 work: complete explicit CommonMark/GFM conformance matrix, resolve known lossy cases in links/footnotes/raw HTML and add TXT diagnostics/fixtures.

### Stage 4.7 — Markdown link escaping (implemented)
- Hardened Markdown link destination serialization for spaces, angle brackets, backslashes, and control characters.
- Escaped link-title quotes/backslashes and normalized line breaks.
- Added round-trip regression fixture; pinned CommonMark/GFM conformance is complete (Stage 4.94), while broader TXT decoding and cross-format semantic validation remain release-readiness work.


### Stage 4.8 — Markdown reference links (implemented)
- Reference definitions and full/collapsed/shortcut references are resolved by the CommonMark parser into native link nodes.
- Export intentionally normalizes reference links to inline links; it preserves visible text, URL, and title rather than original reference-label syntax.
- Added semantic round-trip tests with repeated labels, case-insensitive matching, titles, and encoded spaces.
- Remaining: continue explicit CommonMark/GFM conformance fixtures and TXT encoding/diagnostic coverage.

### Stage 4.9 — GFM autolink literal boundaries (implemented)
- Case-insensitive recognition for URL schemes, `www.` literals, and email literals.
- Regression checks for punctuation, balanced parentheses, existing Markdown links, and inline code.
- This is a focused edge-case suite. The pinned upstream CommonMark 0.31.2 and GFM 0.29-gfm.13 fixture suites were completed and audited in Stage 4.94 (1,351 passed, zero failed, one crash-only sentinel skipped); broader converter semantic fidelity remains a separate task.

### Stage 4.10 — text encoding diagnostics
- [x] Add an inspectable encoding decision with method and confidence label.
- [x] Warn that legacy-codepage selection is heuristic rather than certain.
- [x] Extend `--analyze` to TXT/Markdown with encoding and paragraph statistics.
- [x] Complete and audit the pinned upstream CommonMark 0.31.2 and GFM 0.29-gfm.13 fixture run (Stage 4.94: 1,351 passed, zero failed, one crash-only sentinel skipped). This fixture result does not establish lossless converter round trips.


### Stage 4.11 — Markdown semantic fixture audit (implemented)
- Added focused regression fixtures for major CommonMark core and enabled GFM constructs.
- Added an explicit feature/preservation matrix in `docs/MARKDOWN_CONFORMANCE.md`.
- Pinned upstream CommonMark/GFM fixture execution and report audit completed in Stage 4.94; broader converter semantic coverage remains separate.


### Stage 4.12 — upstream conformance infrastructure

- Shared parser factory and upstream JSON fixture runner added.
- CI fetches pinned CommonMark 0.31.2 and GFM 0.29-gfm.13 fixtures and runs them.
- Pinned upstream CommonMark/GFM fixtures were run and audited in Stage 4.94; broader compatibility is not inferred from parser conformance alone.


### Stage 4.13 — upstream conformance report reliability (implemented)
- Runner now scans all test examples while limiting stored failure detail separately.
- JSON report records total/scanned/passed/failed counts, per-suite sections, and whether detailed failures were capped.
- CI uploads the report on success or failure for inspection.
- The pinned upstream result was retrieved and audited in Stage 4.94: 1,351 passed, zero failed, one crash-only sentinel skipped.


### Stage 4.15 — TXT decoder selection consistency (implemented)
- Refactored automatic encoding selection into one shared routine used by both import and diagnostics, preventing the reported encoding from diverging from the decoder actually used.
- Added tests for UTF-8/UTF-16/UTF-32 BOM variants, empty input, and legacy fallback metadata.
- The pinned upstream CommonMark/GFM report was retrieved and audited in Stage 4.94 with zero fixture failures; broader TXT fixtures and converter semantic round-trip audit remain open.


### Stage 4.18 — FB2 chapter titles in Markdown export

- Markdown export maps FB2 structural `<title>` blocks to level-two Markdown headings rather than serializing them as raw XML/HTML.
- Inline formatting within chapter titles is retained.
- Regression tests cover direct model export and Markdown → FB2 → Markdown conversion.

### Stage 4.19 — Markdown image alt/title fidelity (implemented)
- Markdown image export now escapes alt text, encodes unsafe destination characters, and retains optional titles.
- Markdown import now includes escaped punctuation and inline-code text when constructing image `alt` attributes; the previous markdown-it-py default omitted `text_special` tokens.
- Added Markdown round-trip and native Markdown → EPUB/FB2 conversion tests for image alt/title.
- Upstream fixtures were run and audited in Stage 4.94; Stage 4 remains in progress for broader semantic and round-trip review.


## Stage 4.20 — local Markdown image resources

- [x] Resolve and embed relative local Markdown images.
- [x] Package resource bytes and rewrite image src during EPUB export.
- [x] Preserve SVG fragment identifiers.
- [x] Report missing assets without aborting import.
- [x] Keep remote/data/absolute references untouched.
- [x] Regression tests for local, remote, missing, and fragment-bearing images.


## Stage 4.21 — Markdown local-resource boundary (implemented)

- [x] Resolve local image paths and ensure the resolved target remains beneath the Markdown source directory.
- [x] Reject parent traversal and symlink escapes with a diagnostic; do not embed the outside file.
- [x] Preserve the source reference so the user can correct it manually.
- [x] Add regression tests for traversal and symlink escape.

## Stage 4.22 — Markdown image resource export (implemented)

- [x] Copy referenced embedded image resources beside the Markdown output.
- [x] Rewrite image `src` values to relative resource-folder paths.
- [x] Preserve external and unresolved image references.
- [x] Avoid overwriting pre-existing resource files; handle filename collisions.
- [x] Add regression coverage for resource copy/rewrite and collision behavior.


## Stage 4.23 — Repeatable Markdown resource export (implemented)

- [x] Keep export-only `src` rewriting out of the caller's `BookDocument`.
- [x] Make repeated exports to different paths independent.
- [x] Retain local image query and fragment suffixes.
- [x] Add regression coverage for model immutability and repeated export.

## Stage 4.24 — Markdown linked-resource export (implemented)

- [x] Copy linked embedded downloadable resources (for example PDF attachments) during Markdown export.
- [x] Rewrite local resource hrefs and preserve query/fragment suffixes.
- [x] Preserve external, unresolved, fragment-only, and internal XHTML document links.
- [x] Keep the source BookDocument unchanged and add regression coverage.

Next: chapter-aware Markdown export that maps EPUB internal document links and fragment targets to consolidated Markdown heading anchors or a multi-file Markdown structure. This requires stable source-document and ID mapping; current export intentionally leaves internal XHTML links unchanged.


## Stage 4.25 — EPUB internal navigation in Markdown (implemented)

- [x] Map EPUB spine documents to generated anchors in consolidated Markdown.
- [x] Preserve source IDs and named anchors with per-chapter namespaces.
- [x] Rewrite same-document and cross-chapter fragment links.
- [x] Preserve external, unmatched, and unresolved links.
- [x] Keep source model immutable and add navigation regression tests.

Next native-text milestone: complete the resource/link round-trip audit across Markdown ↔ EPUB/FB2, add fixture coverage for title/anchor semantics and edge cases, and run the upstream CommonMark/GFM suite in a network-enabled environment before declaring full conformance.

## Stage 4.26 — Markdown ↔ EPUB/FB2 resource round-trip audit (implemented)

- [x] Embed safe local Markdown downloadable links, not only images.
- [x] Preserve link query/fragment suffixes and source model immutability.
- [x] Normalize EPUB manifest-resource hyperlinks on import and resolve them on export.
- [x] Avoid changing chapter-relative XHTML spine links needed by consolidated Markdown navigation.
- [x] Export FB2 embedded binary images into Markdown resource folders.
- [x] Test Markdown ↔ EPUB and FB2 image-resource round trips.
- [x] Reject linked-resource parent traversal and symlink escapes.

Remaining Stage 4 exit criteria: complete the broader TXT/Markdown semantic regression review. The pinned upstream CommonMark/GFM fixture gate was completed and audited in Stage 4.94; its exact revisions and results are documented there.


## Stage 4.27 — Markdown extension diagnostics (implemented)

- [x] Warn when math notation, wiki links, or MDX/custom components occur in source Markdown; native footnotes, GFM alerts, and common ATX heading attributes are modeled separately (Stage 4.32).
- [x] Mask fenced code, indented code, and inline code before scanning to reduce false positives.
- [x] Report occurrence counts and make the conversion-loss risk explicit.
- [x] Keep supported GFM features free of unsupported-extension warnings.
- [x] Add regression tests for detections, code examples, supported syntax, and counts.

Stage 4 remains open for broader converter semantic regression review. The pinned upstream CommonMark/GFM fixture report was audited in Stage 4.94 with zero failures; extension diagnostics remain advisory outside the tested fixture scope.

Next large milestone: finish the native text-format audit by running the upstream suites, triaging real parser deviations, and expanding TXT/Markdown/EPUB/FB2 semantic round-trip tests based on those findings.

### Stage 4.28 — native GFM alert blocks (implemented)
- Alert types NOTE, TIP, IMPORTANT, WARNING and CAUTION are represented semantically in the book model.
- Markdown export preserves alert type; EPUB export adds alert classes and stylesheet styling; FB2 preserves the marker in blockquote text.
- GFM alert blocks are no longer reported as unsupported extensions.
- The pinned upstream CommonMark/GFM suite was completed and audited in Stage 4.94; this feature's focused round-trip tests are narrower than the broader semantic-fidelity audit.


### Stage 4.29 — native GitHub-style Markdown footnotes (implemented)
- [x] Parse `[^label]` references and definition blocks with indented continuation.
- [x] Normalize labels case-insensitively and generate stable note/reference IDs.
- [x] Preserve semantic noteref, footnote, and backlink relationships in BookDocument.
- [x] Reconstruct footnote syntax on Markdown export.
- [x] Validate Markdown ↔ EPUB/FB2 round-trips and footnote backlink audit.
- [x] Exclude code examples and report undefined/duplicate definitions.

Remaining: complete nested-container footnote grammar and broader semantic round-trip review. The upstream GFM/CommonMark fixture gate was completed in Stage 4.94.


### Stage 4.30 — nested Markdown footnote dependencies (implemented)
- [x] Resolve note references inside footnote definitions, including transitive dependencies.
- [x] Include only definitions reachable from document references.
- [x] Handle cyclic note dependencies without recursive expansion.
- [x] Preserve unique noteref IDs and backlinks through Markdown round-trip.

### Stage 4.31 — Markdown footnotes in blockquote/list containers (implemented)
- [x] Recognize footnote definitions with blockquote prefixes and list-item markers.
- [x] Strip matching container prefixes from indented note continuation lines.
- [x] Keep blockquote fenced-code examples opaque.
- [x] Add focused extraction and round-trip regression tests.
- [x] Extend definitions through arbitrarily nested blockquote, list and mixed container paths; preserve CommonMark continuation indentation and sibling-list boundaries, scope fenced-code state to its container, and resolve reachable nested-note dependencies without recursion (Stage 4.246; focused Markdown/EPUB/FB2 round-trip tests).

Stage 4 remains open for broader semantic regression review; pinned upstream fixture execution was completed in Stage 4.94.


## Stage 4.32 — ATX heading attributes (implemented)

- [x] Parse `{#id .class key="value"}` on ATX headings into semantic attributes.
- [x] Preserve heading attributes and ID-target links through Markdown and EPUB round trips.
- [x] Preserve heading attributes through FB2 structural `<title>` and restore them on Markdown export.
- [x] Reject unsafe event-handler and `style` attributes; leave malformed lists literal.
- [x] Add regression coverage for mixed heading sequences, quoted values, code exclusion, and EPUB/FB2 conversion.

Stage 4 remains open for broader semantic regression review; the pinned upstream CommonMark/GFM suites passed in Stage 4.94.

## Stage 4.33 — robust Markdown heading attribute association (implemented)

- [x] Bind explicit attributes to their source heading using unique markers rather than positional heading order.
- [x] Support annotated ATX headings inside blockquotes and indented list continuations.
- [x] Keep blockquote fenced-code heading examples literal.
- [x] Strip internal markers and report an association diagnostic if a parser edge case is encountered.
- [x] Add semantic regression tests for mismatched heading order, repeated labels, containers, and code fences.

Pinned CommonMark 0.31.2 and GFM 0.29-gfm fixture execution and report audit completed in Stage 4.94; broader semantic round-trip coverage remains open.


## Stage 4.34 — container-aware extension diagnostics (implemented)
- [x] Mask code blocks using CommonMark parser source maps, including blockquote/list containers.
- [x] Mask multiline inline code spans with exact delimiter-run matching.
- [x] Preserve source offsets and line breaks while masking.
- [x] Add nested-code and post-code real-extension regression tests.

Pinned upstream CommonMark/GFM conformance completed and audited in Stage 4.94; broader semantic regression review remains open.


## Stage 4.35 — Markdown HTML active-content filtering (implemented)

- [x] Remove event-handler attributes and active HTML attributes from Markdown-derived nodes.
- [x] Reject unsafe URL schemes and unsafe inline CSS; preserve safe links and raster data images.
- [x] Prevent nested-scheme normalization from producing active suffix links.
- [x] Add security regression tests and an EPUB serialization check.

The pinned upstream CommonMark/GFM fixtures passed in Stage 4.94. This sanitizer remains scoped to Markdown import and is not a general-purpose browser HTML sanitizer.


## Stage 4.36 — Markdown active-element subtree filtering (implemented)
- [x] Remove active HTML elements and descendants from Markdown-derived trees.
- [x] Preserve text following removed elements without retaining their contents.
- [x] Report removed element categories.
- [x] Add regression coverage for scripts, frames, objects, embeds, style, and SVG foreignObject.

Stage 4 remains open for broader semantic regression review. The pinned upstream CommonMark 0.31.2 and GFM 0.29-gfm fixture suites were run and audited in Stage 4.94 with zero failures.


## Stage 4.37 — Markdown security regression and export audit (implemented)
- [x] Add an end-to-end hostile Markdown fixture with active subtree and URL payloads.
- [x] Audit generated EPUB XHTML and FB2 XML for active tags, event handlers, unsafe schemes, and payload leakage.
- [x] Confirm safe surrounding text and diagnostics remain.
- [x] Run focused and full Python test suites.

The pinned upstream CommonMark/GFM CI report was retrieved and audited in Stage 4.94 with no fixture failures. Stage 4.37 remains regression coverage, not a browser-grade sanitizer certification.


## Stage 4.38 — pinned Markdown conformance provenance (implemented)
- [x] Record exact upstream Git commit IDs for `commonmark-spec` and `cmark-gfm` in CI conformance reports.
- [x] Extend the runner with repeatable `--source-revision NAME=REV` metadata and validation for malformed/duplicate entries.
- [x] Bump the machine-readable report schema to version 2 and add regression coverage.
- [x] Update CI to collect commit IDs from the exact fixture checkouts used for the run.
- [x] Retrieved and reviewed the pinned upstream CI report in Stage 4.94; recorded exact fixture revisions and audited report totals.

Stage 4.38 improves report reproducibility but does not constitute a CommonMark/GFM conformance run or compatibility claim.


## Stage 4.39 — Markdown conformance report audit (implemented)

- [x] Add report provenance and schema-v2 validation tool.
- [x] Verify full upstream Git commit IDs and CommonMark/GFM fixture fingerprints.
- [x] Reconcile per-suite and top-level pass/fail totals.
- [x] Run CI report audit even when conformance tests fail; upload raw report and audit summary.
- [x] Add valid/invalid report regression tests.
- [x] Retrieved and audited the actual pinned upstream report in Stage 4.94; report audit passed with 1,351 passing, zero failing, and one skipped fixture.


## Stage 4.53 — cross-platform desktop packaging and release automation (completed)

- [x] Make Qt a separate desktop extra so the headless CLI and web server install without PySide6.
- [x] Build standalone PyInstaller applications for Windows, Linux and macOS.
- [x] Launch packaged binaries in noninteractive smoke mode and verify Qt initialization and core UI controls.
- [x] Audit wheel and source-distribution contents, including web assets and console entry points.
- [x] Upgrade GitHub Actions to current Node 24-compatible releases and verify Pages deployment.
- [x] Add tag-driven release automation with package-version validation, platform bundles, source archive and SHA-256 manifest.
- [x] Verify full CI on commit `245a4934b96e05310814b174a84a6180ebb4c170`: 312 Python tests passed, 2 skipped; browser integration, Markdown conformance/report audit, desktop/web smoke tests, wheel/sdist packaging and Windows/Linux/macOS bundle builds passed.


