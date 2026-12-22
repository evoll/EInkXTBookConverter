package com.einkxt.flutter

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.graphics.Rect
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import com.googlecode.tesseract.android.TessBaseAPI
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.text.PDFTextStripper
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream

/**
 * Bounded on-device OCR for PDF pages.
 *
 * The caller owns PDF input validation and decides whether OCR is enabled.
 * Page images and the native recognizer are released after every conversion.
 */
internal object PdfOcrEngine {
    const val MAX_INPUT_BYTES = 256 * 1024 * 1024
    const val MAX_PAGE_COUNT = 1_000
    const val MAX_OCR_PAGES = 1_000
    const val MAX_PAGE_PIXELS = 10_000_000L
    const val MAX_TEXT_CHARS = 16 * 1024 * 1024
    const val MAX_EPUB_IMAGE_BYTES = 64 * 1024 * 1024

    /** Render each original PDF page for a page-preserving EPUB and attach its text/OCR. */
    @Synchronized
    fun renderForEpub(
        context: Context,
        bytes: ByteArray,
        language: String,
        dpi: Int,
        mode: String,
    ): List<Map<String, Any>> {
        require(bytes.isNotEmpty()) { "PDF file is empty." }
        require(bytes.size <= MAX_INPUT_BYTES) { "PDF exceeds the 256 MiB input limit." }
        require(dpi in 150..600) { "OCR resolution must be between 150 and 600 DPI." }
        require(mode in setOf("off", "auto", "all")) { "PDF OCR mode must be off, auto or all." }
        PDFBoxResourceLoader.init(context)
        val pageTexts = ArrayList<String>()
        val ocrPages = HashSet<Int>()
        var totalChars = 0
        PDDocument.load(ByteArrayInputStream(bytes)).use { document ->
            require(document.numberOfPages in 1..MAX_PAGE_COUNT) {
                "PDF must contain between 1 and 1,000 pages for page-preserving EPUB output."
            }
            val stripper = PDFTextStripper()
            for (index in 0 until document.numberOfPages) {
                stripper.startPage = index + 1
                stripper.endPage = index + 1
                val selectable = stripper.getText(document).trim()
                totalChars += selectable.length
                require(totalChars <= MAX_TEXT_CHARS) {
                    "PDF text exceeds the 16 Mi-character processing limit."
                }
                val needsOcr = PdfOcrPolicy.shouldRecognize(mode, selectable)
                pageTexts.add(if (needsOcr) "" else selectable)
                if (needsOcr) {
                    ocrPages.add(index)
                    require(ocrPages.size <= MAX_OCR_PAGES) {
                        "PDF exceeds the 1,000-page offline OCR limit."
                    }
                }
            }
        }
        val safeLanguage = if (ocrPages.isEmpty()) "" else PdfOcrPolicy.normalizeLanguage(language)

        val temp = File.createTempFile("pdf-epub-", ".pdf", context.cacheDir)
        try {
            FileOutputStream(temp).use { it.write(bytes) }
            val descriptor = ParcelFileDescriptor.open(temp, ParcelFileDescriptor.MODE_READ_ONLY)
            descriptor.use { fd ->
                PdfRenderer(fd).use { renderer ->
                    require(renderer.pageCount == pageTexts.size) {
                        "PDF page count changed while it was being opened."
                    }
                    var api: TessBaseAPI? = null
                    try {
                        if (ocrPages.isNotEmpty()) {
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
                            api = TessBaseAPI()
                            if (api?.init(tessdataRoot.absolutePath, safeLanguage) != true) {
                                api?.recycle()
                                api = null
                                throw IllegalStateException("OCR language data could not be loaded.")
                            }
                        }

                        val pages = ArrayList<Map<String, Any>>(renderer.pageCount)
                        var totalImageBytes = 0L
                        for (index in 0 until renderer.pageCount) {
                            val page = renderer.openPage(index)
                            var bitmap: Bitmap? = null
                            try {
                                val scale = dpi / 72f
                                val width = (page.width * scale).toInt().coerceAtLeast(1)
                                val height = (page.height * scale).toInt().coerceAtLeast(1)
                                require(width.toLong() * height.toLong() <= MAX_PAGE_PIXELS) {
                                    "PDF page ${index + 1} exceeds the 10-megapixel rendering limit."
                                }
                                bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
                                val transform = Matrix().apply { setScale(scale, scale) }
                                page.render(bitmap, Rect(0, 0, width, height), transform, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)
                                if (index in ocrPages) {
                                    api?.setImage(bitmap)
                                    val text = api?.utF8Text.orEmpty().trim()
                                    require(totalChars + text.length <= MAX_TEXT_CHARS) {
                                        "OCR output exceeds the 16 Mi-character processing limit."
                                    }
                                    totalChars += text.length
                                    pageTexts[index] = text
                                }
                                val imageOutput = ByteArrayOutputStream()
                                require(bitmap.compress(Bitmap.CompressFormat.JPEG, 84, imageOutput)) {
                                    "Could not encode PDF page ${index + 1} for EPUB output."
                                }
                                val image = imageOutput.toByteArray()
                                require(image.size <= 32 * 1024 * 1024) {
                                    "Rendered PDF page ${index + 1} exceeds the 32 MiB page image limit."
                                }
                                totalImageBytes += image.size
                                require(totalImageBytes <= MAX_EPUB_IMAGE_BYTES) {
                                    "Rendered PDF pages exceed the 64 MiB EPUB image limit."
                                }
                                pages.add(mapOf("text" to pageTexts[index], "image" to image))
                            } finally {
                                bitmap?.recycle()
                                page.close()
                            }
                        }
                        return pages
                    } finally {
                        api?.recycle()
                    }
                }
            }
        } finally {
            temp.delete()
        }
    }

