import {UUID,deviceSnapshot,normalizeEvent} from './visitor-intelligence-core.mjs';
const KEY='bl_optional_session_v1';
// Session ID is random and scoped to this tab, rotates after inactivity. No durable visitor ID.
export function sessionId(storage,random,now){
 try{const old=JSON.parse(storage.getItem(KEY)||'null');if(old&&UUID.test(old.id)&&Number.isFinite(old.last)&&now>=old.last&&now-old.last<1800000){storage.setItem(KEY,JSON.stringify({id:old.id,last:now}));return old.id;}
 const id=random();if(!UUID.test(id))return null;storage.setItem(KEY,JSON.stringify({id,last:now}));return id;}catch{return null;}
}
export function startVisitorIntelligence({win=window,doc=document,page,allowed}){
 let queue=[],stopped=false,requests=0,lastSend=0,session=null;
 const random=()=>win.crypto.randomUUID();
 const permitted=()=>!stopped&&allowed();
 function emit(name,params={}){
  if(!permitted())return;
  if(!normalizeEvent({name,params}))return;
  if(queue.length>=48)return;queue.push({name,params});
 }
 function flush(force=false){
  if(!permitted()){queue=[];return;}
  if(!queue.length||requests>=40)return;
  const now=Date.now();if(!force&&now-lastSend<12000)return;
  try{session=sessionId(win.sessionStorage,random,now);if(!session)return;
   const data=JSON.stringify({id:random(),session,page,consent:true,device:deviceSnapshot(win.navigator,win),events:queue.splice(0,16)});
   requests++;lastSend=now;
   // Same-origin JSON only. No raw referrer, UA, query string or cookies needed.
   win.fetch('/api/visitor-intelligence',{method:'POST',headers:{'Content-Type':'application/json'},body:data,keepalive:true,credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'}).catch(()=>{});
  }catch{queue=[];}
 }
 const timer=win.setInterval(()=>flush(),15000);
 const hide=()=>flush(true),conn=win.navigator?.connection;
 const network=()=>emit('bl_network_change',{bl_connection:deviceSnapshot(win.navigator,win).connection});
 win.addEventListener('pagehide',hide);conn?.addEventListener?.('change',network);
 const nav=win.performance?.getEntriesByType?.('navigation')?.[0];
 if(nav&&Number.isFinite(nav.responseStart))emit('bl_performance',{bl_metric:'ttfb',bl_value:Math.round(nav.responseStart)});
 const load=()=>{const n=win.performance?.getEntriesByType?.('navigation')?.[0];if(n?.loadEventEnd>0)emit('bl_performance',{bl_metric:'navigation_load',bl_value:Math.round(n.loadEventEnd)});};
 win.addEventListener('load',load);load();
 const observers=[];let lcp=0,shift=0,latency=0,fcpSent=false;
 function observe(type,handler){try{if(!win.PerformanceObserver)return;const o=new win.PerformanceObserver(list=>{if(permitted())handler(list.getEntries());});o.observe({type,buffered:true});observers.push(o);}catch{}}
 observe('paint',entries=>{for(const e of entries)if(e.name==='first-contentful-paint'&&!fcpSent){emit('bl_performance',{bl_metric:'fcp',bl_value:Math.round(e.startTime)});fcpSent=true;}});
 observe('largest-contentful-paint',entries=>{for(const e of entries)lcp=Math.max(lcp,e.startTime||0);});
 observe('layout-shift',entries=>{for(const e of entries)if(!e.hadRecentInput)shift+=e.value||0;});
 observe('event',entries=>{for(const e of entries)if(e.interactionId)latency=Math.max(latency,e.duration||0);});
 let performanceSent=false;
 const finalPerformance=()=>{if(performanceSent){flush(true);return;}performanceSent=true;if(lcp>0)emit('bl_performance',{bl_metric:'lcp_sample',bl_value:Math.round(lcp)});if(shift>0)emit('bl_performance',{bl_metric:'layout_shift_sample',bl_value:Math.round(shift*1000)});if(latency>0)emit('bl_performance',{bl_metric:'interaction_latency_sample',bl_value:Math.round(latency)});flush(true);};
 const visibility=()=>{if(doc.visibilityState==='hidden')finalPerformance();};
 doc.addEventListener('visibilitychange',visibility);
 const animation=e=>{if(e.detail&&typeof e.detail.stage==='string')emit('bl_animation',{bl_stage:e.detail.stage});};
 win.addEventListener('bakerlooms:animation',animation);
 return {emit,flush,stop(){stopped=true;queue=[];win.clearInterval(timer);win.removeEventListener('pagehide',hide);win.removeEventListener('load',load);doc.removeEventListener('visibilitychange',visibility);win.removeEventListener('bakerlooms:animation',animation);conn?.removeEventListener?.('change',network);observers.forEach(o=>o.disconnect());try{win.sessionStorage.removeItem(KEY);}catch{}}};
}
