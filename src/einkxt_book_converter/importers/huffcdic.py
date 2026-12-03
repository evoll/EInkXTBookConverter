"""Bounded clean-room decoder for Mobipocket HUFF/CDIC text compression.

The decoder follows the publicly described HUFF/CDIC record layout. It deliberately
limits dictionary memory, recursive phrase expansion, and output bytes.
"""
from __future__ import annotations

import struct


class HuffCdicError(ValueError):
    """Malformed or unsafe HUFF/CDIC data."""


MAX_DICTIONARY_BYTES = 16 * 1024 * 1024
MAX_PHRASE_BYTES = 64 * 1024
MAX_PHRASE_DEPTH = 32
PHRASE_OVERHEAD = 64


def _u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise HuffCdicError("Truncated HUFF/CDIC 16-bit field.")
    return struct.unpack_from(">H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise HuffCdicError("Truncated HUFF/CDIC 32-bit field.")
    return struct.unpack_from(">I", data, offset)[0]


def _index_base(base: int, length: int) -> int:
    return ((base + 1) << (32 - length)) - 1


class HuffCdic:
    def __init__(self, huff_record: bytes, cdic_records: list[bytes]):
        self.length_by_first = [0] * 256
        self.settled_by_first = [False] * 256
        self.base_by_first = [0] * 256
        self.smallest_by_length = [0] * 33
        self.base_by_length = [0] * 33
        self.phrases: list[dict[str, object]] = []
        self.dictionary_bytes = 0
        self.total_phrases: int | None = None
        self._read_huff(huff_record)
        for record in cdic_records:
            self._read_cdic(record)
        if self.total_phrases is None or len(self.phrases) != self.total_phrases:
            raise HuffCdicError('CDIC records do not contain the declared complete phrase table.')

    def _read_huff(self, data: bytes) -> None:
        if len(data) < 24 or data[:4] != b"HUFF":
            raise HuffCdicError("Missing or malformed HUFF record.")
        first_offset = _u32(data, 8)
        length_offset = _u32(data, 12)
        if first_offset + 256 * 4 > len(data) or length_offset + 32 * 8 > len(data):
            raise HuffCdicError("HUFF tables exceed the record bounds.")
        for first in range(256):
            entry = _u32(data, first_offset + first * 4)
            length = entry & 0x1F
            settled = bool(entry & 0x80)
            if not 1 <= length <= 32 or (length <= 8 and not settled):
                raise HuffCdicError(f"Invalid HUFF first-byte entry {first}.")
            self.length_by_first[first] = length
            self.settled_by_first[first] = settled
            self.base_by_first[first] = _index_base(entry >> 8, length)
        for length in range(1, 33):
            at = length_offset + (length - 1) * 8
            self.smallest_by_length[length] = _u32(data, at) << (32 - length)
            self.base_by_length[length] = _index_base(_u32(data, at + 4), length)

    def _charge(self, amount: int) -> None:
        self.dictionary_bytes += amount
        if self.dictionary_bytes > MAX_DICTIONARY_BYTES:
            raise HuffCdicError("CDIC dictionary exceeds the 16 MiB safety limit.")

    def _read_cdic(self, data: bytes) -> None:
        if len(data) < 16 or data[:4] != b"CDIC":
            raise HuffCdicError("Missing or malformed CDIC record.")
        total = _u32(data, 8)
        index_bits = _u32(data, 12)
        if self.total_phrases is None:
            self.total_phrases = total
        elif total != self.total_phrases:
            raise HuffCdicError("CDIC records disagree about the total phrase count.")
        if index_bits > 16:
            raise HuffCdicError("CDIC index bits exceed the safety limit.")
        expected = min(1 << index_bits, total - len(self.phrases))
        if expected < 0 or len(self.phrases) + expected > 65536:
            raise HuffCdicError("CDIC phrase count is invalid or too large.")
        for i in range(expected):
            at = 16 + i * 2
            relative = _u16(data, at)
            start = 16 + relative
            if start < 16 + expected * 2:
                raise HuffCdicError("CDIC phrase overlaps its offset table.")
            if start + 2 > len(data):
                raise HuffCdicError("CDIC phrase offset is outside its record.")
            length_flag = _u16(data, start)
            length = length_flag & 0x7FFF
            end = start + 2 + length
            if end > len(data):
                raise HuffCdicError("CDIC phrase exceeds its record.")
            self._charge(PHRASE_OVERHEAD + length)
            self.phrases.append({"data": data[start + 2:end], "literal": bool(length_flag & 0x8000),
                                 "decoding": False})

    @staticmethod
    def _next32(data: bytes, bit_position: int) -> int:
        byte_index, bit_in_byte = divmod(bit_position, 8)
        window = 0
        for i in range(5):
            window = (window << 8) | (data[byte_index + i] if byte_index + i < len(data) else 0)
        return (window >> (8 - bit_in_byte)) & 0xFFFFFFFF

    def decode(self, data: bytes, max_output: int) -> bytes:
        if max_output < 0:
            raise ValueError("max_output must be non-negative")
        return self._decode_stream(data, max_output, 0)

    def _decode_stream(self, data: bytes, max_output: int, depth: int) -> bytes:
        output = bytearray()
        total_bits = len(data) * 8
        bit_position = 0
        while bit_position <= total_bits and len(output) < max_output:
            window = self._next32(data, bit_position)
            first = window >> 24
            length = self.length_by_first[first]
            base = self.base_by_first[first]
            if not self.settled_by_first[first]:
                while length <= 32 and window < self.smallest_by_length[length]:
                    length += 1
                if length > 32:
                    raise HuffCdicError("HUFF code matches no code length.")
                base = self.base_by_length[length]
            bit_position += length
            if bit_position > total_bits:
                break
            index = (base - window) >> (32 - length)
            if index < 0 or index >= len(self.phrases):
                raise HuffCdicError("HUFF code points outside the CDIC dictionary.")
            phrase = self._phrase(index, depth)
            remaining = max_output - len(output)
            if len(phrase) > remaining:
                if depth:
                    raise HuffCdicError("Nested CDIC phrase exceeds its output limit.")
                output.extend(phrase[:remaining])
                break
            output.extend(phrase)
        return bytes(output)

    def _phrase(self, index: int, depth: int) -> bytes:
        phrase = self.phrases[index]
        data = phrase["data"]
        assert isinstance(data, bytes)
        if phrase["literal"]:
            return data
        if phrase["decoding"]:
            raise HuffCdicError("CDIC phrase recursively references itself.")
        if depth >= MAX_PHRASE_DEPTH:
            raise HuffCdicError("CDIC phrase nesting exceeds 32 levels.")
        phrase["decoding"] = True
        decoded = self._decode_stream(data, MAX_PHRASE_BYTES, depth + 1)
        self._charge(len(decoded) - len(data))
        phrase["data"] = decoded
        phrase["literal"] = True
        phrase["decoding"] = False
        return decoded
