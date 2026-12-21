Warning: truncated output (original token count: 66047)
Total output lines: 3039

## Stage 4.430 — bound browser PDF text processing

- Enforce the browser's 16-million-character cap over selectable text extracted from PDF pages plus OCR output, preventing text-rich PDFs from bypassing the memory bound in auto mode.
- Package the `searchable-pdf.js` module with the installed static web UI so the PDF-to-PDF route can load.
- Synchronize package version 0.4.430 with Stage 4.430 and Android build 4430.

## Stage 4.429 — restore Desktop PDF OCR settings

- Restore the saved PDF OCR mode and DPI when Desktop starts, and restore custom Tesseract language text instead of resetting controls to their defaults.
- Keep Desktop settings persistence aligned with the conversion options already saved after each conversion.
- Synchronize package version 0.4.328, web stage 4.429 and Android build number 4429.

## Stage 4.428 — honor Android PDF OCR mode for text conversion

- Extract existing selectable PDF text on-device and retain it when OCR mode is off or when auto mode finds at least 24 non-whitespace characters on a page.
- OCR only pages selected by auto/all mode; pass the selected mode through both searchable-PDF and PDF-to-book Android routes.
- Keep the 1,000-page source and OCR bounds, the 10-megapixel render limit and the 16 Mi-character output limit.
- Synchronize package version 0.4.327, web stage 4.428 and Android build number 4428.

## Stage 4.427 — Android OCR mode parity and Metalio profiles

- Make Android searchable PDF follow the selected OCR mode: auto OCRs pages with fewer than 24 non-whitespace selectable characters, all OCRs every page, and off reports that searchable output requires OCR.
- Add Metalio E-Ink 4 (800 × 480) and E-Ink 4 Plus (684 × 1216) to shared device profiles in Python/native Desktop, browser, and Android. The profiles use each panel's long side as the image cap; grayscale stays opt-in.
- Synchronize package version 0.4.326, web stage 4.427, and Android build number 4427.

## Stage 4.426 — offline searchable PDF output on Android

- Add an opt-in Android PDF-to-PDF OCR path that keeps each source page and appends invisible, selectable text at recognized word positions.
- Use the pinned PDFBox Android renderer and Tesseract word bounds; map the OCR boxes through page crop and 0/90/180/270-degree rotation into PDF user coordinates. Include the optional JP2 decoder so embedded JPEG 2000 page art is retained in release builds, and compile Android against API 37 without raising targetSdk.
- Embed a Unicode-capable Android system font in the output so Russian and English text remains searchable across devices.
- Preflight page dimensions before rendering, pass the bounded PDFBox bitmap directly to OCR, and enforce the 128 MiB app-side read limit, a 256 MiB native input/output ceiling, 1,000-page, 10-megapixel-per-page and 16 Mi-character limits.
- Leave existing Android PDF-to-book/document reflow as the default. Synchronize package version 0.4.325, web stage 4.426 and Android build number 4426.

## Stage 4.425 — searchable PDF output in GitHub Pages

- Add an opt-in browser-local PDF-to-PDF OCR path that preserves the source document's page artwork and geometry and adds invisible selectable text at recognized word positions.
- Use PDF.js viewport transforms to map Tesseract word boxes back to source PDF coordinates, including page rotation and crop; fit text to each OCR word box.
- Bundle pinned pdf-lib, fontkit and Noto Sans Latin/Cyrillic assets for static and offline operation. Keep ordinary browser PDF export image-based unless the user enables searchable output for PDF input.
- Enforce the browser's 256 MiB input, 20,000-page, 1,000 OCR-page, 20-megapixel OCR-page and 16 Mi-character limits. Release page, canvas, document and worker resources on every path.
- Synchronize package version 0.4.324, web stage 4.425 and Android build number 4425.

## Stage 4.424 — release browser PDF page memory promptly

- Release each PDF.js page's cached text/render resources after it has been converted, including pages that do not need OCR and pages that fail during rendering or recognition.
- Reset the per-page OCR canvas from a `finally` block so a thrown OCR/render error does not leave a high-resolution canvas allocated.
- Keep PDF.js document and Tesseract worker teardown at the document boundary; preserve existing file, page, render-pixel and output-text limits.
- Synchronize package version 0.4.323, web stage 4.424 and Android build number 4424.

## Stage 4.423 — page-accurate searchable PDF overlays

- Map OCR word boxes back through PDFium page coordinates so intrinsic rotation and effective crop are reflected in placement; rotate and width-fit invisible text within each mapped box.
- Offset overlay coordinates for non-zero MediaBox origins and preserve visible page artwork and geometry.
- Close page/bitmap resources, reject in-place source overwrite, and replace output atomically from a temporary sibling file.
- Synchronize package version 0.4.322, web stage 4.423 and Android build number 4423.

## Stage 4.422 — searchable scanned PDF output

- Preserve original PDF pages and geometry while adding invisible selectable OCR text for PDF-to-PDF conversions.
- Add the opt-in control to Desktop and self-hosted native API options; standard PDF export remains reflowed by default.
- Bound source size, OCR pages, per-page render pixels and aggregate recognized text; retain OCR language and DPI settings.
- Synchronize package version 0.4.321, web stage 4.422 and Android build number 4422.

## Stage 4.421 — bound Android OCR memory and model selection

- Serialize on-device OCR operations within the app process and cap page renders at 10 megapixels while retaining the ARGB 8888 format required by Tesseract4Android.
- Restrict offline language selection to the Russian and English models actually bundled in the APK; add Kotlin JVM regression coverage for accepted and rejected values.
- Keep OCR resource limits and configured-server language support unchanged.
- Synchronize package version 0.4.320, web stage 4.421 and Android build number 4421.

## Stage 4.420 — offline Android PDF OCR

- Add on-device Android OCR for PDF pages using Android's PDF renderer and Tesseract4Android 4.9.0. Bundle reproducibly pinned Russian and English language data, with their Apache-2.0 notices, into debug and release APKs.
- Route recognized UTF-8 text through the existing offline conversion pipeline; preserve source-page boundaries with localized page headings.
- Enforce Android's 128 MiB per-file read limit, 1,000 PDF pages, 20 megapixels per rendered page and 16 Mi characters of OCR output; the native OCR bridge also rejects inputs above 256 MiB. Validate DPI and language inputs.
- Keep server-based OCR routing intact for its broader language catalog. Android offline OCR supports Russian and English and reflows recognized text; it does not reproduce scan layout or add a hidden text layer to the source PDF.
- Pin model source revision and Git object identifiers; use the same verified preparation script for local builds, CI and tagged release builds.
- Synchronize package version 0.4.319, web stage 4.420 and Android build number 4420.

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

- Check the FB3 source size before loading it and cap the read at the existing 512 MiB archive limit, including files that grow after the initial size check.
- Keep source-access failures free of raw filesystem paths.
- Synchronize product version 0.4.312, web stage 4.413 and Android build number 4413.

## Stage 4.412 — sanitize self-hosted API error paths

- Replace raw server filesystem errors with a recovery message and redact temporary workspace paths from metadata, image, EPUB, chapter and conversion API errors.
- Preserve application-generated format and validation messages.
- Synchronize product version 0.4.311, web stage 4.412 and Android build number 4412.

## Stage 4.411 — localize malformed FB3 XML errors

- Hide raw XML parser details when an FB3 package contains malformed XML and show a Russian or English recovery message in Android conversion status.
- Synchronize product version 0.4.310, web stage 4.411 and Android build number 4411.

## Stage 4.410 — localize Android EPUB audit warnings

- Replace raw parser and URI exception details in offline EPUB audit warnings with localized recovery messages; keep internal report data useful without showing exception strings in the Android interface.
- Synchronize product version 0.4.309, web stage 4.410 and Android build number 4410.

## Stage 4.409 — clarify Android AZW8 metadata support

- Include AZW8 in the Android metadata editor's supported-output and unsupported-series guidance, matching native MOBI/KF8 export capabilities.
- Add Russian and English widget coverage for localized edits, list fields, series validation and the supported-format copy.
- Product version 0.4.308; web stage 4.409; Android build 4409.

## Stage 4.408 — test cross-format metadata and image references

- Extend native metadata round-trip regression coverage from EPUB to FB2, FB2.zip, FB3, FB3.zip, MOBI, AZW3 and AZW8.
- Use an embedded PNG fixture and verify exported image references still resolve to retained resource bytes after metadata edits; confirm the source EPUB remains unchanged.
- Verify that processed cover previews match native output across optimization scopes; reject unsafe FB2 ZIP paths and test localized Android metadata editing.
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

- Product version: 0.4.303; web stage: 4.404; Android build: 4404.
- Localize failures from metadata reading, chapter analysis, EPUB audit and EPUB repair without exposing exception contents or provider paths.
- Add source-contract checks for both error languages and hidden exception details.

## Stage 4.403 — localize Android image preview failures

- Product version: 0.4.302; web stage: 4.403; Android build: 4403.
- Replace raw preview exceptions with Russian or English recovery text so local paths and server details are not shown in the image sheet.
- Add a widget regression test for both languages and exception-detail suppression.

