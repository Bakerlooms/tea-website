import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import config from '../../content/analytics/config.json';
import { resolveEnv } from '../../lib/server/env';
import { recordVisitorBatch } from '../../lib/server/visitor-intelligence-store.mjs';
export const prerender=false;
const reply=(status:number)=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});
const fixed=['/','/tea/','/tea/bakerlooms-ctc-250g/','/about/','/articles/','/policies/','/policies/privacy/','/policies/refunds/','/policies/shipping/','/policies/terms/'];
export const POST:APIRoute=async(context)=>{
 if((config as any).firstPartyEnabled!==true||config.enabled!==true)return reply(503);
 const req=context.request;
 if(req.headers.get('origin')!==context.url.origin||req.headers.get('sec-fetch-site')==='cross-site')return reply(403);
 if(req.headers.get('content-type')?.split(';')[0]!=='application/json')return reply(415);
 const length=Number(req.headers.get('content-length')||0);if(length>16000)return reply(413);
 // Bounded streaming read; do not allocate an arbitrary body.
 try{
  const reader=req.body?.getReader();if(!reader)return reply(400);let size=0;const chunks:Uint8Array[]=[];
  while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>16000){await reader.cancel();return reply(413);}chunks.push(value);}
  const bytes=new Uint8Array(size);let pos=0;for(const c of chunks){bytes.set(c,pos);pos+=c.byteLength;}
  let body:any;try{body=JSON.parse(new TextDecoder().decode(bytes));}catch{return reply(400);}
  const pages=new Set(fixed);if(typeof body?.page==='string'&&body.page.startsWith('/articles/')&&body.page!=='/articles/')for(const entry of await getCollection('articles',x=>x.data.published===true))pages.add('/articles/'+entry.id+'/');
  const env=resolveEnv(context);if(!env.DB)return reply(503);
  // A recent scheduled purge heartbeat is mandatory; no indefinitely retained data on cron failure.
  const last=await env.DB.prepare("SELECT last_success FROM intelligence_maintenance WHERE job='expiry'").first();
  if(!last||!Number.isFinite(Date.parse(last.last_success))||Date.now()-Date.parse(last.last_success)>2*3600000)return reply(503);
  const result=await recordVisitorBatch(env.DB,req,body,pages);return reply(result==='invalid'?400:204);
 }catch{return reply(503);}
};
