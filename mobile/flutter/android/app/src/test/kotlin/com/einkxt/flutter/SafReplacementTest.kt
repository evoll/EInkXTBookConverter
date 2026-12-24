package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.IOException

class SafReplacementTest {
    @Test
    fun removesBackupOnlyAfterSuccessfulReplacement() {
        val events = mutableListOf<String>()
        val result = SafReplacement.replace("old", "new", "backup", "final",
            rename = { document, name -> events.add("$document->$name"); name },
            delete = { events.add("delete:$it") })
        assertEquals("final", result)
        assertEquals(listOf("old->backup", "new->final", "delete:backup"), events)
    }

    @Test
    fun restoresPreviousFileWhenProviderThrowsOrReturnsNull() {
        for (throws in listOf(false, true)) {
            val events = mutableListOf<String>()
            val error = assertThrows(IllegalStateException::class.java) {
                SafReplacement.replace("old", "new", "backup", "final",
                    rename = { document, name ->
                        events.add("$document->$name")
                        if (document == "new") {
                            if (throws) throw IOException("disk full")
                            null
                        } else name
                    },
                    delete = { events.add("delete:$it") })
            }
            assertTrue(error.message!!.contains("restored"))
            assertEquals(listOf("old->backup", "new->final", "backup->final", "delete:new"), events)
        }
    }

    @Test
    fun keepsBackupWhenRestorationFails() {
        val deleted = mutableListOf<String>()
        val error = assertThrows(IllegalStateException::class.java) {
            SafReplacement.replace("old", "new", "backup", "final",
                rename = { document, name -> if (document == "old") name else throw IOException("provider offline") },
                delete = { deleted.add(it) })
        }
        assertTrue(error.message!!.contains("backup"))
        assertEquals(listOf("new"), deleted)
    }

    @Test
    fun cleansStagedFileIfBackupCannotBeCreated() {
        val deleted = mutableListOf<String>()
        assertThrows(IOException::class.java) {
            SafReplacement.replace("old", "new", "backup", "final",
                rename = { _, _ -> throw IOException("access denied") },
                delete = { deleted.add(it) })
        }
        assertEquals(listOf("new"), deleted)
    }
}
