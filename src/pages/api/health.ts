import type { APIContext } from 'astro';
import { detectProvider, contactTo, contactFrom, smtpHost, smtpPort } from '../../lib/server/email';
import { resolveEnv } from '../../lib/server/env';
import { probeSiteverifyTransport } from '../../lib/server/turnstile';

export const prerender = false;

export async function GET(context: APIContext): Promise<Response> {
  const env = resolveEnv(context);

  const supplied =
    context.request.headers.get('x-diag-key') || '';
  const expected = env && env.DIAG_KEY ? String(env.DIAG_KEY) : '';
  const authorised = Boolean(expected) && supplied === expected;

  const body: Record<string, unknown> = { ok: true, runtime: 'worker' };

  if (authorised && context.request.headers.get('x-siteverify-probe') === '1') {
    body.siteverifyProbe = await probeSiteverifyTransport();
  }

  if (authorised && context.request.headers.get('x-intelligence-probe') === '1') {
    const cf=(context.request as any).cf;
    body.intelligenceProbe={cfAvailable:Boolean(cf),edgeIpPresent:Boolean(context.request.headers.get('cf-connecting-ip')),cityPresent:Boolean(cf?.city),networkPresent:Boolean(cf?.asOrganization),asnPresent:Number.isInteger(cf?.asn)};
  }
  if (authorised || import.meta.env.DEV) {
    body.database = env.DB ? 'bound' : 'missing';
    body.emailProvider = detectProvider(env);
    body.smtpHost = smtpHost(env);
    body.smtpPort = smtpPort(env);
    body.smtpUser = env.SMTP_USER ? 'set' : 'defaults-to-from-address';
    body.smtpPassword = env.SMTP_PASSWORD ? 'set' : 'missing';
    body.zeptomailToken = env.ZEPTOMAIL_TOKEN ? 'set' : 'missing';
    body.contactTo = contactTo(env);
    body.contactFrom = contactFrom(env);
    body.turnstile = env.TURNSTILE_SECRET_KEY ? 'configured' : 'not-configured';
    body.ipSalt = env.IP_SALT ? 'set' : 'using-default';

    if (env.DB) {
      try {
        const row: any = await env.DB.prepare(
          `SELECT COUNT(*) AS total,
                  SUM(CASE WHEN emailed = 0 THEN 1 ELSE 0 END) AS unsent
             FROM contact_messages`
        ).first();
        body.messagesStored = Number(row && row.total ? row.total : 0);
        body.messagesNotEmailed = Number(row && row.unsent ? row.unsent : 0);
      } catch (e: any) {
        body.databaseError = String(e && e.message ? e.message : e).slice(0, 200);
      }
    }
  }

  return new Response(JSON.stringify(body), {
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
  });
}
