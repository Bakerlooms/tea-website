import test from 'node:test';
import assert from 'node:assert/strict';
import {flatJson,flatForm,formMediaType,enquiryEnvelope} from '../src/lib/server/enquiry-input.mjs';
test('ordinary Indian names, punctuation and multiline text remain data',()=>{
 const v=flatJson(JSON.stringify({name:"അരുൺ O'Neil",message:'Tea & <sample>\nNext line',ts:123,phone:'+91 1234567890'}),'contact');
 assert.equal(v.name,"അരുൺ O'Neil");assert.equal(v.message,'Tea & <sample>\nNext line');assert.equal(v.ts,'123');assert.equal(Object.getPrototypeOf(v),null);
});
test('reject ambiguous, malformed or nested JSON and unknown fields',()=>{
 for(const s of ['{"name":"a","name":"b"}','{"name":"a","\\u006eame":"b"}','{"__proto__":"x"}','{"message":{}}','{"name":[]}','{"name":null}','{"name":true}','{"name":"x",}','{"name":"x"} trailing','["x"]','{"name":"\\ud800"}'])assert.throws(()=>flatJson(s,'contact'));
});
test('reject header controls, oversized values and duplicate form fields',()=>{
 for(const v of ['a\r\nb','a\0b','a'.repeat(4097)])assert.throws(()=>flatForm([['email',v]],'contact'));
 assert.throws(()=>flatForm([['name','a'],['name','b']],'contact'));
 assert.throws(()=>flatForm([['message',new Blob(['x'])]],'contact'));
 assert.equal(flatForm([['company','Example & Co'],['quantity','12.5'],['samePhone','yes']],'bulk').quantity,'12.5');
});
test('request metadata and exact media type',()=>{
 const req=(headers)=>new Request('https://example.invalid/api/contact',{method:'POST',headers});
 assert.equal(enquiryEnvelope(req({})),0);assert.equal(enquiryEnvelope(req({'sec-fetch-site':'cross-site'})),403);assert.equal(enquiryEnvelope(req({'content-encoding':'gzip'})),415);assert.equal(enquiryEnvelope(req({'content-length':'20481'})),413);
 assert.equal(formMediaType('Application/JSON; charset=UTF-8'),'application/json');assert.notEqual(formMediaType('text/application/json'),'application/json');
});
