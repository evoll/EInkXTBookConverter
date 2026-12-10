package com.einkxt.flutter

import java.io.File
import java.io.OutputStream

/**
 * Copies a validated app-cache file into an already-created SAF destination.
 *
 * Open the destination before opening the source and immediately put it in a
 * use block. If the source disappears or cannot be opened, the provider stream
 * is still closed and the caller can safely remove the partial destination.
 */
internal object SafOutputWriter {
    fun copyFileToOutput(sourceFile: File, openOutput: () -> OutputStream) {
        openOutput().use { destination ->
            sourceFile.inputStream().use { source ->
                source.copyTo(destination, 64 * 1024)
            }
        }
    }
}
