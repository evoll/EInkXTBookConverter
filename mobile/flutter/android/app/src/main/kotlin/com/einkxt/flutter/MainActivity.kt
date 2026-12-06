package com.einkxt.flutter

import android.content.Context
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val settingsChannel = "einkxt/settings"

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
                    else -> result.notImplemented()
                }
            }
    }
}
