import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyTurnstile} from '../src/lib/server/turnstile.ts';
import {readEnquiryToken} from '../src/lib/enquiry-token.mjs';
test('safe verification categories, JSON transport, trim secret, context checks',async()=>{
 const old=globalThis.fetch;const env={TURNSTILE_SECRET_KEY:' test-secret \n'};
 const verify=()=>verifyTurnstile(env,'token','1.2.3.4','example.com','contact');
 try {
  globalThis.fetch=async(url,options)=>{assert.equal(options.headers['Content-Type'],'application/json');assert.deepEqual(JSON.parse(options.body),{secret:'test-secret',response:'token',remoteip:'1.2.3.4'});return Response.json({success:true,hostname:'example.com',action:'contact'});};
  assert.equal((await verify()).detail,'passed');
  for(const [code,ref] of [['invalid-input-secret','TS-02'],['invalid-input-response','TS-03'],['timeout-or-duplicate','TS-04'],['bad-request','TS-05'],['internal-error','TS-06'],['arbitrary-private-value','TS-09']]) {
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
