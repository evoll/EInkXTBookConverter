const input = document.querySelector('#files');
const dropzone = document.querySelector('#dropzone');
const list = document.querySelector('#filelist');
const languageSelect = document.querySelector('#language');
const auditButton = document.querySelector('#audit-epub');
const auditReport = document.querySelector('#audit-report');
const repairButton = document.querySelector('#repair-epub');
const convertButton = document.querySelector('#convert-books');
const convertReport = document.querySelector('#convert-report');
const outputFormat = document.querySelector('#output-format');
const settingsIds = ['profile','max-side','jpeg-quality','split-kb','cleanup','optimize','gray','split','paragraphs'];
const defaults = {profile:'generic','max-side':'1200','jpeg-quality':'84','split-kb':'30',cleanup:true,optimize:false,gray:false,split:false,paragraphs:'auto'};
const translations = {
  en: {languageLabel:'Language',system:'System default',eyebrow:'EBOOK TOOLKIT',headline:'Convert. Clean.<br><em>Read beautifully.</em>',intro:'Convert ebook formats and prepare clean, well-structured books for your reader.',drop:'Drop your books here',browse:'or click to browse files',noticeTitle:'Local EPUB tools · Server conversion',notice:'EPUB resource audit and repair run locally in your browser. Book conversion uploads files to this server, uses temporary storage and removes the working files after the response. Use a trusted HTTPS server for private books.',footer:'Local-first · Open source',settingsTitle:'Conversion settings',profile:'Device profile',maxSide:'Maximum image side (px)',quality:'JPEG quality',split:'Chapter split target (KB)',cleanup:'Clean/normalize markup',optimize:'Optimize images',gray:'Convert raster images to grayscale',splitEnabled:'Split long chapters',paragraphs:'Paragraph detection',reset:'Reset settings',saved:'Settings saved locally',selected:n=>`${n} file(s) selected`,outputFormat:'Output format',convertButton:'Convert and download',convertHelp:'Conversion uploads books to the configured server, uses temporary storage and removes files after the response. EPUB audit and repair stay local.',convertRunning:'Converting selected books…',convertNoFiles:'Select one or more books first.',convertDone:'Conversion finished',convertFailed:'Conversion failed',auditButton:'Audit selected EPUBs',repairButton:'Apply unique repairs and download copy',auditHelp:'Runs a local resource audit. Repairs are available for one EPUB when filename matches are unique.',auditRunning:'Auditing EPUB files…',auditNoFiles:'Select one or more EPUB files first.',auditDone:'EPUB resource audit completed',auditUnsupported:'This browser does not support raw DEFLATE ZIP extraction.',auditFailed:'Audit failed',verifyTitle:'Post-repair verification',verifyPassed:'Verification passed: package structure and ZIP checksums are valid; resource audit completed.',verifyIssues:'Verification completed with remaining issues',verifyFailure:'Verification failed'},
  ru: {languageLabel:'Язык',system:'По языку системы',eyebrow:'ИНСТРУМЕНТ ДЛЯ ЭЛЕКТРОННЫХ КНИГ',headline:'Конвертируйте. Исправляйте.<br><em>Читайте с удовольствием.</em>',intro:'Конвертация электронных книг и подготовка чистой, корректно структурированной книги для вашего устройства.',drop:'Перетащите книги сюда',browse:'или нажмите, чтобы выбрать файлы',noticeTitle:'Локальные инструменты EPUB · Конвертация на сервере',notice:'Проверка и исправление EPUB выполняются локально в браузере. Для конвертации книги загружаются на этот сервер, обрабатываются во временном хранилище и удаляются после ответа. Для личных книг используйте доверенный сервер с HTTPS.',footer:'Локальная обработка · Открытый код',settingsTitle:'Настройки конвертации',profile:'Профиль устройства',maxSide:'Максимальная сторона изображения (px)',quality:'Качество JPEG',split:'Размер части главы (КБ)',cleanup:'Очистка и нормализация разметки',optimize:'Оптимизировать изображения',gray:'Перевести растровые изображения в оттенки серого',splitEnabled:'Разделять длинные главы',paragraphs:'Определение абзацев',reset:'Сбросить настройки',saved:'Настройки сохранены локально',selected:n=>`Выбрано файлов: ${n}`,outputFormat:'Формат результата',convertButton:'Конвертировать и скачать',convertHelp:'Книги загружаются на настроенный сервер, обрабатываются во временном хранилище и удаляются после ответа. Проверка и исправление EPUB выполняются локально.',convertRunning:'Конвертация выбранных книг…',convertNoFiles:'Сначала выберите одну или несколько книг.',convertDone:'Конвертация завершена',convertFailed:'Ошибка конвертации',auditButton:'Проверить выбранные EPUB',repairButton:'Применить уникальные исправления и скачать копию',auditHelp:'Локальная проверка ресурсов. Исправление доступно для одного EPUB при уникальных совпадениях.',auditRunning:'Проверка EPUB…',auditNoFiles:'Сначала выберите один или несколько EPUB-файлов.',auditDone:'Проверка ресурсов EPUB завершена',auditUnsupported:'Этот браузер не поддерживает распаковку ZIP методом raw DEFLATE.',auditFailed:'Ошибка проверки',verifyTitle:'Проверка после исправления',verifyPassed:'Проверка пройдена: структура пакета и контрольные суммы ZIP корректны; аудит ресурсов выполнен.',verifyIssues:'Проверка завершена, но остались проблемы',verifyFailure:'Проверка не пройдена'}
};
function resolvedLanguage() {
  if (languageSelect.value === 'ru' || languageSelect.value === 'en') return languageSelect.value;
  return (navigator.languages?.[0] || navigator.language || 'en').toLowerCase().startsWith('ru') ? 'ru' : 'en';
}
function applyLanguage() {
  const lang = resolvedLanguage(), t = translations[lang];
  document.documentElement.lang = lang;
  document.querySelector('#language-label').textContent = t.languageLabel;
  languageSelect.options[0].textContent = t.system;
  document.querySelectorAll('[data-i18n]').forEach(el => { el.innerHTML = t[el.dataset.i18n]; });
  if (input.files.length) showFiles(input.files);
}
languageSelect.value = localStorage.getItem('einkxt-language') || 'system';
languageSelect.addEventListener('change', () => {
  localStorage.setItem('einkxt-language', languageSelect.value);
  applyLanguage();
});
function loadSettings() {
  let saved = {}; try { saved = JSON.parse(localStorage.getItem('einkxt-conversion-settings') || '{}'); } catch {}
  settingsIds.forEach(id => { const el=document.getElementById(id); const value=saved[id] ?? defaults[id]; if(el.type==='checkbox') el.checked=Boolean(value); else el.value=value; });
}
function saveSettings() {
  const values={}; settingsIds.forEach(id=>{const el=document.getElementById(id); values[id]=el.type==='checkbox'?el.checked:el.value;});
  localStorage.setItem('einkxt-conversion-settings',JSON.stringify(values));
  document.querySelector('#settings-saved').textContent=translations[resolvedLanguage()].saved;
}
settingsIds.forEach(id=>document.getElementById(id).addEventListener('change',saveSettings));
document.querySelector('#profile').addEventListener('change',()=>{const sizes={generic:1200,x4_classic:800,x4_pro:800,crosspoint:800};if(sizes[document.querySelector('#profile').value])document.querySelector('#max-side').value=sizes[document.querySelector('#profile').value];saveSettings();});
document.querySelector('#reset-settings').addEventListener('click',()=>{localStorage.removeItem('einkxt-conversion-settings');loadSettings();saveSettings();});
function showFiles(files) {
  list.replaceChildren();
  [...files].forEach(file => {
    const row = document.createElement('div'); row.className = 'file-item';
    const name = document.createElement('span'); name.textContent = file.name;
    const size = document.createElement('small'); size.textContent = `${(file.size / 1024 / 1024).toFixed(2)} MB`;
    row.append(name, size); list.append(row);
  });
  list.setAttribute('aria-label', translations[resolvedLanguage()].selected(files.length));
  convertButton.disabled = files.length === 0;
}
dropzone.addEventListener('click', () => input.click());
dropzone.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); input.click(); } });
input.addEventListener('change', () => showFiles(input.files));
for (const eventName of ['dragenter', 'dragover']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.add('drag'); });
for (const eventName of ['dragleave', 'drop']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.remove('drag'); });
dropzone.addEventListener('drop', event => { input.files = event.dataTransfer.files; showFiles(input.files); });

