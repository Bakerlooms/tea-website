// Dormant preparation only: no middleware, scheduled task or live collection is installed.
// Call only after privacy/retention review and production metadata acceptance.
const routes=new Set(['/api/contact','/api/bulk-order','/api/shop/quote','/api/shop/checkout']);
const statuses=new Set([401,403,413,429]);
const clean=(v,max)=>typeof v==='string'?v.replace(/[\u0000-\u001f\u007f]/g,'').trim().slice(0,max):'';
export function classify(path,status,method){
  if(method!=='POST'||typeof path!=='string'||!statuses.has(status))return null;
  const route=path.replace(/\/$/,'');
  if(!routes.has(route))return null;
  return {route,kind:({401:'unauthorized',403:'rejected',413:'oversized',429:'rate_limited'})[status]};
}
export function metadata(request){
  const cf=request.cf||{};
  return {city:clean(cf.city,80),region:clean(cf.region,80),country:/^[A-Z]{2}$/.test(cf.country||'')?cf.country:'',asn:Number.isSafeInteger(cf.asn)&&cf.asn>0&&cf.asn<=4294967295?cf.asn:null,network:clean(cf.asOrganization,120),ray:clean(request.headers.get('cf-ray'),80)};
}
export async function eventRecord(request,status,config,salt,now=Date.now()){
  if(config?.enabled!==true)return null;
  const ttl=config.retentionDays;
  if(!Number.isInteger(ttl)||ttl<1||ttl>365||typeof salt!=='string'||salt.length<32)throw new Error('Security configuration incomplete');
  const category=classify(new URL(request.url).pathname,status,request.method);
  if(!category)return null;
  // Only use the edge header, never a browser-provided forwarding chain.
  // Actual production header provenance and IPv6 handling must be validated before activation.
  const ip=request.headers.get('cf-connecting-ip')||'';
  if(!ip||ip.length>45||!/^[0-9a-fA-F:.]+$/.test(ip))return null;
  const encoder=new TextEncoder();
  const key=await crypto.subtle.importKey('raw',encoder.encode(salt),{name:'HMAC',hash:'SHA-256'},false,['sign']);
  const signature=await crypto.subtle.sign('HMAC',key,encoder.encode(ip));
  const networkKey=Array.from(new Uint8Array(signature),b=>b.toString(16).padStart(2,'0')).join('');
  return {...category,status,...metadata(request),networkKey,ip:config.retainRawIp===true?ip:null,createdAt:new Date(now).toISOString(),expiresAt:new Date(now+ttl*86400000).toISOString()};
}
