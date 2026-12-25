package com.einkxt.flutter

import java.util.Locale

/** Resolve provider names without treating opaque document IDs as file paths. */
object SafInputPolicy {
    fun isSupportedName(name: String, extensions: Set<String>): Boolean {
        if (name.isBlank() || name.contains('/') || name.contains('\\') ||
            name.any { it.isISOControl() }) return false
        val lower = name.lowercase(Locale.ROOT)
        return extensions.any { extension ->
            val normalized = extension.lowercase(Locale.ROOT).removePrefix(".")
            normalized.isNotEmpty() && lower.endsWith(".$normalized")
        }
    }

    /** Only use a URI segment as a fallback when the provider omitted its name. */
    fun resolveName(displayName: String?, lastSegment: String?, extensions: Set<String>): String? {
        if (!displayName.isNullOrBlank()) {
            return displayName.takeIf { isSupportedName(it, extensions) }
        }
        val fallback = lastSegment?.substringAfterLast('/')?.substringAfterLast(':')
        return fallback?.takeIf { isSupportedName(it, extensions) }
    }
}
