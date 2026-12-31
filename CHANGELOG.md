## Stage 4.690 — Reader contents and persistent appearance

- Native Android semantic chapter contents, persistent reading preferences, optional volume-key navigation, safe pagination on tiny viewports, and desktop reading keyboard navigation.
- Synchronize version 0.4.690 and Android build 4690.

## Stage 4.689 — Android paged reader and editorial layout

- Viewport pagination with persistent text anchors, edge taps, horizontal swipes, center-tap reader controls, PDF gesture navigation, reading appearance options, and compact native converter and shelf styling.
- Synchronize version 0.4.689 and Android build 4689.

## Stage 4.688 — Native favorites and PDF shelf progress

- Add persistent favorites and favorites-only shelf filtering on Android/Desktop; distinguish PDF page progress from older text progress.
- Synchronize version 0.4.688 and Android build 4688.

## Stage 4.687 — Native on-demand PDF reading

- Add offline page-preserving PDF viewers and separate persisted page progress on Android and Desktop; Web remains conversion-only.
- Synchronize version 0.4.687 and Android build 4687.

## Stage 4.686 — Native reader bookmarks

- Add persistent section bookmarks, navigation and independent atomic reader-state storage on Android and Desktop.
- Synchronize version 0.4.686 and Android build 4686.

## Stage 4.685 — Native reader text search

- Add literal case-insensitive text search with excerpts and direct section navigation on Android and Desktop only.
- Make the converter-only browser regression fixture independent of Blob storage support in ephemeral WebKit contexts.
- Synchronize version 0.4.685 and Android build 4685.

## Stage 4.684 — Converter-only Web scope

- Remove the Web library, reader, and automatic book storage; keep the Android and Desktop libraries and reading roadmap. Retain the full Web conversion workflow and leave legacy browser library records untouched.
- Synchronize version 0.4.684 and Android build 4684.

## Stage 4.683 — Reader analyzer compatibility

- Resolve Android analyzer diagnostics in direct section navigation and its widget test.
- Synchronize version 0.4.683 and Android build 4683.

## Stage 4.682 — Reader navigation and text size

- Add direct section navigation and adjustable reader type size across Android, Web and Desktop.
- Synchronize version 0.4.682 and Android build 4682.

## Stage 4.681 — Library covers and shelf layouts

- Add bounded cover thumbnails and grid/list layouts on Android, Web and Desktop; update SAF regression assertions for independent library import.
- Synchronize version 0.4.681 and Android build 4681.

## Stage 4.680 — Desktop local library and reading

- Add independent local book storage, a library dialog, search, sorting, text reading, progress and optional conversion result copies in the Qt application.
- Synchronize version 0.4.680 and Android build 4680.

## Stage 4.679 — Resolve Android library analyzer findings

- Apply the repository Dart style rules to the new library and reader code.
- Synchronize version 0.4.679 and Android build 4679.

## Stage 4.678 — Browser-local library and reading

- Store selected books in IndexedDB, offer local reading with saved position, search, sorting and queue handoff, with optional automatic result copies.
- Synchronize version 0.4.678 and Android build 4678.

## Stage 4.677 — Android library and reading foundation

- Add app-private book copies, library navigation, search, basic text reading and persisted position; retain the existing conversion engine.
- Synchronize version 0.4.677 and Android build 4677.

## Stage 4.676 — Report changed image assets in engine comparisons

- List missing and added image hashes alongside image counts.
- Synchronize version 0.4.676 and Android build 4676.

## Stage 4.675 — Report metadata differences by field

- Compare all normalized metadata fields in engine reports and identify mismatches.
- Synchronize version 0.4.675 and Android build 4675.

## Stage 4.674 — Check rights in the public corpus

- Measure rights retention for formats that preserve book rights metadata.
- Synchronize version 0.4.674 and Android build 4674.

## Stage 4.673 — Repair Android FB3 rights import

- Place converted FB3 rights in the FictionBook description metadata read by Android.
- Synchronize version 0.4.673 and Android build 4673.

## Stage 4.672 — Verify rights through the conversion API

- Exercise rights inspection, editing and clearing through the native HTTP API.
- Synchronize version 0.4.672 and Android build 4672.

## Stage 4.671 — Android rights metadata edits

- Allow editing and clearing rights in Android EPUB and FictionBook exports.
- Synchronize version 0.4.671 and Android build 4671.

## Stage 4.670 — Browser rights edits

- Validate rights edits for EPUB and FictionBook and reject unsupported Kindle edits.
- Synchronize version 0.4.670 and Android build 4670.

## Stage 4.669 — Editable rights in native exports

- Support rights overrides and clearing for EPUB and FictionBook, and reject unsupported Kindle rights edits.
- Synchronize version 0.4.669 and Android build 4669.

## Stage 4.668 — Read legacy ODT rights

- Accept Dublin Core rights in existing ODT files alongside the project’s user-defined field.
- Synchronize version 0.4.668 and Android build 4668.

## Stage 4.667 — Android office rights

- Interoperate with native DOCX and ODT rights metadata on Android.
- Synchronize version 0.4.667 and Android build 4667.

## Stage 4.666 — Browser DOCX rights

- Preserve rights using interoperable DOCX custom properties and package relationships.
- Synchronize version 0.4.666 and Android build 4666.

## Stage 4.665 — Browser ODT rights

- Interoperate with native ODT rights metadata in the browser.
- Synchronize version 0.4.665 and Android build 4665.

## Stage 4.664 — Preserve office rights metadata

- Round-trip rights through DOCX custom properties and ODT user-defined metadata.
- Synchronize version 0.4.664 and Android build 4664.

## Stage 4.663 — Android Markdown rights

- Preserve rights metadata in offline Android Markdown and FictionBook conversions.
- Synchronize version 0.4.663 and Android build 4663.

## Stage 4.662 — Browser Markdown rights

- Preserve rights metadata between browser Markdown and FictionBook conversions.
- Synchronize version 0.4.662 and Android build 4662.

## Stage 4.661 — Preserve FictionBook rights

- Round-trip rights through FB2 custom metadata and FB3 description metadata.
- Synchronize version 0.4.661 and Android build 4661.

## Stage 4.660 — Preserve EPUB rights in Markdown

- Map Dublin Core rights into the native book model and Markdown front matter.
- Synchronize version 0.4.660 and Android build 4660.

## Stage 4.659 — Preserve tagged Android builds

- Keep Android artifact and emulator checks enabled for tag pushes as well as main and manual runs.
- Synchronize version 0.4.659 and Android build 4659.

## Stage 4.658 — Reduce validation branch build time

- Run Flutter tests on validation branches and retain APK builds and emulator smoke on main or manual dispatch.
- Synchronize version 0.4.658 and Android build 4658.

## Stage 4.657 — Verify deployed commit identity

- Publish build provenance and verify the Pages commit alongside the version.
- Synchronize version 0.4.657 and Android build 4657.

## Stage 4.656 — Verify the published web version

- Check the live Pages manifest and HTML after deployment with bounded retries.
- Synchronize version 0.4.656 and Android build 4656.

## Stage 4.655 — Portable Unicode Markdown metadata

- Escape YAML line separators in browser Markdown exports for native readers.
- Synchronize version 0.4.655 and Android build 4655.

## Stage 4.654 — Android Markdown metadata test boundaries

- Check that FB2 annotations remain in Markdown metadata and outside the reading body.
- Synchronize version 0.4.654 and Android build 4654.

## Stage 4.653 — Markdown metadata fidelity checks

- Measure retained metadata fields in Markdown corpus routes and report mismatches explicitly.
- Synchronize version 0.4.653 and Android build 4653.

## Stage 4.652 — Deployment evidence CLI regression coverage

- Exercise Pages evidence success, pending, mismatch and report overwrite protection through the readiness CLI.
- Synchronize version 0.4.652 and Android build 4652.

## Stage 4.651 — Retain visible Markdown titles

- Keep existing visible title and author lines alongside rich metadata after Android regression tests exposed the change.
- Synchronize version 0.4.651 and Android build 4651.

## Stage 4.650 — Corpus title provenance

- Report inferred filename titles as unchecked in corpus fidelity while retaining actual equality results.
- Synchronize version 0.4.650 and Android build 4650.

## Stage 4.649 — Rich metadata in Android Markdown exports

- Preserve book metadata in offline Android Markdown exports and add an EPUB round-trip test.
- Synchronize version 0.4.649 and Android build 4649.

## Stage 4.648 — Rich metadata in browser Markdown exports

- Preserve rich book metadata in browser Markdown exports from other formats.
- Synchronize version 0.4.648 and Android build 4648.

## Stage 4.647 — Rich metadata in native Markdown exports

- Preserve book metadata in native Markdown exports from other formats without adding synthetic title paragraphs.
- Synchronize version 0.4.647 and Android build 4647.

## Stage 4.646 — Pages deployment evidence

- Validate optional Pages deployment evidence against the candidate commit and main-branch push.
- Synchronize version 0.4.646 and Android build 4646.

## Stage 4.645 — Folded Markdown metadata blocks

- Support uniformly indented folded YAML metadata in Web and Android.
- Synchronize version 0.4.645 and Android build 4645.

## Stage 4.644 — Literal Markdown metadata blocks

- Read literal YAML metadata blocks in Web and Android while preserving internal line breaks.
- Synchronize version 0.4.644 and Android build 4644.

## Stage 4.643 — Markdown metadata comments

- Support trailing YAML comments in browser and Android metadata while retaining quoted hash characters.
- Synchronize version 0.4.643 and Android build 4643.

## Stage 4.642 — Portable Markdown metadata serialization

- Write native Markdown metadata as portable quoted YAML values for Web and Android.
- Synchronize version 0.4.642 and Android build 4642.

## Stage 4.641 — Reject ambiguous Markdown metadata

- Reject duplicate and complex YAML keys instead of silently overriding metadata.
- Synchronize version 0.4.641 and Android build 4641.

## Stage 4.640 — Browser Markdown metadata round trips

- Preserve recognized front matter when exporting browser Markdown.
- Synchronize version 0.4.640 and Android build 4640.

## Stage 4.639 — Inline Markdown metadata lists

- Accept plain and quoted YAML flow-list values in browser and Android Markdown metadata, including quoted commas. Retain malformed headers as text.
- Synchronize version 0.4.639 and Android build 4639.

## Stage 4.638 — Android Markdown metadata

- Read the browser-supported simple YAML front matter subset during offline Android import. Keep unsupported headers in the document body.
- Synchronize version 0.4.638 and Android build 4638.

## Stage 4.637 — Browser Markdown metadata

- Read simple YAML front matter in browser Markdown imports. Retain unsupported syntax as document text.
- Synchronize version 0.4.637 and Android build 4637.

## Stage 4.636 — Markdown book metadata

- Read bounded YAML front matter as native book metadata and preserve recognized fields on Markdown round trips. Reject tags, aliases and anchors.
- Restore distinct historical entries for Stages 4.630–4.634. Synchronize version 0.4.636 and Android build 4636.

## Stage 4.635 — Multiline FictionBook titles in PDF

- Preserve word boundaries between paragraphs in FictionBook titles when producing PDF headings and outlines. Add a regression test for native text validation.
- Synchronize version 0.4.635 and Android build 4635.

## Stage 4.634 — PDF outline heading positions

- Open PDF outline entries at the rendered heading position. Preserve the destination when a heading splits across pages.
- Verify exact coordinates in generated PDF. Synchronize version 0.4.634 and Android build 4634.

## Stage 4.633 — PDF outline corpus validation

- Check that every generated PDF outline entry resolves to an existing page in the pinned public corpus. Report outline counts and invalid destinations alongside link geometry.
- Synchronize version 0.4.633 and Android build 4633.

## Stage 4.632 — PDF document outline

- Add hierarchical PDF outline entries for source headings, linked to the pages where they are rendered. Normalize skipped heading levels and retain duplicate headings as separate entries.
- Test outline titles, hierarchy and page destinations on a narrow PDF. Synchronize version 0.4.632 and Android build 4632.

## Stage 4.631 — Native PDF inline code

- Render inline code with the available local monospace font, preserving escaped text and surrounding formatting. Fall back to the Unicode body font when no monospace font is available.
- Verify font selection and literal angle brackets in generated PDF. Synchronize version 0.4.631 and Android build 4631.

## Stage 4.630 — Native PDF source whitespace reflow

- Collapse ordinary XHTML line wrapping and indentation in reflowed PDF while retaining explicit line breaks and preformatted or verse whitespace.
- Add a regression test for mixed inline formatting and explicit breaks.

## Stage 4.629 — Compact native PDF margins and navigation geometry

- Use 15 mm margins on A5 and 10 mm on A6 for more usable text width on small e-ink readers; leave A4, Letter and Legal margins unchanged.
- Validate native internal PDF annotation rectangles and /XYZ target coordinates against their respective page bounds, in addition to page identity. Test intentionally invalid coordinates.
- Extend pinned public navigation coverage to Castle Rackrent on A6. With the same source and preceding-stage renderer, its A6 output falls from 377 to 222 pages, with all 101 internal links still valid.
- Synchronize version 0.4.629 and Android build 4629. Desktop releases remain deferred.

## Stage 4.628 — Native PDF preformatted text, quotes and verses

- Retain indentation, tabs (four spaces), repeated spaces and newlines in preformatted blocks with a local monospace font when available. Allow long lines to wrap on narrow page sizes.
- Preserve distinct paragraphs in block quotations, and indent ordinary quote text. Retain FictionBook verse line boundaries, stanza spacing and explicit empty lines, including equivalent exporter-tagged XHTML.
- Verify selectable text, quote paragraphs, indented code, long-line bounds and verse order. Exact CSS and mixed nested block layout are not reproduced.
- Synchronize version 0.4.628 and Android build 4628. Desktop releases remain deferred.

## Stage 4.627 — Title provenance and native PDF title deduplication

- Distinguish filename-inferred metadata from explicitly supplied titles in standalone HTML, DOCX, ODT, RTF and PDF imports. Keep filename fallback in document metadata without inserting it into native PDF or plain-text reading order.
- Suppress the extra PDF metadata title only when the first visible text block exactly matches it after whitespace/Unicode normalization. Retain the source heading, later duplicate headings and metadata; place the author line after the matching first title.
- Add regression tests for missing metadata, explicit title provenance and title/author reading order. Keep explicit metadata overrides supported.
- Synchronize version 0.4.627 and Android build 4627. Desktop releases remain deferred.

## Stage 4.626 — Native PDF inline typography

- Preserve semantic bold, italic, nested bold/italic, underline, strikeout, superscript and subscript in reflowed PDF, including FictionBook emphasis/strikethrough, mixed text, safe links and table cells.
- Register real regular, bold, italic and bold-italic variants from supported local Unicode font families; on minimal installations prefer available Unicode fonts to Latin-only variants.
- Generate balanced writer-owned markup even around image breaks; pass escaped source text without interpreting arbitrary markup or CSS.
- Test actual PDF font and text-rise operators, safe link annotations and balanced formatting. Original source styles and font choices are not reproduced.
- Synchronize version 0.4.626 and Android build 4626. Desktop releases remain deferred.

## Stage 4.625 — Native PDF list structure and HTML anchors

- Render ordered and unordered lists as distinct items with bounded nested indentation; preserve explicit start and item values, reversed numbering, alphabetic and Roman markers, and Markdown task states. Keep custom list markers visible without duplicate bullets.
- Preserve passive HTML IDs, legacy anchor names and safe list attributes while continuing to discard arbitrary inline CSS and event handlers.
- Verify navigation to list items, nested reading order and multipage list content. Original CSS layout is not reproduced.
- Synchronize version 0.4.625 and Android build 4625. Desktop releases remain deferred.

## Stage 4.624 — External EPUB notes in native PDF and safe note loading

- Render explicitly linked footnotes and endnotes outside the EPUB spine once in native PDF, including backlinks to every source reference. Preserve the source model, and respect the option to disable notes.
- Rebase unique note-descendant IDs and confirmed relative links, and avoid accidental links into the owner chapter. Reject ambiguous resources and duplicate note targets, oversized or malformed/deep XML, and unsafe internal destinations.
- Test shared note loading across Markdown, FB2, DOCX, ODT and PDF, including multiple references, disabled notes and malformed note resources.
- Synchronize version 0.4.624 and Android build 4624. Desktop releases remain deferred.

## Stage 4.623 — Native PDF internal navigation and note backlinks

- Map confirmed EPUB spine-local and cross-document fragment links to PDF page destinations, including chapter starts, FictionBook note targets and backlinks. Preserve the source model without renaming its IDs.
- Keep ambiguous, missing and table-cell targets as visible text rather than producing invalid or misleading PDF links. Underline clickable external and internal links for visibility.
- Verify navigation after paragraph splitting, duplicate IDs, encoded EPUB paths, empty anchors and linearized tables. Add pinned public EPUB-to-PDF destination coverage to the corpus workflow.
- Synchronize version 0.4.623 and Android build 4623. Desktop releases remain deferred.

## Stage 4.622 — Bilingual public beta user guides

- Add equivalent Russian and English quick-start guides covering installation, local/server conversion, compound archives, reader profiles, OCR, DRM, privacy, browser saving limitations and safe issue reporting.
- Link the guides directly from the project README and public beta checklist. Remove stale fixed latest-release wording and distinguish static browser processing from the self-hosted API.
- Test local documentation links and cross-language coverage of core topics. Real-device accessibility acceptance remains outstanding.
- Synchronize version 0.4.622 and Android build 4622. Desktop releases remain deferred.

## Stage 4.621 — Android offline routes and format selection

- Derive the Android file and folder input filters from the offline engine catalog, including MOBI, AZW, AZW3 and AZW8 and all compound FictionBook/EPUB aliases.
- Use one extension normalization for conversion, chapter analysis, metadata/image actions and EPUB audit/repair; structure analysis imports MOBI/KF8 rather than reading binary records as text.
- Make the on-device searchable PDF-to-PDF route selectable without an API connection, require enabled searchable output and supported auto/all OCR, and never silently substitute a server-reflowed PDF for that request.
- Synchronize version 0.4.621 and Android build 4621. Desktop releases remain deferred.

## Stage 4.620 — Native PDF external hyperlinks and inline breaks

- Preserve safe HTTP, HTTPS and mailto destinations as clickable PDF link annotations in paragraph text and table cells; preserve visible text for unsafe or unsupported internal and relative links.
- Validate destination schemes, hosts, credentials, port, percent encoding and control characters before generating annotations. Escape generated markup and retain inline line breaks.
- Verify annotated link destinations and extracted text, including Cyrillic paths, query parameters, malformed links and literal markup characters.
- Synchronize version 0.4.620 and Android build 4620. Desktop releases remain deferred.

## Stage 4.619 — Merged native PDF tables and beta VPS deferral

- Render horizontal and vertical merged text cells as wrapping grids; keep vertical spans together on a single page and use the readable linearized fallback if a grid cannot fit or is malformed.
- Verify extracted text and grid strokes, including invalid and oversized merged-cell cases. Inspect the pinned merged-cell DOCX reflow.
- Permit an explicit, reasoned deferral of independent VPS acceptance for beta; missing or failed evidence remains blocking, and packaged candidate checks remain required.
- Synchronize version 0.4.619 and Android build 4619. Desktop releases remain deferred.

## Stage 4.618 — VPS candidate authentication and served-version smoke

- Exercise real multipart conversion requests without the API key and with an incorrect key; require HTTP 401 before testing valid conversions.
- Verify the static web manifest version against the backend health version and expected candidate version.
- Require HTTPS for non-loopback smoke URLs and reject redirects so a test API key is not forwarded to a different origin.
- Synchronize version 0.4.618 and Android build 4618. Desktop releases remain deferred.

## Stage 4.617 — Native PDF text tables

- Render bounded rectangular text tables as readable grids with wrapping, Unicode cell text and repeated explicit header rows across pages.
- Retain the linearized fallback for merged or nested cells, image-containing tables, oversized rows and narrow pages.
- Verify table text and drawn grid lines through PDF extraction and inspect a pinned public DOCX reflow; the second merged-cell sample still uses the fallback.
- Synchronize version 0.4.617 and Android build 4617. Desktop releases remain deferred.

## Stage 4.616 — Native PDF raster illustrations and version audit

- Render embedded raster illustrations in native PDF reflow, including images nested in text paragraphs. Keep original text and image order outside linearized table rows.
- Constrain raster format, dimensions and aggregate encoded image size; never fetch external resources. Missing or unsupported images retain a text placeholder.
- Verify illustrated DOCX → EPUB → PDF with an independent fixture and visually inspect two pinned public DOCX reflows; table rows remain linearized.
- Require package version to derive from Stage and verify the README Android build number. Synchronize version 0.4.616 and Android build 4616. Desktop releases remain deferred.

## Stage 4.615 — PDF paragraph spacing recovery

- Recover paragraph breaks from repeated baseline spacing and unambiguous consecutive text lines in native PDF reflow, without dropping text or changing its order.
- Keep existing paragraph breaks and fall back for unsupported geometry or ambiguous text fragments.
- Visually compare both pages of the pinned public two-column PDF before and after reflow; retain footer text rather than removing it automatically.
- Synchronize version 0.4.615 and Android build 4615. Desktop releases remain deferred.

## Stage 4.614 — Android document-scoped KF8 anchors

- Preserve separately scoped duplicate IDs when flattening KF8 chapters into the offline Android model.
- Rewrite resolvable local and positional references to their correct renamed targets; do not guess when duplicate IDs occur within the same XHTML section.
- Add a two-chapter repeated-note-ID regression, including conversion to EPUB.
- Synchronize version 0.4.614 and Android build 4614. Desktop releases remain deferred.

## Stage 4.613 — Shared raster resources in Kindle combo files

