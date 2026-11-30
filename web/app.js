const input = document.querySelector('#files');
const dropzone = document.querySelector('#dropzone');
const list = document.querySelector('#filelist');
const languageButton=document.querySelector('#language-button');
const languageMenu=document.querySelector('#language-menu');
const languageChoices=document.querySelectorAll('[data-language]');
const epubTools=document.querySelector('#epub-tools');
const verifyButton=document.querySelector('#verify-epub');
let selectedEpubs=[];
const inputCodes = Object.freeze({fb2:0,epub:1,epub2:1,epub3:1,kepub:2,azw:3,azw3:4,azw8:5,mobi:6,kfx:7,pdf:8,txt:9,md:10,markdown:10,html:11,htm:11,xhtml:11,docx:12,odt:13,rtf:14});
const outputCodes = Object.freeze({epub2:0,epub3:1,kepub:2,fb2:3,txt:4,md:5,mobi:6,azw3:7,azw8:8,pdf:9,kfx:10,azw:11});
let wasmCore=null;
function inputFormatCode(file){
  const name=file.name.toLowerCase();
  if(name.endsWith('.kepub.epub'))return inputCodes.kepub;
  const extension=name.includes('.')?name.slice(name.lastIndexOf('.')+1):'';
  return Object.prototype.hasOwnProperty.call(inputCodes,extension)?inputCodes[extension]:null;
}
const wasmReady=(async()=>{
  const response=await fetch(new URL('wasm/format_core.wasm.b64',document.baseURI),{cache:'no-store'});
  if(!response.ok)throw new Error('The WebAssembly format core is unavailable on this server.');
  const encoded=(await response.text()).trim();
  const bytes=Uint8Array.from(atob(encoded),character=>character.charCodeAt(0));
  const {instance}=await WebAssembly.instantiate(bytes);
  const exports=instance.exports;
  if(typeof exports.is_epub_input!=='function'||typeof exports.needs_server_epub_tools!=='function'||typeof exports.conversion_route!=='function'||typeof exports.supports_output!=='function'||typeof exports.supports_input!=='function')
    throw new Error('The WebAssembly format core has an incompatible ABI.');
  wasmCore=exports;
  return exports;
})();
let lastLocalAudit=null;
const auditButton = document.querySelector('#audit-epub');
const auditReport = document.querySelector('#audit-report');
const repairButton = document.querySelector('#repair-epub');
const convertButton = document.querySelector('#convert-books');
const outputSelect = document.querySelector('#output-format');
const convertReport = document.querySelector('#convert-report');
const outputFormat = document.querySelector('#output-format');
const settingsIds = ['profile','max-side','jpeg-quality','split-kb','cleanup','optimize','gray','split','paragraphs'];
const defaults = {profile:'generic','max-side':'1200','jpeg-quality':'84','split-kb':'30',cleanup:true,optimize:false,gray:false,split:false,paragraphs:'auto'};
const translations = {
  en: {languageLabel:'Language',system:'Auto',eyebrow:'EBOOK TOOLKIT',headline:'Convert. Clean.\\nRead beautifully.',intro:'Convert ebook formats and prepare clean, well-structured books for your reader.',drop:'Drop your books here',browse:'or click to browse files',noticeTitle:'Local EPUB validation',notice:'EPUB validation and conservative resource-path repair run locally in your browser. Books are not uploaded. Full format conversion requires the desktop application or a configured conversion backend.',footer:'Local EPUB tools · Open source',settingsTitle:'Conversion settings',profile:'Device profile',profileGeneric:'Generic',profileCustom:'Custom',profileX4Classic:'X4 Classic',profileX4Pro:'X4 Pro',profileCrossPoint:'CrossPoint',paragraphAuto:'Auto',paragraphBlank:'Blank lines',paragraphSingle:'Single line',paragraphNone:'None',outputEpub3:'EPUB 3',outputEpub2:'EPUB 2',outputFb2:'FB2',outputKepub:'KEPUB',outputTxt:'TXT',outputMarkdown:'Markdown',outputAzw3:'AZW3 (native KF8)',outputAzw8:'AZW8 (native KF8)',outputMobi:'MOBI6 (native)',outputAzw:'AZW (MOBI6-compatible)',outputPdf:'PDF (native reflow)',outputKfx:'KFX (native)',wasmUnavailable:'The WebAssembly format core could not be loaded.',serverUnavailable:'The static website has no conversion backend. Use the desktop application for conversion; EPUB validation and repair are available locally here.',maxSide:'Maximum image side (px)',quality:'JPEG quality',split:'Chapter split target (KB)',cleanup:'Clean/normalize markup',optimize:'Optimize images',gray:'Convert raster images to grayscale',splitEnabled:'Split long chapters',paragraphs:'Paragraph detection',reset:'Reset settings',saved:'Settings saved locally',selected:n=>`${n} file(s) selected`,outputFormat:'Output format',convertButton:'Convert and download',convertHelp:'The GitHub Pages build does not include a conversion backend. EPUB validation and resource-path repair run locally in your browser.',convertRunning:'Converting selected books…',convertNoFiles:'Select one or more books first.',convertDone:'Conversion finished',convertFailed:'Conversion failed',auditButton:'Check EPUB locally',repairButton:'Apply unique repairs and download',auditHelp:'EPUB files are checked, repaired and rechecked locally. Files are not uploaded.',auditRunning:'Auditing EPUB files…',auditNoFiles:'Select one or more EPUB files first.',auditDone:'EPUB resource audit completed',auditUnsupported:'The server could not process this EPUB archive.',auditFailed:'Audit failed',verifyButton:'Verify repaired EPUB',verifyTitle:'Post-repair verification',verifyPassed:'Verification passed: package structure and ZIP checksums are valid; resource audit completed.',verifyIssues:'Verification completed with remaining issues',verifyFailure:'Verification failed'},
  ru: {languageLabel:'Язык',system:'Авто',eyebrow:'ИНСТРУМЕНТ ДЛЯ ЭЛЕКТРОННЫХ КНИГ',headline:'Конвертируйте. Исправляйте.\\nЧитайте с удовольствием.',intro:'Конвертация электронных книг и подготовка чистой, корректно структурированной книги для вашего устройства.',drop:'Перетащите книги сюда',browse:'или нажмите, чтобы выбрать файлы',noticeTitle:'Локальная проверка EPUB',notice:'Проверка EPUB и безопасное исправление путей к ресурсам выполняются в браузере. Файлы не отправляются на сервер. Для полной конвертации используйте настольное приложение или настроенный сервер конвертации.',footer:'Локальная обработка EPUB · Открытый код',settingsTitle:'Настройки конвертации',profile:'Профиль устройства',profileGeneric:'Универсальный',profileCustom:'Настраиваемый',profileX4Classic:'X4 Classic',profileX4Pro:'X4 Pro',profileCrossPoint:'CrossPoint',paragraphAuto:'Авто',paragraphBlank:'Пустые строки',paragraphSingle:'Одна строка',paragraphNone:'Нет',outputEpub3:'EPUB 3',outputEpub2:'EPUB 2',outputFb2:'FB2',outputKepub:'KEPUB',outputTxt:'TXT',outputMarkdown:'Markdown',outputAzw3:'AZW3 (встроенный KF8)',outputAzw8:'AZW8 (встроенный KF8)',outputMobi:'MOBI6 (встроенный)',outputAzw:'AZW (совместимый с MOBI6)',outputPdf:'PDF (перекомпоновка текста)',outputKfx:'KFX (встроенный)',wasmUnavailable:'Не удалось загрузить модуль WebAssembly для форматов.',serverUnavailable:'На статическом сайте нет сервера конвертации. Для конвертации используйте настольное приложение; проверка и исправление EPUB доступны здесь локально.',maxSide:'Максимальная сторона изображения (px)',quality:'Качество JPEG',split:'Размер части главы (КБ)',cleanup:'Очистка и нормализация разметки',optimize:'Оптимизировать изображения',gray:'Перевести растровые изображения в оттенки серого',splitEnabled:'Разделять длинные главы',paragraphs:'Определение абзацев',reset:'Сбросить настройки',saved:'Настройки сохранены локально',selected:n=>`Выбрано файлов: ${n}`,outputFormat:'Формат результата',convertButton:'Конвертировать и скачать',convertHelp:'В версии GitHub Pages нет сервера конвертации. Проверка EPUB и исправление путей к ресурсам выполняются локально в браузере.',convertRunning:'Конвертация выбранных книг…',convertNoFiles:'Сначала выберите одну или несколько книг.',convertDone:'Конвертация завершена',convertFailed:'Ошибка конвертации',auditButton:'Проверить EPUB локально',repairButton:'Применить уникальные исправления и скачать копию',auditHelp:'EPUB проверяется, исправляется и повторно проверяется локально. Файлы не отправляются на сервер.',auditRunning:'Проверка EPUB…',auditNoFiles:'Сначала выберите один или несколько EPUB-файлов.',auditDone:'Проверка ресурсов EPUB завершена',auditUnsupported:'Сервер не смог обработать архив EPUB.',auditFailed:'Ошибка проверки',verifyButton:'Повторно проверить EPUB',verifyTitle:'Проверка после исправления',verifyPassed:'Проверка пройдена: структура EPUB и контрольные суммы ZIP корректны; проверка ресурсов выполнена.',verifyIssues:'Проверка завершена, но остались проблемы',verifyFailure:'Проверка не пройдена'}
};
function languagePreference(){return localStorage.getItem('einkxt-language')||'auto';}
function resolvedLanguage(){const p=languagePreference();if(p==='ru'||p==='en')return p;return(navigator.languages?.[0]||navigator.language||'en').toLowerCase().startsWith('ru')?'ru':'en';}
function applyLanguage(){
 const lang=resolvedLanguage(),t=translations[lang];
 document.documentElement.lang=lang;
 dropzone.setAttribute('aria-label',lang==='ru'?'Выбрать файлы книг':'Select ebook files');
 document.querySelector('.convert-panel').setAttribute('aria-label',lang==='ru'?'Конвертация книг':'Book conversion');
 document.querySelectorAll('[data-i18n]').forEach(el=>{
  const v=t[el.dataset.i18n];if(typeof v!=='string')return;
  if(el.id==='headline'){
   const parts=v.split('\\\\n');
   el.replaceChildren(document.createTextNode(parts[0]||''),document.createElement('br'));
   const emphasis=document.createElement('em');emphasis.textContent=parts.slice(1).join('\\\\n');el.append(emphasis);
  }else el.textContent=v;
 });
 document.querySelector('#language-flag').textContent=languagePreference()==='ru'?'🇷🇺':languagePreference()==='en'?'🇬🇧':'🌐';
 languageButton.setAttribute('aria-label',t.languageLabel);
 if(input.files.length)showFiles(input.files);
}
languageButton.addEventListener('click',()=>{languageMenu.hidden=!languageMenu.hidden;languageButton.setAttribute('aria-expanded',String(!languageMenu.hidden));});
languageChoices.forEach(button=>button.addEventListener('click',()=>{localStorage.setItem('einkxt-language',button.dataset.language);languageMenu.hidden=true;languageButton.setAttribute('aria-expanded','false');applyLanguage();}));
document.addEventListener('click',event=>{if(!event.target.closest('.language-picker')){languageMenu.hidden=true;languageButton.setAttribute('aria-expanded','false');}});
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
function refreshConvertButton(files=input.files){
  const outputCode=outputCodes[outputSelect.value];
  convertButton.disabled=files.length===0||!wasmCore||outputCode===undefined||wasmCore.supports_output(outputCode)!==1||[...files].some(file=>{
    const code=inputFormatCode(file);
    return code===null||wasmCore.supports_input(code)!==1||wasmCore.conversion_route(code,outputCode)!==1;
  });
}
outputSelect.addEventListener('change',()=>refreshConvertButton());
function showFiles(files) {
 selectedEpubs=[...files].filter(file=>{
   const code=inputFormatCode(file);
   return wasmCore?code!==null&&wasmCore.needs_server_epub_tools(code)===1:/\.(?:epub|kepub)(?:\.epub)?$|\.epub[23]$/i.test(file.name);
 });
 epubTools.hidden=selectedEpubs.length===0;lastServerAudit=null;repairButton.disabled=true;verifyButton.disabled=true;auditReport.hidden=true;auditReport.textContent='';
  list.replaceChildren();
  [...files].forEach(file => {
    const row = document.createElement('div'); row.className = 'file-item';
    const name = document.createElement('span'); name.textContent = file.name;
    const size = document.createElement('small'); size.textContent = `${(file.size / 1024 / 1024).toFixed(2)} MB`;
    row.append(name, size); list.append(row);
  });
  list.setAttribute('aria-label', translations[resolvedLanguage()].selected(files.length));
  refreshConvertButton(files);
}
dropzone.addEventListener('click', () => input.click());
dropzone.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); input.click(); } });
input.addEventListener('change', () => showFiles(input.files));
for (const eventName of ['dragenter', 'dragover']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.add('drag'); });
for (const eventName of ['dragleave', 'drop']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.remove('drag'); });
dropzone.addEventListener('drop', event => { input.files = event.dataTransfer.files; showFiles(input.files); });

