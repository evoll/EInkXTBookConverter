/* Local EPUB ZIP inspection and conservative resource-path repair.
 * No uploads, third-party libraries, or server API are used.
 */
(() => {
  'use strict';
  const decoder = new TextDecoder('utf-8');
  const encoder = new TextEncoder();
  const crcTable = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    crcTable[n] = c >>> 0;
  }
  function crc32(bytes) {
    let c = 0xffffffff;
    for (const byte of bytes) c = crcTable[(c ^ byte) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }
  function u16(view, offset) { return view.getUint16(offset, true); }
  function u32(view, offset) { return view.getUint32(offset, true); }
  function put16(view, offset, value) { view.setUint16(offset, value, true); }
  function put32(view, offset, value) { view.setUint32(offset, value >>> 0, true); }
  function concat(parts) {
    const total = parts.reduce((sum, part) => sum + part.byteLength, 0);
    const out = new Uint8Array(total);
    let offset = 0;
    for (const part of parts) { out.set(part, offset); offset += part.byteLength; }
    return out;
  }
  async function inflateRaw(bytes) {
    if (typeof DecompressionStream !== 'function') throw new Error('Этот браузер не поддерживает локальную распаковку ZIP/Deflate. Откройте сайт в актуальном Chrome, Edge или Firefox.');
    let stream;
    try { stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')); }
    catch (error) { throw new Error('Браузер не поддерживает алгоритм Deflate-raw для EPUB: ' + error.message); }
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }
  async function readZip(source) {
    const bytes = source instanceof Uint8Array ? source : new Uint8Array(await source.arrayBuffer());
    if (bytes.length < 22) throw new Error('Файл слишком короткий и не похож на ZIP/EPUB.');
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const min = Math.max(0, bytes.length - 65557);
    let eocd = -1;
    for (let i = bytes.length - 22; i >= min; i--) {
      if (u32(view, i) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error('Не найден конец ZIP-архива (EOCD). Архив повреждён или использует неподдерживаемый формат.');
    const disk = u16(view, eocd + 4), centralDisk = u16(view, eocd + 6);
    const diskCount = u16(view, eocd + 8), count = u16(view, eocd + 10);
    const centralSize = u32(view, eocd + 12), centralOffset = u32(view, eocd + 16);
    if (disk || centralDisk || diskCount !== count) throw new Error('Многотомные ZIP-архивы не поддерживаются.');
    if (count === 0xffff || centralSize === 0xffffffff || centralOffset === 0xffffffff) throw new Error('ZIP64 EPUB пока не поддерживается локальным модулем.');
    if (centralOffset + centralSize > eocd) throw new Error('Таблица ZIP-архива выходит за допустимые границы.');
    const entries = new Map();
    let cursor = centralOffset, totalUncompressed = 0;
    for (let index = 0; index < count; index++) {
      if (cursor + 46 > bytes.length || u32(view, cursor) !== 0x02014b50) throw new Error('Повреждена центральная таблица ZIP.');
      const flags = u16(view, cursor + 8), method = u16(view, cursor + 10);
      const expectedCrc = u32(view, cursor + 16), compressedSize = u32(view, cursor + 20);
      const uncompressedSize = u32(view, cursor + 24), nameLength = u16(view, cursor + 28);
      const extraLength = u16(view, cursor + 30), commentLength = u16(view, cursor + 32);
      const localOffset = u32(view, cursor + 42);
      const name = decoder.decode(bytes.subarray(cursor + 46, cursor + 46 + nameLength));
      cursor += 46 + nameLength + extraLength + commentLength;
      if (flags & 1) throw new Error('EPUB содержит зашифрованные ZIP-записи: ' + name);
      if (method !== 0 && method !== 8) throw new Error('Неподдерживаемый метод ZIP (' + method + '): ' + name);
      if (uncompressedSize > 300 * 1024 * 1024) throw new Error('Слишком большой распакованный ресурс EPUB: ' + name);
      totalUncompressed += uncompressedSize;
      if (totalUncompressed > 700 * 1024 * 1024) throw new Error('Общий распакованный размер EPUB превышает локальный лимит 700 МБ.');
      if (localOffset + 30 > bytes.length || u32(view, localOffset) !== 0x04034b50) throw new Error('Повреждён локальный ZIP-заголовок: ' + name);
      const localNameLength = u16(view, localOffset + 26), localExtraLength = u16(view, localOffset + 28);
      const dataOffset = localOffset + 30 + localNameLength + localExtraLength;
      if (dataOffset + compressedSize > bytes.length) throw new Error('ZIP-ресурс выходит за границы файла: ' + name);
      const compressed = bytes.subarray(dataOffset, dataOffset + compressedSize);
      const data = method === 0 ? compressed.slice() : await inflateRaw(compressed);
      if (data.length !== uncompressedSize) throw new Error('Размер ZIP-ресурса не совпадает с заголовком: ' + name);
      if (crc32(data) !== expectedCrc) throw new Error('CRC32 не совпадает: ' + name);
      if (entries.has(name)) throw new Error('В ZIP повторяется имя ресурса: ' + name);
      entries.set(name, data);
    }
    const hasLocalHeader = u32(view, 0) === 0x04034b50;
    const firstLocalName = hasLocalHeader ? decoder.decode(bytes.subarray(30, 30 + u16(view, 26))) : '';
    const firstLocalMethod = hasLocalHeader ? u16(view, 8) : -1;
    const firstLocalExtraLength = hasLocalHeader ? u16(view, 28) : -1;
    return {entries, firstLocalName, firstLocalMethod, firstLocalExtraLength};
  }
  function writeZip(entries) {
    const ordered = [...entries.entries()].filter(([name]) => name !== 'mimetype');
    if (entries.has('mimetype')) ordered.unshift(['mimetype', entries.get('mimetype')]);
    const locals = [], centrals = [];
    let offset = 0;
    for (const [name, raw] of ordered) {
      const data = raw instanceof Uint8Array ? raw : encoder.encode(String(raw));
      const nameBytes = encoder.encode(name), crc = crc32(data);
      const local = new Uint8Array(30 + nameBytes.length + data.length), lv = new DataView(local.buffer);
      put32(lv,0,0x04034b50); put16(lv,4,20); put16(lv,6,0x0800); put16(lv,8,0);
      put16(lv,10,0); put16(lv,12,0x0021); put32(lv,14,crc); put32(lv,18,data.length); put32(lv,22,data.length);
      put16(lv,26,nameBytes.length); put16(lv,28,0); local.set(nameBytes,30); local.set(data,30+nameBytes.length);
      locals.push(local);
      const central = new Uint8Array(46 + nameBytes.length), cv = new DataView(central.buffer);
      put32(cv,0,0x02014b50); put16(cv,4,20); put16(cv,6,20); put16(cv,8,0x0800); put16(cv,10,0);
      put16(cv,12,0); put16(cv,14,0x0021); put32(cv,16,crc); put32(cv,20,data.length); put32(cv,24,data.length);
      put16(cv,28,nameBytes.length); put16(cv,30,0); put16(cv,32,0); put16(cv,34,0); put16(cv,36,0);
      put32(cv,38,name.endsWith('/')?0x10:0); put32(cv,42,offset); central.set(nameBytes,46); centrals.push(central);
      offset += local.length;
    }
    const centralOffset = offset, centralBytes = concat(centrals), eocd = new Uint8Array(22), ev = new DataView(eocd.buffer);
    put32(ev,0,0x06054b50); put16(ev,4,0); put16(ev,6,0); put16(ev,8,ordered.length); put16(ev,10,ordered.length);
    put32(ev,12,centralBytes.length); put32(ev,16,centralOffset); put16(ev,20,0);
    return new Blob([...locals, centralBytes, eocd], {type:'application/epub+zip'});
  }
  function normalizePath(path) {
    const parts = [];
    for (const part of path.replace(/\\/g,'/').split('/')) {
      if (!part || part === '.') continue;
      if (part === '..') { if (!parts.length) return null; parts.pop(); }
      else parts.push(part);
    }
    return parts.join('/');
  }
  function decodeRef(value) {
    const clean = value.trim().split('#')[0].split('?')[0];
    try { return decodeURIComponent(clean); } catch { return clean; }
  }
  function resolveRef(sourcePath, value) {
    const ref = decodeRef(value);
    if (!ref || /^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(ref)) return null;
    const base = ref.startsWith('/') ? '' : sourcePath.split('/').slice(0,-1).join('/');
    return normalizePath((base ? base+'/' : '') + ref.replace(/^\//,''));
  }
  function isExternal(value) {
    const v=value.trim();
    return !v || v.startsWith('#') || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(v);
  }
  function findRefs(text) {
    const refs=[];
    const attr=/(?:href|src|poster)\s*=\s*(["'])(.*?)\1/gi;
    let match;
    while((match=attr.exec(text)))refs.push({value:match[2],index:match.index});
    const css=/url\(\s*(["']?)(.*?)\1\s*\)/gi;
    while((match=css.exec(text)))refs.push({value:match[2],index:match.index});
    return refs;
  }
  function getOpfPath(entries) {
    const container=entries.get('META-INF/container.xml');
    if(!container) throw new Error('В EPUB отсутствует META-INF/container.xml.');
    const xml=decoder.decode(container);
    const match=xml.match(/<rootfile\b[^>]*\bfull-path\s*=\s*(['"])(.*?)\1/i);
    if(!match) throw new Error('В container.xml не найден путь к OPF package document.');
    const path=normalizePath(match[2]);
    if(!path || !entries.has(path)) throw new Error('OPF-файл из container.xml отсутствует в архиве: '+match[2]);
    return path;
  }
  function basename(path){return path.split('/').pop().toLowerCase();}
  function relativePath(fromPath,toPath) {
    const from=fromPath.split('/').slice(0,-1),to=toPath.split('/'),out=[];
    while(from.length&&to.length&&from[0]===to[0]){from.shift();to.shift();}
    for(let i=0;i<from.length;i++)out.push('..');
    out.push(...to);
    return out.map(part=>part==='..'?part:encodeURIComponent(part)).join('/')||'./';
  }
  function splitSuffix(value) {
    const hash=value.indexOf('#'), query=value.indexOf('?');
    let cut=value.length;
    if(hash>=0)cut=Math.min(cut,hash);if(query>=0)cut=Math.min(cut,query);
    return [value.slice(0,cut),value.slice(cut)];
  }
  function auditEntries(entries, firstLocalName, firstLocalMethod, firstLocalExtraLength) {
    if(!entries.has('mimetype'))throw new Error('В EPUB отсутствует обязательный файл mimetype.');
    const mime=decoder.decode(entries.get('mimetype'));
    if(mime!=='application/epub+zip')throw new Error('Некорректное содержимое mimetype: '+mime);
    const opfPath=getOpfPath(entries), missing=[], missingManifest=[];
    const packageErrors=[];
    if(firstLocalName!=='mimetype')packageErrors.push('OCF mimetype entry is not the first ZIP member.');
    if(firstLocalMethod!==0)packageErrors.push('OCF mimetype entry is not stored without compression.');
    if(firstLocalExtraLength!==0)packageErrors.push('OCF mimetype entry has an unexpected ZIP extra field.');
    let checked=0;
    const textExtensions=/\.(?:opf|xhtml|html?|xml|css|svg)$/i;
    for(const [path,data] of entries) {
      if(!textExtensions.test(path)||path.endsWith('/')||path==='META-INF/container.xml')continue;
      const text=decoder.decode(data);
      const refs=findRefs(text);
      const manifestHrefs=path===opfPath?[...text.matchAll(/<item\b[^>]*\bhref\s*=\s*(["'])(.*?)\1[^>]*>/gi)].map(match=>match[2]):[];
      for(const ref of refs) {
        if(isExternal(ref.value))continue;
        const target=resolveRef(path,ref.value);
        if(!target)continue;
        checked++;
        if(!entries.has(target)) {
          const item={source:path,target:ref.value,resolved:target};
          missing.push(item);
          if(path===opfPath && /<item\b/i.test(text.slice(Math.max(0,ref.index-30),ref.index+100)))missingManifest.push(path+': '+ref.value);
        }
      }
    }
    const uniqueRepairs=[],ambiguousRepairs=[],unmatched=[];
    const files=[...entries.keys()].filter(path=>!path.endsWith('/'));
    const seen=new Set();
    for(const item of missing) {
      const key=item.resolved;
      if(seen.has(key))continue;seen.add(key);
      const candidates=files.filter(path=>basename(path)===basename(item.resolved));
      if(candidates.length===1)uniqueRepairs.push({...item,replacement:candidates[0]});
      else if(candidates.length>1)ambiguousRepairs.push({...item,candidates});
      else unmatched.push(item);
    }
    return {opfPath,checked,missing,missing_manifest:missingManifest,unique_repairs:uniqueRepairs,ambiguous_repairs:ambiguousRepairs,unmatched,package_errors:packageErrors,repairable:uniqueRepairs.length>0||packageErrors.length>0,zip_crc_verified:true,mimetype_first:firstLocalName==='mimetype',mimetype_stored:firstLocalName==='mimetype'&&firstLocalMethod===0&&firstLocalExtraLength===0};
  }
  async function audit(source) {
    const zip=await readZip(source);
    return auditEntries(zip.entries,zip.firstLocalName,zip.firstLocalMethod,zip.firstLocalExtraLength);
  }
  function rewriteReferences(text,sourcePath,repairs) {
    const apply=value=>{
      if(isExternal(value))return value;
      const [pathPart,suffix]=splitSuffix(value),resolved=resolveRef(sourcePath,pathPart);
      const replacement=resolved&&repairs.get(resolved);
      return replacement?relativePath(sourcePath,replacement)+suffix:value;
    };
    return text.replace(/((?:href|src|poster)\s*=\s*)(["'])(.*?)\2/gi,(all,prefix,quote,value)=>prefix+quote+apply(value)+quote)
      .replace(/(url\(\s*(["']?))(.*?)(\2\s*\))/gi,(all,prefix,quote,value,suffix)=>prefix+apply(value)+suffix);
  }
  async function repair(source) {
    const zip=await readZip(source),report=auditEntries(zip.entries,zip.firstLocalName,zip.firstLocalMethod,zip.firstLocalExtraLength);
    if(!report.unique_repairs.length&&!report.package_errors.length)throw new Error('Нет однозначных исправлений: нечего безопасно менять.');
    const repairs=new Map(report.unique_repairs.map(item=>[item.resolved,item.replacement]));
    for(const [path,data] of zip.entries) {
      if(!/\.(?:opf|xhtml|html?|xml|css|svg)$/i.test(path))continue;
      const text=decoder.decode(data),updated=rewriteReferences(text,path,repairs);
      if(updated!==text)zip.entries.set(path,encoder.encode(updated));
    }
    const blob=writeZip(zip.entries),verified=await audit(blob);
    return {blob,report,verification:verified};
  }
  globalThis.EpubLocal=Object.freeze({audit,repair,readZip,writeZip});
})();
