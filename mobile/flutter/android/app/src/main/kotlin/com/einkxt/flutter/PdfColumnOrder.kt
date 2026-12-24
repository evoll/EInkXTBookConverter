package com.einkxt.flutter

import java.lang.Character.getDirectionality

/** Conservative two-column ordering for horizontal, left-to-right PDF text. */
internal object PdfColumnOrder {
    data class Glyph(val x: Float, val y: Float, val width: Float, val space: Float, val text: String)
    private data class Line(val y: Float, val glyphs: MutableList<Glyph> = mutableListOf())

    fun reorder(glyphs: List<Glyph>, width: Float, height: Float, original: String): String {
        if (glyphs.size !in 20..100_000 || width <= 0 || height <= 0) return original
        if (glyphs.any { !it.x.isFinite() || !it.y.isFinite() || !it.width.isFinite() ||
                it.text.any { c -> getDirectionality(c) == Character.DIRECTIONALITY_RIGHT_TO_LEFT ||
                    getDirectionality(c) == Character.DIRECTIONALITY_RIGHT_TO_LEFT_ARABIC } }) return original
        val lines = mutableListOf<Line>()
        for (glyph in glyphs.sortedWith(compareBy<Glyph> { it.y }.thenBy { it.x })) {
            val last = lines.lastOrNull()
            if (last == null || kotlin.math.abs(last.y - glyph.y) > 2.5f) {
                lines.add(Line(glyph.y, mutableListOf(glyph)))
            } else last.glyphs.add(glyph)
        }
        val left = mutableListOf<Pair<Float, String>>()
        val right = mutableListOf<Pair<Float, String>>()
        val midpoint = width / 2
        for (line in lines) {
            val segments = mutableListOf<MutableList<Glyph>>()
            for (glyph in line.glyphs.sortedBy { it.x }) {
                val current = segments.lastOrNull()
                val previous = current?.lastOrNull()
                val gap = if (previous == null) 0f else glyph.x - previous.x - previous.width
                if (current == null || gap > width * .12f) segments.add(mutableListOf(glyph))
                else current.add(glyph)
            }
            for (segment in segments) {
                val first = segment.first()
                val last = segment.last()
                val text = buildString {
                    var previous: Glyph? = null
                    for (glyph in segment) {
                        val prev = previous
                        if (prev != null && isNotEmpty() && !last().isWhitespace() &&
                            glyph.text.firstOrNull()?.isWhitespace() == false &&
                            glyph.x - prev.x - prev.width > maxOf(1f, minOf(prev.space, glyph.space) * .45f)) append(' ')
                        append(glyph.text)
                        previous = glyph
                    }
                }.trim()
                if (text.isEmpty()) continue
                when {
                    last.x + last.width < midpoint + width * .02f && first.x < midpoint - width * .10f ->
                        left.add(line.y to text)
                    first.x > midpoint + width * .02f -> right.add(line.y to text)
                    else -> return original
                }
            }
        }
        if (left.size < 3 || right.size < 3) return original
        val overlap = minOf(left.maxOf { it.first }, right.maxOf { it.first }) -
            maxOf(left.minOf { it.first }, right.minOf { it.first })
        if (overlap < height * .10f) return original
        val candidate = (left + right).joinToString("\n") { it.second }
        // PDFBox may normalize ligatures or suppress duplicate glyphs. Never
        // replace its result unless every non-whitespace character is retained.
        fun inventory(value: String) = value.filterNot { it.isWhitespace() }.groupingBy { it }.eachCount()
        return if (inventory(candidate) == inventory(original)) candidate else original
    }
}
