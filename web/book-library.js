/** Browser-local library. Book payloads are never stored in localStorage. */
const DB_NAME = 'einkxt-book-library';
const STORE = 'books';
const MAX_BOOK_BYTES = 128 * 1024 * 1024;

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, {keyPath: 'id'});
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    request.onblocked = () => reject(new Error('Library database is blocked'));
  });
}

async function transaction(mode, action) {
  const db = await openDatabase();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, mode);
      const request = action(tx.objectStore(STORE));
      tx.oncomplete = () => resolve(request.result);
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error || new Error('Library operation aborted'));
    });
  } finally { db.close(); }
}

export const browserLibrary = {
  async list() {
    // Read metadata without pulling all Blob data into JS memory. IndexedDB
    // returns immutable Blob handles, which remain unloaded until read.
    return (await transaction('readonly', store => store.getAll()))
      .sort((a, b) => b.added_at - a.added_at);
  },
  async add(file, metadata = {}) {
    if (!file?.name || file.size <= 0 || file.size > MAX_BOOK_BYTES) throw new Error('Invalid book size or name');
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', await file.arrayBuffer()));
    const id = file.name + ':' + [...digest].map(n => n.toString(16).padStart(2, '0')).join('');
    const book = {schema: 1, id, name: file.name, size: file.size, title: metadata.title || file.name,
      author: Array.isArray(metadata.authors) ? metadata.authors.join('; ') : '',
      added_at: Date.now(), position: 0, blob: file, cover: metadata.cover || null};
    // An atomic add prevents a duplicate from overwriting reading progress.
    try { await transaction('readwrite', store => store.add(book)); }
    catch (error) {
      if (error?.name !== 'ConstraintError') throw error;
      return await transaction('readonly', store => store.get(id));
    }
    return book;
  },
  async position(book, position) {
    if (!Number.isSafeInteger(position) || position < 0) throw new Error('Invalid reading position');
    const db = await openDatabase();
    try {
      await new Promise((resolve, reject) => {
        const tx = db.transaction(STORE, 'readwrite'), store = tx.objectStore(STORE);
        const request = store.get(book.id);
        request.onsuccess = () => {
          if (!request.result) { tx.abort(); return; }
          store.put({...request.result, position});
        };
        tx.oncomplete = resolve;
        tx.onabort = () => reject(tx.error || new Error('Book no longer exists'));
        tx.onerror = () => reject(tx.error);
      });
    } finally { db.close(); }
  },
  async remove(id) { await transaction('readwrite', store => store.delete(id)); },
};

export function splitReaderText(text) {
  const result = [];
  let part = '', length = 0;
  for (const scalar of text) {
    part += scalar;
    length++;
    if (length >= 4000 || (length >= 1800 && scalar === '\n')) {
      result.push(part); part = ''; length = 0;
    }
  }
  if (length || !result.length) result.push(part);
  return result;
}

