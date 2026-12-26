package com.einkxt.flutter

import java.io.InputStream
import java.io.OutputStream

/** Bounded copy used for both individual documents and folder selections. */
object SafInputCopy {
    data class Result(val bytes: Long, val fingerprint: String)

    fun copy(
        input: InputStream,
        output: OutputStream,
        availableBytes: Long,
        maxFileBytes: Long = 128L * 1024 * 1024
    ): Result {
        require(availableBytes >= 0 && maxFileBytes >= 0)
        val buffer = ByteArray(64 * 1024)
        var size = 0L
        var first = 0x811c9dc5L
        var second = 0x9e3779b9L
        while (true) {
            var count = input.read(buffer)
            if (count < 0) break
            if (count == 0) {
                val byte = input.read()
                if (byte < 0) break
                buffer[0] = byte.toByte()
                count = 1
            }
            if (count.toLong() > maxFileBytes - size) {
                throw IllegalStateException("A selected book exceeds the 128 MiB per-file import limit.")
            }
            if (count.toLong() > availableBytes - size) {
                throw IllegalStateException("Selected books exceed the 256 MiB aggregate import limit.")
            }
            for (index in 0 until count) {
                val value = (buffer[index].toInt() and 0xff).toLong()
                first = ((first xor value) * 0x01000193L) and 0xffffffffL
                second = ((second * 33L) xor (value + 0x9dL)) and 0xffffffffL
            }
            output.write(buffer, 0, count)
            size += count
        }
        val fingerprint = first.toString(16).padStart(8, '0') +
            second.toString(16).padStart(8, '0')
        return Result(size, fingerprint)
    }
}
