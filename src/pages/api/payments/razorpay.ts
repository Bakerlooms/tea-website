import type { APIContext } from 'astro';
import { resolveEnv } from '../../../lib/server/env';
import { webhook, json, apiError } from '../../../lib/server/commerce';
export const prerender = false;
export async function POST(context: APIContext) { try { return json(await webhook(resolveEnv(context),context.request)); } catch(e) { return apiError(e); } }
