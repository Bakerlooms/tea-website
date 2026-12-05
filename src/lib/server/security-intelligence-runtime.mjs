import {persistSecurityEvent} from './security-persistence.mjs';
// Uses only a trusted Cloudflare edge request. Do not infer a missing cf object from client headers.
export async function logRejectedRequest(context,response,config,env){
 if(config?.enabled!==true||!env?.DB||!context.request.cf||typeof env.IP_SALT!=='string'||env.IP_SALT.length<16)return;
 if(context.request.method!=='POST'||![401,403,413,429].includes(response.status))return;
 try{
  const last=await env.DB.prepare("SELECT last_success FROM intelligence_maintenance WHERE job='expiry'").first();
  if(!last||!Number.isFinite(Date.parse(last.last_success))||Date.now()-Date.parse(last.last_success)>2*3600000)return;
  // Derive a domain-separated HMAC key without reusing the contact hash directly.
  const salt=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('bakerlooms-security-events-v1:'+env.IP_SALT));
  const key=Array.from(new Uint8Array(salt),x=>x.toString(16).padStart(2,'0')).join('');
  await persistSecurityEvent(env.DB,context.request,response.status,config,key);
 }catch{/* Security monitoring must not turn a valid application response into an error. */}
}
