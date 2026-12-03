package com.einkxt.bookconverter

import android.net.Uri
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
import org.junit.Assert.assertNotNull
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
            val assetLoaderRef = AtomicReference<WebViewAssetLoader>()
            val pageLoaded = CountDownLatch(1)
            scenario.onActivity { activity ->
                val root = activity.findViewById<ViewGroup>(android.R.id.content)
                val webView = root.getChildAt(0) as WebView
                val assetLoader = WebViewAssetLoader.Builder()
                    .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(activity))
                    .build()
                webViewRef.set(webView)
                assetLoaderRef.set(assetLoader)
                webView.webViewClient = object : WebViewClient() {
                    override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest) =
                        assetLoader.shouldInterceptRequest(request.url)

                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) =
                        request.url.host != "appassets.androidplatform.net"

                    override fun onPageFinished(view: WebView, url: String) {
                        if (url == "https://appassets.androidplatform.net/assets/www/index.html") {
                            pageLoaded.countDown()
                        }
                    }
                }
                webView.reload()
            }
            assertTrue("Offline app page did not finish loading", pageLoaded.await(30, TimeUnit.SECONDS))
            val webView = webViewRef.get()
            val assetLoader = assetLoaderRef.get()

            val assetPaths = listOf(
                "local-converter.js",
                "wasm/format_core.wasm.b64",
                "vendor/pdfjs/build/pdf.mjs",
                "vendor/pdfjs/build/pdf.worker.mjs"
            )
            for (path in assetPaths) {
                val uri = Uri.parse("https://appassets.androidplatform.net/assets/www/$path")
                val response = assetLoader.shouldInterceptRequest(uri)
                assertNotNull("WebViewAssetLoader did not resolve $path", response)
                val resolved = checkNotNull(response)
                val size = resolved.data.use { it.readBytes().size }
                assertTrue("Bundled asset is empty: $path", size > 0)
            }

            val pageResult = JSONObject(evaluateJavascript(webView, instrumentation, """
                ({
                    title: document.title,
                    origin: location.origin,
                    downloadBridge: typeof AndroidDownload
                })
            """.trimIndent()))
            assertEquals("EInkXT Book Converter", pageResult.getString("title"))
            assertEquals("https://appassets.androidplatform.net", pageResult.getString("origin"))
            assertEquals("object", pageResult.getString("downloadBridge"))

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

            evaluateJavascript(webView, instrumentation, """
                (() => {
                    if (!window.__einkxtConversionStarted) {
                        window.__einkxtConversionStarted = true;
                        const moduleScript = document.createElement('script');
                        moduleScript.type = 'module';
                        moduleScript.textContent = `
                            import {convertBook} from './local-converter.js';
                            (async () => {
                                const {blob, filename} = await convertBook(
                                    new File(['EInkXT Android conversion works.'], 'android-runtime-smoke.txt', {type: 'text/plain'}),
                                    'fb2'
                                );
                                const xml = await blob.text();
                                window.__einkxtConversionResult = JSON.stringify({
                                    filename,
                                    bytes: blob.size,
                                    hasTitle: xml.includes('android-runtime-smoke'),
                                    hasBody: xml.includes('EInkXT Android conversion works.')
                                });
                            })().catch(error => {
                                window.__einkxtConversionError = String(error);
                            });
                        `;
                        document.head.appendChild(moduleScript);
                    }
                    return true;
                })()
            """.trimIndent())

            var conversionPayload: String? = null
            for (attempt in 0 until 30) {
                val value = evaluateJavascript(webView, instrumentation, """
                    (() => {
                        if (window.__einkxtConversionError) return {error: window.__einkxtConversionError};
                        return window.__einkxtConversionResult
                            ? JSON.parse(window.__einkxtConversionResult)
                            : null;
                    })()
                """.trimIndent())
                if (value != "null") {
                    conversionPayload = value
                    break
                }
                Thread.sleep(500)
            }
            assertTrue("Android WebView conversion did not finish", conversionPayload != null)
            val conversion = JSONObject(checkNotNull(conversionPayload))
            assertFalse("Android WebView conversion failed: ${conversion.optString("error")}", conversion.has("error"))
            assertEquals("android-runtime-smoke.fb2", conversion.getString("filename"))
            assertTrue("Converted FB2 is empty", conversion.getLong("bytes") > 0)
            assertTrue("Converted FB2 lost its book title", conversion.getBoolean("hasTitle"))
            assertTrue("Converted FB2 lost its source text", conversion.getBoolean("hasBody"))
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
