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

- Keep desktop verification available through manual workflow dispatch.
- Require core tests for source checkpoints without waiting on optional desktop runners.
- Synchronize version 0.4.459 and Android build 4459. Desktop releases remain deferred.

## Stage 4.458 — resume Android batches

- Resume stopped batches without reprocessing completed books.
- Retain collision-safe names and counts for the current session.
- Synchronize version 0.4.458 and Android build 4458. Desktop releases remain deferred.

## Stage 4.457 — Android batch stopping

- Stop scheduling new Android batches on request. Active conversions and saves finish first.
- Preserve completed outputs and show the saved count.
- Synchronize version 0.4.457 and Android build 4457. Desktop releases remain deferred.

## Stage 4.456 — browser batch recovery

- Continue a browser batch after individual conversion or save failures.
- Report per-file errors and the number of successful conversions.
- Test recovery in Chromium, Firefox and WebKit.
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

- Improve file selection, queue readability and responsive conversion controls.
- Show progress and saved-file counts in the fixed footer, with Russian and English labels.
- Validate on compact and enlarged-text layouts in Flutter widget tests.
- Synchronize version 0.4.446 and Android build 4446. Desktop releases remain deferred.

## Stage 4.445 — corpus fidelity checks

- Expand real-book tests to all FictionBook archive variants and compare text, metadata and image hashes.
- Continue public beta acceptance with DOCX/PDF corpus coverage, physical Android tests and VPS deployment validation.
- Synchronize version 0.4.445 and Android build 4445. Desktop releases remain deferred.

## Stage 4.444 — real-book conversion checks

- Fix native multi-body FB3 export, mixed-content duplication and cleanup tail loss.
- Validate FB2.zip and FB3.zip text and add reproducible public-domain corpus smoke tests.
- Run the corpus before public beta and retain physical Android and VPS checks in the acceptance checklist.
- Synchronize version 0.4.444 and Android build 4444. Desktop releases remain deferred.

## Stage 4.443 — public beta preparation

- Default Android to offline conversion and require explicit consent for server use.
- Include a self-hosted API deployment archive in tagged releases.
- Improve Android import and queue presentation. Review the [Web layout options](WEB_LAYOUT_OPTIONS.md).
- Follow the [public beta checklist](PUBLIC_RELEASE.md) for device, corpus, browser and VPS validation.
- Synchronize version 0.4.443 and Android build 4443. Desktop releases remain deferred.

## Stage 4.442 — repair compound archive import

- Fix Android single-file and folder imports for FB2.zip and FB3.zip, including cache handoff and relative paths.
- Cover archive path aliases, legacy FB2 encoding and custom FB3 package relationships in regression tests.
- Synchronize version 0.4.442 and Android build 4442. Desktop releases remain deferred.

## Stage 4.441 — preserve DOCX notes in offline Android conversion

- Import Word footnotes and endnotes from relationship-resolved package parts in the Flutter converter, keeping repeated references and note bodies in the book model.
- Preserve note references and bodies through Android HTML, EPUB 2/3, FB2, DOCX, ODT, RTF, TXT and Markdown exports.
- Synchronize package version 0.4.441, Web stage 4.441 and Android build 4441. Desktop release artifacts remain deferred.

## Stage 4.440 — preserve DOCX notes in browser conversion

- Read Word footnotes and endnotes through their OPC relationships and preserve note bodies, note kind and repeated references in the browser's semantic HTML model.
- Keep note navigation and content through browser HTML and EPUB 3 exports, including package-relative note part targets.
- Restore macOS targets to the desktop release matrix; defer release jobs until the complete product release.
- Synchronize package version 0.4.440, Web stage 4.440 and Android build 4440. No desktop release artifacts are published during this development stage.

## Stage 4.439 — preserve DOCX footnotes and endnotes

- Import standard Word footnote/endnote package parts and map their references, note bodies and note kind into the shared semantic book model.
- Export semantic footnotes/endnotes to native OOXML parts with relationships, content types, separator records and stable reference targets.
- Cover round trips with repeated references and both note kinds. This stage covers the Python native engine used by Desktop and self-hosted API; offline Android and static browser adapters retain their documented limits.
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

## Stage 4.435 — validate Android EPUB exports with EPUBCheck

- Generate representative EPUB 2, EPUB 3 and KEPUB packages through the offline Flutter conversion service, including prose and ordered lists.
- Validate Android-generated packages with hash-pinned official EPUBCheck 5.4.0 in Android CI.
- Keep prose beginning with words or numbers as paragraphs unless a list marker has its required period.
- Serialize EPUB 2 ordered-list markers without XHTML 1.1-forbidden `type`, `start` or `value` attributes.
- Omit the redundant stylesheet link `type` attribute rejected by EPUB 2's XHTML 1.1 DTD.
- Synchronize package version 0.4.435 with web stage 4.435 and Android build 4435.

## Stage 4.434 — EPUBCheck validation in CI

- Validate native exporter EPUB 2, EPUB 3 and KEPUB samples with pinned official EPUBCheck 5.4.0 in pull request and release workflows.
- Verify the downloaded validator archive against its published SHA-256 digest.
- Keep EPUB 2 package and XHTML metadata within the EPUB 2 OPF and XHTML 1.1 schemas.
- Synchronize package version 0.4.434 with web stage 4.434 and Android build 4434.

## Stage 4.433 — Kobo spans in Android KEPUB exports

- Generate `koboSpan` reading-location markers in KEPUB output from Flutter/Android, matching the existing Desktop capability.
- Preserve text order across inline links and image placeholders and keep standard EPUB output unchanged.
- Synchronize package version 0.4.433 with web stage 4.433 and Android build 4433.

