(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.EinkxtZipSecurity = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const MAX_TOTAL_UNCOMPRESSED = 512 * 1024 * 1024;
  const MAX_ENTRY_UNCOMPRESSED = 128 * 1024 * 1024;
  const MAX_COMPRESSION_RATIO = 300;

  function validateMemberName(name) {
    if (typeof name !== 'string' || !name || name.includes('\0')) throw new Error('ZIP member has an empty or invalid name.');
    if (name.includes('\\')) throw new Error(`ZIP member uses a backslash path separator: ${name}`);
    if (name.startsWith('/') || /^[a-z]:/i.test(name) || name.startsWith('//')) throw new Error(`Absolute ZIP member path is not allowed: ${name}`);
    const directory = name.endsWith('/');
    const parts = name.split('/');
    if (directory) parts.pop();
    if (!parts.length || parts.some(part => !part || part === '.' || part === '..')) throw new Error(`Unsafe ZIP member path: ${name}`);
    if (parts[0].includes(':')) throw new Error(`Drive or alternate-stream path is not allowed: ${name}`);
    if (/[\u0000-\u001f\u007f]/.test(name)) throw new Error(`ZIP member contains control characters: ${name}`);
    return name;
  }

  function validateMemberSet(names) {
    const kinds = new Map();
    for (const name of names) {
      validateMemberName(name);
      const directory = name.endsWith('/'), canonical = directory ? name.slice(0, -1) : name;
      const kind = directory ? 'directory' : 'file';
      if (kinds.has(canonical) && kinds.get(canonical) !== kind) throw new Error(`ZIP file/directory name conflict: ${canonical}`);
      kinds.set(canonical, kind);
    }
    for (const [name, kind] of kinds) {
      if (kind !== 'file') continue;
      const parts = name.split('/');
      for (let i = 1; i < parts.length; i++) {
        const ancestor = parts.slice(0, i).join('/');
        if (kinds.get(ancestor) === 'file') throw new Error(`ZIP member is nested under a file path: ${name}`);
      }
    }
    return true;
  }

  function validateExtraFields(bytes, start, length, label) {
    const end = start + length;
    if (start < 0 || end > bytes.length) throw new Error(`ZIP extra fields exceed bounds: ${label}`);
    let pos = start;
    while (pos < end) {
      if (pos + 4 > end) throw new Error(`Malformed ZIP extra field header: ${label}`);
      const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const id = view.getUint16(pos, true), size = view.getUint16(pos + 2, true);
      pos += 4;
      if (pos + size > end) throw new Error(`Malformed ZIP extra field length: ${label}`);
      if (id === 0x0001) throw new Error(`ZIP64 extra field is not supported: ${label}`);
      if (id === 0x7075) throw new Error(`Unicode path extra fields are rejected to avoid name ambiguity: ${label}`);
      pos += size;
    }
    return true;
  }

  function validateEocd(view, eocd) {
    if (eocd < 0 || eocd + 22 > view.byteLength || view.getUint32(eocd, true) !== 0x06054b50) throw new Error('Invalid ZIP end record.');
    const disk = view.getUint16(eocd + 4, true), centralDisk = view.getUint16(eocd + 6, true);
    const diskCount = view.getUint16(eocd + 8, true), totalCount = view.getUint16(eocd + 10, true);
    const centralSize = view.getUint32(eocd + 12, true), centralOffset = view.getUint32(eocd + 16, true);
    const commentLength = view.getUint16(eocd + 20, true);
    if (disk !== 0 || centralDisk !== 0 || diskCount !== totalCount) throw new Error('Multi-disk ZIP archives are not supported.');
    if (eocd + 22 + commentLength !== view.byteLength) throw new Error('ZIP end record or comment length is inconsistent.');
    if (totalCount === 0xffff || centralSize === 0xffffffff || centralOffset === 0xffffffff) throw new Error('ZIP64 is not supported in this browser repair workflow.');
    if (centralOffset + centralSize !== eocd) throw new Error('ZIP central directory bounds are inconsistent.');
    return { count: totalCount, centralSize, centralOffset };
  }

  function validateLocalEntry(view, bytes, entry, name, centralOffset) {
    const lp = entry.localOffset;
    if (!Number.isInteger(lp) || lp < 0 || lp + 30 > bytes.byteLength || view.getUint32(lp, true) !== 0x04034b50) throw new Error(`Invalid local ZIP header: ${name}`);
    const localFlags = view.getUint16(lp + 6, true), localMethod = view.getUint16(lp + 8, true);
    const nameLength = view.getUint16(lp + 26, true), extraLength = view.getUint16(lp + 28, true);
    const nameStart = lp + 30, dataStart = nameStart + nameLength + extraLength, dataEnd = dataStart + entry.csize;
    if (dataStart > bytes.byteLength || dataEnd > bytes.byteLength || dataEnd > centralOffset) throw new Error(`ZIP member data is out of bounds: ${name}`);
    validateExtraFields(bytes, nameStart + nameLength, extraLength, name);
    const localNameBytes = bytes.subarray(nameStart, nameStart + nameLength);
    const localName = new TextDecoder('utf-8', { fatal: true }).decode(localNameBytes);
    if (localName !== name) throw new Error(`Local and central ZIP member names differ: ${name}`);
    if (localFlags !== entry.flags || localMethod !== entry.method) throw new Error(`Local and central ZIP metadata differ: ${name}`);
    if (!(entry.flags & 0x0008)) {
      const localCrc = view.getUint32(lp + 14, true), localCsize = view.getUint32(lp + 18, true), localUsize = view.getUint32(lp + 22, true);
      if (localCrc !== entry.crc || localCsize !== entry.csize || localUsize !== entry.usize) throw new Error(`Local and central ZIP sizes/checksum differ: ${name}`);
    }
    return { start: dataStart, end: dataEnd, headerStart: lp };
  }

  function validateEntryRanges(ranges) {
    const sorted = [...ranges].sort((a, b) => a.headerStart - b.headerStart);
    for (let i = 1; i < sorted.length; i++) {
      if (sorted[i].headerStart < sorted[i - 1].recordEnd) throw new Error('ZIP entries overlap or share data ranges.');
    }
    return true;
  }

  function validateSizes(entry, name) {
    const hostSystem = (entry.versionMadeBy >>> 8) & 0xff;
    const unixType = (entry.externalAttr >>> 16) & 0xf000;
    if (hostSystem === 3 && unixType === 0xa000) throw new Error(`Symbolic links are not allowed in EPUB packages: ${name}`);
    if (hostSystem === 3 && unixType && unixType !== 0x8000 && unixType !== 0x4000) throw new Error(`Unsupported Unix special-file type in ZIP: ${name}`);
    if (entry.usize > MAX_ENTRY_UNCOMPRESSED) throw new Error(`ZIP member exceeds the 128 MiB per-file limit: ${name}`);
    if (entry.usize > 0 && entry.csize === 0) throw new Error(`ZIP member has an invalid zero compressed size: ${name}`);
    if (entry.csize > 0 && entry.usize / entry.csize > MAX_COMPRESSION_RATIO) throw new Error(`ZIP member exceeds the ${MAX_COMPRESSION_RATIO}:1 compression-ratio limit: ${name}`);
    if (entry.method !== 0 && entry.method !== 8) throw new Error(`Unsupported ZIP compression method ${entry.method}: ${name}`);
    const allowedFlags = 0x0008 | 0x0800 | (entry.method === 8 ? 0x0006 : 0);
    if (entry.flags & ~allowedFlags) throw new Error(`Unsupported or unsafe ZIP general-purpose flags: ${name}`);
    if (entry.method === 0 && entry.csize !== entry.usize) throw new Error(`Stored ZIP member has mismatched sizes: ${name}`);
  }

  return { MAX_TOTAL_UNCOMPRESSED, MAX_ENTRY_UNCOMPRESSED, MAX_COMPRESSION_RATIO, validateMemberName, validateMemberSet, validateExtraFields, validateEocd, validateLocalEntry, validateEntryRanges, validateSizes };
});
