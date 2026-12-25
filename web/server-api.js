// The key lives only in this page's memory and is sent only to its own API.
export function createServerApi({origin, fetchImpl=globalThis.fetch}) {
  const base=new URL(origin);
  let key='';
  const secure=base.protocol==='https:' ||
    (base.protocol==='http:' && ['localhost','127.0.0.1','[::1]'].includes(base.hostname));
  return {
    canUseKey:secure,
    setKey(value) {
      if(!secure) throw new Error('HTTPS is required for API keys.');
      const next=String(value).trim();
      if(!next || /[\u0000-\u0020\u007f]/.test(next)) throw new Error('Invalid API key.');
      key=next;
    },
    clearKey(){key='';},
    request(path, options={}) {
      if(!/^\/api\/[a-z][a-z0-9-]*$/.test(path)) throw new Error('Invalid API path.');
      const url=new URL(path,base);
      if(url.origin!==base.origin) throw new Error('Invalid API origin.');
      const headers=new Headers(options.headers);
      headers.delete('X-API-Key');
      if(key) headers.set('X-API-Key',key);
      return fetchImpl(url.href,{...options,headers,credentials:'same-origin',redirect:'error'});
    }
  };
}

// Never retry a conversion automatically. A repeated POST may duplicate work.
export async function serverFailure(response, language='en') {
  const ru=language==='ru';
  if(response.status===401)
    return ru?'Ключ API отклонён. Подключитесь снова.':'API key rejected. Connect again.';
  if(response.status===413)
    return ru?'Файл превышает лимит сервера.':'The file exceeds the server upload limit.';
  const retry=response.headers.get('Retry-After');
  if(response.status===503 && retry && /^[0-9]{1,6}$/.test(retry)){
    const seconds=Number(retry);
    return ru?'Сервер занят. Повторите попытку через '+seconds+' с.':'Server busy. Try again in '+seconds+' s.';
  }
  const payload=await response.json().catch(()=>({}));
  return typeof payload.detail==='string' && payload.detail ? payload.detail :
    (ru?'Ошибка сервера (HTTP '+response.status+').':'Server error (HTTP '+response.status+').');
}
