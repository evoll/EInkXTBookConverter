/* Local browser ebook conversion. No upload or API endpoint is used. */
const enc=new TextEncoder(),utf8=new TextDecoder();
const crcTable=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0;}return t;})();
const crc32=b=>{let c=0xffffffff;for(const x of b)c=crcTable[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0;};
const r16=(b,o)=>b[o]|b[o+1]<<8,r32=(b,o)=>(r16(b,o)+r16(b,o+2)*65536)>>>0;
const w16=(b,o,v)=>{b[o]=v&255;b[o+1]=v>>>8&255;},w32=(b,o,v)=>{w16(b,o,v);w16(b,o+2,v>>>16);};
const cleanPath=p=>{const a=[];for(const x of p.replace(/\\/g,'/').split('/')){if(!x||x==='.')continue;if(x==='..'){if(!a.length)throw Error('Path escapes package root');a.pop();}else a.push(x);}return a.join('/');};
const zipPath=p=>{if(p.startsWith('/')||p.includes('\\')||/^[a-z]:/i.test(p))throw Error('Unsafe absolute/backslash ZIP path');const parts=p.split('/');if(parts.some(x=>x==='..'))throw Error('ZIP path traversal is forbidden');return parts.filter(x=>x&&x!=='.').join('/');};
async function inflate(b){if(!('DecompressionStream'in globalThis))throw Error('This browser cannot decompress deflated ZIP entries.');return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());}
async function unzip(input){
 const b=input instanceof Uint8Array?input:new Uint8Array(await input.arrayBuffer());
 let e=-1;for(let i=Math.max(0,b.length-65557);i<=b.length-22;i++)if(r32(b,i)===0x06054b50)e=i;
 if(e<0)throw Error('Invalid ZIP: end directory not found');
 const disk=r16(b,e+4),cdDisk=r16(b,e+6),diskCount=r16(b,e+8),n=r16(b,e+10),cdSize=r32(b,e+12),off=r32(b,e+16),comment=r16(b,e+20);
 if(disk||cdDisk||diskCount!==n)throw Error('Multi-disk ZIP archives are unsupported');
 if(e+22+comment>b.length)throw Error('Truncated ZIP comment');
 if(n===65535||cdSize===0xffffffff||off===0xffffffff)throw Error('ZIP64 is not supported');
 if(n>10000||off+cdSize>e||off+cdSize>b.length)throw Error('ZIP directory bounds or entry count is invalid');
 const m=new Map(),ranges=[];let p=off,total=0;
 for(let i=0;i<n;i++){
  if(p+46>off+cdSize||r32(b,p)!==0x02014b50)throw Error('Invalid ZIP central directory');
  const flags=r16(b,p+8),method=r16(b,p+10),crc=r32(b,p+16),cs=r32(b,p+20),us=r32(b,p+24),nl=r16(b,p+28),el=r16(b,p+30),cl=r16(b,p+32),lo=r32(b,p+42);
  if(p+46+nl+el+cl>off+cdSize)throw Error('Truncated ZIP directory entry');
  if(flags&1)throw Error('Encrypted ZIP entries are unsupported');
  if(flags&~0x080e)throw Error('Unsupported ZIP general-purpose flags');
  if(method!==0&&method!==8)throw Error('Unsupported ZIP compression method '+method);
  if(us>134217728||cs>134217728)throw Error('ZIP member exceeds the 128 MiB browser limit');
  total+=us;if(total>536870912)throw Error('EPUB exceeds the 512 MiB expanded-size limit');
  if(us&&(!cs||us/cs>300))throw Error('ZIP member exceeds the 300:1 expansion-ratio limit');
  if(method===0&&cs!==us)throw Error('Stored ZIP entry has inconsistent sizes');
  const nameBytes=b.slice(p+46,p+46+nl),name=zipPath(new TextDecoder(flags&0x800?'utf-8':'utf-8').decode(nameBytes));
  if(!name||m.has(name))throw Error('Empty or duplicate normalized ZIP entry: '+name);
  if(lo+30>b.length||r32(b,lo)!==0x04034b50)throw Error('Invalid ZIP local header: '+name);
  const localFlags=r16(b,lo+6),localMethod=r16(b,lo+8),localNameLen=r16(b,lo+26),localExtraLen=r16(b,lo+28),localName=b.slice(lo+30,lo+30+localNameLen);
  if(localFlags!==flags||localMethod!==method||localNameLen!==nl||localName.some((v,j)=>v!==nameBytes[j]))throw Error('ZIP local/central header mismatch: '+name);
  const start=lo+30+localNameLen+localExtraLen,end=start+cs;
  if(start>b.length||end>off||end>b.length)throw Error('Truncated or overlapping ZIP data: '+name);
  const packed=b.slice(start,end),data=method===0?packed:await inflate(packed);
  if(data.length!==us||crc32(data)!==crc)throw Error('ZIP CRC/size verification failed: '+name);
  ranges.push([lo,end,name]);m.set(name,data);p+=46+nl+el+cl;
 }
 if(p!==off+cdSize)throw Error('ZIP central directory size mismatch');
 ranges.sort((x,y)=>x[0]-y[0]);for(let i=1;i<ranges.length;i++)if(ranges[i][0]<ranges[i-1][1])throw Error('Overlapping ZIP entries: '+ranges[i-1][2]+' and '+ranges[i][2]);
 return m;
}
function zip(entries){const locals=[],centrals=[];let offset=0;for(const [name,data0]of entries){const nb=enc.encode(cleanPath(name)),data=data0 instanceof Uint8Array?data0:enc.encode(data0),crc=crc32(data),l=new Uint8Array(30+nb.length+data.length);w32(l,0,0x04034b50);w16(l,4,20);w16(l,6,0x800);w32(l,14,crc);w32(l,18,data.length);w32(l,22,data.length);w16(l,26,nb.length);l.set(nb,30);l.set(data,30+nb.length);locals.push(l);const c=new Uint8Array(46+nb.length);w32(c,0,0x02014b50);w16(c,4,20);w16(c,6,20);w16(c,8,0x800);w32(c,16,crc);w32(c,20,data.length);w32(c,24,data.length);w16(c,28,nb.length);w32(c,42,offset);c.set(nb,46);centrals.push(c);offset+=l.length;}const cd=centrals.reduce((a,x)=>a+x.length,0),e=new Uint8Array(22);w32(e,0,0x06054b50);w16(e,8,entries.length);w16(e,10,entries.length);w32(e,12,cd);w32(e,16,offset);return new Blob([...locals,...centrals,e],{type:'application/epub+zip'});}
function xml(s){const d=new DOMParser().parseFromString(s,'application/xml');if(d.querySelector('parsererror'))throw Error('Malformed XML');return d;}
const nodes=(d,n)=>[...d.getElementsByTagName('*')].filter(x=>x.localName===n),node=(d,n)=>nodes(d,n)[0],val=(d,n)=>node(d,n)?.textContent.trim()||'';
const pathBase=p=>p.includes('/')?p.slice(0,p.lastIndexOf('/')):'';
function relativePath(from,to){const a=pathBase(from).split('/').filter(Boolean),b=to.split('/').filter(Boolean);while(a.length&&b.length&&a[0]===b[0]){a.shift();b.shift();}return [...a.map(()=> '..'),...b].join('/')||basenamePath(to);}
const basenamePath=p=>p.split('/').pop();
const pathResolve=(base,href)=>cleanPath((base?base+'/':'')+decodeURIComponent((href||'').split('#')[0].split('?')[0]));
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function sanitize(html){const d=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html');d.querySelectorAll('script,iframe,object,embed,form,base').forEach(x=>x.remove());for(const e of d.body.querySelectorAll('*'))for(const a of [...e.attributes])if(/^on/i.test(a.name)||((a.name==='src'||a.name==='href')&&/^\s*javascript:/i.test(a.value)))e.removeAttribute(a.name);return d.body.innerHTML;}
const plain=h=>{const body=new DOMParser().parseFromString(sanitize(h),'text/html').body,blocks=[...body.querySelectorAll('p,h1,h2,h3,h4,h5,h6,li,blockquote,pre')].map(x=>x.textContent.replace(/\u00a0/g,' ').trim()).filter(Boolean);return(blocks.length?blocks.join('\n\n'):body.textContent.replace(/\u00a0/g,' ')).trim();};
function decode(b,encoding='auto'){if(encoding!=='auto')try{return new TextDecoder(encoding).decode(b);}catch{}if(b[0]===255&&b[1]===254)return new TextDecoder('utf-16le').decode(b);if(b[0]===254&&b[1]===255)return new TextDecoder('utf-16be').decode(b);try{return new TextDecoder('utf-8',{fatal:true}).decode(b);}catch{return new TextDecoder('windows-1251').decode(b);}}
function mdHtml(s){return s.replace(/\r\n?/g,'\n').split('\n').map(l=>{const h=l.match(/^(#{1,6})\s+(.+)/);return h?'<h'+h[1].length+'>'+esc(h[2])+'</h'+h[1].length+'>':l.trim()?'<p>'+esc(l.trim()).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/\*([^*]+)\*/g,'<em>$1</em>')+'</p>':'';}).join('');}
function txtHtml(s,opts){const lines=s.replace(/\r\n?/g,'\n');const chunks=opts.txt_line_mode==='lines'?lines.split('\n').filter(x=>x.trim()):lines.split(/\n\s*\n+/).filter(x=>x.trim());return chunks.map(x=>'<p>'+esc(opts.txt_line_mode==='lines'?x.trim():x.trim().replace(/\n+/g,' '))+'</p>').join('');}
async function readEpub(file){
 const z=await unzip(file),container=z.get('META-INF/container.xml');if(!container)throw Error('EPUB container.xml is missing');
 const opfRel=node(xml(utf8.decode(container)),'rootfile')?.getAttribute('full-path');if(!opfRel)throw Error('EPUB OPF path missing');
 const opfPath=cleanPath(opfRel),opf=z.get(opfPath);if(!opf)throw Error('EPUB OPF file missing');
 const d=xml(utf8.decode(opf)),base=pathBase(opfPath),manifest=new Map(),items=new Map();
 for(const it of nodes(d,'item')){const id=it.getAttribute('id'),href=it.getAttribute('href'),media=it.getAttribute('media-type')||'';if(id&&href){const path=pathResolve(base,href);manifest.set(id,path);items.set(path,{media,properties:it.getAttribute('properties')||'',id});}}
 const spinePaths=nodes(node(d,'spine')||d,'itemref').map(ref=>manifest.get(ref.getAttribute('idref'))).filter(Boolean),spineMap=new Map(spinePaths.map((p,i)=>[p,i])),navLabels=new Map();
 for(const [path,item]of items){if(item.properties.split(/\\s+/).includes('nav')){const navDoc=xml(utf8.decode(z.get(path)||new Uint8Array()));for(const link of nodes(navDoc,'a')){const href=link.getAttribute('href')||'',target=pathResolve(pathBase(path),href);if(spineMap.has(target))navLabels.set(target,link.textContent.trim());}}else if(/ncx/i.test(item.media)){const ncx=xml(utf8.decode(z.get(path)||new Uint8Array()));for(const point of nodes(ncx,'navPoint')){const src=node(point,'content')?.getAttribute('src')||'',label=node(point,'text')?.textContent.trim()||'';const target=pathResolve(pathBase(path),src);if(spineMap.has(target)&&label)navLabels.set(target,label);}}}
 const meta=node(d,'metadata'),book={title:val(meta||d,'title')||file.name,author:val(meta||d,'creator'),language:val(meta||d,'language')||'en',chapters:[],resources:[],spineMap,packageBase:base};
 for(const [path,item]of items){if(spineMap.has(path)||item.properties.split(/\s+/).includes('nav')||/ncx/i.test(item.media))continue;const data=z.get(path);if(!data)continue;const rel=base&&path.startsWith(base+'/')?path.slice(base.length+1):path;book.resources.push({sourcePath:path,path:'OEBPS/'+rel,media:item.media,data});}
 for(const path of spinePaths){const data=z.get(path);if(!data)continue;const doc=new DOMParser().parseFromString(utf8.decode(data),'text/html'),body=doc.body||doc.documentElement;book.chapters.push({title:navLabels.get(path)||body.querySelector('h1,h2,h3')?.textContent.trim()||'',html:sanitize(body.innerHTML),sourcePath:path});}
 if(!book.chapters.length)throw Error('EPUB contains no readable chapters');return book;
}
function b64bytes(text){const raw=atob(text.replace(/\s+/g,'')),out=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);return out;}
function bytesB64(bytes){let raw='';for(let i=0;i<bytes.length;i+=0x8000)raw+=String.fromCharCode(...bytes.subarray(i,Math.min(i+0x8000,bytes.length)));return btoa(raw);}
function fb2ImageHref(el){return el.getAttributeNS('http://www.w3.org/1999/xlink','href')||el.getAttribute('l:href')||el.getAttribute('href')||'';}
function readFb2(s){
 const d=xml(s),title=val(d,'book-title'),author=nodes(d,'author').map(a=>['first-name','middle-name','last-name'].map(n=>val(a,n)).filter(Boolean).join(' ')).find(Boolean)||'',resources=[],imageMap=new Map();
 for(const bin of nodes(d,'binary')){const id=bin.getAttribute('id');if(!id)continue;const media=bin.getAttribute('content-type')||'application/octet-stream',ext=({'image/jpeg':'jpg','image/png':'png','image/gif':'gif','image/svg+xml':'svg','image/webp':'webp'})[media]||'bin',safeId=id.replace(/[^a-zA-Z0-9._-]/g,'_'),path='OEBPS/images/'+safeId+'.'+ext;try{const data=b64bytes(bin.textContent);resources.push({sourcePath:path,path,media,data});imageMap.set(id,path);}catch{continue;}}
 const render=n=>{if(n.nodeType===3)return esc(n.nodeValue||'');if(n.nodeType!==1)return'';const tag=n.localName,children=[...n.childNodes].map(render).join('');if(tag==='image'){const ref=fb2ImageHref(n).replace(/^#/,'');const path=imageMap.get(ref);return path?'<img src="../images/'+path.split('/').pop()+'"/>':'';}if(tag==='p')return'<p>'+children+'</p>';if(tag==='emphasis')return'<em>'+children+'</em>';if(tag==='strong')return'<strong>'+children+'</strong>';if(tag==='strikethrough')return'<del>'+children+'</del>';if(tag==='title')return'<h2>'+children+'</h2>';if(tag==='subtitle')return'<h3>'+children+'</h3>';if(tag==='empty-line')return'<br/>';if(tag==='a'){const href=n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('l:href')||'';return'<a href="'+esc(href)+'">'+children+'</a>';}return children;};
 const chapters=[];for(const sec of nodes(d,'body').flatMap(body=>[...body.children].filter(x=>x.localName==='section'))){const titleNode=[...sec.children].find(x=>x.localName==='title'),titleText=titleNode?.textContent.trim()||'';chapters.push({title:titleText,html:sanitize([...sec.children].filter(x=>x!==titleNode).map(render).join(''))});}
 return{title:title||'Untitled',author,language:val(d,'lang')||'en',chapters:chapters.length?chapters:[{title:'',html:'<p>'+esc(d.documentElement.textContent)+'</p>'}],resources};
}
function htmlToFb2(ch,index,b,imageIds){
 const d=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');
 const render=n=>{if(n.nodeType===3)return esc(n.nodeValue||'');if(n.nodeType!==1)return'';const tag=n.localName,children=[...n.childNodes].map(render).join('');if(tag==='img'){const href=n.getAttribute('src')||'';let target;try{target=ch.sourcePath?pathResolve(pathBase(ch.sourcePath),href):pathResolve('OEBPS/text',href);}catch{return'';}const id=imageIds.get(target);return id?'<image l:href="#'+esc(id)+'"/>':'';}if(tag==='p')return'<p>'+children+'</p>';if(tag==='strong')return'<strong>'+children+'</strong>';if(tag==='em')return'<emphasis>'+children+'</emphasis>';if(tag==='del')return'<strikethrough>'+children+'</strikethrough>';if(/^h[1-6]$/.test(tag))return'<subtitle><p>'+children+'</p></subtitle>';if(tag==='br')return'<empty-line/>';if(tag==='a'){const href=n.getAttribute('href')||'';return'<a l:href="'+esc(href)+'">'+children+'</a>';}if(tag==='li')return'<p>• '+children+'</p>';return children;};
 return [...d.body.childNodes].map(render).join('');
}
function toFb2(b){
 const images=(b.resources||[]).filter(r=>/^image\//i.test(r.media||'')),imageIds=new Map(),binaries=[];
 images.forEach((r,i)=>{const id='img'+(i+1);imageIds.set(r.sourcePath||r.path,id);imageIds.set(r.path,id);binaries.push('<binary id="'+id+'" content-type="'+esc(r.media)+'">'+bytesB64(r.data)+'</binary>');});
 const body=b.chapters.map((c,i)=>'<section>'+(c.title?'<title><p>'+esc(c.title)+'</p></title>':'')+htmlToFb2(c,i,b,imageIds)+'</section>').join('');
 return '<?xml version="1.0" encoding="UTF-8"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink"><description><title-info><book-title>'+esc(b.title)+'</book-title><author><nickname>'+esc(b.author||'Unknown')+'</nickname></author><lang>'+esc(b.language||'en')+'</lang></title-info><document-info><id>'+crypto.randomUUID()+'</id><version>1.0</version></document-info></description><body>'+body+'</body>'+binaries.join('')+'</FictionBook>';
}
async function parse(file,opts){const name=file.name.toLowerCase(),b=new Uint8Array(await file.arrayBuffer());if(name.endsWith('.epub')||name.endsWith('.kepub'))return readEpub(file);const s=decode(b,opts.txt_encoding||'auto');if(name.endsWith('.fb2'))return readFb2(s);if(name.endsWith('.md')||name.endsWith('.markdown'))return{title:file.name.replace(/\.[^.]+$/,''),author:'',language:'en',chapters:[{title:'',html:sanitize(mdHtml(s))}]};if(name.endsWith('.html')||name.endsWith('.htm')||name.endsWith('.xhtml')){const d=new DOMParser().parseFromString(s,'text/html');return{title:d.title||file.name,author:'',language:d.documentElement.lang||'en',chapters:[{title:'',html:sanitize(d.body.innerHTML)}]};}if(name.endsWith('.txt'))return{title:file.name.replace(/\.[^.]+$/,''),author:'',language:'en',chapters:[{title:'',html:txtHtml(s,opts)}]};throw Error('Unsupported browser input format: '+file.name);}
function rewriteChapter(ch,index,b){
 const html=sanitize(ch.html);if(!ch.sourcePath||!b.resources?.length&&!b.spineMap)return html;
 const d=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html'),resourceMap=new Map((b.resources||[]).map(r=>[r.sourcePath,r.path]));
 for(const el of d.body.querySelectorAll('[src],[href]'))for(const attr of ['src','href']){if(!el.hasAttribute(attr))continue;const href=el.getAttribute(attr)||'';if(!href||/^(https?:|data:|mailto:|#|\/\/)/i.test(href))continue;const match=href.match(/^([^?#]*)([?#].*)?$/),ref=match?.[1]||'',suffix=match?.[2]||'';if(!ref)continue;let target;try{target=pathResolve(pathBase(ch.sourcePath),ref);}catch{continue;}let out;if(b.spineMap?.has(target))out='OEBPS/text/chapter'+b.spineMap.get(target)+'.xhtml';else if(resourceMap.has(target))out=resourceMap.get(target);else continue;el.setAttribute(attr,relativePath('OEBPS/text/chapter'+index+'.xhtml',out)+suffix);}
 return d.body.innerHTML;
}
function toEpub(b,version){
 const entries=[['mimetype',enc.encode('application/epub+zip')]],ids=b.chapters.map((_,i)=>'c'+i),chapManifest=b.chapters.map((_,i)=>'<item id="c'+i+'" href="text/chapter'+i+'.xhtml" media-type="application/xhtml+xml"/>').join(''),resourceManifest=(b.resources||[]).map((r,i)=>'<item id="r'+i+'" href="'+esc(r.path.slice('OEBPS/'.length))+'" media-type="'+esc(r.media||'application/octet-stream')+'"/>').join(''),spine=ids.map(id=>'<itemref idref="'+id+'"/>').join('');
 const nav='<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><h1>Contents</h1><ol>'+b.chapters.map((c,i)=>'<li><a href="text/chapter'+i+'.xhtml">'+esc(c.title||'Chapter '+(i+1))+'</a></li>').join('')+'</ol></nav></body></html>';
 const ncx='<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:uuid:'+crypto.randomUUID()+'"/></head><docTitle><text>'+esc(b.title)+'</text></docTitle><navMap>'+b.chapters.map((c,i)=>'<navPoint id="nav'+i+'" playOrder="'+(i+1)+'"><navLabel><text>'+esc(c.title||'Chapter '+(i+1))+'</text></navLabel><content src="text/chapter'+i+'.xhtml"/></navPoint>').join('')+'</navMap></ncx>';
 const navItem=version==='3.0'?'<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>':'<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>';
 const spineAttrs=version==='2.0'?' toc="ncx"':'';
 entries.push(['META-INF/container.xml',enc.encode('<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')]);
 entries.push(['OEBPS/content.opf',enc.encode('<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="'+version+'" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:'+crypto.randomUUID()+'</dc:identifier><dc:title>'+esc(b.title)+'</dc:title><dc:language>'+esc(b.language||'en')+'</dc:language><dc:creator>'+esc(b.author||'Unknown')+'</dc:creator></metadata><manifest>'+chapManifest+resourceManifest+navItem+'</manifest><spine'+spineAttrs+'>'+spine+'</spine></package>')]);
 if(version==='3.0')entries.push(['OEBPS/nav.xhtml',enc.encode('<?xml version="1.0" encoding="UTF-8"?>'+nav)]);else entries.push(['OEBPS/toc.ncx',enc.encode('<?xml version="1.0" encoding="UTF-8"?>'+ncx)]);
 b.chapters.forEach((c,i)=>entries.push(['OEBPS/text/chapter'+i+'.xhtml',enc.encode('<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>'+esc(c.title)+'</title></head><body>'+rewriteChapter(c,i,b)+'</body></html>')]));
 for(const r of b.resources||[])entries.push([r.path,r.data]);
 return zip(entries);
}
export async function convertBook(file,output,opts={}){const b=await parse(file,opts);let blob,ext;if(output==='epub3'||output==='epub2'){blob=toEpub(b,output==='epub2'?'2.0':'3.0');ext='epub';}else if(output==='fb2'){blob=new Blob([toFb2(b)],{type:'application/xml'});ext='fb2';}else if(output==='txt'){blob=new Blob([[b.title,...b.chapters.map((c,i)=>[c.title||'Chapter '+(i+1),plain(c.html)].filter(Boolean).join('\n\n'))].filter(Boolean).join('\n\n')+'\n'],{type:'text/plain;charset=utf-8'});ext='txt';}else if(output==='md'){blob=new Blob(['# '+b.title+'\n\n'+b.chapters.map(c=>(c.title?'## '+c.title+'\n\n':'')+plain(c.html)).join('\n\n')+'\n'],{type:'text/markdown;charset=utf-8'});ext='md';}else throw Error('This output format is not yet available in browser mode: '+output);return{blob,filename:file.name.replace(/\.[^.]+$/,'')+'.'+ext};}
export async function auditEpub(file){const z=await unzip(file),c=z.get('META-INF/container.xml');if(!c)throw Error('EPUB container.xml is missing');const opf=cleanPath(node(xml(utf8.decode(c)),'rootfile')?.getAttribute('full-path')||''),d=xml(utf8.decode(z.get(opf)||new Uint8Array())),base=pathBase(opf),manifest=new Map(),missing=[],missing_manifest=[],unique=[],ambiguous=[];for(const it of nodes(d,'item')){const p=pathResolve(base,it.getAttribute('href')||'');manifest.set(p,it);if(!z.has(p))missing_manifest.push(p);}let checked=0;for(const [p,it]of manifest){const data=z.get(p),media=it.getAttribute('media-type')||'';if(!data)continue;if(/html|xml/.test(media)){const doc=xml(utf8.decode(data));for(const el of [...doc.querySelectorAll('[src],[href]')]){const href=el.getAttribute('src')||el.getAttribute('href')||'';if(!href||/^(https?:|data:|mailto:|#|\/\/)/i.test(href))continue;const target=pathResolve(pathBase(p),href);checked++;if(!z.has(target))missing.push({source:p,target:href});}}else if(media==='text/css'){for(const m of utf8.decode(data).matchAll(/url\((?:['"])?([^'")]+)(?:['"])?\)/gi)){const href=m[1];if(/^(https?:|data:|\/\/)/i.test(href))continue;const target=pathResolve(pathBase(p),href);checked++;if(!z.has(target))missing.push({source:p,target:href});}}}for(const m of missing){const baseName=m.target.split('/').pop().toLowerCase(),candidates=[...z.keys()].filter(p=>p.split('/').pop().toLowerCase()===baseName);if(candidates.length===1)unique.push({...m,replacement:relativePath(m.source,candidates[0])});else if(candidates.length>1)ambiguous.push({...m,candidates});}return{checked,missing,missing_manifest,unique_repairs:unique,ambiguous_repairs:ambiguous,zip_crc_verified:true};}
export async function verifyEpub(file){const z=await unzip(file),r=await auditEpub(file);return{...r,zip_crc_verified:true,entries:z.size};}
export async function repairEpub(file){const z=await unzip(file),r=await auditEpub(file);if(!r.unique_repairs.length)throw Error('No unique resource repairs available');for(const issue of r.unique_repairs){const from=issue.target,to=issue.replacement;for(const [p,b]of z){if(!/\.(xhtml|html|xml|opf|ncx|css)$/i.test(p))continue;let s=utf8.decode(b);if(p===issue.source)s=s.split(from).join(to);z.set(p,enc.encode(s));}}const entries=[...z.entries()].sort((a,b)=>a[0]==='mimetype'?-1:b[0]==='mimetype'?1:0);return zip(entries);}