## Stage 4.402 — localize Android server connection errors

- Product version: 0.4.301; web stage: 4.402; Android build: 4402.
- Replace raw server, network and HTTP exceptions in the Android connection status with localized guidance to check the address, API key and network.
- Add Flutter regression coverage for Russian and English connection messages.

## Stage 4.401 — localize Android output errors

- Product version: 0.4.300; web stage: 4.401; Android build: 4401.
- Replace raw Storage Access Framework, save-picker and open-intent exceptions with localized recovery instructions. Preserve app-generated format and state errors.
- Add source-contract checks that output errors do not reveal platform details.

## Stage 4.400 — handle Android picker failures safely

- Product version: 0.4.299; web stage: 4.400; Android build: 4400.
- Catch file and folder picker errors, show localized recovery guidance, and do not display raw platform exceptions.
- Add source-contract checks for both picker failure paths.

## Stage 4.399 — localize Android file-picker source errors

- Product version: 0.4.298; web stage: 4.399; Android build: 4399.
- Localize failures while Android fingerprints a selected file and replaces raw file-system details with a recovery message. Preserve actionable localized size and source-changed errors.
- Add Russian and English regression coverage for missing and changed path-backed files.

## Stage 4.398 — test localized Android source read errors

- Product version: 0.4.297; web stage: 4.398; Android build: 4398.
- Add Flutter regression coverage for Russian and English messages when a path-backed queued source has disappeared.

## Stage 4.397 — localize Android source file access failures

- Product version: 0.4.296; web stage: 4.397; Android build: 4397.
- When a queued path-backed book disappears or becomes unreadable, show a Russian or English recovery message instead of exposing the platform file-system exception.

## Stage 4.396 — localize Android lazy-read source validation errors

- Product version: 0.4.295; web stage: 4.396; Android build: 4396.
- Report queued file-size and content-identity changes in the selected Android interface language.

## Stage 4.395 — detect Android source changes before lazy conversion reads

- Product version: 0.4.294; web stage: 4.395; Android build: 4395.
- Compare path-backed source sizes and content fingerprints with their queued identity while reading, rejecting files changed after queueing, including same-size replacements.

## Stage 4.394 — localize Android native image preview size-limit errors

- Product version: 0.4.293; web stage: 4.394; Android build: 4394.
- Show a language-appropriate error when either the declared or streamed native API image-preview response exceeds the 32 MiB cap.

## Stage 4.393 — localize Android native image preview errors

- Show Russian or English messages for malformed native API image inventories and previews, matching the selected Android language.
- Localize the missing-source preview error in the Android UI.
- Synchronize product version 0.4.292, web stage 4.393 and Android build number 4393.

## Stage 4.392 — native API image previews on Android

- Use the native API's image inventory and bounded PNG/JPEG preview endpoints for input formats that the offline Android engine cannot inspect.
- Preserve cover-resource identity for server conversion and show unsupported remote image formats without requesting their payloads.
- Synchronize product version 0.4.291, web stage 4.392 and Android build number 4392.

## Stage 4.391 — route supported Android cover edits through the native API

- Detect the API's advertised image capability and send per-book cover overrides on supported native-server conversions.
- Keep Calibre and older APIs without the image capability out of the cover-edit path.
- Synchronize product version 0.4.290, web stage 4.391 and Android build number 4391.

## Stage 4.390 — preserve folder structure in batch conversion

- Keep relative source paths for Android SAF, browser folder imports and Desktop folder imports, separate from each book's leaf filename.
- Recreate nested directories under the selected output folder on Android, Web and Desktop. Scope output-name collision handling to the corresponding directory. Require an output folder for browser and Android folder imports with nested paths; report revoked Android destination access instead of flattening output into per-file dialogs.
- Synchronize product version 0.4.289, web stage 4.390 and Android build number 4390.

## Stage 4.389 — preserve Android folder structure in batch output

- Carry each SAF folder import's relative source path separately from its book filename.
- When batch saving to a selected output folder, create and reuse matching subfolders and keep same-name books independent across different folders. Require a selected output folder for nested-folder imports so the per-file save dialog cannot silently flatten them.
- Synchronize product version 0.4.288, web stage 4.389 and Android build number 4389.

## Stage 4.388 — keep Android analysis warning-free

- Remove redundant interpolation braces reported by `flutter analyze` in the output-save error message.
- Synchronize product version 0.4.287, web stage 4.388 and Android build number 4388.

## Stage 4.387 — disambiguate repeated Android output names

- Assign collision-safe suffixes to repeated output basenames within each conversion run before opening any Android save destination, including when a SAF grant falls back to the file picker.
- Keep compound ebook extensions intact and avoid collisions between generated suffixes and other outputs in the same batch.
- Synchronize product version 0.4.286, web stage 4.387 and Android build number 4387.

## Stage 4.386 — report Android picker-selected output names

- Query the created content document after saving through either the selected output folder or Android save picker, and display the provider’s actual filename in conversion status.
- Fall back to the requested filename when the picker returns a non-content path or the provider cannot report a name.
- Synchronize product version 0.4.285, web stage 4.386 and Android build number 4386.

## Stage 4.385 — show the actual Android batch output filename

- Query the created SAF document name after a successful batch-folder save so completion status reflects provider-generated unique names.
- Fall back to the requested filename if the provider cannot return a display name.
- Synchronize product version 0.4.284, web stage 4.385 and Android build number 4385.

## Stage 4.384 — prevent duplicate outputs from overwriting within one Android batch

- When overwrite-existing is enabled, overwrite a pre-existing destination only for the first output with a given name in the current conversion run; subsequent same-name results get a unique filename.
- Synchronize product version 0.4.283, web stage 4.384 and Android build number 4384.

## Stage 4.383 — show source paths for Android folder imports

- Retain the original folder-relative path as a queue display label while continuing to use the safe flattened filename for conversion output.
- Show distinct nested books with the same flattened name separately in the Android queue, accessibility labels and conversion status.
- Synchronize product version 0.4.282, web stage 4.383 and Android build number 4383.

## Stage 4.382 — retain folder paths in Android queue identities

- Include the original relative SAF path in each folder-import content identity while keeping the flattened display filename used by the conversion queue.
- Prevent distinct nested source paths that flatten to the same visible name from being mistaken for duplicate books; root-level folder imports continue to deduplicate against file selections.
- Synchronize product version 0.4.281, web stage 4.382 and Android build number 4382.

## Stage 4.381 — stream content identities for Android file selections

- Calculate the same filename, size and dual-fingerprint queue identity for path-backed file selections using bounded streaming, without loading book contents into memory.
- Deduplicate individual-file selections against Android SAF folder imports and existing queued books while retaining same-name, same-size books with different bytes.
- Synchronize product version 0.4.280, web stage 4.381 and Android build number 4381.

## Stage 4.380 — content-aware Android folder deduplication

- Compute the same two-fingerprint content identity used by file selections while Android streams SAF folder entries into its bounded cache.
- Deduplicate repeated same-name, same-content books across folder imports and the existing queue without rereading cached payloads in Flutter. Preserve same-name, same-size books when their content differs.
- Remove validated SAF cache copies that were skipped as duplicates or rejected by queue limits, while retaining every path still referenced by the queue.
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
- Preserve excluded resource bytes and show the original instead of a misleading processed preview. Keep exclusions keyed to source resources and store only paths, not image payloads.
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

- Show the empty-queue guidance before any file interaction and retain it after clearing the queue. Center the engine-ready status within the conversion panel.
- Localize the output/settings region label and AZW8 output name in Russian and English.
- Synchronize product version 0.4.269, web stage 4.370 and Android build number 4370.

## Stage 4.369 — workflow-first browser layout

- Reorganize the web workspace into a clear book queue, output/conversion panel and grouped optional settings while retaining the existing navy-and-lime visual identity. Make the primary output action visible beside the queue on desktop and stack the same workflow on mobile.
- Add localized step labels, queue count and an empty state; retain all existing conversion controls and accessible live status.
- Synchronize product version 0.4.268, web stage 4.369 and Android build number 4369.

## Stage 4.368 — per-book metadata edits for MOBI and KF8

- Apply title, authors, language, identifiers, subjects, description, publisher and date edits to native MOBI/AZW/AZW3/AZW8 and browser-local MOBI/AZW/AZW3/AZW8 exports. Desktop, self-hosted Web and Android server-assisted conversion use the native adapters.
- Reject series edits because these MOBI/KF8 writers do not represent series metadata. Keep source books unchanged.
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

- Keep Android queue entries as source paths and file sizes instead of eagerly retaining book payloads in Dart memory. File-picker and SAF folder imports defer payload reads until conversion, structure preview, EPUB audit or repair actually needs the source.
- Validate SAF folder handoff paths inside the canonical app cache; retain accepted files while queued and remove them when queue entries are removed or cleared. Existing startup orphan cleanup remains the recovery path for abandoned handoffs.
- Add a persisted Android concurrent-book setting (1–4, default 1). Conversion loads and processes only one bounded batch at a time; output writes remain sequential within each batch to avoid provider filename races.
- Keep product version 0.4.256; synchronize the Android build number to 4357 and browser stage/cache metadata to 4.357.

