// Private scheduled Worker. No public read or write endpoint. All expiry queries bounded.
import {purgeVisitors} from '../../src/lib/server/visitor-intelligence-store.mjs';
import {purgeSecurityEvents} from '../../src/lib/server/security-persistence.mjs';
export async function runExpiry(db,now=Date.now()){
 // Process up to 10,000 visitor and security rows per tick. Fail the heartbeat if backlog remains.
 for(const purge of [purgeVisitors,purgeSecurityEvents]){
  let complete=false;for(let i=0;i<10;i++){if(await purge(db,now,1000)<1000){complete=true;break;}}
  if(!complete)throw new Error('Expiry backlog requires another scheduled tick');
 }
 const raw=await db.prepare("UPDATE security_events SET raw_ip=NULL WHERE event_id IN (SELECT event_id FROM security_events WHERE raw_ip IS NOT NULL AND created_at<=? LIMIT 1000)").bind(new Date(now-30*86400000).toISOString()).run();
 if(raw?.success!==true)throw new Error('IP redaction failed');
 if(raw.meta?.changes>=1000)throw new Error('IP redaction backlog');
 const r=await db.prepare("INSERT INTO intelligence_maintenance(job,last_success) VALUES('expiry',?) ON CONFLICT(job) DO UPDATE SET last_success=excluded.last_success").bind(new Date(now).toISOString()).run();if(r?.success!==true)throw new Error('Expiry heartbeat failed');
}
export default {fetch(){return new Response('Not found',{status:404});},async scheduled(_event,env){await runExpiry(env.DB);}};
