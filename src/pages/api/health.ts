import type { APIContext } from 'astro';
import { detectProvider } from '../../lib/server/email';
import { resolveEnv } from '../../lib/server/env';

export const prerender = false;

export async function GET(context: APIContext): Promise<Response> {
  const env = await resolveEnv(context);
  const body: Record<string, unknown> = { ok: true, runtime: 'worker' };
  if (import.meta.env.DEV) {
    body.database = env.DB ? 'bound' : 'missing';
    body.emailProvider = detectProvider(env);
    body.turnstile = env.TURNSTILE_SECRET_KEY ? 'configured' : 'not-configured';
    body.contactTo = env.CONTACT_TO || 'quality@bakerlooms.com';
  }
  return new Response(JSON.stringify(body), {
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
  });
}