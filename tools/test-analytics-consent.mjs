import test from 'node:test';
import assert from 'node:assert/strict';
import {mountAnalytics} from '../src/lib/analytics-browser.mjs';
import {tagSafeReferrer} from '../src/lib/analytics-events.mjs';
import {CONSENT_KEY} from '../src/lib/analytics-core.mjs';
const origin='https://bakerlooms.com';
function fixture({path='/',search='',hash='',ref='',stored=null,failWrite=false,failRemove=false,ga='G-TEST12345',cl='test12345'}={}){
 const scripts=[],handlers={},elements={},alerts=[];let reloads=0,v=stored;
 const root={dataset:{measurement:ga,clarity:cl}};
 for(const id of ['choice','settings','allow','deny'])elements['bl-analytics-'+id]={hidden:true,addEventListener:(k,f)=>handlers[id+':'+k]=f};
 const doc={referrer:ref,visibilityState:'visible',hasFocus:()=>true,documentElement:{scrollHeight:1200},querySelectorAll:()=>[],getElementById:k=>elements[k],createElement:()=>({}),head:{append:s=>scripts.push(s)},addEventListener:(k,f)=>{(handlers['doc:'+k]??=[]).push(f)},removeEventListener:()=>{}};
 const loc={origin,hostname:'bakerlooms.com',pathname:path,search,hash,reload:()=>reloads++};
 const win={location:loc,performance:{now:()=>0},innerHeight:600,scrollY:0,setInterval:()=>1,clearInterval:()=>{},addEventListener:(k,f)=>{(handlers['win:'+k]??=[]).push(f)},removeEventListener:()=>{},alert:s=>alerts.push(s)};
 const storage={getItem:k=>{assert.equal(k,CONSENT_KEY);return v},setItem:(k,x)=>{if(failWrite)throw Error('fixture');v=x},removeItem:()=>{if(failRemove)throw Error('fixture');v=null}};
 Object.assign(globalThis,{window:win,document:doc,location:loc,localStorage:storage});
 mountAnalytics(root);
 return {root,win,scripts,alerts,click:id=>handlers[id+':click'](),emit:(k,e={})=>(handlers[k]||[]).forEach(f=>f(e)),get reloads(){return reloads},get stored(){return v},change:x=>v=x};
}
test('no provider loading before consent, reject stays off',()=>{
 const f=fixture();assert.equal(f.scripts.length,0);f.click('deny');assert.equal(f.stored,'deny');assert.equal(f.scripts.length,0);assert.equal(f.reloads,0);
});
test('allow loads exactly one tag per provider, ad permissions remain denied',()=>{
 const f=fixture();f.click('allow');f.click('allow');assert.equal(f.scripts.length,2);assert.equal(f.stored,'allow');assert.match(f.scripts[0].src,/googletagmanager/);assert.match(f.scripts[1].src,/clarity\.ms/);
 const calls=f.win.dataLayer.map(x=>Array.from(x));assert.equal(calls[0][2].ad_storage,'denied');assert.equal(calls.find(x=>x[0]==='config')[2].send_page_view,false);assert.equal(f.win.clarity.q[0][1].ad_Storage,'denied');assert.equal(f.win.clarity.q[0][1].analytics_Storage,'granted');
 f.click('deny');assert.equal(f.stored,'deny');assert.equal(f.reloads,1);assert.equal(f.win['ga-disable-G-TEST12345'],true);assert.equal(f.win.clarity.q.at(-1)[1].analytics_Storage,'denied');
});
test('sensitive routes and unsafe URLs never start either provider',()=>{
 for(const opts of [{path:'/contact/'},{path:'/cart/'},{path:'/bulk-order/'},{path:'/api/health'},{search:'?email=private'},{hash:'#private'},{ref:origin+'/contact/?email=private'},{ref:'https://other.test/private'}]){
  const f=fixture({...opts,stored:'allow'});assert.equal(f.scripts.length,0,JSON.stringify(opts));
 }
 assert.equal(fixture({stored:'allow',search:'?utm_medium=qr'}).scripts.length,1);
 assert.equal(fixture({stored:'allow',ref:'https://www.google.com/'}).scripts.length,2);
});
test('referrer guard permits public route or origin only',()=>{
 for(const ref of ['',origin+'/',origin+'/articles/tea/','https://chatgpt.com/'])assert.equal(tagSafeReferrer(ref,origin),true);
 for(const ref of [origin+'/cart/',origin+'/?private=x','https://other.test/path','https://other.test/?x=1','https://name:password@other.test/','bad'])assert.equal(tagSafeReferrer(ref,origin),false);
});
test('storage changes and restored pages recheck consent',()=>{
 for(const event of ['win:storage','win:pageshow','win:focus','doc:visibilitychange']){
  const f=fixture({stored:'allow'});assert.equal(f.scripts.length,2);f.change('deny');f.emit(event,{key:CONSENT_KEY});assert.equal(f.reloads,1,event);assert.equal(f.win['ga-disable-G-TEST12345'],true);
 }
});
test('failed deny write clears old permission when possible; otherwise warns',()=>{
 let f=fixture({stored:'allow',failWrite:true});f.click('deny');assert.equal(f.stored,null);assert.equal(f.reloads,1);assert.equal(f.alerts.length,0);
 f=fixture({stored:'allow',failWrite:true,failRemove:true});f.click('deny');assert.equal(f.reloads,0);assert.equal(f.alerts.length,1);assert.equal(f.win['ga-disable-G-TEST12345'],true);assert.equal(f.win.clarity.q.at(-1)[1].analytics_Storage,'denied');
});
