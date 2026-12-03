package com.einkxt.bookconverter

import android.view.ViewGroup
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.webkit.WebViewAssetLoader
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference

@RunWith(AndroidJUnit4::class)
class AndroidWebViewSmokeTest {
    @Test
    fun offlineEngineAndChunkedDownloadBridgeWorkInsideWebView() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            val webViewRef = AtomicReference<WebView>()
            val pageLoaded = CountDownLatch(1)
            scenario.onActivity { activity ->
                val root = activity.findViewById<ViewGroup>(android.R.id.content)
                val webView = root.getChildAt(0) as WebView
                webViewRef.set(webView)

                // Observe a deterministic local reload while retaining the production asset origin.
                val assetLoader = WebViewAssetLoader.Builder()
                    .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(activity))
                    .build()
                webView.webViewClient = object : WebViewClient() {
                    override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest) =
                        assetLoader.shouldInterceptRequest(request.url)

                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) =
                        request.url.host != "appassets.androidplatform.net"

                    override fun onPageFinished(view: WebView, url: String) {
                        if (url.startsWith("https://appassets.androidplatform.net/assets/www/")) {
                            pageLoaded.countDown()
                        }
                    }
                }
                webView.reload()
            }
            assertTrue("Offline app page did not finish loading", pageLoaded.await(30, TimeUnit.SECONDS))
            val webView = webViewRef.get()

            evaluateJavascript(webView, instrumentation, """
                if (!window.__einkxtSmokeStarted) {
                    window.__einkxtSmokeStarted = true;
                    Promise.all([
                        './local-converter.js',
                        './wasm/format_core.wasm.b64',
                        './vendor/pdfjs/build/pdf.mjs',
                        './vendor/pdfjs/build/pdf.worker.mjs'
                    ].map(async path => {
                        const response = await fetch(path);
                        return {path, status: response.status, bytes: (await response.arrayBuffer()).byteLength};
                    })).then(assets => {
                        window.__einkxtSmokeResult = JSON.stringify({
                            title: document.title,
                            downloadBridge: typeof AndroidDownload,
                            assets
                        });
                    }).catch(error => {
                        window.__einkxtSmokeError = String(error);
                    });
                }
                true
            """.trimIndent())

            var pageResult: String? = null
            for (attempt in 0 until 30) {
                val value = evaluateJavascript(webView, instrumentation, """
                    (() => {
                        if (window.__einkxtSmokeError) throw new Error(window.__einkxtSmokeError);
                        return window.__einkxtSmokeResult ? JSON.parse(window.__einkxtSmokeResult) : null;
                    })()
                """.trimIndent())
                if (value != "null") {
                    pageResult = value
                    break
                }
                Thread.sleep(500)
            }
            assertTrue("Bundled offline assets did not become available", pageResult != null)
            val payload = JSONObject(checkNotNull(pageResult))
            assertEquals("EInkXT Book Converter", payload.getString("title"))
            assertEquals("object", payload.getString("downloadBridge"))
            val assets = payload.getJSONArray("assets")
            assertEquals(4, assets.length())
            for (index in 0 until assets.length()) {
                val asset = assets.getJSONObject(index)
                assertEquals(200, asset.getInt("status"))
                assertTrue("Asset must not be empty: ${asset.getString("path")}", asset.getLong("bytes") > 0)
            }

            val bridgeResult = evaluateJavascript(webView, instrumentation, """
                (() => {
                    const id = AndroidDownload.beginFile('android-smoke.fb2', 'application/xml');
                    AndroidDownload.appendFileChunk(id, 'SGVsbG8=');
                    AndroidDownload.abortFile(id);
                    return id;
                })()
            """.trimIndent())
            assertTrue("Download bridge must return a session id", bridgeResult.startsWith("\"") && bridgeResult.length > 10)
            scenario.onActivity { activity ->
                val leftovers = activity.cacheDir.listFiles()?.filter { it.name.startsWith("converted-") }.orEmpty()
                assertFalse("Aborted export must remove its temporary file", leftovers.isNotEmpty())
            }
        }
    }

    private fun evaluateJavascript(
        webView: WebView,
        instrumentation: android.app.Instrumentation,
        script: String
    ): String {
        val result = AtomicReference<String>()
        val completed = CountDownLatch(1)
        instrumentation.runOnMainSync {
            webView.evaluateJavascript(script) {
                result.set(it ?: "null")
                completed.countDown()
            }
        }
        assertTrue("JavaScript evaluation timed out", completed.await(10, TimeUnit.SECONDS))
        return result.get()
    }
}
