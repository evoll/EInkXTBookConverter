import test from 'node:test';
import assert from 'node:assert/strict';
import {palmDoc,textRecordPayload} from '../web/kf8-browser.js';

test('PalmDOC preserves ASCII and decodes overlapping references',()=>{
  const input=Uint8Array.from([...new TextEncoder().encode('@AZz~abc'),0x80,0x18]);
  assert.equal(new TextDecoder().decode(palmDoc(input,100)),'@AZz~abcabc');
  assert.throws(()=>palmDoc(input,9),/expansion/);
});
test('MOBI text record trailers are removed before decoding',()=>{
  const header=new Uint8Array(0xF4),view=new DataView(header.buffer);
  view.setUint32(20,0xE4);view.setUint16(0xF2,3);
  assert.deepEqual([...textRecordPayload(Uint8Array.from([65,0,120,0x82]),header)],[65]);
  assert.throws(()=>textRecordPayload(Uint8Array.from([65]),header),/trailing/);
});