## Stage 4.356 — bounded concurrent path-based Desktop conversion

- Keep the Desktop conversion queue as filesystem paths; source files are opened by the conversion workers only when a worker slot becomes available.
- Add a persistent concurrency setting (1–8 books, default 1) and bounded worker execution so large queues do not preload every book into application memory.
- Reserve distinct output paths for same-name inputs and report per-book failures without aborting the remaining queue.

## Stage 4.356 — restrict Android SAF output to owned cache handoffs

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
- R…36047 tokens truncated…er chapter splitter honor the configured target size instead of splitting at every heading regardless of size.
- The target is measured against UTF-8 serialized HTML; splits occur only before existing H1–H6 headings and only after the current part reaches the threshold.
- Paragraphs and other block elements remain intact; no synthetic headings or mid-paragraph splits are introduced.
- Expanded browser integration coverage with a low target and chapter content that crosses the threshold.
- At this stage the browser EPUB ZIP writer stored entries without compression; Stage 4.110 supersedes this limitation with automatic DEFLATE (browser compression-level selection remains unavailable).

## Stage 4.106 — browser chapter structure recommendations

- Renamed the unified X4 device profile to Xteink X4-X4 Pro in Desktop and GitHub Pages.
- Added browser controls for long-chapter word threshold and optional split recommendations.
- Browser conversion reports chapters at or above the configured threshold and lists existing subheadings as candidate split points without modifying chapter content; suggestions remain advisory.
- Added browser integration coverage for the threshold and recommendation report.
- CI verification is pending.

## Stage 4.105 — implement extended preservation and structure settings

- Connected metadata, stylesheet, internal-link, footnote, cover and embedded-font preservation policies to the native conversion pipeline and the local browser converter.
- When preservation is disabled, footnote references are flattened and note bodies removed; external links and local downloadable attachments remain intact when internal navigation links are disabled.
- Added EPUB ZIP compression levels (fast, standard, maximum); the required mimetype entry remains uncompressed and first in the archive.
- Wired the TOC setting: rebuild navigation from the current heading structure, or retain the imported EPUB/native navigation map where available.
- Desktop chapter preview now reports configurable long-section warnings and advisory split proposals. CLI --analyze includes the same structural report and accepts a custom word threshold.
- Added regression coverage for preservation policies, legacy profile migration, device image bounds and EPUB compression.
- Browser edition applies the preservation options supported by its local document model; at this stage ZIP output was store-only. Stage 4.110 subsequently added automatic DEFLATE with a stored-entry fallback.
- GitHub Actions validation is pending; test success is not claimed.

## Stage 4.104 — consolidate Xteink device image profiles

- Merged X4 Classic and X4 Pro into one shared Xteink X4-X4 Pro profile: both use the same 800×480 panel geometry.
- Removed the redundant CrossPoint profile because it duplicated the X4 Pro target.
- Added a dedicated Xteink X3 profile using the 792×528 panel geometry (maximum side 792 px).
- Updated Desktop and GitHub Pages profile selectors and presets; old saved X4 Classic, X4 Pro and CrossPoint settings are migrated to the unified X4 profile.
- Kept legacy serialized preset names as compatibility aliases while removing them from the current preset list.
- Added regression tests for canonical profile migration and per-device image bounds.
- GitHub Actions validation is pending; test success is not claimed.

## Stage 4.103 — opt-in unique EPUB resource repair

- Connected the existing conservative resource-repair engine to Desktop and GitHub Pages conversion settings.
- Native and browser conversion now apply only unique basename matches when explicitly enabled; ambiguous/unresolved references remain unchanged and are diagnosed.
- Added native and browser regression coverage for unique versus ambiguous candidates.
- CI validation is pending.

## Stage 4.102 — restore extended conversion settings

- Restored named desktop presets, optional Calibre/native-first Auto backend choices, persisted cleanup/backend settings, TXT paragraph detection and PDF page size.
- Restored the GitHub Pages advanced settings panel with device profiles, image optimization, grayscale, image bounds/quality, heading-based chapter splitting, TXT paragraph/encoding controls and PDF page size.
- Browser settings persist locally and are passed to the local converter; PNG/JPEG optimization preserves source raster type, while unsupported raster formats are left unchanged.
- Added native TXT paragraph detection and CLI options; added configurable PDF page sizes (A4, A5, A6, US Letter, US Legal) to native and browser PDF exporters.
- Corrected X4 Pro/CrossPoint preset bounds to 800 px.
- Added regression tests for paragraph detection, PDF page geometry and browser settings behavior. CI validation is pending.
- Package version advanced to 0.4.64.

## Stage 4.101 — nested blockquote/list footnote definitions

- Added regression coverage for a GitHub-style footnote definition inside a list nested in a blockquote, including an indented continuation.
- Corrected the text-format documentation: nested note references and common container definitions are supported; the previous limitation statement was stale.
- Package version advanced to 0.4.63. CI/test execution remains unverified.

## Stage 4.100 — nested-container Markdown footnote fence regression

- Added an end-to-end regression for an unclosed fenced code block inside a list nested in a blockquote.
- Verifies code-literal footnote syntax remains literal while a valid top-level footnote after both containers resolves.
- Production behavior is unchanged; package version advanced to 0.4.62.
- GitHub Actions status is not visible for the commit; test execution remains unverified.

## Stage 4.99 — list-item-scoped Markdown footnote fences

- Scope fenced-code protection to the list item's content indentation as well as its blockquote depth. Indented fences on list-item continuation lines inherit their indentation as the container boundary.
- An unclosed fence in a list no longer hides top-level footnote definitions/references after the list ends.
- Added regression coverage for literal footnote syntax in list code and a real outside note.
- Package version advanced to 0.4.61. CI validation is pending.

## Stage 4.98 — blockquote-scoped Markdown footnote fences

- A fenced code block opened inside a blockquote no longer masks footnote definitions or references after the quote container ends.
- Footnote extraction and code masking now share the same quote-depth boundary behavior.
- Added a regression for an unclosed quoted fence containing a literal footnote-like reference followed by a valid top-level note.
- Package version advanced to 0.4.59. CI validation is pending.

## Stage 4.97 — roadmap conformance-status reconciliation (completed)

- Corrected historical roadmap entries that incorrectly left the audited CommonMark/GFM upstream fixture gate marked pending.
- Clarified that upstream fixture execution is closed by Stage 4.94, while broader converter semantic round-trip review remains a distinct release-readiness task.
- Documentation-only change; package version remains 0.4.58.

## Stage 4.96 — list-container fenced-code footnote isolation (completed)

- Code-fence boundary detection now strips list-item markers as well as blockquote prefixes, while masking retains original offsets.
- Added a regression proving footnote-like syntax in list fenced code remains literal and a real outside reference resolves.
- Package version 0.4.58. GitHub Actions run 46644216949 passed all Python, browser, conformance, audit, smoke, package/archive, and cross-platform bundle jobs.

## Stage 4.95 — blockquote fenced-code footnote isolation (completed)

- Code masking now detects fenced/indented code nested in blockquotes without shifting source offsets.
- Added regression coverage for literal footnote syntax in quoted code versus a live footnote reference.
- Package version 0.4.57. CI run 46641188195 passed: 387 Python tests, 1 skipped; browser integration, web smoke, pinned Markdown conformance, packaging/archive smoke, version audit, desktop smoke, and all Windows/Linux/macOS x64/ARM64 bundles passed.

## Stage 4.94 — pinned CommonMark/GFM conformance audited (completed)

- Retrieved CI conformance artifact 15464975647 from run 46601996381 and verified report schema v2 audit.
- CommonMark 652/652 and GFM core 670/670 passed; GFM extensions 29/29 scanned passed.
- Overall: 1,351 passed, 0 failed, 1 skipped. Exact upstream revisions and report fingerprint are recorded in docs/STAGE_4_94.md.
- Closed the pinned upstream fixture execution gate; broader converter semantic round-trip review remains open.

## Stage 4.93 — AZW8 cover metadata round-trip regression (completed)

- Added browser coverage for EPUB-declared cover → AZW8 → FB2, asserting coverpage and embedded image preservation.
- Package version 0.4.56.
- CI run 46601996381 passed all checks and platform bundles, including the rerun of macOS ARM64. The unchanged web assets are covered by successful Pages deployment 46601230333.

## Stage 4.92 — browser AZW8/KF8 output (completed)

- Added AZW8 output via the native KF8 writer, retaining the .azw8 extension.
- Enabled local route ID 8 and added browser round-trip test coverage.
- KFX remains explicitly unsupported; it is not emitted as KF8.
- Package version 0.4.55. All CI checks, platform bundles and Pages deployment passed.