export function setupBookLibrary({language, selectedFiles, supportedInput, addToQueue, inspect, readText}) {
  const byId = id => document.getElementById(id);
  const dialog = byId('book-library'), reader = byId('library-reader'),
    status = byId('library-status'), rows = byId('library-books'), query = byId('library-search'),
    sort = byId('library-sort'), fileInput = byId('library-import'), auto = byId('library-auto'),
    readerText = byId('library-reader-text'), readerStatus = byId('library-reader-status');
  const tr = (ru, en) => language() === 'ru' ? ru : en;
  let books = [], active = null, parts = [], position = 0, busy = false, grid = true;
  const coverUrls = [];
  function labels() {
    const pairs = {'open-library':['Библиотека','Library'],'library-title':['Библиотека','Library'],
      'library-add':['Добавить книги','Import books'],'library-add-queue':['Из очереди','From queue'],
      'library-auto-label':['Добавлять результаты в библиотеку','Add conversion results to library'],
      'library-close':['Закрыть','Close'],'library-sort-recent':['Недавние','Recent'],
      'library-sort-title':['Название','Title'],'library-sort-author':['Автор','Author'],
      'library-reader-close':['Закрыть','Close'],'library-previous':['Назад','Previous'],
      'library-next':['Далее','Next'],'library-font-label':['Размер шрифта','Font size'],
      'library-section-label':['Раздел','Section'],'library-jump':['Перейти','Go']};
    byId('library-layout').textContent = grid ? tr('Список','List') : tr('Сетка','Grid');
    for (const [id, value] of Object.entries(pairs)) byId(id).textContent = tr(...value);
    query.placeholder = tr('Название или автор', 'Title or author');
    query.setAttribute('aria-label', query.placeholder);
    sort.setAttribute('aria-label', tr('Сортировка','Sort'));
    render();
  }
  function button(label, fn) {
    const element = document.createElement('button');
    element.type = 'button'; element.textContent = label;
    element.disabled = busy; element.addEventListener('click', fn);
    return element;
  }
  function render() {
    const q = query.value.trim().toLowerCase();
    const filtered = books.filter(b => [b.name,b.title,b.author].join(' ').toLowerCase().includes(q));
    if (sort.value === 'title' || sort.value === 'author') filtered.sort((a,b) => a[sort.value].localeCompare(b[sort.value]));
    while (coverUrls.length) URL.revokeObjectURL(coverUrls.pop());
    rows.classList.toggle('library-grid', grid);
    rows.replaceChildren();
    for (const book of filtered) {
      const item = document.createElement('li'), info = document.createElement('div'), title = document.createElement('strong'), detail = document.createElement('small');
      title.textContent = book.title; detail.textContent = [book.author,book.name,book.position ? tr('Продолжить чтение','Continue reading') : ''].filter(Boolean).join(' · ');
      info.append(title,detail);
      const cover = document.createElement('div'); cover.className = 'library-cover';
      if (book.cover instanceof Blob && ['image/jpeg','image/png'].includes(book.cover.type) && book.cover.size<=256*1024) {
        const image = document.createElement('img'); image.alt = '';
        image.loading='lazy'; image.src = URL.createObjectURL(book.cover); coverUrls.push(image.src); cover.append(image);
      } else { cover.textContent = book.name.split('.').pop().toUpperCase(); }
      const actions = document.createElement('div'); actions.className = 'library-actions';
      actions.append(button(tr('Читать','Read'), () => run(() => openReader(book))),
        button(tr('Конвертировать','Convert'), () => { addToQueue(toFile(book)); dialog.close(); }),
        button(tr('Удалить копию','Remove copy'), () => {
          if (confirm(tr('Удалить копию из библиотеки?','Remove this library copy?')))
            run(async () => { await browserLibrary.remove(book.id); await refresh(); });
        }));
      item.append(cover,info,actions); rows.append(item);
    }
    if (!filtered.length) { const empty = document.createElement('li');
      empty.textContent = q ? tr('Ничего не найдено','No matching books') : tr('Добавьте книги для чтения без интернета.','Import books to read offline.'); rows.append(empty); }
    byId('library-add').disabled = byId('library-add-queue').disabled = busy;
  }
  function toFile(book) { return new File([book.blob],book.name,{type:book.blob.type}); }
  async function refresh() { books = await browserLibrary.list(); render(); }
  async function run(fn) {
    if (busy) return;
    busy = true; status.textContent = ''; render();
    try { await fn(); }
    catch (_) { status.textContent = tr('Не удалось выполнить операцию. Проверьте формат и свободное место.','Operation failed. Check the format and available storage.'); }
    finally { busy = false; render(); }
  }
  async function add(file) {
    let metadata = {};
    try { metadata = await inspect(file); } catch (_) { /* Preserve original even without metadata. */ }
    return browserLibrary.add(file, metadata);
  }
  async function importFiles(files) {
    let failed = 0;
    for (const file of files) {
      if (!supportedInput(file)) { failed++; continue; }
      try { await add(file); } catch (_) { failed++; }
    }
    await refresh();
    if (failed) status.textContent = tr('Не удалось добавить книг: ','Could not import books: ') + failed;
  }
  async function openReader(book) {
    const text = await readText(toFile(book));
    parts = splitReaderText(text); active = book; position = Math.min(book.position, parts.length - 1);
    byId('library-reader-title').textContent = book.title;
    readerStatus.textContent = '';
    showPart(); reader.showModal();
  }
  function showPart() {
    readerText.textContent = parts[position];
    readerText.scrollTop = 0;
    byId('library-section').max = parts.length;
    byId('library-section').value = position + 1;
    byId('library-reader-progress').textContent = (position + 1) + ' / ' + parts.length;
    byId('library-previous').disabled = position === 0;
    byId('library-next').disabled = position === parts.length - 1;
  }
  let moving = false;
  async function go(next) {
    if (moving || !active) return;
    if (!Number.isInteger(next) || next === position || next < 0 || next >= parts.length) return;
    readerStatus.textContent = "";
    moving = true;
    try { await browserLibrary.position(active,next); position = next; showPart(); }
    catch (_) { readerStatus.textContent = tr('Не удалось сохранить позицию.','Could not save reading position.'); }
    finally { moving = false; byId('library-section').value = position + 1; }
  }
  auto.checked = localStorage.getItem('einkxt-library-auto') === 'true';
  auto.addEventListener('change', () => localStorage.setItem('einkxt-library-auto', String(auto.checked)));
  byId('open-library').addEventListener('click', () => { labels(); dialog.showModal(); run(refresh); });
  byId('library-close').addEventListener('click', () => dialog.close());
  byId('library-add').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => { const files = [...fileInput.files]; fileInput.value = ''; run(() => importFiles(files)); });
  byId('library-add-queue').addEventListener('click', () => run(() => importFiles(selectedFiles())));
  byId('library-layout').addEventListener('click', () => {grid=!grid; labels();});
  dialog.addEventListener('close', () => {while(coverUrls.length) URL.revokeObjectURL(coverUrls.pop());});
  query.addEventListener('input', render); sort.addEventListener('change', render);
  byId('library-reader-close').addEventListener('click', () => reader.close());
  reader.addEventListener('close', () => run(refresh));
  byId('library-previous').addEventListener('click', () => go(position - 1));
  byId('library-next').addEventListener('click', () => go(position + 1));
  byId('library-jump').addEventListener('click', () => {
    const section = byId('library-section');
    if (section.reportValidity()) go(Number(section.value) - 1);
  });
  const font = byId('library-font');
  font.addEventListener('change', () => {
    if (font.reportValidity() && font.value !== '') readerText.style.fontSize = font.value + 'px';
  });
  labels();
  return {labels, async saveResult(blob, name) {
    if (auto.checked) await add(new File([blob],name,{type:blob.type}));
  }};
}
