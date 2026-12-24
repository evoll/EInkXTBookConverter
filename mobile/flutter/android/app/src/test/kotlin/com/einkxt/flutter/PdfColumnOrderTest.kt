package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Test

class PdfColumnOrderTest {
    private fun line(text: String, x: Float, y: Float) = text.mapIndexed { index, char ->
        PdfColumnOrder.Glyph(x + index * 5, y, 5f, 5f, char.toString())
    }

    @Test fun ordersClearColumnsAndPreservesAllCharacters() {
        val left = listOf("Left one", "Left two", "Left three")
        val right = listOf("Right one", "Right two", "Right three")
        val glyphs = (0..2).flatMap { i ->
            line(left[i], 20f, 100f + i * 50) + line(right[i], 330f, 100f + i * 50)
        }
        val original = (0..2).joinToString("\n") { "${left[it]} ${right[it]}" }
        assertEquals((left + right).joinToString("\n"), PdfColumnOrder.reorder(glyphs, 600f, 800f, original))
    }

    @Test fun fallsBackWhenCharactersWouldBeLostOrDirectionIsRtl() {
        val glyphs = (0..2).flatMap { i ->
            line("Left text", 20f, 100f + i * 50) + line("Right text", 330f, 100f + i * 50)
        }
        assertEquals("original", PdfColumnOrder.reorder(glyphs, 600f, 800f, "original"))
        val rtl = glyphs + PdfColumnOrder.Glyph(20f, 300f, 5f, 5f, "א")
        assertEquals("original", PdfColumnOrder.reorder(rtl, 600f, 800f, "original"))
    }
}