## Stage 4.91 — browser cover metadata preservation (completed)
- Preserve cover image declared by EPUB3 manifest `cover-image` or EPUB2 `meta name="cover"`.
- Extract FB2 `coverpage` image and carry it through the browser book model.
- Preserve cover images through FB2, MOBI6/AZW and AZW3/KF8 round-trips using embedded image resources and EXTH cover metadata.
- Add a dedicated EPUB cover fixture and browser integration assertions for MOBI and AZW3 cover round-trips.
- Package version advanced to 0.4.54.
- GitHub Actions run 46543935661 passed: 386 Python tests, 1 skipped; browser integration, web/desktop smoke, packaging, conformance, version audit and all platform bundles succeeded.

## Stage 4.90 — native browser AZW3/KF8 output

- Added native AZW3 output with PalmDB/KF8 header, FDST, skeleton/fragment indexes, TAGX/INDX and CNCX heading-derived navigation records.
- Preserves basic chapter XHTML, supported embedded images and common EXTH metadata.
- Enabled AZW3 output policy/UI and added text and image round-trip browser tests.
- Package version advanced to 0.4.52.
- CI run 46542536444 passed all tests, browser integration, packaging and cross-platform bundles; Pages deployment run 46542536463 succeeded.

## Stage 4.89 — browser HUFF/CDIC decompression

- Added bounded HUFF/CDIC decompression to browser MOBI6 and KF8/AZW3 importers.
- Enforced dictionary, phrase, recursion and output-size limits.
- Added a standalone decoder unit test and end-to-end synthetic compressed MOBI6 fixture.
- Package version advanced to 0.4.51.
- CI run 46540437290 passed all 13 jobs; Pages deployment run 46539877833 succeeded.

## Stage 4.88 — browser-local KF8/AZW3/AZW8 import

- Added static browser import of standalone and combo KF8/AZW3, exposed as AZW3/AZW8 input.
- Reconstructs primary XHTML from FDST flow, INDX/TAGX skeleton/fragment records and resolves embedded image records.
- Explicitly excludes DRM, HUFF/CDIC compression, KFX, native TOC preservation and AZW3 output.
- Package version advanced to 0.4.50.
- CI run 46538944295 passed all 13 jobs; Pages deployment run 46538048963 succeeded.

## Stage 4.87 — browser-local MOBI-compatible AZW

- Added browser-local AZW input/output for the MOBI6-compatible AZW variant.
- Updated WebAssembly route policy and tested AZW generation/import using independent synthetic fixtures.
- Package version advanced to 0.4.49.
- CI run 46536905040 passed all 13 jobs; Pages deployment run 46536905046 succeeded.

## Stage 4.86 — browser-local native MOBI6 adapter

- Added unencrypted MOBI6/PalmDB import and native output in the GitHub Pages browser converter.
- Supports uncompressed/PalmDOC text, common EXTH metadata and recognized image records; explicitly rejects DRM and HUFF/CDIC compression.
- Added MOBI6 input/output route policy and browser round-trip coverage.
- Package version advanced to 0.4.48.
- CI run 46534771106 passed all 13 jobs (386 Python tests passed, 1 skipped), including browser MOBI6 text/image round-trips and all cross-platform packaging checks.

## Stage 4.85 — browser-only network boundary regression

- Browser integration now fails on any external HTTP(S) request during the full local conversion and EPUB audit/repair workflow.
- Retains the explicit no-API assertion and verifies that static browser processing is not dependent on an external conversion endpoint.
- Package version advanced to 0.4.47.
- Full GitHub Actions run 46530800538 passed: 386 Python tests passed, 1 skipped; browser integration, web/desktop smoke, Markdown conformance, archive audits and cross-platform bundles all passed.

## Stage 4.84 — browser-local PDF support and same-origin PDF.js

- Added selectable-text PDF import and image-page PDF export to the static browser converter.
- GitHub Pages vendors pinned PDF.js assets, worker, CMaps, fonts and decoder WASM; runtime parsing uses same-origin assets.
- Scanned PDFs requiring OCR remain unsupported; image-based PDF output is non-searchable and non-reflowable.
- Full CI passed, including browser integration, Pages deployment and cross-platform desktop bundle smoke tests.

## Stage 4.83 — native text/PDF integrity audit

- Added post-export re-import checks for native TXT, Markdown and PDF outputs.
- Corrected Unicode token matching, accounted for reflow/format normalization, and retained source-format-aware validation thresholds.
- Restored and regression-validated native format dispatch after audit refactoring.
- Full release-candidate CI passed across Python tests, browser/web, Markdown conformance, packaging/archive smoke, and Windows/macOS/Linux desktop bundles.
- Package version advanced to 0.4.45; release publication follows the final tagged build.

## Stage 4.42 — GFM autolink and conformance-runner corrections (completed)

- Fixed over-escaped autolink regex character classes; URLs no longer absorb whitespace and www/email matching is restored.
- Enabled markdown-it's GFM single-tilde strikethrough option; improved XMPP paths, email trailing-hyphen boundaries, named-entity URL boundaries, Unicode URI percent-encoding, and invalid-host handling.
- Fixed text duplication when an invalid www host is rejected.
- Conformance runner accounts for the pinned cmark-gfm extension crash-only case 20 as skipped; report/audit totals include skipped fixtures.
- Stage 4.41 baseline: 1318/1352 passed, 34 mismatches. Stage 4.42 final CI: **1334/1351 scanned passed, 17 failed, 1 skipped**; audit valid.
- Local pytest: 243 passed. GitHub Actions Python test job passed.

## Stage 4.41 — GFM conformance fixes

- Retrieved complete Stage 4.40 report; audit valid and all 42 failure details present.
- Corrected GFM HTML serialization for strike, table alignment and task-list checkboxes, preserving semantic importer state.
- Improved GFM literal autolinks and corrected CommonMark-core/GFM-extension test mode.
- Added regression coverage; local pytest: 236 passed. Updated upstream totals await CI.

## Stage 4.40 — Markdown conformance diagnostics

- Reviewed the supplied CI logs for pinned CommonMark 0.31.2 and cmark-gfm 0.29-gfm.13.
- CommonMark passed 652/652. GFM passed 1310/1352, with 42 mismatches (29 core, 13 extension cases).
- The previous per-suite default retained at most 20 GFM core failure details; 9 diffs were missing from the log.
- Changed the conformance runner default to retain all failure details and added a CLI regression test.
- No parser behavior changed; complete diffs are required to distinguish defects from deliberate output/security policy.
- CI logs: Python tests 222 passed/2 skipped; browser integration 1 passed. Pages deployment failed because Pages was not enabled/configured for Actions.

## Stage 4.38 — pinned Markdown conformance provenance

- The upstream conformance runner accepts repeatable `--source-revision NAME=REV` metadata and rejects malformed or duplicate names.
- CI records the exact `commonmark-spec` and `cmark-gfm` Git commit IDs used to extract the pinned fixtures.
- Machine-readable report schema is version 2 and includes upstream source revisions alongside fixture and normalizer SHA-256 fingerprints.
- Added regression coverage for revision metadata.
- Validation: 218 Python tests passed. The full upstream suite could not be fetched in this runtime because `github.com` DNS resolution failed; no conformance result is claimed.

## Stage 4.37 — Markdown security regression and export audit

- Added a hostile Markdown regression fixture spanning active HTML subtrees, nested payloads, event handlers, SVG `foreignObject`, and JavaScript destinations.
- Audited native EPUB XHTML and FB2 XML serialization to ensure forbidden tags, attributes, URL schemes, and sentinel payloads do not reappear.
- Verified surrounding safe text and sanitizer diagnostics remain intact.
- No production filtering logic changed; this stage strengthens regression coverage at both export boundaries.
- Validation: 22 focused Markdown security tests and 217 total Python tests passed; Python compilation passed.

## Stage 4.35 — Markdown HTML active-content filtering

- Added conservative sanitization of Markdown-derived HTML before resource embedding and EPUB/FB2 export.
- Removed event handlers, srcdoc/srcset/ping/form actions, base URL overrides, meta refresh, unsafe URL schemes, and dangerous inline CSS.
- Preserved safe relative/external links and raster data-image sources while rejecting SVG data URLs and executable destinations.
- Prevented markdown-it nested-scheme normalization (for example `blob:https:`) from leaving an active suffix link.
- Added security regressions including EPUB serialization checks. This is not a browser-grade sanitizer and is scoped to Markdown-derived content.

## Stage 4.34 — container-aware Markdown extension diagnostics

- Replaced code-masking heuristics with CommonMark parser source maps for fenced and indented code, including blockquotes and lists.
- Masked matching-backtick inline code spans across line breaks while preserving offsets and newlines.
- Reduced false-positive extension warnings in nested code examples and added regressions for nested and multiline cases.
- The extension scan remains advisory; full upstream CommonMark/GFM conformance is still a separate gate.

## Stage 4.33 — robust Markdown heading attribute association