- Recover missing KF8 raster resource slots from the validated legacy resource range before the combo boundary.
- Restore recognized cover records using relative resource indices without reopening or decoding legacy prose.
- Keep modern resources authoritative when both segments contain a record at the same relative index.
- Add native, browser and Android shared-cover/illustration checks; synchronize version 0.4.613 and Android build 4613. Desktop releases remain deferred.

## Stage 4.612 — KF8 combo and complete skeleton interoperability

- Prefer the modern KF8 segment when browser-local input contains a valid MOBI/KF8 combo; preserve the already-read source buffer.
- Reuse the validated PalmDB record snapshot for native MOBI-to-KF8 dispatch instead of reopening the file.
- Retain complete XHTML skeletons without inserted fragments across native, Web and offline Android readers.
- Add distinct legacy/modern content and complete-skeleton fixtures; synchronize version 0.4.612 and Android build 4612. Desktop releases remain deferred.

## Stage 4.611 — Android KF8 positional note links

- Encode resolvable local note references and backlinks as byte-accurate KF8 fragment positions in the offline Android writer.
- Restore position links to unambiguous element IDs when reading KF8 and retain semantic HTML notes, including repeated references, in EPUB conversion.
- Retain separate chapter fragments for books with notes; keep Unicode IDs and external hyperlinks intact.
- Add Android regression and native/KindleUnpack interoperability checks; synchronize version 0.4.611 and Android build 4611. Desktop releases remain deferred.

## Stage 4.610 — Multi-fragment KF8 reconstruction

- Use fragment table row IDs rather than sequence numbers for NCX and position destinations in native and browser imports; align Android NCX lookup.
- Defer synthetic navigation anchors until reconstruction is complete so later fragment insertion coordinates remain unchanged.
- Limit native reconstruction work and fragments per section; test a synthetic two-fragment skeleton, including non-ASCII and quoted markup boundaries in the existing suite.
- Refresh the native Kindle import scope documentation.
- Synchronize version 0.4.610 and Android build 4610. Desktop releases remain deferred.

## Stage 4.609 — Browser KF8 internal links

- Encode document-scoped links as byte-accurate KF8 fragment positions in browser-local exports.
- Restore internal destinations and backlinks when converting KF8 to EPUB; retain external URLs and Unicode anchors.
- Exercise duplicate IDs in separate spine documents, native import and independent KindleUnpack extraction.
- Synchronize version 0.4.609 and Android build 4609. Desktop releases remain deferred.

## Stage 4.608 — Native KF8 internal links

- Encode resolvable local and cross-document hyperlinks using KF8 fragment positions.
- Recover these targets in native imports and keep document-scoped IDs through EPUB export.
- Verify note references, backlinks and duplicate IDs with native round trips and KindleUnpack.
- Synchronize version 0.4.608 and Android build 4608. Desktop releases remain deferred.

## Stage 4.607 — Independent corpus extraction

- Verify selected public DOCX/PDF Kindle outputs with pinned KindleUnpack in CI.
- Keep native fidelity comparisons alongside external extraction checks.
- Synchronize version 0.4.607 and Android build 4607. Desktop releases remain deferred.

## Stage 4.606 — Kindle routes in public corpus

- Check MOBI6 and KF8 conversions of independent DOCX and two-column PDF samples.
- Include both cleanup settings in the existing public-corpus fidelity checks.
- Synchronize version 0.4.606 and Android build 4606. Desktop releases remain deferred.

## Stage 4.605 — Preserve source KF8 contents

- Retain source EPUB and KF8 navigation labels, hierarchy and valid element targets when TOC rebuilding is disabled.
- Restore non-heading navigation anchors in native and browser KF8 imports.
- Verify editorial labels and non-heading destinations with native, browser and KindleUnpack tests.
- Synchronize version 0.4.605 and Android build 4605. Desktop releases remain deferred.

## Stage 4.604 — Public corpus download resilience

- Pin the remaining mutable GitHub corpus URLs to verified commit revisions.
- Enable the existing immutable-revision CDN fallback for DOCX and PDF samples.
- Check raw GitHub corpus revisions in tests and synchronize version 0.4.604, Android build 4604.

## Stage 4.603 — Android KF8 heading navigation

- Write individual heading targets when Android exports a single KF8 section with multiple headings.
- Preserve existing IDs and calculate UTF-8 byte offsets for generated heading anchors.
- Check Android output with KindleUnpack in CI and synchronize version 0.4.603, Android build 4603.

## Stage 4.602 — Browser KF8 navigation import

- Restore individual KF8 navigation labels, levels and heading destinations in browser imports.
- Preserve heading IDs and remove temporary markers before exporting EPUB.
- Test KF8-to-EPUB navigation within one section and synchronize version 0.4.602, Android build 4602.

## Stage 4.601 — KF8 imported heading anchors

- Restore navigation anchors on the corresponding headings when importing KF8.
- Preserve existing heading IDs and retain the section-start fallback for other targets.
- Test multiple navigation entries within one section and synchronize version 0.4.601, Android build 4601.

## Stage 4.600 — KF8 heading navigation within a section

- Write byte-accurate KF8 navigation targets for individual headings in native and browser exports.
- Preserve existing heading IDs and generate collision-safe IDs for headings without one.
- Verify distinct navigation anchors using KindleUnpack, including Unicode and empty headings.
- Synchronize version 0.4.600 and Android build 4600. Desktop releases remain deferred.

## Stage 4.599 — Android multiple identifiers

- Preserve the ordered identifier list through EPUB, MOBI6 and KF8 imports and exports.
- Write separate EXTH identifier records without splitting identifier values.
- Test identifiers containing semicolons and native/Android interoperability.
- Synchronize version 0.4.599 and Android build 4599. Desktop releases remain deferred.

## Stage 4.598 — Multiple-author Kindle metadata

- Preserve all EPUB creators in the Android book model and metadata inspector.
- Write separate EXTH author records for Android MOBI6/KF8 and native KF8 exports.
- Test explicit metadata edits and EPUB/native/Android-to-Kindle conversion with two authors.
- Synchronize version 0.4.598 and Android build 4598. Desktop releases remain deferred.

## Stage 4.597 — MOBI6 image and header interoperability

- Write relative image indices, first-non-text records and explicit absent dictionary/NCX indices on all platforms.
- Read standard relative indices while retaining the legacy absolute-index fallback for older exports.
- Verify native, Android and browser MOBI6 outputs with KindleUnpack, including extracted images.
- Synchronize version 0.4.597 and Android build 4597. Desktop releases remain deferred.

## Stage 4.596 — KF8 external reader compatibility

- Write full INDX headers, fragment CNCX references and explicit absent-guide markers across native, Android and Web.
- Normalize NCX levels and write parent/child links for external readers.
- Verify native, Android and browser chapter fixtures with pinned KindleUnpack (mobi 0.4.1) in CI.
- Synchronize version 0.4.596 and Android build 4596. Desktop releases remain deferred.

## Stage 4.595 — KF8 XHTML and browser navigation

- Write namespace-qualified XHTML skeletons with escaped UTF-8 titles and byte-based fragment offsets.
- Correct browser UTF-8 fragment offsets, restore optional NCX headings, split large CNCX label pools, serialize XHTML fragments and bound reconstruction without argument spreading.
- Test XML parsing, Unicode titles and large browser fragments alongside native/Android round trips.
- Synchronize version 0.4.595 and Android build 4595. Desktop releases remain deferred.

## Stage 4.594 — Android KF8 navigation import

- Read bounded NCX/CNCX labels and use the first section label when its XHTML has no heading.
- Retain readable content when navigation is missing or malformed. Existing headings remain unchanged.
- Test Unicode labels, multiple CNCX records and damaged navigation.
- Synchronize version 0.4.594 and Android build 4594. Desktop releases remain deferred.

## Stage 4.593 — Android KF8 chapter navigation

- Write separate KF8 skeletons and NCX entries for up to 2,000 sections, with bounded Unicode CNCX label records.
- Preserve note references in a single XHTML section when cross-section Kindle links cannot be generated.
- Verify chapter labels and destinations through native/Android round trips, including large label pools.
- Synchronize version 0.4.593 and Android build 4593. Desktop releases remain deferred.

## Stage 4.592 — KF8 writer analyzer correction

- Use Dart interpolation for cover and embedded-image URIs.
- Synchronize version 0.4.592 and Android build 4592. Desktop releases remain deferred.

## Stage 4.591 — Offline Android standalone KF8 export

- Write basic unencrypted AZW3/AZW8 books with metadata, raster images and a cover locally.
- Check Android output with the native KF8 importer. This writer uses one XHTML section and does not generate an NCX table of contents.
- Synchronize version 0.4.591 and Android build 4591. Desktop releases remain deferred.

## Stage 4.590 — KF8 analyzer correction

- Add a block around the combo-boundary return flagged by Dart analysis.
- Synchronize version 0.4.590 and Android build 4590. Desktop releases remain deferred.

## Stage 4.589 — Android combo MOBI/KF8 import

- Locate the KF8 segment after a BOUNDARY record and read its relative indices without copying the input file.
- Verify standalone and combo KF8 conversion against native-generated fixtures.
- Synchronize version 0.4.589 and Android build 4589. Desktop releases remain deferred.

## Stage 4.588 — Offline Android standalone KF8 import

- Reconstruct bounded standalone KF8 skeleton and fragment flows on Android, preserving supported metadata and raster images.
- Verify native-generated AZW3 input through Android MOBI export and native reimport in CI. Combo books and DRM remain unsupported.
- Synchronize version 0.4.588 and Android build 4588. Desktop releases remain deferred.

## Stage 4.587 — Inline MOBI illustration interoperability

- Verify native-to-Android-to-native MOBI conversion preserves the cover and a separate inline illustration.
- Synchronize version 0.4.587 and Android build 4587. Desktop releases remain deferred.

## Stage 4.586 — MOBI cover round trip

- Read the EXTH cover record and retain validated cover images even when unreferenced in text.
- Test cover inspection and native/Android MOBI round trips in CI.
- Synchronize version 0.4.586 and Android build 4586. Desktop releases remain deferred.

## Stage 4.585 — MOBI writer analyzer corrections

- Use Dart interpolation for cover and record references and the output-name test.
- Synchronize version 0.4.585 and Android build 4585. Desktop releases remain deferred.

## Stage 4.584 — Offline Android MOBI6 export

- Write unencrypted MOBI6/AZW with bounded uncompressed text and image records.
- Preserve supported metadata and embedded raster images; add local output choices.
- Test local conversion and metadata round trips.
- Synchronize version 0.4.584 and Android build 4584. Desktop releases remain deferred.

## Stage 4.583 — Dart analyzer correction

- Remove a redundant nullable initialization flagged by Flutter analysis.
- Synchronize version 0.4.583 and Android build 4583. Desktop releases remain deferred.

## Stage 4.582 — Android HUFF/CDIC import

- Decode bounded HUFF/CDIC MOBI6 text locally, with dictionary and recursion limits.
- Add synthetic dictionary, recursion and full-package regression tests.
- Correct the EXTH regression to inspect the identifiers list returned by the metadata API.
- Synchronize version 0.4.582 and Android build 4582. Desktop releases remain deferred.

## Stage 4.581 — Android MOBI metadata

- Preserve EXTH publisher, description, identifiers, subjects and date in local MOBI6 import.
- Test metadata through an Android MOBI-to-EPUB conversion.
- Synchronize version 0.4.581 and Android build 4581. Desktop releases remain deferred.

## Stage 4.580 — PalmDOC test fixture correction

- Correct the overlapping back-reference fixture to encode three copied bytes.
- Synchronize version 0.4.580 and Android build 4580. Desktop releases remain deferred.

## Stage 4.579 — Offline Android MOBI6 input

- Import unencrypted MOBI6/AZW with uncompressed or PalmDOC text locally.
- Preserve title, author, language and supported embedded raster images.
- Reject unsupported compression, KF8 and DRM with an actionable error.
- Add parser and conversion regression tests. KF8 and MOBI output still require the optional server.
- Synchronize version 0.4.579 and Android build 4579. Desktop releases remain deferred.

## Stage 4.578 — Responsive Android output writes

- Serialize SAF output operations on a worker thread.
- Capture the selected destination when each save is requested.
- Clear revoked folder permissions only if the selection is still current.
- Synchronize version 0.4.578 and Android build 4578. Desktop releases remain deferred.

## Stage 4.577 — SAF regression contract correction

- Update the Python source contract to check the extracted bounded copy policy.
- Retain the Kotlin behavioral tests for byte fidelity and limits.
- Synchronize version 0.4.577 and Android build 4577. Desktop releases remain deferred.

## Stage 4.576 — Android SAF copy verification

- Share bounded stream copying for individual and folder document selections.
- Update aggregate queue accounting only after a successful copy.
- Test binary fidelity, write failures, limits and fingerprint compatibility with Dart.
- Synchronize version 0.4.576 and Android build 4576. Desktop releases remain deferred.

## Stage 4.575 — Android XML test fixtures

- Add the required DOCX content-types part to the nesting test.
- Store the ODT mimetype uncompressed as required by the importer.
- Synchronize version 0.4.575 and Android build 4575. Desktop releases remain deferred.

## Stage 4.574 — Browser PalmDB record views

- Read MOBI and KF8 records as views of the original byte buffer.
- Avoid copying every record when opening large PalmDB books.
- Retain the existing browser conversion and round-trip regression coverage.
- Synchronize version 0.4.574 and Android build 4574. Desktop releases remain deferred.

## Stage 4.573 — Browser KF8 source reuse

- Reuse the loaded MOBI bytes when dispatching to the KF8 reader.
- Reject oversized MOBI and AZW3 sources before reading them.
- Add a browser regression for single-read and size-limit behavior.
- Record the user's Android v0.4.566 installation, update and FB2.zip → EPUB confirmation.
- Synchronize version 0.4.573 and Android build 4573. Desktop releases remain deferred.

## Stage 4.572 — Browser source buffering limits

- Route ZIP, Office, EPUB and MOBI sources directly to their format readers.
- Reject oversized text, FB2, RTF and HTML before buffering in the browser.
- Add a browser regression for duplicate reads and oversized input.
- Synchronize version 0.4.572 and Android build 4572. Desktop releases remain deferred.

## Stage 4.571 — Office and FB3 archive snapshots

- Read DOCX and ODT through the bounded source snapshot.
- Stream the outer FB3 package without buffering the entire source.
- Test early physical-size rejection for all three formats.
- Synchronize version 0.4.571 and Android build 4571. Desktop releases remain deferred.

## Stage 4.570 — Bounded ZIP source snapshots

- Limit physical EPUB and FB2 ZIP inputs to 512 MiB and 256 MiB respectively.
- Read ZIP central directories through a snapshot that cannot grow during processing.
- Test source growth, normal ZIP reads and early oversized-input rejection.
- Synchronize version 0.4.570 and Android build 4570. Desktop releases remain deferred.

## Stage 4.569 — HTML nesting limits

- Bound native HTML and Markdown-rendered HTML trees before recursive model traversal.
- Apply the browser depth limit to sanitized HTML input.
- Add native and browser regression coverage for deeply nested markup.
- Synchronize version 0.4.569 and Android build 4569. Desktop releases remain deferred.

## Stage 4.568 — XML depth across document formats

- Bound native DOCX and ODT XML before recursive processing.
- Validate browser XML documents and Android EPUB/Office XML before recursive traversal.
- Add native, browser and Android depth regression tests.
- Synchronize version 0.4.568 and Android build 4568. Desktop releases remain deferred.

## Stage 4.567 — Native EPUB XML depth

- Validate XML nesting before recursive EPUB sanitization and model conversion.
- Apply the 256-level limit to package, chapter, navigation and SVG XML.
- Add regression tests for deeply nested XHTML and OPF metadata.
- Synchronize version 0.4.567 and Android build 4567. Desktop releases remain deferred.

## Stage 4.566 — FictionBook regression corrections

- Keep unreferenced Android notes out of main prose while preserving other auxiliary bodies.
- Fix the browser body-order test to distinguish content from generated chapter labels.
- Synchronize version 0.4.566 and Android build 4566. Desktop releases remain deferred.

## Stage 4.565 — Browser EPUB metadata

- Populate shared metadata fields when importing EPUB in the browser.
- Preserve authors, identifiers, subjects, description, publisher, date, rights and series in supported exports.
- Extend the EPUB to FB2 metadata round-trip regression.
- Synchronize version 0.4.565 and Android build 4565. Desktop releases remain deferred.

## Stage 4.564 — Embedded Android FictionBook notes

- Exclude indexed note targets from prose even when they occur in the main body.
- Test FB2 and FB3 conversion with an embedded note.
- Synchronize version 0.4.564 and Android build 4564. Desktop releases remain deferred.

## Stage 4.563 — Android FB2 genre round trips

- Mark the generated FB2 genre as a placeholder with zero match weight.
- Prevent placeholder genres from becoming subjects on repeated conversion.
- Extend the Android metadata round-trip regression test.
- Synchronize version 0.4.563 and Android build 4563. Desktop releases remain deferred.

## Stage 4.562 — FB2 metadata fidelity

- Read FB2 genres and date attributes in browser and Android imports.
- Preserve multiple Android authors and nickname-only authors.
- Write Android rights in the FB2 description and test metadata round trips.
- Synchronize version 0.4.562 and Android build 4562. Desktop releases remain deferred.

## Stage 4.561 — Browser FB2 metadata

- Read FB2 authors, annotation, keywords, publisher, date, identifier and series.
- Preserve rights in browser FB2 and EPUB exports.
- Add a browser metadata inspection and export regression test.
- Synchronize version 0.4.561 and Android build 4561. Desktop releases remain deferred.

## Stage 4.560 — FB3 body order and notes

- Preserve direct browser FB3 paragraphs around sections.
- Promote standard note references when importing native and browser FB3.
- Add mixed-body and semantic-note regression tests.
- Synchronize version 0.4.560 and Android build 4560. Desktop releases remain deferred.

## Stage 4.559 — Android auxiliary FB2 bodies

- Read all top-level FB2 bodies in source order on Android.
- Skip indexed note targets in auxiliary bodies to avoid duplicate notes.
- Test preservation of unreferenced auxiliary text.
- Synchronize version 0.4.559 and Android build 4559. Desktop releases remain deferred.

## Stage 4.558 — FB3 note bodies

- Preserve all FB2 bodies in browser and Android FB3 exports.
- Add regression tests for note text in the exported FB3 body.
- Synchronize version 0.4.558 and Android build 4558. Desktop releases remain deferred.

## Stage 4.557 — FictionBook root validation

- Reject non-FictionBook XML in browser and Android FB2 imports.
- Check browser depth before metadata traversal and bound traversal memory.
- Use an iterator stack for Android XML depth validation.
- Add browser and Android root validation tests.
- Synchronize version 0.4.557 and Android build 4557. Desktop releases remain deferred.

## Stage 4.556 — Android FB2 body ordering

- Preserve direct FB2 paragraphs before, between and after sections in Android exports.
- Add an Android regression test for mixed body content and binary exclusion.
- Synchronize version 0.4.556 and Android build 4556. Desktop releases remain deferred.

## Stage 4.555 — Browser FB2 body ordering

- Preserve paragraphs outside sections in their original reading order.
- Exclude metadata and binary payloads from the fallback body text.
- Add a browser regression test for mixed direct paragraphs and sections.
- Fix Dart analyzer interpolation in the XML depth test.
- Synchronize version 0.4.555 and Android build 4555. Desktop releases remain deferred.

## Stage 4.554 — FB3 cover export

- Write explicit cover relationships in native, browser and Android FB3 exports.
- Include cover-only images and reuse image relationships for repeated references.
- Correct browser FB2 cover lookup to search inside the cover page.
- Add native, browser and Android cover round-trip tests.
- Fix Dart analyzer findings in the XML depth regression test.
- Synchronize version 0.4.554 and Android build 4554. Desktop releases remain deferred.

## Stage 4.553 — Cross-platform FictionBook XML depth

- Check FB2 and FB3 XML nesting before recursive browser and Android processing.
- Use the same 256-level limit as native imports.
- Correct Dart analyzer findings in the FB3 media-type and image handling code.
- Add browser and Flutter regression tests.
- Synchronize version 0.4.553 and Android build 4553. Desktop releases remain deferred.

## Stage 4.552 — FictionBook XML nesting limits

- Validate XML depth iteratively before native FB2 and FB3 recursive processing.
- Reject inputs deeper than 256 levels with a format-specific error.
- Add regression tests for deeply nested FB2 and FB3 documents.
- Synchronize version 0.4.552 and Android build 4552. Desktop releases remain deferred.

## Stage 4.551 — FB3 declared image media types

- Read OPC content type overrides and defaults for native and Android FB3 images.
- Reuse native image bytes for repeated relationships to the same part.
- Test cover images with a nonstandard filename extension.
- Synchronize version 0.4.551 and Android build 4551. Desktop releases remain deferred.

## Stage 4.550 — Android FB3 cover preservation

- Resolve the FB3 cover relationship even when the image is absent from the body.
- Reuse embedded images for repeated references and enforce the existing image limits.
- Add an Android regression test for cover-only images.
- Synchronize version 0.4.550 and Android build 4550. Desktop releases remain deferred.

## Stage 4.549 — FB3 relationship ambiguity checks

- Reject multiple internal Book or body relationships in native, browser and Android imports.
- Match the relationship type by its final component.
- Add browser and Android regression coverage.
- Synchronize version 0.4.549 and Android build 4549. Desktop releases remain deferred.

## Stage 4.548 — FB3 cover relationships

- Identify native FB3 covers from the description's cover relation regardless of image filename.
- Retain the conventional cover filename fallback for packages without a cover relation.
- Verify EPUB cover metadata when the FB3 cover is named frontispiece.png.
- Synchronize version 0.4.548 and Android build 4548. Desktop releases remain deferred.

