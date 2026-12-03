/* Bounded HUFF/CDIC decoder shared by browser MOBI6 and KF8 importers. */
const MAX_DICT=16*1024*1024,MAX_PHRASE=64*1024,MAX_DEPTH=32,OVERHEAD=64;
const r16=(b,o)=>(b[o]<<8)|b[o+1],r32=(b,o)=>((b[o]*0x1000000)+(b[o+1]<<16)+(b[o+2]<<8)+b[o+3])>>>0;
const indexBase=(base,length)=>(((base+1)*2**(32-length))-1)>>>0;
export class HuffCdicError extends Error {}
class HuffCdic {
 constructor(huff,cdicRecords){
  this.lengthFirst=new Uint8Array(256);this.settledFirst=new Uint8Array(256);this.baseFirst=new Uint32Array(256);
  this.smallest=new Float64Array(33);this.baseLength=new Uint32Array(33);this.phrases=[];this.dictBytes=0;this.total=null;
  this.readHuff(huff);for(const r of cdicRecords)this.readCdic(r);
  if(this.total===null||this.phrases.length!==this.total)throw new HuffCdicError("CDIC records do not contain the complete declared phrase table.");
 }
 readHuff(b){
  if(b.length<24||String.fromCharCode(...b.slice(0,4))!=="HUFF")throw new HuffCdicError("Missing or malformed HUFF record.");
  const firstOff=r32(b,8),lengthOff=r32(b,12);if(firstOff+1024>b.length||lengthOff+256>b.length)throw new HuffCdicError("HUFF tables exceed record bounds.");
  for(let f=0;f<256;f++){const e=r32(b,firstOff+f*4),len=e&31,settled=!!(e&128);if(len<1||len>32||(len<=8&&!settled))throw new HuffCdicError("Invalid HUFF first-byte entry "+f);this.lengthFirst[f]=len;this.settledFirst[f]=settled?1:0;this.baseFirst[f]=indexBase(e>>>8,len);}
  for(let len=1;len<=32;len++){const at=lengthOff+(len-1)*8;this.smallest[len]=r32(b,at)*2**(32-len);this.baseLength[len]=indexBase(r32(b,at+4),len);}
 }
 charge(n){this.dictBytes+=n;if(this.dictBytes>MAX_DICT)throw new HuffCdicError("CDIC dictionary exceeds 16 MiB.");}
 readCdic(b){
  if(b.length<16||String.fromCharCode(...b.slice(0,4))!=="CDIC")throw new HuffCdicError("Missing or malformed CDIC record.");
  const total=r32(b,8),bits=r32(b,12);if(this.total===null)this.total=total;else if(total!==this.total)throw new HuffCdicError("CDIC records disagree about phrase count.");if(bits>16)throw new HuffCdicError("CDIC index bits exceed limit.");
  const expected=Math.min(2**bits,total-this.phrases.length);if(expected<0||this.phrases.length+expected>65536||16+expected*2>b.length)throw new HuffCdicError("CDIC phrase count is invalid.");
  for(let i=0;i<expected;i++){const start=16+r16(b,16+i*2);if(start<16+expected*2||start+2>b.length)throw new HuffCdicError("CDIC phrase offset overlaps table or exceeds record.");const flag=r16(b,start),len=flag&0x7fff,end=start+2+len;if(end>b.length)throw new HuffCdicError("CDIC phrase exceeds its record.");this.charge(OVERHEAD+len);this.phrases.push({data:b.slice(start+2,end),literal:!!(flag&0x8000),decoding:false});}
 }
 next32(b,bitPos){const byte=Math.floor(bitPos/8),shift=bitPos%8;let window=0;for(let i=0;i<5;i++)window=window*256+(b[byte+i]||0);return Math.floor(window/2**(8-shift))%0x100000000;}
 decode(data,maxOutput){if(!Number.isSafeInteger(maxOutput)||maxOutput<0)throw new RangeError("maxOutput must be a non-negative integer.");return this.decodeStream(data,maxOutput,0);}
 decodeStream(data,maxOutput,depth){
  let out=new Uint8Array(Math.min(maxOutput,Math.max(256,Math.min(data.length*4,65536)))),outLen=0,bitPos=0,totalBits=data.length*8;
  const append=(bytes,count)=>{if(count<=0)return;if(outLen+count>out.length){const cap=Math.min(maxOutput,Math.max(out.length*2,outLen+count)),grown=new Uint8Array(cap);grown.set(out.subarray(0,outLen));out=grown;}out.set(bytes.subarray(0,count),outLen);outLen+=count;};
  while(bitPos<=totalBits&&outLen<maxOutput){const window=this.next32(data,bitPos),first=window>>>24;let len=this.lengthFirst[first],base=this.baseFirst[first];if(!this.settledFirst[first]){while(len<=32&&window<this.smallest[len])len++;if(len>32)throw new HuffCdicError("HUFF code matches no code length.");base=this.baseLength[len];}
   bitPos+=len;if(bitPos>totalBits)break;const index=Math.floor((base-window)/2**(32-len));if(index<0||index>=this.phrases.length)throw new HuffCdicError("HUFF code outside CDIC dictionary.");const phrase=this.getPhrase(index,depth),remain=maxOutput-outLen;if(phrase.length>remain){if(depth)throw new HuffCdicError("Nested CDIC phrase exceeds output limit.");append(phrase,remain);break;}append(phrase,phrase.length);
  }return out.slice(0,outLen);
 }
 getPhrase(index,depth){const p=this.phrases[index];if(p.literal)return p.data;if(p.decoding)throw new HuffCdicError("CDIC phrase recursively references itself.");if(depth>=MAX_DEPTH)throw new HuffCdicError("CDIC phrase nesting exceeds 32 levels.");p.decoding=true;try{const decoded=this.decodeStream(p.data,MAX_PHRASE,depth+1);this.charge(decoded.length-p.data.length);p.data=decoded;p.literal=true;return decoded;}finally{p.decoding=false;}}
}
export function createHuffDecoder(records,rec0){
 if(rec0.length<120||r32(rec0,20)<0x68)throw new HuffCdicError("MOBI header is too short for HUFF/CDIC indices.");
 const index=r32(rec0,112),count=r32(rec0,116);if(index===0xffffffff||count<2||index+count>records.length)throw new HuffCdicError("Invalid HUFF/CDIC record indices.");
 return new HuffCdic(records[index],records.slice(index+1,index+count));
}
export {HuffCdic};
