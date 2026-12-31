package com.einkxt.flutter

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import java.io.ByteArrayOutputStream
import java.io.File
import kotlin.math.max
import kotlin.math.roundToInt

/** Render one page from a private library copy. Never export, OCR or upload it. */
internal object LibraryPdfRenderer {
    private const val MAX_INPUT_BYTES = 128L * 1024 * 1024
    private const val MAX_LONG_SIDE = 2048

    private fun <T> open(context: Context, id: String, operation: (PdfRenderer) -> T): T {
        require(id.matches(Regex("^[a-f0-9]{32}$"))) { "Invalid library book ID." }
        val root = File(context.filesDir, "book-library").canonicalFile
        val directory = File(root, id)
        val file = File(directory, "book.bin")
        require(directory.canonicalFile == directory && file.canonicalFile == file) { "Invalid library book path." }
        require(file.isFile && file.length() in 1L..MAX_INPUT_BYTES) { "Invalid library PDF file." }
        val descriptor = ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY)
        val renderer = try {
            PdfRenderer(descriptor)
        } catch (error: Exception) {
            descriptor.close()
            throw error
        }
        // PdfRenderer owns the descriptor after successful construction.
        return renderer.use(operation)
    }

    fun count(context: Context, id: String): Int = open(context, id) { renderer ->
        require(renderer.pageCount > 0) { "PDF has no pages." }
        renderer.pageCount
    }

    fun page(context: Context, id: String, index: Int): ByteArray = open(context, id) { renderer ->
        require(index in 0 until renderer.pageCount) { "Invalid PDF page." }
        renderer.openPage(index).use { page ->
            require(page.width > 0 && page.height > 0) { "Invalid PDF page dimensions." }
            val scale = MAX_LONG_SIDE.toFloat() / max(page.width, page.height)
            val width = (page.width * scale).roundToInt().coerceIn(1, MAX_LONG_SIDE)
            val height = (page.height * scale).roundToInt().coerceIn(1, MAX_LONG_SIDE)
            val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
            try {
                bitmap.eraseColor(Color.WHITE)
                val matrix = Matrix().apply { setScale(scale, scale) }
                page.render(bitmap, null, matrix, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                ByteArrayOutputStream().use { output ->
                    require(bitmap.compress(Bitmap.CompressFormat.PNG, 100, output)) { "Cannot render PDF page." }
                    output.toByteArray()
                }
            } finally {
                bitmap.recycle()
            }
        }
    }
}