- Replaced fragile positional attribute restoration with per-heading temporary markers, preventing attributes from attaching to the wrong heading when source and rendered heading structures differ.
- Added ATX heading attribute support inside blockquotes and indented list continuations.
- Made blockquote fenced-code detection container-aware so heading-like code examples remain literal.
- Ensured temporary markers are stripped even if a parser edge case prevents association; emit a diagnostic instead of leaking internal marker text.
- Added regression coverage for nested/unannotated headings, repeated heading labels, container headings, and quoted code.
- Validation results are recorded with the stage archive; full upstream CommonMark/GFM conformance remains unclaimed.

## Stage 4.32 — native ATX heading attributes

- Added semantic support for trailing ATX heading attribute lists: IDs, classes, and safe key/value attributes.
- Markdown export reconstructs the attribute list and retains heading-anchor targets.
- EPUB preserves attributes on XHTML headings; FB2 preserves them on structural title elements for round-trip recovery.
- Rejects event-handler and style attributes; malformed lists remain literal.
- Added tests for Markdown, EPUB, and FB2 round trips, quoted attribute values, code exclusion, and malformed input.

## Stage 4.31 — Markdown footnote definitions in containers

- Extended native GFM-style footnote extraction to recognize definitions prefixed by blockquote containers and list-item markers.
- Strips the relevant container prefix from indented continuation paragraphs before parsing note content.
- Keeps quoted fenced-code examples opaque so footnote-looking text inside them is not extracted.
- Added regression coverage for blockquote/list definitions and quoted code fences.
- Validation: 179 Python tests passed; 17 Node.js tests passed; compile and JavaScript syntax checks passed.
- Scope note: this improves common container cases; it is not a claim of complete GFM footnote grammar or upstream conformance.

## Stage 4.30 — nested Markdown footnote dependencies

- Resolve footnote references inside note definitions and include reachable nested definitions.
- Process transitive dependencies once and safely handle self/mutual reference cycles without recursion.
- Generate globally unique per-note reference IDs and backlinks for nested references.
- Added nested-reference Markdown round-trip and cyclic dependency integrity tests.
- Footnote definitions nested in blockquotes/lists and full upstream CommonMark/GFM conformance remain out of scope.

## Stage 4.29 — native GitHub-style Markdown footnotes

- Added native import for `[^label]` references and `[^label]: definition` blocks, including indented continuation lines and case/whitespace-normalized labels.
- Promoted generated references and notes into the existing noteref/footnote model (`epub:type`, `role`, IDs and backlinks) rather than retaining parser-generated HTML as visible content.
- Markdown export reconstructs footnote reference/definition syntax and regenerates backlinks on re-import.
- EPUB and FB2 export/import preserve footnote targets and backlinks; the feature is explicitly GitHub-style and outside the pinned CommonMark core suite.
- References inside fenced, indented and inline code are not interpreted. Undefined references and duplicate definitions produce diagnostics; unused definitions are omitted.
- Added native Markdown round-trip and EPUB/FB2 integration tests.
- Validation: 174 Python tests passed; 17 Node.js tests passed; Python compilation and JavaScript syntax checks passed.

## Stage 4.28 — native GFM alert blocks

- Promoted GitHub Flavored Markdown alert markers (`[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`) from presentation text to semantic `data-gfm-alert` attributes in the book model.
- Markdown export reconstructs the alert marker and blockquote structure, preserving alert type and body across import → export → import.
- EPUB export emits alert-specific classes and an accessible, restrained stylesheet treatment suitable for reflowable/e-ink reading.
- FB2 export preserves the alert marker as text inside the blockquote because FB2 has no native GFM alert element; subsequent Markdown import can recover the alert.
- Removed the unsupported-extension warning for GFM alerts; diagnostics remain for extensions not natively modeled.
- Added regression tests for all semantic steps and EPUB/FB2 round-trips.
- Validation: 169 Python tests passed; 17 Node.js tests passed; Python compilation and JavaScript syntax checks passed.

## Stage 4.27 — Markdown extension diagnostics

- Added advisory diagnostics for Markdown footnotes, math notation, wiki links, GFM alert blocks, heading attributes, and MDX/custom components, which are not represented as native semantic features.
- Scanner masks fenced/indented code and inline code to avoid warning on syntax examples.
- Diagnostics report occurrence counts per extension and explicitly advise review before cross-format conversion.
- Existing CommonMark/GFM supported features (tables, task lists, strikethrough, autolink literals and tagfilter) are not flagged.
- Added tests for each detected extension, code exclusion, supported GFM exclusion, and occurrence counts.
- Validation: 167 pytest tests passed. Upstream CommonMark/GFM fixtures remain unavailable in this offline environment; no full-conformance claim is made.

## Stage 4.25 — EPUB internal navigation in Markdown export

- Added spine-aware resolution of EPUB-relative links during consolidated Markdown export.
- Added stable chapter anchors and chapter-namespaced fragment anchors to avoid cross-chapter ID collisions.
- Rewrites cross-chapter, chapter-only, and same-document fragment links to the generated Markdown anchors.
- Preserves external, unmatched, and unresolved links without speculative rewriting.
- Export remains non-mutating; added regression tests for two-chapter navigation, duplicate-safe fragment names, and untouched unmatched/external links.
- Validation: 157 pytest tests and 17 Node.js tests passed; Python compilation and JavaScript syntax checks passed.

## Stage 4.21 — Restrict Markdown local image resources to source directory

- Hardened Markdown image resource loading: resolved paths must remain inside the Markdown source directory.
- Blocks parent-directory traversal and symlink escapes from packaging arbitrary local files into converted books.
- Preserves the original image reference and adds a diagnostic when a resource resolves outside the allowed directory.
- Added regression tests for `../` traversal and symlink escape cases.
- Validation: 148 pytest tests and 17 Node.js tests passed; compile and JavaScript syntax checks passed.

## Stage 4.19 — Markdown image alt/title fidelity

- Fixed Markdown image serialization: alt text is escaped, destinations encode whitespace and angle brackets, and image titles are preserved with quote/backslash escaping and line-break normalization.
- Fixed image alt-text extraction in the Markdown renderer: escaped punctuation (`text_special`) and code-span text are now included in the plain-text alt attribute instead of being silently dropped by markdown-it-py's default image renderer.
- Added Markdown round-trip coverage for bracket/backslash punctuation, URL encoding, titles, and native Markdown → EPUB/FB2 conversion.
- This stage improves image alt/title preservation; it does not claim complete CommonMark/GFM upstream conformance.

## Stage 4.18 — FB2 chapter title export

- Fixed Markdown export of FB2 chapter titles: `<title><p>…</p></title>` is now rendered as a level-two Markdown heading, not raw FB2 XML/HTML.
- Preserved inline formatting inside chapter titles.
- Added direct and Markdown → FB2 → Markdown regression tests.

## Stage 4.16 — TXT cross-format round-trip validation

- Added end-to-end TXT → EPUB and TXT → FB2 → EPUB tests covering BOM UTF-8, Unicode, wrapped paragraphs, explicit line mode, CP1251 and empty input.
- Fixed native EPUB structural validation to accept an empty text source whose exported EPUB importer represents an empty spine/body differently; non-empty source documents still require matching body counts.
- The complete upstream CommonMark/GFM fixtures are still not included or run locally; no full conformance claim is made.

## Stage 4.15 — TXT decoder selection consistency

- Centralized automatic text-encoding selection so TXT/Markdown import and encoding diagnostics use the same decoder-selection routine.
- Added regression coverage for UTF-8, UTF-16 and UTF-32 BOMs (including explicit endian BOMs), empty files, and legacy CP1251 fallback consistency.
- Diagnostics remain explicit that legacy-codepage selection is deterministic/heuristic rather than certain charset detection.
- Validation in this local environment: 131 Python tests, Node.js tests, compile and syntax checks; no full upstream CommonMark/GFM run is claimed.

## Stage 4.14 — reproducible and strict upstream conformance inputs

- Fixture loading now rejects empty datasets and malformed records instead of silently filtering them, preventing incomplete upstream data from appearing as a valid run.
- JSON conformance reports include Python/platform/parser versions and SHA-256 plus byte size for every fixture and the upstream HTML normalizer.
- Added regression tests for strict fixture validation and reproducibility metadata.
- Local upstream full-suite execution still requires the network-enabled CI job; this stage does not claim full CommonMark/GFM conformance.

## Stage 4.13 — complete-scan Markdown conformance diagnostics

- Fixed the upstream runner's failure cap: it now scans every case and caps only the number of detailed mismatch examples retained.
- Summary and JSON report distinguish total cases, scanned cases, actual failed cases, and whether detailed failure examples were capped.
- CI uploads `markdown-conformance-report.json` as an artifact even if the conformance job fails.
- Added regression tests for failure-count accuracy under capped diagnostic output.
- The complete upstream suite still requires a network-enabled CI execution; no compatibility pass claim is made from local focused tests.

