package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import kotlin.io.path.createTempDirectory

class CacheTempCleanupTest {
    @Test
    fun removesOnlyOwnedTopLevelTemporaryFiles() {
        val cache = createTempDirectory("einkxt-cache-cleanup-").toFile()
        val folderImport = File(cache, "einkxt-folder-123-0.bin").apply { writeText("import") }
        val batchOutput = File(cache, "einkxt-output-456.bin").apply { writeText("output") }
        val unrelated = File(cache, "other-cache.bin").apply { writeText("keep") }
        val ownedDirectory = File(cache, "einkxt-folder-nested").apply { mkdir() }

        try {
            assertEquals(2, CacheTempCleanup.removeOrphanedFiles(cache))
            assertFalse(folderImport.exists())
            assertFalse(batchOutput.exists())
            assertTrue(unrelated.exists())
            assertTrue(ownedDirectory.exists())
        } finally {
            cache.deleteRecursively()
        }
    }

    @Test
    fun handlesMissingOrNonDirectoryCacheRoots() {
        val missing = File(System.getProperty("java.io.tmpdir"), "einkxt-missing-${System.nanoTime()}")
        val regularFile = File.createTempFile("einkxt-cache-root-", ".tmp")
        try {
            assertEquals(0, CacheTempCleanup.removeOrphanedFiles(missing))
            assertEquals(0, CacheTempCleanup.removeOrphanedFiles(regularFile))
        } finally {
            regularFile.delete()
        }
    }
}
