package com.einkxt.flutter

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.DocumentsContract
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.util.Locale

class MainActivity : FlutterActivity() {
    private val settingsChannel = "einkxt/settings"
    private val directoryChannel = "einkxt/directory"
    private val directoryRequestCode = 6108
    private var pendingDirectoryResult: MethodChannel.Result? = null
    private var pendingExtensions: Set<String> = emptySet()

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, settingsChannel)
            .setMethodCallHandler { call, result ->
                val preferences = getSharedPreferences("einkxt_settings", Context.MODE_PRIVATE)
                when (call.method) {
                    "getServerUrl" -> result.success(preferences.getString("server_url", "") ?: "")
                    "setServerUrl" -> {
                        val url = call.argument<String>("url")?.trim().orEmpty()
                        preferences.edit().putString("server_url", url).apply()
                        result.success(null)
                    }
                    "getConversionSettings" -> result.success(
                        preferences.getString("conversion_settings", "{}") ?: "{}"
                    )
                    "setConversionSettings" -> {
                        val settings = call.argument<String>("settings") ?: "{}"
                        if (settings.length > 32 * 1024) {
                            result.error("settings_too_large", "Conversion settings exceed the size limit.", null)
                        } else {
                            preferences.edit().putString("conversion_settings", settings).apply()
                            result.success(null)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, directoryChannel)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "pickBooks" -> {
                        if (pendingDirectoryResult != null) {
                            result.error("picker_busy", "A folder selection is already in progress.", null)
                            return@setMethodCallHandler
                        }
                        pendingExtensions = call.argument<List<String>>("extensions")
                            ?.map { it.lowercase(Locale.ROOT).removePrefix(".") }
                            ?.filter { it.isNotBlank() }
                            ?.toSet() ?: emptySet()
                        pendingDirectoryResult = result
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
                            addFlags(
                                Intent.FLAG_GRANT_READ_URI_PERMISSION or
                                    Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or
                                    Intent.FLAG_GRANT_PREFIX_URI_PERMISSION
                            )
                        }
                        try {
                            startActivityForResult(intent, directoryRequestCode)
                        } catch (error: Exception) {
                            pendingDirectoryResult = null
                            result.error("folder_picker_failed", error.message, null)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode == directoryRequestCode) {
            val callback = pendingDirectoryResult
            pendingDirectoryResult = null
            if (callback != null) {
                val treeUri = data?.data
                if (resultCode != RESULT_OK || treeUri == null || data == null) {
                    callback.success(emptyList<Map<String, String>>())
                } else {
                    try {
                        val granted = data.flags and
                            (Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                        if (granted != 0) contentResolver.takePersistableUriPermission(treeUri, granted)
                        val files = mutableListOf<Map<String, String>>()
                        try {
                            val visited = mutableSetOf<String>()
                            val budget = longArrayOf(0L)
                            val count = intArrayOf(0)
                            collectBooks(
                                treeUri,
                                DocumentsContract.getTreeDocumentId(treeUri),
                                "",
                                pendingExtensions,
                                files,
                                visited,
                                budget,
                                count,
                                0
                            )
                            callback.success(files)
                        } catch (error: Exception) {
                            files.forEach { entry -> entry["path"]?.let { File(it).delete() } }
                            throw error
                        }
                    } catch (error: Exception) {
                        callback.error("folder_read_failed", error.message, null)
                    }
                }
            }
            pendingExtensions = emptySet()
        }
        super.onActivityResult(requestCode, resultCode, data)
    }

    private fun collectBooks(
        treeUri: Uri,
        parentDocumentId: String,
        relativeParent: String,
        extensions: Set<String>,
        output: MutableList<Map<String, String>>,
        visited: MutableSet<String>,
        totalBytes: LongArray,
        fileCount: IntArray,
        depth: Int
    ) {
        if (depth > 32) throw IllegalStateException("Selected folder exceeds the 32-level traversal limit.")
        if (!visited.add(parentDocumentId)) return
        val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentDocumentId)
        val columns = arrayOf(
            DocumentsContract.Document.COLUMN_DOCUMENT_ID,
            DocumentsContract.Document.COLUMN_DISPLAY_NAME,
            DocumentsContract.Document.COLUMN_MIME_TYPE,
        )
        contentResolver.query(childrenUri, columns, null, null, null)?.use { cursor ->
            val idColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
            val nameColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            val mimeColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)
            while (cursor.moveToNext()) {
                val documentId = cursor.getString(idColumn) ?: continue
                val displayName = cursor.getString(nameColumn)?.takeIf { it.isNotBlank() } ?: continue
                val mime = cursor.getString(mimeColumn) ?: "application/octet-stream"
                val relative = if (relativeParent.isEmpty()) displayName else "$relativeParent/$displayName"
                if (mime == DocumentsContract.Document.MIME_TYPE_DIR) {
                    collectBooks(treeUri, documentId, relative, extensions, output, visited, totalBytes, fileCount, depth + 1)
                    continue
                }
                val lower = displayName.lowercase(Locale.ROOT)
                if (extensions.isNotEmpty() && extensions.none { lower.endsWith(".$it") }) continue
                if (fileCount[0] >= 1000) throw IllegalStateException("Selected folder contains more than 1000 supported books.")
                val uri = DocumentsContract.buildDocumentUriUsingTree(treeUri, documentId)
                val target = File(cacheDir, "einkxt-folder-${System.nanoTime()}-${fileCount[0]}.bin")
                try {
                    contentResolver.openInputStream(uri)?.use { input ->
                        FileOutputStream(target).use { outputStream ->
                            var fileBytes = 0L
                            val buffer = ByteArray(64 * 1024)
                            while (true) {
                                val read = input.read(buffer)
                                if (read < 0) break
                                fileBytes += read
                                totalBytes[0] += read
                                if (fileBytes > 128L * 1024L * 1024L) {
                                    throw IllegalStateException("A selected book exceeds the 128 MiB per-file import limit.")
                                }
                                if (totalBytes[0] > 256L * 1024L * 1024L) {
                                    throw IllegalStateException("Selected folder exceeds the 256 MiB aggregate import limit.")
                                }
                                outputStream.write(buffer, 0, read)
                            }
                        }
                    } ?: throw IllegalStateException("Unable to read selected document: $relative")
                } catch (error: Exception) {
                    target.delete()
                    throw error
                }
                fileCount[0]++
                output.add(
                    mapOf(
                        "name" to relative.replace("/", "__"),
                        "path" to target.absolutePath
                    )
                )
            }
        }
    }
}
