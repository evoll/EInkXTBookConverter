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