// Minimal ZIP reader for local EPUB audits. Supports stored and DEFLATE entries;
// ZIP64 and encrypted entries are rejected explicitly rather than guessed.
function findEocd(view) {
  const lower = Math.max(0, view.byteLength - 65557);
  for (let p = view.byteLength - 22; p >= lower; p--) {
    if (view.getUint32(p, true) !== 0x06054b50 || p + 22 > view.byteLength) continue;
    if (p + 22 + view.getUint16(p + 20, true) === view.byteLength) return p;
  }
  throw new Error('ZIP end-of-central-directory record was not found or has an invalid comment length.');
}
async function readZip(file) {
  const buffer = await file.arrayBuffer(), view = new DataView(buffer), bytes = new Uint8Array(buffer);
  const eocd = findEocd(view), meta = EinkxtZipSecurity.validateEocd(view, eocd);
  const count = meta.count, centralOffset = meta.centralOffset, centralEnd = centralOffset + meta.centralSize;
  const decoder = new TextDecoder('utf-8', { fatal: true });
  const entries = new Map(), normalizedNames = new Set(), ranges = [];
  let pos = centralOffset, totalUncompressed = 0;
  for (let i = 0; i < count; i++) {
    if (pos + 46 > centralEnd || view.getUint32(pos, true) !== 0x02014b50) throw new Error('Invalid ZIP central directory.');
    const versionMadeBy = view.getUint16(pos + 4, true), versionNeeded = view.getUint16(pos + 6, true);
    const flags = view.getUint16(pos + 8, true), method = view.getUint16(pos + 10, true), modTime = view.getUint16(pos + 12, true), modDate = view.getUint16(pos + 14, true), crc = view.getUint32(pos + 16, true);
    const csize = view.getUint32(pos + 20, true), usize = view.getUint32(pos + 24, true);
    const diskStart = view.getUint16(pos + 34, true), internalAttr = view.getUint16(pos + 36, true), externalAttr = view.getUint32(pos + 38, true);
    const nameLen = view.getUint16(pos + 28, true), extraLen = view.getUint16(pos + 30, true), commentLen = view.getUint16(pos + 32, true), localOffset = view.getUint32(pos + 42, true);
    const next = pos + 46 + nameLen + extraLen + commentLen;
    if (next > centralEnd) throw new Error('ZIP central directory entry exceeds its declared bounds.');
    if (csize === 0xffffffff || usize === 0xffffffff || localOffset === 0xffffffff) throw new Error('ZIP64 entry is not supported.');
    let name;
    try { name = decoder.decode(bytes.slice(pos + 46, pos + 46 + nameLen)); }
    catch { throw new Error('ZIP member name is not valid UTF-8.'); }
    EinkxtZipSecurity.validateMemberName(name);
    EinkxtZipSecurity.validateExtraFields(bytes, pos + 46 + nameLen, extraLen, name);
    if (!(flags & 0x0800) && /[^\x00-\x7f]/.test(name)) throw new Error(`Non-ASCII ZIP member name lacks the UTF-8 flag: ${name}`);
    const normalized = name.normalize('NFC');
    if (normalizedNames.has(normalized)) throw new Error(`Duplicate or normalization-colliding ZIP member name: ${name}`);
    normalizedNames.add(normalized);
    if (diskStart !== 0) throw new Error('Multi-disk ZIP entry is not supported.');
    const entry = { versionMadeBy, versionNeeded, flags, method, modTime, modDate, csize, usize, crc, localOffset, internalAttr, externalAttr };
    EinkxtZipSecurity.validateSizes(entry, name);
    totalUncompressed += usize;
    if (totalUncompressed > EinkxtZipSecurity.MAX_TOTAL_UNCOMPRESSED) throw new Error('EPUB uncompressed size exceeds the 512 MiB browser processing limit.');
    const range = EinkxtZipSecurity.validateLocalEntry(view, bytes, entry, name, centralOffset);
    ranges.push(range);
    entries.set(name, entry);
    pos = next;
  }
  if (pos !== centralEnd) throw new Error('ZIP central directory size does not match its entries.');
  EinkxtZipSecurity.validateMemberSet([...entries.keys()]);
  EinkxtZipSecurity.validateEntryRanges(ranges);
  async function extract(name) {
    const entry = entries.get(name);
    if (!entry) throw new Error(`Missing ZIP member: ${name}`);
    const lp = entry.localOffset, nameLen = view.getUint16(lp + 26, true), extraLen = view.getUint16(lp + 28, true), start = lp + 30 + nameLen + extraLen;
    let raw = bytes.slice(start, start + entry.csize);
    if (entry.method === 8) {
      if (typeof DecompressionStream === 'undefined') throw new Error(translations[resolvedLanguage()].auditUnsupported);
      try { raw = new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()); }
      catch { throw new Error(translations[resolvedLanguage()].auditUnsupported); }
    }
    if (raw.byteLength !== entry.usize) throw new Error(`Size mismatch while extracting ${name}`);
    if (crc32(raw) !== entry.crc) throw new Error(`CRC-32 checksum mismatch: ${name}`);
    return raw;
  }
  return { entries, extract, totalUncompressed };
}
function localName(node) { return node.localName || node.nodeName.split(':').pop(); }
function parseXml(bytes, label) {
  const doc=new DOMParser().parseFromString(new TextDecoder('utf-8').decode(bytes),'application/xml');
  if(doc.querySelector('parsererror')) throw new Error(`XML parse error in ${label}`);
  return doc;
}
function safeDecode(value) { try{return decodeURIComponent(value);}catch{return value;} }
function packagePath(baseFile, href) {
  const clean=safeDecode(String(href).split('#')[0].split('?')[0]);
  if(!clean) return null;
  const parts=(clean.startsWith('/')?clean.slice(1):(baseFile?baseFile.slice(0,baseFile.lastIndexOf('/')+1):'')+clean).split('/');
  const out=[];
  for(const part of parts){if(!part||part==='.')continue;if(part==='..'){if(!out.length)return null;out.pop();}else out.push(part);}
  return out.join('/');
}
function isExternal(href) { return /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href.trim()); }
function cssReferences(text) {
  const refs=[]; const re=/url\(\s*(['"]?)(.*?)\1\s*\)|@import\s+(['"])(.*?)\3/gi; let m;
  while((m=re.exec(text))) refs.push((m[2]??m[4]??'').trim());
  return [...new Set(refs)];
}
async function auditEpub(file) {
  const zip=await readZip(file), names=new Set(zip.entries.keys());
  const container=parseXml(await zip.extract('META-INF/container.xml'),'container.xml');
  const rootfile=[...container.getElementsByTagName('*')].find(e=>localName(e)==='rootfile');
  if(!rootfile?.getAttribute('full-path')) throw new Error('container.xml has no OPF rootfile path.');
  const opfPath=packagePath('',rootfile.getAttribute('full-path'));
  const opf=parseXml(await zip.extract(opfPath),opfPath), opfDir=opfPath.includes('/')?opfPath.slice(0,opfPath.lastIndexOf('/')+1):'';
  const manifest=new Map(), missingManifest=[];
  for(const item of [...opf.getElementsByTagName('*')].filter(e=>localName(e)==='item')) {
    const id=item.getAttribute('id'), href=item.getAttribute('href'), media=item.getAttribute('media-type');
    if(!id||!href) continue;
    const path=packagePath(opfDir,href); manifest.set(id,{href,path,media,properties:item.getAttribute('properties')||''});
    if(path&&!names.has(path)) missingManifest.push(`${href} (manifest item ${id})`);
  }
  const spine=[...opf.getElementsByTagName('*')].filter(e=>localName(e)==='itemref'), spinePaths=[];
  for(const ref of spine){const item=manifest.get(ref.getAttribute('idref'));if(item&&item.path)spinePaths.push(item.path);}
  const available=new Set([...manifest.values()].filter(x=>x.path&&names.has(x.path)).map(x=>x.path));
  spinePaths.forEach(p=>available.add(p));
  const missing=[], cssIssues=[], contentIssues=[], missingRecords=[]; let checked=0, cssChecked=0, contentChecked=0;
  const addRef=(source, target, category)=>{
    const value=target.trim(); if(!value||value.startsWith('#')||isExternal(value)) return;
    const resolved=packagePath(source,value); if(!resolved)return;
    checked++; if(category==='css')cssChecked++;else contentChecked++;
    if(!available.has(resolved)){const issue=`${source} -> ${value} (resolved: ${resolved})`;missing.push(issue);(category==='css'?cssIssues:contentIssues).push(issue);missingRecords.push({source,target:value,resolved,category});}
  };
  for(const path of spinePaths){
    if(!names.has(path)) continue;
    const doc=parseXml(await zip.extract(path),path);
    for(const element of [...doc.getElementsByTagName('*')]){
      for(const attr of ['src','poster','data','href']) if(element.hasAttribute(attr)) addRef(path,element.getAttribute(attr),'content');
      if(element.hasAttribute('style')) cssReferences(element.getAttribute('style')).forEach(ref=>addRef(path,ref,'content'));
    }
  }
  for(const item of manifest.values()) if(item.media==='text/css'&&item.path&&names.has(item.path)){
    const text=new TextDecoder('utf-8').decode(await zip.extract(item.path));
    cssReferences(text).forEach(ref=>addRef(item.path,ref,'css'));
  }
  const byBase=new Map();
  for(const path of available){const base=path.split('/').pop().toLowerCase();if(!byBase.has(base))byBase.set(base,[]);byBase.get(base).push(path);}
  const suggestions=[];
  for(const item of missingRecords){const candidates=byBase.get(item.resolved.split('/').pop().toLowerCase())||[];suggestions.push({...item,candidates});}
  const uniqueSuggestions=new Map();for(const item of suggestions)uniqueSuggestions.set(`${item.source}\u0000${item.target}`,item);
  const navigationIssues=await window.EinkxtNavigationAudit.audit({opf:new TextDecoder('utf-8').decode(await zip.extract(opfPath)),opfPath,paths:names,readText:async path=>new TextDecoder('utf-8').decode(await zip.extract(path))});
  return {zip,checked,cssChecked,contentChecked,missing:[...new Set(missing)],cssIssues:[...new Set(cssIssues)],contentIssues:[...new Set(contentIssues)],missingManifest:[...new Set(missingManifest)],suggestions:[...uniqueSuggestions.values()],navigationIssues};
}
function formatAudit(fileName, report) {
  const ru=resolvedLanguage()==='ru'; const lines=[`${fileName}`,`${ru?'Проверено ссылок':'References checked'}: ${report.checked}`,`${ru?'Ссылок содержимого':'Content references'}: ${report.contentChecked}`,`${ru?'CSS-ссылок':'CSS references'}: ${report.cssChecked}`,`${ru?'Отсутствует':'Missing references'}: ${report.missing.length}`,`${ru?'Отсутствуют в manifest':'Missing manifest resources'}: ${report.missingManifest.length}`,`${ru?'Проблемы навигации':'Navigation issues'}: ${(report.navigationIssues||[]).length}`,''];
  const section=(title,values)=>{lines.push(`--- ${title} ---`);lines.push(...(values.length?values:['None']));lines.push('');};
  section(ru?'Битые ссылки':'Missing references',report.missing);
  section(ru?'Отсутствующие ресурсы manifest':'Missing manifest resources',report.missingManifest);
  section(ru?'Ошибки навигации':'Navigation issues', (report.navigationIssues||[]).map(i=>`${i.message} (${i.source}${i.href?' -> '+i.href:''})`));
  section(ru?'Предложения исправления (без применения)':'Repair suggestions (not applied)',report.suggestions.map(s=>`${s.target} -> ${s.candidates.length===1?s.candidates[0]:s.candidates.length?s.candidates.join(' | '):(ru?'кандидатов нет':'no candidates')} ${s.candidates.length===1?'[unique filename]':s.candidates.length?'[ambiguous]':'[no match]'}`));
  lines.push(ru?'Проверка только читает файл. Автоматические изменения не выполняются.':'Audit is read-only. No automatic changes are made.');
  return lines.join('\n');
}
function escapeRegExp(value){return value.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');}
function relativePackagePath(source,candidate,originalTarget){
  const base=source.includes('/')?source.slice(0,source.lastIndexOf('/')+1):'';
  const from=base.split('/').filter(Boolean),to=candidate.split('/').filter(Boolean);let common=0;
  while(common<from.length&&common<to.length&&from[common]===to[common])common++;
  const relParts=[...Array(from.length-common).fill('..'),...to.slice(common)];
  const target=String(originalTarget||''),hashIndex=target.indexOf('#'),queryIndex=target.indexOf('?');
  const suffixIndex=[hashIndex,queryIndex].filter(x=>x>=0).reduce((a,b)=>Math.min(a,b),target.length);
  return (relParts.join('/')||candidate)+target.slice(suffixIndex);
}
function replaceCssReference(css,target,replacement){
  const escaped=escapeRegExp(target);let count=0;
  const urlRe=new RegExp(`(url\\(\\s*['\\"]?)${escaped}(['\\"]?\\s*\\))`,'gi');
  css=css.replace(urlRe,(_,a,b)=>{count++;return a+replacement+b;});
  const importRe=new RegExp(`(@import\\s*['\\"]?)${escaped}(['\\"]?\\s*;)`,'gi');
  css=css.replace(importRe,(_,a,b)=>{count++;return a+replacement+b;});
  return {text:css,count};
}
function applyBrowserRepairs(audit){
  const unique=audit.suggestions.filter(s=>s.candidates.length===1), grouped=new Map();
  for(const s of unique){if(!grouped.has(s.source))grouped.set(s.source,[]);grouped.get(s.source).push(s);}
  const changed=new Map(),records=[];let applied=0;
  for(const [source,suggestions] of grouped){
    const entry=audit.zip.entries.get(source);if(!entry)throw new Error(`Repair source missing: ${source}`);
    // CSS files are edited as text; XHTML is parsed so only resource attributes change.
    const isCss=source.toLowerCase().endsWith('.css');
    if(isCss){
      let text=new TextDecoder('utf-8').decode(audit.zip.rawExtract?audit.zip.rawExtract(source):new Uint8Array());
      for(const s of suggestions){const replacement=relativePackagePath(source,s.candidates[0],s.target);const result=replaceCssReference(text,s.target,replacement);text=result.text;applied+=result.count;if(result.count)records.push({source,target:s.target,replacement,candidate:s.candidates[0],count:result.count});}
      changed.set(source,new TextEncoder().encode(text));
    }else{
      const doc=parseXml(audit.zip.cachedBytes.get(source),source);const elements=[...doc.getElementsByTagName('*')];
      for(const s of suggestions){const replacement=relativePackagePath(source,s.candidates[0],s.target);let count=0;
        for(const element of elements){for(const attr of ['src','poster','data','href'])if(element.hasAttribute(attr)&&element.getAttribute(attr)===s.target){element.setAttribute(attr,replacement);count++;}
          if(element.hasAttribute('style')){const result=replaceCssReference(element.getAttribute('style'),s.target,replacement);if(result.count){element.setAttribute('style',result.text);count+=result.count;}}
        }applied+=count;if(count)records.push({source,target:s.target,replacement,candidate:s.candidates[0],count});
      }
      changed.set(source,new TextEncoder().encode(new XMLSerializer().serializeToString(doc)));
    }
  }
  return {changed,applied,records};
}
// ZIP writer: rebuilds a valid, uncompressed EPUB archive and puts mimetype first.
const crcTable=(()=>{const table=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);table[n]=c>>>0;}return table;})();
function crc32(bytes){let crc=0xffffffff;for(const b of bytes)crc=crcTable[(crc^b)&0xff]^(crc>>>8);return (crc^0xffffffff)>>>0;}
function write16(view,offset,value){view.setUint16(offset,value,true);}function write32(view,offset,value){view.setUint32(offset,value>>>0,true);}
async function rebuildEpub(audit,changed){
  if(!audit.zip.entries.has('mimetype'))throw new Error('EPUB package has no mimetype member.');
  const mimeBytes=await audit.zip.extract('mimetype');if(new TextDecoder().decode(mimeBytes)!=='application/epub+zip')throw new Error('Invalid EPUB mimetype member; repaired output was not generated.');
  const names=[...audit.zip.entries.keys()].filter(n=>n!=='mimetype');if(audit.zip.entries.has('mimetype'))names.unshift('mimetype');
  if(names.length>65535)throw new Error('EPUB has too many ZIP members for classic ZIP output; ZIP64 is not implemented.');
  const localParts=[],centralParts=[];let offset=0;
  for(const name of names){let bytes=changed.get(name);if(!bytes)bytes=await audit.zip.extract(name);const original=audit.zip.entries.get(name),nameBytes=new TextEncoder().encode(name),crc=crc32(bytes);if(nameBytes.length>65535)throw new Error(`ZIP member name is too long: ${name}`);const local=new Uint8Array(30+nameBytes.length),lv=new DataView(local.buffer);
    write32(lv,0,0x04034b50);write16(lv,4,20);write16(lv,6,0x0800);write16(lv,8,0);write16(lv,10,original?.modTime||0);write16(lv,12,original?.modDate||0);write32(lv,14,crc);write32(lv,18,bytes.length);write32(lv,22,bytes.length);write16(lv,26,nameBytes.length);write16(lv,28,0);local.set(nameBytes,30);localParts.push(local,bytes);
    const central=new Uint8Array(46+nameBytes.length),cv=new DataView(central.buffer);write32(cv,0,0x02014b50);write16(cv,4,original?.versionMadeBy||20);write16(cv,6,20);write16(cv,8,0x0800);write16(cv,10,0);write16(cv,12,original?.modTime||0);write16(cv,14,original?.modDate||0);write32(cv,16,crc);write32(cv,20,bytes.length);write32(cv,24,bytes.length);write16(cv,28,nameBytes.length);write16(cv,30,0);write16(cv,32,0);write16(cv,34,0);write16(cv,36,original?.internalAttr||0);write32(cv,38,original?.externalAttr||0);write32(cv,42,offset);central.set(nameBytes,46);centralParts.push(central);offset+=local.length+bytes.length;
    if(offset>0xffffffff)throw new Error('EPUB exceeds classic ZIP 4 GiB limit; ZIP64 output is not implemented.');
  }
  const centralSize=centralParts.reduce((sum,p)=>sum+p.length,0);if(centralSize>0xffffffff)throw new Error('EPUB central directory exceeds classic ZIP limits; ZIP64 output is not implemented.');const eocd=new Uint8Array(22),ev=new DataView(eocd.buffer);write32(ev,0,0x06054b50);write16(ev,4,0);write16(ev,6,0);write16(ev,8,names.length);write16(ev,10,names.length);write32(ev,12,centralSize);write32(ev,16,offset);write16(ev,20,0);
  return new Blob([...localParts,...centralParts,eocd],{type:'application/epub+zip'});
}
auditButton.addEventListener('click', async()=>{
  const t=translations[resolvedLanguage()], selected=[...input.files].filter(f=>/\.(?:epub|kepub|epub2|epub3)$/i.test(f.name));
  if(!selected.length){auditReport.hidden=false;auditReport.textContent=t.auditNoFiles;return;}
  auditButton.disabled=true;repairButton.disabled=true;auditReport.hidden=false;auditReport.textContent=t.auditRunning;
  const output=[];let firstAudit=null;
  for(const file of selected){try{const report=await auditEpub(file);if(selected.length===1)firstAudit={file,report};output.push(formatAudit(file.name,report));}catch(error){output.push(`${file.name}\n${t.auditFailed}: ${error.message}`);}}
  auditReport.textContent=output.join('\n\n'+'='.repeat(64)+'\n\n');auditButton.disabled=false;
  window.lastBrowserAudit=firstAudit;
  repairButton.disabled=!(firstAudit&&firstAudit.report.suggestions.some(s=>s.candidates.length===1));
});
repairButton.addEventListener('click',async()=>{
  const t=translations[resolvedLanguage()],state=window.lastBrowserAudit;if(!state)return;
  const unique=state.report.suggestions.filter(s=>s.candidates.length===1);
  if(!unique.length)return;
  const confirmText=resolvedLanguage()==='ru'?`Найдено уникальных предложений: ${unique.length}. Будет создан исправленный EPUB, исходный файл останется без изменений. Продолжить?`:`${unique.length} unique filename repair(s) will be applied to a new EPUB. The source file will remain unchanged. Continue?`;
  if(!window.confirm(confirmText))return;
  repairButton.disabled=true;const original=repairButton.textContent;repairButton.textContent=resolvedLanguage()==='ru'?'Подготовка исправленной копии…':'Building repaired copy…';
  try{
    const audit=state.report;
    // Cache extracted members once; repair application uses parsed source documents.
    audit.zip.cachedBytes=new Map();for(const name of audit.zip.entries.keys())audit.zip.cachedBytes.set(name,await audit.zip.extract(name));
    audit.zip.rawExtract=async name=>audit.zip.cachedBytes.get(name);
    const result=applyBrowserRepairs(audit);
    if(!result.applied)throw new Error(resolvedLanguage()==='ru'?'Не удалось применить исправления к исходным ссылкам.':'No matching source references could be changed.');
    const blob=await rebuildEpub(audit,result.changed);
    const verificationFile=new File([blob],state.file.name.replace(/\.(?:kepub\.epub|epub|epub2|epub3)$/i,'')+'_repaired.epub',{type:'application/epub+zip'});
    const verified=await auditEpub(verificationFile);
    // Force extraction of every member to validate ZIP CRC-32 and uncompressed sizes.
    for(const member of verified.zip.entries.keys()) await verified.zip.extract(member);
    const mimetypeEntry=verified.zip.entries.get('mimetype');
    const outputBytes=await blob.arrayBuffer(),outputView=new DataView(outputBytes);
    if(outputView.getUint32(0,true)!==0x04034b50) throw new Error('Invalid first ZIP local header.');
    const firstNameLength=outputView.getUint16(26,true);
    const firstLocalName=new TextDecoder('utf-8').decode(new Uint8Array(outputBytes,30,firstNameLength));
    if(firstLocalName!=='mimetype'||mimetypeEntry?.method!==0||verified.zip.entries.keys().next().value!=='mimetype') throw new Error('EPUB mimetype must be the first ZIP member and stored without compression.');
    if(new TextDecoder('utf-8').decode(await verified.zip.extract('mimetype'))!=='application/epub+zip') throw new Error('Invalid EPUB mimetype content.');
    const url=URL.createObjectURL(blob),anchor=document.createElement('a');
    anchor.href=url;anchor.download=verificationFile.name;document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
    const verifyText=verified.missing.length||verified.missingManifest.length?t.verifyIssues:t.verifyPassed;
    const comparison=window.EinkxtRepairReport.compare(audit,verified);
    auditReport.textContent+=`\n\n${t.verifyTitle}: ${verifyText}\n${window.EinkxtRepairReport.format(comparison,result.records,result.applied,resolvedLanguage())}\n${resolvedLanguage()==='ru'?'Проверенная копия':'Verified copy'}: ${anchor.download}`;
  }catch(error){auditReport.textContent+=`\n\n${t.auditFailed}: ${error.message}`;}
  finally{repairButton.textContent=original;repairButton.disabled=false;}
});
async function loadServerFormats() {
  if (location.origin === 'null' || location.protocol === 'file:') return;
  try {
    const response = await fetch('/api/formats');
    if (!response.ok) return;
    const payload = await response.json();
    const available = new Set((payload.formats || []).map(item => item.id));
    [...outputFormat.options].forEach(option => { option.disabled = !available.has(option.value); });
    if (outputFormat.selectedOptions[0]?.disabled) {
      const firstAvailable = [...outputFormat.options].find(option => !option.disabled);
      if (firstAvailable) outputFormat.value = firstAvailable.value;
    }
  } catch {
    // Static-only hosting can still use the local EPUB audit/repair features.
  }
}

function conversionOptions() {
  return {
    cleanup: document.querySelector('#cleanup').checked,
    optimize_images: document.querySelector('#optimize').checked,
    image_profile: document.querySelector('#profile').value,
    image_max_side: Number(document.querySelector('#max-side').value),
    jpeg_quality: Number(document.querySelector('#jpeg-quality').value),
    image_grayscale: document.querySelector('#gray').checked,
    split_chapters: document.querySelector('#split').checked,
    split_target_kb: Number(document.querySelector('#split-kb').value),
    paragraph_detection: document.querySelector('#paragraphs').value,
    txt_encoding: 'auto',
    txt_line_mode: 'paragraphs'
  };
}

function responseFilename(response, fallback) {
  const disposition = response.headers.get('content-disposition') || '';
  const encoded = disposition.match(/filename\*=UTF-8''([^;]+)/i);
  if (encoded) {
    try { return decodeURIComponent(encoded[1]); } catch {}
  }
  const plain = disposition.match(/filename="?([^";]+)"?/i);
  return plain ? plain[1] : fallback;
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob), anchor = document.createElement('a');
  anchor.href = url; anchor.download = filename;
  document.body.append(anchor); anchor.click(); anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

convertButton.addEventListener('click', async () => {
  const t = translations[resolvedLanguage()], selected = [...input.files];
  if (!selected.length) {
    convertReport.hidden = false; convertReport.textContent = t.convertNoFiles; return;
  }
  convertButton.disabled = true;
  convertReport.hidden = false;
  convertReport.textContent = t.convertRunning;
  const format = outputFormat.value, options = JSON.stringify(conversionOptions()), messages = [];
  for (let index = 0; index < selected.length; index++) {
    const file = selected[index];
    try {
      const form = new FormData();
      form.append('file', file, file.name);
      form.append('output_format', format);
      form.append('backend', (format.endsWith('_calibre') || format === 'kfx') ? 'calibre' : 'native');
      form.append('options', options);
      const response = await fetch('/api/convert', {method: 'POST', body: form});
      if (!response.ok) {
        let detail = response.statusText;
        try { detail = (await response.json()).detail || detail; } catch {}
        throw new Error(detail);
      }
      const blob = await response.blob();
      const extension = ({epub2:'epub',epub3:'epub',azw3_calibre:'azw3',azw_calibre:'azw',mobi_calibre:'mobi',pdf_calibre:'pdf',kepub:'kepub.epub'})[format] || format;
      const fallback = file.name.replace(/\.[^.]+$/, '') + '.' + extension;
      downloadBlob(blob, responseFilename(response, fallback));
      messages.push((index + 1) + '/' + selected.length + ': ' + file.name + ' — OK');
    } catch (error) {
      messages.push((index + 1) + '/' + selected.length + ': ' + file.name + ' — ' + t.convertFailed + ': ' + error.message);
    }
    convertReport.textContent = messages.join('\n');
  }
  convertReport.textContent += '\n\n' + t.convertDone;
  convertButton.disabled = selected.length === 0;
});

loadSettings();
applyLanguage();
loadServerFormats();
