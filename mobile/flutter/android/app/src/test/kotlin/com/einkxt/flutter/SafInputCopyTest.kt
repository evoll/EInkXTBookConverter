package com.einkxt.flutter

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.OutputStream
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class SafInputCopyTest {
    @Test
    fun copiesBinaryDocumentsAndProducesStableIdentity() {
        val bytes = ByteArray(150_000) { (it % 256).toByte() }
        val output = ByteArrayOutputStream()
        val result = SafInputCopy.copy(ByteArrayInputStream(bytes), output, bytes.size.toLong())
        assertArrayEquals(bytes, output.toByteArray())
        assertEquals(bytes.size.toLong(), result.bytes)
        assertEquals(16, result.fingerprint.length)
        assertEquals(result, SafInputCopy.copy(ByteArrayInputStream(bytes), ByteArrayOutputStream(), bytes.size.toLong()))
        val changed = bytes.copyOf().also { it[10] = (it[10] + 1).toByte() }
        assertTrue(result.fingerprint != SafInputCopy.copy(
            ByteArrayInputStream(changed), ByteArrayOutputStream(), changed.size.toLong()
        ).fingerprint)
    }

    @Test
    fun fingerprintMatchesDartQueueIdentity() {
        val result = SafInputCopy.copy(ByteArrayInputStream("abc".toByteArray()), ByteArrayOutputStream(), 3)
        assertEquals("1a47e90b499375f8", result.fingerprint)
    }

    @Test
    fun rejectsPerFileAndAggregateLimitsBeforeWritingExcess() {
        for ((available, perFile) in listOf(10L to 3L, 3L to 10L)) {
            val output = ByteArrayOutputStream()
            try {
                SafInputCopy.copy(ByteArrayInputStream(ByteArray(4)), output, available, perFile)
                fail("Expected size rejection")
            } catch (_: IllegalStateException) {
                assertEquals(0, output.size())
            }
        }
    }

    @Test
    fun propagatesWriteFailures() {
        val output = object : OutputStream() {
            override fun write(value: Int) { throw IOException("Storage full") }
        }
        try {
            SafInputCopy.copy(ByteArrayInputStream(byteArrayOf(1)), output, 10)
            fail("Expected write failure")
        } catch (error: IOException) {
            assertEquals("Storage full", error.message)
        }
    }
}
