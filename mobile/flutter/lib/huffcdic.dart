import 'dart:typed_data';

int _u16(Uint8List data, int offset) {
  if (offset < 0 || offset + 2 > data.length) throw const FormatException('Truncated CDIC field.');
  return (data[offset] << 8) | data[offset + 1];
}

int _u32(Uint8List data, int offset) {
  if (offset < 0 || offset + 4 > data.length) throw const FormatException('Truncated HUFF field.');
  return (data[offset] << 24) | (data[offset + 1] << 16) |
      (data[offset + 2] << 8) | data[offset + 3];
}

class _Phrase {
  _Phrase(this.data, this.literal);
  Uint8List data;
  bool literal;
  bool decoding = false;
}

/// Bounded HUFF/CDIC decoder for MOBI6 text records.
class HuffCdicDecoder {
  HuffCdicDecoder(Uint8List huff, List<Uint8List> cdic) {
    _readHuff(huff);
    for (final record in cdic) { _readCdic(record); }
    if (_total == null || _phrases.length != _total) {
      throw const FormatException('Incomplete CDIC dictionary.');
    }
  }

  final _length = List<int>.filled(256, 0);
  final _settled = List<bool>.filled(256, false);
  final _base = List<int>.filled(256, 0);
  final _smallest = List<int>.filled(33, 0);
  final _baseByLength = List<int>.filled(33, 0);
  final _phrases = <_Phrase>[];
  int? _total;
  int _dictionaryBytes = 0;

  int _indexBase(int value, int length) {
    if (value >= (1 << length)) throw const FormatException('Invalid HUFF code base.');
    return ((value + 1) << (32 - length)) - 1;
  }

  void _readHuff(Uint8List data) {
    if (data.length < 24 || String.fromCharCodes(data.take(4)) != 'HUFF') {
      throw const FormatException('Invalid HUFF record.');
    }
    final first = _u32(data, 8), lengths = _u32(data, 12);
    if (first + 1024 > data.length || lengths + 256 > data.length) {
      throw const FormatException('HUFF tables exceed the record.');
    }
    for (var i = 0; i < 256; i++) {
      final entry = _u32(data, first + i * 4);
      final length = entry & 31;
      final settled = (entry & 128) != 0;
      if (length < 1 || (length <= 8 && !settled)) {
        throw const FormatException('Invalid HUFF code length.');
      }
      _length[i] = length;
      _settled[i] = settled;
      _base[i] = _indexBase(entry >> 8, length);
    }
    for (var length = 1; length <= 32; length++) {
      final at = lengths + (length - 1) * 8;
      _smallest[length] = _u32(data, at) << (32 - length);
      _baseByLength[length] = _indexBase(_u32(data, at + 4), length);
    }
  }

  void _charge(int amount) {
    _dictionaryBytes += amount;
    if (_dictionaryBytes > 16 * 1024 * 1024) {
      throw const FormatException('CDIC dictionary exceeds the 16 MiB limit.');
    }
  }

  void _readCdic(Uint8List data) {
    if (data.length < 16 || String.fromCharCodes(data.take(4)) != 'CDIC') {
      throw const FormatException('Invalid CDIC record.');
    }
    final total = _u32(data, 8), bits = _u32(data, 12);
    if ((_total != null && _total != total) || bits > 16 || total > 65536 || total < _phrases.length) {
      throw const FormatException('Invalid CDIC phrase count.');
    }
    _total = total;
    final remaining = total - _phrases.length;
    final expected = remaining < (1 << bits) ? remaining : (1 << bits);
    for (var i = 0; i < expected; i++) {
      final start = 16 + _u16(data, 16 + i * 2);
      if (start < 16 + expected * 2 || start + 2 > data.length) {
        throw const FormatException('Invalid CDIC phrase offset.');
      }
      final flag = _u16(data, start), length = flag & 0x7fff;
      if (start + 2 + length > data.length) throw const FormatException('Truncated CDIC phrase.');
      _charge(64 + length);
      _phrases.add(_Phrase(Uint8List.sublistView(data, start + 2, start + 2 + length), (flag & 0x8000) != 0));
    }
  }

  int _next32(Uint8List data, int bit) {
    final start = bit >> 3, shift = bit & 7;
    var window = 0;
    for (var i = 0; i < 5; i++) {
      window = (window << 8) | (start + i < data.length ? data[start + i] : 0);
    }
    return (window >> (8 - shift)) & 0xffffffff;
  }

  Uint8List decode(Uint8List data, int maxOutput) {
    if (maxOutput < 0) throw ArgumentError.value(maxOutput);
    return _decode(data, maxOutput, 0);
  }

  Uint8List _decode(Uint8List data, int limit, int depth) {
    final output = BytesBuilder(copy: false);
    var bit = 0;
    final totalBits = data.length * 8;
    while (bit <= totalBits && output.length < limit) {
      final window = _next32(data, bit), first = window >> 24;
      var length = _length[first], base = _base[first];
      if (!_settled[first]) {
        while (length <= 32 && window < _smallest[length]) { length++; }
        if (length > 32) throw const FormatException('Invalid HUFF code.');
        base = _baseByLength[length];
      }
      bit += length;
      if (bit > totalBits) break;
      final index = (base - window) >> (32 - length);
      if (index < 0 || index >= _phrases.length) throw const FormatException('HUFF phrase index is invalid.');
      final phrase = _phrase(index, depth);
      final remaining = limit - output.length;
      if (phrase.length > remaining) {
        if (depth != 0) throw const FormatException('Nested CDIC phrase exceeds its limit.');
        output.add(Uint8List.sublistView(phrase, 0, remaining));
        break;
      }
      output.add(phrase);
    }
    return output.takeBytes();
  }

  Uint8List _phrase(int index, int depth) {
    final phrase = _phrases[index];
    if (phrase.literal) return phrase.data;
    if (phrase.decoding || depth >= 32) throw const FormatException('Recursive CDIC phrase.');
    phrase.decoding = true;
    try {
      final decoded = _decode(phrase.data, 64 * 1024, depth + 1);
      _charge(decoded.length - phrase.data.length);
      phrase.data = decoded;
      phrase.literal = true;
      return decoded;
    } finally {
      phrase.decoding = false;
    }
  }
}
