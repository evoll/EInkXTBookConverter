package com.einkxt.flutter

import java.util.Locale

/**
 * Keep Android's offline OCR language choices aligned with the models bundled in the APK.
 */
internal object PdfOcrPolicy {
    private val bundledLanguages = setOf("rus", "eng", "rus+eng")

    fun normalizeLanguage(language: String): String {
        val normalized = language.trim().lowercase(Locale.ROOT)
        require(normalized in bundledLanguages) {
            "Offline Android OCR supports Russian and English only."
        }
        return normalized
    }
}