## Stage 4.12 — upstream Markdown conformance runner
- Extracted a shared Markdown parser factory so native import and conformance testing exercise the same CommonMark/GFM parser configuration.
- Added `tools/run_markdown_conformance.py` to compare renderer output against upstream JSON fixtures using the upstream HTML normalizer.
- Added a CI job that extracts pinned CommonMark 0.31.2 and GFM 0.29-gfm.13 test fixtures and runs the full suites; fixture datasets are fetched in CI and are not vendored into the application.
- Added runner tests for fixture loading, pass/fail reporting, and parser preset separation.
- Local validation: 122 Python tests passed; Node.js tests and static checks run separately. The complete upstream dataset was not downloaded or executed in this local environment; its CI result remains the conformance result of record.

# Changelog

## Stage 4.9 — GFM autolink literal boundaries
- Autolink literal recognition now treats URL schemes and `www.`/email text case-insensitively, consistent with case-insensitive scheme/host matching.
- Original visible spelling is retained; `www.` links receive an `https://` target and email literals receive `mailto:`.
- Added regression coverage for uppercase scheme/host, balanced URL parentheses, trailing punctuation, existing links, and inline code (which must not be linkified).
- Documented this focused test coverage and explicitly noted that it is not the full upstream GFM conformance suite.
- Validation: 89 Python tests passed; 17 Node.js tests passed; compileall and JavaScript syntax checks passed.


## Stage 4.8 — Markdown reference-link semantic round-trip
- Added regression coverage for full, repeated, collapsed, and shortcut reference links with case-insensitive labels.
- Import resolves reference definitions into the native link model; export normalizes them to inline links while preserving link text, target, and title.
- Added import → export → import assertions for URL/title semantics, including whitespace in angle-bracket destinations.
- Validation: 88 Python tests passed; 17 Node.js tests passed; compilation and syntax checks passed.

## Stage 4.7 — Markdown link destination/title escaping
- Markdown link export now percent-encodes literal angle brackets, whitespace, control characters, and backslashes in destinations while preserving URL delimiters and existing percent escapes.
- Link titles normalize line breaks/tabs to spaces and escape backslashes and double quotes for CommonMark title syntax.
- Added import → export → import coverage for encoded destinations, query strings, angle-bracket characters, quoted titles, and multiline title normalization.
- Validation: 87 Python tests passed; 17 Node.js tests passed; compileall and JavaScript syntax checks passed.

## Stage 4.6 — GFM task-list semantic round-trip
- Markdown import now converts rendered GFM checkbox inputs into the model's `data-task` state (`checked` / `unchecked`) on list items.
- The checkbox presentation node remains available in the document model for compatibility with existing consumers; Markdown export omits that generated checkbox node and emits the canonical task marker from semantic state.
- Added regression coverage for checked, unchecked, and ordinary list items across import → export → import.
- Validation: 86 Python tests passed; 17 Node.js tests passed; Python compilation and JavaScript syntax checks passed.

## Stage 4.3 — nested Markdown list fidelity
- Markdown exporter now renders nested ordered/unordered lists recursively instead of flattening nested list content into the parent item.
- Keeps nested list indentation and ordered-list start values (for example `3.`) in output.
- List lines are emitted as a contiguous Markdown block, avoiding blank-line insertion that could break list nesting on re-import.
- Blockquotes retain quote prefixes for each line, including nested list items.
- Added regression tests for three-level mixed lists and nested lists inside blockquotes.
- Validation: 79 Python tests passed; 17 Node.js tests passed.

## Stage 4.2 — Markdown fenced-code fidelity
- Markdown export now preserves fenced code language identifiers from `language-*` classes.
- Fenced code uses a delimiter longer than any backtick run in the payload, preventing embedded backticks from prematurely closing the block.
- Added import → export → import regression coverage for language hints and embedded backtick runs.
- Validation: 77 Python tests passed.


## Stage 3.26 — resource audit integration
- Added a shared `audit_epub_file()` entry point returning the imported book, read-only resource audit, and repair proposals.
- Added a desktop EPUB audit dialog with reference counts, missing package references, manifest omissions, and unique/ambiguous/no-match repair proposals.
- Desktop can explicitly approve unique-basename repairs and export a repaired EPUB copy; the source file is never overwritten by the workflow.
- Added local browser EPUB auditing for stored/DEFLATE ZIP entries, OPF manifest/spine, XHTML resource attributes, inline CSS, and stylesheet URLs/imports.
- Browser report includes missing resources and basename candidates; it is read-only and does not apply repairs or upload the selected files.
- Browser ZIP64/encrypted EPUB entries are not supported by this audit implementation and produce explicit errors.
- Added an end-to-end importer/audit/proposal regression test.

## Stage 3.25 — EPUB package resource audit
- Expanded resource auditing from stylesheet-only references to XHTML/body `src`, `href`, `poster`, `data`, and inline-style URLs.
- Checks image, stylesheet, font, and cross-spine XHTML references against preserved package resources and spine paths.
- Reports missing OPF manifest resources captured during import.
- Added non-destructive basename repair proposals for content references and an explicit, validated content-resource repair API.
- Preserves CSS-only and content-only diagnostics separately in cleanup/analyze metadata.
- Added regression coverage for package-relative resolution, external/data URL exclusions, spine targets, and explicit repair approval.

## 0.2.1 — Stage 2.1
- Added native EPUB 2/3 import and export.
- Added OPF manifest/spine and EPUB container parsing.
- Added EPUB 3 Navigation Document and EPUB 2 NCX generation.
- Added FB2 semantic marker mapping and image resource round-trip.
- Added package safety limits and native EPUB tests.
- Kept Calibre as an optional compatibility backend.

## 0.3.0 — Stage 3.0: Cleanup diagnostics
- Added pre/post structural element counts and unresolved FB2 image-resource diagnostics.
- Added non-destructive `--analyze` mode with optional JSON report output.
- Kept cleanup conservative: no chapter flattening, title conversion, whitespace-only paragraph removal, or speculative resource rewriting.

## Stage 3.1 — EPUB resource integrity audit

- Added a conservative CSS resource audit for `url(...)` and `@import` references.
- Internal references are resolved relative to each stylesheet and checked against preserved package resources.
- External URLs, data URLs, and fragment-only references are excluded from missing-resource warnings.
- Audit results are attached to the document and included in `--analyze` JSON output.
- The pass is deliberately non-destructive: it reports unresolved paths instead of guessing a replacement or deleting CSS declarations.
- Added regression tests for valid imports, missing image resources, external URLs, and non-destructive analysis.

## Stage 3.2
- Rebuilt native EPUB navigation to retain nested FB2 section hierarchy.
- EPUB3 `nav.xhtml` now emits valid nested `ol/li` structures.
- EPUB2 NCX now emits nested `navPoint` hierarchy with sequential playOrder.
- Added nested-section navigation regression test.

## Stage 3.3
- Added optional Pillow-based e-ink raster image optimization: bounded resize, optional grayscale, JPEG quality control, alpha-preserving PNG output, and SVG/GIF passthrough.
- Added device presets for Generic, X4 Classic, X4 Pro, and CrossPoint.
- Added Russian/English UI language selection in the web and desktop frontends. Default follows system language; manual selection is persisted (web localStorage, desktop QSettings).
- Web language selector translates the landing UI and selected-file accessibility label.

## Stage 3.4 — Native MOBI 6 text importer

- Added a native Palm database/Mobipocket parser for unencrypted MOBI 6/PalmDOC files.
- Supports PalmDOC compression types 1 (uncompressed) and 2 (PalmDOC LZ-style compression), text decoding for UTF-8, Windows-1252 and Shift-JIS, basic MOBI metadata/EXTH fields, and HTML-like markup into `BookDocument`.
- `.mobi` can now be used as a native source for FB2/EPUB conversion and `--analyze`.
- Explicit limitations: DRM/encrypted books, KF8/AZW3, MOBI record-based images/cover, embedded fonts, and full MOBI-specific markup semantics are not supported in this stage. Import emits a diagnostic rather than silently claiming those assets were preserved.

## Stage 3.5
- MOBI6 importer now extracts recognized image payloads (JPEG, PNG, GIF, BMP, WebP) from Palm records beginning at the MOBI image-record index.
- MOBI `<img recindex="…">` references are mapped to extracted resource paths.
- EXTH 201 cover offset is resolved against the image-record index and exposed as the document cover when the record is a recognized image.
- Import diagnostics report the number of extracted images and unresolved cover references.
- Added regression test for image-record extraction and `recindex` mapping.

## Stage 3.6
- Hardened native MOBI 6 parser against invalid record offsets, oversized declared text, and out-of-range text record counts.
- Added validated, serializable conversion options and initial advanced settings UI in desktop and web.
- Desktop conversion applies configured image optimization; web settings are saved locally for browser engine integration.

## Stage 3.8 — Structure audit and outline preview

- Added read-only structural analysis for explicit headings and headingless nodes.
- Detects long structural nodes using configurable word thresholds.
- Creates chapter-split review proposals for very long nodes; does not split automatically.
- Added a stable outline preview API with node type and approximate word count.
- Added regression tests; no UI integration in this stage.

