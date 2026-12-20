package com.einkxt.flutter

import java.util.Locale

/**
 * Keep Android's offline OCR language choices aligned with the models bundled in the APK.
 */
internal object PdfOcrPolicy {
    private val bundledLanguages = setOf("rus", "eng", "rus+eng")
    private const val AUTO_OCR_TEXT_THRESHOLD = 24

    fun shouldRecognize(mode: String, selectableText: String): Boolean {
        require(mode in setOf("off", "auto", "all")) {
            "PDF OCR mode must be off, auto or all."
        }
        return when (mode) {
            "off" -> false
            "all" -> true
            else -> selectableText.count { !it.isWhitespace() } < AUTO_OCR_TEXT_THRESHOLD
        }
    }

    fun normalizeLanguage(language: String): String {
        val normalized = language.trim().lowercase(Locale.ROOT)
        require(normalized in bundledLanguages) {
            "Offline Android OCR supports Russian and English only."
        }
        return normalized
    }
}
