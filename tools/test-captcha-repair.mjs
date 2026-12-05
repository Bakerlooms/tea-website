import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyTurnstile} from '../src/lib/server/turnstile.ts';
import {readEnquiryToken} from '../src/lib/enquiry-token.mjs';
test('safe verification categories, URL-encoded transport, trim secret, context checks',async()=>{
 const old=globalThis.fetch;const env={TURNSTILE_SECRET_KEY:' test-secret \n'};
 const verify=()=>verifyTurnstile(env,'token','1.2.3.4','example.com','contact');
 try {
  globalThis.fetch=async(url,options)=>{assert.equal(options.headers['Content-Type'],'application/x-www-form-urlencoded');assert.deepEqual(Object.fromEntries(new URLSearchParams(options.body)),{secret:'test-secret',response:'token'});assert.equal(options.redirect,'manual');return Response.json({success:true,hostname:'example.com',action:'contact'});};
  assert.equal((await verify()).detail,'passed');
  for(const [code,ref] of [['invalid-input-secret','TS-02'],['invalid-input-response','TS-03'],['timeout-or-duplicate','TS-04'],['bad-request','TS-05'],['internal-error','TS-06-PROVIDER-200'],['arbitrary-private-value','TS-09']]) {
    globalThis.fetch=async()=>Response.json({success:false,'error-codes':[code]});assert.equal((await verify()).detail,ref);
  }
  globalThis.fetch=async()=>Response.json({success:true,hostname:'wrong',action:'contact'});assert.equal((await verify()).detail,'TS-07');
  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'bulk-order'});assert.equal((await verify()).detail,'TS-08');
  assert.equal((await verifyTurnstile(env,'','','example.com','contact')).detail,'TS-01');
  assert.equal((await verifyTurnstile({TURNSTILE_SECRET_KEY:' '},'token','','example.com','contact')).detail,'TS-02');
 } finally {globalThis.fetch=old;}
});
test('browser waits for token; expired, missing and unconfigured widget paths',async()=>{
 const form={querySelector:s=>s==='.cf-turnstile'?{}:null};let n=0;
 assert.equal(await readEnquiryToken(form,()=>({getResponse:()=>++n===2?'ready':'',isExpired:()=>false}),async()=>{},3),'ready');
 await assert.rejects(readEnquiryToken(form,()=>({getResponse:()=> 'expired',isExpired:()=>true}),async()=>{},2));
 await assert.rejects(readEnquiryToken(form,()=>undefined,async()=>{},2));
 assert.equal(await readEnquiryToken({querySelector:()=>null},()=>undefined,async()=>{},1),'');
});

test('transport failures are distinguishable and always fail closed',async()=>{
 const original=globalThis.fetch; const verify=()=>verifyTurnstile({TURNSTILE_SECRET_KEY:'unit-secret'},'token','','example.com','contact');
 try {
  globalThis.fetch=async()=>Response.json({success:false,'error-codes':['invalid-input-response']},{status:400}); assert.equal((await verify()).detail,'TS-03');
  globalThis.fetch=async()=>new Response('<html>upstream</html>',{status:403}); assert.equal((await verify()).detail,'TS-06-JSON-403');
  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'contact'},{status:503}); assert.equal((await verify()).detail,'TS-06-HTTP-503');
  globalThis.fetch=async()=>Response.json({unexpected:true}); assert.equal((await verify()).detail,'TS-06-SCHEMA-200');
  globalThis.fetch=async()=>{throw new TypeError('private details must not appear');}; assert.equal((await verify()).detail,'TS-06-FETCH-TYPE');
  globalThis.fetch=async()=>{throw new DOMException('private detail','TimeoutError');}; assert.equal((await verify()).detail,'TS-06-TIMEOUT');
  globalThis.fetch=async()=>{throw new Error('private details');}; assert.equal((await verify()).detail,'TS-06-FETCH');
 } finally {globalThis.fetch=original;}
});

test('manual redirect is refused before reading provider body',async()=>{
 const old=globalThis.fetch;
 try {
  for (const status of [301,302,303,307,308]) {
   globalThis.fetch=async()=>({status,ok:false,json:async()=>{throw new Error('redirect body must not be read');}});
   const res=await verifyTurnstile({TURNSTILE_SECRET_KEY:'unit-secret'},'token','','example.com','contact');
   assert.equal(res.ok,false);assert.equal(res.detail,'TS-06-HTTP-'+status);
  }
 } finally { globalThis.fetch=old; }
});