## Stage 3.10 — Conversion profiles and expanded options
- Added validated shared settings for structure analysis, preservation controls, and output compression mode.
- Added named presets: balanced, E-Ink X4 Classic, E-Ink X4 Pro, Crosspoint, archive, and compact.
- Added CLI `--preset` and `--options-json`; JSON settings override preset values.
- CLI conversion now passes validated settings to the conversion dispatcher and respects the cleanup setting.
- Added tests for presets, option serialization, and validation.

## Stage 3.11
- Added native TXT importer with paragraph grouping and UTF-8/Windows-1251 fallback decoding.
- Added native Markdown importer for ATX headings, paragraphs, ordered/unordered lists, and blockquotes.
- Enabled native TXT/Markdown source conversion to supported FB2 and EPUB outputs.
- Added regression tests for encoding and Markdown structure.

## Stage 3.13
- Added native TXT and Markdown exporters.
- Added Markdown rendering for headings, inline emphasis/code/links, lists, blockquotes, code blocks, and basic pipe tables.
- Enabled native conversions to `.txt`, `.md`, and `.markdown` output.
- Added exporter and dispatcher tests.


## 0.3.4 — Stage 3.15: GFM import completion pass

- Added GFM task list parsing with checked/unchecked state represented in semantic list-item attributes and disabled checkbox nodes.
- Added autolink literals for HTTP(S) URLs, `www` hosts and email addresses, with trailing punctuation kept outside the link.
- Added GFM tagfilter behavior for disallowed raw HTML tags, preserving them as text rather than active markup.
- Extended Markdown export to retain task-list checked state.
- Added regression coverage for task lists, autolinks, tagfilter and task-list export.
- Validation: 43 tests passed; Python compileall passed.

## Stage 3.17 — Markdown export round-trip improvements

- Preserve Markdown hard line breaks and horizontal rules.
- Percent-encode spaces and unsafe characters in exported link destinations.
- Preserve link titles in Markdown link syntax.
- Escape text tails when serializing inline children.
- Add regression tests for task-list status, links, nested emphasis, hard breaks, and rules.

## Stage 3.18
- Added read-only semantic inspection for recognized footnotes/endnotes and noterefs.
- Added explicit, validated backlink repair API; no automatic guesses or mutation during analysis.
- Backlinks are inserted into the note's final paragraph where possible, otherwise in a new paragraph.
- Added tests for detection, missing backlinks, idempotent repair, and invalid mappings.

## Stage 3.19 — Footnote semantics in EPUB and FB2 round trips
- Corrected namespaced `epub:type` serialization: convert the legacy literal `epub:type` attribute into the proper EPUB OPS namespace so output XML is well-formed.
- Register the EPUB namespace when serializing FB2, retaining footnote/noteref type metadata as namespaced attributes alongside IDs, hrefs, roles and backlink relations.
- Added EPUB 3, EPUB 2 and FB2 export/import round-trip tests asserting note IDs, noteref targets, note type, backlink href and semantic audit results.
- Validation: 54 tests passed; Python compileall passed.

## Stage 3.20
- EPUB import now explicitly retains each readable XHTML spine item as an individual body in the exact spine reading order.
- Captures spine itemref attributes (including `linear="no"`), manifest properties, media type, source href, idref, and original index in `BookDocument.properties['epub_spine_items']` for downstream conversion/export.
- Added a multi-XHTML EPUB fixture regression test covering nontrivial spine order, preserved body boundaries, and non-linear itemref metadata.
- Validation: 55 tests passed.

## Stage 3.21 — Native EPUB multi-document export
- EPUB exporter now writes one XHTML content document per internal `BookDocument.bodies` entry instead of flattening all bodies into `text/book.xhtml`.
- Generates manifest items and spine itemrefs for each chapter file, preserving source `itemref` attributes such as `linear="no"` where available.
- EPUB 3 navigation and EPUB 2 NCX targets now point to the chapter document containing each heading.
- Retains chapter boundaries through native EPUB export/import round trips and keeps chapter-relative resource/CSS references valid.
- Added regression coverage for two-chapter EPUB 3 export, nav targets, spine metadata and re-imported body boundaries.
- Validation: 56 tests passed; Python compileall passed.

## Stage 3.22 — Heading-based EPUB chapter split preview
- Added a read-only chapter split planner that identifies existing top-level heading/section boundaries and reports chapter titles and estimated UTF-8 text size.
- Keeps preface material attached to the first detected chapter; does not create a standalone preface chapter.
- Added an apply transform that returns a separate BookDocument and preserves node identity, body attributes, metadata/resources/properties and internal IDs.
- Integrated `ConversionOptions.split_chapters` and `split_target_kb` into native EPUB/EPUB2/EPUB3/KEPUB output.
- Added desktop controls for enabling chapter splitting, choosing a target size and previewing chapter boundaries for supported native source formats.
- Oversized content is flagged in preview; the splitter does not cut inside a paragraph/section or invent headings.
- Validation: 60 tests passed; Python compileall passed.

## Stage 3.23 — Cross-chapter link preservation in EPUB
- Build an ID-to-spine-document index before serializing EPUB XHTML content.
- Rewrite fragment-only internal links to relative chapter XHTML links when the target ID is located in a different spine document.
- Preserve same-document fragment links as local `#fragment` references.
- Give resource fragment references precedence over chapter-fragment routing, so FB2 image/resource references are not treated as navigation links.
- Added exporter-level and FB2-to-split-EPUB integration tests for cross-chapter targets.
- Validation: 62 tests passed; Python compileall passed.

## Stage 3.24 — Navigation audit after chapter splitting
- Expanded read-only navigation audit with per-occurrence locations for duplicate IDs and a set of missing fragment targets.
- Added advisory repair suggestions for missing fragments using case-insensitive exact matches or string similarity; suggestions never modify content automatically.
- Added explicit fragment repair validation and restricted repair application to local fragment-only hrefs, preventing accidental edits to external URLs and cross-document links.
- Added empty-fragment detection (`href="#"`) and regression tests for duplicate locations, candidate suggestions, read-only analysis and repair scope.
- Validation: 65 tests passed; Python compileall passed.

## Stage 3.27 — Browser-side EPUB resource repair and copy export
- Added a browser repair action for a single selected EPUB when audit results contain unique basename candidates.
- Repairs only references that resolve to unique package-resource matches; ambiguous/no-match suggestions remain report-only.
- XHTML resource attributes and CSS `url()`/`@import` references are updated in-memory; query strings and fragments are retained and paths are recalculated relative to the source document.
- Rebuilds a new EPUB archive locally, with `mimetype` first and uncompressed, and triggers download of a `_repaired.epub` copy; the selected source file is never overwritten or uploaded.
- Added duplicate ZIP-member rejection and a 512 MiB uncompressed-size limit for browser processing. ZIP64/encrypted entries and unsupported compression remain explicitly unsupported.
- The browser audit/repair flow is gated to one EPUB for repair; multi-file selection remains audit-only.
- Validation: JavaScript syntax check, Node helper/path tests, generated ZIP integrity check (`unzip -t`), and 70 Python tests passed. Full Chromium UI smoke test could not be completed because headless Chromium stalled during startup in this environment.


## Stage 3.28 — Verify repaired EPUB output
- Added ZIP CRC-32 verification during extraction; uncompressed size and checksum must both match central-directory metadata.
- After browser-side resource repair and ZIP rebuild, reopen the generated EPUB and rerun package/resource audit before download.
- Extract every output ZIP member to validate all member checksums and sizes, not only files read during the audit.
- Verify the EPUB `mimetype` content, first local ZIP member placement, first central-directory entry, and uncompressed storage method.
- Report the remaining broken references and missing manifest resources after repair; a generated copy is marked verified only after package/ZIP validation succeeds.
- Validation: `node --check web/app.js`, Python `compileall`, and 70 pytest tests passed.

## Stage 3.29 — Before/after EPUB repair report
- Added a reusable browser-side report comparator for initial and post-rebuild audit results.
- Reports issue counts before/after, resolved references, previously reported references still present, newly detected references, and manifest issues in the same categories.
- Lists the concrete source/target/candidate for replacements that were actually applied, including occurrence counts; unique filename suggestions that did not change a reference are not reported as applied.
- Added Russian and English detailed report formatting and Node.js regression tests for resolved/remaining/new reference and manifest issue classifications.
- Validation: `node --check web/app.js`, `node --check web/repair-report.js`, `node tests/js/repair-report.test.cjs`, 70 pytest tests, and Python compileall passed.

## Stage 3.30 — Harden browser EPUB ZIP validation and preserve package metadata
- Added strict ZIP member-path validation: reject absolute/drive paths, backslashes, traversal segments, empty path components, control characters and unsafe names before resource audit or repair.
- Validate EOCD disk fields/comment bounds, classic-ZIP limits and exact central-directory bounds; reject multi-disk and ZIP64 archives explicitly.
- Validate central-directory entry bounds, UTF-8 names, NFC name collisions, supported compression methods/flags, local-vs-central names/flags/method/sizes/CRC, data descriptors and local data ranges; reject overlapping ZIP records.
- Added resource-exhaustion guards: 256 MiB total uncompressed, 128 MiB per member and a 300:1 maximum expansion ratio.
- Rebuilds retain original DOS timestamps and internal/external file attributes while normalizing output entries to stored ZIP members; `mimetype` remains first and stored.
- Added 13 Node.js security tests covering traversal, path forms, EOCD, local/central consistency, overlapping entries, flags, compression and expansion limits.
- Validation: Node.js ZIP security tests, JavaScript syntax checks, Python compileall and pytest suite passed.

