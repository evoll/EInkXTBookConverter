package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException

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
        assertEquals("_CON.pdf", SafOutputPolicy.sanitizeOutputFileName("CON.pdf"))
        assertEquals("bad_name.pdf", SafOutputPolicy.sanitizeOutputFileName("bad\u202Ename.pdf"))
        assertEquals("bad_name.pdf", SafOutputPolicy.sanitizeOutputFileName("bad\nname.pdf"))
    }

    @Test
    fun doesNotSplitUnicodeSurrogatePairsWhenBoundingTheName() {
        val result = SafOutputPolicy.sanitizeOutputFileName("a".repeat(175) + "😀" + ".pdf")

        assertTrue(result.endsWith(".pdf"))
        assertTrue(result.length <= 180)
        assertEquals(
            result.any { Character.isHighSurrogate(it) },
            result.any { Character.isLowSurrogate(it) }
        )
    }

    @Test
    fun collisionSuffixPreservesSimpleAndCompoundExtensionsWithinTheBound() {
        val simple = SafOutputPolicy.collisionName("a".repeat(176) + ".pdf", 2)
        val compound = SafOutputPolicy.collisionName("b".repeat(700) + ".fb2.zip", 12)

        assertTrue(simple.endsWith("_2.pdf"))
        assertTrue(compound.endsWith("_12.fb2.zip"))
        assertTrue(simple.length <= 180)
        assertTrue(compound.length <= 180)
        assertEquals("application/pdf", SafOutputPolicy.outputMimeType(simple))
        assertEquals("application/zip", SafOutputPolicy.outputMimeType(compound))
    }

    @Test
    fun collisionSuffixNeverSplitsUnicodeSurrogatePairs() {
        val result = SafOutputPolicy.collisionName("a".repeat(173) + "😀" + ".pdf", 2)

        assertTrue(result.endsWith("_2.pdf"))
        assertTrue(result.length <= 180)
        assertFalse(result.any { Character.isHighSurrogate(it) })
        assertFalse(result.any { Character.isLowSurrogate(it) })
    }

    @Test
    fun mapsSupportedFormatsToCanonicalMimeTypes() {
        assertEquals("application/epub+zip", SafOutputPolicy.outputMimeType("book.kepub.epub"))
        assertEquals("application/xml", SafOutputPolicy.outputMimeType("book.fb2"))
        assertEquals("application/zip", SafOutputPolicy.outputMimeType("book.fbz"))
        assertEquals("application/vnd.openxmlformats-officedocument.wordprocessingml.document", SafOutputPolicy.outputMimeType("book.docx"))
        assertEquals("application/octet-stream", SafOutputPolicy.outputMimeType("book.unknown"))
    }
    @Test
    fun closesProviderOutputWhenTemporarySourceCannotBeOpened() {
        val missingSource = File.createTempFile("einkxt-missing-", ".bin").apply { delete() }
        val destination = object : ByteArrayOutputStream() {
            var wasClosed = false

            override fun close() {
                wasClosed = true
                super.close()
            }
        }

        assertThrows(IOException::class.java) {
            SafOutputWriter.copyFileToOutput(missingSource) { destination }
        }
        assertTrue(destination.wasClosed)
    }

    @Test
    fun copiesTemporarySourceAndClosesProviderOutput() {
        val source = File.createTempFile("einkxt-output-", ".bin")
        val expected = "EInkXT SAF output".toByteArray()
        source.writeBytes(expected)
        val destination = object : ByteArrayOutputStream() {
            var wasClosed = false

            override fun close() {
                wasClosed = true
                super.close()
            }
        }

        try {
            SafOutputWriter.copyFileToOutput(source) { destination }

            assertTrue(destination.wasClosed)
            assertTrue(expected.contentEquals(destination.toByteArray()))
        } finally {
            source.delete()
        }
    }

}
