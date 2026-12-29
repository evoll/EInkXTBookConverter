import {setupBookLibrary} from './book-library.js?v=4.681.0';
import {createServerApi,serverFailure} from './server-api.js?v=4.681.0';
import {convertBook,auditEpub,repairEpub,verifyEpub,previewChapterSplit,inspectBookImages,optimizeBrowserImage,inspectBookMetadata,inspectLibraryBook} from './local-converter.js?v=4.681.0';
'use strict';

// Narrow, query-gated hook used only by the Android instrumentation suite.
// It exercises the same module import path and conversion function as the UI.
if (new URLSearchParams(location.search).has('android-smoke-test')) {
  window.__einkxtAndroidSmokeConvert = async () => {
    const file = new File(
      ['EInkXT Android conversion works.'],
      'android-runtime-smoke.txt',
      { type: 'text/plain' }
    );
    const { blob, filename } = await convertBook(file, 'fb2');
    const xml = await blob.text();
    return {
      filename,
      bytes: blob.size,
      hasTitle: xml.includes('android-runtime-smoke'),
      hasBody: xml.includes('EInkXT Android conversion works.')
    };
  };
}
const $=selector=>document.querySelector(selector);
const input=$('#files'),folderInput=$('#folder-files'),addFolderButton=$('#add-folder'),clearFilesButton=$('#clear-files'),dropzone=$('#dropzone'),list=$('#filelist'),queueCount=$('#queue-count');
const languageButton=$('#language-button'),languageMenu=$('#language-menu');
const languageChoices=document.querySelectorAll('[data-language]');
const epubTools=$('#epub-tools'),auditButton=$('#audit-epub'),auditReport=$('#audit-report');
const repairButton=$('#repair-epub'),verifyButton=$('#verify-epub'),repairChoices=$('#repair-choices');
const convertButton=$('#convert-books'),convertReport=$('#convert-report'),outputSelect=$('#output-format'),previewButton=$('#preview-split');
const chooseOutputFolderButton=$('#choose-output-folder'),clearOutputFolderButton=$('#clear-output-folder'),outputFolderStatus=$('#output-folder-status');
const serverApi=createServerApi({origin:location.origin});
const apiStatus=$('#api-status'),webVersionBadge=$('#web-version'),backendControl=$('#backend-control'),backendSelect=$('#backend');
let webVersion=null,serverVersion=null,serverImagePreview=false,serverMetadata=false,kfxConfigured=false,kfxEnabled=false,serverInputExtensions=new Set();
async function loadWebVersion(){try{const response=await fetch(new URL('version.json',document.baseURI),{cache:'no-store'});if(!response.ok)throw new Error('version manifest unavailable');const manifest=await response.json();if(typeof manifest.version!=='string'||typeof manifest.stage!=='string')throw new Error('invalid version manifest');webVersion=manifest.version;kfxConfigured=manifest.features?.kfx===true;webVersionBadge.textContent='Web v'+manifest.version;webVersionBadge.title='Stage '+manifest.stage;if(serverVersion)compareWebAndServerVersion(serverVersion);refreshKfxFeature(kfxConfigured&&serverFormats.has('kfx'));return manifest;}catch(error){refreshKfxFeature(false);webVersionBadge.textContent='Web version unavailable';webVersionBadge.title=error.message;webVersionBadge.dataset.versionError='true';return null;}}
const localInputExtensions=new Set(['.fb2','.fb2.zip','.fbz','.fb3','.fb3.zip','.epub','.kepub','.kepub.epub','.mobi','.azw','.azw3','.azw8','.txt','.md','.markdown','.html','.htm','.xhtml','.docx','.odt','.rtf','.pdf']);
function inputExtension(fileName){const name=String(fileName||'').toLowerCase();for(const suffix of ['.fb2.zip','.fb3.zip','.kepub.epub','.fbz'])if(name.endsWith(suffix))return suffix;const dot=name.lastIndexOf('.');return dot<0?'':name.slice(dot);}
function supportedInput(file){const extension=inputExtension(file?.name);if(extension==='.kfx')return kfxEnabled&&serverInputExtensions.has(extension);return localInputExtensions.has(extension)||serverInputExtensions.has(extension);}
function refreshKfxFeature(enabled){kfxEnabled=Boolean(enabled);const option=outputSelect.querySelector('option[value="kfx"]');if(option){option.hidden=!kfxEnabled;option.disabled=!kfxEnabled;}const accepted=new Set([...localInputExtensions,...serverInputExtensions]);if(kfxEnabled)accepted.add('.kfx');const value=[...accepted].sort().join(',');input.accept=value;folderInput.accept=value;if(!('webkitdirectory' in folderInput))addFolderButton.hidden=true;if(!kfxEnabled&&outputSelect.value==='kfx')outputSelect.value='epub3';}
function compareWebAndServerVersion(value){serverVersion=value;if(!webVersion||!serverVersion)return;const mismatch=webVersion!==serverVersion;webVersionBadge.dataset.versionMismatch=String(mismatch);webVersionBadge.title=mismatch?'Web v'+webVersion+' / API v'+serverVersion+' — assets are out of sync':'Web and API versions match: '+webVersion;}
const tonalDefaults={'image-brightness':1,'image-contrast':1,'image-whitening':0,'image-gray-levels':'','image-dither':'none'};
const imagePresets={
 original:{optimize:false,gray:false},
 photo:{optimize:true,gray:false},
 gray4:{optimize:true,gray:true,'image-gray-levels':'4','image-dither':'atkinson'},
 gray16:{optimize:true,gray:true,'image-gray-levels':'16','image-dither':'atkinson'},
 engraving:{optimize:true,gray:true,'image-gray-levels':'2','image-dither':'floyd-steinberg','image-contrast':1.15},
 document:{optimize:true,gray:true,'image-gray-levels':'2','image-contrast':1.2,'image-whitening':65}
};
const settingsIds=['preset','profile','image-preset','backend','cleanup','output-compression','max-side','quality','split','long-section-threshold','suggest-chapter-splits','repair-resources','optimize','optimize-cover','optimize-interior','gray',...Object.keys(tonalDefaults),'split-enabled','preserve-metadata','preserve-styles','preserve-links','preserve-footnotes','preserve-cover','embed-fonts','rebuild-toc','paragraphs','pdf-page-size','pdf-searchable','pdf-ocr-mode','pdf-ocr-languages','pdf-ocr-dpi','txt-encoding','txt-line-mode'];
const defaults={'preset':'balanced','profile':'generic','image-preset':'custom','backend':'native','cleanup':true,'output-compression':'standard','max-side':1200,'quality':84,'split':30,'long-section-threshold':8000,'suggest-chapter-splits':true,'repair-resources':false,'optimize':false,'optimize-cover':true,'optimize-interior':true,'gray':false,...tonalDefaults,'split-enabled':false,'preserve-metadata':true,'preserve-styles':true,'preserve-links':true,'preserve-footnotes':true,'preserve-cover':true,'embed-fonts':false,'rebuild-toc':true,'paragraphs':'auto','pdf-page-size':'A4','pdf-searchable':false,'pdf-ocr-mode':'auto','pdf-ocr-languages':'rus+eng','pdf-ocr-dpi':'300','txt-encoding':'auto','txt-line-mode':'paragraphs'};
const inputCodes={fb2:0,fb3:0,epub:1,kepub:2,azw:3,azw3:4,azw8:5,mobi:6,kfx:7,pdf:8,txt:9,md:10,markdown:10,html:11,htm:11,xhtml:11,docx:12,odt:13,rtf:14};
const outputCodes={fb2zip:3,fb3:3,fb3zip:3,epub2:0,epub3:1,kepub:2,fb2:3,txt:4,md:5,mobi:6,azw3:7,azw8:8,pdf:9,kfx:10,azw:11,docx:12,odt:13,rtf:14,html:15};
let wasmCore=null,backendReady=false,backendFormats=new Set(),serverAvailable=false,serverFormats=new Set(),serverBackends=new Set(['native']),selectedFiles=[],selectedEpubs=[],lastAudit=[],lastRepaired=[],selectedOutputDirectory=null;
const fileRelativePaths=new WeakMap();
const fileRelativeDirectory=file=>fileRelativePaths.get(file)||'';
const fileQueueIdentity=file=>`${fileRelativeDirectory(file)}/${file.name}|${file.size}|${file.lastModified}`.toLowerCase();
const translations={
en:{editMetadata:'Edit metadata',metadataLoading:'Reading book metadata…',metadataHelp:'Select metadata fields for EPUB, FB2, FB3, MOBI or AZW3 export. Empty fields are cleared where supported; FB3, MOBI and AZW3 do not support series fields.',applyMetadata:'Apply',cancelMetadata:'Cancel',metadataOutput:'Choose EPUB, FB2, FB3, MOBI or AZW3 and a supporting engine to apply the metadata edits.',metadataError:'Unable to read book metadata',metadataTitle:'Title',metadataAuthors:'Authors',metadataLanguage:'Language',metadataSeries:'Series',metadataSeriesIndex:'Series index',metadataSubjects:'Subjects',metadataDescription:'Description',metadataPublisher:'Publisher',metadataDate:'Date',metadataIdentifiers:'Identifiers',imagePreset:'Image processing preset',optimizeThisImage:'Optimize this image on export',photoPreset:'Photo',gray4Preset:'4 gray levels',gray16Preset:'16 gray levels',engravingPreset:'Monochrome engraving',documentPreset:'Document',inspectImages:'Preview images',originalImage:'Original',processedImage:'Processed',previousImage:'Previous',nextImage:'Next',closeImagePreview:'Close',useImageAsCover:'Use as cover',removeBookCover:'Remove cover',resetCoverEdit:'Keep original',coverChanged:'This image will be used as the cover on export.',coverRemoved:'The cover will be removed on export.',coverReset:'The selected cover edit was cleared.',coverEditNativeOnly:'Cover edits require the native conversion engine.',imageEditNativeOnly:'Per-image optimization exclusions require the native conversion engine.',coverEditOutputOnly:'Choose EPUB, FB2, FB3, MOBI or KF8 output to edit the cover.',coverImage:'Cover',imageBytes:'bytes',previewLoading:'Reading images…',previewEmpty:'This book has no embedded images.',previewUnsupported:'Preview unavailable for this image format.',previewDisabled:'Enable image optimization to preview the processed image.',imageSkipped:'Image optimization is disabled for this image.',previewError:'Image preview failed',imageBrightness:'Brightness',imageContrast:'Contrast',imageWhitening:'Background whitening (%)',imageGrayLevels:'Gray levels',imageDithering:'Dithering',imageAtkinson:'Atkinson',imageFloydSteinberg:'Floyd–Steinberg',languageLabel:'Language',backend:'Conversion engine',backendNative:'EInkXT Native',backendCalibre:'Calibre (optional)',backendAuto:'Auto (native first)',txtEncoding:'TXT / Markdown encoding',txtLineMode:'TXT line handling',pdfPageSize:'PDF page size',pdfOcrMode:'PDF OCR',pdfOcrAuto:'Scanned pages',pdfOcrAll:'Every page',pdfOcrOff:'Off',pdfOcrLanguages:'OCR languages',pdfOcrDpi:'OCR resolution (DPI)',pdfSearchable:'Searchable PDF (preserve original pages)',pdfSearchableHelp:'For PDF input to PDF output, keep original pages and add an invisible OCR text layer in this browser.',pdfOcrRussianEnglish:'Russian + English',pdfOcrRussian:'Russian',pdfOcrEnglish:'English',pdfOcrPrivacy:'The OCR engine and Russian/English models are bundled with this site. PDF pages stay in this browser; self-hosted OCR uses the Native engine.',pdfOcrProgress:p=>p.phase==='loading'?'Loading OCR engine and language data…':`Recognizing PDF page ${p.page} of ${p.total}…`,repairResources:'Repair unique EPUB resource paths',txtLineParagraphs:'Join wrapped lines into paragraphs',txtLineLines:'Keep each line as a paragraph',eyebrow:'EBOOK TOOLKIT',headline:'Convert. Clean.\nRead beautifully.',intro:'Convert ebook formats and prepare clean, well-structured books for your reader.',drop:'Drop your books here',browse:'or click to browse files',settingsTitle:'Conversion settings',profile:'Device profile',profileGeneric:'Generic',profileCustom:'Custom',profileX4:'Xteink X4/X4C/X4 Pro',profileXteinkX3:'Xteink X3',profileMetalioEink4:'Metalio E-Ink 4',profileMetalioEink4Plus:'Metalio E-Ink 4 Plus',profileKoboClara:'Kobo Clara BW',profilePocketBookEra:'PocketBook Era',profileKindlePaperwhite:'Kindle Paperwhite',maxSide:'Maximum image side (px)',quality:'JPEG quality',split:'Chapter split target (KB)',longSectionThreshold:'Long chapter threshold (words)',suggestChapterSplits:'Suggest chapter split points',cleanup:'Clean/normalize markup',optimize:'Optimize images',optimizeCoverImages:'Optimize cover',optimizeInteriorImages:'Optimize interior images',gray:'Convert raster images to grayscale',splitEnabled:'Split long chapters',preserveMetadata:'Preserve metadata',preserveStyles:'Preserve stylesheets',preserveLinks:'Preserve internal links',preserveFootnotes:'Preserve footnotes',preserveCover:'Preserve cover',embedFonts:'Embed source fonts',rebuildToc:'Rebuild TOC from headings',paragraphs:'Paragraph detection',paragraphAuto:'Auto',paragraphBlank:'Blank lines',paragraphSingle:'Single line',paragraphNone:'None',reset:'Reset settings',saved:'Settings saved locally',selected:n=>`${n} file(s) selected`,removeFile:'Remove file',addFolder:'Add folder…',clearSelection:'Clear selection',folderNoSupportedFiles:'No supported books were found in the selected folder.',chooseOutputFolder:'Choose output folder…',clearOutputFolder:'Use browser downloads',outputFolderSelected:'Output folder selected',outputFolderSaved:'Saved to the selected folder',outputFolderSaveFallback:'Could not save to the selected folder; downloaded through the browser instead',outputFolderUnavailable:'Folder access is not supported in this browser. Use browser downloads.',outputFormat:'Output format',outputEpub3:'EPUB 3',outputEpub2:'EPUB 2',outputFb2:'FB2',outputFb2zip:'FB2.zip',outputFb3:'FB3',outputFb3zip:'FB3.zip',outputKepub:'KEPUB',outputTxt:'TXT',outputMarkdown:'Markdown',outputAzw3:'AZW3 (native KF8)',outputAzw8:'AZW8 (native KF8)',outputMobi:'MOBI6 (native)',outputAzw:'AZW (MOBI6-compatible)',outputPdf:'PDF',outputKfx:'KFX (native)',convertButton:'Convert and download',convertHelp:'Books are converted locally in your browser. Your files are not uploaded.',noticeTitle:'Local browser conversion',notice:'Supported formats are processed on your device using JavaScript and WebAssembly. Books are never sent to a conversion server.',footer:'Native conversion engine · Open source',convertRunning:'Converting selected books…',convertNoFiles:'Select one or more books first.',convertDone:'Conversion finished',convertFailed:'Conversion failed',auditButton:'Check EPUB locally',repairButton:'Apply approved repairs and download',auditHelp:'EPUB validation, repair and verification run locally in your browser.',auditRunning:'Auditing EPUB files…',auditNoFiles:'Select one or more EPUB files first.',auditDone:'EPUB resource audit completed',auditFailed:'EPUB audit failed',verifyButton:'Verify repaired EPUB',serverUnavailable:'Local browser conversion is available. No conversion server is required.',serverReady:'Local conversion engine is ready',wasmUnavailable:'The WebAssembly format policy module could not be loaded.',serverError:'Local browser operation failed'},
ru:{editMetadata:'Изменить метаданные',metadataLoading:'Чтение метаданных…',metadataHelp:'Отметьте поля для изменения при экспорте в EPUB, FB2, FB3, MOBI или AZW3. Пустые поля очищаются, если формат это поддерживает; FB3, MOBI и AZW3 не поддерживают серию.',applyMetadata:'Применить',cancelMetadata:'Отмена',metadataOutput:'Для применения изменений выберите EPUB, FB2, FB3, MOBI или AZW3 и поддерживаемый движок.',metadataError:'Не удалось прочитать метаданные',metadataTitle:'Название',metadataAuthors:'Авторы',metadataLanguage:'Язык',metadataSeries:'Серия',metadataSeriesIndex:'Номер в серии',metadataSubjects:'Темы',metadataDescription:'Описание',metadataPublisher:'Издатель',metadataDate:'Дата',metadataIdentifiers:'Идентификаторы',imagePreset:'Пресет обработки изображений',optimizeThisImage:'Оптимизировать это изображение при экспорте',photoPreset:'Фото',gray4Preset:'4 уровня серого',gray16Preset:'16 уровней серого',engravingPreset:'Монохромная гравюра',documentPreset:'Документ',inspectImages:'Предпросмотр изображений',originalImage:'Оригинал',processedImage:'После обработки',previousImage:'Предыдущее',nextImage:'Следующее',closeImagePreview:'Закрыть',useImageAsCover:'Использовать как обложку',removeBookCover:'Удалить обложку',resetCoverEdit:'Оставить исходную',coverChanged:'Это изображение станет обложкой при экспорте.',coverRemoved:'Обложка будет удалена при экспорте.',coverReset:'Изменение обложки отменено.',coverEditNativeOnly:'Изменение обложки требует встроенного движка.',imageEditNativeOnly:'Исключения обработки отдельных изображений требуют встроенного движка.',coverEditOutputOnly:'Для изменения обложки выберите EPUB, FB2, FB3, MOBI или KF8.',coverImage:'Обложка',imageBytes:'байт',previewLoading:'Чтение изображений…',previewEmpty:'В книге нет встроенных изображений.',previewUnsupported:'Предпросмотр этого формата недоступен.',previewDisabled:'Включите оптимизацию изображений, чтобы увидеть результат.',imageSkipped:'Оптимизация этого изображения отключена.',previewError:'Не удалось показать изображение',imageBrightness:'Яркость',imageContrast:'Контраст',imageWhitening:'Осветление фона (%)',imageGrayLevels:'Уровни серого',imageDithering:'Дизеринг',imageAtkinson:'Аткинсон',imageFloydSteinberg:'Флойд — Стейнберг',languageLabel:'Язык',backend:'Движок конвертации',backendNative:'EInkXT (встроенный)',backendCalibre:'Calibre (дополнительно)',backendAuto:'Авто (сначала встроенный)',txtEncoding:'Кодировка TXT / Markdown',txtLineMode:'Обработка строк TXT',pdfPageSize:'Размер страницы PDF',pdfOcrMode:'Распознавание PDF (OCR)',pdfOcrAuto:'Сканированные страницы',pdfOcrAll:'Все страницы',pdfOcrOff:'Выключено',pdfOcrLanguages:'Языки OCR',pdfOcrDpi:'Разрешение OCR (DPI)',pdfSearchable:'Поисковый PDF с исходными страницами',pdfSearchableHelp:'При конвертации PDF в PDF сохранить страницы и добавить невидимый слой OCR в браузере.',pdfOcrRussianEnglish:'Русский + английский',pdfOcrRussian:'Русский',pdfOcrEnglish:'Английский',pdfOcrPrivacy:'Движок OCR и модели для русского и английского встроены в сайт. Страницы PDF остаются в браузере; на собственном сервере нужен встроенный движок.',pdfOcrProgress:p=>p.phase==='loading'?'Загрузка движка OCR и языковых данных…':`Распознавание страницы PDF ${p.page} из ${p.total}…`,repairResources:'Исправлять однозначные пути ресурсов EPUB',txtLineParagraphs:'Объединять переносы в абзацы',txtLineLines:'Сохранять каждую строку отдельным абзацем',eyebrow:'ИНСТРУМЕНТ ДЛЯ ЭЛЕКТРОННЫХ КНИГ',headline:'Конвертируйте. Исправляйте.\nЧитайте с удовольствием.',intro:'Конвертация электронных книг и подготовка чистой, корректно структурированной книги для вашего устройства.',drop:'Перетащите книги сюда',browse:'или нажмите, чтобы выбрать файлы',settingsTitle:'Настройки конвертации',profile:'Профиль устройства',profileGeneric:'Универсальный',profileCustom:'Настраиваемый',profileX4:'Xteink X4/X4C/X4 Pro',profileXteinkX3:'Xteink X3',profileMetalioEink4:'Metalio E-Ink 4',profileMetalioEink4Plus:'Metalio E-Ink 4 Plus',profileKoboClara:'Kobo Clara BW',profilePocketBookEra:'PocketBook Era',profileKindlePaperwhite:'Kindle Paperwhite',maxSide:'Максимальная сторона изображения (px)',quality:'Качество JPEG',split:'Размер части главы (КБ)',longSectionThreshold:'Порог длинной главы (слов)',suggestChapterSplits:'Предлагать места разделения глав',cleanup:'Очистка и нормализация разметки',optimize:'Оптимизировать изображения',optimizeCoverImages:'Оптимизировать обложку',optimizeInteriorImages:'Оптимизировать изображения внутри книги',gray:'Перевести растровые изображения в оттенки серого',splitEnabled:'Разделять длинные главы',preserveMetadata:'Сохранять метаданные',preserveStyles:'Сохранять таблицы стилей',preserveLinks:'Сохранять внутренние ссылки',preserveFootnotes:'Сохранять сноски',preserveCover:'Сохранять обложку',embedFonts:'Встраивать исходные шрифты',rebuildToc:'Перестраивать оглавление по заголовкам',paragraphs:'Определение абзацев',paragraphAuto:'Авто',paragraphBlank:'Пустые строки',paragraphSingle:'Одна строка',paragraphNone:'Нет',reset:'Сбросить настройки',saved:'Настройки сохранены локально',selected:n=>`Выбрано файлов: ${n}`,removeFile:'Удалить файл',addFolder:'Добавить папку…',clearSelection:'Очистить список',folderNoSupportedFiles:'В выбранной папке не найдено поддерживаемых книг.',chooseOutputFolder:'Выбрать папку сохранения…',clearOutputFolder:'Скачивать через браузер',outputFolderSelected:'Папка сохранения выбрана',outputFolderSaved:'Сохранено в выбранную папку',outputFolderSaveFallback:'Не удалось сохранить в выбранную папку; файл скачан через браузер',outputFolderUnavailable:'Этот браузер не поддерживает выбор папки. Используйте обычное скачивание.',outputFormat:'Формат результата',outputEpub3:'EPUB 3',outputEpub2:'EPUB 2',outputFb2:'FB2',outputFb2zip:'FB2.zip',outputFb3:'FB3',outputFb3zip:'FB3.zip',outputKepub:'KEPUB',outputTxt:'TXT',outputMarkdown:'Markdown',outputAzw3:'AZW3 (встроенный KF8)',outputAzw8:'AZW8 (встроенный KF8)',outputMobi:'MOBI6 (встроенный)',outputAzw:'AZW (совместимый с MOBI6)',outputPdf:'PDF',outputKfx:'KFX (встроенный)',convertButton:'Конвертировать и скачать',convertHelp:'Книги конвертируются локально в браузере. Файлы не загружаются на сервер.',noticeTitle:'Локальная конвертация',notice:'Поддерживаемые форматы обрабатываются на вашем устройстве с помощью JavaScript и WebAssembly. Книги не отправляются на сервер конвертации.',footer:'Native-движок конвертации · Открытый код',convertRunning:'Конвертация выбранных книг…',convertNoFiles:'Сначала выберите одну или несколько книг.',convertDone:'Конвертация завершена',convertFailed:'Ошибка конвертации',auditButton:'Проверить EPUB локально',repairButton:'Применить выбранные исправления и скачать',auditHelp:'Проверка EPUB, исправление и повторная проверка выполняются локально в браузере.',auditRunning:'Проверка EPUB…',auditNoFiles:'Сначала выберите один или несколько EPUB-файлов.',auditDone:'Проверка ресурсов EPUB завершена',auditFailed:'Ошибка проверки EPUB',verifyButton:'Повторно проверить исправленный EPUB',serverUnavailable:'Локальная конвертация в браузере доступна. Сервер конвертации не требуется.',serverReady:'Локальный движок конвертации готов',wasmUnavailable:'Не удалось загрузить модуль WebAssembly проверки форматов.',serverError:'Ошибка локальной операции'}
};
Object.assign(translations.en,{previewSplit:'Preview chapter split',previewRunning:'Analyzing chapter structure…',previewDone:'Chapter split preview',previewNoFiles:'Select a book first.',previewFailed:'Chapter preview failed',serverOnlyOptions:'Cleanup and ZIP compression are available locally; advanced native conversions require a self-hosted server',preset:'Preset',presetBalanced:'Balanced',presetX4:'Xteink X4/X4 Pro',presetX3:'Xteink X3',presetArchive:'Archive',presetCompact:'Compact',presetCustom:'Custom',outputCompression:'EPUB compression',compressionStandard:'Standard',compressionMaximum:'Maximum',compressionFast:'Fast',booksStep:'01 · Books',queueTitle:'Choose books',queueEmpty:'No books added yet. Drop files here or browse to begin.',outputStep:'02 · Output',convertTitle:'Convert books',workflowAria:'Output and settings',outputAzw8:'AZW8 (native KF8)',settingsDevice:'Device & preset',settingsImages:'Image processing',settingsStructure:'Chapters & structure',settingsPreservation:'Preserve content',settingsFormats:'Cleanup & format options',settingsEngine:'Conversion engine',booksCount:n=>`${n} book${n===1?'':'s'}`});
Object.assign(translations.ru,{previewSplit:'Предпросмотр разделения глав',previewRunning:'Анализ структуры книги…',previewDone:'Предпросмотр разделения глав',previewNoFiles:'Сначала выберите книгу.',previewFailed:'Не удалось подготовить предпросмотр',serverOnlyOptions:'Очистка и сжатие ZIP доступны локально; расширенные нативные форматы требуют собственного сервера',preset:'Профиль обработки',presetBalanced:'Сбалансированный',presetX4:'Xteink X4/X4 Pro',presetX3:'Xteink X3',presetArchive:'Архив',presetCompact:'Компактный',presetCustom:'Настраиваемый',outputCompression:'Сжатие EPUB',compressionStandard:'Стандартное',compressionMaximum:'Максимальное',compressionFast:'Быстрое',booksStep:'01 · Книги',queueTitle:'Выберите книги',queueEmpty:'Пока нет книг. Перетащите файлы сюда или нажмите, чтобы выбрать.',outputStep:'02 · Результат',convertTitle:'Конвертация',workflowAria:'Результат и настройки',outputAzw8:'AZW8 (встроенный KF8)',settingsDevice:'Профиль и устройство',settingsImages:'Обработка изображений',settingsStructure:'Главы и структура',settingsPreservation:'Сохранение элементов книги',settingsFormats:'Очистка и параметры форматов',settingsEngine:'Движок конвертации',booksCount:n=>`Книг: ${n}`});
Object.assign(translations.en,{serverKeyLabel:'Server API key',serverConnect:'Connect',serverDisconnect:'Disconnect',serverKeyInvalid:'Invalid API key or connection failed.',serverKeyHttps:'Use HTTPS to enter an API key.'});
Object.assign(translations.ru,{serverKeyLabel:'Ключ API сервера',serverConnect:'Подключить',serverDisconnect:'Отключить',serverKeyInvalid:'Неверный ключ API или ошибка подключения.',serverKeyHttps:'Для ввода ключа API требуется HTTPS.'});
function languagePreference(){return localStorage.getItem('einkxt-language')||'auto';}
function resolvedLanguage(){const p=languagePreference();if(p==='ru'||p==='en')return p;return(navigator.languages?.[0]||navigator.language||'en').toLowerCase().startsWith('ru')?'ru':'en';}
function t(){return translations[resolvedLanguage()];}
function applyLanguage(){
 const lang=resolvedLanguage(),dict=t();document.documentElement.lang=lang;
 libraryUi.labels();
 dropzone.setAttribute('aria-label',lang==='ru'?'Выбрать файлы книг':'Select ebook files');
 document.querySelectorAll('[data-i18n]').forEach(el=>{const value=dict[el.dataset.i18n];if(typeof value!=='string')return;
  if(el.id==='headline'){const parts=value.split('\n');el.replaceChildren(document.createTextNode(parts[0]||''),document.createElement('br'));const em=document.createElement('em');em.textContent=parts.slice(1).join('\n');el.append(em);}else el.textContent=value;});
 document.querySelectorAll('[data-i18n-aria-label]').forEach(el=>{const value=dict[el.dataset.i18nAriaLabel];if(typeof value==='string')el.setAttribute('aria-label',value);});
 $('#language-flag').textContent=languagePreference()==='ru'?'🇷🇺':languagePreference()==='en'?'🇬🇧':'🌐';
 languageButton.setAttribute('aria-label',dict.languageLabel);
 // Refresh runtime-owned copy as well as static labels. Do not call showFiles()
 // here: that resets EPUB audit/repair state when the user only changes language.
 const savedIndicator=$('#settings-saved');
 if(savedIndicator.textContent.trim())savedIndicator.textContent=dict.saved;
 if(chooseOutputFolderButton){chooseOutputFolderButton.textContent=selectedOutputDirectory?dict.outputFolderSelected:dict.chooseOutputFolder;}
 if(outputFolderStatus&&selectedOutputDirectory)outputFolderStatus.textContent=dict.outputFolderSelected;
 if(clearOutputFolderButton)clearOutputFolderButton.textContent=dict.clearOutputFolder;
 refreshBackend();
 refreshAuthMessage();
 if(queueCount)queueCount.textContent=dict.booksCount(selectedFiles.length);
 if(selectedFiles.length){
  list.setAttribute('aria-label',dict.selected(selectedFiles.length));
  list.querySelectorAll('button.file-remove').forEach(button=>{const file=selectedFiles[Number(button.dataset.fileIndex)];if(file){button.setAttribute('aria-label',dict.removeFile+': '+file.name);button.title=dict.removeFile;}});
  list.querySelectorAll('button.file-inspect').forEach(button=>{
   const file=selectedFiles[Number(button.dataset.fileIndex)];
   const label=button.classList.contains('file-metadata')?dict.editMetadata:dict.inspectImages;
   button.textContent=label;
   if(file)button.setAttribute('aria-label',label+' · '+file.name);
  });
  refreshConvertButton(selectedFiles);
 }
}
languageButton.addEventListener('click',()=>{languageMenu.hidden=!languageMenu.hidden;languageButton.setAttribute('aria-expanded',String(!languageMenu.hidden));});
languageChoices.forEach(button=>button.addEventListener('click',()=>{localStorage.setItem('einkxt-language',button.dataset.language);languageMenu.hidden=true;languageButton.setAttribute('aria-expanded','false');applyLanguage();}));
document.addEventListener('click',event=>{if(!event.target.closest('.language-picker')){languageMenu.hidden=true;languageButton.setAttribute('aria-expanded','false');}});
function refreshImageControls(){
 const grayscale=$('#gray').checked;
 const optimize=$('#optimize').checked;
 $('#optimize-cover').disabled=!optimize;$('#optimize-interior').disabled=!optimize;
 for(const id of ['image-brightness','image-contrast','image-whitening'])$('#'+id).disabled=!optimize;
 $('#image-gray-levels').disabled=!grayscale;
 $('#image-dither').disabled=!grayscale||$('#image-gray-levels').value==='256';
}
function tonalValue(id){
 const input=$('#'+id), value=input.valueAsNumber;
 if(!Number.isFinite(value))return tonalDefaults[id];
 const bounded=Math.min(Number(input.max),Math.max(Number(input.min),value));
 return id==='image-whitening'?Math.round(bounded):bounded;
}
function loadSettings(){
 let saved={};
 try{saved=JSON.parse(localStorage.getItem('einkxt-conversion-settings')||'{}')??{};}catch{}
 if(Object.keys(saved).length&&!Object.hasOwn(saved,'preset'))saved.preset='custom';
 if(['x4_classic','x4_pro','crosspoint'].includes(saved.profile))saved.profile='x4';
 if(!Object.hasOwn(saved,'image-dither')&&saved['atkinson-dither']===true)saved['image-dither']='atkinson';
 for(const id of settingsIds){
  const element=$('#'+id),value=saved[id]??defaults[id];
  if(element.type==='checkbox')element.checked=Boolean(value);
  else element.value=value;
  if(Object.hasOwn(tonalDefaults,id)){
   if(element.type==='number')element.value=tonalValue(id);
   else if(element.selectedIndex<0)element.value=tonalDefaults[id];
  }
 }
 if($('#image-preset').selectedIndex<0)$('#image-preset').value='custom';
 applyImagePreset($('#image-preset').value);
 refreshImageControls();
}
function saveSettings(){const values={};settingsIds.forEach(id=>{const el=$('#'+id);values[id]=el.type==='checkbox'?el.checked:el.value;});localStorage.setItem('einkxt-conversion-settings',JSON.stringify(values));$('#settings-saved').textContent=t().saved;}
const deviceProfiles={
 generic:{'max-side':1200,quality:84,optimize:false,gray:false,'preserve-metadata':true,'preserve-styles':true,'preserve-links':true,'preserve-footnotes':true,'preserve-cover':true,'embed-fonts':false,'rebuild-toc':true},
 x4:{'max-side':800,quality:88,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 xteink_x3:{'max-side':792,quality:86,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 metalio_eink4:{'max-side':800,quality:88,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 metalio_eink4_plus:{'max-side':1216,quality:90,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 kobo_clara_bw:{'max-side':1448,quality:90,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 pocketbook_era:{'max-side':1680,quality:90,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true},
 kindle_paperwhite:{'max-side':1648,quality:88,optimize:true,gray:false,'preserve-metadata':true,'preserve-cover':true,'preserve-links':true,'rebuild-toc':true}
};
function setControls(values){
 Object.entries(values).forEach(([id,value])=>{
  const element=$('#'+id);
  if(element.type==='checkbox')element.checked=Boolean(value);
  else element.value=String(value);
 });
}
function applyImagePreset(name){
 const preset=imagePresets[name];
 if(preset)setControls({...tonalDefaults,...preset});
}
function applyDeviceProfile(profile){
 const preset=deviceProfiles[profile];
 if(!preset)return;
 const explicitImagePreset=$('#image-preset').value!=='custom';
 if(explicitImagePreset){
  const {optimize,gray,...deviceSettings}=preset;
  setControls(deviceSettings);
 }else{
  setControls({...preset,'image-gray-levels':'','image-dither':'none'});
 }
 refreshImageControls();
}
const balancedPreset={profile:'generic','image-preset':'custom',cleanup:true,optimize:false,'max-side':1200,quality:84,gray:false,...tonalDefaults,'preserve-metadata':true,'preserve-styles':true,'preserve-links':true,'preserve-footnotes':true,'preserve-cover':true,'embed-fonts':false,'rebuild-toc':true,'output-compression':'standard'};
const conversionPresets={
 balanced:{...balancedPreset},
 eink_x4:{...balancedPreset,profile:'x4',optimize:true,'max-side':800,quality:88},
 xteink_x3:{...balancedPreset,profile:'xteink_x3',optimize:true,'max-side':792,quality:86},
 archive:{...balancedPreset,cleanup:false,'embed-fonts':true},
 compact:{...balancedPreset,optimize:true,'max-side':1000,quality:75}
};
function applyConversionPreset(name){
 const values=conversionPresets[name];
 if(values)setControls(values);
 refreshImageControls();
}
settingsIds.forEach(id=>$('#'+id).addEventListener('change',()=>{
 if(id==='gray'&&$('#gray').checked)$('#optimize').checked=true;
 if(Object.hasOwn(tonalDefaults,id)&&$('#'+id).type==='number')$('#'+id).value=tonalValue(id);
 if(id==='preset')applyConversionPreset($('#preset').value);
 else if(id==='profile'){applyDeviceProfile($('#profile').value);$('#preset').value='custom';}
 else if(id==='image-preset'){
  applyImagePreset($('#image-preset').value);
  $('#preset').value='custom';
 }else if(id==='gray'||id==='optimize'||Object.hasOwn(tonalDefaults,id)){
  $('#image-preset').value='custom';
  $('#preset').value='custom';
 }else if(id!=='backend'){
  if(Object.hasOwn(deviceProfiles,$('#profile').value))$('#profile').value='custom';
  $('#preset').value='custom';
 }
 refreshImageControls();
 saveSettings();refreshConvertButton();
}));
$('#reset-settings').addEventListener('click',()=>{localStorage.removeItem('einkxt-conversion-settings');loadSettings();saveSettings();refreshConvertButton();});
function refreshBackend(){backendReady=wasmCore!==null;$('#cleanup').disabled=!backendReady&&!serverAvailable;$('#output-compression').disabled=!backendReady&&!serverAvailable;$('#server-options-help').hidden=backendReady||serverAvailable;backendFormats=new Set(['epub2','epub3','kepub','fb2','fb2zip','fb3','fb3zip','txt','md','docx','odt','rtf','html','pdf','mobi','azw','azw3','azw8']);backendControl.hidden=!serverAvailable||serverBackends.size<2;backendSelect.disabled=!serverAvailable||serverBackends.size<2;for(const option of backendSelect.options){const available=serverBackends.has(option.value);option.hidden=!available;option.disabled=!available;}if(serverAvailable&&!serverBackends.has(backendSelect.value))backendSelect.value='native';apiStatus.textContent=serverAvailable?(resolvedLanguage()==='ru'?'Подключен собственный сервер конвертации':'Self-hosted conversion server connected'):backendReady?t().serverReady:t().wasmUnavailable;apiStatus.classList.toggle('connected',serverAvailable||backendReady);auditButton.disabled=!backendReady;refreshConvertButton();}
function inputCode(file){const ext=inputExtension(file.name);if(ext==='.fb2.zip'||ext==='.fbz')return inputCodes.fb2;if(ext==='.fb3'||ext==='.fb3.zip')return inputCodes.fb3;if(ext==='.kepub.epub'||ext==='.kepub')return inputCodes.kepub;if(ext==='.epub2'||ext==='.epub3')return inputCodes.epub;const key=ext.startsWith('.')?ext.slice(1):ext;return Object.hasOwn(inputCodes,key)?inputCodes[key]:null;}
function refreshConvertButton(files=selectedFiles){const chosen=Array.from(files||[]);let valid=chosen.length>0;if(valid)valid=chosen.every(file=>{const ext=inputExtension(file.name),code=inputCode(file),kfxRoute=ext==='.kfx'||outputSelect.value==='kfx';if(!supportedInput(file))return false;if(kfxRoute&&backendSelect.value!=='native')return false;const localRoute=code!==null&&backendReady&&backendFormats.has(outputSelect.value)&&wasmCore.supports_input(code)===1&&wasmCore.conversion_route(code,outputCodes[outputSelect.value])===1;const remoteRoute=serverAvailable&&serverFormats.has(outputSelect.value)&&(serverInputExtensions.size===0||serverInputExtensions.has(ext));return localRoute||remoteRoute;});convertButton.disabled=!valid;}
outputSelect.addEventListener('change',()=>refreshConvertButton());
function syncInputFiles(){const transfer=new DataTransfer();selectedFiles.forEach(file=>transfer.items.add(file));input.files=transfer.files;}
function showFiles(files){const incoming=Array.from(files||[]),rejected=incoming.filter(file=>!supportedInput(file));selectedFiles=incoming.filter(supportedInput);syncInputFiles();clearFilesButton.hidden=selectedFiles.length===0;const fileArray=selectedFiles;selectedEpubs=fileArray.filter(file=>/\.(?:epub|kepub)(?:\.epub)?$/i.test(file.name));epubTools.hidden=selectedEpubs.length===0;lastAudit=[];lastRepaired=[];repairButton.disabled=true;verifyButton.disabled=true;auditReport.hidden=true;repairChoices.replaceChildren();repairChoices.hidden=true;
 list.replaceChildren();queueCount.textContent=t().booksCount(fileArray.length);if(!fileArray.length){const empty=document.createElement('p');empty.className='queue-empty';empty.dataset.i18n='queueEmpty';empty.textContent=t().queueEmpty;list.append(empty);}fileArray.forEach((file,index)=>{const row=document.createElement('div');row.className='file-item';const name=document.createElement('span');name.textContent=fileRelativeDirectory(file)?fileRelativeDirectory(file)+'/'+file.name:file.name;const size=document.createElement('small');size.textContent=(file.size/1048576).toFixed(2)+' MB';const remove=document.createElement('button');remove.type='button';remove.className='file-remove';remove.dataset.fileIndex=String(index);remove.setAttribute('aria-label',t().removeFile+': '+file.name);remove.title=t().removeFile;remove.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 3v7m4-7v7"/></svg>';row.append(name,size);
 if(inputExtension(file.name)!=='.kfx'||serverImagePreview){
  const inspect=document.createElement('button');
  inspect.type='button';inspect.className='file-inspect';inspect.dataset.fileIndex=String(index);
  inspect.textContent=t().inspectImages;inspect.setAttribute('aria-label',t().inspectImages+' · '+file.name);
  row.append(inspect);
 }
 if(localInputExtensions.has(inputExtension(file.name))||serverMetadata&&serverInputExtensions.has(inputExtension(file.name))){
  const metadata=document.createElement('button');
  metadata.type='button';metadata.className='file-inspect file-metadata';
  metadata.dataset.fileIndex=String(index);
  metadata.textContent=t().editMetadata;metadata.setAttribute('aria-label',t().editMetadata+' · '+file.name);
  row.append(metadata);
 }
 row.append(remove);list.append(row);});
 list.setAttribute('aria-label',t().selected(fileArray.length));refreshConvertButton(fileArray);if(rejected.length){convertReport.hidden=false;convertReport.textContent=(resolvedLanguage()==='ru'?'Пропущено неподдерживаемых файлов: ':'Skipped unsupported files: ')+rejected.length;}}
const imagePreview=$('#image-preview');
const imageName=$('#image-preview-name'),imageStatus=$('#image-preview-status'),coverStatus=$('#image-preview-cover-status');
const prevImage=$('#image-preview-prev'),nextImage=$('#image-preview-next');
const useImageAsCover=$('#image-preview-use-cover'),removeBookCover=$('#image-preview-remove-cover'),resetCoverEdit=$('#image-preview-reset-cover');
const previewPanes={
 original:[$('#image-preview-original'),$('#image-preview-original-size')],
 processed:[$('#image-preview-processed'),$('#image-preview-processed-size')]
};
const imagePreviewTypes=new Set(['image/png','image/jpeg']);
const coverOutputFormats=new Set(['epub2','epub3','kepub','fb2','fb2zip','fb3','fb3zip','mobi','azw','azw3','azw8']);
let imageInventory=[],imageIndex=0,previewRevision=0,previewOptions=null,previewFile=null,previewSourceFile=null,previewRequest=null;
const coverEdits=new WeakMap();
const imageOptimizationEdits=new WeakMap();
const imageOptimizeToggle=$('#image-preview-optimize');
const bytesLabel=count=>new Intl.NumberFormat(resolvedLanguage()).format(count)+' '+t().imageBytes;
function resetPreviewPanes(){
 for(const [image,details] of Object.values(previewPanes)){
  if(image.hasAttribute('src'))URL.revokeObjectURL(image.src);
  image.removeAttribute('src');
  image.hidden=true;
  details.textContent='';
 }
}
async function showPreviewImage(pane,blob,revision){
 if(revision!==previewRevision)return;
 const [image,details]=previewPanes[pane];
 image.src=URL.createObjectURL(blob);
 await image.decode();
 if(revision!==previewRevision)return;
 image.hidden=false;
 details.textContent=image.naturalWidth+' × '+image.naturalHeight+' · '+bytesLabel(blob.size);
}
async function requestNativePreview(formFields={}){
 const form=new FormData();
 form.append('file',previewFile,previewFile.name);
 form.append('options',JSON.stringify(previewOptions));
 for(const [key,value] of Object.entries(formFields))form.append(key,String(value));
 const response=await serverApi.request('/api/book-images',{method:'POST',body:form,signal:previewRequest.signal});
 if(!response.ok){
  throw new Error(await handleServerFailure(response));
 }
 return response;
}
async function renderImagePreview(){
 const revision=++previewRevision;
 previewRequest?.abort();
 previewRequest=new AbortController();
 resetPreviewPanes();
 prevImage.disabled=imageIndex===0;
 nextImage.disabled=imageIndex+1>=imageInventory.length;
 const asset=imageInventory[imageIndex];
 if(!asset){
  useImageAsCover.disabled=true;
  removeBookCover.disabled=true;
  const edit=coverEdits.get(previewSourceFile);
  resetCoverEdit.disabled=!edit;
  coverStatus.textContent=edit?.action==='remove'?t().coverRemoved:'';
  imageStatus.textContent=t().previewEmpty;
  return;
 }
 const name=asset.cover?t().coverImage:asset.path;
 imageName.textContent=(imageIndex+1)+' / '+imageInventory.length+' · '+name;
 const coverEdit=coverEdits.get(previewSourceFile)||{};
 const editBlocked=previewFile&&backendSelect.value==='calibre';
 const outputBlocked=!coverOutputFormats.has(outputSelect.value);
 useImageAsCover.disabled=!asset.path||Boolean(editBlocked)||outputBlocked;
 removeBookCover.disabled=Boolean(editBlocked)||outputBlocked;
 resetCoverEdit.disabled=!coverEdit.action||Boolean(editBlocked);
 coverStatus.textContent=editBlocked?t().coverEditNativeOnly:outputBlocked?t().coverEditOutputOnly:coverEdit.action==='remove'?t().coverRemoved:coverEdit.action==='set'?t().coverChanged:'';
 const exclusions=imageOptimizationEdits.get(previewSourceFile)||new Set();
 const assetKey=asset.path||'@cover';
 imageOptimizeToggle.checked=!exclusions.has(assetKey);
 const scopeEnabled=asset.cover?previewOptions.optimize_cover_images!==false:previewOptions.optimize_interior_images!==false;
 imageOptimizeToggle.disabled=!previewOptions.optimize_images||!scopeEnabled;
 const type=asset.media.toLowerCase().split(';')[0].trim();
 if(!imagePreviewTypes.has(type)){
  imageStatus.textContent=t().previewUnsupported+' '+asset.media+' · '+bytesLabel(asset.data?.byteLength??asset.size_bytes);
  return;
 }
 imageStatus.textContent=t().previewLoading;
 try{
  const original=previewFile
   ?await (await requestNativePreview({index:asset.index})).blob()
   :new Blob([asset.data],{type});
  await showPreviewImage('original',original,revision);
  if(revision!==previewRevision)return;
  if(!previewOptions.optimize_images||!scopeEnabled){
   imageStatus.textContent=t().previewDisabled;
   return;
  }
  if(exclusions.has(assetKey)){imageStatus.textContent=t().imageSkipped;return;}
  let processed;
  if(previewFile){
   processed=await (await requestNativePreview({index:asset.index,processed:true})).blob();
  }else{
   const result=await optimizeBrowserImage(asset.data,type,previewOptions);
   processed=new Blob([result.data],{type:result.media});
  }
  await showPreviewImage('processed',processed,revision);
  if(revision===previewRevision)imageStatus.textContent='';
 }catch(error){
  if(revision===previewRevision)imageStatus.textContent=t().previewError+' · '+error.message;
 }
}
async function openImagePreview(file){
 const revision=++previewRevision;
 previewOptions=optionsPayload();
 previewSourceFile=file;
 previewOptions.image_optimization_exclusions=[...(imageOptimizationEdits.get(file)||[])];
 const useNative=serverImagePreview&&serverFormats.has(outputSelect.value)&&serverInputExtensions.has(inputExtension(file.name));
 previewFile=useNative?file:null;
 if(useNative&&backendSelect.value==='calibre')previewOptions.optimize_images=false;
 previewRequest?.abort();
 previewRequest=new AbortController();
 imageIndex=0;
 imageInventory=[];
 resetPreviewPanes();
 imageName.textContent=file.name;
 imageStatus.textContent=t().previewLoading;
 coverStatus.textContent='';
 useImageAsCover.disabled=removeBookCover.disabled=true;
 prevImage.disabled=nextImage.disabled=true;
 imagePreview.showModal();
 try{
  const images=useNative
   ?(await (await requestNativePreview()).json()).images.map(item=>({...item,media:item.media_type}))
   :await inspectBookImages(file,previewOptions);
  if(revision!==previewRevision)return;
  imageInventory=images;
  await renderImagePreview();
 }catch(error){
  if(revision===previewRevision)imageStatus.textContent=t().previewError+' · '+error.message;
 }
}
useImageAsCover.addEventListener('click',()=>{const asset=imageInventory[imageIndex];if(!asset?.path||!previewSourceFile)return;coverEdits.set(previewSourceFile,{action:'set',path:asset.path});coverStatus.textContent=t().coverChanged;resetCoverEdit.disabled=false;});
removeBookCover.addEventListener('click',()=>{if(!previewSourceFile)return;coverEdits.set(previewSourceFile,{action:'remove'});coverStatus.textContent=t().coverRemoved;resetCoverEdit.disabled=false;});
resetCoverEdit.addEventListener('click',()=>{if(!previewSourceFile)return;coverEdits.delete(previewSourceFile);coverStatus.textContent=t().coverReset;resetCoverEdit.disabled=true;});
imageOptimizeToggle.addEventListener('change',()=>{const asset=imageInventory[imageIndex];if(!asset||!previewSourceFile)return;const exclusions=new Set(imageOptimizationEdits.get(previewSourceFile)||[]),key=asset.path||'@cover';if(imageOptimizeToggle.checked)exclusions.delete(key);else exclusions.add(key);if(exclusions.size)imageOptimizationEdits.set(previewSourceFile,exclusions);else imageOptimizationEdits.delete(previewSourceFile);previewOptions.image_optimization_exclusions=[...exclusions];if(previewFile)renderImagePreview();});
outputSelect.addEventListener('change',()=>{if(imagePreview.open)renderImagePreview();});
prevImage.addEventListener('click',()=>{imageIndex--;renderImagePreview();});
nextImage.addEventListener('click',()=>{imageIndex++;renderImagePreview();});
imagePreview.addEventListener('close',()=>{
 previewRevision++;
 previewRequest?.abort();
 previewRequest=null;
 previewFile=null;
 previewSourceFile=null;
 imageInventory=[];
 previewOptions=null;
 resetPreviewPanes();
});
const metadataDialog=$('#metadata-editor');
const metadataFields=$('#metadata-fields'),metadataStatus=$('#metadata-status'),metadataApply=$('#metadata-apply');
const metadataEdits=new WeakMap();
const metadataLabels={
 title:'metadataTitle',authors:'metadataAuthors',language:'metadataLanguage',
 series:'metadataSeries',series_index:'metadataSeriesIndex',subjects:'metadataSubjects',
 description:'metadataDescription',publisher:'metadataPublisher',date:'metadataDate',
 identifiers:'metadataIdentifiers'
};
const metadataLists=new Set(['authors','subjects','identifiers']);
const nativeMetadataFormats=new Set(['epub2','epub3','kepub','fb2','fb2zip','fb3','fb3zip','mobi','azw','azw3','azw8']);
let metadataFile=null,metadataRequest=null;
function supportsMetadataOutput(){
 if(!nativeMetadataFormats.has(outputSelect.value))return false;
 if(serverAvailable&&serverFormats.has(outputSelect.value)&&backendSelect.value==='calibre')return false;
 return true;
}
function renderMetadataFields(source,edits){
 for(const [field,label] of Object.entries(metadataLabels)){
  const row=document.createElement('div'),selectLabel=document.createElement('label');
  const select=document.createElement('input');
  select.type='checkbox';
  select.checked=Object.hasOwn(edits,field);
  const multi=metadataLists.has(field)||field==='description';
  const editor=document.createElement(multi?'textarea':'input');
  editor.name=field;
  editor.setAttribute('aria-label',t()[label]);
  editor.disabled=!select.checked;
  if(multi)editor.rows=2;
  editor.maxLength=field==='description'||metadataLists.has(field)?20000:2048;
  const value=select.checked?edits[field]:source[field];
  editor.value=Array.isArray(value)?value.join('\n'):(value??'');
  select.addEventListener('change',()=>{editor.disabled=!select.checked;});
  selectLabel.append(select,t()[label]);
  row.className='metadata-field';
  row.append(selectLabel,editor);
  metadataFields.append(row);
 }
}
async function openMetadataEditor(file){
 metadataFile=file;
 const request=new AbortController();
 metadataRequest=request;
 metadataFields.replaceChildren();
 metadataStatus.textContent=t().metadataLoading;
 metadataApply.disabled=true;
 metadataDialog.showModal();
 try{
  let metadata;
  if(serverMetadata&&serverInputExtensions.has(inputExtension(file.name))){
   const form=new FormData();
   form.append('file',file,file.name);
   form.append('options',JSON.stringify(optionsPayload()));
   const response=await serverApi.request('/api/book-metadata',{method:'POST',body:form,signal:request.signal});
   if(!response.ok)throw new Error(await handleServerFailure(response));
   const result=await response.json();
   metadata=result.metadata;
  }else{
   metadata=await inspectBookMetadata(file,optionsPayload());
  }
  if(metadataRequest!==request)return;
  renderMetadataFields(metadata,metadataEdits.get(file)||{});
  metadataApply.disabled=false;
  metadataStatus.textContent='';
 }catch(error){
  if(metadataRequest===request)metadataStatus.textContent=t().metadataError+' · '+error.message;
 }
}
$('#metadata-form').addEventListener('submit',event=>{
 if(event.submitter?.value==='cancel')return;
 event.preventDefault();
 if(!metadataFile||metadataApply.disabled)return;
 const edits={};
 for(const [field,value] of new FormData(event.currentTarget)){
  edits[field]=metadataLists.has(field)?value.split(/\r?\n/).map(line=>line.trim()).filter(Boolean):value.trim();
 }
 if(Object.keys(edits).length)metadataEdits.set(metadataFile,edits);
 else metadataEdits.delete(metadataFile);
 metadataDialog.close();
});
metadataDialog.addEventListener('close',()=>{
 metadataRequest?.abort();
 metadataRequest=null;
 metadataFile=null;
 metadataFields.replaceChildren();
});
list.addEventListener('click',event=>{
 const button=event.target.closest('button.file-inspect');
 if(!button)return;
 const file=selectedFiles[Number(button.dataset.fileIndex)];
 if(!file)return;
 if(button.classList.contains('file-metadata'))openMetadataEditor(file);
 else openImagePreview(file);
});
list.addEventListener('click',event=>{const button=event.target.closest('button.file-remove');if(!button)return;const index=Number(button.dataset.fileIndex);if(!Number.isInteger(index)||index<0||index>=selectedFiles.length)return;selectedFiles.splice(index,1);showFiles(selectedFiles);const nextButton=list.querySelectorAll('button.file-remove')[Math.min(index,selectedFiles.length-1)];if(nextButton)nextButton.focus();else dropzone.focus();});
dropzone.addEventListener('click',event=>{if(event.target===input)return;input.value='';input.click();});
dropzone.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();input.value='';input.click();}});
input.addEventListener('change',()=>showFiles(input.files));
 addFolderButton.addEventListener('click',()=>{folderInput.value='';folderInput.click();});
 clearFilesButton.addEventListener('click',()=>{showFiles([]);input.value='';folderInput.value='';dropzone.focus();});
 folderInput.addEventListener('change',()=>{const supported=Array.from(folderInput.files||[]).filter(supportedInput);if(!supported.length){convertReport.hidden=false;convertReport.textContent=t().folderNoSupportedFiles;folderInput.value='';return;}const additions=supported.map(file=>{const parts=(file.webkitRelativePath||file.name).split(/[\\/]+/).filter(Boolean);const fileName=parts.pop()||file.name;const relativeDirectory=parts.length>1?parts.slice(1).join('/'):'';const imported=new File([file],fileName,{type:file.type,lastModified:file.lastModified});fileRelativePaths.set(imported,relativeDirectory);return imported;});const seen=new Set(selectedFiles.map(fileQueueIdentity));showFiles([...selectedFiles,...additions.filter(file=>!seen.has(fileQueueIdentity(file)))]);;folderInput.value='';});
for(const eventName of ['dragenter','dragover'])dropzone.addEventListener(eventName,event=>{event.preventDefault();dropzone.classList.add('drag');});
for(const eventName of ['dragleave','drop'])dropzone.addEventListener(eventName,event=>{event.preventDefault();dropzone.classList.remove('drag');});
dropzone.addEventListener('drop',event=>showFiles(event.dataTransfer.files));
function downloadBlob(blob,filename){
 if(window.AndroidDownload){
  return new Promise(async(resolve,reject)=>{
   let id;
   try{
    id=window.AndroidDownload.beginFile(filename,blob.type||'application/octet-stream');
    const pending=window.__androidDownloadPending||(window.__androidDownloadPending=new Map());
    const timer=setTimeout(()=>{pending.delete(id);window.AndroidDownload.abortFile(id);reject(new Error('Android save dialog timed out'));},10*60*1000);
    pending.set(id,{resolve,reject,timer});
    const bytes=new Uint8Array(await blob.arrayBuffer()),chunkSize=48*1024;
    for(let offset=0;offset<bytes.length;offset+=chunkSize){const chunk=bytes.subarray(offset,Math.min(offset+chunkSize,bytes.length));let binary='';for(let i=0;i<chunk.length;i+=0x8000)binary+=String.fromCharCode(...chunk.subarray(i,Math.min(i+0x8000,chunk.length)));window.AndroidDownload.appendFileChunk(id,btoa(binary));}
    window.AndroidDownload.finishFile(id);
   }catch(error){if(id){window.AndroidDownload.abortFile(id);const pending=window.__androidDownloadPending?.get(id);if(pending){clearTimeout(pending.timer);window.__androidDownloadPending.delete(id);}}reject(error);}
  });
 }
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
 return Promise.resolve();
}
window.onAndroidDownloadFinished=(id,success)=>{
 const pending=window.__androidDownloadPending?.get(id);if(!pending)return;
 clearTimeout(pending.timer);window.__androidDownloadPending.delete(id);
 if(success)pending.resolve();else pending.reject(new Error('Saving the converted file was cancelled or failed.'));
};
function safeOutputFileName(name){
 const leaf=String(name||'converted-book').split(/[\\/]/).pop().replace(/[\x00-\x1f\x7f]/g,'_').trim();
 return leaf&&leaf!=='.'&&leaf!=='..'?leaf:'converted-book';
}
async function uniqueDirectoryFileName(directory,requested){
 const safe=safeOutputFileName(requested),dot=safe.lastIndexOf('.'),stem=dot>0?safe.slice(0,dot):safe,ext=dot>0?safe.slice(dot):'';
 for(let index=1;index<=1000;index++){
  const candidate=index===1?safe:stem+' ('+index+')'+ext;
  try{await directory.getFileHandle(candidate);}
  catch(error){if(error&&error.name==='NotFoundError')return candidate;throw error;}
 }
 throw new Error('Too many files with the same output name.');
}
function outputStorageError(error){
 const ru=resolvedLanguage()==='ru';
 if(error?.name==='QuotaExceededError')return new Error(ru?'Недостаточно места в папке назначения. Освободите место и повторите попытку.':'Not enough space in the output folder. Free space and try again.');
 if(error?.name==='NotAllowedError'||error?.name==='SecurityError')return new Error(ru?'Нет доступа к папке назначения. Выберите папку снова.':'Output folder access was denied. Select the folder again.');
 return error;
}
async function saveBlobToDirectory(directory,blob,filename,relativeDirectory=''){
 let targetDirectory=directory;
 for(const part of relativeDirectory.split('/').filter(Boolean)){const safePart=safeOutputFileName(part);if(safePart==='.'||safePart==='..')throw new Error('Invalid output subfolder name.');targetDirectory=await targetDirectory.getDirectoryHandle(safePart,{create:true});}
 const uniqueName=await uniqueDirectoryFileName(targetDirectory,filename);
 const handle=await targetDirectory.getFileHandle(uniqueName,{create:true});
 const writable=await handle.createWritable();
 try{await writable.write(blob);await writable.close();}
 catch(error){try{await writable.abort();}catch{}throw error;}
 return uniqueName;
}
if(chooseOutputFolderButton){
 if(typeof window.showDirectoryPicker!=='function'||window.AndroidDownload)chooseOutputFolderButton.hidden=true;
 chooseOutputFolderButton.addEventListener('click',async()=>{
  if(typeof window.showDirectoryPicker!=='function'){outputFolderStatus.textContent=t().outputFolderUnavailable;return;}
  try{
   const handle=await window.showDirectoryPicker({mode:'readwrite'});
   selectedOutputDirectory=handle;
   chooseOutputFolderButton.textContent=t().outputFolderSelected;
   clearOutputFolderButton.hidden=false;
   outputFolderStatus.textContent=t().outputFolderSelected;
  }catch(error){
   if(error?.name==='AbortError')return;
   outputFolderStatus.textContent=t().outputFolderUnavailable+' '+(error?.message||'');
  }
 });
 clearOutputFolderButton.addEventListener('click',()=>{
  selectedOutputDirectory=null;
  chooseOutputFolderButton.textContent=t().chooseOutputFolder;
  clearOutputFolderButton.hidden=true;
  outputFolderStatus.textContent='';
 });
}
function optionsPayload(){return {cleanup:$('#cleanup').checked,output_compression:$('#output-compression').value,repair_resources:$('#repair-resources').checked,image_profile:$('#profile').value,image_max_side:Number($('#max-side').value),jpeg_quality:Number($('#quality').value),optimize_images:$('#optimize').checked,optimize_cover_images:$('#optimize-cover').checked,optimize_interior_images:$('#optimize-interior').checked,image_grayscale:$('#gray').checked,image_brightness:tonalValue('image-brightness'),image_contrast:tonalValue('image-contrast'),image_whiten_background:tonalValue('image-whitening'),image_gray_levels:Number($('#image-gray-levels').value)||null,image_dither:$('#image-dither').value,atkinson_dither:$('#image-dither').value==='atkinson',split_chapters:$('#split-enabled').checked,preserve_metadata:$('#preserve-metadata').checked,preserve_styles:$('#preserve-styles').checked,preserve_internal_links:$('#preserve-links').checked,preserve_footnotes:$('#preserve-footnotes').checked,preserve_cover:$('#preserve-cover').checked,embed_fonts:$('#embed-fonts').checked,rebuild_toc:$('#rebuild-toc').checked,split_target_kb:Number($('#split').value),long_section_threshold_words:Number($('#long-section-threshold').value),suggest_chapter_splits:$('#suggest-chapter-splits').checked,paragraph_detection:$('#paragraphs').value,pdf_page_size:$('#pdf-page-size').value,pdf_searchable:$('#pdf-searchable').checked,pdf_ocr_mode:$('#pdf-ocr-mode').value,pdf_ocr_language:$('#pdf-ocr-languages').value,pdf_ocr_dpi:Number($('#pdf-ocr-dpi').value),txt_encoding:$('#txt-encoding').value,txt_line_mode:$('#txt-line-mode').value};}
async function convertOne(file){let result;const imageExclusions=[...(imageOptimizationEdits.get(file)||[])];if(imageExclusions.length&&backendSelect.value==='calibre')throw new Error(t().imageEditNativeOnly);const metadataOverride=metadataEdits.get(file)||{},coverOverride=coverEdits.get(file)||{},hasMetadataEdits=Object.keys(metadataOverride).length>0,hasCoverEdit=Object.keys(coverOverride).length>0;if(hasCoverEdit&&backendSelect.value==='calibre')throw new Error(t().coverEditNativeOnly);const nativeCoverRoute=!hasCoverEdit||serverImagePreview&&serverBackends.has('native');const forceBrowserSearchablePdf=outputSelect.value==='pdf'&&$('#pdf-searchable').checked&&/\.pdf$/i.test(file.name);if(!forceBrowserSearchablePdf&&serverAvailable&&serverFormats.has(outputSelect.value)&&nativeCoverRoute&&(!hasMetadataEdits||serverMetadata&&backendSelect.value!=='calibre')){const form=new FormData(),serverOptions=optionsPayload();delete serverOptions.pdf_searchable;form.append('file',file,file.name);form.append('output_format',outputSelect.value);form.append('options',JSON.stringify({...serverOptions,metadata_overrides:metadataOverride,cover_override:coverOverride,image_optimization_exclusions:imageExclusions}));form.append('backend',serverBackends.has(backendSelect.value)?backendSelect.value:'native');const response=await serverApi.request('/api/convert',{method:'POST',body:form});if(!response.ok)throw new Error(await handleServerFailure(response));const disposition=response.headers.get('content-disposition')||'',match=disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i);const filename=match?decodeURIComponent(match[1]||match[2]):file.name.replace(/\.[^.]+$/,'')+'.'+({epub2:'epub',epub3:'epub',kepub:'kepub.epub',fb2:'fb2',fb2zip:'fb2.zip',fb3:'fb3',fb3zip:'fb3.zip',txt:'txt',md:'md',mobi:'mobi',azw:'azw',azw3:'azw3',azw8:'azw8',pdf:'pdf',kfx:'kfx'}[outputSelect.value]||outputSelect.value);result={blob:await response.blob(),filename};}else{result=await convertBook(file,outputSelect.value,{...optionsPayload(),metadata_overrides:metadataOverride,cover_override:coverOverride,image_optimization_exclusions:imageExclusions,onProgress:progress=>{convertReport.textContent=t().convertRunning+'\n'+file.name+'\n'+t().pdfOcrProgress(progress);}});}const relativeDirectory=fileRelativeDirectory(file);if(selectedOutputDirectory){try{const savedName=await saveBlobToDirectory(selectedOutputDirectory,result.blob,result.filename,relativeDirectory);convertReport.textContent+='\n'+t().outputFolderSaved+': '+(relativeDirectory?relativeDirectory+'/':'')+savedName;}catch(error){if(error?.name==='QuotaExceededError'||error?.name==='NotAllowedError'||error?.name==='SecurityError'||relativeDirectory)throw outputStorageError(error);await downloadBlob(result.blob,result.filename);convertReport.textContent+='\n'+t().outputFolderSaveFallback+': '+result.filename;}}else await downloadBlob(result.blob,result.filename);try{await libraryUi.saveResult(result.blob,result.filename);}catch(_){convertReport.textContent+='\n'+(resolvedLanguage()==='ru'?'Файл сохранён, но копию в библиотеке создать не удалось.':'File saved, but library copy failed.');}if(result.structure?.long_sections?.length&&optionsPayload().suggest_chapter_splits){const ru=resolvedLanguage()==='ru';convertReport.textContent+='\n'+(ru?'\nДлинные главы — проверьте возможность разделения:':'\nLong chapters — review possible split points:')+'\n'+result.structure.long_sections.map(x=>'• '+(x.title||(ru?'Без названия':'Untitled'))+': '+x.words+' '+(ru?'слов':'words')+(x.candidates?.length?'\n  '+(ru?'Возможные места разделения: ':'Possible split points: ')+x.candidates.join('; '):'')).join('\n');}}
previewButton.addEventListener('click',async()=>{if(!selectedFiles.length){convertReport.hidden=false;convertReport.textContent=t().previewNoFiles;return;}previewButton.disabled=true;convertReport.hidden=false;convertReport.textContent=t().previewRunning;const ru=resolvedLanguage()==='ru';try{const reports=[];for(const file of selectedFiles){if(file.name.toLowerCase().endsWith('.kfx'))throw new Error(ru?'Предпросмотр KFX пока недоступен в браузере; сама конвертация выполняется через сервер.':'KFX preview is not available in the browser; conversion itself is available through the server.');const result=await previewChapterSplit(file,optionsPayload());const splits=result.proposed_splits||[],entries=result.chapter_entries||[],long=result.long_sections||[],issues=(result.issues||[]).filter(x=>x.kind==='long-section'||x.kind==='missing-heading'),structureSplits=result.split_proposals||[];const lines=[file.name,t().previewDone,(ru?'Глав: ':'Chapters: ')+result.chapter_count,(ru?'Заголовков верхнего уровня: ':'Top-level headings: ')+(result.heading_count??0),(ru?'Структурных узлов: ':'Structure nodes: ')+(result.section_count??0),(ru?'Предлагаемых разделений по размеру: ':'Size-based split points: ')+splits.length];if(entries.length)lines.push('',ru?'Структура глав:':'Chapter outline:',...entries.map((x,i)=>(i+1)+'. '+(x.title||(ru?'Без названия':'Untitled'))+' — ~'+(x.estimated_text_bytes/1024).toFixed(1)+' KB'+(x.exceeds_target?(ru?' (выше целевого размера; внутренняя обрезка не выполняется)':' (over target; no internal cut)'):'')));if(splits.length)lines.push(...splits.map(x=>'• '+(x.chapter||(ru?'Без названия':'Untitled'))+' → '+(ru?'перед «':'before “')+x.before+(ru?'»':'”')+' ('+Math.round(x.bytes_before/1024)+' KB)'));if(issues.length)lines.push('',ru?'Предупреждения структуры:':'Structure warnings:',...issues.map(x=>'• '+x.kind+' · '+x.location+': '+x.message));if(structureSplits.length)lines.push('',ru?'Предложения по разделению длинных узлов:':'Long-section split proposals:',...structureSplits.map(x=>'• '+x.title+' (~'+x.estimated_words+' '+(ru?'слов':'words')+'): '+(x.boundary_titles.length?x.boundary_titles.join('; '):x.reason)));if(long.length)lines.push('',ru?'Длинные главы:':'Long chapters:',...long.map(x=>'• '+(x.title||(ru?'Без названия':'Untitled'))+': '+x.words+' '+(ru?'слов':'words')+(x.candidates?.length?' — '+x.candidates.join('; '):'')));if(!splits.length&&!long.length&&!issues.length)lines.push(ru?'Проблем структуры и подходящих мест для разделения не найдено.':'No structural warnings or suitable split points found.');reports.push(lines.join('\n'));}convertReport.textContent=reports.join('\n\n'+'='.repeat(40)+'\n\n');}catch(error){convertReport.textContent=t().previewFailed+': '+error.message;}finally{previewButton.disabled=false;}});
convertButton.addEventListener('click',async()=>{
 if(!selectedFiles.length){convertReport.textContent=t().convertNoFiles;return;}
 if(selectedFiles.some(file=>fileRelativeDirectory(file))&&!selectedOutputDirectory){convertReport.hidden=false;convertReport.textContent=resolvedLanguage()==='ru'?'Выберите папку назначения, чтобы сохранить структуру подпапок.':'Choose an output folder to preserve the subfolder structure.';return;}
 if(!supportsMetadataOutput()&&selectedFiles.some(file=>metadataEdits.has(file))){convertReport.hidden=false;convertReport.textContent=t().metadataOutput;return;}
 const files=selectedFiles.slice(),failures=[];let attempted=0;
 convertButton.disabled=true;convertReport.hidden=false;convertReport.textContent=t().convertRunning;
 try{
  for(const file of files){
   attempted++;
   const label=(fileRelativeDirectory(file)?fileRelativeDirectory(file)+'/':'')+file.name;
   convertReport.textContent+='\n'+label;
   try{await convertOne(file);}
   catch(error){
    window.__lastConversionErrorStack=error?.stack||String(error);
    failures.push({label,message:error?.message||String(error)});
    if(serverAuthRejected)break;
   }
  }
  if(failures.length){
   const ru=resolvedLanguage()==='ru';
   convertReport.textContent+='\n'+(ru?'Успешно: ':'Succeeded: ')+(attempted-failures.length)+'/'+files.length;
   if(attempted<files.length)convertReport.textContent+='\n'+(ru?'Остались в очереди: ':'Remaining in queue: ')+(files.length-attempted);
   for(const failure of failures)convertReport.textContent+='\n'+t().convertFailed+': '+failure.label+' — '+failure.message;
  }else convertReport.textContent+='\n'+t().convertDone;
 }finally{refreshConvertButton();}
});
function renderAudit(name,report){const ru=resolvedLanguage()==='ru',nav=report.navigation||{footnotes:0,orphan_footnotes:[],missing_backlinks:[],broken_backlinks:[],issues:[]},lines=[name,t().auditDone,(ru?'Проверено ссылок: ':'References checked: ')+report.checked,(ru?'Отсутствует: ':'Missing: ')+report.missing.length,(ru?'В manifest отсутствует: ':'Missing manifest resources: ')+report.missing_manifest.length,(ru?'Уникальные исправления: ':'Unique repair suggestions: ')+report.unique_repairs.length,(ru?'Неоднозначные совпадения: ':'Ambiguous repair suggestions: ')+report.ambiguous_repairs.length,(ru?'Сносок: ':'Footnotes: ')+nav.footnotes,(ru?'Сиротских сносок: ':'Orphan footnotes: ')+nav.orphan_footnotes.length,(ru?'Без обратных ссылок: ':'Missing backlinks: ')+nav.missing_backlinks.length,(ru?'Некорректных обратных ссылок: ':'Broken backlinks: ')+nav.broken_backlinks.length];if(report.unique_repairs.length)lines.push('',ru?'Однозначные исправления:':'Unique repairs:',...report.unique_repairs.map(x=>x.source+': '+x.target+' → '+x.replacement));if(report.ambiguous_repairs.length)lines.push('',ru?'Неоднозначные совпадения:':'Ambiguous matches:',...report.ambiguous_repairs.map(x=>x.source+': '+x.target+' → '+(x.candidates||[]).join(', ')));if(nav.issues.length)lines.push('',ru?'Проблемы навигации и сносок:':'Navigation and footnote issues:',...nav.issues.map(x=>x.kind+': '+x.source+(x.target?' → '+x.target:'')+' — '+x.message));if(report.missing_manifest.length)lines.push('',...report.missing_manifest);return lines.join('\n');}
function renderRepairChoices(){repairChoices.replaceChildren();let count=0;lastAudit.forEach((entry,fileIndex)=>entry.report.ambiguous_repairs.forEach((issue,repairIndex)=>{count++;const label=document.createElement('label'),select=document.createElement('select'),skip=document.createElement('option');label.className='repair-choice';label.append(document.createTextNode(entry.file.name+' — '+issue.target));skip.value='';skip.textContent=resolvedLanguage()==='ru'?'Пропустить':'Skip';select.append(skip);for(const candidate of issue.candidates){const option=document.createElement('option');option.value=candidate;option.textContent=candidate;select.append(option);}select.dataset.fileIndex=String(fileIndex);select.dataset.repairIndex=String(repairIndex);label.append(select);repairChoices.append(label);}));repairChoices.hidden=count===0;}
auditButton.addEventListener('click',async()=>{if(!selectedEpubs.length)return;auditButton.disabled=true;repairButton.disabled=true;verifyButton.disabled=true;auditReport.hidden=false;auditReport.textContent=t().auditRunning;lastAudit=[];lastRepaired=[];repairChoices.replaceChildren();repairChoices.hidden=true;try{for(const file of selectedEpubs)lastAudit.push({file,report:await auditEpub(file)});auditReport.textContent=lastAudit.map(x=>renderAudit(x.file.name,x.report)).join('\n\n'+'='.repeat(50)+'\n\n');renderRepairChoices();repairButton.disabled=!lastAudit.some(x=>x.report.unique_repairs.length>0||x.report.ambiguous_repairs.length>0);}catch(error){auditReport.textContent=t().auditFailed+': '+error.message;}finally{auditButton.disabled=false;}});
repairButton.addEventListener('click',async()=>{if(!lastAudit.length)return;repairButton.disabled=true;verifyButton.disabled=true;lastRepaired=[];try{for(let fileIndex=0;fileIndex<lastAudit.length;fileIndex++){const item=lastAudit[fileIndex],approvals=[...repairChoices.querySelectorAll('select[data-file-index="'+fileIndex+'"]')].filter(select=>select.value).map(select=>{const issue=item.report.ambiguous_repairs[Number(select.dataset.repairIndex)];return{source:issue.source,target:issue.target,kind:issue.kind,attribute:issue.attribute,candidate:select.value};});if(!item.report.unique_repairs.length&&!approvals.length)continue;const blob=await repairEpub(item.file,approvals),name=item.file.name.replace(/\.epub$/i,'')+'_repaired.epub',repaired=new File([blob],name,{type:'application/epub+zip'});lastRepaired.push(repaired);await downloadBlob(blob,name);}if(!lastRepaired.length)throw Error(resolvedLanguage()==='ru'?'Не выбрано ни одного исправления.':'No repairs were selected.');auditReport.textContent+='\n\n'+(resolvedLanguage()==='ru'?'Исправленных файлов: ':'Repaired files: ')+lastRepaired.length+'\n'+(resolvedLanguage()==='ru'?'Копии скачаны.':'Repaired copies downloaded.');verifyButton.disabled=false;}catch(error){auditReport.textContent+='\n\n'+t().auditFailed+': '+error.message;}finally{repairButton.disabled=false;}});
verifyButton.addEventListener('click',async()=>{if(!lastRepaired.length)return;verifyButton.disabled=true;try{const results=[];for(const file of lastRepaired){const report=await verifyEpub(file);results.push(renderAudit(file.name,report)+'\n\n'+(report.zip_crc_verified?'ZIP CRC: OK':'ZIP CRC: failed'));}auditReport.textContent=results.join('\n\n'+'='.repeat(50)+'\n\n');}catch(error){auditReport.textContent=t().auditFailed+': '+error.message;}finally{verifyButton.disabled=false;}});
const authForm=$('#server-auth'),keyInput=$('#server-key'),connectButton=$('#server-connect'),disconnectButton=$('#server-disconnect'),authStatus=$('#server-auth-status');
let authMessage='',connectionAttempt=0,serverAuthRejected=false;
function refreshAuthMessage(){authStatus.textContent=authMessage?t()[authMessage]:'';}
async function handleServerFailure(response){
 if(response.status===401){
  serverAuthRejected=true;++connectionAttempt;serverApi.clearKey();serverAvailable=false;serverImagePreview=false;serverMetadata=false;
  serverFormats=new Set();serverInputExtensions=new Set();serverBackends=new Set(['native']);
  authForm.hidden=false;keyInput.value='';keyInput.parentElement.hidden=false;
  connectButton.hidden=false;disconnectButton.hidden=true;
  authMessage='serverKeyInvalid';refreshAuthMessage();refreshBackend();
 }
 return serverFailure(response,resolvedLanguage());
}
async function connectServer(){
 const attempt=++connectionAttempt;
 serverAvailable=false;serverImagePreview=false;serverMetadata=false;
 serverFormats=new Set();serverInputExtensions=new Set();serverBackends=new Set(['native']);
 try{
  const response=await serverApi.request('/api/health',{cache:'no-store'});
  if(attempt!==connectionAttempt)return false;
  if(response.status===401){authForm.hidden=false;if(!serverApi.canUseKey){authMessage='serverKeyHttps';refreshAuthMessage();}return false;}
  if(!response.ok)return false;
  const health=await response.json();
  if(health.status!=='ok')return false;
  const formatsResponse=await serverApi.request('/api/formats',{cache:'no-store'});
  if(!formatsResponse.ok)return false;
  const payload=await formatsResponse.json();
  if(attempt!==connectionAttempt)return false;
  compareWebAndServerVersion(health.version);
  serverFormats=new Set((payload.formats||[]).map(item=>item.id));
  serverInputExtensions=new Set((payload.input_extensions||[]).map(value=>String(value).toLowerCase()));
  serverBackends=new Set(Array.isArray(payload.available_backends)?payload.available_backends:['native']);
  serverAvailable=serverFormats.size>0;
  if(serverAvailable)serverAuthRejected=false;
  serverImagePreview=serverAvailable&&health.features?.book_images===true;
  serverMetadata=serverAvailable&&health.features?.book_metadata===true;
  refreshKfxFeature(kfxConfigured&&health.features?.kfx===true&&serverFormats.has('kfx'));
  return serverAvailable;
 }catch{return false;}
 finally{if(attempt===connectionAttempt)refreshBackend();}
}
authForm.addEventListener('submit',async event=>{
 event.preventDefault();
 if(!serverApi.canUseKey){authMessage='serverKeyHttps';refreshAuthMessage();return;}
 connectButton.disabled=true;
 try{
  serverApi.setKey(keyInput.value);keyInput.value='';
  const connected=await connectServer();
  if(connected){authMessage='';keyInput.parentElement.hidden=true;connectButton.hidden=true;disconnectButton.hidden=false;}
  else{serverApi.clearKey();authMessage='serverKeyInvalid';}
 }catch{serverApi.clearKey();keyInput.value='';authMessage='serverKeyInvalid';}
 finally{connectButton.disabled=false;refreshAuthMessage();}
});
disconnectButton.addEventListener('click',()=>{
 ++connectionAttempt;serverAuthRejected=false;serverApi.clearKey();keyInput.value='';keyInput.parentElement.hidden=false;
 connectButton.hidden=false;disconnectButton.hidden=true;authMessage='';refreshAuthMessage();
 connectServer();
});
const libraryUi=setupBookLibrary({language:resolvedLanguage,selectedFiles:()=>selectedFiles.slice(),supportedInput,
 addToQueue:file=>showFiles([...selectedFiles,file]),inspect:inspectLibraryBook,
 readText:async file=>(await convertBook(file,'txt',{pdf_ocr_mode:'off'})).blob.text()});
loadSettings();applyLanguage();
loadWebVersion();
connectServer();
(async()=>{try{const response=await fetch(new URL('wasm/format_core.wasm.b64?v=4.681.0',document.baseURI));if(!response.ok)throw new Error('WASM fetch failed');const bytes=Uint8Array.from(atob((await response.text()).trim()),c=>c.charCodeAt(0));const {instance}=await WebAssembly.instantiate(bytes);wasmCore=instance.exports;if(!wasmCore.supports_input||!wasmCore.conversion_route)throw new Error('WASM ABI mismatch');refreshBackend();}catch(error){apiStatus.textContent=t().wasmUnavailable+': '+error.message;convertReport.hidden=false;convertReport.textContent=t().wasmUnavailable+': '+error.message;}})();