## Stage 3.31 — browser EPUB repair integration coverage

- Added a real Chromium end-to-end test for the browser's complete local EPUB repair path: select a fixture, audit broken references, apply only a unique repair, rebuild, re-audit, verify ZIP structure/CRC, and validate the downloaded copy.
- The fixture includes one uniquely repairable missing resource and one ambiguous filename match; the test confirms ambiguity is left unchanged and accurately reported.
- Fixed a browser workflow integration bug: the post-repair comparison now calls the exported `EinkxtRepairReport.compare()` API rather than an undefined `compareAuditReports()` function.
- Added the optional `browser-test` dependency extra and a dedicated CI job for Playwright Chromium integration tests.

## Stage 3.32 — EPUB 2/3 navigation audit and Stage 3 closeout

- Added a local, read-only navigation audit for EPUB 3 `nav.xhtml` and EPUB 2 NCX.
- Checks nav manifest declarations, missing navigation documents, missing linked files, unresolved fragment IDs, malformed navigation XML, and XHTML destinations outside the spine.
- Handles same-document fragment links correctly; external links are excluded.
- Navigation findings are included in the browser audit report in Russian and English. No navigation links are automatically rewritten.
- Added a Chromium integration fixture with intentionally broken EPUB 3 and NCX targets plus a valid same-document fragment.
- Validation: 71 pytest tests passed; 17 Node tests passed; JavaScript syntax checks and Python compileall passed.

### Roadmap transition

Stage 3's browser EPUB audit/repair milestone is now closed for this iteration. The next **global stage is Stage 4: native text formats**, starting with TXT import/export and then full CommonMark/GFM Markdown support. Stage 4 will not be split into an endless chain of tiny numbered stages; changes will be grouped into meaningful implementation milestones and delivered with tests.


## Stage 4.1 — Native text formats: decoding and Markdown round-trip

- Started the Stage 4 global milestone for native TXT and Markdown adapters.
- TXT and Markdown import now share deterministic BOM-aware decoding for UTF-8, UTF-16 and UTF-32; automatic fallback tries strict UTF-8, Windows-1251, Windows-1252, then ISO-8859-1.
- Added explicit `encoding` override to `import_txt()` and `import_markdown()`; the selected codec is recorded in document properties.
- Added `line_mode="paragraphs"|"lines"` to TXT import, retaining paragraph mode as the default.
- Markdown GFM table alignment (left/center/right) is preserved by native export and round-trip tested.
- Updated roadmap and project version to 0.4.0.
- Validation: 76 pytest tests passed; Node.js ZIP/report tests, Python compileall, and JavaScript syntax checks passed.

## Stage 4.4 — TXT import controls in CLI and desktop UI

- Added validated shared conversion settings `txt_encoding` and `txt_line_mode`; settings serialize through the existing options JSON mechanism.
- Native TXT conversion now passes the selected decoding and line interpretation to the TXT importer. Native Markdown conversion also uses the selected input encoding.
- Added CLI flags `--txt-encoding` and `--txt-line-mode`; command-line values override preset and options JSON values.
- Added desktop controls for TXT/Markdown input encoding and TXT line handling, with Russian/English labels and persisted settings.
- Added regression coverage for option validation/serialization, native TXT-to-FB2 conversion with Windows-1251 and line-preserving mode, default paragraph joining, and CLI option propagation.
- Validation: 83 pytest tests, Node.js ZIP/report tests, Python compileall, JavaScript syntax checks, and ZIP integrity checks passed.


## Stage 4.5 — Preserve raw HTML in Markdown export

- Fixed a Markdown round-trip loss: unrecognized inline HTML elements were flattened to their text content during export.
- Markdown export now retains unknown inline HTML tags and their attributes, with HTML-safe attribute/text escaping and void-element serialization.
- Raw block HTML such as `<details>`/`<summary>` is retained instead of being flattened; attribute-bearing `div`/`section` nodes are serialized as HTML.
- Added regression tests for custom inline tags, attributes containing encoded ampersands, details/summary blocks, and repeated import/export.
- Validation: 85 pytest tests passed; Node.js tests, syntax checks, compileall and ZIP integrity checks passed.

## 0.4.9
- Added deterministic text encoding diagnostics for BOM, strict UTF-8, and legacy fallback selection.
- `--analyze` now supports TXT and Markdown input and reports selected encoding, detection method, confidence, warnings, and paragraph count.
- Added regression tests for encoding diagnostics and CLI JSON reports.


## Stage 4.11 — CommonMark/GFM semantic fixture audit

- Added a focused 24-case semantic regression suite covering core CommonMark block and inline constructs plus the enabled GFM extensions.
- Added `docs/MARKDOWN_CONFORMANCE.md` documenting parser dialect, tested feature matrix, source-format normalization, and known preservation boundaries.
- Explicitly documented that the full upstream CommonMark 0.31.2 and GFM 0.29-gfm conformance datasets have not yet been run; focused fixtures are not presented as full conformance.
- Validation: 116 pytest tests passed; Node.js ZIP/report tests and syntax checks passed.

## Stage 4.17 — Keep inferred TXT filename title out of text content

- TXT import continues to use the source filename as ebook title metadata, but now marks that title as inferred rather than source content.
- TXT and Markdown export no longer inject that inferred filename as a visible first line or heading, preventing TXT → TXT from duplicating the filename and TXT → Markdown from inventing a heading.
- Explicit titles from ebook metadata remain included in TXT export.
- Added regression tests for TXT → TXT and TXT → Markdown, plus explicit metadata title export.
- Validation: 138 pytest tests passed; 17 Node.js tests passed; Python compileall and JavaScript syntax checks passed.

## Stage 4.20 — Embed local Markdown image resources

- Markdown import resolves relative local image references and embeds the referenced bytes in the document resource collection.
- EPUB export can now package those image assets and rewrite the image reference to the EPUB resource path.
- Remote/data/absolute references are preserved without network access; missing local resources produce diagnostics.
- Added tests for space-containing asset paths and Markdown → EPUB → Markdown-model resource round-trip.

## Stage 4.22 — Markdown image resource export

- Markdown export copies referenced embedded image bytes into a sibling `<stem>_resources` folder and rewrites image references to relative paths.
- External and unresolved references are preserved; existing resource files are not overwritten and filename collisions receive hash-based suffixes.
- Added regression tests for copied image content, rewritten paths, remote image preservation, and collision handling.


## Stage 4.23 — Repeatable Markdown resource export

- Markdown image `src` rewriting now operates on a deep copy; the source `BookDocument` is not mutated.
- Exporting the same book to multiple output paths produces independent resource-folder paths.
- Local image query strings and fragments are retained after rewriting.
- Added regression test for repeated exports, source-model immutability, copied bytes, and query/fragment retention.
- Version: 0.4.22.

## Stage 4.24 — Markdown linked-resource export
- Markdown export now copies embedded downloadable resources referenced by local hyperlinks (for example PDF attachments) to the sibling resources directory and rewrites their hrefs.
- Query strings and fragments are retained; existing files are not overwritten and resource names are sanitized.
- Export continues to operate on a deep copy. External, unresolved, fragment-only, and internal HTML/XHTML document links are preserved.
- Added regression tests for linked-resource bytes, URL suffix preservation, model immutability, and exclusion of internal XHTML files.
- Validation: 154 Python tests passed.

## Stage 4.26 — Markdown ↔ EPUB/FB2 resource round-trip audit

- Markdown import now embeds relative local downloadable links (for example PDF attachments) as book resources, preserving URL query/fragment suffixes and enforcing the same source-directory boundary as local images.
- EPUB export maps resource references from both `href` and `src`; EPUB import normalizes manifest-resource links while leaving relative XHTML spine navigation intact for chapter-aware Markdown conversion.
- FB2 embedded `<image href="#binary-id">` nodes export as Markdown images with copied resource bytes.
- Added cross-format integration tests for Markdown → EPUB → Markdown downloadable-resource links, traversal/symlink protection, remote-link non-fetching, and FB2 image → Markdown → FB2 → Markdown binary preservation.
- Validation: 163 Python tests and 17 Node.js tests passed; compile and JavaScript syntax checks passed.
- Version: 0.4.25.


## Stage 4.39 — Markdown conformance report audit

- Added a validator for Stage 4.38 conformance report provenance, fixture fingerprints, upstream commit IDs, and reconciled totals.
- CI now audits and uploads the report plus an audit summary even when upstream conformance failures occur.
- No upstream conformance result is claimed without inspecting the CI artifact.
