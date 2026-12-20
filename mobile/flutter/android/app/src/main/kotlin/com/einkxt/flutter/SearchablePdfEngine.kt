package com.einkxt.flutter

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Rect
import com.googlecode.tesseract.android.TessBaseAPI.PageIteratorLevel
import com.googlecode.tesseract.android.TessBaseAPI
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.pdmodel.PDPageContentStream
import com.tom_roush.pdfbox.pdmodel.common.PDRectangle
import com.tom_roush.pdfbox.pdmodel.font.PDType0Font
import com.tom_roush.pdfbox.pdmodel.graphics.state.RenderingMode
import com.tom_roush.pdfbox.rendering.ImageType
import com.tom_roush.pdfbox.rendering.PDFRenderer
import com.tom_roush.pdfbox.util.Matrix
import java.awt.image.BufferedImage
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File

/**
 * Adds an invisible OCR text layer over each original PDF page.
 * The input is never overwritten. All page rendering and output sizes are bounded.
 */
internal object SearchablePdfEngine {
    private const val MAX_INPUT_BYTES = 256 * 1024 * 1024
    private const val MAX_OUTPUT_BYTES = 256 * 1024 * 1024
    private const val MAX_PAGES = 1_000
    private const val MAX_PAGE_PIXELS = 10_000_000L
    private const val MAX_TEXT_CHARS = 16 * 1024 * 1024

    private data class Word(val text: String, val bounds: Rect)

    @Synchronized
    fun create(context: Context, bytes: ByteArray, language: String, dpi: Int): ByteArray {
        require(bytes.isNotEmpty()) { "PDF file is empty." }
        require(bytes.size <= MAX_INPUT_BYTES) { "PDF exceeds the 256 MiB input limit." }
        require(dpi in 150..600) { "OCR resolution must be between 150 and 600 DPI." }
        val safeLanguage = PdfOcrPolicy.normalizeLanguage(language)
        require(safeLanguage in setOf("rus", "eng", "rus+eng")) {
            "Offline searchable PDF supports Russian and English only."
        }

        PDFBoxResourceLoader.init(context)
        val fontFile = sequenceOf(
            File("/system/fonts/Roboto-Regular.ttf"),
            File("/system/fonts/NotoSans-Regular.ttf"),
        ).firstOrNull { it.isFile }
            ?: throw IllegalStateException("A Unicode system font is unavailable for the PDF text layer.")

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

        PDDocument.load(ByteArrayInputStream(bytes)).use { document ->
            require(document.numberOfPages in 1..MAX_PAGES) {
                "PDF exceeds the 1,000-page searchable PDF limit."
            }
            val api = TessBaseAPI()
            if (!api.init(tessdataRoot.absolutePath, safeLanguage)) {
                api.recycle()
                throw IllegalStateException("OCR language data could not be loaded.")
            }
            try {
                val font = fontFile.inputStream().use { PDType0Font.load(document, it, true) }
                val renderer = PDFRenderer(document)
                var totalTextChars = 0
                for (index in 0 until document.numberOfPages) {
                    val page = document.getPage(index)
                    val crop = page.cropBox
                    val rotation = ((page.rotation % 360) + 360) % 360
                    require(rotation == 0 || rotation == 90 || rotation == 180 || rotation == 270) {
                        "PDF page rotation must be a multiple of 90 degrees."
                    }
                    val scale = dpi / 72f
                    val renderedWidth = kotlin.math.ceil(
                        (if (rotation == 90 || rotation == 270) crop.height else crop.width) * scale
                    ).toLong()
                    val renderedHeight = kotlin.math.ceil(
                        (if (rotation == 90 || rotation == 270) crop.width else crop.height) * scale
                    ).toLong()
                    require(renderedWidth > 0 && renderedHeight > 0 &&
                        renderedWidth <= Int.MAX_VALUE && renderedHeight <= Int.MAX_VALUE &&
                        renderedWidth * renderedHeight <= MAX_PAGE_PIXELS) {
                        "PDF page ${index + 1} exceeds the 10-megapixel OCR rendering limit."
                    }
                    val image = renderer.renderImageWithDPI(index, dpi.toFloat(), ImageType.RGB)
                    val pixelCount = image.width.toLong() * image.height.toLong()
                    require(pixelCount <= MAX_PAGE_PIXELS) {
                        "PDF page ${index + 1} exceeds the 10-megapixel OCR rendering limit."
                    }
                    val words = try {
                        val bitmap = toBitmap(image)
                        try {
                            api.setImage(bitmap)
                            collectWords(api)
                        } finally {
                            bitmap.recycle()
                        }
                    } finally {
                        image.flush()
                    }
                    totalTextChars += words.sumOf { it.text.length }
                    require(totalTextChars <= MAX_TEXT_CHARS) {
                        "OCR output exceeds the 16 Mi-character processing limit."
                    }
                    if (words.isNotEmpty()) appendInvisibleText(document, page, font, words, dpi)
                }
                val output = LimitedByteArrayOutputStream(MAX_OUTPUT_BYTES)
                document.save(output)
                return output.toByteArray()
            } finally {
                api.recycle()
            }
        }
    }