## Stage 4.547 — Relocated FB3 package parts

- Resolve the native FB3 description from the package Book relationship.
- Resolve body and image relationships relative to the actual relocated parts.
- Reject ambiguous Book and body relationships and test a relocated package.
- Synchronize version 0.4.547 and Android build 4547. Desktop releases remain deferred.

## Stage 4.546 — FB2 resource validation across platforms

- Reject duplicate FB2 binary IDs in browser and offline Android imports.
- Prevent distinct browser FB2 image IDs from colliding after filename sanitization.
- Add browser and Flutter regression tests.
- Synchronize version 0.4.546 and Android build 4546. Desktop releases remain deferred.

## Stage 4.545 — FB2 resource identity

- Reject duplicate binary IDs instead of silently replacing earlier resources.
- Test the same validation for plain and ZIP-compressed FB2.
- Synchronize version 0.4.545 and Android build 4545. Desktop releases remain deferred.

## Stage 4.544 — Candidate checksum filename validation

- Reject unlisted files whose names differ only by case from a listed file or SHA256SUMS.
- Cover case-variant entries in checksum verification tests.
- Synchronize version 0.4.544 and Android build 4544. Desktop releases remain deferred.

## Stage 4.543 — In-memory FB2 ZIP import

- Parse the validated FB2 ZIP member directly from bounded bytes.
- Avoid reopening an open temporary file, which can fail on Windows.
- Bound plain FB2 reads even if the file grows after its size check.
- Test archive import and XML and size validation.
- Synchronize version 0.4.543 and Android build 4543. Desktop releases remain deferred.

## Stage 4.542 — Candidate workflow evidence

- Accept an exported GitHub Actions run attempt in the release readiness assessment.
- Match repository, source commit, workflow path, run ID and attempt to the candidate manifest.
- Keep unfinished runs pending and failed runs blocked. Manual acceptance remains separate.
- Synchronize version 0.4.542 and Android build 4542. Desktop releases remain deferred.

## Stage 4.541 — Packaged FictionBook ZIP smoke tests

- Exercise FB3 ZIP creation and conversion to EPUB through the packaged HTTP API.
- Check that malformed FB3 ZIP inputs return a validation error.
- Test the smoke script against the real API application in the local test suite.
- Synchronize version 0.4.541 and Android build 4541. Desktop releases remain deferred.

## Stage 4.540 — API cleanup and corpus downloads

- Clean up upload and response temporary files when a request is canceled or sending fails.
- Retry pinned raw GitHub corpus sources through a second CDN after transient failures. Source hashes remain mandatory.
- Add regression tests for cancellation and download fallback.
- Synchronize version 0.4.540 and Android build 4540. Desktop releases remain deferred.

## Stage 4.539 — Release acceptance assessment

- Add a commit-bound acceptance checklist and an offline candidate readiness assessment.
- Verify candidate checksums and structure before evaluating recorded evidence.
- Keep the owner-deferred Android installation check visible and document assessment limitations.
- Synchronize version 0.4.539 and Android build 4539. Desktop releases remain deferred.

## Stage 4.538 — Beta candidate provenance

- Include a versioned candidate manifest with the source commit, Android build and GitHub Actions run in Android/VPS candidate artifacts.
- Validate the manifest against the candidate version and include it in SHA256SUMS.
- Document the limits of checksum and provenance verification.
- Synchronize version 0.4.538 and Android build 4538. Desktop releases remain deferred.

## Stage 4.537 — OpenDocument list headers and item styles

- Preserve unnumbered list headers and per-item list style overrides in native and Web ODT conversion.
- Apply item styles in DOCX export and Android ODT import.
- Add regression coverage for headers, numbering starts and style overrides.
- Synchronize version 0.4.537 and Android build 4537. Desktop releases remain deferred.

## Stage 4.536 — DOCX nested lists and continuation paragraphs

- Preserve the order of paragraphs, nested lists and tables within native DOCX list items.
- Restore nested lists with distinct numbering instances in native and Web imports.
- Reattach directly indented continuation paragraphs to their list items and preserve their indentation on export.
- Add native and browser regression coverage. Synchronize version 0.4.536 and Android build 4536. Desktop releases remain deferred.

## Stage 4.535 — DOCX list export and package interoperability

- Preserve ordered-list formats, starts, restarts and nested levels in native and Web DOCX exports.
- Write default package namespaces for content types and relationships so LibreOffice can open native DOCX files.
- Correct the Android analyzer warning in ODT continuation handling.
- Add native, browser and LibreOffice list regression tests.
- Synchronize version 0.4.535 and Android build 4535. Desktop releases remain deferred.

## Stage 4.534 — Continued OpenDocument lists

- Preserve explicit and style-based list continuation in native, Web and Android ODT imports.
- Serialize browser ODT list items and their starting values as semantic ODF elements.
- Add regression fixtures for independent lists, nested levels, referenced continuations and item overrides.
- Synchronize version 0.4.534 and Android build 4534. Desktop releases remain deferred.

## Stage 4.533 — OpenDocument ordered lists

- Preserve decimal, alphabetic and Roman ODT list formats, starts and item overrides in native and Web conversion.
- Read list definitions by style rather than relying on style names.
- Preserve nested list blocks and add native, browser and Android regression coverage.
- Synchronize version 0.4.533 and Android build 4533. Desktop releases remain deferred.

## Stage 4.532 — ODF note reference classes

- Write the note class on repeated ODT references in native, Web and Android exports.
- Verify footnote and endnote reference classes through LibreOffice resaves.
- Synchronize version 0.4.532 and Android build 4532. Desktop releases remain deferred.

## Stage 4.531 — LibreOffice custom note interoperability

- Verify footnote and endnote custom labels through a Writer resave.
- Cover Unicode and numeric custom labels and repeated note references.
- Synchronize version 0.4.531 and Android build 4531. Desktop releases remain deferred.

## Stage 4.530 — Android citation test correction

- Update the Android regression assertion to include the ODF custom citation label attribute.
- Synchronize version 0.4.530 and Android build 4530. Desktop releases remain deferred.

## Stage 4.529 — OpenDocument custom citation labels

- Preserve the ODF text:label attribute for custom note citations across native, Web and Android conversion.
- Keep automatic numbering for notes without an explicit custom label.
- Cover custom labels and repeated references in regression tests.
- Synchronize version 0.4.529 and Android build 4529. Desktop releases remain deferred.

## Stage 4.528 — custom OpenDocument note citations

- Preserve custom ODT note citations and repeated reference labels in native and browser conversions.
- Verify escaped citation text with native and browser regression tests.
- Extend optional LibreOffice checks to reimport a Writer-resaved ODT.
- Synchronize version 0.4.528 and Android build 4528. Desktop releases remain deferred.

## Stage 4.527 — valid OpenDocument note blocks

- Wrap bare text and inline markup in paragraphs inside native and browser ODT note bodies.
- Preserve mixed inline content and subsequent paragraphs in linked notes.
- Add native and browser regression checks for ODF note-body structure.
- Add an optional LibreOffice interoperability test using an isolated profile.
- Synchronize version 0.4.527 and Android build 4527. Desktop releases remain deferred.

## Stage 4.526 — OpenDocument notes

- Import and export ODT footnotes and endnotes as native note elements in Desktop, Web and Android.
- Preserve repeated references through ODF note references and retain formatted note bodies.
- Materialize linked EPUB notes outside the spine for ODT export and keep unreferenced notes readable.
- Synchronize version 0.4.526 and Android build 4526. Desktop releases remain deferred.

## Stage 4.525 — browser FictionBook and Word note round trips

- Materialize linked non-spine EPUB notes before native and browser FB2 and DOCX exports.
- Preserve native Word note references through nested superscript wrappers.
- Preserve shared references, formatted note bodies, images and backlinks.
- Write image and hyperlink relationships for native Word note parts.
- Resolve unique cross-section note IDs in single-document Markdown exports.
- Synchronize version 0.4.525 and Android build 4525. Desktop releases remain deferred.

## Stage 4.524 — EPUB notes in FictionBook exports

- Materialize explicitly linked non-spine EPUB notes before native FB2 export.
- Recognize role-based footnotes, endnotes and backlinks when writing FictionBook.
- Reuse the external-note resolver for Markdown and FB2 without modifying the source book.
- Synchronize version 0.4.524 and Android build 4524. Desktop releases remain deferred.

## Stage 4.523 — browser external EPUB notes

- Resolve explicitly linked notes from local non-spine XHTML resources in Markdown exports.
- Decode percent-encoded note fragments and preserve formatted note text.
- Test shared notes across chapters without retaining backlinks.
- Synchronize version 0.4.523 and Android build 4523. Desktop releases remain deferred.

## Stage 4.522 — native external EPUB notes

- Resolve explicitly linked semantic notes from non-spine EPUB resources for Markdown export.
- Keep Android EPUB note indexing separate from the archive used for content extraction.
- Preserve shared note references across chapters and omit backlinks.
- Retain surrounding text when removing note navigation links.
- Synchronize version 0.4.522 and Android build 4522. Desktop releases remain deferred.

## Stage 4.521 — Android external note documents

- Resolve explicitly linked EPUB note documents outside the spine without fetching external resources.
- Correct Dart analyzer control-flow warnings from Stage 4.520.
- Preserve surrounding text when removing native Markdown note backlinks.
- Synchronize version 0.4.521 and Android build 4521. Desktop releases remain deferred.

## Stage 4.520 — native semantic Markdown notes

- Export explicitly linked native EPUB and FB2 notes as named Markdown footnotes.
- Preserve repeated references and remove navigation backlinks from definitions.
- Restore Android EPUB note targets across spine documents and fix cross-chapter note links.
- Normalize XML indentation in Markdown prose while retaining code whitespace.
- Synchronize version 0.4.520 and Android build 4520. Desktop releases remain deferred.

## Stage 4.519 — Android FB2 helper scope

- Move the FB2 backlink filtering helper into the FB2 importer.
- Synchronize version 0.4.519 and Android build 4519. Desktop releases remain deferred.

## Stage 4.518 — Android Markdown notes

- Import named Markdown footnotes on Android using the Markdown inline parser.
- Export note references and definitions to Markdown, including repeated references.
- Leave fenced code definitions literal and cover the EPUB and Markdown paths in tests.
- Synchronize version 0.4.518 and Android build 4518. Desktop releases remain deferred.

## Stage 4.517 — standard FictionBook notes

- Recognize standard FB2 note links targeting sections or paragraphs.
- Preserve referenced notes and recognize backlinks in native, browser and Android conversion.
- Add regression tests for section and paragraph targets and repeated references.
- Synchronize version 0.4.517 and Android build 4517. Desktop releases remain deferred.

## Stage 4.516 — portable Markdown images

- Embed local raster images in browser Markdown exports without fetching remote resources.
- Materialize inline raster images as EPUB resources before conversion.
- Test image bytes through HTML, EPUB and Markdown round trips.
- Synchronize version 0.4.516 and Android build 4516. Desktop releases remain deferred.

## Stage 4.515 — semantic notes in Markdown exports

- Export referenced HTML, EPUB and Office footnotes and endnotes as named Markdown notes.
- Preserve repeated references and formatted note bodies while removing navigation backlinks.
- Keep unreferenced note text in the document body.
- Preserve Markdown link destinations, titles and image alt text on export.
- Synchronize version 0.4.515 and Android build 4515. Desktop releases remain deferred.

## Stage 4.514 — browser Markdown URL filtering

- Restrict Markdown links to supported URL schemes and raster data images.
- Prevent rejected nested URLs from becoming unrelated automatic links.
- Preserve distinct footnote labels and cross-chapter references in Markdown exports.
- Add browser regression coverage for unsafe schemes and multi-chapter notes.
- Synchronize version 0.4.514 and Android build 4514. Desktop releases remain deferred.

## Stage 4.513 — browser Markdown notes and tasks

- Add offline Markdown footnotes and task lists to browser conversion.
- Preserve task state and footnote labels through EPUB 2/3 and Markdown round trips.
- Pin and package the footnote plugin with its license and integrity checks.
- Synchronize version 0.4.513 and Android build 4513. Desktop releases remain deferred.

## Stage 4.512 — bundled browser Markdown parser

- Replace the browser's custom Markdown parser with a pinned offline markdown-it bundle.
- Cover reference links, nested emphasis, setext headings and unsafe link handling.
- Include licenses and verify bundle integrity and package inclusion.
- Synchronize version 0.4.512 and Android build 4512. Desktop releases remain deferred.

## Stage 4.511 — preview and Markdown fidelity

- Reuse conversion importers and source options for chapter previews.
- Preserve literal Markdown punctuation, inline code delimiters and hard breaks in the browser.
- Add browser round-trip and preview option regression tests.
- Synchronize version 0.4.511 and Android build 4511. Desktop releases remain deferred.

## Stage 4.510 — bounded server book operations

- Run metadata, previews, EPUB audits, repair and verification off the API event loop.
- Share conversion capacity across expensive book operations and document HTTP 503 behavior.
- Validate EPUB archive limits before CRC checks and fix approved repair source handling.
- Synchronize version 0.4.510 and Android build 4510. Desktop releases remain deferred.

## Stage 4.509 — long Unicode upload names

- Preserve compound ebook extensions when bounding UTF-8 filenames in the API.
- Test conversion of long Cyrillic archive names and update SAF policy source checks.
- Synchronize version 0.4.509 and Android build 4509. Desktop releases remain deferred.

## Stage 4.508 — Android document selection diagnostics

- Accept supported compound ebook names from provider URI segments when display names are missing.
- Report unsupported selections separately from document read failures.
- Cover SAF name resolution and import errors with Kotlin and Dart tests.
- Synchronize version 0.4.508 and Android build 4508. Desktop releases remain deferred.

## Stage 4.507 — Markdown block preservation

- Preserve literal blank lines in native Markdown code blocks.
- Respect fence length and language in browser Markdown conversion.
- Preserve nested lists, ordered-list starts and table alignment in browser Markdown.
- Synchronize version 0.4.507 and Android build 4507. Desktop releases remain deferred.

## Stage 4.506 — corpus tool import compatibility

- Support both package imports in tests and direct command-line execution.
- Add an import regression test for all corpus tools.
- Synchronize version 0.4.506 and Android build 4506. Desktop releases remain deferred.

## Stage 4.505 — resilient public corpus downloads

- Retry transient HTTP and interrupted-download failures with bounded backoff.
- Reset partial downloads before retrying and retain pinned SHA-256 verification.
- Synchronize version 0.4.505 and Android build 4505. Desktop releases remain deferred.

## Stage 4.504 — explicit public corpus CI

- Allow a full public corpus run from an explicitly marked main commit.
- Keep manual dispatch and skip ordinary pushes.
- Synchronize version 0.4.504 and Android build 4504. Desktop releases remain deferred.

## Stage 4.503 — explicit candidate CI dispatch

- Allow a signed Android and VPS candidate build from an explicitly marked main commit.
- Keep ordinary pushes free of candidate builds and retain manual dispatch.
- Synchronize version 0.4.503 and Android build 4503. Desktop releases remain deferred.

## Stage 4.502 — optional corpus diagnostics

- Include optional conversion failures and their details in the combined corpus summary.
- Keep diagnostic failures separate from required acceptance checks.
- Synchronize version 0.4.502 and Android build 4502. Desktop releases remain deferred.

## Stage 4.501 — KFX output validation

- Reject KFX exports with substantial extracted text loss.
- Normalize generated XHTML for any registered namespace prefix.
- Synchronize version 0.4.501 and Android build 4501. Desktop releases remain deferred.

## Stage 4.500 — KFX XHTML parsing

- Normalize generated XHTML namespace prefixes for the ebook-rs adapter.
- Prevent metadata titles from leaking into KFX body text.
- Retry pinned Android OCR downloads through the GitHub blob API and cache verified models in CI.
- Synchronize version 0.4.500 and Android build 4500. Desktop releases remain deferred.

## Stage 4.499 — inferred titles in PDF exports

- Keep filename-derived titles in PDF metadata without inserting them into body text.
- Mark Markdown filename titles as inferred and clear that flag when explicitly edited.
- Synchronize version 0.4.499 and Android build 4499. Desktop releases remain deferred.

## Stage 4.498 — malformed resource audit recovery

- Report malformed resource URLs in content and CSS without aborting audits.
- Exclude malformed URLs from repair suggestions and preserve invalid manifest entries during pruning.
- Synchronize version 0.4.498 and Android build 4498. Desktop releases remain deferred.

## Stage 4.497 — malformed link export recovery

- Preserve readable text when malformed URLs cannot become Office hyperlinks.
- Continue ebook exports and HTML image import when URL authorities are malformed.
- Synchronize version 0.4.497 and Android build 4497. Desktop releases remain deferred.

## Stage 4.496 — malformed URL handling

- Remove malformed EPUB link attributes with diagnostics.
- Keep navigation audits and EPUB export usable when links contain invalid URL authorities.
- Synchronize version 0.4.496 and Android build 4496. Desktop releases remain deferred.

## Stage 4.495 — combined public corpus acceptance

- Summarize the native, extended, navigation and browser corpus reports.
- Reject missing books, incomplete routes and failed required checks.
- Upload the summary with individual reports in the public corpus workflow.
- Synchronize version 0.4.495 and Android build 4495. Desktop releases remain deferred.

## Stage 4.494 — PDF extraction compatibility

- Compare non-whitespace characters when validating reordered PDF columns.
- Handle pypdf versions that concatenate adjacent text fragments without spaces.
- Add a regression test for concatenated fragments.
- Synchronize version 0.4.494 and Android build 4494. Desktop releases remain deferred.

## Stage 4.493 — conservative PDF column reordering

- Accept two-column PDF reordering only when it preserves every extracted word.
- Fall back to the original extraction when PDF visitors omit text.
- Decode URL fragments and namespace prefixes in conversion link diagnostics.
- Synchronize version 0.4.493 and Android build 4493. Desktop releases remain deferred.

## Stage 4.492 — conversion link diagnostics

- Compare link target strings and report added and removed examples.
- Count unresolved fragment-only links in each imported book.
- Document limitations of link comparisons across rewritten document paths.
- Synchronize version 0.4.492 and Android build 4492. Desktop releases remain deferred.

## Stage 4.491 — Android DOCX style reload fix

- Reuse the parsed Word styles part for language and outline detection.
- Avoid reading a cleared ZIP entry twice during Android DOCX import.
- Synchronize version 0.4.491 and Android build 4491. Desktop releases remain deferred.

## Stage 4.490 — portable candidate checksum verification

- Ship a Python checksum verifier alongside Android and VPS candidate assets.
- Verify all listed files and reject unlisted entries during candidate packaging.
- Document cross-platform verification and the limits of unsigned checksums.
- Synchronize version 0.4.490 and Android build 4490. Desktop releases remain deferred.

## Stage 4.489 — Android DOCX outline styles

- Resolve custom Word paragraph outlines through inherited styles on Android.
- Honor direct outline overrides and terminate cyclic style chains.
- Add a Flutter regression test for inherited headings and body overrides.
- Synchronize version 0.4.489 and Android build 4489. Desktop releases remain deferred.

## Stage 4.488 — DOCX inherited text formatting

- Preserve inherited Word paragraph and character formatting in native and browser imports.
- Honor explicit formatting off and baseline settings, including inherited heading levels in Web.
- Ignore XML indentation between Word elements and cover style cycles in regression tests.
- Synchronize version 0.4.488 and Android build 4488. Desktop releases remain deferred.

## Stage 4.487 — DOCX outline styles

- Resolve DOCX paragraph outline levels through custom style inheritance.
- Honor direct outline overrides, including body text, and handle cyclic styles.
- Synchronize version 0.4.487 and Android build 4487. Desktop releases remain deferred.

## Stage 4.486 — independent document review

- Add hash-pinned independent DOCX and two-column PDF samples to the extended corpus.
- Recover clear standalone bold PDF headings in native text import.
- Generate local source/reflow PDF previews for visual inspection.
- Synchronize version 0.4.486 and Android build 4486. Desktop releases remain deferred.

## Stage 4.485 — beta acceptance coverage

- Test native storage failures and recovery across a 120-book library.
- Exercise folder import, keyboard labels and simulated quota recovery in the browser matrix.
- Add independently generated DOCX/PDF fixtures and HTTPS reverse-proxy candidate smoke checks.
- Synchronize version 0.4.485 and Android build 4485. Desktop releases remain deferred.

## Stage 4.484 — server failure recovery

- Explain server capacity and upload-limit errors in the browser.
- Clear rejected credentials and stop a batch before subsequent books switch conversion routes.
- Test busy and unauthorized responses in a real browser.
- Synchronize version 0.4.484 and Android build 4484. Desktop releases remain deferred.

## Stage 4.483 — protected self-hosted web access

- Add in-memory API-key entry and disconnect for protected self-hosted web deployments.
- Restrict key transport to HTTPS or loopback and same-origin API endpoints.
- Verify authenticated conversion in a real browser against the native API.
- Synchronize version 0.4.483 and Android build 4483. Desktop releases remain deferred.

## Stage 4.482 — streaming upload limits

- Bound multipart request streams before parsing, including requests without Content-Length.
- Reject negative Content-Length and add chunked-upload regression coverage.
- Synchronize version 0.4.482 and Android build 4482. Desktop releases remain deferred.

## Stage 4.481 — VPS conversion capacity

- Run conversions outside the API event loop with a bounded per-process concurrency limit.
- Return HTTP 503 and Retry-After when conversion slots are busy.
- Synchronize version 0.4.481 and Android build 4481. Desktop releases remain deferred.

## Stage 4.480 — VPS candidate verification

