package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SafOutputPolicyTest {
    @Test
    fun preservesSimpleExtensionAfterVeryLongTitle() {
        val result = SafOutputPolicy.sanitizeOutputFileName("a".repeat(700) + ".pdf")

        assertTrue(result.endsWith(".pdf"))
        assertTrue(result.length <= 180)
        assertEquals("application/pdf", SafOutputPolicy.outputMimeType(result))
    }

    @Test
    fun preservesCompoundEbookExtensionsAfterVeryLongTitle() {
        val kepub = SafOutputPolicy.sanitizeOutputFileName("a".repeat(700) + ".kepub.epub")
        val fb2Zip = SafOutputPolicy.sanitizeOutputFileName("b".repeat(700) + ".fb2.zip")
        val fb3Zip = SafOutputPolicy.sanitizeOutputFileName("c".repeat(700) + ".fb3.zip")

        assertTrue(kepub.endsWith(".kepub.epub"))
        assertTrue(fb2Zip.endsWith(".fb2.zip"))
        assertTrue(fb3Zip.endsWith(".fb3.zip"))
        assertTrue(kepub.length <= 180)
        assertTrue(fb2Zip.length <= 180)
        assertTrue(fb3Zip.length <= 180)
        assertEquals("application/epub+zip", SafOutputPolicy.outputMimeType(kepub))
        assertEquals("application/zip", SafOutputPolicy.outputMimeType(fb2Zip))
        assertEquals("application/zip", SafOutputPolicy.outputMimeType(fb3Zip))
    }

    @Test
    fun sanitizesTraversalControlsAndReservedDeviceNames() {
        assertEquals(".._.._book.pdf", SafOutputPolicy.sanitizeOutputFileName("../../book.pdf"))
        assertEquals("_con.pdf", SafOutputPolicy.sanitizeOutputFileName("CON.pdf"))
        assertEquals("bad_name.pdf", SafOutputPolicy.sanitizeOutputFileName("bad\u202Ename.pdf"))
        assertEquals("bad_name.pdf", SafOutputPolicy.sanitizeOutputFileName("bad\nname.pdf"))
    }

    @Test
    fun doesNotSplitUnicodeSurrogatePairsWhenBoundingTheName() {
        val result = SafOutputPolicy.sanitizeOutputFileName("a".repeat(175) + "😀" + ".pdf")

        assertTrue(result.endsWith(".pdf"))
        assertTrue(result.length <= 180)
        assertFalse(result.any { Character.isLowSurrogate(it) } && result.none { Character.isHighSurrogate(it) })
        assertFalse(result.any { Character.isHighSurrogate(it) } && result.none { Character.isLowSurrogate(it) })
    }

    @Test
    fun mapsSupportedFormatsToCanonicalMimeTypes() {
        assertEquals("application/epub+zip", SafOutputPolicy.outputMimeType("book.kepub.epub"))
        assertEquals("application/xml", SafOutputPolicy.outputMimeType("book.fb2"))
        assertEquals("application/zip", SafOutputPolicy.outputMimeType("book.fbz"))
        assertEquals("application/vnd.openxmlformats-officedocument.wordprocessingml.document", SafOutputPolicy.outputMimeType("book.docx"))
        assertEquals("application/octet-stream", SafOutputPolicy.outputMimeType("book.unknown"))
    }
}
