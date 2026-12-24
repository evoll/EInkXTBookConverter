package com.einkxt.flutter

import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.text.PDFTextStripper
import com.tom_roush.pdfbox.text.TextPosition

/** Ignore glyph baselines outside the visible CropBox, including offset boxes. */
internal class CropAwarePdfTextStripper : PDFTextStripper() {
    private var cropWidth = 0f
    private var cropHeight = 0f

    override fun startPage(page: PDPage) {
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
            super.processTextPosition(text)
        }
    }
}

internal object PdfCropPolicy {
    fun containsBaseline(x: Float, y: Float, width: Float, height: Float): Boolean =
        x.isFinite() && y.isFinite() && width.isFinite() && height.isFinite() &&
            width > 0 && height > 0 && x in 0f..width && y in 0f..height
}