- Exercise the exact packaged VPS archive with Docker Compose and HTTP conversion checks.
- Reject unsafe, duplicate, damaged and credential-bearing archive entries.
- Synchronize version 0.4.480 and Android build 4480. Desktop releases remain deferred.

## Stage 4.479 — Android package version metadata

- Bind the Android Gradle version name and code to Flutter’s synchronized version.
- Verify the production APK metadata in the candidate workflow.
- Synchronize version 0.4.479 and Android build 4479. Desktop releases remain deferred.

## Stage 4.478 — candidate APK verification diagnostics

- Verify candidate APK signatures and package metadata with explicit failure messages.
- Synchronize version 0.4.478 and Android build 4478. Desktop releases remain deferred.

## Stage 4.477 — PDF table text preservation

- Preserve table cell text and mixed inline content in native reflowed PDF exports.
- Add a conversion regression covering headers, inline text and multiple cell paragraphs.
- Synchronize version 0.4.477 and Android build 4477. Desktop releases remain deferred.

## Stage 4.476 — beta candidate preparation

- Export explicitly marked browser footnotes and endnotes as native Word note parts.
- Keep HTML head metadata out of book text and validate DOCX text at block boundaries.
- Add local engine comparison and an opt-in production-signed Android/VPS candidate workflow with checksums.
- Synchronize version 0.4.476 and Android build 4476. Desktop releases remain deferred.

## Stage 4.475 — Android document replacement recovery

- Restore the previous SAF document when a provider throws during replacement.
- Report the backup filename if restoration also fails. Cover provider failures with JVM tests.
- Synchronize version 0.4.475 and Android build 4475. Desktop releases remain deferred.

## Stage 4.474 — Android table headers and links

- Preserve FictionBook header cells through HTML, EPUB and FictionBook exports, and repeat header rows in Word.
- Expand links inside table cells to readable destinations in Office exports.
- Synchronize version 0.4.474 and Android build 4474. Desktop releases remain deferred.

## Stage 4.473 — Android FictionBook tables

- Preserve table cell spans when importing and exporting FB2/FB3 on Android and when exporting DOCX tables to FictionBook.
- Flatten nested tables inside FictionBook cells to readable inline text, as required by the FB2 cell schema.
- Synchronize version 0.4.473 and Android build 4473. Desktop releases remain deferred.

## Stage 4.472 — batch test checkpoint fix

- Update the source guard to check bounded list slicing used by the batch runner.
- Synchronize version 0.4.472 and Android build 4472. Desktop releases remain deferred.

## Stage 4.471 — large Android batch resumption

- Use direct list slices for batch scheduling.
- Test cancellation and resumption of a 1,000-book queue without duplicates.
- Synchronize version 0.4.471 and Android build 4471. Desktop releases remain deferred.

## Stage 4.470 — Android DOCX fixture correction

- Include the required content-types part in the nested-table test fixture.
- Synchronize version 0.4.470 and Android build 4470. Desktop releases remain deferred.

## Stage 4.469 — Android DOCX table structure

- Preserve nested tables and merged cells in Android DOCX imports to EPUB, HTML and DOCX.
- Flatten table content for other Android output formats without exposing internal markers.
- Add conversion regression tests and synchronize version 0.4.469 and Android build 4469. Desktop releases remain deferred.

## Stage 4.468 — Android PDF column ordering

- Recover clear two-column LTR PDF reading order on Android using bounded glyph geometry.
- Retain PDFBox output for ambiguous, rotated or RTL pages and whenever character inventories differ.
- Add ordering and fallback tests and synchronize version 0.4.468 and Android build 4468. Desktop releases remain deferred.

## Stage 4.467 — Android archive handoff regression coverage

- Exercise cached FB2.zip and FB3.zip through queue handoff, path retention and conversion.
- Document table and PDF fidelity limits and link both VPS instructions.
- Synchronize version 0.4.467 and Android build 4467. Desktop releases remain deferred.

## Stage 4.466 — table export and ZIP input limits

- Preserve merged cells in browser DOCX export and grouped rows and inline content in native DOCX export.
- Reject oversized browser ZIP input before reading it into memory.
- Synchronize version 0.4.466 and Android build 4466. Desktop releases remain deferred.

## Stage 4.465 — bounded browser ZIP decompression

- Stop streaming ZIP decompression when output exceeds the declared member size.
- Test valid deflate data and forged expanded sizes.
- Synchronize version 0.4.465 and Android build 4465. Desktop releases remain deferred.

## Stage 4.464 — Android PDF crop and folder import

- Filter PDF glyph baselines against the CropBox in Android text extraction.
- Enumerate and copy selected folders off the UI thread while retaining the picker handoff.
- Add crop boundary tests and synchronize version 0.4.464 and Android build 4464. Desktop releases remain deferred.

## Stage 4.463 — nested tables and KF8 semantics

- Preserve nested DOCX tables and merged cells on native import and export and browser import.
- Preserve EPUB semantic attributes in native AZW3 output.
- Add regression tests and synchronize version 0.4.463 and Android build 4463. Desktop releases remain deferred.

## Stage 4.462 — Android DOCX numbering overrides

- Honor replacement numbering levels and legal decimal formatting in Android DOCX imports.
- Preserve zero-padded DOCX numbers in native and browser imports.
- Synchronize version 0.4.462 and Android build 4462. Desktop releases remain deferred.

## Stage 4.461 — composite DOCX numbering

- Preserve custom multilevel list markers and legal decimal numbering in native and browser imports.
- Avoid duplicate numbering when exporting explicit markers to DOCX.
- Synchronize version 0.4.461 and Android build 4461. Desktop releases remain deferred.

## Stage 4.460 — conversion fidelity and deployment

- Bundle pinned browser OCR runtime and Russian/English models in VPS archives, using the same assets as Pages.
- Upgrade browser OCR to Tesseract.js 7 and ebook-rs to 0.23.1. Test GFM against cmark-gfm 0.29.0.gfm.14.
- Preserve mixed DOCX list levels and start overrides on native and browser import.
- Decode supported EPUB font obfuscation and exclude PDF text outside the CropBox.
- Recover clear two-column LTR PDF reading order on native import and add parallel conversion regression coverage.
- Synchronize version 0.4.460 and Android build 4460. Desktop releases remain deferred.

## Stage 4.459 — CI checkpoint reliability

- Run desktop package matrices only when explicitly selected in the test workflow.
- Keep source checkpoint creation independent of optional desktop runners.
- Add a regression guard for required web and API checks.
- Synchronize version 0.4.459 and Android build 4459. No desktop release is published.

## Stage 4.458 — resume Android batches

- Resume at the first unprocessed book after stopping a batch.
- Preserve output name reservations and counts during a resumed run.
- Offer a fresh run and disable resumption when settings or the queue change.
- Synchronize version 0.4.458 and Android build 4458. Desktop releases remain deferred.

## Stage 4.457 — Android batch stopping

- Allow stopping after the current conversion and save batch completes.
- Preserve completed outputs and report the saved count when stopped.
- Add batch scheduling tests and synchronize version 0.4.457, Android build 4457.
- Desktop releases remain deferred.

## Stage 4.456 — browser batch recovery

- Continue converting remaining books after an individual browser conversion or save failure.
- Report the success count and the filename and error for each failed book.
- Cover a failed EPUB followed by a successful TXT in the browser test matrix.
- Synchronize version 0.4.456 and Android build 4456. Desktop releases remain deferred.

## Stage 4.455 — browser EPUB conformance

- Validate browser-generated EPUB 2, EPUB 3 and KEPUB with pinned EPUBCheck.
- Normalize HTML5 markup for EPUB 2 and preserve note semantics through class markers.
- Retain vocabulary prefixes and package metadata resources in EPUB 3 exports.
- Avoid inserting Kobo spans in text-only elements and preserve existing Kobo locations.
- Synchronize version 0.4.455 and Android build 4455. Desktop releases remain deferred.

## Stage 4.454 — self-hosted PDF runtime

- Include the pinned PDF.js runtime and supporting assets in the VPS server archive.
- Verify the upstream archive SHA-256 and support offline packaging from a local tarball.
- Test served PDF assets and rejection of unauthenticated API requests in the container smoke job.
- Synchronize version 0.4.454 and Android build 4454. Desktop releases remain deferred.

## Stage 4.453 — browser navigation test matrix

- Run a focused EPUB and FictionBook navigation regression in Playwright Chromium, Firefox and WebKit.
- Include the matrix in the source-checkpoint dependency list.
- Synchronize version 0.4.453 and Android build 4453. Desktop releases remain deferred.

## Stage 4.452 — browser FictionBook internal links

- Preserve chapter, heading, paragraph and inline anchor targets through browser FB2/FB3 exports.
- Resolve internal links by source document and ID, including links to whole chapters.
- Restore cross-chapter targets on EPUB export and test repeated IDs across documents.
- Synchronize version 0.4.452 and Android build 4452. Desktop releases remain deferred.

## Stage 4.451 — browser public-edition navigation checks

- Add a hash-pinned Chromium corpus check for EPUB 3 exports from public EPUB and KEPUB editions.
- Preserve explicit EPUB note references and backlinks through browser FB2 and FB3.zip round trips.
- Resolve restored fragment links across generated EPUB chapters and validate the optional FictionBook routes.
- Include the report in the manually triggered public corpus workflow.
- Synchronize version 0.4.451 and Android build 4451. Desktop releases remain deferred.

## Stage 4.450 — well-formed browser EPUB export

- Serialize browser chapter fragments as XHTML, including void elements and EPUB semantic attributes.
- Add browser regression checks for cross-document notes and HTML line breaks in EPUB output.
- Synchronize version 0.4.450 and Android build 4450. Desktop releases remain deferred.

## Stage 4.449 — cross-document navigation audits

- Scope EPUB note IDs and backlink targets to their XHTML document in Web and Android.
- Resolve cross-document noterefs and backlinks before reporting orphan or broken notes.
- Add regression fixtures with repeated IDs across two documents and an incorrect backlink.
- Synchronize version 0.4.449 and Android build 4449. Desktop releases remain deferred.

## Stage 4.448 — navigation and endnote preservation

- Resolve EPUB spine links before FictionBook export and preserve IDs on list items.
- Restore FictionBook link and note semantics consistently in FB2 and FB3.
- Preserve unreferenced FB3 image resources and cover art.
- Add a public-edition navigation corpus with 50 endnotes in Castle Rackrent.
- Synchronize version 0.4.448 and Android build 4448. Desktop releases remain deferred.

## Stage 4.447 — public-source format coverage

- Add hash-pinned Russian classics, public format samples and Standard Ebooks editions to opt-in conversion checks.
- Fix PalmDOC ASCII/back-reference decoding and MOBI/KF8 record trailers in Python and Web.
- Handle aligned CNCX records and exclude KF8 head metadata from body text.
- Synchronize version 0.4.447 and Android build 4447. Desktop releases remain deferred.

## Stage 4.446 — Android usability

- Refresh Android navigation, import actions and queue rows with Material 3 surfaces.
- Adapt conversion controls to narrow screens and enlarged text.
- Show batch progress and the number of saved books in the fixed conversion footer.
- Synchronize version 0.4.446 and Android build 4446. Desktop releases remain deferred.

## Stage 4.445 — corpus fidelity checks

- Exercise FB2, FB2.zip, FB3, FB3.zip and EPUB with cleanup enabled and disabled.
- Compare text, title, authors and original image hashes after conversion and FictionBook round trips.
- Synchronize version 0.4.445 and Android build 4445. Desktop releases remain deferred.

## Stage 4.444 — real-book conversion checks

- Preserve all source bodies in FB3 and restore generated list structures on import.
- Preserve XML text tails during cleanup and prevent duplicate mixed-content text in FB2.
- Validate text in compound FictionBook outputs and add a hash-pinned, opt-in public-book smoke test.
- Synchronize version 0.4.444 and Android build 4444. Desktop releases remain deferred.

## Stage 4.443 — public beta preparation

- Disable Android server use by default and require explicit opt-in, including migration of legacy defaults.
- Compact the Android import controls when books are queued and clarify local processing and server privacy.
- Add an authenticated self-hosted API deployment bundle to tagged release packages, with Docker Compose and VPS instructions.
- Add public beta acceptance checklist and two web layout proposals.
- Synchronize version 0.4.443, Web stage 4.443 and Android build 4443. Desktop releases remain deferred.

## Stage 4.442 — compound archive import

- Use Android document selection with display-name filtering for FB2.zip and FB3.zip; copy selected documents to the app cache on a worker.
- Preserve queued cache files across canonical path aliases and retain relative folder paths.
- Decode archived FB2 with the same encoding detection as standalone FB2 and resolve custom FB3 relationship paths in the browser.
- Synchronize version 0.4.442, Web stage 4.442 and Android build 4442. Desktop releases remain deferred.

## Stage 4.441 — Android offline DOCX notes

- Added Android DOCX footnote/endnote import with relationship-based part resolution, repeated references and note bodies.
- Kept notes in HTML and EPUB output with semantic references and backlinks; added readable notes to FB2, Office, TXT and Markdown exports. DOCX output writes native footnote/endnote parts.
- Synchronized package version 0.4.441, web stage 4.441 and Android build 4441. Desktop release artifacts remain deferred.

## Stage 4.440 — preserve DOCX notes in browser conversion

- Read Word footnotes and endnotes through their OPC relationships and preserve note bodies, note kind and repeated references in the browser's semantic HTML model.
- Keep note navigation and content through browser HTML and EPUB 3 exports, including package-relative note part targets.
- Restore macOS targets to the desktop release matrix; defer release jobs until the complete product release.
- Synchronize package version 0.4.440, Web stage 4.440 and Android build 4440. No desktop release artifacts are published during this development stage.

## Stage 4.439 — preserve DOCX footnotes and endnotes

- Import Word footnote and endnote parts, ignore separator records, and retain each note as a semantic note with its references.
- Export semantic footnotes/endnotes as native OOXML parts with relationships, content types, reference markers, and repeated references.
- Keep custom note part paths safe by resolving them through the validated package relationship target.
- Synchronize package version 0.4.439, web stage 4.439 and Android build 4439.

## Stage 4.438 — apply reader screen bounds across Desktop and Web

- Use built-in reader width and height bounds in Desktop, browser-local Web and native API image optimization when the profile's default side limit is selected.
- Keep a square maximum-side override when the user changes the size limit or selects the custom profile.
- Make the Desktop size control switch to Custom on manual edits, matching Web and Android.
- Synchronize package version 0.4.438, web stage 4.438 and Android build 4438.

## Stage 4.437 — enforce Android reader profile dimensions

- Carry built-in reader profile width and height limits through Android conversion and local image preview.
- Preserve the manual custom profile as a square maximum-side setting.
- Synchronize package version 0.4.437, web stage 4.437 and Android build 4437.

## Stage 4.436 — enforce reader image profile dimensions

- Apply each built-in reader profile's width and height as the default image bounds when no explicit `max_side` override is supplied.
- Preserve the explicit `max_side` override behavior for callers that request a custom square limit.
- Add regression coverage for all built-in profiles and the X4 legacy aliases.
- Synchronize package version 0.4.436, web stage 4.436 and Android build 4436.

## Stage 4.435 — validate Android EPUB exports

- Generate EPUB 2, EPUB 3 and KEPUB samples, including prose and ordered lists, with the offline Flutter conversion service.
- Validate them using hash-pinned official EPUBCheck 5.4.0 in Android CI.
- Keep prose beginning with words or numbers as paragraphs unless a list marker has its required period.
- Preserve Android EPUB ordered-list type metadata and avoid classifying ambiguous multi-letter prose markers as lists.
- Keep EPUB 2 ordered lists within XHTML 1.1's permitted attributes while preserving visible numbering.
- Update EPUB adapter documentation to match nested navigation, separate spine documents and cross-spine link rewriting.
- Remove the redundant stylesheet `type` attribute rejected by EPUB 2's XHTML 1.1 DTD.
- Synchronize package version 0.4.435, web stage 4.435 and Android build 4435.

## Stage 4.434 — EPUBCheck validation in CI

- Add pinned official EPUBCheck 5.4.0 validation of generated native EPUB 2, EPUB 3 and KEPUB samples to pull request and release workflows.
- Verify the EPUBCheck distribution archive with its published SHA-256 digest.
- Correct EPUB 2 OPF and XHTML metadata that EPUBCheck rejected.
- Synchronize package version 0.4.434, web stage 4.434 and Android build 4434.

## Stage 4.433 — Kobo spans in Android KEPUB exports

- Generate Kobo reading-location spans in Flutter/Android KEPUB XHTML, splitting long text into Unicode-safe chunks and keeping links and inline images in their original order.
- Keep ordinary EPUB and EPUB 2 serialization unchanged.
- Synchronize package version 0.4.433, web stage 4.433 and Android build 4433.

## Stage 4.432 — preserve Android PDF pages in EPUB

- Add offline Android PDF-to-EPUB output that embeds a full-page JPEG and the page's extracted or OCR text in each EPUB section.
- Bound rendered page images to 32 MiB each and 64 MiB total, PDF pages to 1,000, page render to 10 megapixels and combined selectable/OCR text to 16 Mi characters.
- Add a saved setting to keep PDF page images in EPUB, with an opt-out for reflowed text conversion.
- Synchronize package version 0.4.432, web stage 4.432 and Android build 4432.

## Stage 4.431 — selectable browser-generated PDF text

- Preserve the existing raster-rendered page appearance and add invisible searchable text in Latin and Cyrillic.
- Package the pinned PDF engine and Unicode fonts with installed web assets.
- Synchronize package version 0.4.431, web stage 4.431 and Android build 4431.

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
- Bundle pinned pdf-lib and fontkit with DejaVu Sans Unicode for static and offline operation. Keep ordinary browser PDF export image-based unless the user enables searchable output for PDF input.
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

- Normalize Android folder-import suffixes using a locale-independent lowercase conversion and remove one leading dot.
- Accept only bounded ASCII suffix tokens containing letters, digits, dots, plus signs or hyphens; legitimate compound ebook suffixes such as `fb2.zip` remain valid.
- Reject an empty or entirely invalid allowlist instead of treating an empty filter as permission to import every file in a selected tree.
- Reject raw allowlists containing more than 128 entries before normalization, preventing oversized method-channel arguments from reaching recursive traversal.
- Add Python regression guards for allowlist validation, compound suffix normalization and existing recursive import bounds.
- Synchronize package/runtime/Web/Android metadata to 0.4.243, Web stage 4.325 and Android build 4325. Preserve the GitHub Pages KFX-disabled feature flag.
- Automated Python, Flutter/Android, browser and release-bundle validation is required before merge. Physical-device SAF provider validation remains an explicit outstanding item.

## Stage 4.324 — enforce Android native API upload limits consistently

- Apply the connected server's validated upload-size ceiling in the shared multipart transport, covering conversion, chapter-split preview, EPUB audit, repair and verification rather than conversion alone.
- Reject oversized payloads before opening a network request; reset to the documented 64 MiB fallback when a new capability handshake fails or omits the limit.
- Add an integration regression proving all five API operations reject oversized input locally and send zero POST requests.
- Synchronize Python/runtime, Web manifest and visible badge, Flutter Android version and browser cache keys to 0.4.242, Stage 4.324 / build 4324. Keep GitHub Pages KFX disabled.

## Stage 4.323 — align Android API upload bounds and sanitize Unicode labels

- Accept the native server's full advertised upload range through 2048 MiB; the previous signed-32-bit ceiling incorrectly rejected the server's valid 2 GiB maximum.
- Reject Unicode C0/C1 controls, invisible formatting marks and bidirectional override/isolate characters in server-provided format labels; use the validated format ID as the safe fallback label.
- Add Flutter regression tests for the 2048 MiB boundary, over-limit rejection, C1 controls and bidirectional spoofing characters.
- Synchronize Python package/runtime, Web manifest and visible badge, Flutter Android version and every browser cache key to 0.4.241, Stage 4.323 / build 4323. Keep GitHub Pages KFX disabled.

## Stage 4.322 — validate Android native API capability metadata

- Validate advertised output-format IDs against a bounded identifier grammar; normalize IDs and sanitize display labels before they reach the converter UI.
- Filter server-advertised input extensions to safe, bounded dotted suffixes, including legitimate compound extensions; ignore malformed values rather than admitting arbitrary file names.
- Accept only finite, positive, integral upload limits within the supported 32-bit byte range; use the conservative 64 MiB fallback only when the server omits the field, and reject explicitly malformed limits.
- Require the explicit server KFX feature flag as well as a KFX output catalog entry before exposing KFX input or output.
- Add Flutter regression tests for invalid format IDs, control-character labels, unsafe extensions, missing limits, malformed numeric limits and KFX feature gating.
- Synchronize package/runtime/Web/Android version to 0.4.240, Web stage 4.322, Android build 4322 and browser asset cache keys. GitHub Pages KFX remains disabled.

## Stage 4.321 — synchronize release versions across platforms

- Bump the shared package, runtime and Web release version from 0.4.238 to 0.4.239.
- Advance the Web manifest and visible browser badge to Stage 4.321; refresh the HTML metadata and every versioned browser module/WASM asset cache key.
- Synchronize Flutter Android versionName to 0.4.239 and build number to 4321, derived from Stage 4.321.
- Keep KFX disabled in the GitHub Pages manifest; this release-metadata update does not change format capabilities or conversion behavior.

## Stage 4.320 — validate restored Android output formats against runtime catalogs

- Restore only known local output-format IDs before the converter UI builds, preventing stale or malformed preferences from creating an invalid dropdown selection.
- Preserve server-only saved formats separately and reapply them only after a successful connection confirms the format in the server capability catalog.
- Add pure Dart unit tests for local formats, server-only formats before/after capability discovery, unknown IDs and non-string values; extend Python source-contract regression coverage.
- Synchronize Android build 4320, Web stage 4.320, browser cache keys and package version 0.4.238.

