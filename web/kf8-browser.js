/* Bounded browser-local KF8/AZW3 XHTML skeleton/fragment importer. */
import {createHuffDecoder} from './huffcdic-browser.js?v=4.613.0';
const MAX_FILE=512*1024*1024,MAX_TEXT=256*1024*1024,utf8=new TextDecoder("utf-8");
const r16=(b,o)=>(b[o]<<8)|b[o+1],r32=(b,o)=>((b[o]*0x1000000)+(b[o+1]<<16)+(b[o+2]<<8)+b[o+3])>>>0;
const dec=(b,c)=>new TextDecoder(c,{fatal:false}).decode(b);
const join=parts=>{const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let o=0;for(const p of parts){out.set(p,o);o+=p.length;}return out;};
const media=b=>b[0]===255&&b[1]===216&&b[2]===255?"image/jpeg":b.length>=8&&b[0]===137&&b[1]===80&&b[2]===78&&b[3]===71&&b[4]===13&&b[5]===10&&b[6]===26&&b[7]===10?"image/png":b.length>=6&&["GIF87a","GIF89a"].includes(utf8.decode(b.slice(0,6)))?"image/gif":b.length>=2&&b[0]===66&&b[1]===77?"image/bmp":b.length>=12&&utf8.decode(b.slice(0,4))==="RIFF"&&utf8.decode(b.slice(8,12))==="WEBP"?"image/webp":null;
const ext=m=>({"image/jpeg":"jpg","image/png":"png","image/gif":"gif","image/bmp":"bmp","image/webp":"webp"})[m]||"bin";
function varlen(b,o){let v=0;for(let i=0;i<4;i++){const p=o+i;if(p>=b.length)throw Error("Truncated KF8 variable-length integer.");const x=b[p];v=(v<<7)|(x&127);if(x&128)return[v,i+1];}throw Error("KF8 variable-length integer exceeds four bytes.");}
export function palmDoc(b,limit){const o=[];for(let i=0;i<b.length;){const c=b[i++];if(c===0)o.push(0);else if(c<=8){if(i+c>b.length)throw Error("Truncated PalmDOC literal run.");for(let j=0;j<c;j++)o.push(b[i++]);}else if(c>=192)o.push(32,c^128);else if(c>=128&&c<=191){if(i>=b.length)throw Error("Truncated PalmDOC reference.");const p=(c<<8)|b[i++],d=(p>>3)&2047,n=(p&7)+3;if(!d||d>o.length)throw Error("Invalid PalmDOC reference.");for(let j=0;j<n;j++)o.push(o[o.length-d]);}else o.push(c);if(o.length>limit)throw Error("PalmDOC expansion exceeds declared KF8 text length.");}return Uint8Array.from(o);}
export function textRecordPayload(record,header){
 if(header.length<0xF4||r32(header,20)<0xE4)return record;
 const flags=r16(header,0xF2);let end=record.length;
 for(let bit=1;bit<16;bit++){if(!(flags&(1<<bit)))continue;
  let size=0,count=0,found=false;
  for(let i=end-1;i>=Math.max(0,end-4);i--){const v=record[i];size+=(v&127)*2**(7*count++);if(v&128){found=true;break;}}
  if(!found||size<count||size>end)throw Error("Invalid MOBI trailing-data length.");
  end-=size;
 }
 if(flags&1){if(!end)throw Error("Missing MOBI multibyte trailer.");const size=(record[end-1]&3)+1;if(size>end)throw Error("Invalid MOBI multibyte trailer.");end-=size;}
 return record.slice(0,end);
}
function readPdb(raw){if(raw.length>MAX_FILE)throw Error("AZW3 exceeds the 512 MiB browser limit.");if(raw.length<86||!["BOOKMOBI","TEXtREAd"].includes(utf8.decode(raw.slice(60,68))))throw Error("Not a recognized PalmDB/AZW3 container.");const n=r16(raw,76),table=78+n*8;if(n<2||table>raw.length)throw Error("Invalid AZW3 PalmDB record table.");const offsets=[];for(let i=0;i<n;i++)offsets.push(r32(raw,78+i*8));offsets.push(raw.length);if(offsets.some((v,i)=>v<table||v>=offsets[i+1]||offsets[i+1]>raw.length))throw Error("Invalid AZW3 PalmDB record offsets.");return offsets.slice(0,-1).map((v,i)=>raw.subarray(v,offsets[i+1]));}
export function findKf8Combo(records,r0){let hint=null;if(r0.length>=132&&utf8.decode(r0.slice(16,20))==="MOBI"){const ml=r32(r0,20),start=16+ml;if((r32(r0,128)&64)&&start+12<=r0.length&&utf8.decode(r0.slice(start,start+4))==="EXTH"){const len=r32(r0,start+4),count=r32(r0,start+8);if(len>=12&&len<=r0.length-start){let p=start+12;for(let i=0;i<Math.min(count,4096)&&p+8<=start+len;i++){const k=r32(r0,p),s=r32(r0,p+4);if(s<8||p+s>start+len)break;if(k===121&&s>=12){hint=r32(r0,p+8);break;}p+=s;}}}}const candidates=[];if(hint!==null)candidates.push(hint);records.forEach((r,i)=>{if(i!==hint&&utf8.decode(r.slice(0,8))==="BOUNDARY")candidates.push(i);});for(const i of candidates)if(i>=0&&i+1<records.length&&utf8.decode(records[i].slice(0,8))==="BOUNDARY"){const r=records[i+1];if(r.length>=40&&utf8.decode(r.slice(16,20))==="MOBI"&&(r32(r,36)>=8||r32(r,24)===248))return i+1;}return null;}
function parseIndex(records,firstIndex){if(firstIndex<0||firstIndex>=records.length)throw Error("KF8 index record index is out of range.");const first=records[firstIndex];if(first.length<56||utf8.decode(first.slice(0,4))!=="INDX")throw Error("Missing/malformed KF8 INDX header.");const tagxOff=r32(first,4),entryCount=r32(first,24),cncCount=r32(first,52);if(entryCount>100000||cncCount>100000||firstIndex+1+entryCount+cncCount>records.length)throw Error("KF8 index record range exceeds limits.");if(tagxOff+12>first.length)throw Error("KF8 TAGX offset out of range.");const tagx=first.slice(tagxOff);if(utf8.decode(tagx.slice(0,4))!=="TAGX")throw Error("KF8 index has no TAGX table.");const tagxLen=r32(tagx,4),controlCount=r32(tagx,8);if(tagxLen<12||tagxLen>tagx.length||(tagxLen-12)%4||controlCount>32)throw Error("Malformed KF8 TAGX table.");const tags=[];for(let p=12;p<tagxLen;p+=4)tags.push([...tagx.slice(p,p+4)]);const entries=[];
 for(let i=0;i<entryCount;i++){const rec=records[firstIndex+1+i];if(rec.length<56||utf8.decode(rec.slice(0,4))!=="INDX")throw Error("Malformed KF8 index entry record.");const idxt=r32(rec,20),count=r32(rec,24);if(count>100000||idxt+4+2*count>rec.length)throw Error("KF8 IDXT exceeds its record.");for(let j=0;j<count;j++){const off=r16(rec,idxt+4+2*j);if(off>=rec.length)throw Error("KF8 entry offset is out of range.");const nameLen=rec[off];if(off+1+nameLen>rec.length)throw Error("KF8 entry name is truncated.");const name=dec(rec.slice(off+1,off+1+nameLen),"ascii"),start=off+1+nameLen;if(start+controlCount>rec.length)throw Error("KF8 entry control bytes are truncated.");let pos=start+controlCount,controlIndex=0;const tagMap={};for(const [tag,per,mask,endFlags]of tags){if(endFlags&1){controlIndex++;continue;}if(mask===0)continue;const at=start+controlIndex;if(at>=rec.length)throw Error("KF8 control-byte index out of range.");const value=rec[at]&mask;let countValues=null,byteBudget=null;if(value===mask){if((mask&(mask-1))!==0){[byteBudget]=varlen(rec,pos);pos+=varlen(rec,pos)[1];}else countValues=1;}else{let shift=0,m=mask&-mask;while(m>1){m>>=1;shift++;}countValues=value>>shift;}const vals=[];if(countValues!==null){if(countValues*per>100000)throw Error("KF8 index tag value count exceeds limit.");for(let k=0;k<countValues*per;k++){const [v,n]=varlen(rec,pos);pos+=n;vals.push(v);}}else{let used=0;while(used<byteBudget){const [v,n]=varlen(rec,pos);pos+=n;used+=n;vals.push(v);if(used>byteBudget)throw Error("KF8 index tag exceeds byte budget.");}}(tagMap[tag]||(tagMap[tag]=[])).push(...vals);}entries.push({name,tags:tagMap});if(entries.length>100000)throw Error("KF8 index entry limit exceeded.");}}
 return entries;
}
// NCX is optional. Invalid navigation must not discard readable XHTML.
function readNavigation(records,index,fragments){
 const result=new Map(),byFid=new Map();
 if(!index||index>=records.length)return result;
 fragments.forEach((f,fid)=>{const section=f.tags[3]?.[0];if(section!==undefined)byFid.set(fid,section);});
 try{
  const header=records[index],entries=r32(header,24),count=r32(header,52);
  for(const entry of parseIndex(records,index)){
   const offset=entry.tags[3]?.[0],position=entry.tags[6]||[],section=byFid.get(position[0]);
   if(offset===undefined||section===undefined)continue;
   const recordNo=offset>>>16,start=offset&65535;
   if(recordNo>=count)continue;
   const record=records[index+1+entries+recordNo];if(!record||start>=record.length)continue;
   const [length,n]=varlen(record,start);if(length>16384||length>record.length-start-n)continue;
   const label=utf8.decode(record.subarray(start+n,start+n+length)).trim();
   if(label){const item={label,level:Math.max(1,Math.min(6,(entry.tags[4]?.[0]??0)+1)),fid:position[0],offset:position[1]??null};
    if(!result.has(section))result.set(section,[]);result.get(section).push(item);}
  }
 }catch{return new Map();}
 return result;
}
function decodeFlow(records,r0,codec){const comp=r16(r0,0),length=r32(r0,4),count=r16(r0,8);if(length>MAX_TEXT||!count||1+count>records.length)throw Error("Invalid KF8 text length or record count.");const parts=[],huff=comp===17480?createHuffDecoder(records,r0):null;let total=0;for(const rec of records.slice(1,1+count)){const left=length-total;if(left<=0)break;const payload=textRecordPayload(rec,r0);let p;if(comp===1)p=payload.slice(0,left);else if(comp===2)p=palmDoc(payload,left);else if(comp===17480)p=huff.decode(payload,left);else throw Error("Unsupported KF8 compression "+comp);parts.push(p);total+=p.length;}if(total!==length)throw Error("Declared KF8 text length does not match decoded text.");return join(parts);}
// Tokenize opening-tag attributes so text resembling an ID inside another attribute is ignored.
function kfIdAttribute(tag){
 const name=tag.match(/^<[a-z][^\s/>]*/i);if(!name)return null;
 const re=/\s+([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
 re.lastIndex=name[0].length;
 for(let a;(a=re.exec(tag));){
  if(a[1].toLowerCase()!=="id")continue;
  const value=a[2]??a[3]??a[4];if(!value)return null;
  return {value,index:a.index+a[0].lastIndexOf(value)};
 }
 return null;
}
function kfHasPositionLinks(raw){
 const token=new TextEncoder().encode("kindle:pos:fid:");
 for(let i=0;i+token.length<=raw.length;i++){
  if((raw[i]|32)!==token[0])continue;
  let j=1;while(j<token.length&&(raw[i+j]|32)===token[j])j++;
  if(j===token.length)return true;
 }
 return false;
}
function safeHtml(bytes,codec){const d=new DOMParser().parseFromString(dec(bytes,codec),"text/html");d.querySelectorAll("script,iframe,object,embed,form,base,style,meta[http-equiv]").forEach(n=>n.remove());for(const e of d.body.querySelectorAll("*"))for(const a of [...e.attributes])if(/^on/i.test(a.name)||["srcdoc","srcset","style"].includes(a.name.toLowerCase())||(["href","src","xlink:href"].includes(a.name.toLowerCase())&&/^\s*(javascript|vbscript):/i.test(a.value)))e.removeAttribute(a.name);return d;}
export async function readKf8(file,sourceBytes=null){
 if(file.size>512*1024*1024)throw Error("AZW3 exceeds the 512 MiB browser limit.");
 const bytes=sourceBytes??new Uint8Array(await file.arrayBuffer());
 if(bytes.length>512*1024*1024)throw Error("AZW3 exceeds the 512 MiB browser limit.");
 let records=readPdb(bytes),r0=records[0],sharedResources=[];if(r0.length<40||utf8.decode(r0.slice(16,20))!=="MOBI")throw Error("AZW3 record 0 has no MOBI header.");let ml=r32(r0,20);if(ml<24||16+ml>r0.length)throw Error("AZW3 MOBI header length is invalid.");let type=r32(r0,24),encoding=r32(r0,28),version=r32(r0,36);if(version<8&&type!==248){const k=findKf8Combo(records,r0);if(k===null)throw Error("Input is MOBI6, not a KF8/AZW3 book.");const legacyStart=r0.length>=112?r32(r0,108):0xffffffff;if(legacyStart>=1+r16(r0,8)&&legacyStart<k-1)sharedResources=records.slice(legacyStart,k-1);records=records.slice(k);r0=records[0];if(r0.length<40||utf8.decode(r0.slice(16,20))!=="MOBI")throw Error("Combo KF8 record 0 is malformed.");ml=r32(r0,20);if(ml<24||16+ml>r0.length)throw Error("Combo KF8 MOBI header length is invalid.");type=r32(r0,24);encoding=r32(r0,28);version=r32(r0,36);}if(version<8&&type!==248)throw Error("Not a KF8/AZW3 book.");if(![65001,1252].includes(encoding))throw Error("Unsupported KF8 text encoding "+encoding);const codec=encoding===65001?"utf-8":"windows-1252";if(r16(r0,12)!==0)throw Error("Encrypted AZW3 is not supported (DRM).");const raw=decodeFlow(records,r0,codec);
 const fdstIndex=r32(r0,192),ncxIndex=r32(r0,244),fragIndex=r32(r0,248),skelIndex=r32(r0,252);if([fdstIndex,fragIndex,skelIndex].some(i=>i>=records.length))throw Error("KF8 FDST/SKEL/FRAG index out of range.");const fdst=records[fdstIndex];if(fdst.length<12||utf8.decode(fdst.slice(0,4))!=="FDST")throw Error("KF8 FDST record missing.");const flowCount=r32(fdst,8);if(!flowCount||flowCount>1024||12+flowCount*8>fdst.length)throw Error("Invalid KF8 FDST table.");const flows=[];for(let i=0;i<flowCount;i++)flows.push([r32(fdst,12+i*8),r32(fdst,16+i*8)]);const [flowStart,flowEnd]=flows[0];if(flowStart>flowEnd||flowEnd>raw.length)throw Error("KF8 primary flow outside decoded text.");
 const skeletons=parseIndex(records,skelIndex),fragments=parseIndex(records,fragIndex);let cursor=0;const resourceStart=r0.length>=112?r32(r0,108):0xffffffff,resources=[],recordMap=new Map();if(resourceStart!==0xffffffff&&resourceStart<records.length)for(let i=resourceStart;i<records.length;i++){const data=records[i],m=media(data);if(m){const p="kf8/images/resource-"+i+"."+ext(m);resources.push({sourcePath:p,path:p,media:m,data});recordMap.set(i,p);recordMap.set(String(i-resourceStart+1),p);}}
 const sharedByIndex=new Map();
 for(let i=0;i<sharedResources.length;i++){
  const key=String(i+1),data=sharedResources[i],m=media(data);
  if(!m||recordMap.has(key))continue;
  const p="kf8/images/shared-"+(i+1)+"."+ext(m);
  resources.push({sourcePath:p,path:p,media:m,data});
  recordMap.set(key,p);sharedByIndex.set(i,data);
 }
 const navigation=readNavigation(records,ncxIndex,fragments);
 const chapters=[],tocEntries=[],navigationByFid=new Map(),linkTargets=new Map(),chapterIds=[];let work=0,sectionIndex=0,anchorCount=0;const hasPositionLinks=kfHasPositionLinks(raw);
 for(const entries of navigation.values())for(const item of entries){
  if(item.offset===null)continue;
  if(!navigationByFid.has(item.fid))navigationByFid.set(item.fid,new Map());
  const targets=navigationByFid.get(item.fid);
  if(!targets.has(item.offset))targets.set(item.offset,[]);
  targets.get(item.offset).push(item);
 }
 for(const sk of skeletons){
  const nav=navigation.get(sectionIndex++)||[],tags=sk.tags,num=(tags[1]||[0])[0],pair=tags[6]||[];
  if(pair.length<2||num>fragments.length-cursor||num>4096)throw Error("Invalid KF8 skeleton.");
  const firstFid=cursor,selected=fragments.slice(cursor,cursor+num);cursor+=num;
  const [offset,length]=pair;if(offset<flowStart||offset+length>flowEnd)throw Error("KF8 skeleton outside primary flow.");
  work+=length;if(work>512*1024*1024)throw Error("KF8 reconstruction exceeds safety limit.");
  let skeleton=raw.subarray(offset,offset+length);
  const markerEntries=new Map(),edits=[];
  for(let fragmentIndex=0;fragmentIndex<selected.length;fragmentIndex++){
   const fr=selected[fragmentIndex];
   const fp=fr.tags[6]||[];if(fp.length<2)throw Error("KF8 fragment has no offset/length.");
   const [fo,fl]=fp,insert=Number(fr.name)-offset,source=offset+length+fo;
   if(!Number.isSafeInteger(insert)||insert<0||insert>skeleton.length||source<flowStart||source+fl>flowEnd)throw Error("KF8 fragment coordinates out of bounds.");
   work+=skeleton.length+fl+16*edits.length;if(work>512*1024*1024)throw Error("KF8 reconstruction exceeds safety limit.");
   for(const edit of edits)if(edit.at>=insert)edit.at+=fl;
   const payload=raw.subarray(source,source+fl);
   const fid=firstFid+fragmentIndex,targets=navigationByFid.get(fid)||new Map();
   if(hasPositionLinks&&fid!==undefined){
    const anchors=[],sourceText=dec(payload,"windows-1252");
    for(const match of sourceText.matchAll(/<[a-z](?:[^<>"']|"[^"]*"|'[^']*')*>/gi)){
     const id=kfIdAttribute(match[0]);
     if(!id)continue;
     if(++anchorCount>100000)throw Error("KF8 internal anchor count exceeds safety limit.");
     const {value}=id,start=match.index+id.index;
     let anchor=dec(payload.subarray(start,start+value.length),codec);
     if(anchor.includes("&"))anchor=new DOMParser().parseFromString("<body>"+anchor.replace(/</g,"&lt;")+"</body>","text/html").body.textContent;
     if(anchor)anchors.push({start:match.index,end:match.index+match[0].length,anchor});
    }
    linkTargets.set(fid,{bodyIndex:chapters.length,length:payload.length,anchors});
   }
   if(targets.size){
    // Windows-1252 decoding provides one character per byte for ASCII tag offsets.
    const sourceText=dec(payload,"windows-1252"),lower=sourceText.toLowerCase();
    for(const match of sourceText.matchAll(/<[a-z](?:[^<>"']|"[^"]*"|'[^']*')*>/gi)){
     const end=match.index+match[0].length,items=targets.get(end);
     if(!items||(!/\sid\s*=/i.test(match[0])&&!/^<h[1-6]\b/i.test(match[0])))continue;
     let marker="data-einkxt-kf8-nav-"+markerEntries.size;
     while(lower.includes(marker))marker+="x";
     const at=insert+end-(match[0].endsWith("/>")?2:1);
     edits.push({at,data:kfEnc.encode(" "+marker+'=""')});
     markerEntries.set(marker,items);
    }
   }
   skeleton=join([skeleton.subarray(0,insert),payload,skeleton.subarray(insert)]);
  }
  if(edits.length){
   const parts=[];let last=0;
   for(const {at,data} of edits.sort((a,b)=>a.at-b.at)){parts.push(skeleton.subarray(last,at),data);last=at;}
   parts.push(skeleton.subarray(last));skeleton=join(parts);
  }
  const d=safeHtml(skeleton,codec);
  const usedIds=new Set([...d.body.querySelectorAll("[id]")].map(e=>e.id));
  for(const [marker,items] of markerEntries){
   const h=d.body.querySelector("["+marker+"]");if(!h)continue;
   h.removeAttribute(marker);
   if(!h.id){let id="kf8-toc-"+tocEntries.length+"-"+markerEntries.size;while(usedIds.has(id))id+="x";h.id=id;usedIds.add(id);}
   for(const item of items)item.fragment=h.id;
  }
  if(nav.length&&!d.body.querySelector("h1,h2,h3,h4,h5,h6")){
   const h=d.createElement("h"+nav[0].level);h.textContent=nav[0].label;d.body.prepend(h);
  }
  for(const item of nav)tocEntries.push({bodyIndex:chapters.length,fragment:item.fragment||"",label:item.label,level:item.level});
  for(const img of d.body.querySelectorAll("img")){
   const src=img.getAttribute("src")||"",m=src.match(/^kindle:embed:([0-9a-v]+)(?:\?|$)/i);
   if(m){let index=0;for(const ch of m[1].toLowerCase())index=index*32+"0123456789abcdefghijklmnopqrstuv".indexOf(ch);const p=recordMap.get(String(index));if(p){img.setAttribute("src","../"+p.slice(4));continue;}}
   img.remove();
  }
  chapterIds.push(usedIds);
  chapters.push({title:d.body.querySelector("h1,h2,h3,h4,h5,h6")?.textContent.trim()||"",html:d.body.innerHTML,sourcePath:"kf8/text/chapter"+chapters.length+".xhtml"});
 }
 // KF8 positional hyperlinks use fragment-relative byte offsets, not document IDs.
 const base32=value=>{let n=0;for(const c of value.toLowerCase()){n=n*32+"0123456789abcdefghijklmnopqrstuv".indexOf(c);if(!Number.isSafeInteger(n))return null;}return n;};
 for(let i=0;i<chapters.length;i++){
  const ch=chapters[i];if(!/kindle:pos:fid:/i.test(ch.html))continue;
  const d=new DOMParser().parseFromString("<html><body>"+ch.html+"</body></html>","text/html");
  for(const a of d.body.querySelectorAll("a[href]")){
   const m=(a.getAttribute("href")||"").match(/^kindle:pos:fid:([0-9a-v]+):off:([0-9a-v]+)$/i);
   if(!m)continue;
   const dest=linkTargets.get(base32(m[1])),off=base32(m[2]);
   if(!dest||off===null||off>dest.length)continue;
   let anchor="";
   if(off){
    // Select the nearest preceding tag with an ID, including positions inside its opening tag.
    let lo=0,hi=dest.anchors.length;
    while(lo<hi){const mid=(lo+hi)>>>1;if(dest.anchors[mid].start<off)lo=mid+1;else hi=mid;}
    anchor=dest.anchors[lo-1]?.anchor||"";
    if(!anchor||!chapterIds[dest.bodyIndex]?.has(anchor))continue;
   }
   const target=dest.bodyIndex===i&&anchor?"":"chapter"+dest.bodyIndex+".xhtml";
   a.setAttribute("href",target+(anchor?"#"+encodeURIComponent(anchor):""));
  }
  ch.html=d.body.innerHTML;
 }
 if(!chapters.length)throw Error("KF8 skeleton/fragment records produced no readable chapters.");const titleOff=r0.length>=108?r32(r0,100):0,titleLen=r0.length>=108?r32(r0,104):0;let title=file.name.replace(/\.[^.]+$/,""),author="",authors=[],language="en",publisher="",description="",identifiers=[],subjects=[],date="",coverOff=null;if(titleLen&&titleOff+titleLen<=r0.length)title=dec(r0.slice(titleOff,titleOff+titleLen),codec).replace(/[\0 ]+$/g,"").trim();const exStart=16+ml;if(r0.length>=132&&(r32(r0,128)&64)&&utf8.decode(r0.slice(exStart,exStart+4))==="EXTH"){const ex=r0.slice(exStart),size=r32(ex,4),n=r32(ex,8);if(size>=12&&size<=ex.length){let p=12;for(let i=0;i<Math.min(n,1024)&&p+8<=size;i++){const k=r32(ex,p),s=r32(ex,p+4);if(s<8||p+s>size)break;const raw=ex.slice(p+8,p+s),v=dec(raw,codec).replace(/[\0 ]+$/g,"").trim();if(k===100&&v){authors.push(v);if(!author)author=v;}else if(k===101&&!publisher)publisher=v;else if(k===103&&!description)description=v;else if(k===104&&v)identifiers.push(v);else if(k===105&&v)subjects.push(v);else if(k===106&&!date)date=v;else if(k===503&&v)title=v;else if(k===524&&v)language=v;else if(k===201&&s>=12)coverOff=r32(ex,p+8);p+=s;}}}
 const book={title,author,authors,language,publisher,description,identifiers,identifier:identifiers[0]||"",subjects,date,chapters,resources,tocEntries,spineMap:new Map(chapters.map((c,i)=>[c.sourcePath,i]))};if(coverOff!==null){const local=resourceStart!==0xffffffff?records[resourceStart+coverOff]:null,data=local&&media(local)?local:sharedByIndex.get(coverOff);if(data&&media(data)){book.coverData=data;book.coverMediaType=media(data);}}return book;
}

const kfEnc=new TextEncoder();
const kfU16=(b,o,v)=>{b[o]=v>>>8;b[o+1]=v;},kfU32=(b,o,v)=>{b[o]=v>>>24;b[o+1]=v>>>16;b[o+2]=v>>>8;b[o+3]=v;};
const kfJoin=parts=>{const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let at=0;for(const p of parts){out.set(p,at);at+=p.length;}return out;};
function kfVarlen(v){if(!Number.isSafeInteger(v)||v<0||v>=2**28)throw Error("KF8 varint is out of range.");const a=[v&127];v>>=7;while(v){a.push(v&127);v>>=7;}a.reverse();a[a.length-1]|=128;return Uint8Array.from(a);}
function kfBase32(v,width=4){const alphabet="0123456789ABCDEFGHIJKLMNOPQRSTUV";if(v<0)throw Error("Invalid KF8 image index.");let out="";while(v){out=alphabet[v&31]+out;v>>=5;}return(out||"0").padStart(width,"0");}
function kfValidImage(m,b){return m==="image/jpeg"?b[0]===255&&b[1]===216&&b[2]===255:m==="image/png"?b.length>=8&&b[0]===137&&b[1]===80&&b[2]===78&&b[3]===71&&b[4]===13&&b[5]===10&&b[6]===26&&b[7]===10:m==="image/gif"?["GIF87a","GIF89a"].includes(utf8.decode(b.slice(0,6))):m==="image/bmp"?b[0]===66&&b[1]===77:m==="image/webp"?b.length>=12&&utf8.decode(b.slice(0,4))==="RIFF"&&utf8.decode(b.slice(8,12))==="WEBP":false;}
function kfResource(book,ch,href){if(!href||href.startsWith("//")||/^(https?:|data:|mailto:|#)/i.test(href))return null;try{const base=ch.sourcePath||"OEBPS/text/chapter.xhtml",p=new URL(href,new URL(base,"https://ebook.invalid/")).pathname.slice(1);return(book.resources||[]).find(r=>r.path===p||r.sourcePath===p||r.path?.endsWith("/"+p)||r.sourcePath?.endsWith("/"+p))||null;}catch{return null;}}
function kfMakeIndex(rows,entries,{cncCount=0,labelTag=null}={}){
 if(entries.length>2000)throw Error("KF8 index entry count exceeds 2000.");
 const headerSize=192;
 const tagx=kfJoin([kfEnc.encode("TAGX"),Uint8Array.of(0,0,0,12+4*rows.length,0,0,0,1),...rows.map(r=>Uint8Array.from(r))]),first=new Uint8Array(headerSize);
 first.set(kfEnc.encode("INDX"));kfU32(first,4,headerSize);kfU32(first,24,1);kfU32(first,52,cncCount);
 const cncRecords=[],cncOffsets=new Map();
 if(cncCount){
  let parts=[],length=0;
  for(let i=0;i<entries.length;i++){
   let label="",count=0;for(const ch of String(entries[i][2]||"")){if(count++>=256)break;label+=ch;}
   const bytes=kfEnc.encode(label);
   const prefix=kfVarlen(bytes.length);
   if(length+prefix.length+bytes.length>65535){cncRecords.push(kfJoin(parts));parts=[];length=0;}
   cncOffsets.set(i,cncRecords.length*65536+length);
   parts.push(prefix,bytes);length+=prefix.length+bytes.length;
  }
  cncRecords.push(kfJoin(parts));
 }
 kfU32(first,52,cncRecords.length);
 const payload=[],entryOffsets=[];let payloadLength=0;
 for(let i=0;i<entries.length;i++){const [name,tagValues]=entries[i],nameBytes=kfEnc.encode(String(name));if(nameBytes.length>255)throw Error("KF8 index entry name too long.");entryOffsets.push(headerSize+payloadLength);let control=0;const valuesBytes=[];for(const [tag,per,mask,end]of rows){if(end&1||!mask)continue;let values=[...(tagValues[tag]||[])];if(!values.length)continue;if(tag===labelTag)values=[cncOffsets.get(Number(values[0]))];if(values.length%per||values.length/per!==1||(mask&(mask-1))!==0)throw Error("Unsupported KF8 TAGX value shape.");control|=mask;for(const v of values)valuesBytes.push(kfVarlen(Number(v)));}const part=kfJoin([Uint8Array.of(nameBytes.length),nameBytes,Uint8Array.of(control),...valuesBytes]);payload.push(part);payloadLength+=part.length;}
 if(headerSize+payloadLength>60000)throw Error("KF8 index record exceeds size limit.");const entry=new Uint8Array(headerSize+payloadLength+4+2*entries.length);entry.set(kfEnc.encode("INDX"));kfU32(entry,4,headerSize);const idxt=headerSize+payloadLength;kfU32(entry,20,idxt);kfU32(entry,24,entries.length);let at=headerSize;for(const p of payload){entry.set(p,at);at+=p.length;}entry.set(kfEnc.encode("IDXT"),idxt);for(let i=0;i<entryOffsets.length;i++){if(entryOffsets[i]>65535)throw Error("KF8 IDXT offset exceeds 16-bit range.");kfU16(entry,idxt+4+i*2,entryOffsets[i]);}return[kfJoin([first,tagx]),entry,cncRecords];
}
function kfPositionUri(bodyIndex,offset){return "kindle:pos:fid:"+kfBase32(bodyIndex)+":off:"+kfBase32(offset,10);}
function kfPrepareLinks(chapters,bodies){
 const idSets=bodies.map(body=>new Set([...body.querySelectorAll("[id]")].map(e=>e.id))),owners=new Map(),paths=new Map();
 const normalized=path=>decodeURIComponent(new URL(path,"https://ebook.invalid/").pathname);
 for(let i=0;i<chapters.length;i++){
  for(const id of idSets[i]){if(!owners.has(id))owners.set(id,[]);owners.get(id).push(i);}
  if(chapters[i].sourcePath)try{paths.set(normalized(chapters[i].sourcePath),i);}catch{}
 }
 const existing=new Set(bodies.flatMap(body=>[...body.querySelectorAll("a[href]")].map(e=>e.getAttribute("href")))),placeholders=new Map();
 const width=kfPositionUri(0,0).length,prefix="einkxt:link:";let serial=0;
 for(let i=0;i<bodies.length;i++)for(const a of bodies[i].querySelectorAll("a[href]")){
  const href=a.getAttribute("href")||"";if(!href||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href))continue;
  let target=i,anchor;
  try{
   const url=new URL(href,new URL(chapters[i].sourcePath||"chapter.xhtml","https://ebook.invalid/"));
   if(url.origin!=="https://ebook.invalid"||url.search)continue;
   anchor=decodeURIComponent(url.hash.slice(1));
   if(!href.startsWith("#")){
    if(!chapters[i].sourcePath)continue;
    target=paths.get(decodeURIComponent(url.pathname));if(target===undefined)continue;
   }else if(anchor&&!idSets[i].has(anchor)){
    const candidates=owners.get(anchor)||[];if(candidates.length!==1)continue;target=candidates[0];
   }
  }catch{continue;}
  if(anchor&&!idSets[target].has(anchor))continue;
  if(!anchor&&href.startsWith("#"))continue;
  let placeholder;do{placeholder=prefix+String(++serial).padStart(width-prefix.length,"0");}while(existing.has(placeholder));
  placeholders.set(placeholder,{target,anchor});a.setAttribute("href",placeholder);
 }
 return placeholders;
}

function kfPrepareFragment(book,ch,embedMap){
 const d=new DOMParser().parseFromString("<html><body>"+(ch.html||"")+"</body></html>","text/html");
 d.querySelectorAll("script,iframe,object,embed,form,style").forEach(n=>n.remove());
 for(const e of d.body.querySelectorAll("*"))for(const a of [...e.attributes])if(/^on/i.test(a.name)||["srcdoc","srcset","style"].includes(a.name.toLowerCase())||(["href","src","xlink:href"].includes(a.name.toLowerCase())&&/^\s*(javascript|vbscript):/i.test(a.value)))e.removeAttribute(a.name);
 if(ch.title&&!d.body.querySelector("h1,h2,h3,h4,h5,h6")){const h=d.createElement("h1");h.textContent=ch.title;d.body.insertBefore(h,d.body.firstChild);}
 for(const img of d.body.querySelectorAll("img")){const r=kfResource(book,ch,img.getAttribute("src")||""),uri=r?embedMap.get(r):null;if(uri)img.setAttribute("src",uri);else img.remove();}
 const used=new Set([...d.body.querySelectorAll("[id]")].map(e=>e.id)),headings=[];
 let number=0;
 for(const h of d.body.querySelectorAll("h1,h2,h3,h4,h5,h6")){
  const label=(h.textContent||"").trim();number++;
  if(label&&!h.id){let id="einkxt-kf8-heading-"+number;while(used.has(id))id="einkxt-kf8-heading-"+(++number);h.id=id;used.add(id);}
  headings.push(label?{label,level:Number(h.tagName.slice(1))-1}:null);
 }
 return {body:d.body,headings};
}
function kfRenderFragment({body,headings},collectAnchors){
 const serializer=new XMLSerializer(),xhtml=[...body.childNodes].map(n=>serializer.serializeToString(n)).join("")||"<p></p>";
 let last=0,offset=0,i=0;const targets=[];
 for(const match of xhtml.matchAll(/<h[1-6]\b(?:[^<>"']|"[^"]*"|'[^']*')*>/gi)){
  const end=match.index+match[0].length;offset+=kfEnc.encode(xhtml.slice(last,end)).length;last=end;
  const h=headings[i++];if(h)targets.push({...h,offset});
 }
 if(i!==headings.length)throw Error("Cannot locate AZW3 headings in serialized XHTML.");
 const anchors=new Map();
 if(collectAnchors){
  let previous=0,bytes=0;
  for(const match of xhtml.matchAll(/<[a-z](?:[^<>"']|"[^"]*"|'[^']*')*>/gi)){
   const end=match.index+match[0].length;
   bytes+=kfEnc.encode(xhtml.slice(previous,end)).length;previous=end;
   const id=kfIdAttribute(match[0])?.value;
   if(id){const value=id.includes("&")?new DOMParser().parseFromString('<x id="'+id+'"/>',"application/xml").documentElement.getAttribute("id"):id;
    if(value&&!anchors.has(value))anchors.set(value,bytes);}
  }
 }
 return {xhtml,headings:targets,anchors};
}
export function writeKf8(book,opts={}){
 const chapters=book.chapters||[];if(!chapters.length)throw Error("Cannot export an empty book to AZW3.");const title=String(book.title||"Untitled").trim()||"Untitled",titleBytes=kfEnc.encode(title);if(titleBytes.length>65535)throw Error("AZW3 title exceeds 65535 UTF-8 bytes.");
 const images=[],embedMap=new Map();for(const r of book.resources||[]){const m=media(r.data);if(!m||m!==r.media)continue;if(!kfValidImage(m,r.data))throw Error("AZW3 image has an invalid signature.");const uri="kindle:embed:"+kfBase32(images.length+1)+"?mime="+m;embedMap.set(r,uri);images.push(r);}if(book.coverData&&!images.some(r=>r.data===book.coverData)){const m=media(book.coverData);if(m&&kfValidImage(m,book.coverData))images.push({sourcePath:"OEBPS/images/cover."+ext(m),path:"OEBPS/images/cover."+ext(m),media:m,data:book.coverData});}const coverIndex=book.coverData?images.findIndex(r=>r.data===book.coverData):-1;
 const skeletonText='<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>'+title.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")+'</title></head><body></body></html>',skeleton=kfEnc.encode(skeletonText),insertAt=kfEnc.encode(skeletonText.slice(0,skeletonText.indexOf("</body>"))).length,prepared=chapters.map(ch=>kfPrepareFragment(book,ch,embedMap));
 const placeholders=kfPrepareLinks(chapters,prepared.map(r=>r.body));
 const rendered=prepared.map(r=>kfRenderFragment(r,placeholders.size>0||(opts.rebuild_toc===false&&!opts.split_chapters)));
 const fragments=rendered.map(r=>kfEnc.encode(r.xhtml.replace(/<a\b(?:[^<>"']|"[^"]*"|'[^']*')*>/gi,tag=>
  tag.replace(/ href="(einkxt:link:[0-9]+)"/g,(whole,key)=>{
   const link=placeholders.get(key);if(!link)return whole;
   const offset=link.anchor?rendered[link.target].anchors.get(link.anchor):0;
   if(offset===undefined)throw Error("Cannot locate KF8 internal link target in serialized XHTML.");
   return ' href="'+kfPositionUri(link.target,offset)+'"';
  }))));
 const flowParts=[],skelEntries=[],fragEntries=[];let cursor=0;for(let i=0;i<fragments.length;i++){const frag=fragments[i],off=cursor;flowParts.push(skeleton,frag);skelEntries.push([String(i),{1:[1],6:[off,skeleton.length]},""]);fragEntries.push([String(off+insertAt),{2:[i],3:[i],4:[i],6:[0,frag.length]},"kindle:pos:fid:"+kfBase32(i)+":off:0000000000"]);cursor+=skeleton.length+frag.length;}
 const rawFlow=kfJoin(flowParts);if(rawFlow.length>256*1024*1024)throw Error("AZW3 text exceeds 256 MiB.");
 const fdst=new Uint8Array(20);fdst.set(kfEnc.encode("FDST"));kfU32(fdst,4,20);kfU32(fdst,8,1);kfU32(fdst,12,0);kfU32(fdst,16,rawFlow.length);
 const skelRows=[[1,1,1,0],[6,2,2,0],[0,0,0,1]],fragRows=[[2,1,1,0],[3,1,2,0],[4,1,4,0],[6,2,8,0],[0,0,0,1]];
 const [skelFirst,skelEntry]=kfMakeIndex(skelRows,skelEntries,{cncCount:0}),[fragFirst,fragEntry,fragLabels]=kfMakeIndex(fragRows,fragEntries,{cncCount:1,labelTag:2});
 const headingEntries=[];for(let bi=0;bi<rendered.length&&headingEntries.length<2000;bi++)for(const h of rendered[bi].headings){if(headingEntries.length>=2000)break;headingEntries.push([h.label,h.level,bi,h.offset]);}
 if(opts.rebuild_toc===false&&!opts.split_chapters&&Array.isArray(book.tocEntries)&&book.tocEntries.length){
  const preserved=[];
  for(const entry of book.tocEntries){
   const bi=entry.bodyIndex,fragment=entry.fragment||"",label=String(entry.label||"").trim();
   if(!Number.isInteger(bi)||bi<0||bi>=rendered.length||!label)continue;
   let offset=fragment?rendered[bi].anchors.get(fragment):0;
   if(offset===undefined){try{offset=rendered[bi].anchors.get(decodeURIComponent(fragment));}catch{}}
   if(offset===undefined)continue;
   preserved.push([label,Math.max(0,Math.min(5,(Number(entry.level)||1)-1)),bi,offset]);
   if(preserved.length>=2000)break;
  }
  if(preserved.length){headingEntries.length=0;headingEntries.push(...preserved);}
 }
 if(!headingEntries.length)headingEntries.push([title,0,0,0]);const ncxRows=[[3,1,1,0],[4,1,2,0],[6,2,4,0],[21,1,8,0],[22,1,16,0],[23,1,32,0],[0,0,0,1]],ncxEntries=headingEntries.map(([label,level,bi,offset],i)=>[String(i),{3:[i],4:[level],6:[bi,offset]},label]);
 const navStack=[];
 for(let i=0;i<ncxEntries.length;i++){
  const values=ncxEntries[i][1],level=Math.min(Math.max(0,values[4][0]),navStack.length);
  values[4]=[level];navStack.length=level;
  if(navStack.length){const parent=navStack.at(-1),pv=ncxEntries[parent][1];values[21]=[parent];pv[22]??=[i];pv[23]=[i];}
  navStack.push(i);
 }
 const [ncxFirst,ncxEntry,cncRecords]=kfMakeIndex(ncxRows,ncxEntries,{cncCount:1,labelTag:3});
 const textParts=[];for(let i=0;i<rawFlow.length;i+=4096)textParts.push(rawFlow.slice(i,i+4096));if(!textParts.length)textParts.push(new Uint8Array());if(textParts.length>65535)throw Error("AZW3 exceeds PalmDOC text-record count limit.");
 const fdstIndex=1+textParts.length,skelIndex=fdstIndex+1,fragIndex=fdstIndex+3,ncxIndex=fdstIndex+5+fragLabels.length,resourceStart=ncxIndex+2+cncRecords.length,records=[null,...textParts,fdst,skelFirst,skelEntry,fragFirst,fragEntry,...fragLabels,ncxFirst,ncxEntry,...cncRecords,...images.map(r=>r.data)];
 const exRows=[];const add=(k,v)=>{const b=v instanceof Uint8Array?v:kfEnc.encode(String(v)),r=new Uint8Array(8+b.length);kfU32(r,0,k);kfU32(r,4,r.length);r.set(b,8);exRows.push(r);};const addList=(k,v)=>{for(const item of Array.isArray(v)?v:String(v||'').split(';')){if(String(item).trim())add(k,String(item).trim());}};addList(100,book.authors??book.author);add(101,book.publisher);add(103,book.description);addList(104,book.identifiers??book.identifier);addList(105,book.subjects);add(106,book.date);add(503,titleBytes);add(524,book.language);if(coverIndex>=0){const cv=new Uint8Array(4);kfU32(cv,0,coverIndex);add(201,cv);}const exBody=kfJoin(exRows),exth=new Uint8Array(12+exBody.length);exth.set(kfEnc.encode("EXTH"));kfU32(exth,4,exth.length);kfU32(exth,8,exRows.length);exth.set(exBody,12);const titleOffset=16+248+exth.length;
 const r0=new Uint8Array(264);kfU16(r0,0,1);kfU32(r0,4,rawFlow.length);kfU16(r0,8,textParts.length);kfU16(r0,10,4096);kfU16(r0,12,0);r0.set(kfEnc.encode("MOBI"),16);kfU32(r0,20,248);kfU32(r0,24,248);kfU32(r0,28,65001);kfU32(r0,36,8);kfU32(r0,84,titleOffset);kfU32(r0,88,titleBytes.length);kfU32(r0,100,titleOffset);kfU32(r0,104,titleBytes.length);kfU32(r0,108,resourceStart);kfU32(r0,128,64);kfU32(r0,192,fdstIndex);kfU32(r0,244,ncxIndex);kfU32(r0,248,fragIndex);kfU32(r0,252,skelIndex);kfU32(r0,260,0xffffffff);records[0]=kfJoin([r0,exth,titleBytes]);
 if(records.length>65535)throw Error("AZW3 exceeds PalmDB record count limit.");const header=new Uint8Array(78);header.set(titleBytes.slice(0,31));header.set(kfEnc.encode("BOOKMOBI"),60);kfU32(header,68,1);kfU16(header,76,records.length);const table=new Uint8Array(records.length*8);let off=78+table.length;for(let i=0;i<records.length;i++){kfU32(table,i*8,off);table[i*8+4]=0;table[i*8+5]=i>>>16;table[i*8+6]=i>>>8;table[i*8+7]=i;off+=records[i].length;if(off>256*1024*1024)throw Error("AZW3 output exceeds 256 MiB.");}return kfJoin([header,table,...records]);
}
