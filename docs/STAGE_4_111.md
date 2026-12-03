## Stage 4.111 — browser ZIP compression fallback and package coverage

Browser integration now explicitly disables the `CompressionStream` global and confirms that conversion still emits a valid stored ZIP instead of failing. The suite also checks DEFLATE compression for EPUB navigation, DOCX document XML and ODT content XML, while asserting that EPUB/ODT `mimetype` remains first and stored.

Historical changelog statements about store-only browser ZIP output are marked as superseded by Stage 4.110.

Package version: 0.4.73.
