package com.einkxt.flutter

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.graphics.Rect
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import com.googlecode.tesseract.android.TessBaseAPI
import java.io.File
import java.io.FileOutputStream
import java.util.Locale

/**
 * Bounded on-device OCR for PDF pages.
 *
 * The caller owns PDF input validation and decides whether OCR is enabled.
 * Page images and the native recognizer are released after every conversion.
 */
internal object PdfOcrEngine {
    const val MAX_INPUT_BYTES = 256 * 1024 * 1024
    const val MAX_PAGE_COUNT = 20_000
    const val MAX_OCR_PAGES = 1_000
    const val MAX_PAGE_PIXELS = 20_000_000L
    const val MAX_TEXT_CHARS = 16 * 1024 * 1024

    fun recognize(
        context: Context,
        bytes: ByteArray,
        language: String,
        dpi: Int,
    ): List<String> {
        require(bytes.isNotEmpty()) { "PDF file is empty." }
        require(bytes.size <= MAX_INPUT_BYTES) { "PDF exceeds the 256 MiB input limit." }
        require(dpi in 150..600) { "OCR resolution must be between 150 and 600 DPI." }
        val safeLanguage = language.lowercase(Locale.ROOT)
        require(safeLanguage.matches(Regex("[a-z]{3}(\\+[a-z]{3})*"))) {
            "Invalid OCR language code."
        }

        val temp = File.createTempFile("pdf-ocr-", ".pdf", context.cacheDir)
        try {
            FileOutputStream(temp).use { it.write(bytes) }
            val descriptor = ParcelFileDescriptor.open(temp, ParcelFileDescriptor.MODE_READ_ONLY)
            descriptor.use { fd ->
                PdfRenderer(fd).use { renderer ->
                    require(renderer.pageCount <= MAX_PAGE_COUNT) {
                        "PDF exceeds the 20,000-page processing limit."
                    }
                    require(renderer.pageCount <= MAX_OCR_PAGES) {
                        "PDF exceeds the 1,000-page offline OCR limit."
                    }
                    val pageCount = renderer.pageCount
                    val tessdataRoot = File(context.filesDir, "tesseract")
                    val tessdata = File(tessdataRoot, "tessdata")
                    if (!tessdata.exists() && !tessdata.mkdirs()) {
                        throw IllegalStateException("Cannot prepare OCR language data.")
                    }
                    for (code in safeLanguage.split('+')) {
                        val target = File(tessdata, "$code.traineddata")
                        if (!target.isFile) {
                            context.assets.open("tessdata/$code.traineddata").use { input ->
                                target.outputStream().use { output -> input.copyTo(output) }
                            }
                        }
                    }

                    val api = TessBaseAPI()
                    if (!api.init(tessdataRoot.absolutePath, safeLanguage)) {
                        api.recycle()
                        throw IllegalStateException("OCR language data could not be loaded.")
                    }
                    try {
                        val results = ArrayList<String>(pageCount)
                        var charCount = 0
                        for (index in 0 until pageCount) {
                            val page = renderer.openPage(index)
                            var bitmap: Bitmap? = null
                            try {
                                val scale = dpi / 72f
                                val width = (page.width * scale).toInt().coerceAtLeast(1)
                                val height = (page.height * scale).toInt().coerceAtLeast(1)
                                require(width.toLong() * height.toLong() <= MAX_PAGE_PIXELS) {
                                    "PDF page ${index + 1} exceeds the 20-megapixel OCR rendering limit."
                                }
                                bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
                                val transform = Matrix().apply { setScale(scale, scale) }
                                page.render(bitmap, Rect(0, 0, width, height), transform, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)
                                api.setImage(bitmap)
                                val text = api.utF8Text.orEmpty().trim()
                                charCount += text.length
                                require(charCount <= MAX_TEXT_CHARS) {
                                    "OCR output exceeds the 16 Mi-character processing limit."
                                }
                                results.add(text)
                            } finally {
                                bitmap?.recycle()
                                page.close()
                            }
                        }
                        return results
                    } finally {
                        api.recycle()
                    }
                }
            }
        } finally {
            temp.delete()
        }
    }
}
