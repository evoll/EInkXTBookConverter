package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.File
import java.io.RandomAccessFile
import kotlin.io.path.createTempDirectory

class CacheTempPolicyTest {
    @Test
    fun acceptsOnlyOwnedTopLevelOutputHandoffs() {
        val cache = createTempDirectory("einkxt-output-policy-").toFile()
        val owned = File(cache, "einkxt-output-123-abcd.bin").apply { writeText("book") }
        val unrelated = File(cache, "settings.json").apply { writeText("private") }
        val nested = File(cache, "nested").apply { mkdir() }
        val nestedOwned = File(nested, "einkxt-output-123-abcd.bin").apply { writeText("book") }

        try {
            assertEquals(owned.canonicalFile, CacheTempPolicy.validateOutputFile(cache, owned.path))
            assertThrows(IllegalArgumentException::class.java) {
                CacheTempPolicy.validateOutputFile(cache, unrelated.path)
            }
            assertThrows(IllegalArgumentException::class.java) {
                CacheTempPolicy.validateOutputFile(cache, nestedOwned.path)
            }
        } finally {
            cache.deleteRecursively()
        }
    }

    @Test
    fun rejectsFilesOutsideCacheAndFilesAboveTheTransferLimit() {
        val cache = createTempDirectory("einkxt-output-policy-").toFile()
        val outside = File.createTempFile("einkxt-output-", ".bin")
        val oversized = File(cache, "einkxt-output-oversized-123.bin").apply {
            RandomAccessFile(this, "rw").use { file ->
                file.setLength(CacheTempPolicy.MAX_OUTPUT_BYTES + 1)
            }
        }

        try {
            assertThrows(IllegalArgumentException::class.java) {
                CacheTempPolicy.validateOutputFile(cache, outside.path)
            }
            assertThrows(IllegalArgumentException::class.java) {
                CacheTempPolicy.validateOutputFile(cache, oversized.path)
            }
        } finally {
            cache.deleteRecursively()
            outside.delete()
        }
    }

    @Test
    fun rejectsMissingHandoffs() {
        val cache = createTempDirectory("einkxt-output-policy-").toFile()
        try {
            assertThrows(IllegalArgumentException::class.java) {
                CacheTempPolicy.validateOutputFile(cache, File(cache, "einkxt-output-missing.bin").path)
            }
        } finally {
            cache.deleteRecursively()
        }
    }
}