## Stage 4.432 — preserve Android PDF pages in EPUB

- Keep each rendered source page as a full-page image in a matching EPUB section, with selectable PDF text or offline OCR text following the image.
- Allow users to disable page preservation and keep the existing reflowed-text conversion.
- Limit PDF input to the existing Android page and OCR caps, each JPEG to 32 MiB and aggregate JPEG output to 64 MiB.
- Synchronize package version 0.4.432, web stage 4.432 and Android build 4432.

## Stage 4.431 — selectable browser-generated PDF text

- Keep raster pages as the visual layer and overlay invisible Unicode text captured from the same layout pass.
- Bundle the pinned PDF engine and Latin/Cyrillic fonts in the installed Web package and GitHub Pages build.
- Synchronize package version 0.4.431, web stage 4.431 and Android build 4431.

## Stage 4.430 — bound browser PDF text processing

- Count selectable PDF text and OCR output together against the 16-million-character browser limit before continuing page processing.
- Include the browser searchable-PDF module in the installed web asset set.
- Synchronize package version 0.4.430 with Stage 4.430 and Android build 4430.

## Stage 4.429 — restore Desktop PDF OCR settings

- Restore the saved PDF OCR mode and DPI when Desktop starts, and preserve custom Tesseract language codes in the editable language field.
- Synchronize package version 0.4.328, web stage 4.429 and Android build 4429.

## Stage 4.428 — honor Android PDF OCR mode for text conversion

- Extract selectable PDF text on-device and preserve it in PDF-to-book/document conversions when OCR is off or when auto mode identifies enough page text.
- OCR only pages selected by auto/all mode and forward the user's mode to the searchable-PDF route.
- Keep Android input, page, OCR-page, render-pixel and output-text bounds.
- Synchronize package version 0.4.327, web stage 4.428 and Android build 4428.

## Stage 4.427 — Android OCR mode parity and Metalio profiles

- Honor PDF OCR mode for Android searchable output: auto skips pages with at least 24 non-whitespace selectable characters, all OCRs every page, and off is rejected with a localized explanation.
- Add Metalio E-Ink 4 (800 × 480) and E-Ink 4 Plus (684 × 1216) profiles across the shared Python settings, Desktop, browser and Android catalogs.
- Synchronize package version 0.4.326, web stage 4.427 and Android build 4427.

## Stage 4.426 — offline searchable PDF output on Android

- Add an opt-in Android PDF-to-PDF route that preserves source pages and appends invisible OCR words, with Russian and English offline support.
- Map word bounds through PDF crop boxes and right-angle page rotations; embed a Unicode-capable system font and enforce app input, native input/output, page, render and text limits.
- Keep PDF-to-ebook/document conversion on its existing reflowed-text path by default.
- Synchronize package version 0.4.325, web stage 4.426 and Android build number 4426.

## Stage 4.425 — searchable PDF output in GitHub Pages

- Add an opt-in browser-local PDF-to-PDF OCR path that preserves original pages and overlays invisible selectable text at recognized word positions.
- Map OCR word boxes to PDF user coordinates through PDF.js page transforms, including rotation and crop, and fit overlay text to each box.
- Bundle pinned Unicode-capable PDF editing dependencies and fonts for static same-origin processing.
- Preserve the existing browser PDF output as the default. Apply input, page, OCR-page, render-pixel and output-text safety limits and release resources on failures.
- Synchronize package version 0.4.324, web stage 4.425 and Android build number 4425.

## Stage 4.424 — release browser PDF page memory promptly

- Release PDF.js page resources after text extraction/OCR on every page, including pages that need no OCR and exceptional processing paths.
- Clear the OCR canvas in per-page cleanup; preserve document/worker teardown and existing safety limits.
- Synchronize package version 0.4.323, web stage 4.424 and Android build number 4424.

## Current cross-platform PDF gaps

- Desktop and the self-hosted native API support selectable reflowed PDF export and optional searchable PDF output that preserves source page artwork.
- GitHub Pages supports both opt-in source-preserving searchable PDF output for PDF input and reflowed book-to-PDF output with an invisible selectable text layer over the rendered page artwork.
- Android can OCR PDF input offline and can optionally retain original pages in a searchable PDF output.
- Android PDF-to-EPUB can retain page images alongside extracted/OCR text; other PDF-to-book/document outputs keep reflowed text. PDF-to-PDF can preserve original page artwork and add an invisible text layer. See [PDF OCR across platforms](PDF_OCR.md) for modes and safety limits.

## Stage 4.423 — page-accurate searchable PDF overlays

- Map OCR word boxes back through PDFium page coordinates so intrinsic rotation and effective crop are reflected in placement; rotate and width-fit invisible text within each mapped box.
- Offset overlay coordinates for non-zero MediaBox origins and preserve visible page artwork and geometry.
- Close page/bitmap resources, reject in-place source overwrite, and replace output atomically from a unique temporary sibling file.
- Synchronize package version 0.4.322, web stage 4.423 and Android build number 4423.

## Stage 4.422 — searchable scanned PDF output

- Add optional PDF-to-PDF OCR output that retains the original PDF pages and overlays invisible, selectable text at recognized word positions.
- Use the existing OCR language, mode and DPI settings; enforce the 256 MiB source, 1,000-page, 10-megapixel-per-page and 16 Mi-character bounds.
- Expose the option in Desktop and native conversion API settings; leave ordinary reflowed PDF export as the default.
- Synchronize package version 0.4.321, web stage 4.422 and Android build number 4422.

## Stage 4.421 — bound Android OCR memory and model selection


