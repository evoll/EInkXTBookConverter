import test from 'node:test';
import assert from 'node:assert/strict';
import {createServerApi} from '../web/server-api.js';

test('key is scoped to same-origin API requests and cleared on disconnect',async()=>{
  const calls=[];
  const api=createServerApi({origin:'https://books.example',fetchImpl:(url,options)=>{
    calls.push({url,options});return Promise.resolve({ok:true});
  }});
  api.setKey(' secret ');
  await api.request('/api/health',{headers:{'X-API-Key':'untrusted'}});
  assert.equal(calls[0].url,'https://books.example/api/health');
  assert.equal(calls[0].options.headers.get('X-API-Key'),'secret');
  assert.equal(calls[0].options.redirect,'error');
  assert.equal(calls[0].options.credentials,'same-origin');
  for(const path of ['https://evil.example/api/health','//evil.example','/api/../secret','/api/health?key=x','/api/%2fhealth'])
    assert.throws(()=>api.request(path),/Invalid API path/);
  api.clearKey();
  await api.request('/api/convert',{headers:{'X-API-Key':'untrusted'}});
  assert.equal(calls[1].options.headers.has('X-API-Key'),false);
});

test('keys require HTTPS or loopback HTTP and reject control characters',()=>{
  for(const origin of ['http://localhost:8000','http://127.0.0.1:8000','http://[::1]:8000','https://books.example'])
    assert.equal(createServerApi({origin}).canUseKey,true);
  const insecure=createServerApi({origin:'http://books.example'});
  assert.equal(insecure.canUseKey,false);
  assert.throws(()=>insecure.setKey('secret'),/HTTPS/);
  const secure=createServerApi({origin:'https://books.example'});
  for(const key of ['', 'a b', 'a\nb'])assert.throws(()=>secure.setKey(key),/Invalid/);
});

test('server failures give actionable localized messages without retrying',async()=>{
  const {serverFailure}=await import('../web/server-api.js');
  assert.match(await serverFailure(new Response('{}',{status:503,headers:{'Retry-After':'5'}}),'ru'),/через 5 с/);
  assert.match(await serverFailure(new Response('{}',{status:401})),/Connect again/);
  assert.match(await serverFailure(new Response('{}',{status:413})),/upload limit/);
  assert.equal(await serverFailure(new Response('{"detail":"Unavailable backend"}',{status:503})),'Unavailable backend');
  assert.match(await serverFailure(new Response('not json',{status:503,headers:{'Retry-After':'invalid'}})),/HTTP 503/);
});
