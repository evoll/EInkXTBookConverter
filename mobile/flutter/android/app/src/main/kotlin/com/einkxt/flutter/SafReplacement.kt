package com.einkxt.flutter

internal class SafBackupRetained(val backupName: String, cause: Exception) :
    IllegalStateException("The previous file remains under its backup name: $backupName", cause)

/** Replaces a staged SAF document while retaining the old data on failure. */
internal object SafReplacement {
    fun <T : Any> replace(
        existing: T,
        staged: T,
        backupName: String,
        finalName: String,
        rename: (T, String) -> T?,
        delete: (T) -> Unit
    ): T {
        fun discardStaged() { runCatching { delete(staged) } }
        val backup = try {
            rename(existing, backupName)
                ?: throw IllegalStateException("The existing file could not be staged for replacement.")
        } catch (error: Exception) {
            discardStaged()
            throw error
        }
        val result = try {
            rename(staged, finalName)
                ?: throw IllegalStateException("The provider could not rename the new file.")
        } catch (error: Exception) {
            val restored = runCatching { rename(backup, finalName) }.getOrNull()
            discardStaged()
            if (restored == null) {
                throw SafBackupRetained(backupName, error)
            }
            throw IllegalStateException("The replacement failed; the previous file was restored.", error)
        }
        runCatching { delete(backup) }
        return result
    }
}
