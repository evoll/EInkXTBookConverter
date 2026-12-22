/* Add a selectable, invisible OCR layer to a source PDF without replacing its pages. */
const MAX_INPUT_BYTES=256*1024*1024,MAX_PAGES=20000,MAX_OCR_PAGES=1000,MAX_OCR_PIXELS=20000000,MAX_TEXT_CHARS=16000000;
const distance=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1]);
let pdfLibPromise=null;
async function loadPdfLibrary(){
 if(window.PDFLib?.PDFDocument&&window.fontkit)return window.PDFLib;
 if(!pdfLibPromise)pdfLibPromise=(async()=>{
  const load=(path,global)=>new Promise((resolve,reject)=>{
   if(window[global]){resolve();return;}
   const script=document.createElement('script');
   script.src=new URL(path,import.meta.url).href;
   script.async=true;
   script.onload=resolve;
   script.onerror=()=>reject(Error('Could not load bundled PDF asset: '+path));
   document.head.append(script);
  });
  await load('./vendor/pdf-lib/pdf-lib.min.js','PDFLib');
  await load('./vendor/pdf-lib/fontkit.umd.min.js','fontkit');
  if(!window.PDFLib?.PDFDocument||!window.fontkit)throw Error('The bundled PDF editing engine is unavailable.');
  return window.PDFLib;
 })().catch(error=>{pdfLibPromise=null;throw error;});
 return pdfLibPromise;
}
async function loadPdfJs(){
 const localBase=new URL('./vendor/pdfjs/',import.meta.url);
 let assetBase=localBase,module;
 try{module=await import(new URL('build/pdf.mjs',localBase));}
 catch(localError){
  assetBase=new URL('https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/');
  try{module=await import(new URL('build/pdf.mjs',assetBase));}
  catch(remoteError){throw Error('PDF.js could not be loaded from bundled assets or the pinned CDN fallback. Local: '+localError.message+'; CDN: '+remoteError.message);}
 }
 module.GlobalWorkerOptions.workerSrc=new URL('build/pdf.worker.mjs',assetBase).href;
 module.GlobalWorkerOptions.cMapUrl=new URL('cmaps/',assetBase).href;
 module.GlobalWorkerOptions.cMapPacked=true;
 module.GlobalWorkerOptions.standardFontDataUrl=new URL('standard_fonts/',assetBase).href;
 module.GlobalWorkerOptions.wasmUrl=new URL('wasm/',assetBase).href;
 return module;
}
async function loadOcrWorker(language){
 if(!window.Tesseract?.createWorker){
  await new Promise((resolve,reject)=>{
   const script=document.createElement('script');
   script.src=new URL('./vendor/tesseract/tesseract.min.js',import.meta.url).href;
   script.async=true;
   script.onload=resolve;
   script.onerror=()=>reject(Error('Could not load the bundled OCR engine.'));
   document.head.append(script);
  });
 }
 if(!window.Tesseract?.createWorker)throw Error('The OCR engine loaded without a browser API.');
 return window.Tesseract.createWorker(language,1,{
  workerPath:new URL('./vendor/tesseract/worker.min.js',import.meta.url).href,
  corePath:new URL('./vendor/tesseract-core/',import.meta.url).href,
  langPath:new URL('./vendor/tessdata/',import.meta.url).href.replace(/\/$/,''),
  gzip:true,logger:()=>{}
 });
}
async function loadPdfFonts(pdfDoc){
 if(!window.fontkit)throw Error('The bundled Unicode PDF font engine is unavailable.');
 pdfDoc.registerFontkit(window.fontkit);
 const load=async file=>{
  const response=await fetch(new URL('./vendor/pdf-lib/'+file,import.meta.url));
  if(!response.ok)throw Error('Could not load the bundled PDF OCR font: '+file);
  return new Uint8Array(await response.arrayBuffer());
 };
 const unicode=await load('dejavu-sans.ttf');
 const font=await pdfDoc.embedFont(unicode,{subset:true});
 return{latin:font,cyrillic:font};
}
function splitFontRuns(text,fonts){
 const runs=[];
 for(const character of Array.from(text)){
  const useCyrillic=/\p{Script=Cyrillic}/u.test(character);
  const font=useCyrillic?fonts.cyrillic:fonts.latin;
  const previous=runs[runs.length-1];
  if(previous&&previous.font===font)previous.text+=character;
  else runs.push({font,text:character});
 }
 return runs;
}
export async function makeReflowedSearchablePdf(images,textPages,pageSize='A4'){
 const sizes={A4:[595,842],A5:[420,595],A6:[298,420],LETTER:[612,792],LEGAL:[612,1008]},[width,height]=sizes[pageSize]||sizes.A4;
 if(!Array.isArray(images)||!images.length||images.length!==textPages.length)throw Error('PDF page and text-layer counts do not match.');
 const PDFLib=await loadPdfLibrary(),doc=await PDFLib.PDFDocument.create(),fonts=await loadPdfFonts(doc);
 for(let i=0;i<images.length;i++){
  const page=doc.addPage([width,height]),image=await doc.embedJpg(images[i]);page.drawImage(image,{x:0,y:0,width,height});
  for(const line of textPages[i]){let x=Number(line.x)/2,y=Number(line.y)/2,size=Number(line.size)/2;if(!line.text||!Number.isFinite(x+y+size)||size<=0)continue;
   for(const run of splitFontRuns(line.text,fonts)){try{page.drawText(run.text,{x,y,size,font:run.font,opacity:0});x+=run.font.widthOfTextAtSize(run.text,size);}catch{}}
  }
 }
 return new Blob([await doc.save({useObjectStreams:false})],{type:'application/pdf'});
}
export async function makeSearchablePdf(file,opts={}){
 if(file.size>MAX_INPUT_BYTES)throw Error('PDF exceeds the 256 MiB browser limit.');
 const mode=opts.pdf_ocr_mode||'auto';
 if(!['auto','all'].includes(mode))throw Error('Searchable PDF output requires OCR mode auto or all.');
 const language=String(opts.pdf_ocr_language||'rus+eng').trim().toLowerCase();
 if(!['rus','eng','rus+eng'].includes(language))throw Error('The browser edition bundles Russian and English OCR models only.');
 const dpi=Math.max(150,Math.min(600,Number(opts.pdf_ocr_dpi)||300));
 const bytes=new Uint8Array(await file.arrayBuffer());
 const PDFLib=await loadPdfLibrary();
 opts.onProgress?.({phase:'loading'});
 const pdfjs=await loadPdfJs(),task=pdfjs.getDocument({data:bytes});
 let doc,worker,pdfDoc;
 try{
  doc=await task.promise;
  if(doc.numPages>MAX_PAGES)throw Error('PDF exceeds the 20,000-page browser safety limit.');
  pdfDoc=await PDFLib.PDFDocument.load(bytes,{ignoreEncryption:false,updateMetadata:false});
  const pages=pdfDoc.getPages();
  if(pages.length!==doc.numPages)throw Error('PDF page count changed while it was being opened.');
  let ocrPages=0,totalChars=0,searchableChars=0,fonts=null;
  for(let index=0;index<doc.numPages;index++){
   const sourcePage=await doc.getPage(index+1);
   let canvas=null;
   try{
    const content=await sourcePage.getTextContent();
    const selectable=content.items.map(item=>item.str||'').join(' ').trim();
    totalChars+=selectable.length;
    if(totalChars>MAX_TEXT_CHARS)throw Error('PDF extracted and OCR text exceeds the 16-million-character browser safety limit.');
    searchableChars+=selectable.replace(/\s/g,'').length;
    const wantsOcr=mode==='all'||selectable.replace(/\s/g,'').length<24;
    if(!wantsOcr)continue;
    if(++ocrPages>MAX_OCR_PAGES)throw Error('PDF OCR is limited to 1,000 pages per file.');
    if(!worker)worker=await loadOcrWorker(language);
    const rawViewport=sourcePage.getViewport({scale:dpi/72});
    const rawPixels=rawViewport.width*rawViewport.height;
    const scale=rawPixels>MAX_OCR_PIXELS?dpi/72*Math.sqrt(MAX_OCR_PIXELS/rawPixels):dpi/72;
    const viewport=sourcePage.getViewport({scale});
    canvas=document.createElement('canvas');
    const context=canvas.getContext('2d',{alpha:false});
    if(!context)throw Error('Could not create a canvas for PDF OCR.');
    canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
    if(canvas.width*canvas.height>MAX_OCR_PIXELS)throw Error('A PDF page exceeds the 20-megapixel OCR safety limit.');
    context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
    await sourcePage.render({canvasContext:context,viewport}).promise;
    opts.onProgress?.({phase:'recognizing',page:index+1,total:doc.numPages});
    const result=await worker.recognize(canvas);
    const recognized=String(result?.data?.text||'').trim();
    totalChars+=recognized.length;
    if(totalChars>MAX_TEXT_CHARS)throw Error('PDF extracted and OCR text exceeds the 16-million-character browser safety limit.');
    const words=Array.isArray(result?.data?.words)?result.data.words:[];
    if(words.length&&!fonts)fonts=await loadPdfFonts(pdfDoc);
    const targetPage=pages[index];
    for(const word of words){
     const text=String(word?.text||'').trim(),box=word?.bbox;
     if(!text||!box)continue;
     const left=Math.max(0,Math.min(canvas.width,Number(box.x0??box.left)));
     const right=Math.max(0,Math.min(canvas.width,Number(box.x1??box.right)));
     const top=Math.max(0,Math.min(canvas.height,Number(box.y0??box.top)));
     const bottom=Math.max(0,Math.min(canvas.height,Number(box.y1??box.bottom)));
     if(!(right>left&&bottom>top))continue;
     const baseline=viewport.convertToPdfPoint(left,bottom);
     const baselineEnd=viewport.convertToPdfPoint(right,bottom);
     const topStart=viewport.convertToPdfPoint(left,top);
     const boxWidth=distance(baseline,baselineEnd),boxHeight=distance(baseline,topStart);
     if(!(boxWidth>0&&boxHeight>0))continue;
     const angle=Math.atan2(baselineEnd[1]-baseline[1],baselineEnd[0]-baseline[0]);
     const runs=splitFontRuns(text,fonts);
     const widthAtOne=runs.reduce((sum,run)=>sum+run.font.widthOfTextAtSize(run.text,1),0);
     if(!(widthAtOne>0))continue;
     const size=Math.max(0.5,Math.min(boxHeight*0.82,boxWidth*0.96/widthAtOne));
     const rotation=PDFLib.degrees(angle*180/Math.PI);
     let x=baseline[0];
     for(const run of runs){
      targetPage.drawText(run.text,{x,y:baseline[1],size,font:run.font,rotate:rotation,opacity:0});
      x+=run.font.widthOfTextAtSize(run.text,size)*Math.cos(angle);
     }
    }
   }finally{
    if(canvas){canvas.width=0;canvas.height=0;}
    try{sourcePage.cleanup();}catch{}
   }
  }
  if(!searchableChars&&!totalChars)throw Error('No readable text was found in the PDF. Try another OCR language or a higher resolution.');
  const output=await pdfDoc.save({useObjectStreams:false});
  return new Blob([output],{type:'application/pdf'});
 }finally{
  if(worker)await worker.terminate().catch(()=>{});
  await task.destroy().catch(()=>{});
 }
}