    @Synchronized
    fun recognize(
        context: Context,
        bytes: ByteArray,
        language: String,
        dpi: Int,
        mode: String,
    ): List<String> {
        require(bytes.isNotEmpty()) { "PDF file is empty." }
        require(bytes.size <= MAX_INPUT_BYTES) { "PDF exceeds the 256 MiB input limit." }
        require(dpi in 150..600) { "OCR resolution must be between 150 and 600 DPI." }
        require(mode in setOf("off", "auto", "all")) { "PDF OCR mode must be off, auto or all." }
        val safeLanguage = PdfOcrPolicy.normalizeLanguage(language)

        // Keep selectable text for text PDFs and OCR only pages selected by the
        // requested mode. PDFBox and PdfRenderer are used sequentially to avoid
        // holding two parsed PDF documents while page bitmaps are allocated.
        PDFBoxResourceLoader.init(context)
        val results = ArrayList<String>()
        val ocrPages = ArrayList<Int>()
        var totalChars = 0
        PDDocument.load(ByteArrayInputStream(bytes)).use { document ->
            require(document.numberOfPages <= MAX_PAGE_COUNT) {
                "PDF exceeds the 1,000-page offline processing limit."
            }
            val stripper = PDFTextStripper()
            for (index in 0 until document.numberOfPages) {
                stripper.startPage = index + 1
                stripper.endPage = index + 1
                val selectable = stripper.getText(document).trim()
                totalChars += selectable.length
                require(totalChars <= MAX_TEXT_CHARS) {
                    "PDF text exceeds the 16 Mi-character processing limit."
                }
                val needsOcr = PdfOcrPolicy.shouldRecognize(mode, selectable)
                results.add(if (needsOcr) "" else selectable)
                if (needsOcr) {
                    ocrPages.add(index)
                    require(ocrPages.size <= MAX_OCR_PAGES) {
                        "PDF exceeds the 1,000-page offline OCR limit."
                    }
                }
            }
        }
        if (ocrPages.isEmpty()) return results

        val temp = File.createTempFile("pdf-ocr-", ".pdf", context.cacheDir)
        try {
            FileOutputStream(temp).use { it.write(bytes) }
            val descriptor = ParcelFileDescriptor.open(temp, ParcelFileDescriptor.MODE_READ_ONLY)
            descriptor.use { fd ->
                PdfRenderer(fd).use { renderer ->
                    require(renderer.pageCount == results.size) {
                        "PDF page count changed while it was being opened."
                    }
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
                        for (index in ocrPages) {
                            val page = renderer.openPage(index)
                            var bitmap: Bitmap? = null
                            try {
                                val scale = dpi / 72f
                                val width = (page.width * scale).toInt().coerceAtLeast(1)
                                val height = (page.height * scale).toInt().coerceAtLeast(1)
                                require(width.toLong() * height.toLong() <= MAX_PAGE_PIXELS) {
                                    "PDF page ${index + 1} exceeds the 10-megapixel OCR rendering limit."
                                }
                                bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
                                val transform = Matrix().apply { setScale(scale, scale) }
                                page.render(bitmap, Rect(0, 0, width, height), transform, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)
                                api.setImage(bitmap)
                                val text = api.utF8Text.orEmpty().trim()
                                require(totalChars + text.length <= MAX_TEXT_CHARS) {
                                    "OCR output exceeds the 16 Mi-character processing limit."
                                }
                                totalChars += text.length
                                results[index] = text
                            } finally {
                                bitmap?.recycle()
                                page.close()
                            }
                        }
                    } finally {
                        api.recycle()
                    }
                }
            }
            return results
        } finally {
            temp.delete()
        }
    }
}