## Stage 4.319 — reject non-finite restored Android preferences

- Extract strict persisted-value readers for booleans, allowlisted strings and bounded integers into a pure Dart helper.
- Reject non-numeric, NaN and infinite numeric values before conversion; clamp finite values before rounding so malformed preferences cannot abort the remaining restore operation.
- Add Flutter unit tests for finite values, bounds, fallback handling, non-finite values, booleans and allowlisted choices.
- Synchronize Android build 4319, Web stage 4.319 and package version 0.4.238.

## Stage 4.318 — complete transitive browser cache-key synchronization

- Update the MOBI and KF8 browser modules' transitive imports to use the same Stage 4.318 cache key as the HTML entrypoint, converter modules and WebAssembly asset.
- Extend the web version audit across the complete cache-key dependency chain and make the cache-busting regression test compare keys directly with the manifest stage.
- Record and resolve the Stage 4.317 CI finding: the existing transitive asset test detected stale 4.315.0 keys in MOBI/KF8 imports.
- Synchronize Web stage 4.318 and Android build 4318; package version remains 0.4.238.

## Stage 4.317 — synchronize browser cache keys and stage metadata

- Update static HTML metadata, footer tooltip, stylesheet/script cache keys, JavaScript module imports and WebAssembly asset cache key to Stage 4.317.
- Extend the web/package version audit to reject stale or inconsistent cache-busting stage tokens across browser entrypoint assets.
- Synchronize Web stage 4.317 and Android build 4317; package version remains 0.4.238.

## Stage 4.316 — Android restored-preference regression audit

- Extend regression guards across every persisted preference category: language, appearance, reader profile, backend, processing preset, enumerated dropdown values, booleans and bounded numeric settings.
- Verify that saved output-format IDs are reconciled against the local catalog or connected server capabilities before the converter UI uses them.
- No conversion semantics or preference defaults are changed; this stage hardens regression coverage for corrupted, stale and forward-incompatible persisted values.
- Synchronize Android build 4316 and Stage 4.316; package version remains 0.4.238.

## Stage 4.315 — preserve shared Android input/output SAF grants

- Detect when the selected input folder is the same tree as the persisted batch-output destination.
- Do not re-take or release the active output tree's read permission during import; its persisted read/write grant pair must remain intact for subsequent batch saves.
- Continue acquiring and releasing temporary read grants for all other input trees after recursive cache copy, including failure paths.
- Add regression coverage proving a shared input/output tree is neither re-taken nor released.
- Synchronize Android build 4315 and Stage 4.315; package version remains 0.4.238.

## Stage 4.314 — release temporary Android folder-import permissions

- Release the persistable Storage Access Framework read grant in a `finally` block after recursively copying supported files from the selected input folder into the app cache.
- Release the grant on both successful imports and failed traversal, while preserving cleanup of partially copied cache files.
- Keep the separately persisted batch output-folder grant unchanged; it is required for future writes and is revalidated before every output document is created.
- Add a regression test covering permission acquisition, persisted-grant validation, recursive copy, failure cleanup and unconditional permission release.
- Synchronize Android build 4314 and Stage 4.314; package version remains 0.4.238.

## Stage 4.313 — Android navigation, appearance and SAF folder access

- Add a persistent two-destination bottom navigation bar: Converter and Settings. The Converter queue is the default landing tab on every app launch.
- Move server connection settings and backend preference controls out of the conversion queue and into Settings.
- Move application language selection out of the AppBar into Settings; remove the overlapping language control from the converter screen.
- Add System / Light / Dark appearance modes, with a proper light theme and readable semantic text colors. Persist the selected theme alongside app preferences.
- Keep the existing selected-book queue, conversion options, EPUB tools and conversion actions in the Converter tab.
- Explain Android Storage Access Framework restrictions in the folder picker UI. Require a persisted read grant for selected trees and fail clearly if the provider does not grant access.
- Keep recursive import of supported ebook files from user-selected existing folders through DocumentsContract; Android 11+ protected roots (including storage root and Downloads root) remain OS-restricted and must not be bypassed.
- Add widget coverage for default Converter landing, bottom navigation, and the relocated language/theme/server controls.
- Synchronize Android build 4313 and Stage 4.313; package version remains 0.4.238.
- [ ] Verify on a physical Android device that a normal existing subfolder can be selected and recursively imported through its DocumentsUI/provider. OS-protected roots cannot be selected by design.

## Stage 4.312 — supported-input filtering and resizable desktop panes

- Make the Desktop book-list/settings splitter start at an approximately 2:1 ratio, with a lower minimum height for settings and a wider draggable handle.
- Keep the advanced-settings scroll area collapsed and hidden until expanded; when open, it consumes the available lower-pane height instead of reserving a fixed 285 px while empty.
- Filter Desktop file selection and recursive folder imports against the application's supported ebook suffixes, including compound FB2/FB3/KEPUB suffixes; reject unsupported files even if passed to the queue directly.
- Apply the same supported-format gate to Web file picker, folder picker and drag-and-drop paths. Derive self-hosted-only input extensions from the live format catalog and preserve the KFX opt-in gate.
- Validate Android selections again at queue insertion, not only in the platform picker, so provider/picker bypasses and folder results cannot add unsupported file types.
- Add regression coverage for Desktop splitter behavior, unsupported Desktop queue entries and Android compound-extension matching.
- Keep package version 0.4.238; synchronize Stage 4.312 and Android build 4312 across Web and Flutter metadata.

## Stage 4.311 — cross-platform control-build checkpoint

- Establish a clean validation checkpoint after Stage 4.310 without changing conversion behavior or supported formats.
- Re-run the complete Python, browser integration, Markdown conformance, desktop packaging matrix, Flutter analysis/unit tests and Android APK/emulator smoke workflows from the same commit.
- Rebuild and deploy the GitHub Pages edition from the same synchronized version metadata; keep KFX disabled on GitHub Pages.
- Treat this checkpoint as verified only after every required workflow and platform artifact completes successfully.

## Stage 4.310 — make Android emulator launch smoke resilient

- Replace Monkey-based launch with an explicit `am start` call to the app's declared MainActivity.
- Retry transient launch failures and extend the process-startup window so temporary Android system-service ANRs do not immediately fail the smoke test.
- Add regression assertions for the explicit activity target and bounded retries.

## Stage 4.309 — stop reusing a revoked Android batch destination

- If saving to the selected SAF batch folder fails, disable that destination for the rest of the current batch.
- Keep the existing per-file save dialog fallback for the current book and use it directly for subsequent books, avoiding repeated writes to a destination whose permission has been revoked.
- Add a regression test for the fallback state transition.

## Stage 4.308 — revalidate Android output-folder grants before writes

- Recheck the saved SAF read/write permission immediately before each batch output file is created.
- When access has been revoked while the application is running, clear the in-memory destination and persisted preference and return a controlled error so the Flutter flow can fall back to per-file saving.
- Add a regression assertion that the permission check precedes document creation.
- Make emulator APK installation use non-streaming transfer and disable package-verifier prompts in the disposable test emulator, avoiding flaky integrity-verification timeouts.

## Stage 4.307 — validate restored Android output-folder grants

- Restore the saved SAF output-tree URI only while the matching persisted read and write grants remain present in Android's permission registry.
- Clear stale output-folder preferences when the provider or user has revoked either required grant, preventing the batch writer from retaining an unusable destination.
- Add a regression test for permission matching and stale-preference cleanup.

## Stage 4.306 — atomic Android output-folder preference persistence

- Commit the selected SAF output-tree URI synchronously before replacing the active in-memory destination or releasing the previous folder grant.
- If preference persistence fails, release only the newly acquired grant and retain the previous destination and permission.
- Add regression coverage for commit ordering and rollback behavior.

## Stage 4.305 — persistent Android batch output destination

- Persist the selected Storage Access Framework output-tree URI and restore it when the Android activity is recreated or the app is restarted.
- Keep the previous destination when the folder picker is cancelled instead of silently discarding the user's existing selection.
- Require read/write permission grants and persist the SAF permission before accepting a new output folder.
- Add regression checks for URI restoration, cancellation behavior and read/write grant lifecycle.

## Stage 4.304 — manual Android build signing isolation

- Restrict production keystore setup and certificate-fingerprint enforcement to version-tag release runs.
- Allow manual dispatch from the default branch to build and validate Android artifacts with the configured local/debug signing fallback, without requiring production signing secrets.
- Keep tagged releases fail-closed: production signing secrets and the pinned certificate fingerprint remain mandatory.
- Add regression assertions for both conditional signing steps.

## Stage 4.303 — release metadata and manual build workflow hardening

- Synchronize the Web manifest, HTML metadata/footer, Flutter package metadata and Android build number with the current release stage.
- Allow manual release-workflow dispatch from the default branch to validate platform builds without running tag-only release publication.
- Keep GitHub Release creation and asset upload restricted to version tags.

## Stage 4.302 — Android offline format matrix documentation audit

- Correct the Android capability guide so its offline format list includes the implemented FB3/FB3 ZIP, EPUB 2/3, KEPUB, RTF and HTML/XHTML adapters.
- Remove the obsolete statement that FB3 is unavailable offline and distinguish unsupported MOBI/AZW/KFX/PDF server-routed formats from documented offline formats.
- Clarify that supported-format availability does not imply full specification or node-for-node fidelity; retain explicit limitations for complex styling, CSS, metadata/resources and footnotes.

## Stage 4.301 — synchronize browser version tooltip

- Keep the GitHub Pages footer tooltip synchronized with the package version and release stage.
- Extend the Web version audit and regression tests to reject stale tooltip metadata.
- No package version bump: runtime remains 0.4.238; the synchronized stage/build metadata advances to 4.312 / Android build 4312.

## Stage 4.300 — synchronize cross-platform release metadata

- Synchronize the Python package, Desktop runtime, self-hosted API, browser manifest/footer and Flutter/Android application version to 0.4.238.
- Set Android build number to 4300, derived from Stage 4.300 and checked by the release-version audit.
- Align GitHub Pages stylesheet, entry module, converter modules and WASM cache-busting keys to 4.300.0.
- Record the current cross-platform baseline after Android offline EPUB audit/repair, EPUB 2 export, FB2 ZIP/FBZ, HTML export, chapter splitting, TXT/Markdown settings, batch output folders and Russian/English localization, plus browser batch-output and layout updates.

## Stage 4.299 — browser runtime asset cache-busting

- Use one cache key for the Web entry HTML, stylesheet, application module, local converter, MOBI/KF8 adapters, Huff/CDIC decoder and WASM payload.
- Prevent GitHub Pages/CDN caches from combining newer application code with stale converter modules or WASM runtime assets.
- Add a regression test that verifies all browser runtime asset references share the same cache key.

## Stage 4.281 — offline Android structure analysis

- Add a read-only offline book structure analyzer to the Flutter engine for supported local formats, running in a worker isolate to keep the UI responsive.
- Show estimated chapter sizes, word and paragraph counts, missing-heading diagnostics, long-section warnings, image/link counts and target-size indicators without uploading source books.
- Use the native API analyzer for server-only input formats when connected; automatically fall back to the local analyzer for supported offline formats.
- Add regression coverage for EPUB chapter outline and plain-text missing-heading diagnostics.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.237 / Stage 4.281 / Android build 4281.

## Stage 4.279 — browser structure audit and chapter-split parity

- Match browser structure analysis to the native Desktop analyzer: report top-level heading/section counts, missing headings, long sections and heading-boundary split proposals.
- Expose per-chapter outline entries with estimated text sizes and over-target warnings in the browser preview.
- Align browser chapter splitting with the native engine: split only at existing heading-bearing top-level boundaries, retain leading front matter with the first chapter, and preserve non-whitespace direct text nodes.
- Add browser integration regressions for structure warnings, chapter outline and multi-chapter EPUB output.
- Keep KFX disabled on GitHub Pages; its explicit self-hosted server + manifest opt-in remains available.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.236 / Stage 4.279 / Android build 4279.

## Stage 4.278 — Android offline FB3 OPC conversion

- Add bounded FB3 and FB3.zip import through the Flutter offline engine, resolving OPC Book, body and image relationships without extracting archive paths to disk.
- Preserve FB3 title, authors, language, description, subjects, date, publisher and identifier, plus body hierarchy and validated supported raster images.
- Add FB3 and FB3.zip export by adapting the existing FB2 semantic writer into an OPC package with content types, relationships, body, description, core metadata and image parts.
- Apply ZIP entry/count/expanded-size limits, local-header validation, duplicate-path and symlink rejection, relationship traversal checks, image signature/dimension validation and nesting limits.
- Add import/export, wrapper, image-relationship and malicious-path regression tests.

## Stage 4.277 — Android offline KEPUB compatibility

- Accept Kobo `.kepub` and `.kepub.epub` source files in the offline Flutter converter through the bounded EPUB 3 package importer.
- Add KEPUB as an offline output option, writing standards-compatible EPUB 3 packages with the `.kepub.epub` filename and EPUB ZIP MIME type.
- Preserve the existing EPUB validation, metadata, chapter, hyperlink, list and image handling on KEPUB input/output; explicitly document that Kobo-specific reading-statistics spans are not generated.
- Add regression tests for compound extensions, short extensions, output packaging and content round trips.

## Stage 4.276 — Android offline RTF round-trip

- Add bounded RTF text import with Unicode escapes, Windows-1251/Windows-1252 hex decoding, paragraph/line/tab controls and safe skipping of metadata/binary destinations.
- Add native RTF export with escaped braces/backslashes and UTF-16 Unicode control words, including supplementary-plane characters.
- Expose RTF as an offline Android input/output format and cover import/export round trips and malformed-input limits.

## Stage 4.275 — Browser FB3 OPC relationship and metadata parity

- Resolve FB3 root Book relationships, description-to-body relationships and body image relationships using OPC source-part-relative targets.
- Validate relationship IDs, relationship targets and TargetMode; reject missing internal targets and unsafe relationship paths.
- Support nested `.fb3` packages inside `.fb3.zip` wrappers with a bounded nesting depth.
- Preserve FB3 annotation, publisher, date, classification subjects, document identifier, rights, author names and cover/image resources on browser import/export.
- Add browser regression coverage for relative image targets, metadata roundtrip and nested package wrappers.

## Stage 4.274 — Android EPUB navigation audit parity

- Extend the self-hosted EPUB audit response with native navigation integrity findings: duplicate IDs, missing fragments, footnote/noteref links, orphan notes and backlink errors.
- Present resource and navigation findings as a structured Android report while retaining access to the full JSON payload and existing explicit resource-repair approvals.
- Add API regression coverage for valid and broken navigation relationships.

## Stage 4.273 — shared e-ink image dithering

- Add optional Atkinson error-diffusion dithering with 16 grayscale levels to the native image optimizer and browser-local image pipeline.
- Expose the option in Desktop and Web settings; keep it off by default and only apply it when grayscale conversion is enabled.
- Route the same option through Android's connected native API while preserving its existing offline Flutter processing.
- Preserve PNG alpha while applying grayscale dithering and add native/browser regression coverage.

## Stage 4.272 — optional Calibre backend for self-hosted web and Android

- Discover Calibre on the self-hosted API host and advertise Native / Calibre / Auto backends only when the executable is installed.
- Extend Android server capability discovery with the same backend catalog, a persisted engine selector and multipart routing to Native / Calibre / Auto.
- Add a dynamically revealed web engine selector; keep Native as the default and keep GitHub Pages browser-local with no server executable dependency.
- Restrict KFX conversions to the native backend and preserve the existing explicit server + manifest KFX opt-in.
- Add API/frontend regression coverage for backend discovery, Calibre routing, unavailable Calibre and KFX backend restrictions.

## Stage 4.271 — Android image-processing and advanced-settings parity

- Apply offline image optimization to embedded DOCX and ODT assets as well as FB2 and EPUB, with resize, grayscale, Atkinson dithering and JPEG quality controls.
- Match Desktop limits for custom image dimensions, JPEG quality, chapter split target, long-section thresholds and text encoding choices.
- Keep image processing enabled for every supported export that carries embedded image resources.

## Stage 4.270 — readable Android chapter split preview

- Render the native chapter-split analysis as a structured Android report with chapter titles, source boundaries, estimated text sizes, word counts and warnings for over-target sections.
- Show the effective custom image-size limit in the device profile controls and remove a duplicate output fallback assignment.
- Document the already implemented browser-local FB3 and FB3 ZIP import/export routes, including their deliberately narrower metadata/relationship fidelity than the native adapter.

## Stage 4.269 — Android chapter split preview through native API

- Add a bounded native API endpoint that imports supported source formats and returns a read-only chapter split plan using existing heading boundaries.
- Flatten only safe HTML/XHTML document wrappers for preview so headings are recognized without changing source conversion semantics.
- Expose chapter split preview in Android when connected to the self-hosted native API; return chapter titles, estimated text sizes, word counts and over-target sections.
- Add API and Flutter multipart-client regression tests; preserve offline conversion and the Pages-only browser path.

## Stage 4.268 — Android EPUB repair and settings parity

- Extend the self-hosted EPUB audit API to identify ambiguous content/CSS references with body/attribute provenance.
- Add explicit candidate approvals to EPUB repair; only candidates returned by the current audit can be applied, while unique deterministic repairs remain automatic.
- Add Android candidate selection for ambiguous EPUB references and re-verify the saved repaired package.
- Persist Android output format, reader profile, image processing, conversion presets and advanced settings in app-private preferences.
- Keep GitHub Pages KFX disabled; preserve opt-in only for self-hosted deployments.

## Stage 4.267 — Android server URL and batch-import hardening

- Restrict cleartext HTTP server connections to parsed loopback, RFC 1918 IPv4, IPv4 link-local, IPv6 loopback, RFC 4193 unique-local and IPv6 link-local addresses; reject DNS hostnames that merely begin with private IPv6 prefixes.
- Add regression tests for deceptive hostnames, private IPv6 literals and explicit server-side KFX opt-in discovery.
- Enable multi-file selection in the Android document picker to match the existing batch queue.
- Clean partial and previously cached Storage Access Framework imports if recursive folder traversal fails.
- Version the browser-local conversion module URL so deployed converter updates are not hidden by stale module caches.
- Reconcile Android capability documentation with the implemented offline Office, hyperlink, list, code-block and raster-image support versus optional server-assisted format parity.
- Synchronize package, browser and Android metadata to 0.4.226 / Android build 4267.

## Stage 4.266 — Android native API parity and optional server-assisted conversion

- Add an optional Android connection to the self-hosted native FastAPI service; persist the server URL in app-private preferences and restore it on launch.
- Discover supported input extensions, output formats, KFX opt-in state and upload limit from the server instead of hard-coding the Desktop matrix in Flutter.
- Route unsupported local formats to the shared native backend while retaining offline Flutter conversion for the formats already implemented on-device.
- Expose Desktop conversion controls and shared presets, folder batch import, dynamic output selection, EPUB audit, deterministic resource repair and post-repair verification in Android.
- Require HTTPS for public server URLs; permit HTTP only for loopback/private LAN endpoints, and add API-client, multipart, format-catalog and URL-validation regression tests.
- Keep GitHub Pages KFX-disabled; preserve the two-switch self-hosted reactivation path from Stage 4.265. Server-backed Android KFX is exposed only when the server explicitly advertises it.
- Bring more Desktop settings into static GitHub Pages: implement conservative safe-wrapper cleanup and fast/standard/maximum browser-local ZIP compression using built-in browser APIs; keep source files local and add Chromium regression coverage.
- Bump synchronized package/web/Flutter metadata to 0.4.225 / Android build 4266.

## Stage 4.265 — disable web KFX by default and add folder batch import

- Disable KFX input/output in the web edition by default, including the native API. Keep the native engine intact and provide an explicit two-part opt-in (`EINKXT_ENABLE_KFX=1` plus `features.kfx=true` in `web/version.json`) for future self-hosted reactivation.
- Keep GitHub Pages KFX-free; advertise the feature only when both the deployed web manifest and same-origin API enable it.
- Add browser folder import, safe flattened relative-path filenames, duplicate filtering and clear-queue controls where `webkitdirectory` is supported.
- Extend API/frontend regression coverage and document deployment flags.

## Stage 4.264 — preserve composite multilevel DOCX numbering in Flutter

- Resolve every `%1`–`%9` placeholder in Word `w:lvlText` markers using the corresponding ancestor/current list counter and its own numbering format.
- Preserve decimal, zero-padded decimal, alphabetic and Roman components in composite markers such as `1.a)` and `2.b)`; retain per-level start values and numbering overrides.
- Add a DOCX fixture and round-trip regression coverage; synchronize package, web and Flutter metadata to 0.4.223 / Android build 4264.

## Stage 4.263 — enable native KFX in the self-hosted web application

- Accept `.kfx` files in the self-hosted web UI and route them to the same-origin native API; GitHub Pages continues to reject KFX when no API is configured.
- Expose KFX as a web output option and use the existing native `ebook-rs` KFX adapter for DRM-free monolithic CONT containers.
- Bring native web settings closer to Desktop: add conversion presets, markup-cleanup control, EPUB compression selection and a pre-conversion chapter-split preview; server-only settings are disabled in GitHub Pages mode and passed to the native API when self-hosted.
- Add API input-extension and frontend routing regression coverage; synchronize package, web and Flutter metadata to 0.4.222 / Android build 4263.

## Stage 4.262 — import preformatted DOCX and ODT code blocks

