import type { APIContext } from 'astro';
import { resolveEnv } from '../../../lib/server/env';
import { browserBody, createCheckout, json, apiError } from '../../../lib/server/commerce';
export const prerender = false;
export async function POST(context: APIContext) { try { const raw=await browserBody(context.request); return json({ok:true,...await createCheckout(resolveEnv(context),context.request,raw)}); } catch(e) { return apiError(e); } }
