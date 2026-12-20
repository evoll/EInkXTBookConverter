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

    @Test
    fun autoModeRecognizesOnlyPagesWithVeryLittleSelectableText() {
        assertEquals(true, PdfOcrPolicy.shouldRecognize("auto", "  Short page  "))
        assertEquals(false, PdfOcrPolicy.shouldRecognize("auto", "123456789012345678901234"))
        assertEquals(true, PdfOcrPolicy.shouldRecognize("auto", "12345678901234567890123  "))
    }

    @Test
    fun allAndOffModesAreAppliedWithoutLookingAtExistingText() {
        assertEquals(true, PdfOcrPolicy.shouldRecognize("all", "A page with selectable text"))
        assertEquals(false, PdfOcrPolicy.shouldRecognize("off", "A page without text"))
    }

    @Test
    fun rejectsUnknownOcrModes() {
        assertThrows(IllegalArgumentException::class.java) {
            PdfOcrPolicy.shouldRecognize("sometimes", "text")
        }
    }
}
