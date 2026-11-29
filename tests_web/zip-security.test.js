const test = require('node:test');
const assert = require('node:assert/strict');
const zip = require('../web/zip-security.js');

for (const name of ['../outside.txt', '/absolute.txt', 'C:/outside.txt', 'folder\\file.txt', 'a/../b.txt', 'a/./b.txt', 'a//b.txt', '']) {
  test(`rejects unsafe ZIP member path: ${JSON.stringify(name)}`, () => {
    assert.throws(() => zip.validateMemberName(name));
  });
}

test('accepts safe EPUB member names including UTF-8 and directory entries', () => {
  assert.equal(zip.validateMemberName('OEBPS/текст.xhtml'), 'OEBPS/текст.xhtml');
  assert.equal(zip.validateMemberName('META-INF/'), 'META-INF/');
});

test('rejects multi-disk and inconsistent EOCD records', () => {
  const bytes = new Uint8Array(22), view = new DataView(bytes.buffer);
  view.setUint32(0, 0x06054b50, true);
  assert.deepEqual(zip.validateEocd(view, 0), { count: 0, centralSize: 0, centralOffset: 0 });
  view.setUint16(4, 1, true);
  assert.throws(() => zip.validateEocd(view, 0), /Multi-disk/);
});

test('validates local and central entry metadata and member data bounds', () => {
  const name = new TextEncoder().encode('mimetype'), payload = new TextEncoder().encode('application/epub+zip');
  const bytes = new Uint8Array(30 + name.length + payload.length), view = new DataView(bytes.buffer);
  view.setUint32(0, 0x04034b50, true); view.setUint16(6, 0x0800, true); view.setUint16(8, 0, true);
  view.setUint32(18, payload.length, true); view.setUint32(22, payload.length, true);
  view.setUint16(26, name.length, true); bytes.set(name, 30); bytes.set(payload, 30 + name.length);
  const entry = { localOffset: 0, flags: 0x0800, method: 0, csize: payload.length, usize: payload.length, crc: 0 };
  const range = zip.validateLocalEntry(view, bytes, entry, 'mimetype', bytes.length);
  assert.equal(range.start, 30 + name.length);
  assert.equal(range.end, bytes.length);
  assert.throws(() => zip.validateLocalEntry(view, bytes, { ...entry, flags: 0 }, 'mimetype', bytes.length), /metadata differ/);
});

test('rejects overlapping local ZIP records', () => {
  assert.throws(() => zip.validateEntryRanges([
    { headerStart: 0, end: 40, recordEnd: 44 },
    { headerStart: 42, end: 80, recordEnd: 80 }
  ]), /overlap/);
});

test('rejects dangerous flags, unsupported compression and high expansion ratios', () => {
  const base = { flags: 0x0800, method: 0, csize: 10, usize: 10 };
  assert.doesNotThrow(() => zip.validateSizes(base, 'ok.bin'));
  assert.throws(() => zip.validateSizes({ ...base, flags: 1 }, 'encrypted.bin'), /flags/);
  assert.throws(() => zip.validateSizes({ ...base, method: 12 }, 'compressed.bin'), /compression method/);
  assert.throws(() => zip.validateSizes({ ...base, csize: 1, usize: 301 }, 'bomb.bin'), /ratio/);
  assert.throws(() => zip.validateSizes({ ...base, usize: zip.MAX_ENTRY_UNCOMPRESSED + 1 }, 'large.bin'), /128 MiB/);
});


test('rejects file/directory conflicts and files used as parent directories', () => {
  assert.throws(() => zip.validateMemberSet(['node', 'node/child.xhtml']), /nested under a file/);
  assert.throws(() => zip.validateMemberSet(['node', 'node/']), /conflict/);
  assert.doesNotThrow(() => zip.validateMemberSet(['OEBPS/', 'OEBPS/text/chapter.xhtml']));
});

test('validates ZIP extra-field structure and rejects ambiguous ZIP64/Unicode path fields', () => {
  const valid = new Uint8Array([0x55, 0x54, 0x00, 0x00]);
  assert.doesNotThrow(() => zip.validateExtraFields(valid, 0, valid.length, 'sample'));
  const zip64 = new Uint8Array([0x01, 0x00, 0x00, 0x00]);
  assert.throws(() => zip.validateExtraFields(zip64, 0, zip64.length, 'sample'), /ZIP64 extra/);
  const unicodePath = new Uint8Array([0x75, 0x70, 0x00, 0x00]);
  assert.throws(() => zip.validateExtraFields(unicodePath, 0, unicodePath.length, 'sample'), /Unicode path/);
  assert.throws(() => zip.validateExtraFields(new Uint8Array([0x55, 0x54, 0x05, 0x00, 0x01]), 0, 5, 'sample'), /extra field length/);
});

test('rejects Unix symbolic links and special files', () => {
  const base = { flags: 0x0800, method: 0, csize: 1, usize: 1, versionMadeBy: 3 << 8, externalAttr: (0xa000 << 16) >>> 0 };
  assert.throws(() => zip.validateSizes(base, 'link'), /Symbolic links/);
  assert.throws(() => zip.validateSizes({ ...base, externalAttr: (0x6000 << 16) >>> 0 }, 'fifo'), /special-file/);
});
