const test = require('node:test');
const assert = require('node:assert/strict');
const {deflateRawSync} = require('node:zlib');

// A stored ZIP with the known CRC-32 of the ASCII payload "123456789".
function archive(name, options = {}) {
  const nameBytes = Buffer.from(name), payload = options.packed ?? Buffer.from('123456789');
  const localSize = 30 + nameBytes.length + payload.length;
  const centralSize = 46 + nameBytes.length;
  const bytes = Buffer.alloc(localSize + centralSize + 22);
  bytes.writeUInt32LE(0x04034b50, 0);
  bytes.writeUInt16LE(options.flags ?? 0x800, 6);
  bytes.writeUInt16LE(options.method ?? 0, 8);
  bytes.writeUInt32LE(0xcbf43926, 14);
  bytes.writeUInt32LE(payload.length, 18);
  bytes.writeUInt32LE(options.expandedSize ?? 9, 22);
  bytes.writeUInt16LE(nameBytes.length, 26);
  nameBytes.copy(bytes, 30);
  payload.copy(bytes, 30 + nameBytes.length);
  const c = localSize;
  bytes.writeUInt32LE(0x02014b50, c);
  bytes.writeUInt16LE(0x314, c + 4);
  bytes.writeUInt16LE(options.flags ?? 0x800, c + 8);
  bytes.writeUInt16LE(options.method ?? 0, c + 10);
  bytes.writeUInt32LE(0xcbf43926, c + 16);
  bytes.writeUInt32LE(payload.length, c + 20);
  bytes.writeUInt32LE(options.expandedSize ?? 9, c + 24);
  bytes.writeUInt16LE(nameBytes.length, c + 28);
  bytes.writeUInt32LE(options.attributes ?? 0, c + 38);
  nameBytes.copy(bytes, c + 46);
  const e = c + centralSize;
  bytes.writeUInt32LE(0x06054b50, e);
  bytes.writeUInt16LE(1, e + 8);
  bytes.writeUInt16LE(1, e + 10);
  bytes.writeUInt32LE(centralSize, e + 12);
  bytes.writeUInt32LE(c, e + 16);
  return bytes;
}

const unzip = async bytes => (await import('../web/local-converter.js')).unzip(new Uint8Array(bytes));

test('reads nested Unicode ebook paths', async () => {
  const result = await unzip(archive('Книги/текст.fb2'));
  assert.equal(Buffer.from(result.get('Книги/текст.fb2')).toString(), '123456789');
});

for (const name of ['../outside.fb2', '/absolute.fb2', 'C:/outside.fb2', 'folder\\file.fb2', 'a/../b.fb2']) {
  test('rejects unsafe ZIP member ' + name, async () => {
    await assert.rejects(unzip(archive(name)), /ZIP path|traversal/i);
  });
}

test('rejects encrypted entries and unsupported compression', async () => {
  await assert.rejects(unzip(archive('book.fb2', {flags: 1})), /Encrypted/);
  await assert.rejects(unzip(archive('book.fb2', {method: 12})), /compression/);
});

test('rejects Unix symbolic links and special files', async () => {
  for (const type of [0xa000, 0x6000]) {
    await assert.rejects(unzip(archive('book.fb2', {attributes: (type << 16) >>> 0})), /symbolic links and special files/);
  }
});

test('rejects corrupted payload and inconsistent local metadata', async () => {
  const corrupted = archive('book.fb2');
  corrupted[30 + Buffer.byteLength('book.fb2')] ^= 1;
  await assert.rejects(unzip(corrupted), /CRC/);
  const mismatch = archive('book.fb2');
  mismatch.writeUInt32LE(0, 14);
  await assert.rejects(unzip(mismatch), /size or CRC mismatch/);
});

test('rejects multi-disk archives', async () => {
  const bytes = archive('book.fb2');
  bytes.writeUInt16LE(1, bytes.length - 18);
  await assert.rejects(unzip(bytes), /Multi-disk/);
});

test('bounds decompression by the declared ZIP member size', async () => {
  const valid = archive('book.fb2', {method: 8, packed: deflateRawSync(Buffer.from('123456789'))});
  assert.equal(Buffer.from((await unzip(valid)).get('book.fb2')).toString(), '123456789');
  const oversized = archive('book.fb2', {
    method: 8, packed: deflateRawSync(Buffer.from('123456789'.repeat(10000))), expandedSize: 9
  });
  await assert.rejects(unzip(oversized), /exceeds declared expanded size/);
});

test('rejects oversized ZIP input before reading it', async () => {
  const {unzip: readZip} = await import('../web/local-converter.js');
  let read = false;
  await assert.rejects(readZip({
    size: 512 * 1024 * 1024 + 1,
    arrayBuffer: async () => { read = true; return new ArrayBuffer(0); }
  }), /512 MiB/);
  assert.equal(read, false);
});
