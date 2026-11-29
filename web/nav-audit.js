/* Read-only EPUB navigation audit (EPUB 3 nav.xhtml and EPUB 2 NCX). */
(function(root){
  function localName(node){return String(node.localName||node.nodeName||'').split(':').pop().toLowerCase();}
  function elements(doc,name){return [...doc.getElementsByTagName('*')].filter(e=>name==='*'||localName(e)===name);}
  function attr(node,name){return node?.getAttribute(name)||'';}
  function safeDecode(value){try{return decodeURIComponent(value);}catch{return value;}}
  function resolve(base,href){
    const raw=String(href||'').trim();
    if(!raw||/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(raw))return null;
    const hash=raw.indexOf('#'), query=raw.indexOf('?');
    const end=[hash,query].filter(x=>x>=0).reduce((a,b)=>Math.min(a,b),raw.length);
    const path=safeDecode(raw.slice(0,end));
    const fragment=hash>=0?safeDecode(raw.slice(hash+1,(query>=0&&query>hash)?query:raw.length)):'';
    if(!path)return {path:base,fragment};
    let parts=(path.startsWith('/')?path.slice(1):(base.includes('/')?base.slice(0,base.lastIndexOf('/')+1):'')+path).split('/'),out=[];
    for(const p of parts){if(!p||p==='.')continue;if(p==='..'){if(!out.length)return null;out.pop();}else out.push(p);}
    return {path:out.join('/'),fragment};
  }
  async function parseIds(xml,DOMParserCtor){
    const doc=new DOMParserCtor().parseFromString(xml,'application/xhtml+xml');
    if(doc.getElementsByTagName('parsererror').length)throw new Error('Invalid XHTML/XML while checking navigation');
    return new Set(elements(doc,'*').flatMap(e=>[attr(e,'id'),attr(e,'name')]).filter(Boolean));
  }
  async function audit({opf,opfPath,paths,readText,DOMParserCtor=root.DOMParser}){
    const issues=[],manifest=new Map(),spine=new Set();
    const opfDoc=new DOMParserCtor().parseFromString(opf,'application/xml');
    if(opfDoc.getElementsByTagName('parsererror').length)throw new Error('Invalid OPF while checking navigation');
    const dir=opfPath.includes('/')?opfPath.slice(0,opfPath.lastIndexOf('/')+1):'';
    const resolveOpf=(href)=>resolve(dir,href)?.path||'';
    for(const item of elements(opfDoc,'item'))manifest.set(attr(item,'id'),{path:resolveOpf(attr(item,'href')),media:attr(item,'media-type'),properties:attr(item,'properties').split(/\s+/)});
    for(const ref of elements(opfDoc,'itemref')){const item=manifest.get(attr(ref,'idref'));if(item?.path)spine.add(item.path);}
    const add=async(source,href,kind)=>{
      const target=resolve(source,href);if(!target)return;
      if(!paths.has(target.path)){issues.push({kind,source,href,message:`Target file missing: ${target.path}`});return;}
      if(target.fragment){
        try{const ids=await parseIds(await readText(target.path),DOMParserCtor);if(!ids.has(target.fragment))issues.push({kind,source,href,message:`Fragment not found: ${target.path}#${target.fragment}`});}
        catch(e){issues.push({kind,source,href,message:`Could not validate fragment in ${target.path}: ${e.message}`});}
      }
      if(target.path&&!spine.has(target.path)&&/\.xhtml?$/i.test(target.path))issues.push({kind:'navigation-outside-spine',source,href,message:`Navigation target is not in spine: ${target.path}`});
    };
    const navItems=[...manifest.entries()].filter(([,v])=>v.properties.includes('nav'));
    if(navItems.length>1)issues.push({kind:'multiple-epub3-nav',source:opfPath,href:'',message:`Multiple EPUB 3 nav items: ${navItems.length}`});
    for(const [id,item] of navItems){
      if(!paths.has(item.path)){issues.push({kind:'missing-epub3-nav',source:opfPath,href:item.path,message:`EPUB 3 nav document missing (manifest id ${id})`});continue;}
      const doc=new DOMParserCtor().parseFromString(await readText(item.path),'application/xhtml+xml');
      if(doc.getElementsByTagName('parsererror').length){issues.push({kind:'invalid-epub3-nav',source:item.path,href:'',message:'Invalid nav XHTML'});continue;}
      for(const nav of elements(doc,'nav')){
        const type=(attr(nav,'type')||attr(nav,'epub:type')).toLowerCase();
        if(type&&!type.split(/\s+/).includes('toc'))continue;
        for(const a of elements(nav,'a')){const href=attr(a,'href');if(href)await add(item.path,href,'epub3-nav');}
      }
    }
    const spineEl=elements(opfDoc,'spine')[0],tocId=attr(spineEl,'toc');
    const ncxEntry=tocId?manifest.get(tocId):[...manifest.values()].find(v=>v.media==='application/x-dtbncx+xml');
    if(ncxEntry){
      if(!paths.has(ncxEntry.path))issues.push({kind:'missing-ncx',source:opfPath,href:ncxEntry.path,message:'EPUB 2 NCX document missing'});
      else {
        const ncx=new DOMParserCtor().parseFromString(await readText(ncxEntry.path),'application/xml');
        if(ncx.getElementsByTagName('parsererror').length)issues.push({kind:'invalid-ncx',source:ncxEntry.path,href:'',message:'Invalid NCX XML'});
        else for(const content of elements(ncx,'content')){const src=attr(content,'src');if(src)await add(ncxEntry.path,src,'epub2-ncx');}
      }
    }
    return issues;
  }
  root.EinkxtNavigationAudit={audit};
})(window);
