// Prepared D1 persistence/expiry primitives. Not imported by production middleware.
// Requires independently approved retention policy, migration, verified edge provenance,
// private key and scheduled purge before activation. No logging of request data.
import {eventRecord} from './security-intelligence.mjs';
export const INSERT = `INSERT INTO security_events(event_id,created_at,expires_at,route,kind,http_status,network_key,raw_ip,city,region,country,asn,network,ray)
SELECT ?,?,?,?,?,?,?,?,?,?,?,?,?,? WHERE
(SELECT COUNT(*) FROM security_events WHERE created_at>=?)<500 AND
(SELECT COUNT(*) FROM security_events WHERE network_key=? AND route=? AND created_at>=?)<5`;
export const PURGE = `DELETE FROM security_events WHERE event_id IN
(SELECT event_id FROM security_events WHERE expires_at<=? ORDER BY expires_at LIMIT ?)`;
export async function persistSecurityEvent(db,request,status,config,salt,now=Date.now()){
 if(config?.enabled!==true)return 'disabled';
 if(!Number.isSafeInteger(now)||now<0)throw new Error('Invalid time');
 const r=await eventRecord(request,status,config,salt,now);
 if(!r)return 'not_selected';
 const hour=new Date(now-3600000).toISOString();
 const result=await db.prepare(INSERT).bind(crypto.randomUUID(),r.createdAt,r.expiresAt,r.route,r.kind,r.status,r.networkKey,r.ip,r.city,r.region,r.country,r.asn,r.network,r.ray,hour,r.networkKey,r.route,hour).run();
 if(result?.success!==true||!Number.isInteger(result.meta?.changes)||![0,1].includes(result.meta.changes))throw new Error('Security write not confirmed');
 return result.meta.changes===1?'stored':'limited';
}
export async function purgeSecurityEvents(db,now=Date.now(),limit=500){
 if(!Number.isSafeInteger(now)||now<0||!Number.isInteger(limit)||limit<1||limit>1000)throw new Error('Invalid expiry parameters');
 const r=await db.prepare(PURGE).bind(new Date(now).toISOString(),limit).run();
 if(r?.success!==true||!Number.isInteger(r.meta?.changes)||r.meta.changes<0||r.meta.changes>limit)throw new Error('Expiry deletion not confirmed');
 return r.meta.changes;
}
