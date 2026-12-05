import type { APIContext } from 'astro';
import { resolveEnv } from '../../../lib/server/env';
import { browserBody, makeQuote, publicQuote, sandboxReady, json, apiError } from '../../../lib/server/commerce';
export const prerender = false;
export async function POST(context: APIContext) { try { const data=await browserBody(context.request); const quote=makeQuote(data); return json({ok:true,quote:publicQuote(quote),paymentMode:sandboxReady(resolveEnv(context))?'test':'disabled'}); } catch(e) { return apiError(e); } }