- Recognize CodeBlock, SourceCode and common preformatted paragraph styles during DOCX and ODT import.
- Preserve code text verbatim, including leading indentation, repeated spaces, tabs, line breaks and empty styled code paragraphs; bypass normal paragraph trimming.
- Add DOCX → Markdown and ODT → Markdown round-trip coverage, including tabs and trailing line breaks.
- Synchronize package, browser and Flutter metadata to 0.4.221; Android build 4262.

## Stage 4.261 — preserve code block language metadata

- Retain validated language identifiers from HTML/XHTML `<pre>` and `<code>` classes, EPUB XHTML code blocks and Markdown fenced-code info strings.
- Emit safe `language-*` classes in EPUB XHTML and preserve language identifiers in Markdown fences, without allowing arbitrary markup or whitespace in language tokens.
- Keep existing indentation, tabs, line breaks and code text unchanged; preserve compatibility with preformatted markers created before the language metadata extension.
- Add HTML → EPUB → Markdown and Markdown → EPUB → Markdown regression coverage.
- Synchronize package, browser and Flutter metadata to 0.4.220; Android build 4261.

## Stage 4.260 — preserve preformatted code blocks from EPUB imports

- Import EPUB XHTML `<pre>` blocks into the dedicated preformatted representation without trimming indentation, tabs, or line breaks.
- Preserve code-block content when converting EPUB to Markdown, TXT, FB2, DOCX and ODT, including empty or whitespace-sensitive content.
- Add an EPUB round-trip regression test covering indentation, tabs, terminal newlines and marker-leak prevention across all supported text and Office exports.
- Synchronize package, browser and Flutter metadata to 0.4.219; Android build 4260.

## Stage 4.259 — preserve preformatted code blocks in Flutter conversion

- Import HTML/XHTML `<pre>` blocks and Markdown fenced code blocks into a dedicated internal representation without trimming indentation or line breaks.
- Export code blocks as semantic EPUB XHTML `<pre><code>` elements and Markdown fenced blocks, choosing a safe fence length when the code itself contains backticks.
- Preserve readable code content in TXT and FB2, use a monospace paragraph style in DOCX, and retain line breaks/spacing in ODT.
- Add regression coverage across all mobile export routes and ensure internal markers never leak into output.
- Synchronize package metadata to 0.4.218 / Stage 4.259 / Android build 4259.

## Stage 4.258 — preserve horizontal rules in Flutter conversion

- Import HTML/XHTML and Markdown thematic breaks into a dedicated internal block marker instead of silently discarding them.
- Export the marker as a semantic XHTML `<hr />` in EPUB and as a Markdown thematic break.
- Use a readable divider fallback in TXT, FB2, DOCX and ODT, without leaking the internal marker.
- Add HTML/Markdown-to-EPUB and text-export regression coverage.
- Synchronize package metadata to 0.4.217 / Stage 4.258 / Android build 4258.

## Stage 4.257 — semantic DOCX and ODT list import

- Parse Word numbering definitions, list instances, level formats and per-list start overrides into Flutter book list metadata.
- Import OpenDocument `text:list` / `text:list-item` trees recursively, including nested levels, list styles and item start values.
- Preserve decimal, alphabetic, Roman and bullet markers when converting DOCX/ODT to text and other supported formats.
- Add DOCX and ODT round-trip regression coverage for nested and restarted lists.
- Synchronize package metadata to 0.4.216 / Stage 4.257 / Android build 4257.

## Stage 4.256 — semantic DOCX and ODT list export

- Serialize Flutter book lists as native DOCX numbering definitions and paragraph numbering properties instead of leaving visible marker prefixes as ordinary text.
- Serialize ODT ordered and bullet lists as nested `text:list` / `text:list-item` structures with matching list styles.
- Preserve decimal, alphabetic and Roman marker styles, explicit starting values, nested levels and transitions between ordered and unordered lists.
- Add ZIP/XML regression tests for semantic Word and OpenDocument list structures.
- Synchronize package metadata to 0.4.215 / Stage 4.256 / Android build 4256.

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

- Reconstruct imported ordered and unordered list paragraphs as semantic nested XHTML `ol`/`ul` structures during EPUB export.
- Preserve nested list depth, decimal/alphabetic/Roman marker styles, non-default start values and per-item numbering overrides.
- Add HTML-to-EPUB regression coverage for nested unordered and alphabetic/Roman ordered lists.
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

- Preserve validated HTML/XHTML hyperlinks through the native mobile conversion model and EPUB, FB2 and Markdown exports.
- Allow only HTTP, HTTPS and mailto destinations; reject active schemes, credential-bearing web URLs, control characters, fragment-only links without a resolved target and unsupported relative targets.
- Preserve link labels and destinations as visible text in TXT, DOCX and ODT exports without creating active Office relationships.
- Add regression coverage for URI validation, XML escaping and all supported output routes.
- Synchronize package, runtime, browser and Flutter metadata to 0.4.207; Android build number 4248.

## Stage 4.247 — Flutter HTML embedded image preservation

- Preserve inline base64 PNG/JPEG/GIF/WebP data URI images when importing HTML/XHTML into the native Flutter book asset model.
- Export retained image assets into EPUB and FB2 with per-instance alternative text and repeated-source deduplication when both URI and alternative text match.
- Enforce media signatures, dimensions, 16-megapixel, per-image and aggregate resource limits; ignore malformed/unsupported/remote image references without network fetches.
- Add regression tests for image bytes, repeated references, EPUB/FB2 output, malformed payloads and external URL fallback.
- Package version 0.4.206; Flutter build number 4247.

## Stage 4.246 — nested Markdown footnote container grammar

- Extend GitHub-style Markdown footnote extraction to nested blockquotes, nested lists and mixed container paths.
- Preserve continuation indentation and list-item boundaries; prevent unclosed nested code fences from swallowing top-level content.
- Mask code spans and fenced/indented code while rewriting references; resolve nested note dependencies without recursive expansion.
- Keep normalized labels, duplicate/undefined diagnostics, multiple backlinks and EPUB/FB2 semantic round-trip coverage.
- Package version 0.4.205; Flutter build number 4246.

## Stage 4.245 — deterministic Flutter dependency resolution

- Commit the exact Flutter 3.50.1 / Dart 3.14 `pubspec.lock` solver output with hosted package SHA-256 checksums.
- Make both Android CI and tagged release builds use `flutter pub get --enforce-lockfile` to prevent unreviewed transitive dependency changes.
- Align the tagged release Gradle distribution with Android CI at 9.9.3; keep Android Gradle Plugin 9.5.3 and Kotlin Gradle Plugin 2.4.10.
- Add regression checks for direct dependency versions, Dart/Flutter SDK constraints and workflow parity.
- Synchronize package, runtime, browser and Flutter versions to 0.4.204 / Stage 4.245 (Android build 4245).

## Stage 4.244 — modern Flutter packages and embedded Office image fidelity
- Improve Android launch smoke reliability with a bounded 30-second process-start wait and collect activity/logcat diagnostics if the installed app exits before becoming ready.
- Cancel superseded Android workflow runs when a newer commit is pushed to the same branch, preventing stale emulator jobs from blocking validation of the current pull-request head.

- Upgrade file_picker to 13.4.1, xml to 7.1.0, markdown to 7.3.1 and flutter_lints to 6.0.0; retain archive 4.7.1, html 0.15.7 and image 4.13.1.
- Raise the declared minimum Dart SDK to 3.13.0 and move the native UI to file_picker's static pick/save APIs plus asynchronous PlatformFile.readAsBytes().
- Import embedded local PNG/JPEG/GIF/WebP resources from DOCX and ODT, validate content-type/manifest declarations, relationship IDs, signatures, dimensions and bounded archive sizes, and ignore remote image targets.
- Export embedded assets in DOCX/ODT packages with matching OPC/ODF media references, alt text and preserved image aspect ratios.
- Add multi-image, malformed-payload, conflicting-metadata and remote-target regression cases.
- Package version 0.4.203; Flutter build number 4244.

## Stage 4.243 — refresh Android toolchain and repair emulator smoke execution

- Upgrade Gradle to 9.9.3 and Android Gradle Plugin to 9.5.3; retain Kotlin Gradle plugin 2.4.10 for the supported pairing.
- Remove manually scripted boot polling from the macOS Android emulator check; rely on the action's boot readiness and use one-line APK install, launch and process checks.
- Add regression coverage for the toolchain versions and emulator command contract.
- Package version 0.4.202; Flutter build number 4243.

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
- Start the desktop application maximized by default.
- Keep the queue/settings splitter and its initial proportions stable, with the conversion controls and status footer fixed at the bottom of the settings pane.
- Reserve a fixed-height advanced-settings viewport even when collapsed; expanding it reveals the same scrollable content without moving the status label or Convert button.
- Keep the queue independently scrollable and resizable; the advanced settings form scrolls vertically when its content exceeds the viewport.
- Replace bilingual duplicate captions and checkbox labels with one language-specific string; localize preset names, image profiles, encoding labels and compression choices.
- Add Qt regression coverage for maximized startup, stable footer/scroll viewport geometry and duplicate-free Russian/English labels.
- Synchronize Python, web and Flutter metadata to 0.4.192 / Stage 4.234; Flutter build number 4234.
- CI passed: Python tests, browser integration, Markdown conformance, desktop smoke, and Windows x64, Linux x64/ARM64, macOS x64/ARM64 desktop bundles. The initially cancelled macOS ARM64 job was rerun successfully. The `v0.4.192` release contains 20 assets, including both Android APK ABIs, five desktop target families and `SHA256SUMS.txt`.

## Stage 4.233 — nested Markdown container semantics
- Add semantic parentage regression coverage for nested blockquotes containing nested unordered/ordered lists.
- Add mixed list-item cases with blockquotes, nested lists and sibling list items.
- Verify that Markdown export and re-import retain the exact container ancestry of nested content instead of merely retaining visible text.
- Synchronize Python, web and Flutter metadata to 0.4.191 / Stage 4.233; Flutter build number 4233.
- CI passed: Python suite, browser integration, upstream CommonMark/GFM conformance, desktop smoke and all five desktop platform builds; Flutter analysis, conversion tests and ARM64/ARM32 APK builds passed. Published `v0.4.191` with 20 release assets and `SHA256SUMS.txt`.

## Stage 4.232 — resizable desktop layout and scrollable settings
- Put the book queue and conversion controls into a vertical splitter so users can resize both areas interactively.
- Keep the advanced settings form inside a resizable scroll area with vertical and horizontal scrollbars as needed; the footer and conversion controls remain accessible.
- Keep the queue independently scrollable for large book batches and allow the splitter to adjust the space allocated to the queue.
- Replace the bilingual duplicated language caption with a single localized label ("Язык:" / "Language:") and localize the automatic choice ("Авто" / "Auto").
- Add offscreen Qt regression tests for splitter layout, advanced settings scrolling and localized language selector text.
- Synchronize Python, web and Flutter metadata to 0.4.190 / Stage 4.232; Flutter build number 4232.
- CI validation passed: Flutter analysis, conversion unit tests and ARM64/ARM32 APK builds succeeded; Python tests, Markdown conformance, browser integration, web/package/release-archive smoke, desktop smoke and all five platform bundle builds succeeded. Published `v0.4.189` with 20 release assets including Windows, macOS Intel/Apple Silicon, Linux x64/ARM64, Android ARM/ARM64, source ZIP and SHA256 checksums.

## Stage 4.231 — native Flutter device-aware image preparation
- Replace the informational-only reader profile with working image preparation controls for Xteink X4/X4 Pro, Xteink X3, Kobo Clara BW, PocketBook Era, Kindle Paperwhite and Generic.
- Apply per-profile maximum image dimensions while preserving aspect ratio; expose an explicit enable/disable control and JPEG quality slider.
- Add optional grayscale conversion and 16-level Atkinson dithering for static PNG/JPEG assets.
- Preserve animated GIF, WebP and APNG resources byte-for-byte instead of silently flattening animations.
- Bound image decoding to 16 megapixels and keep image transformations local and offline.
- Add regression coverage for image resizing, grayscale output and Atkinson dithering.
- Synchronize Python, web and Flutter metadata to 0.4.189 / Stage 4.231; Flutter build number 4231.
- CI validation passed: Python tests, web/package/release-archive smoke, Markdown conformance, browser integration, desktop smoke and Windows/Linux x64/Linux ARM64/macOS Intel/macOS Apple Silicon bundle builds passed. Flutter analysis, conversion tests and ARM64/ARM32 Android APK builds passed. Published GitHub Release `v0.4.190` with 20 versioned assets and SHA256 checksums.

## Stage 4.230 — reset Universal profile in browser settings
- Add an explicit Generic/Universal browser device profile instead of leaving it without a preset handler.
- When selected, restore the standard 1200 px image side, JPEG quality 84, image optimization off and grayscale off, plus baseline metadata/style/link/footnote/cover/font/TOC preservation settings.
- Prevent the Universal profile from inheriting the previously selected reader profile values.
- Add regression coverage for the Universal profile and its settings reset behavior.
- Fix doubled shell line-continuation characters in the release publisher command, which prevented the tagged/branch release workflow from creating GitHub Releases after successful artifact builds; add a regression test.
- Synchronize package, runtime, web and Flutter metadata to 0.4.188 / Stage 4.230; Flutter build number 4230.
- CI validation passed on `main`: Python tests, browser integration, Markdown conformance/report audit, desktop smoke and cross-platform Windows/Linux/macOS bundles (run `47360721926`); Flutter analysis, native conversion tests and ARM64/ARM32 APK builds passed (run `47360722238`).
- Published GitHub Release `v0.4.188`; Windows x64 installer/portable ZIP, macOS Intel/Apple Silicon DMG+PKG+portable ZIP, Linux x64/ARM64 DEB/RPM/RUN+portable ZIP, Android ARM/ARM64 APKs, source ZIP and `SHA256SUMS.txt` are attached.

## Stage 4.229 — restore complete Universal image profile defaults
- Make the Generic/Universal image profile self-contained: selecting it now restores the standard 1200 px maximum side, JPEG quality 84 and color (non-grayscale) output instead of retaining X4/X3-specific values.
- Apply complete defaults when switching between Generic, X4 and X3; Custom continues to preserve manual image settings.
- Restore the full built-in profile state, including whether image optimization is enabled: Generic disables profile-specific optimization; X4/X3 enable it. Custom leaves all manual values untouched.
- Add regression coverage for all built-in image profile defaults and the Custom profile boundary.
- Synchronize package, web and Flutter metadata to 0.4.187 / Stage 4.229; Flutter build number 4229.
- CI validation passed with the Stage 4.230 main-branch Python/browser/desktop matrix and Flutter ARM64/ARM32 analysis/build workflows; the complete versioned platform release set is published in `v0.4.188`.

## Stage 4.228 — versioned native release installers for every supported platform
- Standardize desktop release filenames around the synchronized application version and explicit OS/architecture identifiers.
- Windows: publish the versioned Inno Setup installer `EInkXTBookConverter-<version>-win-x64.exe` and portable `...-win-x64-portable.zip`.
- macOS: publish architecture-specific `...-osx-arm64|x64.dmg` drag-and-drop images and matching `.pkg` installers.
- Linux: publish versioned `.deb`, `.rpm` and self-extracting `.run` installation packages for x64 and ARM64, alongside the portable archive.
- Add an interactive per-user Linux `.run` installation flow that installs the app, command launcher and desktop entry without requiring root privileges.
- Build separate Flutter release APKs for `android-arm64` and 32-bit `android-arm`, include both in tagged GitHub releases and use versioned filenames.
- Update CI packaging checks and uploaded artifact names to include the synchronized product version and platform architecture.
- Synchronize package, runtime, web and Flutter metadata to 0.4.186 / Stage 4.228; Flutter build number 4228.
- CI validation passed: Python tests, browser integration, Flutter ARM64/ARM32 APKs, Windows x64 installer/portable archive, macOS Apple Silicon/Intel DMG+PKG, and Linux x64/ARM64 DEB/RPM/RUN packages.

## Stage 4.227 — import bibliographic metadata from HTML and Office documents
- Read description, publisher, keywords/subjects, identifier, date and rights from HTML meta tags.
- Read core properties from DOCX, including description, publisher, subject, keywords, identifier, created/modified date and rights.
- Read OpenDocument metadata from ODT, including description, publisher, subjects/keywords, identifier, date and rights.
- Aggregate repeated Office subject/keyword entries without discarding subsequent values.
- Add regression coverage for HTML, DOCX and ODT metadata imports.
- Synchronize package, runtime, web and Flutter metadata to 0.4.185; Flutter build number 4227.
- CI validation passed on the current main validation matrix: Flutter analysis, native conversion tests and ARM64/ARM32 Android builds (run `47360722238`); Python tests, browser integration, Markdown conformance, desktop smoke and cross-platform bundles (run `47360721926`).

## Stage 4.226 — preserve core EPUB/FB2 bibliographic metadata
- Extend the mobile book model with description, publisher, multiple subjects, identifier, date and rights.
- Read EPUB `dc:identifier` using the package `unique-identifier` reference and preserve description, publisher, all subjects, date and rights.
- Map FB2 annotation, keywords, publisher, document-info ID, date and copyright into the same model.
- Write preserved fields into generated FB2 and EPUB metadata, retaining source identifiers instead of always replacing them with generated IDs.
- Add EPUB → FB2 → EPUB regression coverage for all supported core metadata fields.
- Synchronize package, runtime, web and Flutter metadata to 0.4.184; Flutter build number 4226.
- CI validation passed on the current main validation matrix: Flutter analysis, native conversion tests and ARM64/ARM32 Android builds (run `47360722238`); Python tests, browser integration, Markdown conformance, desktop smoke and cross-platform bundles (run `47360721926`).

## Stage 4.225 — preserve EPUB raster assets through FB2 conversion
- Read only manifest-declared PNG, JPEG, GIF and WebP resources referenced by local EPUB XHTML; retain each resource once and insert an internal placement marker at the original inline position.
- Export referenced assets as FB2 `<image>` references plus base64 `<binary>` payloads; import FB2 binary assets and restore inline references in the book model.
- Re-embed retained FB2 image resources in generated EPUB packages with OPF manifest entries, relative XHTML image links and responsive image CSS.
- Text and Markdown exports replace internal markers with the image alt text; external, unsafe, missing and unsupported resources are not fetched.
- Add regression coverage for EPUB → FB2 → EPUB image-byte and inline-placement preservation.
- Synchronize package, runtime, web and Flutter metadata to 0.4.183; Flutter build number 4225.
- CI validation passed on the current main validation matrix: Flutter analysis, native conversion tests and ARM64/ARM32 Android builds (run `47360722238`); Python tests, browser integration, Markdown conformance, desktop smoke and cross-platform bundles (run `47360721926`).

## Stage 4.224 — validate ZIP local records before mobile archive inflation
- Match each ZIP local header to its central-directory record, including filename bytes, general-purpose flags and compression method.
- Validate local CRC/size fields, optional data descriptors, compressed-data bounds and unique/non-overlapping local record ranges before calling the archive decoder.
- Reject local-header pointers into the central directory, repeated local offsets, mismatched names and malformed payload descriptors.
- Add EPUB and DOCX regression cases for local filename mismatches and central-directory pointers into the directory itself.
- Synchronize package, runtime, web and Flutter metadata to 0.4.182; Flutter build number 4224.
- CI validation passed on the current main validation matrix: Flutter analysis, native conversion tests and ARM64/ARM32 Android builds (run `47360722238`); Python tests, browser integration, Markdown conformance, desktop smoke and cross-platform bundles (run `47360721926`).

## Stage 4.223 — preflight bounded Flutter ZIP imports before decompression
- Inspect ZIP End of Central Directory and central-directory records before invoking the archive decoder, rejecting malformed/multi-disk/ZIP64/encrypted archives and inconsistent record bounds.
- Enforce the 10,000-entry, 64 MiB per-entry and 256 MiB aggregate declared expansion limits before any EPUB or DOCX/ODT member is inflated, preventing the previous post-decompression-only guard from being the first resource bound.
- Add regression coverage that mutates EPUB and DOCX central-directory uncompressed-size declarations and verifies rejection.
- Synchronize package, website and Flutter versions to 0.4.181; Flutter build number 4223.
- CI validation passed on the current main validation matrix: Flutter analysis, native conversion tests and ARM64/ARM32 Android builds (run `47360722238`); Python tests, browser integration, Markdown conformance, desktop smoke and cross-platform bundles (run `47360721926`).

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

## Stage 4.205 — native Markdown parsing with CommonMark/GFM structure

- Add the maintained Dart Markdown parser to the Flutter engine using its GitHub Flavored Markdown extension set.
- Convert Markdown AST blocks into book paragraphs instead of flattening source lines: headings, paragraphs, lists, blockquotes, fenced code and table rows are retained as readable text.
- Use the first level-one heading as the book title; retain subsequent headings as content.
- Preserve image alternative text and link labels without fetching remote resources.
- Keep Markdown-to-Markdown conversion lossless for source markup while normalizing output encoding to UTF-8.
- Add regression tests for headings, emphasis, links, lists, quotes, tables and Markdown source preservation.
- Synchronize package, web and Flutter versions to 0.4.163; Flutter build number 4205.
- CI validation pending.

## Stage 4.204 — isolate FB2 main content and make mobile batch conversion resilient

- Read FB2 title and first author from `description/title-info` only.
- Extract paragraphs from the main body (unnamed or `name="main"`), not annotations or secondary note bodies.
- Add regression coverage for title, author, main-body boundaries, UTF-16BE, UTF-32LE and malformed UTF-16 surrogate pairs.
- Continue processing later selected books when one mobile file fails conversion or saving; report each file's result independently.
- Explicitly label Flutter device profiles as informational until profile-based image/layout transformations are implemented.
- Synchronize package, web and Flutter versions to 0.4.162; Flutter build number 4204.
- CI validation pending.

