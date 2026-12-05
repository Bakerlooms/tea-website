import test from 'node:test';
import assert from 'node:assert/strict';
import {validMeasurementId,readConsent,writeConsent,pageKey,sourceCategory} from '../src/lib/analytics-core.mjs';
test('consent defaults to unset, validates choices and handles unavailable storage',()=>{
 const m=new Map(), s={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)};
 assert.equal(readConsent(s),'unset');assert.equal(writeConsent(s,'maybe'),false);assert.equal(writeConsent(s,'allow'),true);assert.equal(readConsent(s),'allow');assert.equal(writeConsent(s,'deny'),true);assert.equal(readConsent(s),'deny');assert.equal(readConsent({getItem(){throw Error()}}),'unset');assert.equal(writeConsent({},'allow'),false);
});
test('only valid IDs and known route shapes accepted',()=>{
 assert.equal(validMeasurementId('G-ABC1234567'),true);assert.equal(validMeasurementId('https://evil.test'),false);assert.equal(pageKey('/articles/tea-history/'),'/articles/tea-history/');assert.equal(pageKey('/api/health'),null);assert.equal(pageKey('/?email=someone@example.com'),null);
});
test('referrers map to fixed categories, never raw URLs or arbitrary campaign values',()=>{
 assert.equal(sourceCategory('https://chatgpt.com/?token=secret','bakerlooms.com'),'chatgpt');assert.equal(sourceCategory('https://www.google.co.in/search?q=private','bakerlooms.com'),'google');assert.equal(sourceCategory('https://chatgpt.com.evil.test/','bakerlooms.com'),'other_referral');assert.equal(sourceCategory('','bakerlooms.com'),'direct_or_unknown');assert.equal(sourceCategory('','bakerlooms.com','?utm_medium=qr'),'qr');assert.equal(sourceCategory('','bakerlooms.com','?utm_medium=private-email'),'direct_or_unknown');
});
