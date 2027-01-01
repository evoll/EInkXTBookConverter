package com.einkxt.flutter

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.DocumentsContract
import android.view.KeyEvent
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.util.Locale
import java.util.concurrent.Executors

class MainActivity : FlutterActivity() {
    private companion object {
        private val outputExecutor = Executors.newSingleThreadExecutor()
        private val startupCleanupLock = Any()
        private var startupCleanupCompleted = false
    }

    private var readerKeys: MethodChannel? = null
    private var readerVolumeEnabled = false
    private val settingsChannel = "einkxt/settings"
    private val directoryChannel = "einkxt/directory"
    private val directoryRequestCode = 6108
    private val outputDirectoryRequestCode = 6109
    private val fileRequestCode = 6110
    private var pendingFileResult: MethodChannel.Result? = null
    private var pendingFileExtensions: Set<String> = emptySet()
    private var pendingDirectoryResult: MethodChannel.Result? = null
    private var pendingOutputDirectoryResult: MethodChannel.Result? = null
    @Volatile private var outputTreeUri: Uri? = null
    private val outputFolderPreferenceKey = "batch_output_tree_uri"
    private var pendingExtensions: Set<String> = emptySet()

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        // Recover transient files left behind if the process was killed during
        // SAF folder import or a batch-output handoff.
        synchronized(startupCleanupLock) {
            if (!startupCleanupCompleted) {
                runCatching { CacheTempCleanup.removeOrphanedFiles(cacheDir) }
                startupCleanupCompleted = true
            }
        }
        readerKeys = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "einkxt/reader_keys").also { channel ->
            channel.setMethodCallHandler { call, result ->
                if (call.method == "setEnabled") {
                    readerVolumeEnabled = call.arguments == true
                    result.success(null)
                } else {
                    result.notImplemented()
                }
            }
        }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "einkxt/pdf_ocr")
            .setMethodCallHandler { call, result ->
                if (call.method != "recognize" && call.method != "searchablePdf" && call.method != "renderForEpub") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val bytes = call.argument<ByteArray>("bytes")
                val language = call.argument<String>("language") ?: "rus+eng"
                val dpi = call.argument<Int>("dpi") ?: 300
                val mode = call.argument<String>("mode") ?: "auto"
                if (bytes == null || bytes.isEmpty() || bytes.size > PdfOcrEngine.MAX_INPUT_BYTES) {
                    result.error("invalid_pdf", "PDF is empty or exceeds the 256 MiB limit.", null)
                    return@setMethodCallHandler
                }
                Thread {
                    try {
                        val value: Any = when (call.method) {
                            "searchablePdf" -> SearchablePdfEngine.create(this, bytes, language, mode, dpi)
                            "renderForEpub" -> PdfOcrEngine.renderForEpub(this, bytes, language, dpi, mode)
                            else -> PdfOcrEngine.recognize(this, bytes, language, dpi, mode)
                        }
                        runOnUiThread { result.success(value) }
                    } catch (error: Exception) {
                        runOnUiThread {
                            result.error("pdf_ocr_failed", error.message ?: "On-device PDF OCR failed.", null)
                        }
                    }
                }.start()
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "einkxt/library_pdf")
            .setMethodCallHandler { call, result ->
                if (call.method != "pageCount" && call.method != "renderPage") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val id = call.argument<String>("id")
                val index = call.argument<Int>("page")
                if (id == null || (call.method == "renderPage" && index == null)) {
                    result.error("invalid_library_pdf", "Missing PDF library ID or page.", null)
                    return@setMethodCallHandler
                }
                Thread {
                    try {
                        val value: Any = if (call.method == "pageCount") LibraryPdfRenderer.count(this, id)
                            else LibraryPdfRenderer.page(this, id, index!!)
                        runOnUiThread { result.success(value) }
                    } catch (error: Exception) {
                        runOnUiThread { result.error("library_pdf_failed", error.message ?: "Cannot open PDF page.", null) }
                    }
                }.start()
            }
        val preferences = getSharedPreferences("einkxt_settings", Context.MODE_PRIVATE)
        val restoredOutputTreeUri = preferences.getString(outputFolderPreferenceKey, null)
            ?.let { runCatching { Uri.parse(it) }.getOrNull() }
        val hasPersistedOutputAccess = restoredOutputTreeUri?.let { restoredUri ->
            contentResolver.persistedUriPermissions.any { permission ->
                permission.uri == restoredUri &&
                    permission.isReadPermission &&
                    permission.isWritePermission
            }
        } ?: false
        outputTreeUri = restoredOutputTreeUri.takeIf { hasPersistedOutputAccess }
        if (restoredOutputTreeUri != null && !hasPersistedOutputAccess) {
            // Providers or the user may revoke a persisted grant outside the app.
            // Never expose a stale destination to the batch writer after restart.
            preferences.edit().remove(outputFolderPreferenceKey).commit()
        }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, settingsChannel)
            .setMethodCallHandler { call, result ->
                val preferences = getSharedPreferences("einkxt_settings", Context.MODE_PRIVATE)
                when (call.method) {
                    "getServerUrl" -> result.success(preferences.getString("server_url", "") ?: "")
                    "getOutputDirectoryName" -> result.success(outputTreeUri?.let { uri ->
                        runCatching { queryDisplayName(DocumentsContract.buildDocumentUriUsingTree(uri, DocumentsContract.getTreeDocumentId(uri))) }.getOrNull()
                    } ?: "")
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
                    "getFolderImportCacheRoot" -> result.success(cacheDir.canonicalPath)
                    "getBookLibraryRoot" -> result.success(File(filesDir, "book-library").canonicalPath)
                    "pickBooks" -> {
                        if (pendingDirectoryResult != null || pendingFileResult != null) {
                            result.error("picker_busy", "A folder selection is already in progress.", null)
                            return@setMethodCallHandler
                        }
                        val rawExtensions = call.argument<List<*>>("extensions").orEmpty()
                        if (rawExtensions.size > 128) {
                            result.error(
                                "too_many_extensions",
                                "The supported book extension list exceeds 128 entries.",
                                null
                            )
                            return@setMethodCallHandler
                        }
                        val requestedExtensions = rawExtensions.asSequence()
                            .filterIsInstance<String>()
                            .map { it.lowercase(Locale.ROOT).removePrefix(".") }
                            .filter { it.matches(Regex("[a-z0-9][a-z0-9.+-]{0,31}")) }
                            .toSet()
                        if (requestedExtensions.isEmpty()) {
                            result.error(
                                "no_supported_extensions",
                                "Folder import requires at least one valid supported book extension.",
                                null
                            )
                            return@setMethodCallHandler
                        }
                        pendingExtensions = requestedExtensions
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
                    "pickBookFiles" -> {
                        if (pendingFileResult != null || pendingDirectoryResult != null) {
                            result.error("picker_busy", "A book selection is already in progress.", null)
                            return@setMethodCallHandler
                        }
                        val raw = call.argument<List<*>>("extensions").orEmpty()
                        val extensions = raw.filterIsInstance<String>()
                            .map { it.lowercase(Locale.ROOT).removePrefix(".") }
                            .filter { it.matches(Regex("[a-z0-9][a-z0-9.+-]{0,31}")) }.toSet()
                        if (raw.size > 128 || extensions.isEmpty()) {
                            result.error("invalid_extensions", "A supported book extension list is required.", null)
                            return@setMethodCallHandler
                        }
                        pendingFileExtensions = extensions
                        pendingFileResult = result
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            // Providers often report compound ebook names as application/zip.
                            // Filter by display name after selection.
                            type = "*/*"
                            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        }
                        try {
                            startActivityForResult(intent, fileRequestCode)
                        } catch (error: Exception) {
                            pendingFileResult = null
                            pendingFileExtensions = emptySet()
                            result.error("file_picker_failed", error.message, null)
                        }
                    }
                    "pickOutputDirectory" -> {
                        if (pendingOutputDirectoryResult != null) {
                            result.error("picker_busy", "An output folder selection is already in progress.", null)
                            return@setMethodCallHandler
                        }
                        pendingOutputDirectoryResult = result
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
                            addFlags(
                                Intent.FLAG_GRANT_READ_URI_PERMISSION or
                                    Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                                    Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or
                                    Intent.FLAG_GRANT_PREFIX_URI_PERMISSION
                            )
                        }
                        try {
                            startActivityForResult(intent, outputDirectoryRequestCode)
                        } catch (error: Exception) {
                            pendingOutputDirectoryResult = null
                            result.error("output_folder_picker_failed", error.message, null)
                        }
                    }
                    "queryOutputFileName" -> {
                        try {
                            val rawUri = call.argument<String>("uri") ?: throw IllegalArgumentException("Output URI is missing.")
                            val documentUri = Uri.parse(rawUri)
                            if (documentUri.scheme != "content") {
                                throw IllegalArgumentException("Output URI is not a content document.")
                            }
                            result.success(queryDisplayName(documentUri))
                        } catch (error: Exception) {
                            result.error("output_name_query_failed", error.message, null)
                        }
                    }
                    "openOutputFile" -> {
                        try {
                            val rawUri = call.argument<String>("uri") ?: throw IllegalArgumentException("Output URI is missing.")
                            val mimeType = call.argument<String>("mimeType") ?: "application/octet-stream"
                            val intent = Intent(Intent.ACTION_VIEW).apply {
                                setDataAndType(Uri.parse(rawUri), mimeType)
                                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            }
                            startActivity(intent)
                            result.success(true)
                        } catch (error: Exception) {
                            result.error("output_open_failed", error.message, null)
                        }
                    }
                    "saveOutputFile" -> {
                        val fileName = call.argument<String>("fileName")
                        val tempPath = call.argument<String>("tempPath")
                        val treeUri = outputTreeUri
                        if (fileName == null || tempPath == null || treeUri == null) {
                            result.error("output_save_failed", "Output file, temporary path and folder are required.", null)
                            return@setMethodCallHandler
                        }
                        val overwrite = call.argument<Boolean>("overwrite") ?: false
                        val relativeDirectory = call.argument<String>("relativeDirectory") ?: ""
                        // Providers may be remote. Serialize writes off the UI thread
                        // so name checks and replacement cannot race each other.
                        outputExecutor.execute {
                            try {
                                val uri = saveOutputFile(fileName, tempPath, overwrite, relativeDirectory, treeUri)
                                runOnUiThread { result.success(uri) }
                            } catch (error: SafBackupRetained) {
                                runOnUiThread { result.error("output_backup_retained", error.message, error.backupName) }
                            } catch (error: Exception) {
                                runOnUiThread { result.error("output_save_failed", error.message, null) }
                            }
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (readerVolumeEnabled && (event.keyCode == KeyEvent.KEYCODE_VOLUME_UP || event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN)) {
            if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount == 0) {
                readerKeys?.invokeMethod("pageTurn", if (event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) "next" else "previous")
            }
            return true
        }
        return super.dispatchKeyEvent(event)
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode == fileRequestCode) {
            val callback = pendingFileResult
            val extensions = pendingFileExtensions
            if (callback != null) {
                val uris = mutableListOf<Uri>()
                if (resultCode == RESULT_OK && data != null) {
                    val clips = data.clipData
                    if (clips != null) {
                        for (index in 0 until clips.itemCount) clips.getItemAt(index).uri?.let { uris.add(it) }
                    } else data.data?.let { uris.add(it) }
                }
                // Document providers can be slow. Copy on a worker so the UI remains responsive.
                Thread {
                    val entries = mutableListOf<Map<String, String>>()
                    try {
                        val totalBytes = longArrayOf(0L)
                        for (uri in uris.distinct()) {
                            val providerName = runCatching { queryDisplayName(uri) }.getOrNull()
                            val name = SafInputPolicy.resolveName(providerName, uri.lastPathSegment, extensions)
                            if (name == null) {
                                if (providerName.isNullOrBlank()) {
                                    entries.add(mapOf("readError" to "Document name is unavailable"))
                                } else {
                                    entries.add(mapOf("name" to providerName, "unsupported" to "true"))
                                }
                                continue
                            }
                            if (entries.size >= 1000) throw IllegalStateException("Too many selected books.")
                            try {
                                entries.add(copyBookToCache(uri, name, name, entries.size, totalBytes))
                            } catch (error: Exception) {
                                entries.add(mapOf("name" to name, "readError" to (error.message ?: "Read failed")))
                            }
                        }
                        runOnUiThread {
                            pendingFileResult = null
                            pendingFileExtensions = emptySet()
                            callback.success(entries)
                        }
                    } catch (error: Exception) {
                        entries.forEach { entry -> entry["path"]?.let { File(it).delete() } }
                        runOnUiThread {
                            pendingFileResult = null
                            pendingFileExtensions = emptySet()
                            callback.error("file_read_failed", error.message, null)
                        }
                    }
                }.start()
            }
        }
        if (requestCode == outputDirectoryRequestCode) {
            val callback = pendingOutputDirectoryResult
            pendingOutputDirectoryResult = null
            val selectedUri = data?.data
            if (callback != null) {
                if (resultCode != RESULT_OK || selectedUri == null || data == null) {
                    callback.success(outputTreeUri?.let { uri ->
                        runCatching {
                            queryDisplayName(DocumentsContract.buildDocumentUriUsingTree(
                                uri,
                                DocumentsContract.getTreeDocumentId(uri)
                            ))
                        }.getOrNull()
                    })
                } else {
                    try {
                        val granted = data.flags and
                            (Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                        val requiredGrants = Intent.FLAG_GRANT_READ_URI_PERMISSION or
                            Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                        if ((granted and requiredGrants) != requiredGrants) {
                            throw SecurityException("The selected folder did not grant read and write access.")
                        }
                        contentResolver.takePersistableUriPermission(selectedUri, granted)
                        val previousOutputTreeUri = outputTreeUri
                        val preferencesSaved = getSharedPreferences("einkxt_settings", Context.MODE_PRIVATE)
                            .edit()
                            .putString(outputFolderPreferenceKey, selectedUri.toString())
                            .commit()
                        if (!preferencesSaved) {
                            if (previousOutputTreeUri != selectedUri) {
                                runCatching {
                                    contentResolver.releasePersistableUriPermission(selectedUri, granted)
                                }
                            }
                            throw IllegalStateException("Could not persist the selected output folder.")
                        }
                        outputTreeUri = selectedUri
                        if (previousOutputTreeUri != null && previousOutputTreeUri != selectedUri) {
                            runCatching {
                                contentResolver.releasePersistableUriPermission(
                                    previousOutputTreeUri,
                                    requiredGrants
                                )
                            }
                        }
                        callback.success(queryDisplayName(
                            DocumentsContract.buildDocumentUriUsingTree(
                                selectedUri,
                                DocumentsContract.getTreeDocumentId(selectedUri)
                            )
                        ) ?: "Output")
                    } catch (error: Exception) {
                        callback.error("output_folder_access_failed", error.message, null)
                    }
                }
            }
        }
        if (requestCode == directoryRequestCode) {
            val callback = pendingDirectoryResult
            val extensions = pendingExtensions
            if (callback != null) {
                val treeUri = data?.data
                if (resultCode != RESULT_OK || treeUri == null || data == null) {
                    pendingDirectoryResult = null
                    pendingExtensions = emptySet()
                    callback.success(emptyList<Map<String, String>>())
                } else {
                    val granted = data.flags and
                        (Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                    // Enumeration and copying may involve cloud document providers.
                    // Keep the picker busy until the handoff completes.
                    Thread {
                        val files = mutableListOf<Map<String, String>>()
                        // Never release an existing grant, especially the output tree's read/write grant.
                        val isActiveOutputTree = outputTreeUri == treeUri
                        var acquiredReadGrant = false
                        var failure: Exception? = null
                        try {
                            if ((granted and Intent.FLAG_GRANT_READ_URI_PERMISSION) == 0) {
                                throw SecurityException("The selected folder did not grant read access.")
                            }
                            val alreadyPersisted = contentResolver.persistedUriPermissions.any { permission ->
                                permission.uri == treeUri && permission.isReadPermission
                            }
                            if (!isActiveOutputTree && !alreadyPersisted) {
                                // Some providers only grant temporary read access. The files are
                                // copied during this activity result, so that grant is sufficient.
                                acquiredReadGrant = runCatching {
                                    contentResolver.takePersistableUriPermission(
                                        treeUri, Intent.FLAG_GRANT_READ_URI_PERMISSION
                                    )
                                }.isSuccess
                            }
                            collectBooks(
                                treeUri,
                                DocumentsContract.getTreeDocumentId(treeUri),
                                "",
                                extensions,
                                files,
                                mutableSetOf(),
                                longArrayOf(0L),
                                intArrayOf(0),
                                0
                            )
                        } catch (error: Exception) {
                            files.forEach { entry -> entry["path"]?.let { File(it).delete() } }
                            failure = error
                        } finally {
                            if (acquiredReadGrant) {
                                // The files are copied to cache; no input-tree grant is needed afterwards.
                                runCatching {
                                    contentResolver.releasePersistableUriPermission(
                                        treeUri, Intent.FLAG_GRANT_READ_URI_PERMISSION
                                    )
                                }
                            }
                        }
                        runOnUiThread {
                            pendingDirectoryResult = null
                            pendingExtensions = emptySet()
                            val error = failure
                            if (error == null) callback.success(files)
                            else callback.error("folder_read_failed", error.message, null)
                        }
                    }.start()
                }
            }
        }
        super.onActivityResult(requestCode, resultCode, data)
    }

    private fun saveOutputFile(fileName: String, tempPath: String, overwrite: Boolean, relativeDirectory: String, treeUri: Uri): String {
        // A provider or the user can revoke access while this activity remains alive.
        val hasPersistedAccess = contentResolver.persistedUriPermissions.any { permission ->
            permission.uri == treeUri &&
                permission.isReadPermission &&
                permission.isWritePermission
        }
        if (!hasPersistedAccess) {
            runOnUiThread {
                if (outputTreeUri == treeUri) {
                    outputTreeUri = null
                    getSharedPreferences("einkxt_settings", Context.MODE_PRIVATE)
                        .edit()
                        .remove(outputFolderPreferenceKey)
                        .apply()
                }
            }
            throw SecurityException("The selected output folder permission was revoked. Choose an output folder again.")
        }
        val safeName = SafOutputPolicy.sanitizeOutputFileName(fileName)
        if (safeName.isEmpty()) {
            throw IllegalArgumentException("Output file name is empty after sanitization.")
        }
        val temporary = CacheTempPolicy.validateOutputFile(cacheDir, tempPath)
        val rootId = DocumentsContract.getTreeDocumentId(treeUri)
        val parentId = ensureOutputDirectories(treeUri, rootId, relativeDirectory)
        val parentUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, parentId)
        val existing = if (overwrite) findDocumentByName(treeUri, parentId, safeName) else null
        val stagingName = if (existing != null) ".einkxt-${java.util.UUID.randomUUID()}.tmp" else uniqueOutputName(treeUri, parentId, safeName)
        val destination = DocumentsContract.createDocument(
            contentResolver,
            parentUri,
            SafOutputPolicy.outputMimeType(safeName),
            stagingName
        ) ?: throw IllegalStateException("The selected provider could not create an output document.")
        try {
            SafOutputWriter.copyFileToOutput(temporary) {
                contentResolver.openOutputStream(destination, "wt")
                    ?: throw IllegalStateException("The selected provider could not open the output document.")
            }
        } catch (error: Exception) {
            runCatching { DocumentsContract.deleteDocument(contentResolver, destination) }
            throw error
        }
        if (existing == null) return destination.toString()

        val renamed = SafReplacement.replace(
            existing, destination, ".einkxt-backup-${java.util.UUID.randomUUID()}.tmp", safeName,
            rename = { document, name -> DocumentsContract.renameDocument(contentResolver, document, name) },
            delete = { document -> DocumentsContract.deleteDocument(contentResolver, document); Unit }
        )
        return renamed.toString()
    }

    private fun ensureOutputDirectories(treeUri: Uri, rootDocumentId: String, relativeDirectory: String): String {
        if (relativeDirectory.isEmpty()) return rootDocumentId
        if (relativeDirectory.startsWith('/') || relativeDirectory.contains('\\')) {
            throw IllegalArgumentException("Output subfolder path is invalid.")
        }
        val parts = relativeDirectory.split('/')
        if (parts.size > 32 || parts.any { it.isBlank() || it == "." || it == ".." }) {
            throw IllegalArgumentException("Output subfolder path is invalid.")
        }
        var parentId = rootDocumentId
        for (part in parts) {
            val safeName = SafOutputPolicy.sanitizeOutputFileName(part)
            if (safeName.isEmpty()) throw IllegalArgumentException("Output subfolder name is empty after sanitization.")
            val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentId)
            val columns = arrayOf(
                DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE
            )
            val cursor = contentResolver.query(childrenUri, columns, null, null, null)
                ?: throw IllegalStateException("The selected provider could not enumerate an output subfolder.")
            var existingDirectoryId: String? = null
            var nameOccupiedByFile = false
            cursor.use {
                val idColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
                val nameColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
                val mimeColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)
                while (it.moveToNext()) {
                    if (it.getString(nameColumn)?.equals(safeName, ignoreCase = true) != true) continue
                    if (it.getString(mimeColumn) == DocumentsContract.Document.MIME_TYPE_DIR) {
                        existingDirectoryId = it.getString(idColumn)
                        break
                    }
                    nameOccupiedByFile = true
                }
            }
            if (existingDirectoryId != null) {
                parentId = existingDirectoryId!!
            } else if (nameOccupiedByFile) {
                throw IllegalStateException("An output file already uses the required subfolder name: $safeName")
            } else {
                val parentUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, parentId)
                val directory = DocumentsContract.createDocument(
                    contentResolver,
                    parentUri,
                    DocumentsContract.Document.MIME_TYPE_DIR,
                    safeName
                ) ?: throw IllegalStateException("The selected provider could not create output subfolder: $safeName")
                parentId = DocumentsContract.getDocumentId(directory)
            }
        }
        return parentId
    }

    private fun findDocumentByName(treeUri: Uri, parentDocumentId: String, requested: String): Uri? {
        val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentDocumentId)
        val columns = arrayOf(
            DocumentsContract.Document.COLUMN_DOCUMENT_ID,
            DocumentsContract.Document.COLUMN_DISPLAY_NAME
        )
        val cursor = contentResolver.query(childrenUri, columns, null, null, null)
            ?: throw IllegalStateException("The selected provider could not enumerate the output folder.")
        cursor.use {
            val idColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
            val nameColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            while (it.moveToNext()) {
                if (it.getString(nameColumn)?.equals(requested, ignoreCase = true) == true) {
                    val id = it.getString(idColumn) ?: continue
                    return DocumentsContract.buildDocumentUriUsingTree(treeUri, id)
                }
            }
        }
        return null
    }

    private fun uniqueOutputName(treeUri: Uri, parentDocumentId: String, requested: String): String {
        val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentDocumentId)
        val existing = mutableSetOf<String>()
        val columns = arrayOf(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
        val cursor = contentResolver.query(childrenUri, columns, null, null, null)
            ?: throw IllegalStateException("The selected provider could not enumerate the output folder.")
        cursor.use {
            val nameColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            while (it.moveToNext()) {
                it.getString(nameColumn)?.let { name -> existing.add(name.lowercase(Locale.ROOT)) }
            }
        }
        if (requested.lowercase(Locale.ROOT) !in existing) return requested
        for (index in 2..10000) {
            val candidate = SafOutputPolicy.collisionName(requested, index)
            if (candidate.lowercase(Locale.ROOT) !in existing) return candidate
        }
        throw IllegalStateException("Could not allocate a unique output file name.")
    }

    private fun queryDisplayName(documentUri: Uri): String? {
        val columns = arrayOf(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
        return contentResolver.query(documentUri, columns, null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) {
                cursor.getString(cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME))
            } else null
        }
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
        val cursor = contentResolver.query(childrenUri, columns, null, null, null)
            ?: throw IllegalStateException("The selected provider could not enumerate folder: $relativeParent")
        cursor.use {
            val idColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
            val nameColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            val mimeColumn = it.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)
            while (it.moveToNext()) {
                val documentId = it.getString(idColumn) ?: continue
                val displayName = it.getString(nameColumn)?.takeIf { name -> name.isNotBlank() } ?: continue
                val mime = it.getString(mimeColumn) ?: "application/octet-stream"
                val relative = if (relativeParent.isEmpty()) displayName else "$relativeParent/$displayName"
                if (mime == DocumentsContract.Document.MIME_TYPE_DIR) {
                    collectBooks(treeUri, documentId, relative, extensions, output, visited, totalBytes, fileCount, depth + 1)
                    continue
                }
                if (!SafInputPolicy.isSupportedName(displayName, extensions)) continue
                if (fileCount[0] >= 1000) throw IllegalStateException("Selected folder contains more than 1000 supported books.")
                val uri = DocumentsContract.buildDocumentUriUsingTree(treeUri, documentId)
                try {
                    output.add(copyBookToCache(uri, displayName, relative, fileCount[0], totalBytes))
                } catch (error: Exception) {
                    // A single unreadable document must not discard the rest of the batch.
                    output.add(mapOf("name" to displayName, "readError" to (error.message ?: "Read failed")))
                }
                fileCount[0]++
            }
        }
    }
    private fun copyBookToCache(
        uri: Uri, name: String, relative: String, fileIndex: Int, totalBytes: LongArray
    ): Map<String, String> {
        val target = File(cacheDir, "einkxt-folder-${System.nanoTime()}-$fileIndex.bin")
        val copied: SafInputCopy.Result
        try {
            copied = contentResolver.openInputStream(uri)?.use { input ->
                FileOutputStream(target).use { output ->
                    SafInputCopy.copy(input, output, 256L * 1024 * 1024 - totalBytes[0])
                }
            } ?: throw IllegalStateException("Unable to read selected document: $relative")
        } catch (error: Exception) {
            target.delete()
            throw error
        }
        totalBytes[0] += copied.bytes
        val identityName = relative.lowercase(Locale.ROOT)
        val fingerprint = copied.fingerprint
        val fileBytes = copied.bytes
        return mapOf(
            "name" to name, "displayName" to relative, "relativePath" to relative,
            "path" to target.absolutePath, "deduplicationName" to identityName,
            "deduplicationKey" to "$identityName|$fileBytes|$fingerprint"
        )
    }

}
