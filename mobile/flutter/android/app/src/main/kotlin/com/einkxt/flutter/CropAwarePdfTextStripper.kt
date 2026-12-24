package com.einkxt.flutter

import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.text.PDFTextStripper
import com.tom_roush.pdfbox.text.TextPosition

/** Ignore glyph baselines outside the visible CropBox, including offset boxes. */
internal class CropAwarePdfTextStripper : PDFTextStripper() {
    private var cropWidth = 0f
    private var cropHeight = 0f
    private var canReorder = false
    private val glyphs = ArrayList<PdfColumnOrder.Glyph>()

    fun extractCurrentPage(document: PDDocument): String {
        glyphs.clear()
        canReorder = true
        val original = getText(document).trim()
        return if (canReorder) PdfColumnOrder.reorder(glyphs, cropWidth, cropHeight, original) else original
    }

    override fun startPage(page: PDPage) {
        if (page.rotation % 360 != 0) canReorder = false
        cropWidth = page.cropBox.width
        cropHeight = page.cropBox.height
        super.startPage(page)
    }

    override fun processTextPosition(text: TextPosition) {
        // PDFBox translates the text matrix by the CropBox's lower-left
        // corner before constructing TextPosition. These coordinates remain
        // in page space even when the page has a rotation.
        val matrix = text.textMatrix
        if (PdfCropPolicy.containsBaseline(matrix.translateX, matrix.translateY, cropWidth, cropHeight)) {
            if (canReorder) {
                val value = text.unicode ?: ""
                if (text.dir != 0f || glyphs.size >= 100_000) {
                    canReorder = false
                    glyphs.clear()
                } else if (value.isNotEmpty()) {
                    glyphs.add(PdfColumnOrder.Glyph(text.xDirAdj, text.yDirAdj,
                        text.widthDirAdj, text.widthOfSpace, value))
                }
            }
            super.processTextPosition(text)
        }
    }
}

internal object PdfCropPolicy {
    fun containsBaseline(x: Float, y: Float, width: Float, height: Float): Boolean =
        x.isFinite() && y.isFinite() && width.isFinite() && height.isFinite() &&
            width > 0 && height > 0 && x in 0f..width && y in 0f..height
}
