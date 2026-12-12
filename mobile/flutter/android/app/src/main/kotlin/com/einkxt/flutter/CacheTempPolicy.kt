package com.einkxt.flutter

import java.io.File

/**
 * Restricts SAF output handoffs to converter-owned top-level cache files.
 *
 * The Dart bridge passes a path through a method channel; validating only the
 * cache directory would also allow an accidental or compromised caller to
 * export unrelated private app-cache content.
 */
internal object CacheTempPolicy {
    const val MAX_OUTPUT_BYTES = 256L * 1024L * 1024L
    private const val OWNED_PREFIX = "einkxt-output-"
    private const val OWNED_SUFFIX = ".bin"

    fun validateOutputFile(cacheDir: File, path: String): File {
        val root = cacheDir.canonicalFile
        val candidate = File(path).canonicalFile
        if (candidate.parentFile != root ||
            !candidate.name.startsWith(OWNED_PREFIX) ||
            !candidate.name.endsWith(OWNED_SUFFIX) ||
            !candidate.isFile ||
            candidate.length() > MAX_OUTPUT_BYTES
        ) {
            throw IllegalArgumentException(
                "Temporary output file is not a valid converter-owned cache handoff or exceeds the size limit."
            )
        }
        return candidate
    }
}