## Stage 4.203 — robust TXT encoding detection in the native Flutter engine

- Detect and decode UTF-8 BOM, UTF-16 little-/big-endian BOM and UTF-32 little-/big-endian BOM.
- Decode valid UTF-8 strictly; when no Unicode BOM is present and UTF-8 is invalid, use a deterministic Windows-1251 fallback instead of silently replacing malformed bytes.
- Validate UTF-16/UTF-32 byte alignment and reject invalid UTF-32 code points.
- Normalize CRLF/CR line endings and join wrapped source lines within blank-line-delimited paragraphs, avoiding unintended hard line breaks in converted books.
- Add Flutter unit coverage for Windows-1251 Cyrillic, UTF-8 BOM, UTF-16LE BOM, UTF-32BE BOM and paragraph reflow.
- Synchronize package, runtime, web and Flutter versions at 0.4.161; Flutter build number 4203.
- CI validation pending.

## Stage 4.202 — center engine status and restore conversion controls

- Fix the remaining engine-status alignment: the live status paragraph also inherited .hero p max-width:480px, leaving its centered flex content inside a narrow left-anchored box. Remove the inherited width cap and center it across the full conversion panel.
- Restore the original three-column control layout: automatic label column, flexible format selector column, and automatic action-button column. A later duplicate .convert-panel declaration had replaced the original first two tracks with equal flexible tracks, shifting the selector and button to the right.
- Keep helper and status rows full-width and centered without changing the controls' established positions.
- Add regression assertions for both the restored grid tracks and full-width status/helper rows.
- Synchronize package, runtime, web and Flutter versions at 0.4.160; Flutter build number 4202.
- CI validation pending.

## Stage 4.201 — center conversion guidance against the full panel width

- Root cause: the global .hero p rule imposed max-width:480px on the conversion helper paragraph because the conversion panel is nested inside .hero.
- The helper paragraph's centered text was therefore centered only inside a narrow, left-anchored 480px box.
- Explicitly remove the inherited maximum width, stretch the paragraph across the complete grid row, and center its text within that full-width box.
- Keep the helper as a normal block element; no flex anonymous text item is needed.
- Strengthen regression coverage to assert the max-width override and full-row stretch.
- Synchronize package, runtime, web and Flutter versions at 0.4.159; Flutter build number 4201.
- CI validation pending.

## Stage 4.200 — center conversion helper text across the full browser panel

- Correct the helper paragraph layout by making it a full-width flex row with centered content, rather than relying only on text alignment inside the conversion grid.
- Keep the helper text centered at desktop and mobile breakpoints while preserving responsive wrapping on narrow screens.
- Add a regression assertion for the full-width centering layout.
- Synchronize package, runtime, website and Flutter versions at 0.4.158; Flutter build number 4200.
- CI validation pending.

## Stage 4.199 — include the application version in the Android APK filename

- Derive the APK filename from the Flutter package version in `mobile/flutter/pubspec.yaml`.
- Publish Android release files as `EInkXTBookConverter-<version>.apk` (for example, `EInkXTBookConverter-0.4.157.apk`) instead of a fixed product-only name or Gradle's `app-release.apk`.
- Update the artifact glob and add a regression test for the versioned filename.
- Synchronize package, runtime, website and Flutter versions at 0.4.157; Flutter build number 4199.
- CI validation pending.

## Stage 4.198 — center browser conversion guidance and name Android APK after the product

- Center the conversion helper text across the full conversion panel, matching the centered local-engine readiness status on desktop and mobile.
- Rename the Flutter release APK from the Gradle default `app-release.apk` to `EInkXTBookConverter.apk` before publishing the GitHub Actions artifact; use a product-branded artifact name.
- Add regression tests for conversion-panel text alignment and the exact Android APK output/artifact paths.
- Synchronize package, runtime, website and Flutter versions at 0.4.156; Flutter build number 4198.
- CI validation pending.

## Stage 4.198 — retire the legacy Android wrapper and fix web conversion panel alignment

- Remove the obsolete root Android WebView/Gradle project, Android-specific smoke tests and duplicate APK workflow. The Flutter app in `mobile/flutter/` is now the sole Android application source.
- Remove legacy Android packaging/signing/emulator steps from tagged release automation and update architecture, CI and release regression tests.
- Keep Flutter Android CI builds and tests active; describe its implemented format subset and remaining parity work accurately.
- Prevent the Russian conversion helper from wrapping on desktop widths, preserve responsive wrapping on mobile, and center the local conversion engine status over the full panel width.
- Package version 0.4.156; CI validation pending.

## Stage 4.196 — synchronized app versions and resilient browser image optimization

- Synchronize package, runtime, website, legacy Android and native Flutter application versions at 0.4.154; the website manifest and Flutter build metadata both identify Stage 4.196.
- Derive the Flutter Android versionName from the pubspec package version and versionCode from the stage build number; remove the stale hard-coded 0.1.0/1 Android values.
- Extend the release version audit and tests to reject version drift between pyproject, website metadata and Flutter Android outputs; run the audit in the Flutter Android workflow.
- Make optional browser image optimization non-fatal when a source image cannot be decoded: retain the original bytes and media type instead of aborting the entire book conversion.
- Package version 0.4.154; validated on `main`: Python 527 passed/1 skipped, browser integration passed, GitHub Pages deployment passed, and both legacy Android and Flutter Android release APK builds passed (CI runs 47181677000, 47181677120, 47181677204 and 47181677101).

## Stage 4.195 — responsive reader profiles and native Flutter Android foundation

- Fix conversion panel text wrapping, center the local conversion engine status and translate the TXT/Markdown Auto encoding label.
- Expand e-ink reader profiles and apply profile-specific image optimization defaults; manual option edits switch to Custom.
- Add Android launcher/adaptive icon resources.
- Introduce a separate Flutter application with a native UI and an offline Dart conversion bootstrap for TXT, Markdown and basic FB2. This is the first migration increment, not yet full format parity with desktop/web.
- Package version 0.4.153; CI validation pending.

## Stage 4.194 — DOCX image relationship de-duplication

- Reuse the same DOCX media part and relationship when the cover payload is also present in imported resources.
- Restore the cover image to the dedicated cover fields, not the chapter body; preserve alt descriptions for inline images.
- Verify repeated DOCX export/import cycles do not accumulate duplicate embedded cover media.
- Package version 0.4.152; CI validation pending.

## Stage 4.193 — DOCX cover round-trip semantics

- Fix duplicate DOCX cover rendering so a single cover resource produces exactly one drawing.
- Detect the explicit `Cover` drawing description on import and restore it to the document cover fields; preserve ordinary inline image descriptions.
- Extend native DOCX image round-trip tests to distinguish cover assets from body images.
- Package version 0.4.151; CI validation pending.

## Stage 4.192 — DOCX cover-image preservation

- Replace the invalid PNG placeholder in DOCX image tests with a valid image payload and assert exact binary preservation.
- Cover the separate `BookDocument.cover_bytes` path, including OPC media part, relationship, drawing markup and import resource restoration.
- Package version 0.4.150; CI validation pending.

## Stage 4.191 — preserve DOCX metadata collections

- Retain multiple DOCX creators, subjects and identifiers using a semicolon-delimited core-property convention and restore their source order on import.
- Preserve publisher, series and series index through typed custom document properties in the generated DOCX package.
- Add regression coverage for all supported metadata collections and their DOCX round trip.
- Package version 0.4.149; CI validation pending.

## Stage 4.190 — native DOCX export

- Implement native Office Open XML Word output without requiring Calibre or python-docx, including package parts, metadata, headings, inline styles, links, bookmarks, lists, tables and embedded images.
- Preserve tab and explicit line-break controls and re-import every generated DOCX for text-retention validation.
- Expose DOCX output in the desktop format selector and self-hosted web API; add native package, round-trip and endpoint regression tests.
- Package version 0.4.148; CI validation pending.

## Stage 4.189 — preserve DOCX tabs and explicit line breaks

- Preserve WordprocessingML explicit line-break controls (`w:br` and `w:cr`) as semantic break nodes in the native DOCX importer.
- Keep tab controls as literal tab characters and retain text on either side of every control in source order.
- Add a DOCX package regression fixture covering tabs, hard line breaks and following text runs.
- Package version 0.4.147; CI validation pending.

## Stage 4.188 — browser ODT inline-style parity

- Resolve browser ODT text styles from content automatic styles and package styles, including parent-style inheritance.
- Retain bold, italic, strike-through, superscript and subscript semantics when importing ODT; emit matching named styles on export.
- Add offline Chromium integration checks for combined inherited styles and ODT export/import preservation.
- Package version 0.4.146; CI validation pending.

## Stage 4.187 — preserve ODT inline text formatting on import

- Read ODF named text styles from `content.xml` and `styles.xml`, resolving parent-style inheritance before converting inline spans.
- Restore semantic bold, italic, strike-through, superscript and subscript nodes from ODF text properties instead of flattening all styled spans.
- Cover inherited combined styles and native ODT export/import formatting round trips.
- Package version 0.4.145; CI validation pending.

## Stage 4.186 — preserve tabs on native ODT export

- Serialize imported tab characters as valid OpenDocument `text:tab` controls instead of raw tab characters in XML text.
- Retain anchor bookmarks when a tab span carries an ID.
- Add a native ODT round-trip test covering tab characters, explicit line breaks and adjacent text tails.
- Package version 0.4.144; CI validation pending.

## Stage 4.185 — preserve ODT tab characters

- Convert OpenDocument `text:tab` elements into literal tab characters instead of empty spans that silently discard spacing.
- Retain `text:line-break` as a semantic line-break node within its paragraph.
- Add a native ODT regression fixture covering tabs and explicit line breaks.
- Package version 0.4.143; CI validation pending.

## Stage 4.184 — preserve intentional empty RTF paragraphs

- Preserve consecutive RTF paragraph controls as empty semantic paragraphs instead of collapsing scene spacing during native import.
- Keep soft line breaks inside their paragraph and avoid manufacturing empty blocks from leading/trailing paragraph controls.
- Add regression coverage for interior empty paragraphs and retain existing paragraph/soft-break tests.
- Package version 0.4.142; full Python, browser, web, release archive, package and cross-platform desktop CI validation pending.

## Stage 4.183 — strict native and browser RTF hyperlink target validation

- Restrict generated native and browser RTF hyperlink fields to absolute HTTP(S), valid mailto targets and local fragment references.
- Reject protocol-relative and file/FTP/other schemes, credential-bearing web URLs, malformed percent escapes, control characters and backslashes.
- Keep rejected links as readable text rather than emitting executable or ambiguous RTF field instructions.
- Extend Python exporter tests and Chromium integration coverage for accepted and rejected target classes.

## Stage 4.182 — Semantic browser RTF export

- Replace the browser's plain-text RTF export with a semantic HTML-to-RTF writer.
- Preserve title, author (including HTML meta-author metadata) and chapter titles without duplicating existing headings; encode Unicode including supplementary-plane characters; retain headings, paragraphs, bold/italic/strike, superscript/subscript, code, block quotes, hyperlinks with active or unsupported URI schemes rejected, ordered and unordered lists, table text, line breaks and image alt-text placeholders.
- Keep browser RTF conversion local and offline; no API or external service is required.
- Add browser integration coverage for Unicode metadata, rich formatting, hyperlink fields, ordered lists, image placeholders and RTF-to-TXT round trips.
- Package version 0.4.142; CI validation pending.

## Stage 4.181 — Native ODT export

- Add a native OpenDocument Text writer with ODT package structure, metadata, semantic headings and paragraphs, inline emphasis, hyperlinks, bookmarks, lists, tables and embedded image resources.
- Register ODT as a native destination in conversion routing, desktop format selection and the self-hosted web API.
- Re-import every native ODT output and validate extracted text retention.
- Add ODT package, metadata, resource, bookmark, list, table and native round-trip tests.
- Package version 0.4.141; CI validation pending.

## Stage 4.180 — Native RTF export

- Add a native RTF writer with ASCII-safe Unicode escapes, document metadata, paragraph and heading styles, bold/italic/strike/super/subscript, code spans and hyperlink fields.
- Preserve lists, table text, soft line breaks and paragraph boundaries; replace embedded images with explicit alt-text placeholders and diagnostics when RTF cannot represent the image resource.
- Register RTF as a native destination in the conversion engine, desktop format selector and self-hosted web API format catalog.
- Verify every native RTF export by re-importing it and checking extracted text retention.
- Add native exporter, dispatcher, desktop mapping and web API regression tests.
- Package version 0.4.140; Python/browser and all Linux, macOS and Windows desktop CI jobs passed in run 47093356133. Pages and Android checks passed on the Stage 4.180 release commit.

## Stage 4.179 — ODT bookmark and internal-link preservation

- Import ODF `text:bookmark-start` markers as semantic anchor elements and retain their names.
- Preserve ODT fragment hyperlinks that point to bookmark names.
- Export browser-converted ODT files with paired bookmark-start/bookmark-end markers inside their containing text blocks.
- Add native and browser regression coverage for ODT bookmark import, HTML preservation and ODT round trips.
- Package version 0.4.139; full Python, browser, web, Android and cross-platform desktop CI run 47089825220 passed.

## Stage 4.178 — DOCX bookmark and internal-link preservation

- Preserve WordprocessingML bookmark start markers as semantic anchor elements in the native book model.
- Preserve DOCX internal hyperlinks that use `w:anchor` as fragment links instead of dropping their targets.
- Preserve RTF `\\par` paragraph boundaries while retaining `\\line` soft breaks inside paragraphs.
- Add DOCX/ODT/RTF import fixtures covering metadata, headings, paragraphs, Unicode control words and native FB2 conversion.
- Add regression coverage for bookmark and internal-link preservation.
- Package version 0.4.138; covered by the successful full Stage 4.179 CI run 47089825220.

## Stage 4.177 — Office package archive hardening

- Validate DOCX and ODT ZIP metadata before reading document XML or embedded resources.
- Reject path traversal, absolute paths, duplicate members, symbolic links, encrypted entries and unsupported compression methods.
- Enforce archive/member counts, archive and expanded-size bounds, and a 1000:1 per-member expansion-ratio limit.
- Bound actual decompressed output while reading XML and embedded resources, including malformed ZIPs with dishonest size metadata.
- Resolve embedded image relationships within the package root; reject unsafe or escaping resource targets.
- Enforce a 128 MiB input limit for RTF before loading it into memory.
- Add regression coverage for DOCX/ODT ZIP traversal, expansion bombs, unsafe relationships, duplicate members and oversized RTF.
- Package version 0.4.137; full Python, browser, web, desktop and Android CI run 47083771831 passed all jobs.

## Stage 4.176 — resilient PDF.js runtime loading

- Prefer the pinned same-origin PDF.js assets used by GitHub Pages and Android, preserving offline PDF parsing in those packaged deployments.
- Fall back to the exact pinned PDF.js 6.5.438 jsDelivr distribution when a Python wheel installation does not include generated vendor assets.
- Keep PDF document bytes in the browser; the CDN fallback supplies the parser runtime only and does not upload documents.
- Configure the worker, character maps, standard fonts and WASM assets from the same selected asset base.
- Add regression coverage for local-first resolution and the pinned fallback.
- Package version 0.4.136; CI validation pending.

## Stage 4.175 — EPUB archive expansion-ratio guard

- Reject EPUB ZIP members whose declared uncompressed-to-compressed size ratio exceeds 1000:1, before reading package resources.
- Keep existing per-member, aggregate uncompressed-size, member-count, encryption and compression-method limits.
- Add a regression fixture with a highly compressible archive member to prove the rejection path.
- Package version 0.4.135; CI validation pending.

## Stage 4.174 — machine-readable web release metadata

- Publish the package version and development stage as dedicated HTML metadata alongside the visible footer badge and JSON manifest.
- Extend the web build audit to reject missing or stale HTML version/stage metadata.
- Add regression tests for independent version and stage drift in generated web metadata.
- Package version 0.4.134; CI validation pending.

## Stage 4.173 — restore optional Android App Bundle path

- Restore the Play Store App Bundle build as an explicit manual opt-in (build_aab=true) while keeping normal push, pull-request and tagged-release builds APK-only.
- Retain AAB signature verification and clearly named signed/unsigned artifacts without adding AAB publishing to tagged releases.
- Add workflow regression coverage and document the deferred Play Store packaging path.
- Correct project status/version metadata after restoring the optional capability.
- Package version 0.4.133; Android emulator and cross-platform CI validation pending.

## Stage 4.172 — APK-only Android packaging

- Remove the Android App Bundle build task and all AAB staging, verification, upload and release-publishing steps.
- Keep the universal release APK (signed when the project keystore is configured, otherwise explicitly unsigned) and the debug APK.
- Keep Android WebView emulator conversion tests and the temporary signing smoke test, now limited to APK output.
- Update Android build instructions and release artifact regression tests to enforce APK-only delivery.
- Package version 0.4.132; CI validation pending.

## Stage 4.171 — Android release runtime gate

- Run the same API 35 Android WebView instrumentation suite in the tagged release workflow before staging or publishing Android packages.
- Gate tagged releases on offline TXT-to-FB2 conversion, packaged browser assets, the JavaScript download bridge and temporary export cleanup.
- Apply the same KVM-accelerated emulator configuration and bounded boot/test timeouts used by regular Android CI.
- Add release-workflow regression coverage for the emulator test gate.
- Package version 0.4.131; CI validation pending.

## Stage 4.170 — flat Android release assets

- Stage Android release APK and App Bundle outputs in a flat directory before artifact upload.
- Give signed and unsigned APK/AAB outputs explicit, distinct filenames; keep the debug APK separately identifiable.
- Ensure tagged-release artifact merging places Android packages at the release-assets root so the release publisher and SHA-256 manifest include them.
- Apply the same flat artifact layout to regular Android CI downloads and tagged releases.
- Add regression coverage that flat Android packages are included in the release root and checksum manifest.
- Package version 0.4.130; Android emulator, flat APK/AAB staging and ephemeral signing smoke passed in CI run 47008825433; website build/deploy passed in run 47008825408; full cross-platform CI run 47009585982 passed all 14 jobs.

## Stage 4.169 — optional Android release signing

- Add conditional release signing through a project-owned PKCS#12/Java keystore supplied only through GitHub Actions secrets.
- Require all four signing values together; partial configuration fails closed, while an entirely absent configuration produces explicitly unsigned APK/AAB outputs.
- Apply the same signing behavior to normal Android CI artifacts and tagged GitHub releases.
- Verify signed APK and App Bundle signatures before publishing; when no production key is configured, exercise the signing path with an ephemeral CI key after the unsigned artifacts are uploaded.
- Never commit a keystore or use the debug key for production.
- Package version 0.4.129; Android emulator, unsigned artifact packaging and ephemeral signed-build smoke passed in CI run 47008253334; cross-platform CI pending.

## Stage 4.168 — Android release APK packaging

- Build the Android release variant APK with `assembleRelease` in addition to the debug APK and Play Store App Bundle.
- Verify that the release APK contains the offline web application and Android application classes.
- Upload the release APK in regular Android CI artifacts and tagged GitHub releases alongside the AAB and debug APK.
- Keep the release APK unsigned unless a project-owned release keystore is configured; do not silently substitute the debug certificate for a production signing key.
- Package version 0.4.128; Android build and emulator conversion smoke test passed in CI run 47005849095.

## Stage 4.167 — Android WebView conversion smoke test

- Extend Android instrumentation beyond package and asset checks by using a query-gated hook to exercise the local browser converter imported by the real WebView app module.
- Convert a small TXT fixture to FB2 entirely on the emulator, without network access or a conversion server.
- Verify the output filename, non-empty FB2 payload, book title and source text.
- Retain the API 35 emulator checks for packaged assets, the JavaScript download bridge and temporary-file cancellation cleanup.
- Package version 0.4.127; Android emulator TXT-to-FB2 conversion smoke test passed in CI run 47005849095.

## Stage 4.166 — Android WebView runtime verification

- Add Android instrumentation coverage that launches the packaged WebView application on an API 35 emulator.
- Verify the local app origin, JavaScript download bridge, converter module, WebAssembly policy asset and pinned PDF.js module/worker are all available offline.
- Exercise chunked temporary-file creation and abort cleanup through the real JavaScript interface.
- Run the emulator smoke test in Android CI after APK/AAB packaging and artifact verification.
- Package version 0.4.126; CI validation pending.

## Stage 4.165 — Android interrupted-export cleanup

- Remove stale temporary export files left in the app cache after an Android process interruption.
- Delete active and pending temporary exports when the Activity is destroyed, while preserving the Storage Access Framework save flow during normal operation.
- Keep Android exports bounded to temporary app-private storage and avoid accumulating abandoned book copies.
- Package version 0.4.125; CI validation pending.

## Stage 4.164 — browser footnote relationship audit

- Extend the local browser EPUB audit to inspect footnote/endnote, noteref and backlink semantics in each XHTML document.
- Detect orphan notes, noterefs without IDs, noterefs that do not target recognized notes, missing backlinks, broken backlinks, duplicate IDs and missing local fragments.
- Scope IDs and note relationships to their source XHTML document to avoid cross-document ID collisions.
- Display navigation and footnote diagnostics in the GitHub Pages audit report without modifying the EPUB.
- Add browser integration coverage for a valid noteref/backlink pair, an orphan note, a missing backlink and a backlink to the wrong noteref.
- Package version 0.4.124; CI validation pending.

## Stage 4.163 — complete Desktop navigation diagnostics

- Include all navigation audit findings in the Desktop EPUB audit details, including missing fragments, empty fragments, duplicate IDs, ambiguous destinations and note relationship errors.
- Report unresolved internal fragment counts separately from missing package resources.
- Set the audit dialog warning state when either resource or navigation integrity issues are present.
- Rename the dialog to EPUB audit to reflect both resource and navigation checks.
- Package version 0.4.123; CI run 46990403274 passed all 14 jobs.

