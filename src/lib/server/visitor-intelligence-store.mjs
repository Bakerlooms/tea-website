import {normalizeBatch} from '../visitor-intelligence-core.mjs';
const clean=(v,n)=>typeof v==='string'?v.replace(/[\u0000-\u001f\u007f]/g,'').trim().slice(0,n):'';
export function edgeSnapshot(request){
 const c=request.cf||{};const numeric=(v,max)=>Number.isFinite(v)&&v>=0&&v<=max?Math.round(v):null;
 return {city:clean(c.city,80),region:clean(c.region,80),country:/^[A-Z]{2}$/.test(c.country||'')?c.country:'',continent:/^[A-Z]{2}$/.test(c.continent||'')?c.continent:'',postal:clean(c.postalCode,16),timezone:clean(c.timezone,64),asn:Number.isSafeInteger(c.asn)&&c.asn>0&&c.asn<=4294967295?c.asn:null,network:clean(c.asOrganization,120),protocol:clean(c.httpProtocol,20),tls:clean(c.tlsVersion,20),colo:clean(c.colo,8),tcpRtt:numeric(c.clientTcpRtt,60000),quicRtt:numeric(c.clientQuicRtt,60000)};
}
export const INSERT=`INSERT OR IGNORE INTO visitor_intelligence_batches(id,session_id,created_at,expires_at,page,device_json,edge_json,events_json)
 SELECT ?,?,?,?,?,?,?,? WHERE (SELECT COUNT(*) FROM visitor_intelligence_batches WHERE created_at>=?)<2500
 AND (SELECT COUNT(*) FROM visitor_intelligence_batches WHERE created_at>=?)<200
 AND (SELECT COUNT(*) FROM visitor_intelligence_batches WHERE session_id=? AND created_at>=?)<120`;
export async function recordVisitorBatch(db,request,body,allowedPages,now=Date.now()){
 const b=normalizeBatch(body,allowedPages);if(!b)return 'invalid';
 const t=new Date(now).toISOString(),expiry=new Date(now+30*86400000).toISOString(),day=t.slice(0,10)+'T00:00:00.000Z',hour=new Date(now-3600000).toISOString();
 const edge=edgeSnapshot(request);
 const r=await db.prepare(INSERT).bind(b.id,b.session,t,expiry,b.page,JSON.stringify(b.device),JSON.stringify(edge),JSON.stringify(b.events),day,hour,b.session,day).run();
 if(r?.success!==true||![0,1].includes(r.meta?.changes))throw new Error('Intelligence write not confirmed');return r.meta.changes===1?'stored':'limited_or_duplicate';
}
export const PURGE_VISITOR=`DELETE FROM visitor_intelligence_batches WHERE id IN (SELECT id FROM visitor_intelligence_batches WHERE expires_at<=? ORDER BY expires_at LIMIT ?)`;
export async function purgeVisitors(db,now=Date.now(),limit=1000){const r=await db.prepare(PURGE_VISITOR).bind(new Date(now).toISOString(),limit).run();if(r?.success!==true||!Number.isInteger(r.meta?.changes))throw new Error('Visitor purge failed');return r.meta.changes;}