async function epubApi(action,file){
  const form=new FormData();form.append('file',file,file.name);
  const response=await fetch('/api/epub/'+action,{method:'POST',body:form});
  if(!response.ok){let detail=response.statusText;try{detail=(await response.json()).detail||detail;}catch{}throw new Error(detail);}
  return action==='repair'?response.blob():response.json();
}
function renderEpubReport(name,report){
  const t=translations[resolvedLanguage()];
  const lines=[name, t.auditDone, `${resolvedLanguage()==='ru'?'Проверено ссылок':'References checked'}: ${report.checked}`,
    `${resolvedLanguage()==='ru'?'Отсутствует':'Missing references'}: ${report.missing.length}`,
    `${resolvedLanguage()==='ru'?'Отсутствуют в manifest':'Missing manifest resources'}: ${report.missing_manifest.length}`,
    `${resolvedLanguage()==='ru'?'Уникальные исправления':'Unique repair suggestions'}: ${report.unique_repairs.length}`,
    `${resolvedLanguage()==='ru'?'Неоднозначные исправления':'Ambiguous repair suggestions'}: ${report.ambiguous_repairs.length}`,
    `${resolvedLanguage()==='ru'?'Без совпадений':'No matches'}: ${report.unmatched.length}`];
  if(report.unique_repairs.length)lines.push('',resolvedLanguage()==='ru'?'Уникальные исправления:':'Unique repairs:',...report.unique_repairs.map(x=>`${x.source}: ${x.target} → ${x.replacement}`));
  if(report.ambiguous_repairs.length)lines.push('',resolvedLanguage()==='ru'?'Неоднозначные совпадения:':'Ambiguous matches:',...report.ambiguous_repairs.map(x=>`${x.source}: ${x.target} → ${x.candidates.join(', ')}`));
  if(report.missing_manifest.length)lines.push('',...report.missing_manifest);
  return lines.join('\n');
}
auditButton.addEventListener('click',async()=>{
  if(!selectedEpubs.length)return;
  auditButton.disabled=true;repairButton.disabled=true;verifyButton.disabled=true;
  auditReport.hidden=false;auditReport.textContent=translations[resolvedLanguage()].auditRunning;
  const reports=[];
  try{
    for(const file of selectedEpubs){const report=await epubApi('audit',file);reports.push({file,report});}
    lastServerAudit=reports;
    auditReport.textContent=reports.map(x=>renderEpubReport(x.file.name,x.report)).join('\n\n'+ '='.repeat(54)+'\n\n');
    repairButton.disabled=!(reports.length===1&&reports[0].report.repairable);
    verifyButton.disabled=reports.length!==1;
  }catch(error){auditReport.textContent=translations[resolvedLanguage()].auditFailed+': '+error.message;}
  finally{auditButton.disabled=false;}
});
repairButton.addEventListener('click',async()=>{
  if(!lastServerAudit||lastServerAudit.length!==1)return;
  repairButton.disabled=true;
  try{
    const original=lastServerAudit[0].file;
    const blob=await epubApi('repair',original);
    const repairedName=original.name.replace(/\\.epub$/i,'')+'_repaired.epub';
    lastServerAudit[0].repairedFile=new File([blob],repairedName,{type:'application/epub+zip'});
    const url=URL.createObjectURL(blob),anchor=document.createElement('a');
    anchor.href=url;anchor.download=repairedName;
    document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
    auditReport.textContent+=`\\n\\n${resolvedLanguage()==='ru'?'Исправленная копия создана и проверена сервером.':'Repaired copy created and verified by the server.'}`;
    verifyButton.disabled=false;
  }catch(error){auditReport.textContent+=`\\n\\n${translations[resolvedLanguage()].auditFailed}: ${error.message}`;}
  finally{repairButton.disabled=false;}
});
verifyButton.addEventListener('click',async()=>{
  if(!lastServerAudit||lastServerAudit.length!==1)return;
  verifyButton.disabled=true;
  try{const target=lastServerAudit[0].repairedFile||lastServerAudit[0].file;
    const report=await epubApi('verify',target);auditReport.textContent=renderEpubReport(target.name,report)+'\\n\\n'+(report.zip_crc_verified?'ZIP CRC: OK':'ZIP CRC: failed');}
  catch(error){auditReport.textContent=translations[resolvedLanguage()].auditFailed+': '+error.message;}
  finally{verifyButton.disabled=false;}
});
async function loadServerFormats(){
  await wasmReady;
  if(location.protocol==='file:')return;
  const response=await fetch('/api/formats');
  if(!response.ok)throw new Error('Server format catalog is unavailable.');
  const payload=await response.json();
  const available=new Set((payload.formats||[]).filter(item=>item.backend==='native').map(item=>item.id));
  [...outputFormat.options].forEach(option=>{
    const code=outputCodes[option.value];
    const supported=available.has(option.value)&&code!==undefined&&wasmCore.supports_output(code)===1;
    option.hidden=!supported;
    option.disabled=!supported;
  });
  const selected=outputFormat.selectedOptions[0];
  if(!selected||selected.disabled){
    const first=[...outputFormat.options].find(option=>!option.disabled);
    if(first)outputFormat.value=first.value;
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
      form.append('backend', 'native');
      form.append('options', options);
      const response = await fetch('/api/convert', {method: 'POST', body: form});
      if (!response.ok) {
        let detail = response.statusText;
        try { detail = (await response.json()).detail || detail; } catch {}
        throw new Error(detail);
      }
      const blob = await response.blob();
      const extension = ({epub2:'epub',epub3:'epub',kepub:'kepub.epub'})[format] || format;
      const fallback = file.name.replace(/\.[^.]+$/, '') + '.' + extension;
      downloadBlob(blob, responseFilename(response, fallback));
      messages.push((index + 1) + '/' + selected.length + ': ' + file.name + ' — OK');
    } catch (error) {
      messages.push((index + 1) + '/' + selected.length + ': ' + file.name + ' — ' + t.convertFailed + ': ' + error.message);
    }
    convertReport.textContent = messages.join('\n');
  }
  convertReport.textContent += '\n\n' + t.convertDone;
  refreshConvertButton(selected);
});

loadSettings();
applyLanguage();
wasmReady.then(()=>{if(input.files.length)showFiles(input.files);}).catch(()=>{convertButton.disabled=true;convertReport.hidden=false;convertReport.textContent=translations[resolvedLanguage()].wasmUnavailable;});
loadServerFormats().catch(()=>{convertButton.disabled=true;convertReport.hidden=false;convertReport.textContent=translations[resolvedLanguage()].serverUnavailable;});
