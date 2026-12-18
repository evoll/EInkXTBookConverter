package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class PdfOcrPolicyTest {
    @Test
    fun acceptsOnlyBundledOfflineLanguageCombinations() {
        assertEquals("rus+eng", PdfOcrPolicy.normalizeLanguage("RUS+ENG"))
        assertEquals("rus", PdfOcrPolicy.normalizeLanguage(" rus "))
        assertEquals("eng", PdfOcrPolicy.normalizeLanguage("Eng"))
    }

    @Test
    fun rejectsLanguagesWithoutBundledModels() {
        assertThrows(IllegalArgumentException::class.java) {
            PdfOcrPolicy.normalizeLanguage("deu+eng")
        }
        assertThrows(IllegalArgumentException::class.java) {
            PdfOcrPolicy.normalizeLanguage("ara")
        }
        assertThrows(IllegalArgumentException::class.java) {
            PdfOcrPolicy.normalizeLanguage("")
        }
    }
}
