import test from 'node:test';
import assert from 'node:assert/strict';
import {publicPage,validClarityId,linkCategory,dominantSection,boundedDelta,depthPercent,safeSource,attachEngagement} from '../src/lib/analytics-events.mjs';
test('allowlisted campaign URLs only; sensitive pages and raw query blocked',()=>{
 assert.equal(publicPage('/','?utm_medium=qr'),'/');assert.equal(publicPage('/','?utm_medium=qr&email=x'),null);assert.equal(publicPage('/','?utm_medium=qr&utm_medium=qr'),null);assert.equal(publicPage('/contact/'),null);assert.equal(publicPage('/bulk-order/'),null);assert.equal(publicPage('/cart/'),null);assert.equal(publicPage('/articles/tea/','','#a'),null);assert.equal(publicPage('/articles/tea/'),'/articles/tea/');assert.equal(safeSource('','bakerlooms.com','?utm_medium=qr'),'qr');assert.equal(validClarityId('abc12345'),true);assert.equal(validClarityId('https://evil.test'),false);
});
test('click classification never emits links, credentials or visitor values',()=>{
 const o='https://bakerlooms.com';assert.equal(linkCategory('/bulk-order/?name=private',o),'bulk_order');assert.equal(linkCategory('https://other.test/a?email=secret',o),'external');assert.equal(linkCategory('mailto:foo@example.test',o),null);assert.equal(linkCategory('javascript:alert(1)',o),null);assert.equal(linkCategory('https://user:secret@other.test/',o),null);assert.equal(linkCategory('/api/health',o),null);
});
test('foreground time and visibility calculations are bounded',()=>{
 assert.equal(boundedDelta(1000,0,true),1000);assert.equal(boundedDelta(30000,0,true),2000);assert.equal(boundedDelta(1000,0,false),0);assert.equal(boundedDelta(0,1000,true),0);assert.equal(dominantSection([{id:'a',top:-200,bottom:250},{id:'b',top:250,bottom:900}],600),'b');assert.equal(dominantSection([{id:'a',top:700,bottom:900}],600),null);assert.equal(depthPercent(400,600,2000),50);
});
test('engagement sends only bounded categories and stops after withdrawal',()=>{
 let t=0, cb, active=true, focused=true;const events=[];const handlers={};
 const doc={querySelectorAll:()=>[{getBoundingClientRect:()=>({top:0,bottom:600})}],visibilityState:'visible',hasFocus:()=>focused,documentElement:{scrollHeight:1200},addEventListener:(k,f)=>handlers[k]=f,removeEventListener:()=>{}};
 const win={performance:{now:()=>t},innerHeight:600,scrollY:0,location:{origin:'https://bakerlooms.com'},setInterval:f=>{cb=f;return 1},clearInterval:()=>{},addEventListener:(k,f)=>handlers[k]=f,removeEventListener:()=>{}};
 const stop=attachEngagement({win,doc,page:'/articles/tea/',emit:(e,p)=>events.push([e,p]),allowed:()=>active});
 for(let i=0;i<30;i++){t+=1000;cb();}assert.equal(events.filter(x=>x[0]==='bl_article_read').length,1);assert.equal(events.filter(x=>x[0]==='bl_page_engagement').reduce((n,x)=>n+x[1].bl_duration_ms,0),30000);assert.equal(events.filter(x=>x[0]==='bl_section_engagement').reduce((n,x)=>n+x[1].bl_duration_ms,0),30000);
 focused=false;t+=1000;cb();const n=events.length;active=false;focused=true;t+=1000;cb();handlers.click({isTrusted:true,target:{closest:()=>({getAttribute:()=>'/tea/'})}});assert.equal(events.length,n);stop();
});
