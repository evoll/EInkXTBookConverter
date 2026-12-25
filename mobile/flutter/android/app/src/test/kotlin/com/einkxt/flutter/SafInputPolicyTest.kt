package com.einkxt.flutter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SafInputPolicyTest {
    private val extensions = setOf("fb2.zip", "fb3.zip", "epub", "fbz")

    @Test
    fun acceptsCompoundNamesRegardlessOfCase() {
        assertTrue(SafInputPolicy.isSupportedName("Книга.FB2.ZIP", extensions))
        assertTrue(SafInputPolicy.isSupportedName("Book.fb3.zip", extensions))
        assertFalse(SafInputPolicy.isSupportedName("Book.zip", extensions))
        assertFalse(SafInputPolicy.isSupportedName("dir/Book.fb2.zip", extensions))
        assertFalse(SafInputPolicy.isSupportedName("Book\n.fb2.zip", extensions))
    }

    @Test
    fun usesUriSegmentOnlyWhenProviderNameIsMissing() {
        assertEquals("Книга.fb2.zip", SafInputPolicy.resolveName(null, "primary:Books/Книга.fb2.zip", extensions))
        assertEquals("Book.fb3.zip", SafInputPolicy.resolveName("Book.fb3.zip", "123", extensions))
        assertNull(SafInputPolicy.resolveName(null, "123456", extensions))
        assertNull(SafInputPolicy.resolveName("unknown.zip", "Book.fb2.zip", extensions))
    }
}
