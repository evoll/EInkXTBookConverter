(function(root){
  function issueKeys(report){
    const missing=new Map();
    for(const record of report.suggestions){
      const key=`${record.source}\u0000${record.target}\u0000${record.category}`;
      if(!missing.has(key))missing.set(key,{key,source:record.source,target:record.target,category:record.category,resolved:record.resolved});
    }
    return {missing:[...missing.values()],manifest:new Set(report.missingManifest)};
  }
  function compare(before,after){
    const old=issueKeys(before),now=issueKeys(after),afterKeys=new Set(now.missing.map(x=>x.key)),beforeKeys=new Set(old.missing.map(x=>x.key));
    const resolved=old.missing.filter(x=>!afterKeys.has(x.key));
    const remaining=now.missing.filter(x=>beforeKeys.has(x.key));
    const newIssues=now.missing.filter(x=>!beforeKeys.has(x.key));
    const resolvedManifest=[...old.manifest].filter(x=>!now.manifest.has(x));
    const remainingManifest=[...now.manifest].filter(x=>old.manifest.has(x));
    const newManifest=[...now.manifest].filter(x=>!old.manifest.has(x));
    return {resolved,remaining,newIssues,resolvedManifest,remainingManifest,newManifest,
      beforeCount:old.missing.length,afterCount:now.missing.length,
      beforeManifest:old.manifest.size,afterManifest:now.manifest.size};
  }
  function format(c,records,applied,lang){
    const ru=lang==='ru';
    const lines=[ru?'СВОДКА ВОССТАНОВЛЕНИЯ':'REPAIR SUMMARY',
      `${ru?'Применено замен':'Replacements applied'}: ${applied}`,
      `${ru?'Проблем ссылок до':'Broken references before'}: ${c.beforeCount}`,
      `${ru?'Проблем ссылок после':'Broken references after'}: ${c.afterCount}`,
      `${ru?'Устранено проблем':'Issues resolved'}: ${c.resolved.length}`,
      `${ru?'Осталось прежних проблем':'Previously reported issues remaining'}: ${c.remaining.length}`,
      `${ru?'Новых проблем':'Newly detected issues'}: ${c.newIssues.length}`,
      `${ru?'Проблем manifest до/после':'Manifest issues before/after'}: ${c.beforeManifest}/${c.afterManifest}`,
      `${ru?'Устранено проблем manifest':'Manifest issues resolved'}: ${c.resolvedManifest.length}`,
      `${ru?'Осталось проблем manifest':'Manifest issues remaining'}: ${c.remainingManifest.length}`,
      `${ru?'Новых проблем manifest':'New manifest issues'}: ${c.newManifest.length}`,''];
    const section=(title,items)=>{lines.push(`--- ${title} ---`);lines.push(...(items.length?items:['—']));lines.push('');};
    section(ru?'Применённые замены':'Applied replacements',records.map(r=>`${r.source}: ${r.target} -> ${r.replacement} [${r.candidate}]`));
    section(ru?'Устранённые ссылки':'Resolved references',c.resolved.map(x=>`${x.source} -> ${x.target} (${x.category})`));
    section(ru?'Оставшиеся ссылки':'Remaining references',c.remaining.map(x=>`${x.source} -> ${x.target} (${x.category})`));
    section(ru?'Новые проблемы':'New issues',c.newIssues.map(x=>`${x.source} -> ${x.target} (${x.category})`));
    section(ru?'Устранённые записи manifest':'Resolved manifest entries',c.resolvedManifest);
    section(ru?'Оставшиеся записи manifest':'Remaining manifest entries',c.remainingManifest);
    section(ru?'Новые записи manifest':'New manifest entries',c.newManifest);
    lines.push(ru?'Сравнение основано на повторном аудите созданной копии. Оно показывает изменения относительно исходного отчёта, но не гарантирует корректность отображения книги во всех читалках.':'Comparison is based on a fresh audit of the rebuilt copy. It reports differences from the initial audit but does not guarantee rendering in every reader.');
    return lines.join('\n');
  }
  const api={compare,format};
  root.EinkxtRepairReport=api;
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