## Stage 4.162 — footnote backlink integrity audit

- Extend the native navigation audit to detect footnotes without incoming noteref links, noterefs without matching backlinks, and backlinks that point to the wrong noteref IDs.
- Validate each noteref/backlink pair, including notes referenced from multiple locations.
- Keep the audit read-only and report relationship issues separately from generic missing fragments and duplicate IDs.
- Surface footnote relationship findings in the Desktop EPUB audit details.
- Add regression tests for orphan notes, missing backlinks, valid multiple references and broken backlink targets.
- Package version 0.4.122; CI run 46989554044 passed all 14 jobs.

## Stage 4.161 — browser srcset tokenization correction

- Fix browser srcset tokenization to recognize actual whitespace separators rather than a literal backslash-s sequence.
- Correctly isolate each URL candidate in srcset, including data URLs with embedded commas, while retaining candidate descriptors and original token spans.
- Ensure audit proposals identify the missing responsive image URL and repair updates only that URL token.
- Browser integration asserts six missing references, five unique suggestions and one ambiguous suggestion, then verifies the repaired srcset and ZIP CRC.
- Package version 0.4.121; CI run 46988700540 passed all 14 jobs.

## Stage 4.160 — browser resource repair audit count regression

- Correct the browser integration fixture's unique-repair expectation after the srcset/data-URL audit: five missing references comprise four unique suggestions and one ambiguous suggestion.
- Keep the separate missing-reference, unique-suggestion and ambiguous-suggestion counts asserted independently.
- No production repair behavior is changed by this correction.
- Package version 0.4.120; CI validation pending.

## Stage 4.159 — responsive image srcset resource repair

- Audit local URL candidates in XHTML srcset attributes in native and browser EPUB resource audits.
- Parse data URLs without splitting their embedded commas; retain each candidate's descriptor and source span.
- Apply approved repairs only to the exact selected URL token, preserving all other candidates and descriptors.
- Add native and browser regression coverage for data-URL candidates and responsive image descriptors.
- Package version 0.4.119; CI validation pending.

## Stage 4.158 — inline CSS resource repair

- Audit local url() references inside XHTML style attributes in native and browser EPUB resource audits.
- Reuse the same source-specific missing-reference and approved-candidate validation used by stylesheet and content-attribute repairs.
- Rewrite only the matching inline CSS token while preserving surrounding declarations and quote style.
- Add native and browser regression coverage for inline style repairs without changing similar literal text.
- Package version 0.4.118; CI run 46985478221 passed all 14 jobs.

## Stage 4.157 — native ambiguous-repair regression coverage

- Add native tests proving that ambiguous CSS and content references require an explicit destination selected from the current audit candidate set.
- Verify relative-path rewriting for the selected CSS import and XHTML attribute.
- Reject an unapproved existing resource path without mutating the source content.
- Package version 0.4.117; CI run 46983663541 passed all 14 jobs.

## Stage 4.156 — interactive ambiguous resource repair

- Expose ambiguous CSS/content resource suggestions as explicit candidate choices in the Desktop application and GitHub Pages interface.
- Keep ambiguous repairs opt-in; unselected proposals are skipped and unique proposals retain their existing approval flow.
- Validate each selected candidate against the fresh audit's exact source, target, reference kind and attribute before applying it.
- Add browser integration coverage selecting one of two same-basename assets and verifying that the chosen target is repaired.
- Package version 0.4.116; CI run 46982882152 passed all 14 jobs.

## Stage 4.155 — exact browser EPUB resource repair

- Audit both CSS url() and @import references, including package-relative query/fragment paths and protocol-relative/external URL exclusions.
- Identify content references by exact source attribute and CSS references by exact stylesheet source.
- Apply repairs only to the audited source file and exact matching attribute/token; do not perform broad string replacement across unrelated package entries.
- Preserve query strings and fragments when generating replacement paths and verify each approved reference still exists before rewriting.
- Extend browser integration coverage for stylesheet imports, CSS URLs, and literal text that resembles a missing resource path.
- Package version 0.4.115; CI run 46981884197 passed all 14 jobs.

## Stage 4.154 — approval-bound EPUB resource repair

- Require CSS and content repair approvals to match a reference that is currently reported missing by the shared audit.
- Restrict each replacement to the candidate set computed for that exact source reference; reject stale suggestions and arbitrary existing-resource rewrites.
- Keep unique and manually selected ambiguous candidates available while ensuring the source book is not modified during analysis.
- Add regression coverage for existing-reference, stale-source, unproposed-destination and valid-candidate cases.
- Package version 0.4.114; included in successful CI run 46981884197.

## Stage 4.153 — actionable EPUB resource repair proposals

- Include conservative missing-resource repair suggestions in the shared cleanup report and `--analyze` JSON output.
- Preserve source location, original URL, unique replacement candidate, ambiguity candidates and reason for each suggestion.
- Keep suggestions strictly advisory: analysis does not rewrite CSS/content references or modify package resources.
- Add regression coverage for CSS and content suggestions and verify that the source book remains unchanged.
- Package version 0.4.113; CI validation pending.

## Stage 4.152 — transitive EPUB resource usage and prune preview

- Build a read-only resource dependency graph from content references, linked CSS, nested @import rules and CSS url() targets.
- Report reachable, unreferenced, protected and prune-candidate package resources; preserve metadata references, cover payloads, package documents, fonts and unknown binary entries conservatively.
- Add explicit approval-only pruning that revalidates the current candidate set and rejects referenced/protected/missing paths and duplicate approvals.
- Add regression tests for transitive CSS reachability, no-mutation analysis, protected resources and explicit pruning.
- Exclude the OPF manifest inventory and cached report from semantic reference roots.
- Surface the dependency graph and prune candidates in `--analyze` JSON without removing resources.
- On explicit pruning, remove corresponding OPF manifest entries and refresh the cached report.
- Package version 0.4.112; full GitHub Actions run 46955962592 passed all 13 jobs, including Python tests, browser integration, web/package smoke, release archive checks and Linux/Windows/macOS x64/arm64 bundles.

## Stage 4.151 — heading-aware chapter split proposals (corrective follow-up)

- Correct heading split proposal estimates to place boundary-heading words in the following segment and count child tails exactly once.
- Add a regression test with multi-word headings.
- CI validation pending.

## Stage 4.151 — heading-aware chapter split proposals

- Extend read-only structure analysis to identify existing direct-child heading boundaries near the configured chapter target.
- Include proposed boundary indices, heading labels and estimated word counts for each resulting segment; proposals remain preview-only and never mutate the book.
- Clearly distinguish oversized content with no safe heading boundary and retain it for manual review.
- Add regression tests for boundary selection, segment estimates, and no-boundary behavior.
- Package version 0.4.111; CI validation pending.

## Stage 4.150 — ambiguous fragment target detection

- Report local links to duplicate IDs as ambiguous; exclude ambiguous IDs from repair suggestions and reject them as repair targets.
- Preserve repairs to unique targets even when unrelated duplicate IDs exist; add regression tests.
- Package version 0.4.110; CI validation pending.

## Stage 4.149 — safe approved navigation-fragment repair

- Restrict repair sources to fragments confirmed missing by the current read-only audit; reject arbitrary mappings and stale sources.
- Validate targets against audited IDs and percent-encode replacement fragments, including Unicode and spaces.
- Keep external and cross-document links untouched; add navigation audit and repair safety regressions.
- Package version 0.4.109; CI validation pending.

## Stage 4.148 — release/web version audit gate

- Add a reusable version audit that checks package/runtime/web manifest, footer, API probe, installed assets and current stage records.
- Add regression coverage for synchronized metadata and deliberate package/stage drift.
- Make the audit a required preflight for GitHub Pages deployment, the main test workflow and desktop release builds.
- Run the same preflight in direct desktop/installer build scripts and reject mismatched installer version overrides.
- Package version 0.4.108; Stage 4.148 CI validation pending.

## Stage 4.147 — web/build version synchronization

- Add a committed web version manifest and display the version in the GitHub Pages/self-hosted footer.
- Compare the static web manifest against the self-hosted API runtime version and flag stale web/server asset combinations.
- Include the manifest in installed web assets and add regression checks tying web, package, runtime, README, CHANGELOG and ROADMAP versions/stages together.
- Package version 0.4.108; CI validation pending.

## Stage 4.146 — package version and release-status consistency

- Correct the package/runtime version mismatch introduced during Stage 4.145: synchronize `pyproject.toml`, runtime `__version__`, README and stage records to 0.4.108.
- Extend the version consistency regression test to verify that the latest CHANGELOG and ROADMAP entries identify the same package version and stage.
- Record Stage 4.145's full CI result as passed (run 46892050703); all 13 jobs succeeded, including browser integration, source checkpoint and Windows/Linux/macOS x64/arm64 bundles.
- Package version 0.4.108; CI validation pending.
- Initial CI exposed a wording mismatch in the new roadmap-version assertion (the roadmap said “synchronize ... to 0.4.108” without the literal “version” marker). The roadmap entry now states the package version explicitly.

## Stage 4.145 follow-up — clean static API capability probe

- The browser integration fixture now answers the same-origin health capability probe with an explicit unavailable status, rather than letting the static file server emit a noisy 404.
- The test still verifies that only health/formats discovery endpoints are permitted and that no conversion API or external service is used.
- Version remains 0.4.107; corrective CI validation pending.

## Stage 4.145 — GitHub Pages API discovery regression

- Update the browser integration guard to permit the same-origin `GET /api/health` and `GET /api/formats` capability probes used to detect the optional self-hosted backend.
- Continue to reject unexpected API endpoints, ensuring GitHub Pages conversion, EPUB audit, repair and verification remain browser-local and do not call the server conversion endpoint.
- Package version 0.4.107. CI validation pending.

## Stage 4.144 — same-origin self-hosted web conversion

- Detect the project's own `/api/health` and `/api/formats` endpoints when the web UI is hosted by the native server.
- Route supported conversions through `/api/convert` with the selected native output format and conversion options; download the server-produced file.
- Keep GitHub Pages fully functional with the local browser engine when no same-origin API exists.
- Preserve local conversion as a fallback for formats or routes not exposed by the server API; never redirect files to a third-party conversion service.
- Update the web UI status and deployment documentation to distinguish self-hosted server mode from GitHub Pages local mode.
- Package version 0.4.106; initial CI identified a stale runtime version and an outdated test expectation; both were corrected. The Stage 4.144 entry formatting was also normalized. Corrective CI pending.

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

- Reject malformed OPC relationship parts, missing relationship fields and duplicate relationship IDs.
- Reject ambiguous relationship-part paths rather than selecting an arbitrary ZIP member.
- Ignore external relationships when resolving internal body and image resources.
- Add regression tests for duplicate IDs and ambiguous relationship parts.
- Package version 0.4.100; full GitHub Actions run 46872612155 passed (445 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded).

## Stage 4.137 — FB3 OPC relationship resolution and nesting limits

- Resolve FB3 body and image relationship targets according to OPC source-part-relative URI semantics, while retaining package-absolute target support.
- Reject unsafe normalized relationship paths and malformed relationship-part locations.
- Limit nested FB3 package recursion to prevent deeply nested wrapper denial-of-service.
- Add regression tests for relative image targets and excessive nesting.
- Package version 0.4.99; full GitHub Actions run 46871471978 passed (443 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded).

## Stage 4.136 — FictionBook ZIP variants and FB3 package support

- Add native import/export for FB2 ZIP (.fb2.zip) and FB3 (.fb3, .fb3.zip) in the conversion engine.
- Add safe ZIP member validation, nested FB3 package handling, OPC relationship-based image resources, and compound-extension dispatch.
- Wire FictionBook variants into CLI analysis, desktop output selection, web API, and local browser conversion.
- Add native conversion, archive, metadata, image-resource and web dispatch regression tests.
- Package version 0.4.98; full GitHub Actions run 46868688382 passed (441 tests passed, 1 skipped; browser FB2 ZIP/FB3/FB3.zip round-trips and all platform bundles successful).

## Stage 4.135 — preserve attributes on semantic inline Markdown nodes

- Preserve attributes on `strong`, `em`, `del`, `code`, links and images by using safe raw HTML when Markdown syntax cannot represent the attributes.
- Add serializer coverage for formatting, link and image attributes.
- Package version 0.4.97; full GitHub Actions run 46865444009 passed.

## Stage 4.134 — preserve attributes on inline HTML spans

- Preserve semantic `span` attributes in Markdown export using the safe raw-HTML serializer.
- Add nested-inline round-trip coverage for `class` and `data-kind` attributes.
- Package version 0.4.96; full GitHub Actions run 46863217200 passed.

## Stage 4.133 — strict ZIP end-of-directory handling

- Locate the ZIP end-of-central-directory record by validating its comment length against the actual end of the archive.
- Ignore signature-shaped bytes embedded inside a valid ZIP comment.
- Reject trailing bytes after the declared ZIP comment.
- Add browser regression coverage for valid signature-containing comments and trailing-data rejection.
- Package version 0.4.95; full GitHub Actions run 46861256855 passed.

## Stage 4.132 — browser ZIP extra-field validation

- Parse ZIP extra-field TLV records in both central-directory and local headers.
- Reject truncated extra-field headers and payloads before reading package resources.
- Add a browser integration regression fixture proving malformed EPUB extra fields fail closed.
- Package version 0.4.94; validated by full GitHub Actions run 46861256855.

## Stage 4.131 — release ZIP directory-entry consistency

- Reject ZIP entries whose trailing-slash directory name conflicts with regular-file metadata.
- Reject directory entries containing payload data.
- Include directory entry sizes in archive limits and stream every member for actual-size and CRC validation, including malformed directory entries.
- Add regression tests for mode mismatch and non-empty directory entries.
- Package version 0.4.93; validated by full GitHub Actions run 46861256855.

## Stage 4.130 — Unicode-normalized release ZIP path audit

- Require archive paths to use Unicode NFC normalization.
- Detect path collisions after NFC normalization and case folding, preventing extraction ambiguity on normalization-insensitive filesystems.
- Add regression coverage for non-NFC path rejection and composed/decomposed Unicode collisions.
- Package version 0.4.92; validated by full GitHub Actions run 46861256855.

## Stage 4.129 — Python-version audit failure-path regression

- Restore the expected actionable mismatch diagnostic when any setup-python step bypasses the shared .python-version file.
- Reject workflows that contain no setup-python steps rather than silently accepting an empty audit.
- Add regression coverage for the missing-step case.
- Fixes a CI failure in the Python-version audit: 425 tests passed, 1 skipped, and 1 assertion failed because the diagnostic changed; the failure was reproduced from the workflow log.
- Package version 0.4.91; validation of the corrective commit pending.

## Stage 4.128 — portable release ZIP path hardening

- Reject non-canonical archive paths, control characters, colon/alternate-data-stream components, Windows reserved device names, and path components ending in a dot or space.
- Require directory-mode ZIP entries to use a trailing slash.
- Add regression cases for cross-platform path ambiguity and directory-entry metadata.
- Package version 0.4.90; CI validation pending.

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

## Stage 4.123 — portable desktop bundle layout regression tests

- Test that the portable Windows archive includes the executable and `data/` runtime layout and excludes the separate installer.
- Verify the PyInstaller build invocation explicitly uses `--contents-directory data`.
- Package version 0.4.85; CI validation pending.

## Stage 4.122 — Python-version audit YAML coverage and regression tests

- Extend the shared Python pin audit to inspect both `.yml` and `.yaml` workflow files.
- Add regression coverage for shared pin configuration, hard-coded versions in both extensions, and setup-python steps that bypass `.python-version`.
- Package version 0.4.84; CI validation pending.

## Stage 4.121 — package and README version consistency guard

- Add a test that parses the authoritative project version from `pyproject.toml`.
- Verify runtime `__version__` and the README development-status version match exactly.
- Prevent the version/status drift found during Stage 4.120 from recurring.
- Package version 0.4.83.

## Stage 4.120 — document browser/native format parity accurately

- Update the README Pages feature summary to include the implemented browser MOBI6, AZW, AZW3/AZW8, HTML, DOCX, ODT, RTF and PDF routes.
- Distinguish browser-disabled KFX from the optional native DRM-free KFX backend.
- Preserve the local-only GitHub Pages architecture and PDF OCR/rasterization limitations.
- Package version 0.4.82.

## Stage 4.119 — reconcile browser format-policy documentation

- Correct the WebAssembly format-policy guide to match the verified output routes: browser MOBI6, AZW3/AZW8, PDF and AZW routes are enabled.
- Explicitly state that browser KFX output remains disabled; the native optional KFX backend is a separate capability.
- Add a route-level regression assertion that the browser never advertises KFX output.
- Package version 0.4.81.

## Stage 4.118 — single-pass browser DOCX table cell rendering

- Handle table cells before generic child rendering so block/inline cell content is rendered exactly once.
- Avoid duplicate side effects when cells contain images, hyperlinks or bookmarks; retain the multi-paragraph and bold-header behavior from Stage 4.117.
- Keep generated DrawingML IDs deterministic and avoid consuming unused IDs while traversing table cells.
- Package version 0.4.80.

## Stage 4.117 — valid block structure in browser DOCX table cells

- Render table-cell block children as independent Word paragraphs instead of nesting `w:p` elements inside another paragraph.
- Preserve multiple paragraphs and headings/lists within cells; use inline wrapping only when a cell has no block children.
- Apply bold run properties to table header cells.
- Add browser integration checks for paragraph counts, absence of nested paragraphs and header emphasis.
- Package version 0.4.79.

## Stage 4.116 — unique DrawingML IDs for browser DOCX images

- Allocate document-wide unique IDs for each emitted `wp:docPr` and `pic:cNvPr` drawing, including repeated uses of the same image across chapters.
- Add a second image occurrence to the EPUB fixture and verify that both OOXML drawing ID sets contain unique values.
- Package version 0.4.78.

## Stage 4.115 — preserve image aspect ratios in browser DOCX export

- Decode embedded browser images before DOCX assembly and compute DrawingML extents from source pixel dimensions at 96 DPI.
- Constrain images to a 6 × 8.5 inch content box without distorting aspect ratio; retain a safe 1-inch square fallback when decoding is unavailable.
- Add a valid 800 × 400 EPUB image fixture and assert the emitted DOCX drawing extent preserves its 2:1 ratio.
- Package version 0.4.77.

## Stage 4.114 — DOCX cross-chapter fragment navigation

- Scope browser DOCX bookmarks per chapter so duplicate HTML IDs in different chapters remain unambiguous.
- Resolve relative EPUB spine links and convert cross-chapter fragment links into Word anchor hyperlinks when their target chapter contains the referenced ID.
- Extend the browser EPUB fixture with a second spine chapter and add EPUB → DOCX assertions for the cross-chapter hyperlink and target bookmark.
- Package version 0.4.76.

## Stage 4.113 — preserve DOCX hyperlinks and local bookmarks in browser export

- Generate OOXML hyperlink relationships for external HTTP(S) and mailto links in browser DOCX output.
- Preserve same-document fragment links as Word hyperlinks and emit matching bookmarks for elements carrying the referenced IDs.
- Retain nested inline formatting inside hyperlinks and add browser assertions for relationship targets, anchor references and bookmark targets.
- Package version 0.4.75.

## Stage 4.112 — preserve nested inline styles in browser DOCX export

- Replace flattened strong/emphasis/strike rendering with recursive run-property propagation in the browser DOCX writer.
- Preserve combined formatting on nested text, including bold+italic and bold+strikethrough, instead of flattening nested inline nodes to plain text.
- Add a Markdown → DOCX browser round-trip assertion that inspects the OOXML run properties.
- Package version 0.4.74.

## Stage 4.111 — browser ZIP compression fallback and package coverage

- Add an integration path with `CompressionStream` disabled to verify graceful, valid stored-entry fallback rather than a failed browser conversion.
- Assert DEFLATE on EPUB navigation, DOCX document XML and ODT content XML; verify EPUB/ODT `mimetype` remains first and stored.
- Reconcile historical changelog notes that described browser ZIP output as store-only before Stage 4.110.
- Package version 0.4.73.

## Stage 4.110 — browser ZIP DEFLATE compression

- Add standards-compliant raw DEFLATE compression to the browser ZIP writer for compressible document resources.
- Keep EPUB and ODT `mimetype` entries first and stored; avoid recompressing already-compressed image, media, archive and PDF payloads.
- Fall back to valid stored entries when the browser lacks raw DEFLATE support or compression does not reduce size.
- Convert package writers to asynchronous ZIP assembly and add browser assertions for entry order and compression methods.
- Package version 0.4.72.

## Stage 4.109 — EPUB navigation fallback correctness

- Collect EPUB 3 navigation links only from a recognized `epub:type="toc"` nav; do not promote landmarks or page-list links into chapter TOC entries.
- When the EPUB 3 navigation document has no TOC nav, use the NCX navigation map for source labels and hierarchy.
- Add browser regression coverage with landmarks, page-list and NCX entries; verify that only the NCX editorial entry is retained.
- Package version 0.4.71.

## Stage 4.108 — Unicode-aware browser chapter analysis

- Corrected browser long-chapter word counting to use Unicode property escapes for letters and numbers, so non-Latin text such as Cyrillic is counted as words rather than being ignored.
- Added browser integration coverage for Russian chapter analysis and the localized 125-word report.
- This is advisory analysis only; chapter content and split boundaries are not changed by the recommendation feature.

## Stage 4.107 — browser chapter split target enforcement

- Made the browser chapter splitter honor the configured target size instead of splitting at every heading regardless of size.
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
