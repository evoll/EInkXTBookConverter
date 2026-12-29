/* Local browser ebook conversion. No upload or API endpoint is used. */
import {readMobi,writeMobi} from './mobi-browser.js?v=4.681.0';
import {writeKf8} from './kf8-browser.js?v=4.681.0';
import MarkdownIt from './vendor/markdown-it/markdown-it.esm.min.mjs';
import markdownFootnotes from './vendor/markdown-it/markdown-it-footnote.mjs';
import {makeSearchablePdf,makeReflowedSearchablePdf} from './searchable-pdf.js?v=4.681.0';
const enc=new TextEncoder(),utf8=new TextDecoder();
const crcTable=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0;}return t;})();
const crc32=b=>{let c=0xffffffff;for(const x of b)c=crcTable[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0;};
const r16=(b,o)=>b[o]|b[o+1]<<8,r32=(b,o)=>(r16(b,o)+r16(b,o+2)*65536)>>>0;
const w16=(b,o,v)=>{b[o]=v&255;b[o+1]=v>>>8&255;},w32=(b,o,v)=>{w16(b,o,v);w16(b,o+2,v>>>16);};
const cleanPath=p=>{const a=[];for(const x of p.replace(/\\/g,'/').split('/')){if(!x||x==='.')continue;if(x==='..'){if(!a.length)throw Error('Path escapes package root');a.pop();}else a.push(x);}return a.join('/');};
const zipPath=p=>{if(p.startsWith('/')||p.includes('\\')||/^[a-z]:/i.test(p))throw Error('Unsafe absolute/backslash ZIP path');const parts=p.split('/');if(parts.some(x=>x==='..'))throw Error('ZIP path traversal is forbidden');return parts.filter(x=>x&&x!=='.').join('/');};
function validateExtraFields(bytes,start,length,name){const end=start+length;if(start<0||end>bytes.length)throw Error('Truncated ZIP extra fields: '+name);let p=start;while(p<end){if(p+4>end)throw Error('Malformed ZIP extra field: '+name);const size=r16(bytes,p+2);p+=4;if(p+size>end)throw Error('Malformed ZIP extra field: '+name);p+=size;}}
async function inflate(b,expected){
 if(!('DecompressionStream'in globalThis))throw Error('This browser cannot decompress deflated ZIP entries.');
 const reader=new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
 const chunks=[];let size=0;
 try{
  while(true){const {value,done}=await reader.read();if(done)break;
   size+=value.length;
   if(size>expected){await reader.cancel();throw Error('ZIP member exceeds declared expanded size');}
   chunks.push(value);
  }
 }finally{reader.releaseLock();}
 const result=new Uint8Array(size);let offset=0;
 for(const chunk of chunks){result.set(chunk,offset);offset+=chunk.length;}
 return result;
}
export async function unzip(input){
 const maxInputBytes=512*1024*1024;
 if((input instanceof Uint8Array?input.byteLength:input.size)>maxInputBytes)
  throw Error('ZIP input exceeds the 512 MiB browser limit');
 const b=input instanceof Uint8Array?input:new Uint8Array(await input.arrayBuffer());
 if(b.byteLength>maxInputBytes)throw Error('ZIP input exceeds the 512 MiB browser limit');
 let e=-1;for(let i=b.length-22;i>=Math.max(0,b.length-65557);i--)if(r32(b,i)===0x06054b50&&i+22+r16(b,i+20)===b.length){e=i;break;}
 if(e<0)throw Error('Invalid ZIP: end directory not found');
 const disk=r16(b,e+4),cdDisk=r16(b,e+6),diskCount=r16(b,e+8),n=r16(b,e+10),cdSize=r32(b,e+12),off=r32(b,e+16),comment=r16(b,e+20);
 if(disk||cdDisk||diskCount!==n)throw Error('Multi-disk ZIP archives are unsupported');
 if(e+22+comment!==b.length)throw Error('ZIP end directory comment length mismatch');
 if(n===65535||cdSize===0xffffffff||off===0xffffffff)throw Error('ZIP64 is not supported');
 if(n>10000||off+cdSize>e||off+cdSize>b.length)throw Error('ZIP directory bounds or entry count is invalid');
 const m=new Map(),ranges=[];let p=off,total=0;
 for(let i=0;i<n;i++){
  if(p+46>off+cdSize||r32(b,p)!==0x02014b50)throw Error('Invalid ZIP central directory');
  const flags=r16(b,p+8),method=r16(b,p+10),crc=r32(b,p+16),cs=r32(b,p+20),us=r32(b,p+24),nl=r16(b,p+28),el=r16(b,p+30),cl=r16(b,p+32),lo=r32(b,p+42);
  if(p+46+nl+el+cl>off+cdSize)throw Error('Truncated ZIP directory entry');validateExtraFields(b,p+46+nl,el,'central directory');
  const madeBy=r16(b,p+4)>>>8,externalAttributes=r32(b,p+38),unixType=(externalAttributes>>>16)&0xf000;
  if(madeBy===3&&unixType!==0&&unixType!==0x8000&&unixType!==0x4000)throw Error('ZIP symbolic links and special files are unsupported');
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
  const localFlags=r16(b,lo+6),localMethod=r16(b,lo+8),localNameLen=r16(b,lo+26),localExtraLen=r16(b,lo+28),localName=b.slice(lo+30,lo+30+localNameLen);validateExtraFields(b,lo+30+localNameLen,localExtraLen,name);
  if(localFlags!==flags||localMethod!==method||localNameLen!==nl||localName.some((v,j)=>v!==nameBytes[j]))throw Error('ZIP local/central header mismatch: '+name);
  if(!(flags&8)&&(r32(b,lo+14)!==crc||r32(b,lo+18)!==cs||r32(b,lo+22)!==us))throw Error('ZIP local/central size or CRC mismatch: '+name);
  const start=lo+30+localNameLen+localExtraLen,end=start+cs;
  if(start>b.length||end>off||end>b.length)throw Error('Truncated or overlapping ZIP data: '+name);
  const packed=b.slice(start,end),data=method===0?packed:await inflate(packed,us);
  if(data.length!==us||crc32(data)!==crc)throw Error('ZIP CRC/size verification failed: '+name);
  ranges.push([lo,end,name]);m.set(name,data);p+=46+nl+el+cl;
 }
 if(p!==off+cdSize)throw Error('ZIP central directory size mismatch');
 ranges.sort((x,y)=>x[0]-y[0]);for(let i=1;i<ranges.length;i++)if(ranges[i][0]<ranges[i-1][1])throw Error('Overlapping ZIP entries: '+ranges[i-1][2]+' and '+ranges[i][2]);
 return m;
}
async function deflateRawBytes(data){if(typeof CompressionStream!=='function')return null;try{const stream=new Blob([data]).stream().pipeThrough(new CompressionStream('deflate-raw'));return new Uint8Array(await new Response(stream).arrayBuffer());}catch{return null;}}
async function zip(entries,mime='application/epub+zip',compressionMode='standard'){const locals=[],centrals=[];let offset=0;for(const [name0,data0]of entries){const name=cleanPath(name0),nb=enc.encode(name),data=data0 instanceof Uint8Array?data0:enc.encode(data0),crc=crc32(data),alreadyCompressed=/\.(?:jpe?g|png|gif|webp|avif|bmp|woff2?|zip|gz|bz2|xz|7z|pdf|mp3|m4a|mp4|webm|ogg)$/i.test(name);let packed=data,method=0;if(compressionMode!=='fast'&&name!=='mimetype'&&!alreadyCompressed&&data.length>=128){const candidate=await deflateRawBytes(data);const minimumSaving=compressionMode==='maximum'?0:8;if(candidate&&candidate.length+minimumSaving<data.length){packed=candidate;method=8;}}const l=new Uint8Array(30+nb.length+packed.length);w32(l,0,0x04034b50);w16(l,4,20);w16(l,6,0x800);w16(l,8,method);w32(l,14,crc);w32(l,18,packed.length);w32(l,22,data.length);w16(l,26,nb.length);l.set(nb,30);l.set(packed,30+nb.length);locals.push(l);const c=new Uint8Array(46+nb.length);w32(c,0,0x02014b50);w16(c,4,20);w16(c,6,20);w16(c,8,0x800);w16(c,10,method);w32(c,16,crc);w32(c,20,packed.length);w32(c,24,data.length);w16(c,28,nb.length);w32(c,42,offset);c.set(nb,46);centrals.push(c);offset+=l.length;}const cd=centrals.reduce((a,x)=>a+x.length,0),e=new Uint8Array(22);w32(e,0,0x06054b50);w16(e,8,entries.length);w16(e,10,entries.length);w32(e,12,cd);w32(e,16,offset);return new Blob([...locals,...centrals,e],{type:mime});}
function xml(s){
 const d=new DOMParser().parseFromString(s,'application/xml');
 if(d.querySelector('parsererror'))throw Error('Malformed XML');
 const root=d.documentElement,label=['FictionBook','fb3-body','fb3-description'].includes(root.localName)?'FictionBook XML':'XML';
 validateXmlDepth(root,label);
 return d;
}
function validateXmlDepth(root,label='XML'){
 let element=root,depth=1;
 while(element){
  if(depth>256)throw Error(label+' nesting exceeds the 256-level safety limit');
  if(element.firstElementChild){element=element.firstElementChild;depth++;continue;}
  while(element!==root&&!element.nextElementSibling){element=element.parentElement;depth--;}
  if(element===root)break;
  element=element.nextElementSibling;
 }
}
const nodes=(d,n)=>[...d.getElementsByTagName('*')].filter(x=>x.localName===n),node=(d,n)=>nodes(d,n)[0],val=(d,n)=>node(d,n)?.textContent.trim()||'';
const pathBase=p=>p.includes('/')?p.slice(0,p.lastIndexOf('/')):'';
function relativePath(from,to){const a=pathBase(from).split('/').filter(Boolean),b=to.split('/').filter(Boolean);while(a.length&&b.length&&a[0]===b[0]){a.shift();b.shift();}return [...a.map(()=> '..'),...b].join('/')||basenamePath(to);}
const basenamePath=p=>p.split('/').pop();
const pathResolve=(base,href)=>cleanPath((base?base+'/':'')+decodeURIComponent((href||'').split('#')[0].split('?')[0]));
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function sanitize(html){const d=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html');validateXmlDepth(d.body,'HTML');d.querySelectorAll('script,iframe,object,embed,form,base').forEach(x=>x.remove());for(const e of d.body.querySelectorAll('*'))for(const a of [...e.attributes])if(/^on/i.test(a.name)||((a.name==='src'||a.name==='href')&&/^\s*javascript:/i.test(a.value)))e.removeAttribute(a.name);return d.body.innerHTML;}
const plain=h=>{const body=new DOMParser().parseFromString(sanitize(h),'text/html').body,blocks=[...body.querySelectorAll('p,h1,h2,h3,h4,h5,h6,li,blockquote,pre')].map(x=>x.textContent.replace(/\u00a0/g,' ').trim()).filter(Boolean);return(blocks.length?blocks.join('\n\n'):body.textContent.replace(/\u00a0/g,' ')).trim();};
function decode(b,encoding='auto'){if(encoding!=='auto')try{return new TextDecoder(encoding).decode(b);}catch{}if(b[0]===255&&b[1]===254)return new TextDecoder('utf-16le').decode(b);if(b[0]===254&&b[1]===255)return new TextDecoder('utf-16be').decode(b);try{return new TextDecoder('utf-8',{fatal:true}).decode(b);}catch{return new TextDecoder('windows-1251').decode(b);}}
function rtfToText(rtf){
 if(!/^\s*\{\\rtf/i.test(rtf))throw Error('Invalid RTF document');
 const stack=[{skip:false,uc:1}],out=[];let i=0,skipFallback=0,codepage='windows-1252';
 const destinations=new Set(['fonttbl','colortbl','stylesheet','info','pict','object','header','footer','headerl','headerr','footerl','footerr','generator','listtable','listoverridetable','themedata','datastore','xmlnstbl','colorschememapping']);
 while(i<rtf.length){const c=rtf[i],state=stack[stack.length-1];if(c==='{'){stack.push({...state});i++;continue;}if(c==='}'){if(stack.length>1)stack.pop();i++;continue;}if(c!=='\\'){if(!state.skip){if(skipFallback>0)skipFallback--;else out.push(c);}i++;continue;}i++;if(i>=rtf.length)break;const next=rtf[i];if(next==='\\'||next==='{'||next==='}'){if(!state.skip){if(skipFallback>0)skipFallback--;else out.push(next);}i++;continue;}if(next==="'"){const hex=rtf.slice(i+1,i+3);if(/^[0-9a-f]{2}$/i.test(hex)&&!state.skip){if(skipFallback>0)skipFallback--;else try{out.push(new TextDecoder(codepage).decode(Uint8Array.of(parseInt(hex,16))));}catch{out.push(String.fromCharCode(parseInt(hex,16)));}}i+=3;continue;}if(next==='*'){state.skip=true;i++;continue;}if(next==='~'){if(!state.skip)out.push('\u00a0');i++;continue;}if(next==='_'){if(!state.skip)out.push('\u2011');i++;continue;}if(next==='-'){i++;continue;}if(!/[a-z]/i.test(next)){i++;continue;}let j=i;while(/[a-z]/i.test(rtf[j]||''))j++;const word=rtf.slice(i,j).toLowerCase();let k=j,sign=1;if(rtf[k]==='-'){sign=-1;k++;}let num='';while(/[0-9]/.test(rtf[k]||''))num+=rtf[k++];const value=num?sign*Number(num):null;if(rtf[k]===' ')k++;i=k;if(destinations.has(word))state.skip=true;if(word==='ansicpg'&&value)codepage='windows-'+value;if(word==='uc'&&value!==null)state.uc=Math.max(0,Math.min(16,value));if(state.skip)continue;if(word==='par'||word==='line'){out.push('\n');skipFallback=0;}else if(word==='tab')out.push('\t');else if(word==='u'&&value!==null){out.push(String.fromCharCode((value+65536)%65536));skipFallback=state.uc;}else if(word==='emdash')out.push('\u2014');else if(word==='endash')out.push('\u2013');else if(word==='bullet')out.push('\u2022');else if(word==='lquote')out.push('\u2018');else if(word==='rquote')out.push('\u2019');else if(word==='ldblquote')out.push('\u201c');else if(word==='rdblquote')out.push('\u201d');}
 return out.join('').replace(/\n{3,}/g,'\n\n').trim();
}
function resourceForHref(ch,href,b){if(!href||/^(https?:|data:|mailto:|#|\/\/)/i.test(href))return null;let target;try{target=ch.sourcePath?pathResolve(pathBase(ch.sourcePath),href):pathResolve('OEBPS/text',href);}catch{return null;}return(b.resources||[]).find(r=>r.sourcePath===target||r.path===target)||null;}
function toDataUri(resource){return'data:'+(resource.media||'application/octet-stream')+';base64,'+bytesB64(resource.data);}
function htmlForOutput(ch,b){const d=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');for(const img of d.body.querySelectorAll('img[src]')){const r=resourceForHref(ch,img.getAttribute('src'),b);if(r)img.setAttribute('src',toDataUri(r));}for(const link of [...d.body.querySelectorAll('link[href]')]){const r=resourceForHref(ch,link.getAttribute('href'),b);if(r&&r.media==='text/css'){let css=utf8.decode(r.data);css=css.replace(/url\((?:['"])?([^'")]+)(?:['"])?\)/gi,(m,href)=>{const asset=resourceForHref({sourcePath:r.sourcePath},href,b);return asset?'url("'+toDataUri(asset)+'")':m;});const style=d.createElement('style');style.textContent=css;link.replaceWith(style);}}return d.body.innerHTML;}
function toHtml(b){const chapters=b.chapters.map((c,i)=>'<section>'+(c.title?'<h2>'+esc(c.title)+'</h2>':'')+htmlForOutput(c,b)+'</section>').join('');return'<!doctype html><html lang="'+esc(b.language||'en')+'"><head><meta charset="utf-8"/><meta name="author" content="'+esc(b.author||'')+'"/><meta name="viewport" content="width=device-width,initial-scale=1"/><title>'+esc(b.title)+'</title><style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;line-height:1.6;font-family:serif}img{max-width:100%;height:auto}table{border-collapse:collapse}td,th{border:1px solid;padding:.4rem}pre{white-space:pre-wrap}</style></head><body><h1>'+esc(b.title)+'</h1>'+chapters+'</body></html>';}
function toTxt(b){return [b.title,...b.chapters.map((c,i)=>[c.title||'Chapter '+(i+1),plain(c.html)].filter(Boolean).join('\n\n'))].filter(Boolean).join('\n\n')+'\n';}
function rtfEscape(value){
 let out='';
 for(const char of String(value??'')){
  const cp=char.codePointAt(0);
  if(char==='\\')out+='\\\\';
  else if(char==='{')out+='\\{';
  else if(char==='}')out+='\\}';
  else if(char==='\n')out+='\\line ';
  else if(char==='\r')continue;
  else if(char==='\t')out+='\\tab ';
  else if(cp<32||cp===127)continue;
  else if(cp<128)out+=char;
  else{
   const units=cp>0xffff?[0xd800+((cp-0x10000)>>10),0xdc00+((cp-0x10000)&0x3ff)]:[cp];
   for(const unit of units)out+='\\u'+(unit>32767?unit-65536:unit)+'?';
  }
 }
 return out;
}
function rtfFieldTarget(href){
 const value=String(href||'').trim();
 if(!value||/[\x00-\x1f\x7f\\]/.test(value)||/%(?![0-9a-f]{2})/i.test(value))return'';
 let encoded;
 try{encoded=encodeURI(value).replace(/"/g,'%22');}catch{return'';}
 if(value.startsWith('#'))return value.length>1?'HYPERLINK \\l "'+encoded.slice(1)+'"':'';
 let parsed;
 try{parsed=new URL(value);}catch{return'';}
 if(parsed.protocol==='http:'||parsed.protocol==='https:'){
  if(!/^https?:\/\//i.test(value)||!parsed.hostname||parsed.username||parsed.password)return'';
 }else if(parsed.protocol==='mailto:'){
  const address=parsed.pathname;
  if(!address||!address.includes('@')||/[\s<>]/.test(address))return'';
 }else return'';
 return'HYPERLINK "'+encoded+'"';
}
function htmlToRtf(html){
 const d=new DOMParser().parseFromString('<html><body>'+sanitize(html)+'</body></html>','text/html');
 const render=(node)=>{
  if(node.nodeType===3)return rtfEscape(node.nodeValue||'');
  if(node.nodeType!==1)return'';
  const tag=node.localName,children=[...node.childNodes].map(render).join('');
  if(tag==='p')return'{\\pard\sa120 '+children+'\\par}';
  if(/^h[1-6]$/.test(tag)){const size=Math.max(24,40-(Number(tag.slice(1))-1)*3);return'{\\pard\sb240\sa120\\b\\fs'+size+' '+children+'\\b0\\fs24\\par}';}
  if(tag==='blockquote')return'{\\pard\\li720\\ri360 '+children+'\\par}';
  if(tag==='strong'||tag==='b')return'{\\b '+children+'}';
  if(tag==='em'||tag==='i')return'{\\i '+children+'}';
  if(tag==='del'||tag==='s'||tag==='strike')return'{\strike '+children+'}';
  if(tag==='sup')return'{\super '+children+'}';
  if(tag==='sub')return'{\sub '+children+'}';
  if(tag==='code'||tag==='pre')return'{\\f1 '+children+'}';
  if(tag==='br')return'\\line ';
  if(tag==='hr')return'\\par\\brdrb\\brdrs\\brdrw10\\par ';
  if(tag==='a'){
   const target=rtfFieldTarget(node.getAttribute('href'));
   return target?'{\\field{\\*\\fldinst '+target+'}{\\fldrslt '+children+'}}':children;
  }
  if(tag==='ul'||tag==='ol'){
   let number=Math.max(1,Number.parseInt(node.getAttribute('start')||'1',10)||1);
   return [...node.children].map(child=>{
    if(child.localName!=='li')return render(child);
    const marker=tag==='ol'?rtfEscape(number++)+'.\\tab ':'\\u8226?\\tab ';
    return'{\\pard\\fi-360\\li720 '+marker+[...child.childNodes].map(render).join('')+'\\par}';
   }).join('');
  }
  if(tag==='li')return'{\\pard\\fi-360\\li720 \\u8226?\\tab '+children+'\\par}';
  if(tag==='table'||tag==='thead'||tag==='tbody')return children;
  if(tag==='tr')return'{\\pard '+[...node.children].map(render).join('\\tab ')+'\\par}';
  if(tag==='td'||tag==='th')return children;
  if(tag==='img'){const alt=(node.getAttribute('alt')||'').trim();return rtfEscape(alt?'[Image: '+alt+']':'[Image]');}
  if(tag==='aside'||tag==='footnote')return'{\\pard\\li360\\fs20\\i '+children+'\\i0\\fs24\\par}';
  return children;
 };
 return [...d.body.childNodes].map(render).join('');
}
function toRtf(book){
 const title=rtfEscape(book.title||'');
 const author=rtfEscape(book.author||'');
 const body=(book.chapters||[]).map(ch=>{
  const chapterTitle=String(ch.title||'').trim();
  let html=ch.html||'';
  if(chapterTitle){
   const doc=new DOMParser().parseFromString('<html><body>'+sanitize(html)+'</body></html>','text/html');
   const first=doc.body.firstElementChild;
   const alreadyHeading=first&&/^h[1-6]$/.test(first.localName)&&first.textContent.replace(/\s+/g,' ').trim()===chapterTitle.replace(/\s+/g,' ');
   if(!alreadyHeading)html='<h2>'+esc(chapterTitle)+'</h2>'+html;
  }
  return htmlToRtf(html);
 }).join('');
 const info='{\\info'+(title?'{\\title '+title+'}':'')+(author?'{\\author '+author+'}':'')+'}';
 return '{\\rtf1\\ansi\\ansicpg1252\\deff0\\uc1{\\fonttbl{\\f0\\fnil Arial;}{\\f1\\fmodern Courier New;}}'+info+'\\viewkind4\\pard\\f0\\fs24 '+body+'}';
}
// Raw HTML is disabled. The resulting markup is also sanitized on import.
const markdownParser=new MarkdownIt({html:false,linkify:true});
const mdDefaultValidateLink=markdownParser.validateLink.bind(markdownParser);
function markdownUrlAllowed(value,allowRasterData=false){
 const normalized=String(value||'').replace(/[\x00-\x20\x7f]/g,'');
 const scheme=/^([a-z][a-z0-9+.-]*):/i.exec(normalized)?.[1]?.toLowerCase();
 if(!scheme||['http','https','mailto','tel','ftp'].includes(scheme))return true;
 return allowRasterData&&/^data:image\/(?:png|jpeg|gif|webp|avif|bmp)(?:;[^,]*)?,/i.test(normalized);
}
markdownParser.validateLink=value=>mdDefaultValidateLink(value)&&markdownUrlAllowed(value,true);
markdownParser.core.ruler.after('linkify','einkxt_nested_schemes',state=>{
 for(const block of state.tokens){
  if(block.type!=='inline'||!block.children)continue;
  const children=block.children;
  for(let i=1;i<children.length-2;i++){
   const open=children[i],previous=children[i-1];
   if(open.type!=='link_open'||open.markup!=='linkify'||previous.type!=='text'||
      !/[a-z][a-z0-9+.-]*:$/i.test(previous.content)||children[i+2].type!=='link_close')continue;
   children.splice(i+2,1);children.splice(i,1);i--;
  }
 }
});
markdownParser.use(markdownFootnotes,{inline:false});
const mdRules=markdownParser.renderer.rules;
const mdLabel=meta=>String(meta.label||meta.id+1);
const mdRefId=meta=>'einkxt-md-ref-'+(meta.id+1)+'-'+((meta.subId||0)+1);
const mdNoteId=meta=>'einkxt-md-note-'+(meta.id+1);
mdRules.footnote_ref=(tokens,i)=>{
 const m=tokens[i].meta;
 return '<sup><a id="'+mdRefId(m)+'" href="#'+mdNoteId(m)+'" epub:type="noteref" role="doc-noteref" data-markdown-footnote-ref="'+esc(mdLabel(m))+'">'+(m.id+1)+'</a></sup>';
};
mdRules.footnote_block_open=mdRules.footnote_block_close=()=> '';
mdRules.footnote_open=(tokens,i)=>{
 const m=tokens[i].meta;
 return '<aside id="'+mdNoteId(m)+'" epub:type="footnote" role="doc-footnote" data-markdown-footnote-label="'+esc(mdLabel(m))+'">';
};
mdRules.footnote_close=()=>'</aside>\n';
mdRules.footnote_anchor=(tokens,i)=>' <a href="#'+mdRefId(tokens[i].meta)+'" epub:type="backlink" role="doc-backlink" rel="backlink">↩</a>';
markdownParser.core.ruler.after('inline','einkxt_task_lists',state=>{
 for(let i=0;i+2<state.tokens.length;i++){
  const item=state.tokens[i],paragraph=state.tokens[i+1],inline=state.tokens[i+2];
  if(item.type!=='list_item_open'||paragraph.type!=='paragraph_open'||inline.type!=='inline')continue;
  const match=/^\[([ xX])\][ \t]+/.exec(inline.content),first=inline.children?.[0];
  if(!match||first?.type!=='text'||!first.content.startsWith(match[0]))continue;
  const checked=match[1].toLowerCase()==='x';
  first.content=first.content.slice(match[0].length);
  inline.content=inline.content.slice(match[0].length);
  item.attrSet('data-task',checked?'checked':'unchecked');
  item.attrJoin('class',checked?'task-list-item task-checked':'task-list-item task-unchecked');
  const marker=new state.Token('text','',0);
  marker.content=checked?'☑ ':'☐ ';
  inline.children.unshift(marker);
  // Keep the visual marker separate from the task's actual text.
  marker.type='html_inline';marker.content='<span class="task-checkbox">'+marker.content+'</span>';
 }
});
function mdHtml(source){
 const rendered=markdownParser.render(source.replace(/\r\n?/g,'\n'));
 const doc=new DOMParser().parseFromString(rendered,'text/html');
 for(const link of doc.body.querySelectorAll('a[href]'))if(!markdownUrlAllowed(link.getAttribute('href')))link.removeAttribute('href');
 for(const image of doc.body.querySelectorAll('img[src]'))if(!markdownUrlAllowed(image.getAttribute('src'),true))image.removeAttribute('src');
 return doc.body.innerHTML;
}
function markdownEscape(value){
 return String(value||'').replace(/([\\\x60*{}\[\]()#+\-.!_>~|])/g,'\\$1');
}
function markdownDestination(value){
 const source=String(value||''),encoded=source.replace(/[\x00-\x20\x7f\\<>"]/g,c=>encodeURIComponent(c));
 return /[()\s\x00-\x1f\x7f\\<>"]/.test(source)?'<'+encoded+'>':encoded;
}
function markdownTitle(value){
 const title=String(value||'').replace(/[\r\n\t]+/g,' ').replace(/\\/g,'\\\\').replace(/"/g,'\\"');
 return title?' "'+title+'"':'';
}
function htmlToMarkdown(html){
 const d=new DOMParser().parseFromString(sanitize(html),'text/html'),tick=String.fromCharCode(96);
 for(const note of d.body.querySelectorAll('[class*="einkxt-md-label-"]')){
  const encoded=[...note.classList].find(name=>name.startsWith('einkxt-md-label-'))?.slice('einkxt-md-label-'.length)||'';
  const label=unhexText(encoded);
  if(label&&!note.hasAttribute('data-markdown-footnote-label'))note.setAttribute('data-markdown-footnote-label',label);
 }
 const notes=[...d.body.querySelectorAll('[data-markdown-footnote-label]')];
 const noteLabels=new Map(notes.filter(n=>n.id).map(n=>[n.id,n.getAttribute('data-markdown-footnote-label')]));
 for(const link of d.body.querySelectorAll('a[href^="#"]')){
  const label=noteLabels.get(link.getAttribute('href').slice(1));
  if(label&&!link.hasAttribute('data-markdown-footnote-ref')&&['noteref','doc-noteref'].some(t=>semanticTokens(link).has(t)))link.setAttribute('data-markdown-footnote-ref',label);
 }
 const mdFootLabel=value=>String(value).replace(/\\/g,'\\\\').replace(/\]/g,'\\]');
 const render=n=>{
  if(n.nodeType===3)return markdownEscape(n.nodeValue||'');
  if(n.nodeType!==1)return'';
  const tag=n.localName;
  if(n.hasAttribute('data-markdown-footnote-label')||n.classList.contains('task-checkbox'))return'';
  if(tag==='a'&&n.getAttribute('data-markdown-footnote-ref'))return '[^'+mdFootLabel(n.getAttribute('data-markdown-footnote-ref'))+']';
  if(tag==='a'&&['backlink','doc-backlink'].some(t=>semanticTokens(n).has(t)))return'';
  if(tag==='code'){
   const value=n.textContent||'',runs=value.match(/\x60+/g)||[];
   const fence=tick.repeat(runs.reduce((length,run)=>Math.max(length,run.length+1),1));
   const pad=value.startsWith('\x60')||value.endsWith('\x60')||(value.startsWith(' ')&&value.endsWith(' ')&&/[^ ]/.test(value))?' ':'';
   return fence+pad+value+pad+fence;
  }
  if(tag==='pre'){
   const value=n.textContent||'',runs=value.match(/\x60+/g)||[];
   const fence=tick.repeat(runs.reduce((length,run)=>Math.max(length,run.length+1),3));
   const language=n.querySelector('code')?.className.match(/(?:^|\s)language-([A-Za-z0-9_+.#-]+)(?:\s|$)/)?.[1]||'';
   return fence+language+'\n'+value+'\n'+fence+'\n\n';
  }
  if(tag==='ul'||tag==='ol'){
   const start=Number.parseInt(n.getAttribute('start')||'1',10);
   return [...n.children].filter(x=>x.localName==='li').map((item,index)=>{
    const task=item.getAttribute('data-task')||(item.classList.contains('task-checked')?'checked':item.classList.contains('task-unchecked')?'unchecked':'');
    const listMarker=tag==='ol'?String((Number.isFinite(start)?start:1)+index)+'. ':'- ';
    const marker=listMarker+(task?(task==='checked'?'[x] ':'[ ] '):'');
    const content=[...item.childNodes].filter(x=>!(x.nodeType===1&&['ul','ol'].includes(x.localName))).map(render).join('').trim();
    const nested=[...item.children].filter(x=>['ul','ol'].includes(x.localName)).map(render).join('').trimEnd();
    return marker+content+(nested?'\n'+nested.split('\n').map(line=>' '.repeat(listMarker.length)+line).join('\n'):'');
   }).join('\n')+'\n\n';
  }
  if(tag==='table'){
   const rows=[...n.rows];if(!rows.length)return'';
   const cells=row=>[...row.cells].map(cell=>[...cell.childNodes].map(render).join('').trim());
   const header=cells(rows[0]),separator=[...rows[0].cells].map(cell=>{
    const alignment=cell.getAttribute('align')||cell.style.textAlign;
    return alignment==='center'?':---:':alignment==='right'?'---:':alignment==='left'?':---':'---';
   });
   const row=values=>'| '+values.join(' | ')+' |';
   return [row(header),row(separator),...rows.slice(1).map(r=>row(cells(r)))].join('\n')+'\n\n';
  }
  const children=[...n.childNodes].map(render).join('');
  if(/^h[1-6]$/.test(tag))return '#'.repeat(Number(tag.slice(1)))+' '+children.trim()+'\n\n';
  if(tag==='p')return children.trim()+'\n\n';
  if(tag==='strong'||tag==='b')return'**'+children+'**';
  if(tag==='em'||tag==='i')return'*'+children+'*';
  if(tag==='del'||tag==='s')return'~~'+children+'~~';
  if(tag==='a'){
   const href=n.getAttribute('href');
   return href?'['+children+']('+markdownDestination(href)+markdownTitle(n.getAttribute('title'))+')':children;
  }
  if(tag==='img')return'!['+markdownEscape(n.getAttribute('alt')||'')+']('+markdownDestination(n.getAttribute('src'))+markdownTitle(n.getAttribute('title'))+')';
  if(tag==='br')return'  \n';
  if(tag==='blockquote')return children.split('\n').filter(Boolean).map(x=>'> '+x).join('\n')+'\n\n';
  return children;
 };
 const body=[...d.body.childNodes].map(render).join('').trim();
 const definitions=notes.map(note=>{
  const copy=note.cloneNode(true);
  copy.removeAttribute('data-markdown-footnote-label');
  const content=[...copy.childNodes].map(render).join('').trim();
  const lines=content.split('\n');
  return '[^'+mdFootLabel(note.getAttribute('data-markdown-footnote-label'))+']: '+lines[0]+lines.slice(1).map(line=>'\n    '+line).join('');
 });
 return [body,...definitions].filter(Boolean).join('\n\n');
}
function markdownChapters(book){
 const docs=book.chapters.map(ch=>new DOMParser().parseFromString(sanitize(ch.html),'text/html'));
 const candidates=new Map(),globalCandidates=new Map(),used=new Set(),references=[],counters={footnote:0,endnote:0};
 const externalDocuments=new Map();
 const key=(path,id)=>path+'\u0000'+id;
 for(const [index,doc] of docs.entries()){
  const path=book.chapters[index].sourcePath||'@'+index;
  for(const image of doc.body.querySelectorAll('img[src]')){
   const resource=resourceForHref(book.chapters[index],image.getAttribute('src'),book);
   if(resource&&/^image\/(?:png|jpeg|gif|webp)$/i.test(resource.media||''))image.setAttribute('src',toDataUri(resource));
  }
  for(const note of doc.body.querySelectorAll('[id]')){
   const tokens=semanticTokens(note);
   const kind=['endnote','doc-endnote'].some(t=>tokens.has(t))?'endnote':
    ['footnote','doc-footnote'].some(t=>tokens.has(t))?'footnote':'';
   const encoded=[...note.classList].find(name=>name.startsWith('einkxt-md-label-'))?.slice('einkxt-md-label-'.length)||'';
   const original=note.getAttribute('data-markdown-footnote-label')||unhexText(encoded);
   if(note.id&&(kind||original)){
    const candidate={note,kind:kind||'footnote',original,referenced:false};
    candidates.set(key(path,note.id),candidate);
    globalCandidates.set(note.id,globalCandidates.has(note.id)?null:candidate);
   }
  }
 }
 for(const [index,doc] of docs.entries()){
  const chapter=book.chapters[index],path=chapter.sourcePath||'@'+index;
  for(const link of doc.body.querySelectorAll('a[href]')){
   if(!['noteref','doc-noteref'].some(t=>semanticTokens(link).has(t))&&!link.hasAttribute('data-markdown-footnote-ref'))continue;
   const href=link.getAttribute('href'),hash=href.indexOf('#');if(hash<0)continue;
   const relative=href.slice(0,hash);let id;
   try{id=decodeURIComponent(href.slice(hash+1));}catch{continue;}
   let target=path;
   if(relative){
    if(!chapter.sourcePath||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(relative))continue;
    try{target=pathResolve(pathBase(path),relative);}catch{continue;}
   }
   // EPUB note documents may be manifest resources outside the spine.
   // Load only explicitly linked local XHTML resources, then sanitize the note.
   const targetKey=key(target,id);
   if(!candidates.has(targetKey)&&relative){
    if(!externalDocuments.has(target)){
     const resource=(book.resources||[]).find(r=>r.sourcePath===target&&/^(?:application\/xhtml\+xml|text\/html)$/i.test(r.media||''));
     const document=resource?new DOMParser().parseFromString(utf8.decode(resource.data),'text/html'):null;
     externalDocuments.set(target,document);
    }
    const source=externalDocuments.get(target)?.getElementById(id);
    if(source){
     const tokens=semanticTokens(source);
     const kind=['endnote','doc-endnote'].some(t=>tokens.has(t))?'endnote':
      ['footnote','doc-footnote'].some(t=>tokens.has(t))?'footnote':'';
     if(kind){
      const holder=doc.createElement('div');holder.innerHTML=sanitize(source.outerHTML);
      const note=holder.firstElementChild;
      if(note){
       for(const image of note.querySelectorAll('img[src]')){
        let imagePath;try{imagePath=pathResolve(pathBase(target),image.getAttribute('src'));}catch{continue;}
        const resource=(book.resources||[]).find(r=>r.sourcePath===imagePath&&/^image\/(?:png|jpeg|gif|webp)$/i.test(r.media||''));
        if(resource)image.setAttribute('src',toDataUri(resource));
       }
       doc.body.append(note);candidates.set(targetKey,{note,kind,original:note.getAttribute('data-markdown-footnote-label')||'',referenced:false});
      }
     }
    }
   }
   const candidate=candidates.get(targetKey)||(!relative&&!chapter.sourcePath?globalCandidates.get(id):null);
   if(candidate){candidate.referenced=true;references.push({link,candidate});}
  }
 }
 for(const candidate of candidates.values()){
  if(!candidate.original&&!candidate.referenced)continue;
  const base=candidate.original||candidate.kind+'-'+(++counters[candidate.kind]);
  let label=base,suffix=2;
  while(used.has(label))label=base+'-'+suffix++;
  used.add(label);candidate.label=label;
  candidate.note.setAttribute('data-markdown-footnote-label',label);
 }
 for(const {link,candidate} of references)link.setAttribute('data-markdown-footnote-ref',candidate.label);
 return docs.map(doc=>htmlToMarkdown(doc.body.innerHTML));
}
function materializeInlineImages(book){
 book.resources??=[];
 const extensions={'image/png':'png','image/jpeg':'jpg','image/gif':'gif','image/webp':'webp'};
 const paths=new Set(book.resources.flatMap(r=>[r.path,r.sourcePath].filter(Boolean))),cache=new Map();
 let serial=0;
 for(const chapter of book.chapters||[]){
  if(!/data:image\//i.test(chapter.html||''))continue;
  const doc=new DOMParser().parseFromString(sanitize(chapter.html),'text/html');
  let changed=false;
  for(const image of doc.body.querySelectorAll('img[src^="data:"]')){
   const uri=image.getAttribute('src'),match=/^data:(image\/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/=\s]+)$/i.exec(uri);
   if(!match)continue;
   const media=match[1].toLowerCase();
   let resource=cache.get(uri);
   if(!resource){
    let data;try{data=b64bytes(match[2]);}catch{continue;}
    let path;do{path='OEBPS/images/einkxt-inline-'+(++serial)+'.'+extensions[media];}while(paths.has(path));
    paths.add(path);resource={path,sourcePath:path,media,data};book.resources.push(resource);cache.set(uri,resource);
   }
   if(chapter.sourcePath){
    // Use a source-relative path so the normal EPUB rewrite can resolve it.
    image.setAttribute('src',relativePath(chapter.sourcePath,resource.sourcePath));
   }else image.setAttribute('src','../images/'+basenamePath(resource.path));
   changed=true;
  }
  if(changed)chapter.html=doc.body.innerHTML;
 }
}
function txtHtml(s,opts={}){const lines=s.replace(/\r\n?/g,'\n');let chunks;if(opts.txt_line_mode==='lines'||opts.paragraph_detection==='single-line')chunks=lines.split('\n').filter(x=>x.trim());else if(opts.paragraph_detection==='none')chunks=[lines];else chunks=lines.split(/\n[ \t]*\n+/).filter(x=>x.trim());return chunks.map(x=>'<p>'+esc(opts.txt_line_mode==='lines'||opts.paragraph_detection==='single-line'?x.trim():x.trim().replace(/[ \t]*\n[ \t]*/g,' '))+'</p>').join('');}
async function epubFontEncryption(z,opf){
 const bytes=z.get('META-INF/encryption.xml'),result=new Map();if(!bytes)return result;
 const d=xml(utf8.decode(bytes)),id=opf.documentElement.getAttribute('unique-identifier');
 const identifier=nodes(opf,'identifier').find(n=>n.getAttribute('id')===id)?.textContent||'';
 for(const entry of nodes(d,'EncryptedData')){
  const algorithm=node(entry,'EncryptionMethod')?.getAttribute('Algorithm'),uri=node(entry,'CipherReference')?.getAttribute('URI')||'';
  if(!uri||/^(?:[a-z][a-z0-9+.-]*:|\/)/i.test(uri))throw Error('Unsafe EPUB encryption reference.');
  const path=pathResolve('',uri);if(!z.has(path)||result.has(path))throw Error('Duplicate or missing encrypted EPUB resource.');
  let key,limit;
  if(algorithm==='http://www.idpf.org/2008/embedding'){
   const normalized=identifier.replace(/[ \t\r\n]/g,'');if(!normalized||!globalThis.crypto?.subtle)throw Error('EPUB font deobfuscation requires a unique identifier and a secure browser context.');
   key=new Uint8Array(await crypto.subtle.digest('SHA-1',new TextEncoder().encode(normalized)));limit=1040;
  }else if(algorithm==='http://ns.adobe.com/pdf/enc#RC'){
   const hex=identifier.trim().replace(/^urn:uuid:/i,'').replace(/-/g,'');if(!/^[a-f0-9]{32}$/i.test(hex))throw Error('Invalid EPUB font UUID.');
   key=Uint8Array.from(hex.match(/../g),x=>parseInt(x,16));limit=1024;
  }else throw Error('Unsupported EPUB encryption algorithm: '+algorithm);
  result.set(path,{key,limit});
 }
 return result;
}
function decodeEpubFont(data,{key,limit}){
 const copy=data.slice();for(let i=0;i<Math.min(copy.length,limit);i++)copy[i]^=key[i%key.length];return copy;
}
async function readEpub(file){
 const z=await unzip(file),container=z.get('META-INF/container.xml');if(!container)throw Error('EPUB container.xml is missing');
 const opfRel=node(xml(utf8.decode(container)),'rootfile')?.getAttribute('full-path');if(!opfRel)throw Error('EPUB OPF path missing');
 const opfPath=cleanPath(opfRel),opf=z.get(opfPath);if(!opf)throw Error('EPUB OPF file missing');
 const d=xml(utf8.decode(opf)),base=pathBase(opfPath),manifest=new Map(),items=new Map(),encrypted=await epubFontEncryption(z,d);
 for(const it of nodes(d,'item')){const id=it.getAttribute('id'),href=it.getAttribute('href'),media=it.getAttribute('media-type')||'';if(id&&href){const path=pathResolve(base,href);manifest.set(id,path);items.set(path,{media,properties:it.getAttribute('properties')||'',id});}}
 for(const path of encrypted.keys()){const item=items.get(path);if(!item||!/^(?:font\/|application\/(?:vnd\.ms-opentype|font-woff|font-sfnt|x-font-))/i.test(item.media))throw Error('EPUB obfuscation is only supported for manifest font resources.');}
 const spinePaths=nodes(node(d,'spine')||d,'itemref').map(ref=>manifest.get(ref.getAttribute('idref'))).filter(Boolean),spineMap=new Map(spinePaths.map((p,i)=>[p,i])),navLabels=new Map(),navTocEntries=[],ncxTocEntries=[];
 for(const [path,item]of items){
  if(item.properties.split(/\s+/).includes('nav')){
   const navDoc=xml(utf8.decode(z.get(path)||new Uint8Array()));
   const tocNav=nodes(navDoc,'nav').find(n=>(n.getAttribute('epub:type')||n.getAttribute('type')||'').toLowerCase()==='toc');
   const links=tocNav?nodes(tocNav,'a'):[];
   for(const link of links){
    const href=link.getAttribute('href')||'',parts=href.split('#'),target=pathResolve(pathBase(path),parts[0]);
    if(spineMap.has(target)){
     const label=link.textContent.trim();navLabels.set(target,label);
     let level=1,parent=link.parentElement;
     while(parent&&parent!==tocNav){if(parent.localName==='ol')level++;parent=parent.parentElement;}
     navTocEntries.push({bodyIndex:spineMap.get(target),fragment:parts[1]||'',label,level});
    }
   }
  }else if(/ncx/i.test(item.media)){
   const ncx=xml(utf8.decode(z.get(path)||new Uint8Array()));
   for(const point of nodes(ncx,'navPoint')){
    const src=node(point,'content')?.getAttribute('src')||'',parts=src.split('#'),label=node(point,'text')?.textContent.trim()||'',target=pathResolve(pathBase(path),parts[0]);
    if(spineMap.has(target)&&label){
     if(!navTocEntries.length)navLabels.set(target,label);let level=1,parent=point.parentElement;
     while(parent){if(parent.localName?.toLowerCase()==='navpoint')level++;parent=parent.parentElement;}
     ncxTocEntries.push({bodyIndex:spineMap.get(target),fragment:parts[1]||'',label,level});
    }
   }
  }
 }
 const tocEntries=navTocEntries.length?navTocEntries:ncxTocEntries;
 const meta=node(d,'metadata'),book={title:val(meta||d,'title')||file.name,author:val(meta||d,'creator'),language:val(meta||d,'language')||'en',chapters:[],resources:[],spineMap,packageBase:base,tocEntries,epubMetadata:meta,epubUidId:d.documentElement.getAttribute('unique-identifier'),epubPrefix:d.documentElement.getAttribute('prefix')};
 // Populate the shared book fields for non-EPUB exporters as well.
 const sharedMetadata=sourceBookMetadata(book);
 book.authors=sharedMetadata.authors;
 book.author=book.authors.join('; ');
 book.identifiers=sharedMetadata.identifiers;
 book.identifier=book.identifiers[0]||'';
 for(const field of ['subjects','description','publisher','date','rights','series','series_index'])book[field]=sharedMetadata[field];
 for(const [path,item]of items){if(spineMap.has(path)||item.properties.split(/\s+/).includes('nav')||/ncx/i.test(item.media))continue;let data=z.get(path);if(!data)continue;if(encrypted.has(path)){if(!/^(?:font\/|application\/(?:vnd\.ms-opentype|font-woff|font-sfnt|x-font-))/i.test(item.media))throw Error('EPUB obfuscation is only supported for fonts.');data=decodeEpubFont(data,encrypted.get(path));}const rel=base&&path.startsWith(base+'/')?path.slice(base.length+1):path;book.resources.push({sourcePath:path,path:'OEBPS/'+rel,media:item.media,data});}
 // Metadata links can refer to package files outside the manifest.
 for(const link of [...(meta?.children||[])].filter(n=>n.localName==='link')){
  const href=link.getAttribute('href')||'';if(!href||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href))continue;
  let path;try{path=pathResolve(base,href.split(/[?#]/)[0]);}catch{continue;}
  if(items.has(path)||book.resources.some(r=>r.sourcePath===path))continue;
  const data=z.get(path);if(!data)continue;
  const rel=base&&path.startsWith(base+'/')?path.slice(base.length+1):path;
  book.resources.push({sourcePath:path,path:'OEBPS/'+rel,media:link.getAttribute('media-type')||'application/xml',data,metadataOnly:true});
 }
 for(const path of spinePaths){const data=z.get(path);if(!data)continue;const doc=new DOMParser().parseFromString(utf8.decode(data),'text/html'),body=doc.body||doc.documentElement;book.chapters.push({title:body.querySelector('h1,h2,h3')?.textContent.trim()||navLabels.get(path)||'',html:sanitize(body.innerHTML),sourcePath:path,epubPrefix:doc.documentElement.getAttribute('epub:prefix')||''});}
 if(!book.chapters.length)throw Error('EPUB contains no readable chapters');
  const isAvailableImage=path=>path&&z.has(path)&&items.get(path)?.media.startsWith('image/');
  const declaredCover=[...items].find(([path,item])=>isAvailableImage(path)&&item.properties.split(/\s+/).includes('cover-image'))?.[0];
  const legacyCover=nodes(meta||d,'meta').find(m=>(m.getAttribute('name')||'').toLowerCase()==='cover');
  const coverPath=[declaredCover,manifest.get(legacyCover?.getAttribute('content')),manifest.get('cover')].find(isAvailableImage);
  if(coverPath){const item=items.get(coverPath),data=z.get(coverPath);if(data){book.coverData=data;book.coverMediaType=item?.media||'application/octet-stream';}}
  return book;
}
function b64bytes(text){const raw=atob(text.replace(/\s+/g,'')),out=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);return out;}
function bytesB64(bytes){let raw='';for(let i=0;i<bytes.length;i+=0x8000)raw+=String.fromCharCode(...bytes.subarray(i,Math.min(i+0x8000,bytes.length)));return btoa(raw);}
function fb2ImageHref(el){return el.getAttributeNS('http://www.w3.org/1999/xlink','href')||el.getAttribute('l:href')||el.getAttribute('href')||'';}
const hexText=value=>[...enc.encode(value)].map(byte=>byte.toString(16).padStart(2,'0')).join('');
function unhexText(value){try{if(!/^(?:[0-9a-f]{2})*$/i.test(value))return '';return new TextDecoder('utf-8',{fatal:true}).decode(Uint8Array.from(value.match(/../g)||[],x=>parseInt(x,16)));}catch{return '';}}
function restoredFictionBookHref(href){
 const prefix='#einkxt_footnote_id_';
 return href.startsWith(prefix)?'#'+(unhexText(href.slice(prefix.length))||href.slice(1)):href;
}
function restoredFictionBookAnchor(href,type,children,sourceId=''){
 const ref=/^einkxt-nref_([^_]*)_([^_]*)_/.exec(type||''),back=/^einkxt-bk_/.test(type||'');
 const link=/^einkxt-link_([^_]*)_/.exec(type||'');
 const id=(ref?unhexText(ref[2]):link?unhexText(link[1]):'')||sourceId;
 const standardNote=type==='note'&&href.startsWith('#');
 return '<a'+(id?' id="'+esc(id)+'"':'')+(ref||standardNote?' epub:type="noteref" role="doc-noteref"':back||type==='back'?' epub:type="backlink" role="doc-backlink" rel="backlink"':'')+' href="'+esc(restoredFictionBookHref(href))+'">'+children+'</a>';
}
function restoredFictionBookNote(id,children){
 const original=id.startsWith('einkxt_footnote_id_')?unhexText(id.slice('einkxt_footnote_id_'.length)):'';
 return original?'<aside id="'+esc(original)+'" epub:type="footnote" role="doc-footnote">'+children+'</aside>':children;
}
function readFb2(s){
 const d=xml(s);
 if(d.documentElement.localName!=='FictionBook')throw Error('The XML root is not FictionBook');
 const titleInfo=node(d,'title-info'),publishInfo=node(d,'publish-info'),documentInfo=node(d,'document-info');
 const title=titleInfo?val(titleInfo,'book-title'):'',authors=titleInfo?nodes(titleInfo,'author').map(a=>
  ['first-name','middle-name','last-name'].map(n=>val(a,n)).filter(Boolean).join(' ')||val(a,'nickname')).filter(Boolean):[];
 const author=authors.join('; '),resources=[],imageMap=new Map();
 const noteTargets=new Set(nodes(d,'a').filter(a=>a.getAttribute('type')==='note')
  .map(a=>fb2ImageHref(a)).filter(href=>href.startsWith('#')).map(href=>href.slice(1)));
 const binaryIds=new Set(),resourcePaths=new Set();
 for(const bin of nodes(d,'binary')){const id=bin.getAttribute('id');if(!id)continue;if(binaryIds.has(id))throw Error('Duplicate FB2 binary resource ID: '+id);binaryIds.add(id);const media=bin.getAttribute('content-type')||'application/octet-stream',ext=({'image/jpeg':'jpg','image/png':'png','image/gif':'gif','image/svg+xml':'svg','image/webp':'webp'})[media]||'bin',safeId=id.replace(/[^a-zA-Z0-9._-]/g,'_')||'image';let path='OEBPS/images/'+safeId+'.'+ext,number=1;while(resourcePaths.has(path.toLowerCase()))path='OEBPS/images/'+safeId+'-'+(number++)+'.'+ext;try{const data=b64bytes(bin.textContent);resourcePaths.add(path.toLowerCase());resources.push({sourcePath:path,path,media,data});imageMap.set(id,path);}catch{continue;}}
 const render=n=>{if(n.nodeType===3)return esc(n.nodeValue||'');if(n.nodeType!==1)return'';const tag=n.localName,children=[...n.childNodes].map(render).join('');if(tag==='image'){const ref=fb2ImageHref(n).replace(/^#/,'');const path=imageMap.get(ref);return path?'<img src="../images/'+path.split('/').pop()+'"/>':'';}if(tag==='p'){
  const id=n.getAttribute('id')||'';
  return noteTargets.has(id)?'<aside id="'+esc(id)+'" epub:type="footnote" role="doc-footnote"><p>'+children+'</p></aside>':
   '<p'+(id?' id="'+esc(id)+'"':'')+'>'+children+'</p>';
 }if(tag==='emphasis')return'<em>'+children+'</em>';if(tag==='strong')return'<strong>'+children+'</strong>';if(tag==='strikethrough')return'<del>'+children+'</del>';if(tag==='title')return'<h2>'+children+'</h2>';if(tag==='subtitle')return'<h3>'+children+'</h3>';if(tag==='empty-line')return'<br/>';if(tag==='a'){const href=n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('l:href')||'';return restoredFictionBookAnchor(href,n.getAttribute('type')||'',children,n.getAttribute('id')||'');}if(tag==='section'){
  const id=n.getAttribute('id')||'';
  if(noteTargets.has(id))return '<aside id="'+esc(id)+'" epub:type="footnote" role="doc-footnote">'+children+'</aside>';
  return restoredFictionBookNote(id,children);
 }return children;};
 const chapters=[];
 for(const body of nodes(d,'body')){
  let direct=[];
  const flush=()=>{if(direct.length){chapters.push({title:'',html:sanitize(direct.join(''))});direct=[];}};
  for(const sec of body.childNodes){
   if(sec.nodeType!==1||sec.localName!=='section'){
    if(sec.nodeType===1||(sec.nodeType===3&&sec.nodeValue.trim()))direct.push(render(sec));
    continue;
   }
   flush();
   if(noteTargets.has(sec.getAttribute('id')||'')){chapters.push({title:'',html:sanitize(render(sec))});continue;}
   const titleNode=[...sec.children].find(x=>x.localName==='title'),titleText=titleNode?.textContent.trim()||'';
   chapters.push({title:titleText,html:sanitize((sec.getAttribute('id')&&!sec.getAttribute('id').startsWith('einkxt_footnote_id_')?'<span id="'+esc(sec.getAttribute('id'))+'"></span>':'')+restoredFictionBookNote(sec.getAttribute('id')||'',[...sec.childNodes].filter(x=>x!==titleNode).map(render).join('')))});
  }
  flush();
 }
 const book={title:title||'Untitled',author,authors,language:val(titleInfo||d,'lang')||'en',chapters:chapters.length?chapters:[{title:'',html:''}],resources};
 const annotation=titleInfo&&node(titleInfo,'annotation'),sequence=titleInfo&&node(titleInfo,'sequence');
 const descriptionInfo=node(d,'description');
 const rights=descriptionInfo&&nodes(descriptionInfo,'custom-info').find(item=>item.getAttribute('info-type')==='rights');
 book.description=annotation?.textContent.trim().replace(/\s+/g,' ')||'';
 const genres=titleInfo?nodes(titleInfo,'genre').filter(item=>item.getAttribute('match')!=='0').map(item=>item.textContent.trim()).filter(Boolean):[];
 book.subjects=[...new Set([...genres,...(titleInfo?val(titleInfo,'keywords'):'').split(/[,;]/).map(value=>value.trim()).filter(Boolean)])];
 book.publisher=publishInfo?val(publishInfo,'publisher'):'';
 const dateElement=titleInfo&&node(titleInfo,'date');
 book.date=dateElement?.getAttribute('value')||dateElement?.textContent.trim()||'';
 book.identifier=(documentInfo?val(documentInfo,'id'):'')||(publishInfo?val(publishInfo,'isbn'):'');
 book.rights=rights?.textContent.trim()||'';
 book.series=sequence?.getAttribute('name')||'';
 book.series_index=sequence?.getAttribute('number')||'';
 const coverNode=nodes(d,'coverpage')[0],coverImage=coverNode?nodes(coverNode,'image')[0]:null,coverId=coverImage?fb2ImageHref(coverImage).replace(/^#/,''):'',coverPath=imageMap.get(coverId),coverResource=resources.find(r=>r.path===coverPath);
 if(coverResource){book.coverData=coverResource.data;book.coverMediaType=coverResource.media;}
 return book;
}
// Materialize explicitly linked local EPUB notes outside the spine before
// serializers that require a single document or native note parts.
function materializeExternalNotes(book){
 if(!book.chapters?.some(ch=>ch.sourcePath)||!book.resources?.length)return book;
 const resources=new Map(book.resources.filter(r=>/^(?:application\/xhtml\+xml|text\/html)$/i.test(r.media||'')).map(r=>[r.sourcePath,r]));
 if(!resources.size)return book;
 const docs=book.chapters.map(ch=>new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html'));
 const occupied=new Set(docs.flatMap(doc=>[...doc.body.querySelectorAll('[id]')].map(el=>el.id)));
 const sources=new Map(),notes=new Map();let sequence=0;
 const fresh=prefix=>{let id;do{id=prefix+'-'+(++sequence);}while(occupied.has(id));occupied.add(id);return id;};
 const localHref=(from,to,id)=> (from===to?'':relativePath(from,to))+'#'+encodeURIComponent(id);
 for(const [index,doc] of docs.entries()){
  const chapter=book.chapters[index];
  for(const link of doc.body.querySelectorAll('a[href]')){
   const tokens=semanticTokens(link);
   if(!tokens.has('noteref')&&!tokens.has('doc-noteref'))continue;
   const href=link.getAttribute('href')||'',hash=href.indexOf('#');
   if(hash<=0)continue;
   let path,id;
   try{path=pathResolve(pathBase(chapter.sourcePath||''),href.slice(0,hash));id=decodeURIComponent(href.slice(hash+1));}catch{continue;}
   const resource=resources.get(path);if(!resource||!id)continue;
   if(!sources.has(path))sources.set(path,new DOMParser().parseFromString(utf8.decode(resource.data),'text/html'));
   const original=sources.get(path).getElementById(id);if(!original)continue;
   const kinds=semanticTokens(original);
   if(!['footnote','endnote','doc-footnote','doc-endnote'].some(t=>kinds.has(t)))continue;
   const key=path+'\0'+id;
   let note=notes.get(key);
   if(!note){
    const holder=doc.createElement('div');holder.innerHTML=sanitize(original.outerHTML);
    const copy=holder.firstElementChild;if(!copy)continue;
    // Resource URLs in the note are relative to its own XHTML document.
    for(const image of copy.querySelectorAll('img[src]')){
     const src=image.getAttribute('src')||'';
     if(/^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(src))continue;
     try{const resolved=pathResolve(pathBase(path),src);
      image.setAttribute('src',relativePath(chapter.sourcePath,resolved));
     }catch{image.removeAttribute('src');}
    }
    const target=fresh('einkxt-external-note');copy.id=target;
    for(const back of copy.querySelectorAll('a')){const t=semanticTokens(back);if(t.has('backlink')||t.has('doc-backlink'))back.remove();}
    doc.body.append(copy);note={index,target,element:copy};notes.set(key,note);
   }
   const refId=link.id||fresh('einkxt-external-ref');link.id=refId;
   link.setAttribute('href',localHref(chapter.sourcePath,book.chapters[note.index].sourcePath,note.target));
   const back=doc.createElement('a');back.setAttribute('role','doc-backlink');back.setAttribute('epub:type','backlink');
   back.setAttribute('href',localHref(book.chapters[note.index].sourcePath,chapter.sourcePath,refId));back.textContent='↩';
   note.element.append(back);
  }
 }
 if(!notes.size)return book;
 return {...book,chapters:book.chapters.map((chapter,index)=>({...chapter,html:docs[index].body.innerHTML}))};
}
function fictionBookTargets(book){
 const paths=[],targets=new Map(),globalIds=new Map(),notes=[],key=(path,id)=>path+'\0'+id;
 for(const [index,ch] of book.chapters.entries()){
  const doc=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');
  const path=ch.sourcePath||'@'+index;
  paths.push(path);
  targets.set(key(path,''),{target:'einkxt_chapter_'+index});
  for(const el of doc.body.querySelectorAll('[id]')){
   const tokens=semanticTokens(el),id=el.id;if(!id)continue;
   const note=['footnote','endnote','doc-footnote','doc-endnote'].some(t=>tokens.has(t));
   const ref=tokens.has('noteref')||tokens.has('doc-noteref');
   const generated='einkxt_'+(note?'note':ref?'ref':'anchor')+'_'+index+'_'+targets.size;
   const target=note?'einkxt_footnote_id_'+hexText(generated):generated;
   const entry={target,generated,note,ref};
   targets.set(key(path,id),entry);
   globalIds.set(id,globalIds.has(id)?null:entry);
   if(note)notes.push({index,id,section:target,html:el.innerHTML});
  }
 }
 const resolve=(index,href)=>{
  if(!href||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href))return null;
  const path=paths[index],hash=href.indexOf('#'),raw=(hash<0?href:href.slice(0,hash)).split('?')[0];
  let dest=path;
  if(raw){if(path.startsWith('@'))return null;try{dest=pathResolve(pathBase(path),raw);}catch{return null;}}
  let id=hash<0?'':href.slice(hash+1);try{id=decodeURIComponent(id);}catch{}
  return targets.get(key(dest,id))||(!raw&&id?globalIds.get(id):null)||null;
 };
 return {paths,targets,notes,resolve};
}
function htmlToFb2(ch,index,b,imageIds,context,fragment=null){
 const d=new DOMParser().parseFromString('<html><body>'+sanitize(fragment===null?ch.html:fragment)+'</body></html>','text/html');
 const renderCore=n=>{if(n.nodeType===3)return esc(n.nodeValue||'');if(n.nodeType!==1)return'';const tag=n.localName,tokens=semanticTokens(n);
 if(fragment===null&&context?.targets.get(context.paths[index]+'\0'+(n.id||''))?.note)return '';
 const children=[...n.childNodes].map(render).join('');if(tag==='img'){const href=n.getAttribute('src')||'';let target;try{target=ch.sourcePath?pathResolve(pathBase(ch.sourcePath),href):pathResolve('OEBPS/text',href);}catch{return'';}const id=imageIds.get(target);return id?'<image l:href="#'+esc(id)+'"/>':'';}if(tag==='p'){const own=n.id?context?.targets.get(context.paths[index]+'\0'+n.id):null;return'<p'+(own?' id="'+esc(own.generated)+'"':'')+'>'+children+'</p>';}if(tag==='strong')return'<strong>'+children+'</strong>';if(tag==='em')return'<emphasis>'+children+'</emphasis>';if(tag==='del')return'<strikethrough>'+children+'</strikethrough>';if(/^h[1-6]$/.test(tag))return'<subtitle><p>'+children+'</p></subtitle>';if(tag==='br')return'<empty-line/>';if(tag==='a'){
  let href=n.getAttribute('href')||'';const target=context?.resolve(index,href),own=n.id?context?.targets.get(context.paths[index]+'\0'+n.id):null;
  const ref=tokens.has('noteref')||tokens.has('doc-noteref'),back=tokens.has('backlink')||tokens.has('doc-backlink');
  if(target)href='#'+target.target;
  const type=ref&&own?'einkxt-nref__'+hexText(own.generated)+'_':back?'einkxt-bk__':own?'einkxt-link_'+hexText(own.generated)+'_':null;
  return'<a'+(type?' type="'+type+'"':'')+' l:href="'+esc(href)+'">'+children+'</a>';
 }if(tag==='li')return'<p>• '+children+'</p>';return children;};
 const render=n=>{
  if(n.nodeType!==1)return renderCore(n);
  const own=n.id?context?.targets.get(context.paths[index]+'\0'+n.id):null;
  if(!own||own.note||['a','p'].includes(n.localName))return renderCore(n);
  const marker=['span','sup','sub','strong','em','del','i','b'].includes(n.localName)
   ?'<a type="einkxt-link_'+hexText(own.generated)+'_" l:href="#'+esc(own.generated)+'"></a>'
   :'<p id="'+esc(own.generated)+'"></p>';
  return marker+renderCore(n);
 };
 return [...d.body.childNodes].map(render).join('');
}
function toFb2(b,opts={}){
 b=materializeExternalNotes(b);
 const noteContext=fictionBookTargets(b);
 const images=(b.resources||[]).filter(r=>/^image\//i.test(r.media||'')),imageIds=new Map(),binaries=[];
 images.forEach((r,i)=>{const id='img'+(i+1);imageIds.set(r.sourcePath||r.path,id);imageIds.set(r.path,id);binaries.push('<binary id="'+id+'" content-type="'+esc(r.media)+'">'+bytesB64(r.data)+'</binary>');});
 const body=b.chapters.map((c,i)=>'<section id="einkxt_chapter_'+i+'">'+(c.title?'<title><p>'+esc(c.title)+'</p></title>':'')+htmlToFb2(c,i,b,imageIds,noteContext)+'</section>').join('');
 const noteSections=noteContext.notes.map(note=>{
  let content=htmlToFb2(b.chapters[note.index],note.index,b,imageIds,noteContext,note.html);
  if(!/^\s*<(?:p|subtitle|empty-line|table|section|image)(?:\s|>|\/)/.test(content))content='<p>'+content+'</p>';
  return '<section id="'+esc(note.section)+'">'+content+'</section>';
 }).join('');
 const coverResource=images.find(r=>r.data===b.coverData),coverId=coverResource?imageIds.get(coverResource.sourcePath||coverResource.path):null,coverXml=coverId?'<coverpage><image l:href="#'+esc(coverId)+'"/></coverpage>':'';
 const edits=metadataOverrides(opts.metadata_overrides),authors=Object.hasOwn(edits,'authors')?edits.authors:(b.authors?.length?b.authors:b.author?[b.author]:[]),authorsXml=opts.preserve_metadata===false?'':(authors.length?authors:['Unknown']).map(author=>'<author><nickname>'+esc(author)+'</nickname></author>').join(''),
  description=Object.hasOwn(edits,'description')?edits.description:(b.description||''),subjects=Object.hasOwn(edits,'subjects')?edits.subjects:(b.subjects||[]),date=Object.hasOwn(edits,'date')?edits.date:(b.date||''),publisher=Object.hasOwn(edits,'publisher')?edits.publisher:(b.publisher||''),series=Object.hasOwn(edits,'series')?edits.series:(b.series||''),seriesIndex=Object.hasOwn(edits,'series_index')?edits.series_index:(b.series_index||''),
  identifiers=Object.hasOwn(edits,'identifiers')?edits.identifiers:(b.identifier?[b.identifier]:[]),identifier=identifiers.find(value=>!/\s/.test(value))||crypto.randomUUID(),
  annotation=description?'<annotation><p>'+esc(description)+'</p></annotation>':'',rights=b.rights?'<custom-info info-type="rights">'+esc(b.rights)+'</custom-info>':'',keywords=subjects.length?'<keywords>'+esc(subjects.join(', '))+'</keywords>':'',dateXml=date?'<date>'+esc(date)+'</date>':'',sequence=series?'<sequence name="'+esc(series)+'"'+(seriesIndex?' number="'+esc(seriesIndex)+'"':'')+'/>' : '',publishInfo=publisher?'<publish-info><publisher>'+esc(publisher)+'</publisher></publish-info>':'';
 return '<?xml version="1.0" encoding="UTF-8"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink"><description><title-info><genre match="0">unrecognised</genre>'+authorsXml+'<book-title>'+esc(b.title)+'</book-title>'+annotation+keywords+dateXml+coverXml+'<lang>'+esc(b.language||'en')+'</lang>'+sequence+'</title-info><document-info><id>'+esc(identifier)+'</id><version>1.0</version></document-info>'+publishInfo+rights+'</description><body>'+body+noteSections+'</body>'+binaries.join('')+'</FictionBook>';
}
function odtStyleMap(styleSources){const map=new Map(),definitions=new Map(),sources=Array.isArray(styleSources)?styleSources:[styleSources];for(const bytes of sources){if(!bytes)continue;const d=xml(utf8.decode(bytes));for(const st of nodes(d,'style')){const name=st.getAttribute('name')||st.getAttribute('style:name'),family=st.getAttribute('family')||st.getAttribute('style:family');if(!name||(family&&family!=='text'))continue;const p=node(st,'text-properties'),read=(plain,qualified)=>p?(p.hasAttribute(qualified)?p.getAttribute(qualified):p.hasAttribute(plain)?p.getAttribute(plain):null):null;definitions.set(name,{parent:st.getAttribute('parent-style-name')||st.getAttribute('style:parent-style-name')||'',bold:read('font-weight','fo:font-weight'),italic:read('font-style','fo:font-style'),strike:read('text-line-through-style','style:text-line-through-style'),position:read('text-position','style:text-position')});}}const resolve=(name,seen=new Set())=>{if(map.has(name))return map.get(name);if(seen.has(name))return{};const def=definitions.get(name);if(!def)return{};const next=new Set(seen);next.add(name);const f={...resolve(def.parent,next)};if(def.bold!==null)f.bold=['bold','700','800','900'].includes(def.bold.toLowerCase());if(def.italic!==null)f.italic=['italic','oblique'].includes(def.italic.toLowerCase());if(def.strike!==null)f.strike=def.strike!==''&&def.strike.toLowerCase()!=='none';if(def.position!==null){const value=def.position.toLowerCase();f.sup=value.startsWith('super');f.sub=value.startsWith('sub');}map.set(name,f);return f;};for(const name of definitions.keys())resolve(name);return map;}
function odtListStyleMap(sources){
 const result=new Map(),tn='urn:oasis:names:tc:opendocument:xmlns:text:1.0',sn='urn:oasis:names:tc:opendocument:xmlns:style:1.0';
 for(const bytes of [...sources].reverse()){
  if(!bytes)continue;
  for(const style of nodes(xml(utf8.decode(bytes)),'list-style')){
   const name=style.getAttributeNS(sn,'name')||style.getAttribute('style:name')||'';
   if(!name)continue;
   const levels=new Map();
   for(const level of style.children){
    const depth=Number(level.getAttributeNS(tn,'level')||level.getAttribute('text:level'));
    if(!Number.isInteger(depth)||depth<1||depth>10)continue;
    if(level.localName==='list-level-style-number'){
     const format=level.getAttributeNS(sn,'num-format')||level.getAttribute('style:num-format')||'1';
     levels.set(depth,{format:['1','a','A','i','I'].includes(format)?format:'1',start:level.getAttributeNS(tn,'start-value')||''});
    }else if(['list-level-style-bullet','list-level-style-image'].includes(level.localName))levels.set(depth,{format:'bullet'});
   }
   result.set(name,levels);
  }
 }
 return result;
}
function odtRender(n,styles,imagePaths,noteState,listDepth=0,inheritedStyle=''){
 if(n.nodeType===3)return esc(n.nodeValue||'');
 if(n.nodeType!==1)return'';
 const tag=n.localName,tn='urn:oasis:names:tc:opendocument:xmlns:text:1.0';
 const attr=name=>n.getAttributeNS(tn,name)||n.getAttribute('text:'+name)||n.getAttribute(name)||'';
 if(tag==='note'||tag==='note-ref'){
  const raw=attr(tag==='note'?'id':'ref-name')||'generated-'+(++noteState.serial);
  const target='odt-note-'+raw,ref='odt-ref-'+(++noteState.refSerial);
  let label=n.textContent||'1';
  if(tag==='note'){
   const citation=[...n.children].find(x=>x.localName==='note-citation');
   const body=[...n.children].find(x=>x.localName==='note-body');
   label=citation?.textContent||'1';
   const kind=attr('note-class')==='endnote'?'endnote':'footnote';
   const bodyState={...noteState,listLast:new Map(),listIds:new Map()};
   const html=body?[...body.childNodes].map(x=>odtRender(x,styles,imagePaths,bodyState)).join(''):'';
   noteState.notes.push({target,kind,label,html,customLabel:citation?.getAttributeNS(tn,'label')||citation?.getAttribute('text:label')||''});
  }
  const refs=noteState.refs.get(target)||[];refs.push(ref);noteState.refs.set(target,refs);
  return '<sup><a id="'+esc(ref)+'" href="#'+esc(target)+'" role="doc-noteref">'+esc(label)+'</a></sup>';
 }
 const listStyle=tag==='list'?(attr('style-name')||inheritedStyle):inheritedStyle;
 let listInfo;
 if(tag==='list'){
  const level=noteState.listStyles.get(listStyle)?.get(listDepth+1)||noteState.listStyles.get(listStyle)?.get(1);
  const format=level?.format||(/number|^ordered/i.test(listStyle)?'1':'bullet');
  const positive=v=>/^\d{1,9}$/.test(v||'')&&Number(v)>0?Number(v):null;
  const items=[...n.children].filter(x=>x.localName==='list-item'),explicit=positive(items[0]?.getAttributeNS(tn,'start-value'));
  const continuation=attr('continue-list'),previous=noteState.listLast.get(listDepth);
  let end=continuation?noteState.listIds.get(continuation):null;
  if(!continuation&&['true','1'].includes(attr('continue-numbering'))&&previous?.style===listStyle)end=previous.end;
  const start=explicit||(end!=null?end+1:null)||positive(level?.start)||1;
  noteState.listStarts??=new WeakMap();noteState.listStarts.set(n,start);
  listInfo={format,start,showStart:!!(explicit||end!=null||positive(level?.start))};
  let current=start-1;
  for(const item of items)current=positive(item.getAttributeNS(tn,'start-value'))||current+1;
  noteState.listLast.set(listDepth,{style:listStyle,end:format==='bullet'?null:current});
  const id=n.getAttributeNS('http://www.w3.org/XML/1998/namespace','id');
  if(id&&format!=='bullet')noteState.listIds.set(id,current);
 }
 const children=[...n.childNodes].map(x=>odtRender(x,styles,imagePaths,noteState,listDepth+(tag==='list'?1:0),listStyle)).join('');
 if(tag==='p')return'<p>'+children+'</p>';
 if(tag==='h'){const level=Math.max(1,Math.min(6,Number(attr('outline-level')||1)));return'<h'+level+'>'+children+'</h'+level+'>';}
 if(tag==='bookmark'||tag==='bookmark-start'){const name=attr('name');return name?'<span id="'+esc(name)+'"></span>':'';}
 if(tag==='bookmark-end')return'';
 if(tag==='span'){const f=styles.get(attr('style-name')),tags=[['strong',f?.bold],['em',f?.italic],['del',f?.strike],['sup',f?.sup],['sub',f?.sub]].filter(x=>x[1]).map(x=>x[0]);return tags.map(t=>'<'+t+'>').join('')+children+tags.slice().reverse().map(t=>'</'+t+'>').join('');}
 if(tag==='a'){const href=n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('xlink:href')||'';return'<a href="'+esc(href)+'">'+children+'</a>';}
 if(tag==='list'){
  const {format,start,showStart}=listInfo;
  if(format==='bullet')return'<ul>'+children+'</ul>';
  return '<ol'+(format==='1'?'':' type="'+format+'"')+(showStart?' start="'+start+'"':'')+'>'+children+'</ol>';
 }
 if(tag==='list-header')return '<li data-odt-list-header="true" style="list-style-type: none">'+children+'</li>';
 if(tag==='list-item'){
  const siblings=[...n.parentElement.children],header=siblings.some(x=>x.localName==='list-header');
  const first=header&&siblings.find(x=>x.localName==='list-item')===n;
  const value=attr('start-value')||(first?String(noteState.listStarts.get(n.parentElement)||1):'');
  const override=noteState.listStyles.get(attr('style-override'))?.get(listDepth)||noteState.listStyles.get(attr('style-override'))?.get(1);
  return '<li'+(/^\d{1,9}$/.test(value)&&Number(value)>0?' value="'+value+'"':'')+(override?' data-odt-list-format="'+override.format+'"'+(override.format==='bullet'?' style="list-style-type: disc"':' type="'+override.format+'"'):'')+'>'+children+'</li>';
 }
 if(tag==='table')return'<table>'+children+'</table>';
 if(tag==='table-row')return'<tr>'+children+'</tr>';
 if(tag==='table-cell'||tag==='table-header-cell')return'<td>'+children+'</td>';
 if(tag==='s')return' '.repeat(Math.max(1,Math.min(100,Number(attr('c')||1))));
 if(tag==='tab')return'\t';
 if(tag==='line-break')return'<br/>';
 if(tag==='image'){const href=n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('xlink:href')||'',path=cleanPath(href),out=imagePaths.get(path);return out?'<img src="../images/'+out.split('/').pop()+'"/>':'';}
 return children;
}
async function readOdt(file){const z=await unzip(file),mime=z.get('mimetype');if(!mime||utf8.decode(mime).trim()!=='application/vnd.oasis.opendocument.text')throw Error('Invalid ODT mimetype');const content=z.get('content.xml');if(!content)throw Error('ODT content.xml is missing');const d=xml(utf8.decode(content)),body=node(d,'text');if(!body)throw Error('ODT office:text body is missing');const styles=odtStyleMap([content,z.get('styles.xml')]),resources=[],imagePaths=new Map();for(const path of z.keys()){if(!path.startsWith('Pictures/'))continue;const data=z.get(path);if(!data)continue;const name=path.split('/').pop(),out='OEBPS/images/'+name;resources.push({sourcePath:out,path:out,media:({'png':'image/png','jpg':'image/jpeg','jpeg':'image/jpeg','gif':'image/gif','svg':'image/svg+xml','webp':'image/webp'})[name.split('.').pop().toLowerCase()]||'application/octet-stream',data});imagePaths.set(path,out);}const meta=z.get('meta.xml'),md=meta?xml(utf8.decode(meta)):null;const state={serial:0,refSerial:0,notes:[],refs:new Map(),listLast:new Map(),listIds:new Map(),listStyles:odtListStyleMap([content,z.get('styles.xml')])};
const main=[...body.childNodes].map(n=>odtRender(n,styles,imagePaths,state)).join('');
const notes=state.notes.map(n=>'<aside id="'+esc(n.target)+'" role="doc-'+n.kind+'" data-odt-note-label="'+esc(n.label)+'" data-odt-custom-label="'+esc(n.customLabel)+'">'+n.html+(state.refs.get(n.target)||[]).map(id=>'<a role="doc-backlink" href="#'+esc(id)+'">↩</a>').join('')+'</aside>').join('');
const chapters=[{title:'',html:sanitize(main+notes)}];return{title:val(md||d,'title')||file.name.replace(/\\.odt$/i,''),author:val(md||d,'creator'),language:val(md||d,'language')||'en',rights:md?[...md.getElementsByTagNameNS('*','user-defined')].find(n=>n.getAttributeNS('urn:oasis:names:tc:opendocument:xmlns:meta:1.0','name')==='rights')?.textContent.trim()||val(md,'rights'):'',chapters,resources};}
function odtListStylesXml(){
 const formats=[['BulletList',''],['NumberedList','1'],['NumberedListLowerAlpha','a'],['NumberedListUpperAlpha','A'],['NumberedListLowerRoman','i'],['NumberedListUpperRoman','I']];
 return formats.map(([name,format])=>{
  let levels='';
  for(let level=1;level<=10;level++)levels+=format
   ?'<text:list-level-style-number text:level="'+level+'" style:num-format="'+format+'" style:num-suffix="."/>'
   :'<text:list-level-style-bullet text:level="'+level+'" text:bullet-char="•"/>';
  return '<text:list-style style:name="'+name+'">'+levels+'</text:list-style>';
 }).join('');
}
function htmlToOdt(ch,b,imageIds){
 const d=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');
 const marks=(id,content)=>id?'<text:bookmark-start text:name="'+esc(id)+'"/>'+content+'<text:bookmark-end text:name="'+esc(id)+'"/>':content;
 const render=n=>{
  if(n.nodeType===3)return esc(n.nodeValue||'');
  if(n.nodeType!==1)return'';
  const tag=n.localName,id=n.getAttribute('id')||'';
  const note=b.wordNotes?.get(n.getAttribute('data-einkxt-word-note'));
  if(note){
   const target='einkxt-'+note.key,label=esc(note.odtCustomLabel||note.odtLabel||String(note.id));
   if(b.odtEmittedNotes.has(target))return '<text:note-ref text:ref-name="'+esc(target)+'" text:note-class="'+note.kind+'" text:reference-format="text">'+label+'</text:note-ref>';
   b.odtEmittedNotes.add(target);
   // ODF note bodies require blocks, including when a source note mixes
   // bare text or inline markup with paragraphs.
   const source=new DOMParser().parseFromString('<html><body>'+sanitize(note.html)+'</body></html>','text/html');
   const normalized=source.createElement('div');
   const appendBlocks=nodes=>{
    let paragraph=null;
    for(const child of nodes){
     const name=child.nodeType===1?child.localName:'';
     if(['div','section','article','aside'].includes(name)){paragraph=null;appendBlocks([...child.childNodes]);continue;}
     if(/^(?:p|h[1-6]|ul|ol|table|blockquote|pre)$/.test(name)){paragraph=null;normalized.append(child.cloneNode(true));continue;}
     if(!paragraph&&child.nodeType===3&&!child.textContent.trim())continue;
     if(!paragraph){paragraph=source.createElement('p');normalized.append(paragraph);}
     paragraph.append(child.cloneNode(true));
    }
   };
   appendBlocks([...source.body.childNodes]);
   const html=normalized.innerHTML||'<p></p>';
   const content=htmlToOdt({...b.chapters[note.index],html},b,imageIds);
   const custom=note.odtCustomLabel?' text:label="'+esc(note.odtCustomLabel)+'"':'';
   return '<text:note text:id="'+esc(target)+'" text:note-class="'+note.kind+'"><text:note-citation'+custom+'>'+label+'</text:note-citation><text:note-body>'+content+'</text:note-body></text:note>';
  }
  if(tag==='li'&&n.getAttribute('data-odt-list-header')==='true'){
   const blocks=[...n.childNodes].map(render).join('');
   return '<text:list-header>'+(blocks.startsWith('<text:p')||blocks.startsWith('<text:h')?blocks:'<text:p>'+blocks+'</text:p>')+'</text:list-header>';
  }
  if(tag==='li'){
   const parent=n.parentElement,items=parent?[...parent.children].filter(x=>x.localName==='li'&&!x.hasAttribute('data-odt-list-header')):[];
   const raw=n.getAttribute('value')||(items[0]===n&&parent?.localName==='ol'?parent.getAttribute('start')||'':'');
   const override={'1':'NumberedList','a':'NumberedListLowerAlpha','A':'NumberedListUpperAlpha','i':'NumberedListLowerRoman','I':'NumberedListUpperRoman','bullet':'BulletList'}[n.getAttribute('data-odt-list-format')];
   const start=(/^\d{1,9}$/.test(raw)&&Number(raw)>0?' text:start-value="'+raw+'"':'')+(override?' text:style-override="'+override+'"':'');
   let content='',inline='';
   const flush=()=>{if(inline){content+='<text:p>'+inline+'</text:p>';inline='';}};
   for(const child of n.childNodes){
    if(child.nodeType===1&&/^(?:p|h[1-6]|ul|ol|table|blockquote|pre)$/.test(child.localName)){flush();content+=render(child);}
    else inline+=render(child);
   }
   flush();
   return marks(id,'<text:list-item'+start+'>'+(content||'<text:p/>')+'</text:list-item>');
  }
  const children=[...n.childNodes].map(render).join('');
  if(tag==='p')return'<text:p>'+marks(id,children)+'</text:p>';
  if(/^h[1-6]$/.test(tag))return'<text:h text:outline-level="'+tag.slice(1)+'">'+marks(id,children)+'</text:h>';
  if(tag==='strong')return marks(id,'<text:span text:style-name="Strong">'+children+'</text:span>');
  if(tag==='em')return marks(id,'<text:span text:style-name="Emphasis">'+children+'</text:span>');
  if(tag==='del')return marks(id,'<text:span text:style-name="Strike">'+children+'</text:span>');
  if(tag==='sup')return marks(id,'<text:span text:style-name="Superscript">'+children+'</text:span>');
  if(tag==='sub')return marks(id,'<text:span text:style-name="Subscript">'+children+'</text:span>');
  if(tag==='br')return marks(id,'<text:line-break/>');
  if(tag==='a')return marks(id,'<text:a xlink:href="'+esc(n.getAttribute('href')||'')+'">'+children+'</text:a>');
  if(tag==='img'){
   const href=n.getAttribute('src')||'';let target;
   try{target=ch.sourcePath?pathResolve(pathBase(ch.sourcePath),href):pathResolve('OEBPS/text',href);}catch{return'';}
   const imageId=imageIds.get(target);
   const frame=imageId?'<draw:frame draw:style-name="Graphics" draw:name="'+imageId+'" text:anchor-type="as-char"><draw:image xlink:href="Pictures/'+imageId.split('/').pop()+'" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/></draw:frame>':'';
   return marks(id,frame);
  }
  if(tag==='ul'||tag==='ol'){
   const names={'1':'NumberedList','a':'NumberedListLowerAlpha','A':'NumberedListUpperAlpha','i':'NumberedListLowerRoman','I':'NumberedListUpperRoman'};
   const style=tag==='ol'?(names[n.getAttribute('type')||'1']||names['1']):'BulletList';
   return marks(id,'<text:list text:style-name="'+style+'">'+children+'</text:list>');
  }
  if(tag==='table')return marks(id,'<table:table>'+children+'</table:table>');
  if(tag==='tr')return marks(id,'<table:table-row>'+children+'</table:table-row>');
  if(tag==='td'||tag==='th')return marks(id,'<table:table-cell><text:p>'+children+'</text:p></table:table-cell>');
  return marks(id,children);
 };
 return [...d.body.childNodes].map(render).join('');
}
async function toOdt(b){b=prepareWordNotes(b);b.odtEmittedNotes=new Set();const entries=[['mimetype',enc.encode('application/vnd.oasis.opendocument.text')]],images=(b.resources||[]).filter(r=>/^image\//i.test(r.media||'')),imageIds=new Map(),pictureEntries=[],manifestItems=[];images.forEach((r,i)=>{const ext=(r.path.split('.').pop()||'bin').toLowerCase(),name='img'+(i+1)+'.'+ext,path='Pictures/'+name;imageIds.set(r.sourcePath||r.path,name);imageIds.set(r.path,name);pictureEntries.push([path,r.data]);manifestItems.push('<manifest:file-entry manifest:full-path="'+path+'" manifest:media-type="'+esc(r.media)+'"/>');});const content='<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.2"><office:automatic-styles><style:style style:name="Emphasis" style:family="text"><style:text-properties fo:font-style="italic"/></style:style><style:style style:name="Strong" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style><style:style style:name="Strike" style:family="text"><style:text-properties style:text-line-through-style="solid"/></style:style><style:style style:name="Superscript" style:family="text"><style:text-properties style:text-position="super 58%"/></style:style><style:style style:name="Subscript" style:family="text"><style:text-properties style:text-position="sub 58%"/></style:style></office:automatic-styles><office:body><office:text><text:h text:outline-level="1">'+esc(b.title)+'</text:h>'+b.chapters.map(c=>htmlToOdt(c,b,imageIds)).join('')+'</office:text></office:body></office:document-content>';const meta='<?xml version="1.0" encoding="UTF-8"?><office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" office:version="1.2"><office:meta><dc:title>'+esc(b.title)+'</dc:title><dc:creator>'+esc(b.author||'')+'</dc:creator><dc:language>'+esc(b.language||'en')+'</dc:language>'+(b.rights?'<meta:user-defined meta:name="rights">'+esc(b.rights)+'</meta:user-defined>':'')+'</office:meta></office:document-meta>';const styles='<?xml version="1.0" encoding="UTF-8"?><office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" office:version="1.2"><office:styles><style:default-style style:family="paragraph"><style:paragraph-properties/></style:default-style></office:styles></office:document-styles>';entries.push(['content.xml',enc.encode(content.replace('<office:automatic-styles>','<office:automatic-styles>'+odtListStylesXml()))],['meta.xml',enc.encode(meta)],['styles.xml',enc.encode(styles)],['META-INF/manifest.xml',enc.encode('<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'+manifestItems.join('')+'</manifest:manifest>')]);entries.push(...pictureEntries);return zip(entries,'application/vnd.oasis.opendocument.text');}
function docxRels(bytes){const map=new Map();if(!bytes)return map;const d=xml(utf8.decode(bytes));for(const r of nodes(d,'Relationship')){const id=r.getAttribute('Id'),target=r.getAttribute('Target'),type=r.getAttribute('Type')||'';if(id&&target)map.set(id,{target,type});}return map;}
const wordNs='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
function wordChild(el,name){return el?[...el.children].find(x=>x.localName===name):undefined;}
function wordVal(el,def=''){return el?.getAttributeNS(wordNs,'val')??el?.getAttribute('w:val')??def;}
function wordRunProps(props){
 const out={};if(!props)return out;
 for(const key of ['b','i','strike','dstrike']){const el=wordChild(props,key);if(el)out[key]=!['0','false','off'].includes(wordVal(el,'true').toLowerCase());}
 const align=wordChild(props,'vertAlign');if(align)out.vertAlign=wordVal(align,'baseline');
 return out;
}
function docxStyles(bytes){
 const map=new Map();if(!bytes)return map;
 const d=xml(utf8.decode(bytes));let defaultParagraph='';
 for(const st of nodes(d,'style')){
  const id=st.getAttributeNS(wordNs,'styleId')||st.getAttribute('w:styleId')||st.getAttribute('styleId');
  const type=st.getAttributeNS(wordNs,'type')||st.getAttribute('w:type')||'';
  if(!id)continue;
  const pp=wordChild(st,'pPr'),outline=wordVal(pp&&wordChild(pp,'outlineLvl'));
  map.set(id,{name:wordVal(wordChild(st,'name')),type,parent:wordVal(wordChild(st,'basedOn')),
   outline:/^[0-9]$/.test(outline)?Number(outline):null,run:wordRunProps(wordChild(st,'rPr'))});
  if(type==='paragraph'&&['1','true','on'].includes(st.getAttributeNS(wordNs,'default')||''))defaultParagraph=id;
 }
 const resolved=new Map();
 function resolve(id){
  if(resolved.has(id))return resolved.get(id);
  const chain=[],seen=new Set();let current=id;const kind=map.get(id)?.type;
  while(map.has(current)&&map.get(current).type===kind&&!seen.has(current)&&!resolved.has(current)){
   seen.add(current);chain.push(current);current=map.get(current).parent;
  }
  let value={...(map.get(current)?.type===kind?resolved.get(current)||{}:{})};
  for(const key of chain.reverse()){
   const style=map.get(key);value={...value};
   if(style.outline!==null)value.outline=style.outline;
   for(const [prop,enabled] of Object.entries(style.run)){
    if(prop==='vertAlign')value[prop]=enabled;
    else if(enabled)value[prop]=!value[prop];
   }
   resolved.set(key,value);
  }
  return resolved.get(id)||{};
 }
 for(const id of map.keys())resolve(id);
 for(const [id,style] of map)style.resolved=resolved.get(id)||{};
 map.defaultParagraph=defaultParagraph;
 return map;
}
function docxMediaType(path){const ext=path.split('.').pop().toLowerCase();return({'png':'image/png','jpg':'image/jpeg','jpeg':'image/jpeg','gif':'image/gif','svg':'image/svg+xml','bmp':'image/bmp','webp':'image/webp'})[ext]||'application/octet-stream';}
function docxNumbering(bytes){
 const result=new Map();if(!bytes)return result;
 const d=xml(utf8.decode(bytes)),abstracts=new Map();
 const attr=(n,k)=>n?.getAttributeNS(wordNs,k)||n?.getAttribute('w:'+k)||n?.getAttribute(k)||'';
 const level=n=>({format:attr(node(n,'numFmt'),'val')||'decimal',start:Number(attr(node(n,'start'),'val')||1),marker:attr(node(n,'lvlText'),'val').slice(0,256),legal:!!node(n,'isLgl')&&!['0','false','off'].includes(attr(node(n,'isLgl'),'val').toLowerCase())});
 for(const a of nodes(d,'abstractNum')){
  const levels=new Map();for(const l of [...a.children].filter(x=>x.localName==='lvl'))levels.set(Number(attr(l,'ilvl')),level(l));
  abstracts.set(attr(a,'abstractNumId'),levels);
 }
 for(const n of nodes(d,'num')){
  const levels=new Map(abstracts.get(attr(node(n,'abstractNumId'),'val'))||[]);
  for(const o of [...n.children].filter(x=>x.localName==='lvlOverride')){
   const index=Number(attr(o,'ilvl')),replacement=[...o.children].find(x=>x.localName==='lvl');
   if(replacement)levels.set(index,level(replacement));
   const start=[...o.children].find(x=>x.localName==='startOverride');
   if(start)levels.set(index,{...(levels.get(index)||{format:'decimal'}),start:Number(attr(start,'val'))});
  }
  result.set(attr(n,'numId'),levels);
 }
 return result;
}
function formatDocxCounter(value,format){
 if(['lowerLetter','upperLetter'].includes(format)&&value>0&&value<1000000){
  let s='';while(value){value--;s=String.fromCharCode(65+value%26)+s;value=Math.floor(value/26);}return format==='lowerLetter'?s.toLowerCase():s;
 }
 if(['lowerRoman','upperRoman'].includes(format)&&value>0&&value<4000){
  let s='';for(const [n,c] of [[1000,'M'],[900,'CM'],[500,'D'],[400,'CD'],[100,'C'],[90,'XC'],[50,'L'],[40,'XL'],[10,'X'],[9,'IX'],[5,'V'],[4,'IV'],[1,'I']]){s+=c.repeat(Math.floor(value/n));value%=n;}return format==='lowerRoman'?s.toLowerCase():s;
 }
 return format==='decimalZero'?String(value).padStart(2,'0'):String(value);
}
function restoreDocxLists(html,numbering){
 const d=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html');
 function visit(parent){
  let stack=[],stackIds=[],base=0;const counters=new Map();
  for(const p of [...parent.children]){
   const id=p.getAttribute('data-docx-num');
   if(!id){
    const left=Number(p.getAttribute('data-docx-indent')),target=stack.findLastIndex((_,index)=>left===720*(base+index+1));
    if(p.hasAttribute('data-docx-indent')&&target>=0&&stack[target].lastElementChild){
     p.removeAttribute('data-docx-indent');stack[target].lastElementChild.append(p);stack=stack.slice(0,target+1);stackIds=stackIds.slice(0,target+1);continue;
    }
    p.removeAttribute('data-docx-indent');stack=[];stackIds=[];if(p.localName==='td'||p.localName==='tr'||p.localName==='table')visit(p);continue;
   }
   const depth=Math.max(0,Math.min(8,Number(p.getAttribute('data-docx-level'))||0));
   const cfg=numbering.get(id)?.get(depth)||{format:'bullet',start:1};
   const tag=['bullet','none'].includes(cfg.format)?'ul':'ol';
   const make=()=>{const l=d.createElement(tag),type={lowerLetter:'a',upperLetter:'A',lowerRoman:'i',upperRoman:'I'}[cfg.format];if(tag==='ol'){if(type&&!cfg.legal)l.type=type;if(cfg.start!==1)l.start=cfg.start;}return l;};
   if(!stack.length||depth<base){const l=make();p.before(l);stack=[l];stackIds=[id];base=depth;}
   let index=Math.min(Math.max(0,depth-base),stack.length);
   if(index===0&&stackIds[0]!==id){const l=make();p.before(l);stack=[l];stackIds=[id];base=depth;}
   else if(index>0&&(index===stack.length||stackIds[index]!==id)){
    const last=stack[index-1].lastElementChild;
    if(last){const l=make();last.append(l);stack.splice(index,stack.length-index,l);stackIds.splice(index,stackIds.length-index,id);}
    else index--;
   }
   stack=stack.slice(0,index+1);stackIds=stackIds.slice(0,index+1);
   if(stack[index].localName!==tag){const l=make();stack[index].after(l);stack[index]=l;}
   const li=d.createElement('li');li.append(...p.childNodes);
   const counts=counters.get(id)||new Map(),levels=numbering.get(id);counters.set(id,counts);
   for(const k of counts.keys())if(k>depth)counts.delete(k);
   counts.set(depth,(counts.get(depth)??(cfg.start||1)-1)+1);
   if(tag==='ol'&&cfg.marker&&(cfg.marker!=='%'+(depth+1)+'.'||(cfg.format==='decimalZero'&&!cfg.legal))){
    const marker=cfg.marker.replace(/%([1-9])/g,(_,n)=>{const level=Number(n)-1,definition=levels?.get(level)||{format:'decimal',start:1};return formatDocxCounter(counts.get(level)??definition.start,cfg.legal?'decimal':definition.format);});
    li.style.listStyleType='none';li.prepend(d.createTextNode(marker+' '));
   }
   stack[index].append(li);p.remove();
  }
 }
 visit(d.body);return d.body.innerHTML;
}
function docxTable(n,styles,rels,images,noteRefs){
 const children=(el,tag)=>el?[...el.children].filter(x=>x.localName===tag):[];
 const child=(el,tag)=>children(el,tag)[0];
 const value=(el,def='')=>el?.getAttributeNS('http://schemas.openxmlformats.org/wordprocessingml/2006/main','val')??el?.getAttribute('w:val')??def;
 const rows=[];let active=new Map();
 for(const tr of children(n,'tr')){
  const cells=[];let column=Math.max(0,Math.min(4096,Number(value(child(child(tr,'trPr'),'gridBefore'),'0'))||0));const next=new Map(),extended=new Set();
  for(const tc of children(tr,'tc')){
   const props=child(tc,'tcPr'),width=Math.max(1,Math.min(4096,Number(value(child(props,'gridSpan'),'1'))||1)),merge=child(props,'vMerge');
   const origin=merge&&value(merge,'continue')!=='restart'?active.get(column):null;
   if(origin&&Array.from({length:width},(_,i)=>active.get(column+i)).every(x=>x===origin)){
    if(!extended.has(origin)){origin.height++;extended.add(origin);}
    for(const block of [...tc.children])if(block.localName!=='tcPr'&&
       (block.textContent.trim()||block.localName==='tbl'||block.getElementsByTagName('*').length&&
        [...block.getElementsByTagName('*')].some(x=>x.localName==='drawing')))
     origin.html+=docxRender(block,styles,rels,images,noteRefs);
    for(let i=0;i<width;i++)next.set(column+i,origin);
   }else{
    const cell={width,height:1,html:[...tc.children].filter(x=>x.localName!=='tcPr').map(x=>docxRender(x,styles,rels,images,noteRefs)).join('')};
    cells.push(cell);
    if(merge&&value(merge,'continue')==='restart')for(let i=0;i<width;i++)next.set(column+i,cell);
   }
   column+=width;
  }
  rows.push(cells);active=next;
 }
 return '<table>'+rows.map(cells=>'<tr>'+cells.map(c=>'<td'+(c.width>1?' colspan="'+c.width+'"':'')+(c.height>1?' rowspan="'+c.height+'"':'')+'>'+c.html+'</td>').join('')+'</tr>').join('')+'</table>';
}
function docxRender(n,styles,rels,images,noteRefs=new Map()){
 // Word text is carried by w:t; XML indentation between elements is not content.
 if(n.nodeType===3)return'';
 if(n.nodeType!==1)return'';
 const tag=n.localName;
 if(tag==='tbl')return docxTable(n,styles,rels,images,noteRefs);
 if(tag==='footnoteReference'||tag==='endnoteReference'){
  const kind=tag==='footnoteReference'?'footnote':'endnote',id=n.getAttributeNS(wordNs,'id')||n.getAttribute('w:id')||n.getAttribute('id')||'',note=noteRefs.get(kind+':'+id);
  if(!note)return'<span>[ '+kind+' unavailable ]</span>';
  const occurrence=++note.references;
  return'<sup><a id="docx-'+kind+'-ref-'+esc(id)+'-'+occurrence+'" href="#docx-'+kind+'-'+esc(id)+'" epub:type="noteref" role="doc-noteref">'+note.label+'</a></sup>';
 }
 const children=[...n.childNodes].map(x=>docxRender(x,styles,rels,images,noteRefs)).join('');
 if(tag==='t')return esc(n.textContent||'');
 if(tag==='tab')return'\\t';
 if(tag==='br'||tag==='cr')return'<br/>';
 if(tag==='p'){const props=wordChild(n,'pPr'),style=wordChild(props,'pStyle'),id=wordVal(style)||styles.defaultParagraph||'',name=styles.get(id)?.name||'',m=id.match(/(?:Heading|Заголовок)[ _-]*([1-6])/i)||name.match(/(?:Heading|Заголовок)\s*([1-6])/i);
  const direct=wordVal(wordChild(props,'outlineLvl')),outline=/^[0-9]$/.test(direct)?Number(direct):styles.get(id)?.resolved?.outline;
  const heading=outline!=null?(outline<9?Math.min(outline+1,6):0):m?Number(m[1]):id.toLowerCase()==='title'?1:0;
  if(heading)return '<h'+heading+'>'+children+'</h'+heading+'>';
  const num=props&&node(props,'numPr'),number=num&&node(num,'numId'),level=num&&node(num,'ilvl'),numId=wordVal(number);
  const ind=wordChild(props,'ind'),left=ind?.getAttributeNS(wordNs,'start')||ind?.getAttributeNS(wordNs,'left')||ind?.getAttribute('w:left')||'';
  const continuation=/^\d{1,7}$/.test(left)&&!ind?.hasAttributeNS(wordNs,'hanging')&&!ind?.hasAttributeNS(wordNs,'firstLine')?' data-docx-indent="'+left+'"':'';
  return numId&&numId!=='0'?'<p data-docx-num="'+esc(numId)+'" data-docx-level="'+esc(wordVal(level,'0'))+'">'+children+'</p>':'<p'+continuation+'>'+children+'</p>'; }
 if(tag==='r'){
  const rp=wordChild(n,'rPr');let paragraph=n.parentElement;
  while(paragraph&&paragraph.localName!=='p')paragraph=paragraph.parentElement;
  const pp=wordChild(paragraph,'pPr'),pid=wordVal(wordChild(pp,'pStyle'))||styles.defaultParagraph||'';
  const base=styles.get(pid)?.resolved||{},values={...base};
  const character=styles.get(wordVal(wordChild(rp,'rStyle')))?.resolved||{};
  for(const key of ['b','i','strike','dstrike'])if(character[key])values[key]=!values[key];
  if(character.vertAlign)values.vertAlign=character.vertAlign;
  Object.assign(values,wordRunProps(rp));
  const tags=[values.b?'strong':'',values.i?'em':'',values.strike||values.dstrike?'del':'',values.vertAlign==='superscript'?'sup':values.vertAlign==='subscript'?'sub':''].filter(Boolean);
  return tags.map(t=>'<'+t+'>').join('')+children+tags.slice().reverse().map(t=>'</'+t+'>').join('');
 }
 if(tag==='hyperlink'){const id=n.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','id')||n.getAttribute('r:id'),rel=rels.get(id),anchor=n.getAttributeNS('http://schemas.openxmlformats.org/wordprocessingml/2006/main','anchor')||n.getAttribute('w:anchor')||n.getAttribute('anchor')||'',href=anchor?'#'+anchor:rel?.target||'';return href?'<a href="'+esc(href)+'">'+children+'</a>':children;}
 if(tag==='tbl')return'<table>'+children+'</table>';
 if(tag==='tr')return'<tr>'+children+'</tr>';
 if(tag==='tc')return'<td>'+children+'</td>';
 if(tag==='drawing'){const blip=node(n,'blip'),id=blip?.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','embed')||blip?.getAttribute('r:embed'),path=images.get(id);return path?'<img src="../images/'+path.split('/').pop()+'"/>':'';}
 if(tag==='bookmarkStart'){const name=n.getAttributeNS('http://schemas.openxmlformats.org/wordprocessingml/2006/main','name')||n.getAttribute('w:name')||n.getAttribute('name')||'';return name?'<span id="'+esc(name)+'"></span>':'';}
 if(tag==='body'||tag==='document'||tag==='tblGrid'||tag==='pPr'||tag==='rPr'||tag==='sectPr'||tag==='bookmarkEnd'||tag==='proofErr')return children;
 if(tag==='sdt'||tag==='sdtContent'||tag==='smartTag')return children;
 return children;
}
async function readDocx(file){
 const z=await unzip(file),doc=z.get('word/document.xml');
 if(!doc)throw Error('DOCX word/document.xml is missing');
 const rels=docxRels(z.get('word/_rels/document.xml.rels')),styles=docxStyles(z.get('word/styles.xml')),resources=[],images=new Map();
 for(const [id,rel]of rels){if(!/image/i.test(rel.type))continue;const path=pathResolve('word',rel.target),data=z.get(path);if(!data)continue;const name=path.split('/').pop(),out='OEBPS/images/'+name;resources.push({sourcePath:out,path:out,media:docxMediaType(path),data});images.set(id,out);}
 const noteRefs=new Map(),notes=[];
 for(const kind of ['footnote','endnote']){
  const rel= [...rels.values()].find(item=>item.type.endsWith('/'+kind+'s'));
  const part=rel?pathResolve('word',rel.target):'word/'+kind+'s.xml',bytes=z.get(part);
  if(!bytes)continue;
  const noteRoot=xml(utf8.decode(bytes));let label=0;
  for(const entry of nodes(noteRoot,kind)){
   const id=entry.getAttributeNS(wordNs,'id')||entry.getAttribute('w:id')||entry.getAttribute('id')||'',type=entry.getAttributeNS(wordNs,'type')||entry.getAttribute('w:type')||entry.getAttribute('type')||'';
   if(!id||['separator','continuationSeparator','continuationNotice'].includes(type))continue;
   const note={id,label:++label,references:0,html:''};noteRefs.set(kind+':'+id,note);
   notes.push({kind,...note,html:[...entry.childNodes].map(child=>docxRender(child,styles,rels,images,noteRefs)).join('')});
  }
 }
 const d=xml(utf8.decode(doc)),body=node(d,'body');
 if(!body)throw Error('DOCX document body is missing');
 const core=z.get('docProps/core.xml'),meta=core?xml(utf8.decode(core)):null;
 const bodyHtml=restoreDocxLists([...body.childNodes].map(n=>docxRender(n,styles,rels,images,noteRefs)).join(''),docxNumbering(z.get('word/numbering.xml')));
 const noteHtml=notes.map(note=>{const parsed=noteRefs.get(note.kind+':'+note.id),backlinks=Array.from({length:parsed?.references||0},(_,index)=>'<a href="#docx-'+note.kind+'-ref-'+esc(note.id)+'-'+(index+1)+'" epub:type="backlink" role="doc-backlink">↩</a>').join(' ');return'<aside id="docx-'+note.kind+'-'+esc(note.id)+'" epub:type="'+note.kind+'" role="doc-'+note.kind+'">'+note.html+(backlinks?'<p>'+backlinks+'</p>':'')+'</aside>';}).join('');
 const html=bodyHtml+noteHtml;
 const custom=z.get('docProps/custom.xml'),customDoc=custom?xml(utf8.decode(custom)):null;
 const rights=customDoc?[...customDoc.getElementsByTagNameNS('*','property')].find(n=>n.getAttribute('name')==='EInkXT.Rights')?.textContent.trim()||'':'';
 return{title:val(meta||d,'title')||file.name.replace(/\.docx$/i,''),author:val(meta||d,'creator'),language:val(meta||d,'language')||'en',rights,chapters:[{title:'',html:sanitize(html)}],resources};
}
// Preserve HTML table spans as Word grid spans and vertical merge continuations.
function renderDocxTable(table,render,style){
 const rows=[...table.rows];let active=new Map(),output='';
 for(let ri=0;ri<rows.length;ri++){
  const next=new Map();let column=0,cells='';
  function continuations(){
   while(active.has(column)){
    const {width,remaining}=active.get(column);
    cells+='<w:tc><w:tcPr>'+(width>1?'<w:gridSpan w:val="'+width+'"/>':'')+'<w:vMerge/></w:tcPr><w:p/></w:tc>';
    if(remaining>1)next.set(column,{width,remaining:remaining-1});
    column+=width;
   }
  }
  for(const cell of rows[ri].cells){
   continuations();
   const width=Math.max(1,Math.min(1000,cell.colSpan||1));
   const height=cell.rowSpan===0?rows.length-ri:Math.max(1,Math.min(rows.length-ri,cell.rowSpan||1));
   cells+=render(cell,style);
   if(height>1)next.set(column,{width,remaining:height-1});
   column+=width;
  }
  continuations();active=next;output+='<w:tr>'+cells+'</w:tr>';
 }
 return '<w:tbl>'+output+'</w:tbl>';
}
// Promote explicitly marked EPUB/HTML notes into native Word note parts.
function prepareWordNotes(book){
 book=materializeExternalNotes(book);
 const context=fictionBookTargets(book), docs=book.chapters.map(ch=>new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html'));
 const targets=new Map(), notes=[], byKey=new Map(), counters={footnote:0,endnote:0};
 for(const [index,doc] of docs.entries()){
  for(const el of doc.body.querySelectorAll('[data-einkxt-word-note]'))el.removeAttribute('data-einkxt-word-note');
  for(const el of doc.body.querySelectorAll('[id]')){
   const tokens=semanticTokens(el),kind=tokens.has('endnote')||tokens.has('doc-endnote')?'endnote':tokens.has('footnote')||tokens.has('doc-footnote')?'footnote':null;
   const target=context.targets.get(context.paths[index]+'\0'+el.id);
   if(kind&&target)targets.set(target,{index,el,kind});
  }
 }
 for(const [index,doc] of docs.entries()){
  for(const anchor of doc.body.querySelectorAll('a[href]')){
   const tokens=semanticTokens(anchor);
   if(!tokens.has('noteref')&&!tokens.has('doc-noteref'))continue;
   const target=context.resolve(index,anchor.getAttribute('href')||''), found=targets.get(target);
   if(!found)continue;
   let note=byKey.get(target);
   if(!note){
    const id=++counters[found.kind], copy=found.el.cloneNode(true);
    for(const link of copy.querySelectorAll('a')){const t=semanticTokens(link);if(t.has('backlink')||t.has('doc-backlink'))link.remove();}
    const key=found.kind+'-'+id;
    note={key,kind:found.kind,id,index:found.index,html:copy.innerHTML,
     odtLabel:found.el.getAttribute('data-odt-note-label')||'',
     odtCustomLabel:found.el.getAttribute('data-odt-custom-label')||''};byKey.set(target,note);notes.push(note);
   }
   const marker=doc.createElement('span');marker.setAttribute('data-einkxt-word-note',note.key);anchor.replaceWith(marker);
  }
 }
 for(const [target,note] of byKey){const found=targets.get(target);found.el.remove();}
 return {...book,chapters:book.chapters.map((ch,i)=>({...ch,html:docs[i].body.innerHTML})),wordNotes:new Map(notes.map(n=>[n.key,n]))};
}
function docxListNumbering(instances){
 const formats=['bullet','decimal','lowerLetter','upperLetter','lowerRoman','upperRoman'];
 const bullets=['•','◦','▪','▫','●','○','■','□','‣'];
 const abstracts=formats.map((format,id)=>{
  let levels='';
  for(let level=0;level<9;level++){
   const pos=720*(level+1),marker=format==='bullet'?bullets[level]:'%'+(level+1)+'.';
   levels+='<w:lvl w:ilvl="'+level+'"><w:start w:val="1"/><w:numFmt w:val="'+format+'"/><w:lvlText w:val="'+marker+'"/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="'+pos+'"/></w:tabs><w:ind w:left="'+pos+'" w:hanging="360"/></w:pPr></w:lvl>';
  }
  return '<w:abstractNum w:abstractNumId="'+id+'"><w:multiLevelType w:val="multilevel"/>'+levels+'</w:abstractNum>';
 }).join('');
 const nums=instances.map(({format,level,start},index)=>{
  const override=start===1?'':'<w:lvlOverride w:ilvl="'+level+'"><w:startOverride w:val="'+start+'"/></w:lvlOverride>';
  return '<w:num w:numId="'+(index+1)+'"><w:abstractNumId w:val="'+formats.indexOf(format)+'"/>'+override+'</w:num>';
 }).join('');
 return '<?xml version="1.0" encoding="UTF-8"?><w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'+abstracts+nums+'</w:numbering>';
}
function htmlToDocx(ch,b,imageIds,imageSizes,drawingIds,linkIds,bookmarkIds,chapterIndex){const d=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');const run=(text,style={})=>{const props=(style.bold?'<w:b/>':'')+(style.italic?'<w:i/>':'')+(style.strike?'<w:strike/>':'');return'<w:r>'+(props?'<w:rPr>'+props+'</w:rPr>':'')+'<w:t xml:space="preserve">'+esc(text)+'</w:t></w:r>';},renderElement=(n,style={})=>{if(n.nodeType===3)return run(n.nodeValue||'',style);if(n.nodeType!==1)return'';const tag=n.localName;if(tag==='li'&&style.listHeader)return [...n.childNodes].map(x=>x.nodeType===1&&x.localName==='p'?render(x,{}):'<w:p>'+render(x,{})+'</w:p>').join('');if(tag==='ol'||tag==='ul')return renderList(n,0,style);if(tag==='li'&&style.listContext)return renderListItem(n,style);if(tag==='span'){const note=b.wordNotes?.get(n.getAttribute('data-einkxt-word-note'));if(note)return '<w:r><w:'+note.kind+'Reference w:id="'+note.id+'"/></w:r>'; }if(tag==='table')return renderDocxTable(n,render,style);if(tag==='td'||tag==='th'){const cellStyle=tag==='th'?{...style,bold:true}:style,hasBlocks=[...n.childNodes].some(x=>x.nodeType===1&&(/^(p|h[1-6]|ul|ol|table)$/.test(x.localName))),cellContent=hasBlocks?[...n.childNodes].map(x=>render(x,cellStyle)).join(''):'<w:p>'+[...n.childNodes].map(x=>render(x,cellStyle)).join('')+'</w:p>';const width=Math.max(1,Math.min(1000,n.colSpan||1)),height=n.rowSpan===0?2:Math.max(1,n.rowSpan||1),props=(width>1?'<w:gridSpan w:val="'+width+'"/>':'')+(height>1?'<w:vMerge w:val="restart"/>':'');return'<w:tc>'+(props?'<w:tcPr>'+props+'</w:tcPr>':'')+(cellContent||'<w:p></w:p>')+([...n.children].at(-1)?.localName==='table'?'<w:p/>':'')+'</w:tc>';}const children=[...n.childNodes].map(x=>render(x,style)).join('');if(tag==='p')return'<w:p>'+children+'</w:p>';if(/^h[1-6]$/.test(tag))return'<w:p><w:pPr><w:pStyle w:val="Heading'+tag.slice(1)+'"/></w:pPr>'+children+'</w:p>';if(tag==='strong')return [...n.childNodes].map(x=>render(x,{...style,bold:true})).join('');if(tag==='em')return [...n.childNodes].map(x=>render(x,{...style,italic:true})).join('');if(tag==='del')return [...n.childNodes].map(x=>render(x,{...style,strike:true})).join('');if(tag==='br')return'<w:r><w:br/></w:r>';if(tag==='a'){const href=n.getAttribute('href')||'',rel=linkIds.get(chapterIndex+'\0'+href)||linkIds.get('external:'+href);if(typeof rel==='string')return'<w:hyperlink r:id="'+rel+'">'+children+'</w:hyperlink>';if(rel&&rel.anchor)return'<w:hyperlink w:anchor="'+esc(rel.anchor)+'">'+children+'</w:hyperlink>';return children;}if(tag==='li')return'<w:p>'+run('• ')+children+'</w:p>';if(tag==='img'){const href=n.getAttribute('src')||'';let target;try{target=ch.sourcePath?pathResolve(pathBase(ch.sourcePath),href):pathResolve('OEBPS/text',href);}catch{return'';}const rid=imageIds.get(target);if(!rid)return '';const drawingId=drawingIds.next++,size=imageSizes.get(rid)||{width:96,height:96},scale=Math.min(1,5486400/(size.width*9525),7772400/(size.height*9525)),cx=Math.max(1,Math.round(size.width*9525*scale)),cy=Math.max(1,Math.round(size.height*9525*scale));return'<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="'+cx+'" cy="'+cy+'"/><wp:docPr id="'+drawingId+'" name="Image"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="'+drawingId+'" name="image"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="'+rid+'"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="'+cx+'" cy="'+cy+'"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>';}if(tag==='ul'||tag==='ol')return children;if(tag==='table')return'<w:tbl>'+children+'</w:tbl>';if(tag==='tr')return'<w:tr>'+children+'</w:tr>';return children;};const render=(n,style={})=>{if(n.nodeType!==1)return renderElement(n,style);const rawId=n.getAttribute('id')||'',bookmark=bookmarkIds.get(rawId);let content=renderElement(n,style);if(!bookmark)return content;const start='<w:bookmarkStart w:id="'+bookmark.id+'" w:name="'+esc(bookmark.name)+'"/>',end='<w:bookmarkEnd w:id="'+bookmark.id+'"/>';if(content.startsWith('<w:p')){content=content.replace(/^(<w:p[^>]*>)(<w:pPr>[\s\S]*?<\/w:pPr>)?/,'$1$2'+start);const last=content.lastIndexOf('</w:p>');if(last>=0)return content.slice(0,last)+end+content.slice(last);}return start+content+end;};function renderList(list,depth,style){
  const level=Math.min(8,depth),format=list.localName==='ul'?'bullet':({'1':'decimal','a':'lowerLetter','A':'upperLetter','i':'lowerRoman','I':'upperRoman'}[list.getAttribute('type')||'1']||'decimal');
  const positive=(raw,fallback)=>/^\d{1,9}$/.test(raw||'')&&Number(raw)>0?Number(raw):fallback;
  let current=positive(list.getAttribute('start'),1),id=0;
  const allocate=(start,selected)=>{b.docxListNumbers.push({format:selected,level,start});return b.docxListNumbers.length;};
  let activeFormat=format;
  id=allocate(current,activeFormat);
  return [...list.children].filter(x=>x.localName==='li').map(item=>{
   if(item.hasAttribute('data-odt-list-header'))return render(item,{...style,listHeader:true});
   const value=positive(item.getAttribute('value'),current);
   const itemFormat=({'1':'decimal','a':'lowerLetter','A':'upperLetter','i':'lowerRoman','I':'upperRoman','bullet':'bullet'})[item.getAttribute('data-odt-list-format')]||format;
   if(value!==current||itemFormat!==activeFormat){current=value;activeFormat=itemFormat;id=allocate(current,activeFormat);}
   current++;
   return render(item,{...style,listContext:{id,level}});
  }).join('');
 }
 function renderListItem(item,style){
  const {listContext,...plainStyle}=style;
  const props='<w:numPr><w:ilvl w:val="'+listContext.level+'"/><w:numId w:val="'+listContext.id+'"/></w:numPr>';
  let result='',inline='',numbered=false;
  const number=paragraph=>{
   if(numbered){
    const indent='<w:ind w:left="'+(720*(listContext.level+1))+'"/>';
    return paragraph.includes('<w:pPr>')?paragraph.replace('</w:pPr>',indent+'</w:pPr>'):paragraph.replace('<w:p>','<w:p><w:pPr>'+indent+'</w:pPr>');
   }
   numbered=true;
   return paragraph.includes('<w:pPr>')?paragraph.replace('<w:pPr>','<w:pPr>'+props):paragraph.replace('<w:p>','<w:p><w:pPr>'+props+'</w:pPr>');
  };
  const flush=()=>{if(inline){result+=number('<w:p>'+inline+'</w:p>');inline='';}};
  for(const child of item.childNodes){
   const tag=child.nodeType===1?child.localName:'';
   if(tag==='ol'||tag==='ul'){
    flush();if(!numbered)result+=number('<w:p></w:p>');
    result+=renderList(child,listContext.level+1,plainStyle);
   }else if(tag==='p'||/^h[1-6]$/.test(tag)){
    flush();result+=number(render(child,plainStyle));
   }else if(tag==='table'){
    flush();if(!numbered)result+=number('<w:p></w:p>');
    result+=render(child,plainStyle);
   }else if(child.nodeType!==3||child.textContent.trim()||inline)inline+=render(child,plainStyle);
  }
  flush();if(!numbered)result+=number('<w:p></w:p>');
  return result;
 }
 return[...d.body.childNodes].map(render).join('');}
async function toDocx(b){b=prepareWordNotes(b);b.docxListNumbers=[];const entries=[],images=(b.resources||[]).filter(r=>/^image\//i.test(r.media||'')),imageIds=new Map(),imageRels=[],mediaEntries=[],contentTypes=new Set();images.forEach((r,i)=>{const ext=(r.path.split('.').pop()||'bin').toLowerCase(),name='image'+(i+1)+'.'+ext,rid='rId'+(i+2),target='media/'+name;imageIds.set(r.sourcePath||r.path,rid);imageIds.set(r.path,rid);imageRels.push('<Relationship Id="'+rid+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="'+target+'"/>');mediaEntries.push(['word/'+target,r.data]);contentTypes.add(ext);});const imageSizes=new Map();for(const resource of images){const rid=imageIds.get(resource.sourcePath||resource.path);try{const bitmap=await createImageBitmap(new Blob([resource.data],{type:resource.media||'application/octet-stream'}));imageSizes.set(rid,{width:bitmap.width,height:bitmap.height});bitmap.close();}catch{}}const drawingIds={next:1},linkIds=new Map(),bookmarkMaps=b.chapters.map(()=>new Map()),linkRels=[],usedBookmarkNames=new Set();let nextRel=images.length+2,bookmarkSeq=1;for(let chapterIndex=0;chapterIndex<b.chapters.length;chapterIndex++){const chapter=b.chapters[chapterIndex],doc=new DOMParser().parseFromString('<html><body>'+sanitize(chapter.html)+'</body></html>','text/html'),bookmarkIds=bookmarkMaps[chapterIndex];for(const el of doc.body.querySelectorAll('[id]')){const raw=el.getAttribute('id')||'';if(!raw||bookmarkIds.has(raw))continue;let name=raw.replace(/[^A-Za-z0-9_]/g,'_');if(!/^[A-Za-z]/.test(name))name='b_'+name;name=name.slice(0,40);if(usedBookmarkNames.has(name)){const suffix='_'+bookmarkSeq;name=name.slice(0,40-suffix.length)+suffix;}usedBookmarkNames.add(name);bookmarkIds.set(raw,{id:bookmarkSeq++,name});}}for(let chapterIndex=0;chapterIndex<b.chapters.length;chapterIndex++){const chapter=b.chapters[chapterIndex],doc=new DOMParser().parseFromString('<html><body>'+sanitize(chapter.html)+'</body></html>','text/html');for(const note of b.wordNotes.values())if(note.index===chapterIndex)doc.body.insertAdjacentHTML('beforeend',sanitize(note.html));for(const a of doc.body.querySelectorAll('a[href]')){const href=a.getAttribute('href')||'';if(/^https?:|mailto:/i.test(href)){const key='external:'+href;if(!linkIds.has(key)){const rid='rId'+nextRel++;linkIds.set(key,rid);linkRels.push('<Relationship Id="'+rid+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="'+esc(href)+'" TargetMode="External"/>');}continue;}let targetIndex=chapterIndex,fragment='',ref=href;const hash=href.indexOf('#');if(hash>=0){ref=href.slice(0,hash);fragment=href.slice(hash+1);try{fragment=decodeURIComponent(fragment);}catch{}}if(ref){if(!chapter.sourcePath||!b.spineMap)continue;let resolved;try{resolved=pathResolve(pathBase(chapter.sourcePath),ref);}catch{continue;}const found=b.spineMap.get(resolved);if(found===undefined)continue;targetIndex=found;}if(!fragment)continue;const bookmark=bookmarkMaps[targetIndex]?.get(fragment);if(bookmark)linkIds.set(chapterIndex+'\0'+href,{anchor:bookmark.name});}}const documentXml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body><w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t>'+esc(b.title)+'</w:t></w:r></w:p>'+b.chapters.map((c,i)=>htmlToDocx(c,b,imageIds,imageSizes,drawingIds,linkIds,bookmarkMaps[i],i)).join('')+'<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>';
const noteEntries=[],noteOverrides=[];
for(const kind of ['footnote','endnote']){
 const notes=[...b.wordNotes.values()].filter(n=>n.kind===kind);if(!notes.length)continue;
 const plural=kind+'s',rid='rId'+nextRel++;
 linkRels.push('<Relationship Id="'+rid+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'+plural+'" Target="'+plural+'.xml"/>');
 const ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
 let body='<w:'+kind+' w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:'+kind+'><w:'+kind+' w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:'+kind+'>';
 for(const note of notes){
  const chapter=b.chapters[note.index], html=/<(?:p|div|section|li|table|h[1-6])(?:\s|>)/i.test(note.html)?note.html:'<p>'+note.html+'</p>';
  let content=htmlToDocx({...chapter,html},b,imageIds,imageSizes,drawingIds,linkIds,bookmarkMaps[note.index],note.index);
  if(!content.startsWith('<w:p>'))content='<w:p><w:r><w:'+kind+'Ref/></w:r></w:p>'+content;
  else content=content.replace('<w:p>','<w:p><w:r><w:'+kind+'Ref/></w:r>');
  body+='<w:'+kind+' w:id="'+note.id+'">'+content+'</w:'+kind+'>';
 }
 const xml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:'+plural+' xmlns:w="'+ns+'" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'+body+'</w:'+plural+'>';
 noteEntries.push(['word/'+plural+'.xml',enc.encode(xml)]);
 noteOverrides.push('<Override PartName="/word/'+plural+'.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.'+plural+'+xml"/>');
}
let numberingEntry=[],numberingOverride=[];
if(b.docxListNumbers.length){
 const rid='rId'+nextRel++;
 linkRels.push('<Relationship Id="'+rid+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>');
 numberingEntry=[['word/numbering.xml',enc.encode(docxListNumbering(b.docxListNumbers))]];
 numberingOverride=['<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'];
}
const rels='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'+imageRels.join('')+linkRels.join('')+'</Relationships>';
const rootRels='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'+(b.rights?'<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>':'')+'</Relationships>';
const styles='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style>'+[1,2,3,4,5,6].map(i=>'<w:style w:type="paragraph" w:styleId="Heading'+i+'"><w:name w:val="heading '+i+'"/><w:basedOn w:val="Normal"/></w:style>').join('')+'</w:styles>';
const core='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>'+esc(b.title)+'</dc:title><dc:creator>'+esc(b.author||'')+'</dc:creator></cp:coreProperties>';
const defaults=[['rels','application/vnd.openxmlformats-package.relationships+xml'],['xml','application/xml'],...([...contentTypes].map(ext=>[ext,docxMediaType('x.'+ext)]))].map(([ext,type])=>'<Default Extension="'+ext+'" ContentType="'+type+'"/>').join('');
const ct='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+defaults+'<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'+(b.rights?'<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>':'')+''+noteOverrides.join('')+numberingOverride.join('')+'</Types>';
entries.push(['[Content_Types].xml',enc.encode(ct)],['_rels/.rels',enc.encode(rootRels)],['word/document.xml',enc.encode(documentXml)],['word/_rels/document.xml.rels',enc.encode(rels)],['word/styles.xml',enc.encode(styles)],['docProps/core.xml',enc.encode(core)]);if(b.rights){const custom='<?xml version="1.0" encoding="UTF-8"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="EInkXT.Rights"><vt:lpwstr>'+esc(b.rights)+'</vt:lpwstr></property></Properties>';entries.push(['docProps/custom.xml',enc.encode(custom)]);}entries.push(...mediaEntries,...noteEntries,...numberingEntry);return zip(entries,'application/vnd.openxmlformats-officedocument.wordprocessingml.document');}
function pdfSelectableText(content,page){
 const [left,bottom,right,top]=page.view,width=right-left,height=top-bottom;
 const items=content.items.filter(item=>item.str&&(!item.transform||
  (item.transform[4]>=left&&item.transform[4]<=right&&item.transform[5]>=bottom&&item.transform[5]<=top)));
 const format=entries=>{
  const lines=[];let line='',lastY=null;
  for(const item of entries){const y=item.transform?.[5]??lastY;if(lastY!==null&&y!==null&&Math.abs(y-lastY)>4){if(line.trim())lines.push(line.trim());line='';}
   line+=(line?' ':'')+item.str;if(item.hasEOL){if(line.trim())lines.push(line.trim());line='';}lastY=y;}
  if(line.trim())lines.push(line.trim());return lines.join('\n').trim();
 };
 if(page.rotate||width<=0||height<=0||items.length<6||items.length>20000||items.some(item=>!item.transform||item.dir==='rtl'||item.transform[0]<=0||Math.abs(item.transform[1])>item.transform[0]*.05))return format(items);
 const midpoint=left+width/2,a=items.filter(i=>i.transform[4]<midpoint-width*.10),b=items.filter(i=>i.transform[4]>midpoint+width*.02);
 if(a.length<3||b.length<3||a.length+b.length!==items.length)return format(items);
 const ys=arr=>arr.map(i=>i.transform[5]),ay=ys(a),by=ys(b);
 if(Math.min(Math.max(...ay),Math.max(...by))-Math.max(Math.min(...ay),Math.min(...by))<height*.10)return format(items);
 const ordered=arr=>[...arr].sort((a,b)=>Math.abs(a.transform[5]-b.transform[5])>4?b.transform[5]-a.transform[5]:a.transform[4]-b.transform[4]);
 return format(ordered(a))+'\n'+format(ordered(b));
}
async function readPdf(file,opts={}){
 if(file.size>256*1024*1024)throw Error('PDF exceeds the 256 MiB browser limit.');
 const mode=opts.pdf_ocr_mode||'auto',dpi=Math.max(150,Math.min(600,Number(opts.pdf_ocr_dpi)||300)),maxOcrPixels=20000000;
 const language=String(opts.pdf_ocr_language||'rus+eng').trim();
 if(!['auto','all','off'].includes(mode))throw Error('Unsupported PDF OCR mode.');
 if(!/^[a-z]{3}(?:\+[a-z]{3}){0,1}$/i.test(language))throw Error('OCR languages must be three-letter codes joined with +, for example rus+eng.');
 if(language.split('+').some(code=>!['rus','eng'].includes(code.toLowerCase())))throw Error('The browser edition bundles Russian and English OCR models only.');
 const localBase=new URL('./vendor/pdfjs/',import.meta.url);
 let assetBase=localBase,pdfjs;
 try{pdfjs=await import(new URL('build/pdf.mjs',localBase));}
 catch(localError){
  assetBase=new URL('https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/');
  try{pdfjs=await import(new URL('build/pdf.mjs',assetBase));}
  catch(remoteError){throw Error('PDF.js could not be loaded from bundled assets or the pinned CDN fallback. Local: '+localError.message+'; CDN: '+remoteError.message);}
 }
 pdfjs.GlobalWorkerOptions.workerSrc=new URL('build/pdf.worker.mjs',assetBase).href;
 pdfjs.GlobalWorkerOptions.cMapUrl=new URL('cmaps/',assetBase).href;
 pdfjs.GlobalWorkerOptions.cMapPacked=true;
 pdfjs.GlobalWorkerOptions.standardFontDataUrl=new URL('standard_fonts/',assetBase).href;
 pdfjs.GlobalWorkerOptions.wasmUrl=new URL('wasm/',assetBase).href;
 const task=pdfjs.getDocument({data:await file.arrayBuffer()});
 let worker=null,doc;
 try{
  doc=await task.promise;
  if(doc.numPages>20000)throw Error('PDF exceeds the 20,000-page browser safety limit.');
  const meta=await doc.getMetadata().catch(()=>({info:{}})),info=meta.info||{},chapters=[];
  let totalChars=0,ocrPages=0;
  for(let i=1;i<=doc.numPages;i++){
   const page=await doc.getPage(i);
   let canvas=null;
   try{
    const content=await page.getTextContent(),selectable=pdfSelectableText(content,page);
    const wantsOcr=mode==='all'||(mode==='auto'&&selectable.replace(/\s/g,'').length<24);
    let text=selectable;
    if(wantsOcr&&mode!=='off'){
     if(++ocrPages>1000)throw Error('PDF OCR is limited to 1,000 pages per file.');
     if(!worker){
      opts.onProgress?.({phase:'loading'});
      try{
       if(!window.Tesseract?.createWorker){
        await new Promise((resolve,reject)=>{const script=document.createElement('script');script.src=new URL('./vendor/tesseract/tesseract.min.js',import.meta.url).href;script.async=true;script.onload=resolve;script.onerror=()=>reject(Error('Could not load the bundled OCR engine. Check that the website assets are available and retry.'));document.head.append(script);});
       }
       if(!window.Tesseract?.createWorker)throw Error('The OCR engine loaded without a browser API.');
       worker=await window.Tesseract.createWorker(language,1,{workerPath:new URL('./vendor/tesseract/worker.min.js',import.meta.url).href,corePath:new URL('./vendor/tesseract-core/',import.meta.url).href,langPath:new URL('./vendor/tessdata/',import.meta.url).href.replace(/\/$/,''),gzip:true,logger:()=>{}});
      }catch(error){throw Error('PDF OCR could not start: '+(error?.message||error)+'. The OCR runtime or language model is missing from this website build; your PDF stays in this browser.');}
     }
     const rawViewport=page.getViewport({scale:dpi/72}),pixels=rawViewport.width*rawViewport.height,scale=pixels>maxOcrPixels?dpi/72*Math.sqrt(maxOcrPixels/pixels):dpi/72,viewport=page.getViewport({scale});
     canvas=document.createElement('canvas');
     const context=canvas.getContext('2d',{alpha:false});
     if(!context)throw Error('Could not create a canvas for PDF OCR.');
     canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
     if(canvas.width*canvas.height>maxOcrPixels)throw Error('A PDF page exceeds the 20-megapixel OCR safety limit.');
     context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
     await page.render({canvasContext:context,viewport}).promise;
     opts.onProgress?.({phase:'recognizing',page:i,total:doc.numPages});
     const result=await worker.recognize(canvas),recognized=String(result?.data?.text||'').trim();
     if(recognized)text=recognized;
    }
    totalChars+=text.length;if(totalChars>16000000)throw Error('PDF text exceeds the 16-million-character browser safety limit.');
    chapters.push({title:'Page '+i,html:txtHtml(text,{txt_line_mode:'lines'})});
   }finally{
    if(canvas){canvas.width=0;canvas.height=0;}
    try{page.cleanup();}catch{}
   }
  }
  if(mode==='off'&&!chapters.some(ch=>ch.html.replace(/<[^>]*>/g,'').trim()))throw Error('This PDF contains no selectable text and OCR is switched off.');
  if(!chapters.some(ch=>ch.html.replace(/<[^>]*>/g,'').trim()))throw Error('No readable text was found in the PDF. Try another OCR language or a higher resolution.');
  return{title:info.title||file.name.replace(/\.pdf$/i,''),author:info.author||'',language:info.language||'en',chapters};
 }finally{if(worker)await worker.terminate().catch(()=>{});await task.destroy().catch(()=>{});}
}
async function canvasJpeg(canvas){const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',0.86));if(!blob)throw Error('Could not encode PDF page image');return new Uint8Array(await blob.arrayBuffer());}
function concatBytes(parts){const length=parts.reduce((n,p)=>n+p.length,0),out=new Uint8Array(length);let offset=0;for(const p of parts){out.set(p,offset);offset+=p.length;}return out;}
async function renderPdfPages(b,pageSize='A4'){
 const pageSizes={A4:[595,842],A5:[420,595],A6:[298,420],LETTER:[612,792],LEGAL:[612,1008]};const points=pageSizes[pageSize]||pageSizes.A4;const W=Math.round(points[0]*2),H=Math.round(points[1]*2),M=Math.round(Math.min(W,H)*0.084),pages=[],textPages=[];let canvas,ctx,y,pageHasContent=false;
 const newCanvas=()=>{canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,W,H);ctx.fillStyle='#111';y=M;pageHasContent=false;textPages.push([]);};
 const finish=async()=>{if(pageHasContent)pages.push(await canvasJpeg(canvas));else textPages.pop();};
 const nextPage=async()=>{await finish();newCanvas();};
 const writeText=async(text,size=32,bold=false,italic=false)=>{ctx.font=(italic?'italic ':'')+(bold?'bold ':'')+size+'px serif';const max=W-M*2,lineHeight=Math.round(size*1.45),words=String(text).split(/\s+/);let line='';const draw=content=>{ctx.fillText(content,M,y);textPages.at(-1).push({text:content,x:M,y:H-y,size});};for(const word of words){if(!word)continue;const test=line?line+' '+word:word;if(ctx.measureText(test).width>max&&line){if(y>H-M)await nextPage();draw(line);y+=lineHeight;line=word;}else line=test;}if(line){if(y>H-M)await nextPage();draw(line);y+=lineHeight;}pageHasContent=true;};
 const renderNode=async(n,ch,book,style={})=>{if(n.nodeType===3){await writeText(n.nodeValue||'',style.size||32,!!style.bold,!!style.italic);return;}if(n.nodeType!==1)return;const tag=n.localName;if(/^h[1-6]$/.test(tag)){y+=18;await writeText(n.textContent.trim(),Math.max(34,52-Number(tag.slice(1))*2),true);y+=18;return;}if(tag==='img'){const resource=resourceForHref(ch,n.getAttribute('src')||'',book);if(resource){try{const image=new Image();image.src=toDataUri(resource);await image.decode();const max=W-M*2,maxH=H-M*2,width=Math.min(max,image.width),height=Math.min(maxH,width*image.height/image.width);if(y+height>H-M)await nextPage();ctx.drawImage(image,M,y,width,height);y+=height+20;pageHasContent=true;}catch{}}return;}if(tag==='br'){y+=44;return;}if(tag==='p'){for(const child of n.childNodes)await renderNode(child,ch,book,style);y+=18;return;}if(tag==='strong'||tag==='b'){for(const child of n.childNodes)await renderNode(child,ch,book,{...style,bold:true});return;}if(tag==='em'||tag==='i'){for(const child of n.childNodes)await renderNode(child,ch,book,{...style,italic:true});return;}if(tag==='li'){await writeText('• ',32,true);for(const child of n.childNodes)await renderNode(child,ch,book,style);y+=10;return;}if(tag==='ul'||tag==='ol'||tag==='section'||tag==='div'||tag==='blockquote'||tag==='td'||tag==='th'||tag==='tr'||tag==='table'){for(const child of n.childNodes)await renderNode(child,ch,book,style);if(tag==='blockquote')y+=16;return;}if(tag==='pre'){await writeText(n.textContent,28);y+=18;return;}for(const child of n.childNodes)await renderNode(child,ch,book,style);};
 newCanvas();await writeText(b.title,58,true);y+=30;
 for(let i=0;i<b.chapters.length;i++){const ch=b.chapters[i];if(ch.title){if(y>H-M)await nextPage();await writeText(ch.title,44,true);y+=20;}const d=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');for(const child of d.body.childNodes)await renderNode(child,ch,b,{});y+=24;}
 await finish();if(!pages.length)throw Error('PDF output has no pages');return{pages,textPages};
}
function makePdf(pages,pageSize='A4'){
 const pageSizes={A4:[595,842],A5:[420,595],A6:[298,420],LETTER:[612,792],LEGAL:[612,1008]};const points=pageSizes[pageSize]||pageSizes.A4;const [pageW,pageH]=points;const pixelW=Math.round(pageW*2),pixelH=Math.round(pageH*2);
 const objects=[];objects[1]=enc.encode('<< /Type /Catalog /Pages 2 0 R >>');
 const kids=pages.map((_,i)=>(3+i*3)+' 0 R').join(' ');objects[2]=enc.encode('<< /Type /Pages /Kids ['+kids+'] /Count '+pages.length+' >>');
 for(let i=0;i<pages.length;i++){const pageId=3+i*3,imageId=pageId+1,contentId=pageId+2,image=pages[i],stream=enc.encode('q '+pageW+' 0 0 '+pageH+' 0 0 cm /Im0 Do Q');
  objects[pageId]=enc.encode('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+pageW+' '+pageH+'] /Resources << /XObject << /Im0 '+imageId+' 0 R >> >> /Contents '+contentId+' 0 R >>');
  objects[imageId]=concatBytes([enc.encode('<< /Type /XObject /Subtype /Image /Width '+pixelW+' /Height '+pixelH+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+image.length+' >>\nstream\n'),image,enc.encode('\nendstream')]);
  objects[contentId]=concatBytes([enc.encode('<< /Length '+stream.length+' >>\nstream\n'),stream,enc.encode('\nendstream')]);
 }
 const parts=[new Uint8Array([37,80,68,70,45,49,46,52,10,37,226,227,207,211,10])],offsets=[0];let offset=parts[0].length;
 for(let id=1;id<objects.length;id++){offsets[id]=offset;const head=enc.encode(id+' 0 obj\n'),tail=enc.encode('\nendobj\n');parts.push(head,objects[id],tail);offset+=head.length+objects[id].length+tail.length;}
 const xrefOffset=offset,xref='xref\n0 '+objects.length+'\n0000000000 65535 f \n'+offsets.slice(1).map(v=>String(v).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size '+objects.length+' /Root 1 0 R >>\nstartxref\n'+xrefOffset+'\n%%EOF\n';parts.push(enc.encode(xref));return new Blob([concatBytes(parts)],{type:'application/pdf'});
}
async function toPdf(b,pageSize='A4'){const rendered=await renderPdfPages(b,pageSize);return makeReflowedSearchablePdf(rendered.pages,rendered.textPages,pageSize);}
function fb3FindPart(packageMap,suffix){
 const found=[...packageMap.keys()].filter(path=>path.toLowerCase().endsWith(suffix.toLowerCase()));
 const canonical=found.filter(path=>path.toLowerCase()===suffix.toLowerCase());
 if(canonical.length===1)return canonical[0];
 if(found.length===1)return found[0];
 if(!found.length)return null;
 throw Error('FB3 package has ambiguous '+suffix+' parts');
}
function fb3RelationshipPart(sourcePath){
 return (pathBase(sourcePath)?pathBase(sourcePath)+'/':'')+'_rels/'+basenamePath(sourcePath)+'.rels';
}
function fb3ResolveTarget(sourcePath,target){
 const raw=String(target||'').trim();
 if(!raw||raw.includes('\\')||/[\x00-\x1f\x7f]/.test(raw)||/^[a-z][a-z0-9+.-]*:/i.test(raw)||raw.startsWith('//'))throw Error('Unsafe FB3 relationship target');
 const path=raw.split(/[?#]/,1)[0];
 let decoded;
 try{decoded=decodeURIComponent(path);}catch{throw Error('Invalid FB3 relationship target encoding');}
 return cleanPath((decoded.startsWith('/')?'':(pathBase(sourcePath)?pathBase(sourcePath)+'/':''))+decoded);
}
function fb3ReadRelationships(packageMap,relsPath){
 if(!packageMap.has(relsPath))return[];
 const document=xml(utf8.decode(packageMap.get(relsPath)));
 if(document.documentElement.localName!=='Relationships')throw Error('Invalid FB3 relationships root: '+relsPath);
 const seen=new Set(),relationships=[];
 for(const rel of nodes(document,'Relationship')){
  const id=rel.getAttribute('Id')||'',type=rel.getAttribute('Type')||'',target=rel.getAttribute('Target')||'';
  const mode=(rel.getAttribute('TargetMode')||'Internal').toLowerCase();
  if(!id||seen.has(id)||!type||!target)throw Error('FB3 relationship is missing or duplicates Id, Type or Target: '+relsPath);
  if(mode!=='internal'&&mode!=='external')throw Error('Invalid FB3 relationship TargetMode: '+relsPath);
  seen.add(id);
  relationships.push({id,type,target,mode});
 }
 return relationships;
}
async function readFb3(input,depth=0){
 if(depth>=3)throw Error('FB3 nested package depth exceeds the limit');
 const packageMap=await unzip(input);
 const rootRelationships=fb3ReadRelationships(packageMap,'_rels/.rels');
 const bookRelationships=rootRelationships.filter(rel=>rel.type.toLowerCase().endsWith('/book')&&rel.mode==='internal');
 if(bookRelationships.length>1)throw Error('FB3 package has ambiguous Book relationships');
 const bookRelationship=bookRelationships[0];
 let descPath=bookRelationship?fb3ResolveTarget('',bookRelationship.target):fb3FindPart(packageMap,'fb3/description.xml');
 if(bookRelationship&&!packageMap.has(descPath))throw Error('FB3 Book relationship target is missing: '+descPath);
 let bodyPath=fb3FindPart(packageMap,'fb3/body.xml');
 if(!descPath||!bodyPath){
  const nested=[...packageMap.entries()].filter(([path])=>path.toLowerCase().endsWith('.fb3'));
  if(!descPath&&nested.length===1)return readFb3(nested[0][1],depth+1);
  if(!descPath)throw Error('FB3 ZIP must contain one FB3 package');
 }
 const descriptionRelationships=fb3ReadRelationships(packageMap,fb3RelationshipPart(descPath));
 const bodyRelationships=descriptionRelationships.filter(rel=>rel.type.toLowerCase().endsWith('/body')&&rel.mode==='internal');
 if(bodyRelationships.length>1)throw Error('FB3 package has ambiguous body relationships');
 const bodyRelationship=bodyRelationships[0];
 if(bodyRelationship){
  const target=fb3ResolveTarget(descPath,bodyRelationship.target);
  if(!packageMap.has(target))throw Error('FB3 body relationship target is missing: '+target);
  bodyPath=target;
 }
 if(!bodyPath)throw Error('FB3 body part is missing');
 const bodyDoc=xml(utf8.decode(packageMap.get(bodyPath)));
 const descDoc=xml(utf8.decode(packageMap.get(descPath)));
 const body=bodyDoc.documentElement;
 if(body.localName!=='fb3-body'||descDoc.documentElement.localName!=='fb3-description')throw Error('Invalid FB3 body or description root element');
 const imageRelationships=fb3ReadRelationships(packageMap,fb3RelationshipPart(bodyPath));
 const imageRelations=new Map();
 for(const rel of imageRelationships){
  if(!rel.type.toLowerCase().includes('/image')||rel.mode!=='internal')continue;
  const target=fb3ResolveTarget(bodyPath,rel.target);
  if(!packageMap.has(target))throw Error('FB3 image relationship target is missing: '+target);
  imageRelations.set(rel.id,target);
 }
 const contentTypes=new Map(),defaultTypes=new Map();
 if(packageMap.has('[Content_Types].xml')){
  const types=xml(utf8.decode(packageMap.get('[Content_Types].xml')));
  for(const item of nodes(types,'Override')){
   const part=(item.getAttribute('PartName')||'').replace(/^\/+/,'');
   const type=item.getAttribute('ContentType')||'';
   if(part&&type)contentTypes.set(cleanPath(part),type);
  }
  for(const item of nodes(types,'Default')){
   const ext=(item.getAttribute('Extension')||'').toLowerCase(),type=item.getAttribute('ContentType')||'';
   if(ext&&type)defaultTypes.set(ext,type);
  }
 }
 const mediaFor=path=>{
  if(contentTypes.has(path))return contentTypes.get(path);
  const ext=(path.split('.').pop()||'').toLowerCase();
  return defaultTypes.get(ext)||({'jpg':'image/jpeg','jpeg':'image/jpeg','png':'image/png','gif':'image/gif','svg':'image/svg+xml','webp':'image/webp','avif':'image/avif'})[ext]||'application/octet-stream';
 };
 const resources=[],resourceByTarget=new Map(),resourceById=new Map();
 function addImageResource(target,id){
  if(resourceByTarget.has(target)){
   const existing=resourceByTarget.get(target);
   if(id)resourceById.set(id,existing);
   return existing;
  }
  const data=packageMap.get(target);
  if(!data)throw Error('FB3 image resource is missing: '+target);
  const media=mediaFor(target),ext=(target.split('.').pop()||'bin').toLowerCase();
  const outputPath='OEBPS/images/fb3-image-'+(resources.length+1)+'.'+ext;
  const resource={sourcePath:outputPath,path:outputPath,media,data};
  resources.push(resource);
  resourceByTarget.set(target,resource);
  resourceById.set(target,resource);
  if(id)resourceById.set(id,resource);
  return resource;
 }
 for(const [id,target] of imageRelations)addImageResource(target,id);
 const titleNode=node(descDoc,'title');
 const title=node(titleNode||descDoc,'main')?.textContent.trim()||'Untitled';
 const language=val(descDoc,'lang')||'und';
 const authors=nodes(descDoc,'subject').filter(item=>item.getAttribute('link')==='author')
  .map(item=>['first-name','middle-name','last-name'].map(name=>val(item,name)).filter(Boolean).join(' ').trim()||val(item,'main'))
  .filter(Boolean);
 const annotationNode=node(descDoc,'annotation');
 const description=annotationNode?.textContent.trim()||'';
 const publisherInfo=node(descDoc,'paper-publish-info');
 const publisher=publisherInfo?node(publisherInfo,'title')?.textContent.trim()||'':'';
 const writtenInfo=node(descDoc,'written');
 const writtenDate=writtenInfo?node(writtenInfo,'date'):null;
 const date=writtenDate?.getAttribute('value')||writtenDate?.textContent.trim()||'';
 const classification=node(descDoc,'fb3-classification');
 const subjects=classification?nodes(classification,'subject').map(item=>item.textContent.trim()).filter(Boolean):[];
 const documentInfo=node(descDoc,'document-info');
 const identifier=documentInfo?.getAttribute('id')||(documentInfo?val(documentInfo,'id'):'');
 const rights=val(descDoc,'rights');
 const noteTargets=new Set(nodes(body,'a').filter(a=>a.getAttribute('type')==='note')
  .map(a=>a.getAttribute('href')||a.getAttributeNS('http://www.w3.org/1999/xlink','href')||'')
  .filter(href=>href.startsWith('#')).map(href=>href.slice(1)));
 const render=n=>{
  if(n.nodeType===3)return esc(n.nodeValue||'');
  if(n.nodeType!==1)return'';
  const tag=n.localName.toLowerCase();
  if(tag==='img'||tag==='image'){
   const raw=n.getAttribute('src')||n.getAttribute('href')||n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('id')||'';
   const key=raw.replace(/^#/,'').trim();
   const target=imageRelations.get(key)||(packageMap.has(key)?key:fb3ResolveTarget(bodyPath,key));
   let resource=resourceById.get(key)||resourceByTarget.get(target);
   if(!resource&&packageMap.has(target))resource=addImageResource(target,key);
   if(!resource)return esc(n.getAttribute('alt')||'');
   const alt=n.getAttribute('alt')||n.getAttribute('title')||'';
   return'<img src="../images/'+esc(basenamePath(resource.path))+'" alt="'+esc(alt)+'"/>';
  }
  const children=[...n.childNodes].map(render).join('');
  if(tag==='p'){
   const id=n.getAttribute('id')||'';
   return noteTargets.has(id)?'<aside id="'+esc(id)+'" epub:type="footnote" role="doc-footnote"><p>'+children+'</p></aside>':
    '<p'+(id?' id="'+esc(id)+'"':'')+'>'+children+'</p>';
  }
  if(tag==='strong'||tag==='b')return'<strong>'+children+'</strong>';
  if(tag==='em'||tag==='emphasis'||tag==='i')return'<em>'+children+'</em>';
  if(tag==='del'||tag==='strikethrough')return'<del>'+children+'</del>';
  if(tag==='subtitle')return'<h3>'+children+'</h3>';
  if(tag==='title')return'<h2>'+children+'</h2>';
  if(tag==='br')return'<br/>';
  if(tag==='a'){
   const href=n.getAttribute('href')||n.getAttributeNS('http://www.w3.org/1999/xlink','href')||n.getAttribute('src')||'';
   return href?restoredFictionBookAnchor(href,n.getAttribute('type')||'',children,n.getAttribute('id')||''):children;
  }
  if(tag==='section'){
   const id=n.getAttribute('id')||'';
   return noteTargets.has(id)?'<aside id="'+esc(id)+'" epub:type="footnote" role="doc-footnote">'+children+'</aside>':restoredFictionBookNote(id,children);
  }
  if(tag==='div'||tag==='body'||tag==='fb3-body')return children;
  return children;
 };
 const chapters=[];let direct=[];
 const flushDirect=()=>{if(direct.length){chapters.push({title:'',html:sanitize(direct.join(''))});direct=[];}};
 for(const child of body.childNodes){
  if(child.nodeType!==1||child.localName.toLowerCase()!=='section'){
   if(child.nodeType===1||(child.nodeType===3&&child.nodeValue.trim()))direct.push(render(child));
   continue;
  }
  flushDirect();
  const id=child.getAttribute('id')||'';
  chapters.push({title:'',html:sanitize(noteTargets.has(id)?render(child):
   (id&&!id.startsWith('einkxt_footnote_id_')?'<span id="'+esc(id)+'"></span>':'')+
   restoredFictionBookNote(id,[...child.childNodes].map(render).join('')))});
 }
 flushDirect();
 if(!chapters.length)chapters.push({title:'',html:''});
 const book={title,author:authors.join(', '),language,chapters,resources};
 if(description)book.description=description;
 if(publisher)book.publisher=publisher;
 if(subjects.length)book.subjects=subjects;
 if(identifier)book.identifier=identifier;
 if(date)book.date=date;
 if(rights)book.rights=rights;
 const cover=nodes(descDoc,'object').find(item=>(item.getAttribute('link')||'').toLowerCase().includes('cover'));
 const coverId=cover?.getAttribute('id')||'';
 const coverResource=resourceById.get(coverId)||resourceByTarget.get(imageRelations.get(coverId)||coverId);
 if(coverResource){book.coverData=coverResource.data;book.coverMediaType=coverResource.media;}
 return book;
}
async function toFb3(b,opts={}){
 const fb2Doc=xml(toFb2(b,opts)),fb2Bodies=nodes(fb2Doc,'body'),binaryMap=new Map(nodes(fb2Doc,'binary').map(item=>[item.getAttribute('id'),item])),imageEntries=[],imageRels=[],contentDefaults=new Map([['rels','application/vnd.openxmlformats-package.relationships+xml'],['xml','application/xml']]);let imageIndex=0,coverRelationId='';
 const coverImage=nodes(fb2Doc,'coverpage')[0]?.getElementsByTagNameNS('http://www.gribuser.ru/xml/fictionbook/2.0','image')[0];
 const coverBinaryId=(coverImage?.getAttributeNS('http://www.w3.org/1999/xlink','href')||'').replace(/^#/,'');
 const imageIds=new Map();
 function addBinary(id){
  if(imageIds.has(id))return imageIds.get(id);
  const binary=binaryMap.get(id);
  if(!binary?.textContent)return '';
  try{
   const data=b64bytes(binary.textContent),media=binary.getAttribute('content-type')||'application/octet-stream',ext=({'image/jpeg':'jpg','image/png':'png','image/gif':'gif','image/svg+xml':'svg','image/webp':'webp'})[media]||'bin';
   imageIndex++;const target='fb3/img/image_'+imageIndex+'.'+ext,relationId='image_'+imageIndex;
   imageEntries.push([target,data]);
   imageRels.push('<Relationship Id="'+relationId+'" Type="http://www.fictionbook.org/FictionBook3/relationships/image" Target="/'+target+'"/>');
   contentDefaults.set(ext,media);imageIds.set(id,relationId);return relationId;
  }catch{return '';}
 }
 coverRelationId=addBinary(coverBinaryId);
 const serializeNode=n=>{
  if(n.nodeType===3)return esc(n.nodeValue||'');
  if(n.nodeType!==1)return'';
  const tag=n.localName,attrObject={};
  for(const attribute of [...n.attributes]){
   if(attribute.name.startsWith('xmlns'))continue;
   if(attribute.localName==='href'&&attribute.namespaceURI==='http://www.w3.org/1999/xlink')attrObject.href=attribute.value;
   else attrObject[attribute.localName]=attribute.value;
  }
  if(tag==='image'){
   const href=n.getAttributeNS('http://www.w3.org/1999/xlink','href')||'',id=href.replace(/^#/,'').trim(),binary=binaryMap.get(id);
   if(binary?.textContent){
     const relationId=addBinary(id);
     if(relationId){attrObject.src=relationId;
     return'<img'+Object.entries(attrObject).map(([key,value])=>' '+key+'="'+esc(value)+'"').join('')+'/>';
     }
   }
   return'';
  }
  const attributes=Object.entries(attrObject).map(([key,value])=>' '+key+'="'+esc(value)+'"').join('');
  const children=[...n.childNodes].map(serializeNode).join('');
  return children?'<'+tag+attributes+'>'+children+'</'+tag+'>':'<'+tag+attributes+'/>';
 };
 const bodyContent=fb2Bodies.map(body=>{const content=[...body.childNodes].map(serializeNode).join('');return fb2Bodies.length>1?'<section>'+content+'</section>':content;}).join('');
 const bodyXml='<?xml version="1.0" encoding="UTF-8"?><fb3-body xmlns="http://www.fictionbook.org/FictionBook3/body" xmlns:xlink="http://www.w3.org/1999/xlink">'+bodyContent+'</fb3-body>';
 const title=val(fb2Doc,'book-title')||b.title||'Untitled',language=val(fb2Doc,'lang')||b.language||'und';
 const fb2Authors=nodes(fb2Doc,'author').map(author=>['first-name','middle-name','last-name'].map(name=>val(author,name)).filter(Boolean).join(' ').trim()).filter(Boolean);
 const authors=fb2Authors.length?fb2Authors:String(b.author||'').split(/\s*[;,]\s*/).map(author=>author.trim()).filter(Boolean);
 const subjects=Array.isArray(b.subjects)?b.subjects:[];
 const annotation=b.description?'<annotation><p>'+esc(b.description)+'</p></annotation>':'';
 const publisher=b.publisher?'<paper-publish-info><title>'+esc(b.publisher)+'</title></paper-publish-info>':'';
 const date=b.date?'<written><date value="'+esc(String(b.date).slice(0,10))+'">'+esc(b.date)+'</date></written>':'';
 const rights=b.rights?'<rights>'+esc(b.rights)+'</rights>':'';
 const identifier=b.identifier?'<document-info id="'+esc(b.identifier)+'"/>':'<document-info/>';
 const classification='<fb3-classification><class contents="standalone">novel</class>'+subjects.map(subject=>'<subject>'+esc(subject)+'</subject>').join('')+'</fb3-classification>';
 const relationMetadata=authors.map((author,index)=>{const parts=author.trim().split(/\s+/),first=parts.length>1?parts.shift():'',last=parts.join(' ')||author;return'<subject id="einkxt-author-'+(index+1)+'" link="author"><title><main>'+esc(author)+'</main></title>'+(first?'<first-name>'+esc(first)+'</first-name>':'')+'<last-name>'+esc(last)+'</last-name></subject>';}).join('')+(coverRelationId?'<object id="'+coverRelationId+'" link="cover"/>':'');
 const description='<?xml version="1.0" encoding="UTF-8"?><fb3-description xmlns="http://www.fictionbook.org/FictionBook3/description" version="1.0"><title><main>'+esc(title)+'</main></title><fb3-relations>'+relationMetadata+'</fb3-relations>'+classification+'<lang>'+esc(language)+'</lang>'+annotation+publisher+date+rights+identifier+'</fb3-description>';
 const types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+[...contentDefaults].map(([extension,media])=>'<Default Extension="'+extension+'" ContentType="'+media+'"/>').join('')+'<Override PartName="/fb3/description.xml" ContentType="application/fb3-description+xml"/><Override PartName="/fb3/body.xml" ContentType="application/fb3-body+xml"/></Types>';
 const rootRels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="meta/core.xml"/><Relationship Id="rId2" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/></Relationships>';
 const descRels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://www.fictionbook.org/FictionBook3/relationships/body" Target="body.xml"/></Relationships>';
 const bodyRels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+imageRels.join('')+'</Relationships>';
 const core='<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>'+esc(title)+'</dc:title><dc:creator>'+esc(authors.join(', '))+'</dc:creator><dc:description>'+esc(b.description||'')+'</dc:description></cp:coreProperties>';
 return zip([['[Content_Types].xml',types],['_rels/.rels',rootRels],['fb3/description.xml',description],['fb3/body.xml',bodyXml],['fb3/_rels/description.xml.rels',descRels],['fb3/_rels/body.xml.rels',bodyRels],['meta/core.xml',core],...imageEntries],'application/fictionbook3+zip');
}
// A deliberately small YAML subset for book metadata. Unsupported syntax
// remains in the Markdown body instead of being partially consumed.
function markdownFrontMatter(source){
 const normalized=source.replace(/\r\n?/g,'\n');
 if(!normalized.startsWith('---\n'))return null;
 const end=normalized.indexOf('\n---',4);
 if(end<0||end>65540)return null;
 const lineEnd=normalized.indexOf('\n',end+1),stop=lineEnd<0?normalized.length:lineEnd;
 if(normalized.slice(end+1,stop).trim()!=='---')return null;
 const lines=normalized.slice(4,end).split('\n');
 if(lines.length>2048)return null;
 const values=Object.create(null);let list=null;
 function withoutComment(raw){
  let quote='';
  for(let i=0;i<raw.length;i++){
   const c=raw[i];
   if(quote){
    if(quote==='"'&&c==='\\'){i++;continue;}
    if(c===quote){if(quote==="'"&&raw[i+1]==="'"){i++;continue;}quote='';}
   }else if(c==='"'||c==="'")quote=c;
   else if(c==='#'&&(i===0||/\s/.test(raw[i-1])))return raw.slice(0,i).trim();
  }
  return raw.trim();
 }
 function scalar(raw){
  const s=raw.trim();
  if(!s||/^[!&*|>\[\]{}%@`]/.test(s))throw Error('unsupported');
  if(s[0]==='"'){const value=JSON.parse(s);if(typeof value!=='string')throw Error('unsupported');return value;}
  if(s[0]==="'"){if(!/^'(?:[^']|'')*'$/.test(s))throw Error('unsupported');return s.slice(1,-1).replace(/''/g,"'");}
  if(/:\s|\s#|[\[\]{}]/.test(s))throw Error('unsupported');
  return s;
 }
 function flowList(raw){
  if(!raw.endsWith(']'))throw Error('unsupported');
  const inner=raw.slice(1,-1).trim();
  if(!inner)return [];
  const items=[];let start=0,quote='';
  for(let i=0;i<inner.length;i++){
   const c=inner[i];
   if(quote){
    if(quote==='"'&&c==='\\'){i++;continue;}
    if(c===quote){if(quote==="'"&&inner[i+1]==="'"){i++;continue;}quote='';}
   }else if(c==='"'||c==="'")quote=c;
   else if(c===','){items.push(scalar(inner.slice(start,i)));start=i+1;}
  }
  if(quote)throw Error('unsupported');
  items.push(scalar(inner.slice(start)));
  return items;
 }
 try{
  for(let index=0;index<lines.length;index++){
   const line=lines[index];
   if(!line.trim()||/^\s*#/.test(line))continue;
   const item=/^\s*-\s+(.+)$/.exec(line);
   if(item&&list){list.push(scalar(withoutComment(item[1])));continue;}
   const pair=/^([A-Za-z_][A-Za-z_0-9]*):(?:\s+(.*)|\s*)$/.exec(line);
   if(!pair||Object.hasOwn(values,pair[1]))return null;
   const raw=withoutComment(pair[2]||'');list=null;
   if(raw==='|'||raw==='|-'||raw==='>'||raw==='>-'){
    const block=[];let indent=null;
    while(index+1<lines.length){
     const next=lines[index+1],spaces=/^ */.exec(next)[0].length;
     if(next.trim()&&spaces===0)break;
     if(next.trim()&&indent===null)indent=spaces;
     if(next.trim()&&spaces<indent)throw Error('unsupported');
     block.push(next.trim()?next.slice(indent):'');index++;
    }
    if(indent===null)return null;
    if(raw[0]==='>'){
     // Fold only uniformly indented lines. More complex indentation is
     // retained as source text rather than approximated.
     if(block.some(line=>line&&/^\s/.test(line)))throw Error('unsupported');
     let value='',breaks=0;
     for(const line of block){if(!line){breaks++;continue;}
      if(value)value+=breaks?'\n'.repeat(breaks):' ';
      value+=line;breaks=0;
     }
     values[pair[1]]=value;
    }else values[pair[1]]=block.join('\n');
   }
   else if(!raw){list=[];values[pair[1]]=list;}
   else if(raw[0]==='[')values[pair[1]]=flowList(raw);
   else values[pair[1]]=scalar(raw);
  }
 }catch{return null;}
 const out={};
 for(const key of ['title','language','description','publisher','date','series','series_index','rights'])
  if(typeof values[key]==='string'&&values[key].trim())out[key]=values[key].trim();
 if(!out.language&&typeof values.lang==='string')out.language=values.lang;
 for(const [key,aliases] of [['authors',['authors','author']],['subjects',['subjects','subject','tags']],['identifiers',['identifiers','identifier']]]){
  const items=[];
  for(const alias of aliases){const value=values[alias];for(const item of Array.isArray(value)?value:[value])
   if(typeof item==='string'&&item.trim()&&!items.includes(item.trim()))items.push(item.trim());}
  if(items.length)out[key]=items;
 }
 if(!Object.keys(out).length)return null;
 if(out.authors)out.author=out.authors.join('; ');
 if(out.identifiers)out.identifier=out.identifiers[0];
 return {metadata:out,body:lineEnd<0?'':normalized.slice(lineEnd+1)};
}

function writeBrowserMarkdown(book){
 const chapters=markdownChapters(book).map((content,index)=>
  (book.chapters[index].title?'## '+markdownEscape(book.chapters[index].title)+'\n\n':'')+content
 ).join('\n\n');
 const richMetadata=['description','publisher','date','series','series_index','rights','subjects','identifiers','identifier']
  .some(key=>typeof book[key]==='string'?!!book[key]:Array.isArray(book[key])&&book[key].length);
 if(!book.markdownFrontmatter&&!richMetadata)return '# '+markdownEscape(book.title)+'\n\n'+chapters+'\n';
 const metadata={};
 for(const key of ['title','language','description','publisher','date','series','series_index','rights','authors','subjects','identifiers']){
  const value=book[key];
  if(typeof value==='string'&&value||Array.isArray(value)&&value.length)metadata[key]=value;
 }
 if(!metadata.authors&&book.author)metadata.authors=[book.author];
 if(!metadata.identifiers&&book.identifier)metadata.identifiers=[book.identifier];
 const heading=book.markdownFrontmatter?'':'# '+markdownEscape(book.title)+'\n\n';
 return '---\n'+Object.entries(metadata).map(([key,value])=>key+': '+JSON.stringify(value).replace(/[\u0085\u2028\u2029]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'))).join('\n')+'\n---\n'+heading+chapters+'\n';
}

async function parse(file,opts){
 const name=file.name.toLowerCase();
 if(name.endsWith('.pdf'))return readPdf(file,opts);
 // Package readers perform their own bounded ZIP read. Avoid buffering the
 // same source here before handing it to those readers.
 if(name.endsWith('.fb3.zip')||name.endsWith('.fb3'))return readFb3(file);
 if(/\.(?:epub[23]?|kepub)$/.test(name)){
  if(opts.repair_resources){const report=await auditEpub(file);if(report.unique_repairs.length){const repaired=await repairEpub(file);file=new File([repaired],file.name,{type:file.type||'application/epub+zip'});}}
  return readEpub(file);
 }
 if(name.endsWith('.odt'))return readOdt(file);
 if(name.endsWith('.docx'))return readDocx(file);
 if(/\.(?:mobi|azw|azw3|azw8)$/.test(name))return readMobi(file);
 if(name.endsWith('.fb2.zip')||name.endsWith('.fbz')){
  const z=await unzip(file),entries=[...z.entries()].filter(([p])=>p.toLowerCase().endsWith('.fb2'));
  if(entries.length!==1)throw Error('FB2 ZIP must contain exactly one .fb2 file');
  return readFb2(decode(entries[0][1]));
 }
 const supported=/\.(?:fb2|rtf|md|markdown|html|htm|xhtml|txt)$/.test(name);
 if(!supported)throw Error('Unsupported browser input format: '+file.name);
 const limit=/\.(?:html|htm|xhtml)$/.test(name)?32:/\.rtf$/.test(name)?128:256;
 if(file.size>limit*1024*1024)throw Error('Input exceeds the '+limit+' MiB browser limit');
 const b=new Uint8Array(await file.arrayBuffer());
 if(b.byteLength>limit*1024*1024)throw Error('Input exceeds the '+limit+' MiB browser limit');
 const s=decode(b,opts.txt_encoding||'auto');
 if(name.endsWith('.fb2'))return readFb2(s);
 if(name.endsWith('.rtf'))return{title:file.name.replace(/\.[^.]+$/,''),author:'',language:'en',chapters:[{title:'',html:txtHtml(rtfToText(s),opts)}]};
 if(name.endsWith('.md')||name.endsWith('.markdown')){
  const front=markdownFrontMatter(s);
  return {title:file.name.replace(/\.[^.]+$/,''),author:'',language:'en',...front?.metadata,markdownFrontmatter:!!front,
   chapters:[{title:'',html:sanitize(mdHtml(front?front.body:s))}]};
 }
 if(name.endsWith('.html')||name.endsWith('.htm')||name.endsWith('.xhtml')){
  const d=new DOMParser().parseFromString(s,'text/html'),author=d.querySelector('meta[name="author"],meta[property="article:author"]')?.getAttribute('content')||'';
  return{title:d.title||file.name,author,language:d.documentElement.lang||'en',chapters:[{title:'',html:sanitize(d.body.innerHTML)}]};
 }
 return{title:file.name.replace(/\.[^.]+$/,''),author:'',language:'en',chapters:[{title:'',html:txtHtml(s,opts)}]};
}
function rewriteChapter(ch,index,b){
 const html=sanitize(ch.html);
 if(!ch.sourcePath&&b.generatedIdPaths){
  const doc=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html');
  for(const a of doc.body.querySelectorAll('a[href^="#"]')){
   const id=a.getAttribute('href').slice(1),target=b.generatedIdPaths.get(id);
   if(target!==undefined&&target!==index)a.setAttribute('href','chapter'+target+'.xhtml#'+id);
  }
  return doc.body.innerHTML;
 }
 if(!ch.sourcePath||!b.resources?.length&&!b.spineMap)return html;
 const d=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html'),resourceMap=new Map((b.resources||[]).map(r=>[r.sourcePath,r.path]));
 for(const el of d.body.querySelectorAll('[src],[href]'))for(const attr of ['src','href']){if(!el.hasAttribute(attr))continue;const href=el.getAttribute(attr)||'';if(!href||/^(https?:|data:|mailto:|#|\/\/)/i.test(href))continue;const match=href.match(/^([^?#]*)([?#].*)?$/),ref=match?.[1]||'',suffix=match?.[2]||'';if(!ref)continue;let target;try{target=pathResolve(pathBase(ch.sourcePath),ref);}catch{continue;}let out;if(b.spineMap?.has(target))out='OEBPS/text/chapter'+b.spineMap.get(target)+'.xhtml';else if(resourceMap.has(target))out=resourceMap.get(target);else continue;el.setAttribute(attr,relativePath('OEBPS/text/chapter'+index+'.xhtml',out)+suffix);}
 return d.body.innerHTML;
}
// HTML serialization emits void tags and named entities that are invalid in XHTML.
function serializeXhtmlFragment(html,version){
 const doc=new DOMParser().parseFromString('<html><body>'+html+'</body></html>','text/html');
 if(version==='2.0'){
  const semanticTags=new Set(['article','aside','section','nav','main','header','footer','figure','figcaption','hgroup']);
  for(let el of [...doc.body.querySelectorAll('*')]){
   const tokens=semanticTokens(el);
   // EPUB 2 disallows data attributes. Keep the label in an XML-safe class.
   const label=el.getAttribute('data-markdown-footnote-label');
   if(label)el.classList.add('einkxt-md-label-'+hexText(label));
   for(const token of ['footnote','endnote','noteref','backlink','doc-footnote','doc-endnote','doc-noteref','doc-backlink']){
    if(tokens.has(token))el.classList.add('einkxt-epub-'+token);
   }
   for(const attr of [...el.attributes])if(attr.name==='epub:type'||attr.name==='role'||/^(?:aria-|data-)/i.test(attr.name)||['srcset','sizes','loading','decoding','fetchpriority','datetime'].includes(attr.name))el.removeAttribute(attr.name);
   if(semanticTags.has(el.localName)||['mark','time','small','wbr'].includes(el.localName)){
    const replacement=doc.createElement(semanticTags.has(el.localName)?'div':'span');
    for(const attr of [...el.attributes])replacement.setAttribute(attr.name,attr.value);
    replacement.append(...el.childNodes);el.replaceWith(replacement);
   }
  }
  for(const el of doc.body.querySelectorAll('blockquote > cite, blockquote > span, div > cite')){
   const paragraph=doc.createElement('p');el.replaceWith(paragraph);paragraph.append(el);
  }
  const blocks=new Set(['address','blockquote','div','dl','h1','h2','h3','h4','h5','h6','hr','ol','p','pre','table','ul']);
  let paragraph=null;
  for(const node of [...doc.body.childNodes]){
   if(node.nodeType===1&&blocks.has(node.localName)){paragraph=null;continue;}
   if(node.nodeType===3&&!node.textContent.trim()&&!paragraph)continue;
   if(!paragraph){paragraph=doc.createElement('p');doc.body.insertBefore(paragraph,node);}
   paragraph.append(node);
  }
 }
 const serializer=new XMLSerializer();
 return [...doc.body.childNodes].map(node=>serializer.serializeToString(node)).join('');
}
function koboWrapHtml(html,chapterIndex){const d=new DOMParser().parseFromString('<html><body>'+sanitize(html)+'</body></html>','text/html'),walker=d.createTreeWalker(d.body,NodeFilter.SHOW_TEXT),texts=[];let n,count=0;while((n=walker.nextNode()))if(n.nodeValue.trim()&&!n.parentElement?.closest('script,style,time,svg,math,textarea,option,.koboSpan'))texts.push(n);for(const textNode of texts){const span=d.createElement('span');span.className='koboSpan';do{span.id='kobo.'+(chapterIndex+1)+'.'+(++count);}while(d.getElementById(span.id));span.textContent=textNode.nodeValue;textNode.replaceWith(span);}return d.body.innerHTML;}
const DC_METADATA='http://purl.org/dc/elements/1.1/';
const OPF_METADATA='http://www.idpf.org/2007/opf';
const metadataTerms={
 title:'title',authors:'creator',language:'language',identifiers:'identifier',
 subjects:'subject',description:'description',publisher:'publisher',date:'date',rights:'rights'
};
const listMetadata=new Set(['authors','identifiers','subjects']);
const epubOutputs=new Set(['epub2','epub3','kepub']);
const metadataText=node=>(node?.textContent||'').trim();
const propertyIs=(node,name)=>node.localName==='meta'&&node.getAttribute('property')===name;
const legacyMetaIs=(node,name)=>node.localName==='meta'&&node.getAttribute('name')===name;

function collectionIds(entries){
 return new Set(entries.filter(node=>propertyIs(node,'collection-type')&&metadataText(node)==='series')
  .map(node=>node.getAttribute('refines')).filter(value=>value?.startsWith('#')).map(value=>value.slice(1)));
}
function sourceBookMetadata(book){
 const entries=[...(book.epubMetadata?.children||[])];
 const dcValues=term=>entries.filter(node=>node.namespaceURI===DC_METADATA&&node.localName===term)
  .map(metadataText).filter(Boolean);
 const seriesIds=collectionIds(entries);
 const series=entries.find(node=>propertyIs(node,'belongs-to-collection')&&seriesIds.has(node.id));
 const seriesIndex=series&&entries.find(node=>propertyIs(node,'group-position')
  &&node.getAttribute('refines')==='#'+series.id);
 const legacy=name=>entries.find(node=>legacyMetaIs(node,name))?.getAttribute('content')||'';
 const identifiers=dcValues('identifier'),authors=dcValues('creator'),subjects=dcValues('subject');
 if(book.epubUidId){
  const primary=metadataText(entries.find(node=>node.namespaceURI===DC_METADATA
   &&node.localName==='identifier'&&node.id===book.epubUidId));
  const position=identifiers.indexOf(primary);
  if(position>0)identifiers.unshift(identifiers.splice(position,1)[0]);
 }
 return {
  title:book.title||'',language:book.language||'',
  authors:authors.length?authors:book.authors?.length?book.authors:book.author?[book.author]:[],
  identifiers:identifiers.length?identifiers:book.identifiers?.length?book.identifiers:book.identifier?[book.identifier]:[],
  subjects:subjects.length?subjects:book.subjects||[],
  description:dcValues('description')[0]||book.description||'',
  publisher:dcValues('publisher')[0]||book.publisher||'',
  date:dcValues('date')[0]||book.date||'',
  rights:dcValues('rights')[0]||book.rights||'',
  series:metadataText(series)||legacy('calibre:series')||book.series||'',
  series_index:metadataText(seriesIndex)||legacy('calibre:series_index')||book.series_index||''
 };
}

export async function inspectBookMetadata(file,opts={}){
 return sourceBookMetadata(await parse(file,opts));
}

export async function inspectLibraryBook(file,opts={}){
 const book=await parse(file,opts),metadata=sourceBookMetadata(book);
 let cover=null;
 const type=(book.coverMediaType||'').toLowerCase();
 if(book.coverData&&book.coverData.length<=2*1024*1024&&['image/png','image/jpeg'].includes(type)){
  try{
   const result=await optimizeBrowserImage(book.coverData,type,{image_max_side:320,jpeg_quality:80});
   if(result.data.length<=256*1024)cover=new Blob([result.data],{type:result.media});
  }catch{ /* Keep the original and display a fallback cover. */ }
 }
 return {...metadata,cover};
}

function metadataOverrides(values){
 if(values==null)return {};
 if(typeof values!=='object'||Array.isArray(values))throw Error('Invalid metadata overrides.');
 const readText=(value,limit)=>{
  if(typeof value!=='string'||value.length>limit||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/u.test(value)){
   throw Error('Invalid metadata value.');
  }
  return value.trim();
 };
 const overrides={};
 for(const [field,value] of Object.entries(values)){
  if(!Object.hasOwn(metadataTerms,field)&&field!=='series'&&field!=='series_index')throw Error('Invalid metadata field.');
  if(listMetadata.has(field)){
   if(!Array.isArray(value)||value.length>100)throw Error('Invalid metadata list.');
   overrides[field]=value.map(item=>readText(item,2048)).filter(Boolean);
  }else{
   overrides[field]=readText(value,field==='description'?20000:2048);
  }
 }
 if(overrides.series_index&&!/^[+-]?[0-9]+(?:\.[0-9]+)?$/.test(overrides.series_index)){
  throw Error('The series index must be a number.');
 }
 return overrides;
}

function keptEpubMetadata(entries,overrides,version){
 const otherSeries=collectionIds(entries);
 const changed=new Set(Object.keys(overrides).map(field=>metadataTerms[field]));
 const editSeries=Object.hasOwn(overrides,'series')||Object.hasOwn(overrides,'series_index');
 const dropped=new Set(entries.filter(node=>
  (node.namespaceURI===DC_METADATA&&changed.has(node.localName))
  ||(editSeries&&(otherSeries.has(node.id)&&propertyIs(node,'belongs-to-collection')
      ||legacyMetaIs(node,'calibre:series')||legacyMetaIs(node,'calibre:series_index')))
  ||legacyMetaIs(node,'cover')||propertyIs(node,'dcterms:modified')
  ||(version==='2.0'&&node.namespaceURI===OPF_METADATA
      &&((node.localName==='meta'&&node.hasAttribute('property'))||node.hasAttribute('refines')))
 ));
 const byTarget=new Map();
 for(const node of entries){
  const target=node.getAttribute('refines');
  if(!target)continue;
  if(!byTarget.has(target))byTarget.set(target,[]);
  byTarget.get(target).push(node);
 }
 const removed=[...dropped];
 while(removed.length){
  const {id}=removed.pop();
  if(!id)continue;
  for(const node of byTarget.get('#'+id)||[]){
   if(!dropped.has(node)){dropped.add(node);removed.push(node);}
  }
 }
 return entries.filter(node=>!dropped.has(node));
}

function epubMetadataXml(book,version,opts,coverMeta){
 const overrides=metadataOverrides(opts.metadata_overrides);
 const source=sourceBookMetadata(book);
 const preserve=opts.preserve_metadata!==false;
 const metadata=preserve?{...source,...overrides}:{title:source.title,language:source.language,...overrides};
 if(overrides.series_index&&!metadata.series)throw Error('A series index requires a series name.');
 const entries=preserve?keptEpubMetadata([...(book.epubMetadata?.children||[])],overrides,version)
  .filter(node=>node.namespaceURI===DC_METADATA||node.namespaceURI===OPF_METADATA&&(version==='2.0'?node.localName==='meta':['meta','link'].includes(node.localName)))
  .map(node=>node.cloneNode(true)):[];
 const ids=new Set(entries.map(node=>node.id).filter(Boolean));
 const uniqueId=base=>{
  let key=base,index=2;
  while(ids.has(key))key=base+'-'+index++;
  ids.add(key);
  return key;
 };
 const dcNodes=term=>entries.filter(node=>node.namespaceURI===DC_METADATA&&node.localName===term&&metadataText(node));
 const declaredIds=dcNodes('identifier');
 const primary=declaredIds.find(node=>node.id===book.epubUidId)||declaredIds[0];
 const uid=metadataText(primary)||metadata.identifiers?.[0]||'urn:uuid:'+crypto.randomUUID();
 const uidId=primary?.getAttribute('id')||uniqueId('einkxt-uid');
 if(primary&&!primary.id)primary.setAttribute('id',uidId);
 const fields=[];
 const add=(name,value)=>fields.push('<dc:'+name+'>'+esc(value)+'</dc:'+name+'>');
 if(!primary){
  fields.push('<dc:identifier id="'+esc(uidId)+'">'+esc(uid)+'</dc:identifier>');
  for(const alternate of metadata.identifiers?.slice(1)||[])add('identifier',alternate);
 }
 const title=metadata.title||'Untitled';
 const language=metadata.language||'und';
 if(!dcNodes('title').length)add('title',title);
 if(!dcNodes('language').length)add('language',language);
 for(const field of ['authors','subjects','description','publisher','date','rights']){
  const term=metadataTerms[field];
  if(dcNodes(term).length||!metadata[field])continue;
  for(const value of Array.isArray(metadata[field])?metadata[field]:[metadata[field]])add(term,value);
 }
 const hasSeries=entries.some(node=>legacyMetaIs(node,'calibre:series'))||collectionIds(entries).size>0;
 if(metadata.series&&!hasSeries){
  if(version==='2.0'){
   fields.push('<meta name="calibre:series" content="'+esc(metadata.series)+'"/>');
   if(metadata.series_index)fields.push('<meta name="calibre:series_index" content="'+esc(metadata.series_index)+'"/>');
  }else{
   const id=uniqueId('einkxt-series');
   fields.push('<meta id="'+id+'" property="belongs-to-collection">'+esc(metadata.series)+'</meta>');
   fields.push('<meta refines="#'+id+'" property="collection-type">series</meta>');
   if(metadata.series_index)fields.push('<meta refines="#'+id+'" property="group-position">'+esc(metadata.series_index)+'</meta>');
  }
 }
 const serializer=new XMLSerializer();
 const retained=entries.map(node=>serializer.serializeToString(node)).join('');
 const modified=version==='3.0'?'<meta property="dcterms:modified">'+new Date().toISOString().replace(/\.\d+Z$/,'Z')+'</meta>':'';
 return {xml:'<metadata xmlns:dc="'+DC_METADATA+'">'+fields.join('')+retained+coverMeta+modified+'</metadata>',uid,uidId,title};
}

async function toEpub(b,version,kepub=false,opts={}){
 if(!b.spineMap){
  const paths=new Map();
  for(const [index,ch] of b.chapters.entries()){
   const doc=new DOMParser().parseFromString('<html><body>'+sanitize(ch.html)+'</body></html>','text/html');
   for(const el of doc.body.querySelectorAll('[id]'))if(el.id)paths.set(el.id,paths.has(el.id)?-1:index);
  }
  for(const [id,index] of paths)if(index<0)paths.delete(id);
  b={...b,generatedIdPaths:paths};
 }
 const entries=[['mimetype',enc.encode('application/epub+zip')]],ids=b.chapters.map((_,i)=>'c'+i),chapManifest=b.chapters.map((_,i)=>'<item id="c'+i+'" href="text/chapter'+i+'.xhtml" media-type="application/xhtml+xml"/>').join(''),coverIndex=(b.resources||[]).findIndex(r=>b.coverData&&r.data===b.coverData),resourceManifest=(b.resources||[]).map((r,i)=>r.metadataOnly?'':'<item id="r'+i+'" href="'+esc(r.path.slice('OEBPS/'.length))+'" media-type="'+esc(r.media||'application/octet-stream')+'"'+(version==='3.0'&&i===coverIndex?' properties="cover-image"':'')+'/>').join(''),coverMeta=version==='2.0'&&coverIndex>=0?'<meta name="cover" content="r'+coverIndex+'"/>':'',spine=ids.map(id=>'<itemref idref="'+id+'"/>').join('');
 const metadata=epubMetadataXml(b,version,opts,coverMeta);
 const preserveSourceToc=opts.rebuild_toc===false&&!opts.split_chapters&&Array.isArray(b.tocEntries)&&b.tocEntries.length>0;
 const tocEntries=preserveSourceToc?b.tocEntries.map(entry=>({bodyIndex:Number(entry.bodyIndex)||0,fragment:entry.fragment||'',label:entry.label||'',level:Number(entry.level)||1})).filter(entry=>entry.bodyIndex>=0&&entry.bodyIndex<b.chapters.length&&entry.label).map(entry=>({...entry,href:'text/chapter'+entry.bodyIndex+'.xhtml'+(entry.fragment?'#'+entry.fragment:'')})):b.chapters.map((chapter,index)=>({bodyIndex:index,fragment:'',label:chapter.title||'Chapter '+(index+1),level:1,href:'text/chapter'+index+'.xhtml'}));
 const tocTree=[],tocStack=[{level:0,children:tocTree}];
 for(const entry of tocEntries){const level=Math.max(1,Math.min(6,entry.level||1));while(tocStack.length>1&&tocStack[tocStack.length-1].level>=level)tocStack.pop();const item={level,label:entry.label,href:entry.href,children:[]};tocStack[tocStack.length-1].children.push(item);tocStack.push({level,children:item.children});}
 const renderNavList=items=>'<ol>'+items.map(item=>'<li><a href="'+esc(item.href)+'">'+esc(item.label)+'</a>'+(item.children.length?renderNavList(item.children):'')+'</li>').join('')+'</ol>';
 let playOrder=0;const renderNcx=items=>items.map(item=>{playOrder++;return '<navPoint id="nav'+playOrder+'" playOrder="'+playOrder+'"><navLabel><text>'+esc(item.label)+'</text></navLabel><content src="'+esc(item.href)+'"/>'+renderNcx(item.children)+'</navPoint>';}).join('');
 const nav='<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><h1>Contents</h1>'+renderNavList(tocTree)+'</nav></body></html>';
 const ncx='<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="'+esc(metadata.uid)+'"/></head><docTitle><text>'+esc(metadata.title)+'</text></docTitle><navMap>'+renderNcx(tocTree)+'</navMap></ncx>';
 const navItem=version==='3.0'?'<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>':'<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>';
 const spineAttrs=version==='2.0'?' toc="ncx"':'';
 entries.push(['META-INF/container.xml',enc.encode('<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')]);
 const prefix=version==='3.0'&&b.epubPrefix?' prefix="'+esc(b.epubPrefix)+'"':'';
 entries.push(['OEBPS/content.opf',enc.encode('<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="'+version+'" unique-identifier="'+esc(metadata.uidId)+'"'+prefix+'>'+metadata.xml+'<manifest>'+chapManifest+resourceManifest+navItem+'</manifest><spine'+spineAttrs+'>'+spine+'</spine></package>')]);
 if(version==='3.0')entries.push(['OEBPS/nav.xhtml',enc.encode('<?xml version="1.0" encoding="UTF-8"?>'+nav)]);else entries.push(['OEBPS/toc.ncx',enc.encode('<?xml version="1.0" encoding="UTF-8"?>'+ncx)]);
 b.chapters.forEach((c,i)=>entries.push(['OEBPS/text/chapter'+i+'.xhtml',enc.encode('<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"'+(version==='3.0'&&c.epubPrefix?' epub:prefix="'+esc(c.epubPrefix)+'"':'')+'><head><title>'+esc(c.title||b.title||'Untitled')+'</title></head><body>'+serializeXhtmlFragment(kepub?koboWrapHtml(rewriteChapter(c,i,b),i):rewriteChapter(c,i,b),version)+'</body></html>')]));
 for(const r of b.resources||[])entries.push([r.path,r.data]);
 return zip(entries,'application/epub+zip',opts.output_compression||'standard');
}
export async function inspectBookImages(file,options={}){
 const book=await parse(file,options);
 const images=(book.resources||[])
  .filter(resource=>(resource.media||'').toLowerCase().startsWith('image/'))
  .map(({path,sourcePath,media,data})=>({path:sourcePath||path,media,data,cover:false}));
 if(book.coverData){
  const index=images.findIndex(image=>image.data===book.coverData);
  const cover=index>=0?images.splice(index,1)[0]:{
   path:'',media:book.coverMediaType||'image/jpeg',data:book.coverData
  };
  images.unshift({...cover,cover:true});
 }
 return images;
}

function isAnimatedPng(data){
 const view=new DataView(data.buffer,data.byteOffset,data.byteLength);
 for(let offset=8;offset+12<=data.length;){
  const length=view.getUint32(offset),type=view.getUint32(offset+4);
  if(length>data.length-offset-12||type===0x49444154)return false;
  if(type===0x6163544c)return true; // acTL, before the first IDAT
  offset+=length+12;
 }
 return false;
}

const clampByte=value=>Math.max(0,Math.min(255,value));
const luminance=(red,green,blue)=>Math.round(red*.299+green*.587+blue*.114);

function processRasterPixels(pixels,width,height,options){
 const {brightness,contrast,whitening,grayscale,levels,dither}=options;
 if(brightness!==1){
  for(let i=0;i<pixels.length;i+=4){
   for(let channel=0;channel<3;channel++)pixels[i+channel]=Math.trunc(clampByte(pixels[i+channel]*brightness));
  }
 }
 if(contrast!==1){
  let sum=0;
  for(let i=0;i<pixels.length;i+=4)sum+=luminance(pixels[i],pixels[i+1],pixels[i+2]);
  const mean=Math.round(sum/(width*height));
  for(let i=0;i<pixels.length;i+=4){
   for(let channel=0;channel<3;channel++){
    pixels[i+channel]=Math.trunc(clampByte(mean+(pixels[i+channel]-mean)*contrast));
   }
  }
 }
 if(whitening){
  const threshold=255-Math.round(127*whitening/100);
  for(let i=0;i<pixels.length;i+=4){
   for(let channel=0;channel<3;channel++)if(pixels[i+channel]>=threshold)pixels[i+channel]=255;
  }
 }
 if(!grayscale)return;
 const step=255/(levels-1);
 if(dither==='none'||levels===256){
  for(let i=0;i<pixels.length;i+=4){
   const value=Math.round(luminance(pixels[i],pixels[i+1],pixels[i+2])/step)*step;
   pixels[i]=pixels[i+1]=pixels[i+2]=value;
  }
  return;
 }
 const kernel=dither==='floyd-steinberg'
  ?[[1,0,7/16],[-1,1,3/16],[0,1,5/16],[1,1,1/16]]
  :[[1,0,1/8],[2,0,1/8],[-1,1,1/8],[0,1,1/8],[1,1,1/8],[0,2,1/8]];
 const errors=Array.from({length:3},()=>new Float64Array(width));
 for(let y=0;y<height;y++){
  const current=errors[0];
  for(let x=0;x<width;x++){
   const index=(y*width+x)*4;
   const old=clampByte(luminance(pixels[index],pixels[index+1],pixels[index+2])+current[x]);
   const value=Math.round(old/step)*step;
   pixels[index]=pixels[index+1]=pixels[index+2]=value;
   const error=old-value;
   if(!error)continue;
   for(const [dx,dy,weight] of kernel){
    const target=x+dx;
    if(target>=0&&target<width)errors[dy][target]+=error*weight;
   }
  }
  current.fill(0);
  errors.push(errors.shift());
 }
}

export const BROWSER_PROFILE_BOUNDS={
 generic:[1200,1200],x4:[800,480],xteink_x3:[792,528],
 metalio_eink4:[800,480],metalio_eink4_plus:[684,1216],
 kobo_clara_bw:[1072,1448],pocketbook_era:[1264,1680],
 kindle_paperwhite:[1236,1648]
};
export async function optimizeBrowserImage(data,media,opts){
 const type=(media||'').toLowerCase().split(';')[0].trim();
 if(!['image/png','image/jpeg'].includes(type)||typeof createImageBitmap!=='function')return{data,media};
 if(type==='image/png'&&isAnimatedPng(data))return{data,media};
 let bitmap;
 try{bitmap=await createImageBitmap(new Blob([data],{type}));}catch{return{data,media};}
 const bounded=(value,min,max,fallback)=>Number.isFinite(value)?Math.min(max,Math.max(min,value)):fallback;
 const brightness=bounded(opts.image_brightness,0,4,1);
 const contrast=bounded(opts.image_contrast,0,4,1);
 const whitening=bounded(opts.image_whiten_background,0,100,0);
 const dither=['none','atkinson','floyd-steinberg'].includes(opts.image_dither)
  ?opts.image_dither:opts.atkinson_dither?'atkinson':'none';
 const levels=[2,4,16,256].includes(opts.image_gray_levels)?opts.image_gray_levels:dither==='none'?256:16;
 const max=bounded(opts.image_max_side,64,10000,1200);
 const profileBounds=BROWSER_PROFILE_BOUNDS[opts.image_profile];
 const useProfileBounds=Boolean(profileBounds)&&max===Math.max(...profileBounds);
 const widthBound=useProfileBounds?profileBounds[0]:max;
 const heightBound=useProfileBounds?profileBounds[1]:max;
 const scale=Math.min(1,widthBound/bitmap.width,heightBound/bitmap.height);
 const width=Math.max(1,Math.round(bitmap.width*scale)),height=Math.max(1,Math.round(bitmap.height*scale));
 const adjust=brightness!==1||contrast!==1||whitening!==0||opts.image_grayscale;
 let canvas,ctx;
 try{
  if(scale===1&&!adjust&&type==='image/png')return{data,media};
  canvas=typeof OffscreenCanvas!=='undefined'?new OffscreenCanvas(width,height):Object.assign(document.createElement('canvas'),{width,height});
  ctx=canvas.getContext('2d',{willReadFrequently:Boolean(adjust)});
  if(!ctx)return{data,media};
  ctx.drawImage(bitmap,0,0,width,height);
 }finally{bitmap.close();}
 if(adjust){
  const imageData=ctx.getImageData(0,0,width,height);
  processRasterPixels(imageData.data,width,height,{brightness,contrast,whitening,grayscale:opts.image_grayscale,levels,dither});
  ctx.putImageData(imageData,0,0);
 }
 const quality=bounded(opts.jpeg_quality,1,100,84)/100;
 const blob=canvas.convertToBlob?await canvas.convertToBlob({type,quality}):await new Promise(resolve=>canvas.toBlob(resolve,type,quality));
 if(!blob)throw new Error('Browser image optimization failed to encode an image.');
 return{data:new Uint8Array(await blob.arrayBuffer()),media:type};
}
function applyBrowserPreservation(book,opts){
 const preserveMetadata=opts.preserve_metadata!==false,preserveCover=opts.preserve_cover!==false;
 const preserveStyles=opts.preserve_styles!==false,preserveFootnotes=opts.preserve_footnotes!==false;
 const preserveInternalLinks=opts.preserve_internal_links!==false,embedFonts=opts.embed_fonts===true;
 if(!preserveMetadata)book.author='';
 if(!preserveCover){book.coverData=null;book.coverMediaType=null;}
 const isFont=r=>/^(?:font\/|application\/(?:font-woff2?|vnd\.ms-opentype|vnd\.ms-fontobject|font-sfnt|x-font-))/i.test(r.media||'')||/\.(?:ttf|otf|woff2?|eot|pfa|pfb)(?:[?#]|$)/i.test(r.path||'');
 book.resources=(book.resources||[]).filter(r=>{
  if(!preserveStyles&&((r.media||'').toLowerCase().split(';')[0].trim()==='text/css'||/\.css(?:[?#]|$)/i.test(r.path||'')))return false;
  if(!embedFonts&&isFont(r))return false;
  if(!embedFonts&&(r.media||'').toLowerCase().split(';')[0].trim()==='text/css'){
   const css=typeof r.data==='string'?r.data:new TextDecoder().decode(r.data);
   r.data=new TextEncoder().encode(css.replace(/@font-face\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/gi,''));
  }
  return true;
 });
 const resourcePaths=new Set((book.resources||[]).flatMap(r=>[r.path,r.sourcePath].filter(Boolean).map(p=>p.replace(/^OEBPS\//,''))));
 for(const chapter of book.chapters||[]){
  const doc=new DOMParser().parseFromString('<html><body>'+sanitize(chapter.html)+'</body></html>','text/html'),body=doc.body;
  if(!preserveStyles){body.querySelectorAll('style').forEach(el=>el.remove());body.querySelectorAll('[style]').forEach(el=>el.removeAttribute('style'));}
  if(!preserveFootnotes){
   const noteEls=[...body.querySelectorAll('*')].filter(el=>{
    return isFootnoteElement(el);
   });
   const noteIds=new Set(noteEls.map(el=>el.id).filter(Boolean));
   noteEls.forEach(el=>el.remove());
   body.querySelectorAll('a').forEach(a=>{
    const semantic=[...semanticTokens(a)].join(' ');
    const target=(a.getAttribute('href')||'').replace(/^#/,'');
    if(/noteref|backlink/.test(semantic)||noteIds.has(target)){
     a.replaceWith(...a.childNodes);
    }
   });
  }
  if(!preserveInternalLinks){
   body.querySelectorAll('a[href]').forEach(a=>{
    const href=(a.getAttribute('href')||'').trim(),semantic=[...semanticTokens(a)].join(' ');
    if(preserveFootnotes&&/noteref|backlink/.test(semantic))return;
    if(/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href))return;
    const resolved=pathResolve(chapter.sourcePath||'',href),target=resolved.replace(/^OEBPS\//,'');
    if(resourcePaths.has(resolved)||resourcePaths.has(target))return;
    const ext=target.includes('.')?target.split('.').pop().toLowerCase():'';
    if(ext&&!['xhtml','html','htm'].includes(ext))return;
    a.removeAttribute('href');
   });
  }
  chapter.html=body.innerHTML;
 }
}
function applyBrowserCoverOverride(book,override){
 if(!override||!Object.keys(override).length)return;
 if(override.action==='remove'&&Object.keys(override).length===1){book.coverData=null;book.coverMediaType=null;return;}
 if(override.action!=='set'||Object.keys(override).length!==2||typeof override.path!=='string'||!override.path)throw new Error('Invalid cover edit.');
 const resource=(book.resources||[]).find(item=>item.path===override.path||item.sourcePath===override.path);
 if(!resource||!/^image\//i.test(resource.media||''))throw new Error('The selected cover does not match an embedded image resource.');
 book.coverData=resource.data;
 book.coverMediaType=resource.media;
}
function ensureEpubCoverResource(book){
 if(!book.coverData||(book.resources||[]).some(resource=>resource.data===book.coverData))return;
 const media=book.coverMediaType||'image/jpeg',extension=({'image/png':'png','image/jpeg':'jpg','image/gif':'gif','image/svg+xml':'svg','image/webp':'webp'})[media]||'bin';
 const paths=new Set((book.resources||[]).map(resource=>resource.path));
 let path='OEBPS/images/einkxt-cover.'+extension,index=2;
 while(paths.has(path)){const suffix=index++;path='OEBPS/images/einkxt-cover-'+suffix+'.'+extension;}
 book.resources??=[];
 book.resources.push({path,sourcePath:path,media,data:book.coverData});
}
function cleanBrowserMarkup(book){
 for(const chapter of book.chapters||[]){
  const doc=new DOMParser().parseFromString('<html><body>'+sanitize(chapter.html)+'</body></html>','text/html');
  for(const element of [...doc.body.querySelectorAll('style,span')].reverse()){
   if(!(element.textContent||'').trim()&&element.children.length===0&&element.attributes.length===0)element.remove();
  }
  chapter.html=doc.body.innerHTML;
 }
}
function browserChapterBlocks(html){
 const doc=new DOMParser().parseFromString('<html><body>'+sanitize(html)+'</body></html>','text/html');
 return [...doc.body.childNodes].filter(node=>node.nodeType===Node.ELEMENT_NODE||(node.nodeType===Node.TEXT_NODE&&(node.nodeValue||'').trim())).map(node=>{
  if(node.nodeType===Node.ELEMENT_NODE)return node.cloneNode(true);
  const paragraph=doc.createElement('p');paragraph.textContent=node.nodeValue||'';return paragraph;
 });
}
function browserHasHeading(node){
 return /^(?:H[1-6]|TITLE)$/.test(node.tagName)||Boolean(node.querySelector('h1,h2,h3,h4,h5,h6,title'));
}
function browserHeadingTitle(nodes,fallback){
 for(const node of nodes){
  const heading=node.matches?.('h1,h2,h3,h4,h5,h6,title')?node:node.querySelector?.('h1,h2,h3,h4,h5,h6,title');
  const title=(heading?.textContent||'').replace(/\s+/g,' ').trim();
  if(title)return title.slice(0,160);
 }
 return fallback;
}
async function applyBrowserOptions(book,opts){
 if(opts.cleanup!==false)cleanBrowserMarkup(book);
 applyBrowserPreservation(book,opts);
 if(opts.optimize_images){
  const excluded=new Set(Array.isArray(opts.image_optimization_exclusions)?opts.image_optimization_exclusions:[]);
  const optimizeCover=opts.optimize_cover_images!==false,optimizeInterior=opts.optimize_interior_images!==false;
  const originalCover=book.coverData,coverResource=(book.resources||[]).find(resource=>originalCover&&resource.data===originalCover);
  for(const resource of book.resources||[]){if(!optimizeInterior||excluded.has(resource.sourcePath||resource.path))continue;const result=await optimizeBrowserImage(resource.data,resource.media,opts);resource.data=result.data;resource.media=result.media;}
  const coverKey=coverResource&&(coverResource.sourcePath||coverResource.path);
  const coverExcluded=excluded.has('@cover')||(coverKey&&excluded.has(coverKey));
  if(coverResource&&optimizeCover&&optimizeInterior){book.coverData=coverResource.data;book.coverMediaType=coverResource.media;}
  else if(book.coverData&&optimizeCover&&!coverExcluded){const result=await optimizeBrowserImage(book.coverData,book.coverMediaType||'image/jpeg',opts);book.coverData=result.data;book.coverMediaType=result.media;}
 }
 if(opts.split_chapters){
  const expanded=[];
  for(const chapter of book.chapters||[]){
   const blocks=browserChapterBlocks(chapter.html),candidates=blocks.map((node,index)=>browserHasHeading(node)?index:-1).filter(index=>index>=0);
   const starts=[0,...candidates.slice(1)],groups=[];
   for(let index=0;index<starts.length;index++){
    const start=starts[index],end=index+1<starts.length?starts[index+1]:blocks.length;
    const group=blocks.slice(start,end);
    if(group.length)groups.push(group);
   }
   if(groups.length>1){
    for(const group of groups)expanded.push({title:browserHeadingTitle(group,chapter.title||''),html:group.map(node=>node.outerHTML).join(''),sourcePath:chapter.sourcePath});
   }else expanded.push(chapter);
  }
  book.chapters=expanded;
 }
 return book;
}
export async function previewChapterSplit(file,opts={}){
 const book=await parse(file,opts),targetBytes=Math.max(1,Math.min(5000,Number(opts.split_target_kb)||30))*1024,proposed_splits=[],chapter_entries=[];
 for(const [chapterIndex,chapter] of (book.chapters||[]).entries()){
  const blocks=browserChapterBlocks(chapter.html),candidates=blocks.map((node,index)=>browserHasHeading(node)?index:-1).filter(index=>index>=0);
  const starts=[0,...candidates.slice(1)];
  for(let index=0;index<starts.length;index++){
   const start=starts[index],end=index+1<starts.length?starts[index+1]:blocks.length,group=blocks.slice(start,end);
   const text=group.map(node=>node.textContent||'').join(' '),bytes=enc.encode(text).length;
   const title=browserHeadingTitle(group,chapter.title||('Chapter '+(chapterIndex+1)));
   chapter_entries.push({source_body_index:chapterIndex,first_node_index:start,last_node_index:Math.max(start,end-1),title,estimated_text_bytes:bytes,exceeds_target:bytes>targetBytes});
  }
  let currentBytes=0,currentCount=0;
  for(const child of blocks){
   if(browserHasHeading(child)&&currentCount>0&&currentBytes>=targetBytes){
    proposed_splits.push({chapter:chapter.title||('Chapter '+(chapterIndex+1)),before:(child.textContent||'').trim(),bytes_before:currentBytes});
    currentBytes=0;currentCount=0;
   }
   currentBytes+=enc.encode(child.outerHTML).length;currentCount++;
  }
 }
 return {...analyzeBrowserStructure(book,opts),chapter_entries,proposed_splits};
}
function analyzeBrowserStructure(book,opts){
 const headingTags=new Set(['H1','H2','H3','H4','H5','H6','TITLE']);
 const wordCount=value=>(String(value||'').match(/[\p{L}\p{N}]+(?:[’'’-][\p{L}\p{N}]+)*/gu)||[]).length;
 const threshold=Math.max(100,Number(opts.long_section_threshold_words)||8000);
 const splitTargetWords=3500,longSections=[],issues=[],splitProposals=[];
 let headingCount=0,sectionCount=0;
 for(const [bodyIndex,chapter] of (book.chapters||[]).entries()){
  const doc=new DOMParser().parseFromString('<html><body>'+sanitize(chapter.html)+'</body></html>','text/html');
  const children=[...doc.body.children],headings=children.filter(node=>headingTags.has(node.tagName)&&(node.textContent||'').trim());
  const chapterWords=wordCount(doc.body.textContent||'');
  const chapterHeadings=[...doc.body.querySelectorAll('h1,h2,h3,h4,h5,h6,title')].map(node=>(node.textContent||'').replace(/\s+/g,' ').trim()).filter(Boolean);
  headingCount+=headings.length;sectionCount+=children.length;
  if(children.length&&!headings.length)issues.push({kind:'missing-heading',location:'body['+bodyIndex+']',message:'Не найден явный заголовок верхнего уровня.',severity:'warning'});
  for(const [nodeIndex,node] of children.entries()){
   const title=(node.textContent||'').replace(/\s+/g,' ').trim(),count=wordCount(title);
   const hasNestedHeading=[...node.children].some(child=>headingTags.has(child.tagName)&&(child.textContent||'').trim());
   if(!headingTags.has(node.tagName)&&!hasNestedHeading)issues.push({kind:'heading-check',location:'body['+bodyIndex+']/node['+nodeIndex+']',message:'У узла нет явного заголовка; проверьте, является ли он отдельной главой.',severity:'info'});
   if(count<threshold)continue;
   issues.push({kind:'long-section',location:'body['+bodyIndex+']/node['+nodeIndex+']',message:'Длинный узел: примерно '+count+' слов.',severity:'warning'});
   const sectionTitle=title.slice(0,100)||chapter.title||'Раздел '+(nodeIndex+1);
   const candidates=[];let running=0,elementIndex=0;
   for(const childNode of [...node.childNodes]){
    if(childNode.nodeType===Node.TEXT_NODE){running+=wordCount(childNode.nodeValue);continue;}
    if(childNode.nodeType!==Node.ELEMENT_NODE)continue;
    const child=childNode,childTitle=(child.textContent||'').replace(/\s+/g,' ').trim();
    if(headingTags.has(child.tagName)&&childTitle&&running>0&&running<count)candidates.push({index:elementIndex,title:childTitle.slice(0,100),words:running});
    running+=wordCount(child.textContent);elementIndex++;
   }
   const selected=[];let startWords=0,minSegment=Math.max(1,Math.floor(splitTargetWords/3));
   while(count-startWords>splitTargetWords*1.5){
    const eligible=candidates.filter(item=>item.words>=startWords+minSegment&&item.words<=count-minSegment&&!selected.some(chosen=>chosen.index===item.index));
    if(!eligible.length)break;
    const chosen=eligible.sort((a,b)=>Math.abs(a.words-(startWords+splitTargetWords))-Math.abs(b.words-(startWords+splitTargetWords))||a.index-b.index)[0];
    selected.push(chosen);startWords=chosen.words;
   }
   selected.sort((a,b)=>a.index-b.index);
   const segmentCounts=[];let previousWords=0;
   for(const item of selected){segmentCounts.push(Math.max(0,item.words-previousWords));previousWords=item.words;}
   segmentCounts.push(Math.max(0,count-previousWords));
   const reason=selected.length?'Предложены существующие дочерние заголовки; автоматическое изменение не выполнено.':'Безопасных дочерних заголовков для разделения не найдено; требуется ручная проверка.';
   splitProposals.push({body_index:bodyIndex,node_index:nodeIndex,title:sectionTitle,reason,estimated_words:count,boundary_indices:selected.map(x=>x.index),boundary_titles:selected.map(x=>x.title),segment_word_counts:segmentCounts});
  }
  if(chapterWords>=threshold){
   longSections.push({title:chapter.title||chapterHeadings[0]||'Chapter '+(bodyIndex+1),words:chapterWords,candidates:chapterHeadings.slice(1)});
  }
 }
 return {chapter_count:(book.chapters||[]).length,heading_count:headingCount,section_count:sectionCount,issues,split_proposals:opts.suggest_chapter_splits===false?[]:splitProposals,long_sections:opts.suggest_chapter_splits===false?[]:longSections};
}
function applyBookMetadata(book,values){
 const edits=metadataOverrides(values);
 if(Object.hasOwn(edits,'title'))book.title=edits.title;
 if(Object.hasOwn(edits,'authors')){book.authors=edits.authors;book.author=edits.authors.join('; ');}
 for(const field of ['language','description','publisher','date','rights','series','series_index'])if(Object.hasOwn(edits,field))book[field]=edits[field];
 if(Object.hasOwn(edits,'subjects'))book.subjects=edits.subjects;
 if(Object.hasOwn(edits,'identifiers')){book.identifiers=edits.identifiers;book.identifier=edits.identifiers[0]||'';}
 return book;
}
export async function convertBook(file,output,opts={}){const edits=metadataOverrides(opts.metadata_overrides);if(edits&&Object.keys(edits).length&&!epubOutputs.has(output)&&!['fb2','fb2zip','fb3','fb3zip','mobi','azw','azw3','azw8'].includes(output))throw Error('Metadata edits require EPUB, FB2, FB3, MOBI or AZW3 conversion.');if(['mobi','azw','azw3','azw8'].includes(output)&&Object.hasOwn(edits,'rights'))throw Error('This output format does not support rights metadata edits.');if(['fb3','fb3zip','mobi','azw','azw3','azw8'].includes(output)&&(Object.hasOwn(edits,'series')||Object.hasOwn(edits,'series_index')))throw Error('This output format does not support series metadata edits.');if(opts.cover_override&&Object.keys(opts.cover_override).length&&!['epub2','epub3','kepub','fb2','fb2zip','fb3','fb3zip','mobi','azw','azw3','azw8'].includes(output))throw Error('Cover edits require EPUB, FB2, FB3, MOBI or KF8 output.');if(output==='pdf'&&opts.pdf_searchable===true&&/\.pdf$/i.test(file.name)){const blob=await makeSearchablePdf(file,opts);return{blob,filename:file.name.replace(/\.pdf$/i,'')+'.pdf',structure:null};}let b=await parse(file,opts);materializeInlineImages(b);b=await applyBrowserOptions(b,opts);applyBrowserCoverOverride(b,opts.cover_override);if(epubOutputs.has(output))ensureEpubCoverResource(b);if(!epubOutputs.has(output)&&['fb2','fb2zip','fb3','fb3zip','mobi','azw','azw3','azw8'].includes(output))b=applyBookMetadata(b,edits);const structure=analyzeBrowserStructure(b,opts);let blob,ext;if(output==='fb2zip'){blob=await zip([['book.fb2',enc.encode(toFb2(b,opts))]],'application/zip',opts.output_compression||'standard');ext='fb2.zip';}else if(output==='fb3'||output==='fb3zip'){const inner=await toFb3(b,opts),bytes=new Uint8Array(await inner.arrayBuffer());if(output==='fb3zip'){blob=await zip([['book.fb3',bytes]],'application/zip',opts.output_compression||'standard');ext='fb3.zip';}else{blob=inner;ext='fb3';}}else if(output==='epub3'||output==='epub2'){blob=await toEpub(b,output==='epub2'?'2.0':'3.0',false,opts);ext='epub';}else if(output==='kepub'){blob=await toEpub(b,'3.0',true,opts);ext='kepub.epub';}else if(output==='fb2'){blob=new Blob([toFb2(b,opts)],{type:'application/xml'});ext='fb2';}else if(output==='txt'){blob=new Blob([toTxt(b)],{type:'text/plain;charset=utf-8'});ext='txt';}else if(output==='md'){blob=new Blob([writeBrowserMarkdown(b)],{type:'text/markdown;charset=utf-8'});ext='md';}else if(output==='rtf'){blob=new Blob([toRtf(b)],{type:'application/rtf'});ext='rtf';}else if(output==='odt'){blob=await toOdt(b);ext='odt';}else if(output==='docx'){blob=await toDocx(b);ext='docx';}else if(output==='html'){blob=new Blob([toHtml(b)],{type:'text/html;charset=utf-8'});ext='html';}else if(output==='mobi'||output==='azw'){blob=new Blob([writeMobi(b)],{type:'application/x-mobipocket-ebook'});ext=output;}else if(output==='azw3'){blob=new Blob([writeKf8(b,opts)],{type:'application/vnd.amazon.ebook'});ext='azw3';}else if(output==='azw8'){blob=new Blob([writeKf8(b,opts)],{type:'application/vnd.amazon.ebook'});ext='azw8';}else if(output==='pdf'){blob=await toPdf(b,opts.pdf_page_size||'A4');ext='pdf';}else throw Error('This output format is not yet available in browser mode: '+output);return{blob,filename:file.name.replace(/\.(?:fb2\.zip|fb3\.zip|fbz|[^.]+)$/i,'')+'.'+ext,structure};}
function isExternalEpubUrl(value){const s=String(value||"").trim();return !s||s.startsWith("#")||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(s);}
function epubReferencePath(value){const s=String(value||"").trim(),path=s.split("#")[0].split("?")[0];try{return decodeURIComponent(path);}catch{return path;}}
function srcsetTokens(value){const tokens=[];let index=0;while(index<value.length){while(index<value.length&&(value[index]===","||/\s/.test(value[index])))index++;const start=index;while(index<value.length&&!/\s/.test(value[index]))index++;const raw=value.slice(start,index),url=raw.replace(/,+$/,"");if(url)tokens.push({url,start,end:start+url.length});if(raw.endsWith(","))continue;while(index<value.length&&value[index]!==",")index++;if(index<value.length)index++;}return tokens;}
function replaceSrcsetResource(value,target,replacement){const spans=srcsetTokens(value).filter(token=>token.url===target);for(const token of spans.reverse())value=value.slice(0,token.start)+replacement+value.slice(token.end);return{text:value,count:spans.length};}
function cssResourceReferences(text){const refs=[];for(const m of text.matchAll(/url\(\s*(?:[\'"])?([^\'")]+)(?:[\'"])?\s*\)/gi))refs.push(m[1].trim());for(const m of text.matchAll(/@import\s+(?:url\(\s*)?[\'"]?([^\'"\s);]+)[\'"]?\s*\)?/gi))refs.push(m[1].trim());return [...new Set(refs)];}
function replaceCssResource(text,target,replacement){
 let count=0;
 text=text.replace(/url\(\s*(?:"([^"]+)"|\'([^\']+)\'|([^\'")]*?))\s*\)/gi,(whole,doubleQuoted,singleQuoted,unquoted)=>{const value=(doubleQuoted??singleQuoted??unquoted??"").trim();if(value!==target)return whole;count++;const quote=doubleQuoted!==undefined?"\"":singleQuoted!==undefined?"\'":"";return "url("+quote+replacement+quote+")";});
 text=text.replace(/(@import\s+)(?:"([^"]+)"|\'([^\']+)\'|([^\s;]+))/gi,(whole,prefix,doubleQuoted,singleQuoted,unquoted)=>{const value=doubleQuoted??singleQuoted??unquoted??"";if(value.toLowerCase().startsWith("url(")||value!==target)return whole;count++;const quote=doubleQuoted!==undefined?"\"":singleQuoted!==undefined?"\'":"";return prefix+quote+replacement+quote;});
 return {text,count};
}
const EPUB_OPS_NS="http://www.idpf.org/2007/ops";
function epubTypeTokens(element){let value="";for(const attribute of [...element.attributes])if((attribute.name.toLowerCase()==="epub:type")||(attribute.localName?.toLowerCase()==="type"&&attribute.namespaceURI===EPUB_OPS_NS))value=attribute.value;return value.toLowerCase().split(/\s+/).filter(Boolean);}
function semanticTokens(element){return new Set([...epubTypeTokens(element),...(element.getAttribute("rel")||"").toLowerCase().split(/\s+/),...(element.getAttribute("role")||"").toLowerCase().split(/\s+/),...[...element.classList].filter(x=>x.startsWith("einkxt-epub-")).map(x=>x.slice("einkxt-epub-".length))]);}
function isFootnoteElement(element){const t=semanticTokens(element);return ["footnote","endnote","doc-footnote","doc-endnote"].some(x=>t.has(x));}
function noteAncestor(element){for(let current=element;current&&current.nodeType===1;current=current.parentElement)if(isFootnoteElement(current))return current.getAttribute("id")||"";return "";}
function auditEpubNavigation(z,manifest){
 const result={footnotes:0,note_backlinks:0,orphan_footnotes:[],missing_backlinks:[],broken_backlinks:[],missing_fragments:[],duplicate_ids:[],issues:[]};
 const documents=new Map(),notes=new Map(),refs=[],backs=[],links=[];
 const key=(path,id)=>path+"\0"+id;
 const issue=(kind,source,target,message)=>result.issues.push({kind,source,target,message});
 const decodeFragment=s=>{try{return decodeURIComponent(s);}catch{return s;}};
 for(const [path,item] of manifest){
  const media=(item.getAttribute("media-type")||"").toLowerCase();if(!/(?:html|xml|ncx)/.test(media))continue;
  const raw=z.get(path);if(!raw)continue;
  const elements=[...xml(utf8.decode(raw)).getElementsByTagName("*")],ids=new Map();
  documents.set(path,{elements,ids});
  for(const el of elements){
   const id=el.getAttribute("id")||"",name=el.localName==="a"?el.getAttribute("name")||"":"";
   for(const ident of new Set([id,name].filter(Boolean)))ids.set(ident,(ids.get(ident)||0)+1);
   if(isFootnoteElement(el)){result.footnotes++;if(id)notes.set(key(path,id),{path,id});else issue("footnote-without-id",path,"","Footnote/endnote container has no ID.");}
  }
  for(const [id,count] of ids)if(count>1){result.duplicate_ids.push({source:path,id,count});issue("duplicate-id",path,id,"ID occurs "+count+" times in this XHTML document.");}
 }
 function resolve(path,href){
  const hash=href.indexOf("#");if(hash<0)return null;
  const fragment=decodeFragment(href.slice(hash+1));if(!fragment)return null;
  const rawPath=href.slice(0,hash).split("?")[0];let targetPath=path;
  if(rawPath){try{targetPath=pathResolve(pathBase(path),rawPath);}catch{return null;}}
  return {path:targetPath,id:fragment,key:key(targetPath,fragment)};
 }
 for(const [path,{elements}] of documents)for(const el of elements){
  const href=(el.getAttribute("href")||"").trim();if(!href||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href))continue;
  const tokens=semanticTokens(el),isRef=tokens.has("noteref")||tokens.has("doc-noteref"),isBack=tokens.has("backlink")||tokens.has("doc-backlink");
  if(!href.includes("#"))continue;
  const target=resolve(path,href),id=el.getAttribute("id")||"";
  if(!target){issue("empty-fragment",path,href,"Internal link has an empty or invalid fragment.");continue;}
  links.push({path,target});
  if(isRef){if(id)refs.push({source:key(path,id),target});else issue("noteref-without-id",path,target.id,"Noteref link has no ID for its backlink.");}
  if(isBack){const noteId=noteAncestor(el);backs.push({path,note:noteId?key(path,noteId):"",target});}
 }
 for(const {path,target} of links){
  const count=documents.get(target.path)?.ids.get(target.id)||0;
  if(!count){result.missing_fragments.push({source:path,target:target.id});issue("missing-fragment",path,target.id,"Internal fragment target does not exist.");}
  else if(count>1)issue("ambiguous-fragment",path,target.id,"Internal fragment target is duplicated.");
 }
 const expected=new Map(),actual=new Map();
 for(const ref of refs){
  if(!notes.has(ref.target.key)){issue("noteref-target",ref.target.path,ref.target.id,"Noteref does not target a recognized footnote/endnote.");continue;}
  if(!expected.has(ref.target.key))expected.set(ref.target.key,new Set());
  expected.get(ref.target.key).add(ref.source);
 }
 for(const back of backs){
  if(!back.note){result.broken_backlinks.push({source:back.path,note:"",target:back.target.id});issue("broken-backlink",back.path,back.target.id,"Backlink is outside a footnote/endnote container.");continue;}
  result.note_backlinks++;
  if(!actual.has(back.note))actual.set(back.note,new Set());actual.get(back.note).add(back.target.key);
 }
 for(const [k,note] of notes){
  const want=expected.get(k),got=actual.get(k)||new Set();
  if(!want){result.orphan_footnotes.push({source:note.path,id:note.id});issue("orphan-footnote",note.path,note.id,"Footnote/endnote has no incoming noteref.");continue;}
  const missing=[...want].filter(x=>!got.has(x)).map(x=>x.split("\0")[1]);
  if(missing.length){result.missing_backlinks.push({source:note.path,id:note.id,missing});issue("missing-backlink",note.path,note.id,"Missing backlink(s) for noteref ID(s): "+missing.join(", "));}
  for(const target of got)if(!want.has(target)){const id=target.split("\0")[1];result.broken_backlinks.push({source:note.path,note:note.id,target:id});issue("broken-backlink",note.path,note.id+" -> "+id,"Backlink points to an unrelated noteref ID.");}
 }
 return result;
}
export async function auditEpub(file){
 const z=await unzip(file),container=z.get("META-INF/container.xml");
 if(!container)throw Error("EPUB container.xml is missing");
 const opf=cleanPath(node(xml(utf8.decode(container)),"rootfile")?.getAttribute("full-path")||"");
 if(!opf||!z.has(opf))throw Error("EPUB package document is missing");
 const doc=xml(utf8.decode(z.get(opf))),base=pathBase(opf),manifest=new Map(),missing=[],missing_manifest=[],unique=[],ambiguous=[];
 for(const item of nodes(doc,"item")){const path=pathResolve(base,item.getAttribute("href")||"");manifest.set(path,item);if(!z.has(path))missing_manifest.push(path);}
 let checked=0;
 for(const [path,item] of manifest){const data=z.get(path),media=(item.getAttribute("media-type")||"").toLowerCase();if(!data)continue;
  if(/(?:html|xml|ncx)/.test(media)){const content=xml(utf8.decode(data));for(const element of [...content.getElementsByTagName("*")])for(const attribute of [...element.attributes]){const name=(attribute.localName||attribute.name).toLowerCase();if(name==="style"){for(const href of cssResourceReferences(attribute.value)){if(isExternalEpubUrl(href))continue;let target;try{target=pathResolve(pathBase(path),href);}catch{continue;}checked++;if(!z.has(target))missing.push({source:path,target:href,kind:"inline-css",attribute:attribute.name});}continue;}if(name==="srcset"){for(const token of srcsetTokens(attribute.value)){const href=token.url;if(isExternalEpubUrl(href))continue;let target;try{target=pathResolve(pathBase(path),href);}catch{continue;}checked++;if(!z.has(target))missing.push({source:path,target:href,kind:"srcset",attribute:attribute.name});}continue;}if(!["src","href","poster","data"].includes(name))continue;const href=attribute.value.trim();if(isExternalEpubUrl(href))continue;let target;try{target=pathResolve(pathBase(path),href);}catch{continue;}checked++;if(!z.has(target))missing.push({source:path,target:href,kind:"content",attribute:attribute.name});}}
  else if(media==="text/css"){const css=utf8.decode(data);for(const href of cssResourceReferences(css)){if(isExternalEpubUrl(href))continue;let target;try{target=pathResolve(pathBase(path),href);}catch{continue;}checked++;if(!z.has(target))missing.push({source:path,target:href,kind:"css"});}}
 }
 const deduped=[...new Map(missing.map(item=>[item.source+"\0"+item.kind+"\0"+(item.attribute||"")+"\0"+item.target,item])).values()];
 for(const issue of deduped){const targetPath=epubReferencePath(issue.target),baseName=targetPath.split("/").pop().toLowerCase(),candidates=[...z.keys()].filter(path=>path.split("/").pop().toLowerCase()===baseName),suffix=(issue.target.match(/[?#].*$/)||[""])[0];if(candidates.length===1)unique.push({...issue,replacement:relativePath(issue.source,candidates[0])+suffix});else if(candidates.length>1)ambiguous.push({...issue,candidates});}
 const navigation=auditEpubNavigation(z,manifest);
 return{checked,missing:deduped,missing_manifest,unique_repairs:unique,ambiguous_repairs:ambiguous,navigation,zip_crc_verified:true};
}
export async function verifyEpub(file){const z=await unzip(file),r=await auditEpub(file);return{...r,zip_crc_verified:true,entries:z.size};}
export async function repairEpub(file,ambiguousApprovals=[]){
 const z=await unzip(file),report=await auditEpub(file);
 const selected=[];
 for(const approval of ambiguousApprovals){const issue=report.ambiguous_repairs.find(item=>item.source===approval.source&&item.target===approval.target&&item.kind===approval.kind&&(item.attribute||"")===(approval.attribute||""));if(!issue)throw Error("Ambiguous resource suggestion is stale or unknown: "+approval.source+" -> "+approval.target);if(!issue.candidates.includes(approval.candidate))throw Error("Selected resource is not an audited candidate: "+approval.candidate);const suffix=(issue.target.match(/[?#].*$/)||[""])[0];selected.push({...issue,replacement:relativePath(issue.source,approval.candidate)+suffix});}
 const repairs=[...report.unique_repairs,...selected];if(!repairs.length)throw Error("No approved resource repairs available");
 let applied=0;
 for(const issue of repairs){const raw=z.get(issue.source);if(!raw)throw Error("Repair source disappeared: "+issue.source);let changed=0;
  if(issue.kind==="css"){const result=replaceCssResource(utf8.decode(raw),issue.target,issue.replacement);changed=result.count;if(changed)z.set(issue.source,enc.encode(result.text));}
  else if(issue.kind==="inline-css"){const content=xml(utf8.decode(raw));for(const element of [...content.getElementsByTagName("*")]){const value=element.getAttribute(issue.attribute);if(value===null)continue;const result=replaceCssResource(value,issue.target,issue.replacement);if(result.count){element.setAttribute(issue.attribute,result.text);changed+=result.count;}}if(changed)z.set(issue.source,enc.encode(new XMLSerializer().serializeToString(content)));}
  else if(issue.kind==="srcset"){const content=xml(utf8.decode(raw));for(const element of [...content.getElementsByTagName("*")]){const value=element.getAttribute(issue.attribute);if(value===null)continue;const result=replaceSrcsetResource(value,issue.target,issue.replacement);if(result.count){element.setAttribute(issue.attribute,result.text);changed+=result.count;}}if(changed)z.set(issue.source,enc.encode(new XMLSerializer().serializeToString(content)));}
  else{const content=xml(utf8.decode(raw));for(const element of [...content.getElementsByTagName("*")])for(const attribute of [...element.attributes])if(attribute.name===issue.attribute){const value=attribute.value,trimmed=value.trim();if(trimmed!==issue.target)continue;const leading=value.match(/^\s*/)?.[0]||"",trailing=value.match(/\s*$/)?.[0]||"";element.setAttributeNS(attribute.namespaceURI,attribute.name,leading+issue.replacement+trailing);changed++;}if(changed)z.set(issue.source,enc.encode(new XMLSerializer().serializeToString(content)));}
  if(!changed)throw Error("Audited resource reference changed before repair: "+issue.source+" -> "+issue.target);applied+=changed;
 }
 if(!applied)throw Error("No audited resource references were repaired");const entries=[...z.entries()].sort((a,b)=>a[0]==="mimetype"?-1:b[0]==="mimetype"?1:0);return zip(entries);
}
