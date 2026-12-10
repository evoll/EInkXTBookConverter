package com.einkxt.flutter

import java.io.File

/**
 * Removes only temporary files owned by EInkXT's SAF import/output handoff.
 *
 * The cache files are transient bridge artifacts, not durable user data. At
 * process startup no in-flight Flutter handoff can still own them, so removing
 * leftovers prevents interrupted imports or saves from accumulating forever.
 */
internal object CacheTempCleanup {
    private val ownedPrefixes = listOf("einkxt-folder-", "einkxt-output-")

    fun removeOrphanedFiles(cacheDir: File): Int {
        val entries = cacheDir.listFiles() ?: return 0
        var removed = 0
        for (entry in entries) {
            if (!entry.isFile || ownedPrefixes.none { prefix -> entry.name.startsWith(prefix) }) continue
            if (runCatching { entry.delete() }.getOrDefault(false)) removed++
        }
        return removed
    }
}
