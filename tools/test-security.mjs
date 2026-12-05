import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyTurnstile} from '../src/lib/server/turnstile.ts';
const env={TURNSTILE_SECRET_KEY:'unit-test-only'};
const verify=(token='sample',host='example.com',action='contact')=>verifyTurnstile(env,token,'',host,action);
test('Turnstile disabled, empty and oversized tokens',async()=>{
  assert.equal((await verifyTurnstile({},'', '', 'example.com','contact')).configured,false);
  assert.equal((await verify('')).ok,false);assert.equal((await verify('a'.repeat(2049))).ok,false);
});
test('Turnstile checks provider response, host and action; failures closed',async()=>{
  const orig=globalThis.fetch;
  try{
    const respond=(obj,status=200)=>{globalThis.fetch=async()=>new Response(JSON.stringify(obj),{status});};
    respond({success:true,hostname:'example.com',action:'contact'});assert.equal((await verify()).ok,true);
    assert.equal((await verify('sample','wrong.example')).ok,false);assert.equal((await verify('sample','example.com','bulk-order')).ok,false);
    respond({success:false,'error-codes':['timeout-or-duplicate']});assert.equal((await verify()).ok,false);
    respond({success:true,hostname:'example.com',action:'contact'},503);assert.equal((await verify()).ok,false);
    globalThis.fetch=async()=>{throw Error('offline');};assert.equal((await verify()).ok,false);
  }finally{globalThis.fetch=orig;}
});
