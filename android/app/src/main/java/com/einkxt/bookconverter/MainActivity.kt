package com.einkxt.bookconverter

import android.annotation.SuppressLint
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.webkit.WebViewAssetLoader
import java.io.File
import java.util.UUID

class MainActivity : ComponentActivity() {
    private lateinit var webView: WebView
    private lateinit var downloadBridge: AndroidDownloadBridge
    private var fileChooserCallback: android.webkit.ValueCallback<Array<Uri>>? = null
    private var pendingDownload: File? = null
    private var pendingDownloadId: String? = null
    private var pendingDownloadName: String = "book"
    private var pendingDownloadMime: String = "application/octet-stream"

    private val openDocument = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val callback = fileChooserCallback ?: return@registerForActivityResult
        val data = result.data
        val uris = if (result.resultCode == RESULT_OK && data != null) {
            val clip = data.clipData
            when {
                clip != null -> Array(clip.itemCount) { index -> clip.getItemAt(index).uri }
                data.data != null -> arrayOf(data.data!!)
                else -> emptyArray()
            }
        } else emptyArray()
        callback.onReceiveValue(uris)
        fileChooserCallback = null
    }

    private val createDocument = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val source = pendingDownload
        val downloadId = pendingDownloadId
        pendingDownload = null
        pendingDownloadId = null
        var saved = false
        if (result.resultCode == RESULT_OK && result.data?.data != null && source != null) {
            try {
                contentResolver.openOutputStream(result.data!!.data!!)?.use { output ->
                    source.inputStream().use { input -> input.copyTo(output) }
                } ?: error("Unable to open the selected destination")
                saved = true
            } catch (error: Exception) {
                android.util.Log.e("EInkXT", "Could not save converted book", error)
            }
        }
        source?.delete()
        if (downloadId != null && ::webView.isInitialized) {
            webView.post {
                webView.evaluateJavascript(
                    "window.onAndroidDownloadFinished && window.onAndroidDownloadFinished('$downloadId', $saved);",
                    null
                )
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Remove temporary exports left behind if Android terminated the process mid-save.
        cacheDir.listFiles()?.filter { it.isFile && it.name.startsWith("converted-") }?.forEach { it.delete() }
        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView = WebView(this)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.allowFileAccess = false
        webView.settings.allowContentAccess = true
        webView.settings.allowFileAccessFromFileURLs = false
        webView.settings.allowUniversalAccessFromFileURLs = false
        webView.settings.javaScriptCanOpenWindowsAutomatically = false
        downloadBridge = AndroidDownloadBridge()
        webView.addJavascriptInterface(downloadBridge, "AndroidDownload")
        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest) =
                assetLoader.shouldInterceptRequest(request.url)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                return request.url.host != "appassets.androidplatform.net"
            }
        }
        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                view: WebView,
                callback: android.webkit.ValueCallback<Array<Uri>>,
                params: FileChooserParams
            ): Boolean {
                fileChooserCallback?.onReceiveValue(null)
                fileChooserCallback = callback
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "*/*"
                    putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                }
                openDocument.launch(intent)
                return true
            }
        }
        setContentView(webView)
        webView.loadUrl("https://appassets.androidplatform.net/assets/www/index.html")
    }

    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) webView.goBack() else super.onBackPressed()
    }

    override fun onDestroy() {
        if (::downloadBridge.isInitialized) downloadBridge.cleanup()
        pendingDownload?.delete()
        pendingDownload = null
        if (::webView.isInitialized) {
            webView.removeJavascriptInterface("AndroidDownload")
            webView.destroy()
        }
        super.onDestroy()
    }

    inner class AndroidDownloadBridge {
        private var activeId: String? = null
        private var activeFile: File? = null

        @JavascriptInterface
        @Synchronized
        fun beginFile(name: String, mime: String): String {
            activeFile?.delete()
            val id = UUID.randomUUID().toString()
            val safeName = name.substringAfterLast('/').substringAfterLast(92.toChar())
                .filter { it >= ' ' && it != '/' && it != 92.toChar() }
                .take(120).ifBlank { "book" }
            val file = File(cacheDir, "converted-$id.tmp")
            file.outputStream().use { }
            activeId = id
            activeFile = file
            pendingDownloadName = safeName
            pendingDownloadMime = mime.take(120).ifBlank { "application/octet-stream" }
            return id
        }

        @JavascriptInterface
        @Synchronized
        fun appendFileChunk(id: String, base64: String) {
            check(id == activeId) { "Invalid or expired download session" }
            val file = checkNotNull(activeFile)
            val bytes = Base64.decode(base64, Base64.NO_WRAP)
            java.io.FileOutputStream(file, true).buffered().use { output ->
                output.write(bytes)
            }
        }

        @JavascriptInterface
        @Synchronized
        fun finishFile(id: String) {
            check(id == activeId) { "Invalid or expired download session" }
            val file = checkNotNull(activeFile)
            activeId = null
            activeFile = null
            pendingDownload = file
            pendingDownloadId = id
            runOnUiThread {
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = pendingDownloadMime
                    putExtra(Intent.EXTRA_TITLE, pendingDownloadName)
                }
                createDocument.launch(intent)
            }
        }

        @JavascriptInterface
        @Synchronized
        fun abortFile(id: String) {
            if (id == activeId) {
                activeFile?.delete()
                activeFile = null
                activeId = null
            }
        }

        @Synchronized
        fun cleanup() {
            activeFile?.delete()
            activeFile = null
            activeId = null
        }
    }
}
