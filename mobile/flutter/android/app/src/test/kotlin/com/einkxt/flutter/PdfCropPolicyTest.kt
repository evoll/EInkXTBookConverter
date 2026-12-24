package com.einkxt.flutter

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PdfCropPolicyTest {
    @Test fun acceptsOnlyFiniteBaselinesInsideTheCropBox() {
        assertTrue(PdfCropPolicy.containsBaseline(0f, 0f, 300f, 200f))
        assertTrue(PdfCropPolicy.containsBaseline(300f, 200f, 300f, 200f))
        assertFalse(PdfCropPolicy.containsBaseline(-1f, 10f, 300f, 200f))
        assertFalse(PdfCropPolicy.containsBaseline(10f, 201f, 300f, 200f))
        assertFalse(PdfCropPolicy.containsBaseline(Float.NaN, 10f, 300f, 200f))
        assertFalse(PdfCropPolicy.containsBaseline(1f, 1f, 0f, 200f))
    }
}
