package com.einkxt.flutter

import java.util.Locale

/**
 * Pure filename/MIME policy for Android Storage Access Framework output.
 *
 * Kept independent of Android framework classes so the edge cases can be
 * exercised by ordinary JVM unit tests.
 */
internal object SafOutputPolicy {
    private const val MAX_OUTPUT_NAME_LENGTH = 180
    private const val MAX_INPUT_STEM_CODE_POINTS = 512

    private val reservedDeviceNames = setOf(
        "con", "prn", "aux", "nul",
        "com1", "com2", "com3", "com4", "com5", "com6", "com7", "com8", "com9",
        "lpt1", "lpt2", "lpt3", "lpt4", "lpt5", "lpt6", "lpt7", "lpt8", "lpt9"
    )

    private val compoundExtensions = listOf(".kepub.epub", ".fb2.zip", ".fb3.zip")

    fun sanitizeOutputFileName(fileName: String): String {
        val trimmed = fileName.trim()
        if (trimmed.isEmpty()) return ""

        // Identify the extension before bounding the stem. Otherwise a very
        // long title could consume the input code-point budget and silently
        // drop the extension, causing SAF to receive an octet-stream MIME.
        val lower = trimmed.lowercase(Locale.ROOT)
        val compoundExtension = compoundExtensions.firstOrNull { lower.endsWith(it) }
        val simpleSeparator = trimmed.lastIndexOf('.')
        val simpleExtension = if (simpleSeparator > 0) trimmed.substring(simpleSeparator) else ""
        val extension = compoundExtension ?: simpleExtension.takeIf {
            it.length in 2..40 &&
                it.drop(1).all { character ->
                    character.code < 128 && (character.isLetterOrDigit() || character == '+' || character == '-')
                }
        }.orEmpty()
        val rawStem = if (extension.isNotEmpty()) trimmed.dropLast(extension.length) else trimmed

        val sanitizedBuilder = StringBuilder()
        var offset = 0
        var processedCodePoints = 0
        while (offset < rawStem.length && processedCodePoints < MAX_INPUT_STEM_CODE_POINTS) {
            val codePoint = Character.codePointAt(rawStem, offset)
            val type = Character.getType(codePoint)
            val unsafe = Character.isISOControl(codePoint) ||
                type == Character.FORMAT.toInt() ||
                codePoint == 0x2F || codePoint == 0x5C || codePoint == 0x3A ||
                codePoint == 0x22 || codePoint == 0x3C || codePoint == 0x3E ||
                codePoint == 0x7C || codePoint == 0x3F || codePoint == 0x2A
            if (unsafe) sanitizedBuilder.append('_') else sanitizedBuilder.appendCodePoint(codePoint)
            offset += Character.charCount(codePoint)
            processedCodePoints++
        }

        var stem = sanitizedBuilder.toString().trim().trimEnd('.', ' ')
        if (stem.isEmpty() || stem == "." || stem == "..") stem = "book"
        if (stem.startsWith('.') && stem.indexOf('.', 1) < 0) stem = "book$stem"

        val deviceName = stem.substringBefore('.').lowercase(Locale.ROOT)
        if (deviceName in reservedDeviceNames) stem = "_$stem"

        val boundedStemLength = (MAX_OUTPUT_NAME_LENGTH - extension.length).coerceAtLeast(1)
        val boundedStem = StringBuilder()
        var stemOffset = 0
        while (stemOffset < stem.length) {
            val codePoint = Character.codePointAt(stem, stemOffset)
            val codePointLength = Character.charCount(codePoint)
            if (boundedStem.length + codePointLength > boundedStemLength) break
            boundedStem.appendCodePoint(codePoint)
            stemOffset += codePointLength
        }
        if (boundedStem.isEmpty()) boundedStem.append('b')
        return boundedStem.toString() + extension
    }

    /**
     * Adds a collision suffix without exceeding the SAF filename bound or
     * splitting a Unicode code point. Compound ebook extensions stay intact.
     */
    fun collisionName(fileName: String, index: Int): String {
        require(index >= 2) { "Collision suffix index must be at least 2." }
        val lower = fileName.lowercase(Locale.ROOT)
        val compoundExtension = compoundExtensions.firstOrNull { lower.endsWith(it) }
        val separator = fileName.lastIndexOf('.')
        val simpleExtension = if (separator > 0) fileName.substring(separator) else ""
        val extension = compoundExtension?.let { fileName.takeLast(it.length) } ?: simpleExtension.takeIf {
            it.length in 2..40 && it.drop(1).all { character ->
                character.code < 128 && (character.isLetterOrDigit() || character == '+' || character == '-')
            }
        }.orEmpty()
        val stem = if (extension.isEmpty()) fileName else fileName.dropLast(extension.length)
        val suffix = "_$index"
        val maxStemLength = (MAX_OUTPUT_NAME_LENGTH - extension.length - suffix.length).coerceAtLeast(1)
        val boundedStem = StringBuilder()
        var offset = 0
        while (offset < stem.length) {
            val codePoint = Character.codePointAt(stem, offset)
            val codePointLength = Character.charCount(codePoint)
            if (boundedStem.length + codePointLength > maxStemLength) break
            boundedStem.appendCodePoint(codePoint)
            offset += codePointLength
        }
        if (boundedStem.isEmpty()) boundedStem.append('b')
        return boundedStem.toString() + suffix + extension
    }

    fun outputMimeType(fileName: String): String {
        val lower = fileName.lowercase(Locale.ROOT)
        return when {
            lower.endsWith(".kepub.epub") || lower.endsWith(".epub") -> "application/epub+zip"
            lower.endsWith(".fb2.zip") || lower.endsWith(".fb3.zip") ||
                lower.endsWith(".fb3") || lower.endsWith(".fbz") -> "application/zip"
            lower.endsWith(".fb2") -> "application/xml"
            lower.endsWith(".pdf") -> "application/pdf"
            lower.endsWith(".docx") -> "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            lower.endsWith(".odt") -> "application/vnd.oasis.opendocument.text"
            lower.endsWith(".rtf") -> "application/rtf"
            lower.endsWith(".html") || lower.endsWith(".htm") -> "text/html"
            lower.endsWith(".txt") -> "text/plain"
            lower.endsWith(".md") -> "text/markdown"
            else -> "application/octet-stream"
        }
    }
}