    private fun toBitmap(image: BufferedImage): Bitmap {
        val bitmap = Bitmap.createBitmap(image.width, image.height, Bitmap.Config.ARGB_8888)
        val row = IntArray(image.width)
        try {
            for (y in 0 until image.height) {
                image.getRGB(0, y, image.width, 1, row, 0, image.width)
                bitmap.setPixels(row, 0, image.width, 0, y, image.width, 1)
            }
            return bitmap
        } catch (error: Exception) {
            bitmap.recycle()
            throw error
        }
    }

    private fun collectWords(api: TessBaseAPI): List<Word> {
        val iterator = api.resultIterator ?: return emptyList()
        val words = ArrayList<Word>()
        try {
            iterator.begin()
            do {
                val text = iterator.getUTF8Text(PageIteratorLevel.RIL_WORD)
                    ?.replace(Regex("[\\r\\n\\u0000-\\u001f]"), " ")
                    ?.trim()
                    .orEmpty()
                val bounds = iterator.getBoundingRect(PageIteratorLevel.RIL_WORD)
                if (text.isNotEmpty() && bounds != null &&
                    bounds.left >= 0 && bounds.top >= 0 &&
                    bounds.right > bounds.left && bounds.bottom > bounds.top) {
                    words.add(Word(text, Rect(bounds)))
                }
            } while (iterator.next(PageIteratorLevel.RIL_WORD))
        } finally {
            iterator.delete()
        }
        return words
    }

    private fun appendInvisibleText(
        document: PDDocument,
        page: PDPage,
        font: PDType0Font,
        words: List<Word>,
        dpi: Int,
    ) {
        val crop = page.cropBox
        val scale = dpi / 72f
        val rotation = ((page.rotation % 360) + 360) % 360
        require(rotation == 0 || rotation == 90 || rotation == 180 || rotation == 270) {
            "PDF page rotation must be a multiple of 90 degrees."
        }
        PDPageContentStream(
            document,
            page,
            PDPageContentStream.AppendMode.APPEND,
            true,
            true,
        ).use { stream ->
            for (word in words) {
                val left = word.bounds.left.toFloat()
                val right = word.bounds.right.toFloat()
                val bottom = word.bounds.bottom.toFloat()
                val (x0, y0) = imageToPage(left, bottom, crop, rotation, scale)
                val (x1, y1) = imageToPage(right, bottom, crop, rotation, scale)
                val width = kotlin.math.hypot((x1 - x0).toDouble(), (y1 - y0).toDouble()).toFloat()
                val height = word.bounds.height() / scale
                if (width <= 0f || height <= 0f) continue

                val fontSize = height.coerceIn(1f, 256f)
                val advance = runCatching { font.getStringWidth(word.text) / 1000f * fontSize }
                    .getOrDefault(0f)
                if (advance <= 0f) continue
                val horizontalScale = (width / advance * 100f).coerceIn(10f, 1_000f)
                val dx = (x1 - x0) / width
                val dy = (y1 - y0) / width
                stream.beginText()
                stream.setRenderingMode(RenderingMode.NEITHER)
                stream.setFont(font, fontSize)
                stream.setHorizontalScaling(horizontalScale)
                stream.setTextMatrix(Matrix(dx, dy, -dy, dx, x0, y0))
                stream.showText(word.text)
                stream.endText()
            }
        }
    }

    private fun imageToPage(
        x: Float,
        y: Float,
        crop: PDRectangle,
        rotation: Int,
        scale: Float,
    ): Pair<Float, Float> {
        return when (rotation) {
            90 -> crop.lowerLeftX + y / scale to crop.lowerLeftY + x / scale
            180 -> crop.upperRightX - x / scale to crop.lowerLeftY + y / scale
            270 -> crop.upperRightX - y / scale to crop.upperRightY - x / scale
            else -> crop.lowerLeftX + x / scale to crop.upperRightY - y / scale
        }
    }

    private class LimitedByteArrayOutputStream(private val limit: Int) : ByteArrayOutputStream() {
        override fun write(value: Int) {
            check(count < limit) { "Searchable PDF exceeds the 256 MiB output limit." }
            super.write(value)
        }

        override fun write(buffer: ByteArray, offset: Int, length: Int) {
            check(length >= 0 && count.toLong() + length <= limit) {
                "Searchable PDF exceeds the 256 MiB output limit."
            }
            super.write(buffer, offset, length)
        }
    }
}
