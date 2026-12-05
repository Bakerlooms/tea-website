import { validateContact, type RawContact } from './validate';
import { getDb, insertContact, markEmailed } from './db';
import { verifyTurnstile } from './turnstile';
import { TURNSTILE_SITE_KEY } from '../turnstile-public';
import { sendContactEmail } from './email';
import { clientIp, hashIp } from './hash';

export const RATE_LIMIT = 5;
export const RATE_WINDOW_MINUTES = 10;
export const MAX_BODY_BYTES = 20 * 1024;

export type ContactOutcome = {
  status: number; ok: boolean; code: string; message: string;
  errors: Record<string, string>; stored: boolean; emailed: boolean;
};

function reply(status: number, ok: boolean, code: string, message: string,
  errors: Record<string, string> = {}, stored = false, emailed = false): ContactOutcome {
  return { status, ok, code, message, errors, stored, emailed };
}

export async function handleContact(request: Request, env: any, raw: RawContact, source: 'website' | 'bulk-order' = 'website'): Promise<ContactOutcome> {
  const result = validateContact(raw, Date.now());
  if (!result.ok) {
    return reply(422, false, 'invalid', 'Please check the highlighted fields.', result.errors);
  }

  if (result.trap) {
    return reply(200, true, 'accepted', 'Thank you. Your message has been received.');
  }

  const ip = clientIp(request);
  const salt = typeof env?.IP_SALT === 'string' ? env.IP_SALT : '';
  if (!salt) return reply(503,false,'security-config','Please email us directly while our message service is being configured.');
  const ipHash = await hashIp(ip || 'unknown', salt);

  const db = getDb(env);

  if (TURNSTILE_SITE_KEY && !env?.TURNSTILE_SECRET_KEY) return reply(503,false,'security-config','Our enquiry verification is temporarily unavailable. Please email us directly.');
  const turnstile = await verifyTurnstile(env, typeof raw.turnstileToken === 'string' ? raw.turnstileToken : '', ip, new URL(request.url).hostname, source === 'bulk-order' ? 'bulk-order' : 'contact');
  if (turnstile.configured && !turnstile.ok) {
    return reply(403, false, 'challenge-failed',
      'We could not verify the security check. Please try again, or email quality@bakerlooms.com. Reference: ' + turnstile.detail);
  }

  if (!db) {
    return reply(503, false, 'no-storage',
      'Our message system is being set up. Please email us at quality@bakerlooms.com and we will reply.');
  }

  let id: number | null = null;
  try {
    id = await insertContact(db, {
      name: result.value.name, email: result.value.email, phone: result.value.phone,
      subject: result.value.subject, message: result.value.message, ipHash,
      userAgent: (request.headers.get('user-agent') || '').slice(0, 200),
      spamScore: result.spamScore, trap: '', turnstile: turnstile.detail, source,
    }, RATE_LIMIT, RATE_WINDOW_MINUTES);
    if (id === null) return reply(429,false,'rate-limited','Please wait about ten minutes, or email us directly.');
  } catch {
    return reply(500, false, 'store-failed',
      'Something went wrong saving your message. Please email us at quality@bakerlooms.com.');
  }

  const send = await sendContactEmail(env, {
    id, name: result.value.name, email: result.value.email, phone: result.value.phone,
    subject: result.value.subject, message: result.value.message, receivedAt: new Date().toISOString(),
  });

  if (id !== null) {
    try { await markEmailed(db, id, send.sent, send.error); } catch { /* message is already safe */ }
  }

  return reply(200, true, 'accepted',
    'Thank you. Your message has been received and we will reply soon.', {}, true, send.sent);
}
