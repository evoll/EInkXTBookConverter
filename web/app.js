const input = document.querySelector('#files');
const dropzone = document.querySelector('#dropzone');
const list = document.querySelector('#filelist');
const languageButton=document.querySelector('#language-button');
const languageMenu=document.querySelector('#language-menu');
const languageChoices=document.querySelectorAll('[data-language]');
const epubTools=document.querySelector('#epub-tools');
const verifyButton=document.querySelector('#verify-epub');
const formatBackend=new Map();
let selectedEpubs=[];
let lastServerAudit=null;
const auditButton = document.querySelector('#audit-epub');
const auditReport = document.querySelector('#audit-report');
const repairButton = document.querySelector('#repair-epub');
const convertButton = document.querySelector('#convert-books');
const convertReport = document.querySelector('#convert-report');
const outputFormat = document.querySelector('#output-format');
const settingsIds = ['profile','max-side','jpeg-quality','split-kb','cleanup','optimize','gray','split','paragraphs'];
const defaults = {profile:'generic','max-side':'1200','jpeg-quality':'84','split-kb':'30',cleanup:true,optimize:false,gray:false,split:false,paragraphs:'auto'};
const translations = {
  en: {languageLabel:'Language',system:'Auto',eyebrow:'EBOOK TOOLKIT',headline:'Convert. Clean.<br><em>Read beautifully.</em>',intro:'Convert ebook formats and prepare clean, well-structured books for your reader.',drop:'Drop your books here',browse:'or click to browse files',noticeTitle:'Local EPUB tools · Server conversion',notice:'EPUB resource audit and repair run locally in your browser. Book conversion uploads files to this server, uses temporary storage and removes the working files after the response. Use a trusted HTTPS server for private books.',footer:'Local-first · Open source',settingsTitle:'Conversion settings',profile:'Device profile',maxSide:'Maximum image side (px)',quality:'JPEG quality',split:'Chapter split target (KB)',cleanup:'Clean/normalize markup',optimize:'Optimize images',gray:'Convert raster images to grayscale',splitEnabled:'Split long chapters',paragraphs:'Paragraph detection',reset:'Reset settings',saved:'Settings saved locally',selected:n=>`${n} file(s) selected`,outputFormat:'Output format',convertButton:'Convert and download',convertHelp:'Conversion uploads books to the configured server, uses temporary storage and removes files after the response. EPUB audit and repair stay local.',convertRunning:'Converting selected books…',convertNoFiles:'Select one or more books first.',convertDone:'Conversion finished',convertFailed:'Conversion failed',auditButton:'Audit selected EPUBs',repairButton:'Apply unique repairs and download copy',auditHelp:'Runs a local resource audit. Repairs are available for one EPUB when filename matches are unique.',auditRunning:'Auditing EPUB files…',auditNoFiles:'Select one or more EPUB files first.',auditDone:'EPUB resource audit completed',auditUnsupported:'This browser does not support raw DEFLATE ZIP extraction.',auditFailed:'Audit failed',verifyTitle:'Post-repair verification',verifyPassed:'Verification passed: package structure and ZIP checksums are valid; resource audit completed.',verifyIssues:'Verification completed with remaining issues',verifyFailure:'Verification failed'},
  ru: {languageLabel:'Язык',system:'Авто',eyebrow:'ИНСТРУМЕНТ ДЛЯ ЭЛЕКТРОННЫХ КНИГ',headline:'Конвертируйте. Исправляйте.<br><em>Читайте с удовольствием.</em>',intro:'Конвертация электронных книг и подготовка чистой, корректно структурированной книги для вашего устройства.',drop:'Перетащите книги сюда',browse:'или нажмите, чтобы выбрать файлы',noticeTitle:'Локальные инструменты EPUB · Конвертация на сервере',notice:'Проверка и исправление EPUB выполняются локально в браузере. Для конвертации книги загружаются на этот сервер, обрабатываются во временном хранилище и удаляются после ответа. Для личных книг используйте доверенный сервер с HTTPS.',footer:'Локальная обработка · Открытый код',settingsTitle:'Настройки конвертации',profile:'Профиль устройства',maxSide:'Максимальная сторона изображения (px)',quality:'Качество JPEG',split:'Размер части главы (КБ)',cleanup:'Очистка и нормализация разметки',optimize:'Оптимизировать изображения',gray:'Перевести растровые изображения в оттенки серого',splitEnabled:'Разделять длинные главы',paragraphs:'Определение абзацев',reset:'Сбросить настройки',saved:'Настройки сохранены локально',selected:n=>`Выбрано файлов: ${n}`,outputFormat:'Формат результата',convertButton:'Конвертировать и скачать',convertHelp:'Книги загружаются на настроенный сервер, обрабатываются во временном хранилище и удаляются после ответа. Проверка и исправление EPUB выполняются локально.',convertRunning:'Конвертация выбранных книг…',convertNoFiles:'Сначала выберите одну или несколько книг.',convertDone:'Конвертация завершена',convertFailed:'Ошибка конвертации',auditButton:'Проверить выбранные EPUB',repairButton:'Применить уникальные исправления и скачать копию',auditHelp:'Локальная проверка ресурсов. Исправление доступно для одного EPUB при уникальных совпадениях.',auditRunning:'Проверка EPUB…',auditNoFiles:'Сначала выберите один или несколько EPUB-файлов.',auditDone:'Проверка ресурсов EPUB завершена',auditUnsupported:'Этот браузер не поддерживает распаковку ZIP методом raw DEFLATE.',auditFailed:'Ошибка проверки',verifyTitle:'Проверка после исправления',verifyPassed:'Проверка пройдена: структура пакета и контрольные суммы ZIP корректны; аудит ресурсов выполнен.',verifyIssues:'Проверка завершена, но остались проблемы',verifyFailure:'Проверка не пройдена'}
};
function languagePreference(){return localStorage.getItem('einkxt-language')||'auto';}
function resolvedLanguage(){const p=languagePreference();if(p==='ru'||p==='en')return p;return(navigator.languages?.[0]||navigator.language||'en').toLowerCase().startsWith('ru')?'ru':'en';}
function applyLanguage(){const lang=resolvedLanguage(),t=translations[lang];document.documentElement.lang=lang;document.querySelectorAll('[data-i18n]').forEach(el=>{const v=t[el.dataset.i18n];if(typeof v==='string')el.textContent=v;});document.querySelector('#language-flag').textContent=languagePreference()==='ru'?'🇷🇺':languagePreference()==='en'?'🇬🇧':'🌐';languageButton.setAttribute('aria-label',t.languageLabel);if(input.files.length)showFiles(input.files);}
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
function showFiles(files) {
 selectedEpubs=[...files].filter(f=>/\.(?:epub|kepub)(?:\.epub)?$|\.epub[23]$/i.test(f.name));
 epubTools.hidden=selectedEpubs.length===0;lastServerAudit=null;repairButton.disabled=true;verifyButton.disabled=true;auditReport.hidden=true;auditReport.textContent='';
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
    const blob=await epubApi('repair',lastServerAudit[0].file);
    const url=URL.createObjectURL(blob),anchor=document.createElement('a');
    anchor.href=url;anchor.download=lastServerAudit[0].file.name.replace(/\\.epub$/i,'')+'_repaired.epub';
    document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
    auditReport.textContent+=`\\n\\n${resolvedLanguage()==='ru'?'Исправленная копия создана и проверена сервером.':'Repaired copy created and verified by the server.'}`;
    verifyButton.disabled=false;
  }catch(error){auditReport.textContent+=`\\n\\n${translations[resolvedLanguage()].auditFailed}: ${error.message}`;}
  finally{repairButton.disabled=false;}
});
verifyButton.addEventListener('click',async()=>{
  if(!lastServerAudit||lastServerAudit.length!==1)return;
  verifyButton.disabled=true;
  try{const report=await epubApi('verify',lastServerAudit[0].file);auditReport.textContent=renderEpubReport(lastServerAudit[0].file.name,report)+'\\n\\n'+(report.zip_crc_verified?'ZIP CRC: OK':'ZIP CRC: failed');}
  catch(error){auditReport.textContent=translations[resolvedLanguage()].auditFailed+': '+error.message;}
  finally{verifyButton.disabled=false;}
});
async function loadServerFormats(){
  if(location.protocol==='file:')return;
  const response=await fetch('/api/formats');
  if(!response.ok)throw new Error('Server format catalog is unavailable.');
  const payload=await response.json();
  const available=new Set((payload.formats||[]).filter(item=>item.backend==='native').map(item=>item.id));
  [...outputFormat.options].forEach(option=>{
    const supported=available.has(option.value);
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
  convertButton.disabled = selected.length === 0;
});

loadSettings();
applyLanguage();
loadServerFormats().catch(error=>{convertButton.disabled=true;convertReport.hidden=false;convertReport.textContent=error.message;});
