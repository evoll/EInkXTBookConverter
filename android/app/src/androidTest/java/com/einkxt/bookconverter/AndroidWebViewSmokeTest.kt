package com.einkxt.bookconverter

import android.view.ViewGroup
import android.webkit.WebView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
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
            scenario.onActivity { activity ->
                val root = activity.findViewById<ViewGroup>(android.R.id.content)
                webViewRef.set(root.getChildAt(0) as WebView)
            }
            val webView = webViewRef.get()
            assertNotNull("Activity must host a WebView", webView)

            val pageResult = evaluateUntilReady(webView, instrumentation)
            assertEquals("EInkXT Book Converter", pageResult.getString("title"))
            assertEquals("object", pageResult.getString("downloadBridge"))
            val assets = pageResult.getJSONArray("assets")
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

    private fun evaluateUntilReady(webView: WebView, instrumentation: android.app.Instrumentation): JSONObject {
        val script = """
            (() => {
                if (location.host !== 'appassets.androidplatform.net' || document.readyState !== 'complete') return null;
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
                if (window.__einkxtSmokeError) throw new Error(window.__einkxtSmokeError);
                return window.__einkxtSmokeResult ? JSON.parse(window.__einkxtSmokeResult) : null;
            })()
        """.trimIndent()
        repeat(60) {
            val result = evaluateJavascript(webView, instrumentation, script)
            if (result != "null") return JSONObject(result)
            Thread.sleep(500)
        }
        throw AssertionError("Offline WebView page and bundled assets did not become ready")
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
        assertTrue("JavaScript evaluation timed out", completed.await(15, TimeUnit.SECONDS))
        return result.get()
    }
}
