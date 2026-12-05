import type { APIContext } from 'astro';
import { resolveEnv } from '../../../lib/server/env';
import { browserBody, json, apiError } from '../../../lib/server/commerce';
export const prerender = false;
export async function POST(context: APIContext) { try { const raw=await browserBody(context.request); if (typeof raw.token!=='string'||!(/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i.test(raw.token))) return json({ok:false,code:'invalid-token'},422); const db=resolveEnv(context).DB; if(!db) return json({ok:false,code:'storage'},503); const row=await db.prepare("SELECT state,order_number FROM checkout_sessions WHERE token=? AND mode='test'").bind(raw.token).first(); if(!row) return json({ok:false,code:'not-found'},404); return json({ok:true,state:row.state,orderNumber:row.state==='paid'?row.order_number:null,mode:'test'}); } catch(e) { return apiError(e); } }
