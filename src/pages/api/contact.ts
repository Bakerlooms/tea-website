import type { APIContext } from 'astro';
import { handleContact, MAX_BODY_BYTES } from '../../lib/server/contact';
import { resolveEnv } from '../../lib/server/env';

export const prerender = false;

function wantsJson(request: Request): boolean {
  const accept = request.headers.get('accept') || '';
  const requested = request.headers.get('x-requested-with') || '';
  const type = request.headers.get('content-type') || '';
  return accept.includes('application/json') || requested === 'fetch' || type.includes('application/json');
}

function sameOrigin(request: Request, url: URL): boolean {
  const origin = request.headers.get('origin');
  if (!origin) return true;
  try { return new URL(origin).host === url.host; } catch { return false; }
}

function json(body: unknown, status: number): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'x-content-type-options': 'nosniff',
    },
  });
}

export async function POST(context: APIContext): Promise<Response> {
  const { request, url } = context;

  if (!sameOrigin(request, url)) {
    return json({ ok: false, code: 'bad-origin', message: 'Request blocked.' }, 403);
  }

  const length = Number(request.headers.get('content-length') || '0');
  if (length > MAX_BODY_BYTES) {
    return json({ ok: false, code: 'too-large', message: 'Your message is too long.' }, 413);
  }

  const type = request.headers.get('content-type') || '';
  let raw: any = {};
  try {
    if (type.includes('application/json')) {
      const text = await request.text();
      if (text.length > MAX_BODY_BYTES) {
        return json({ ok: false, code: 'too-large', message: 'Your message is too long.' }, 413);
      }
      raw = JSON.parse(text || '{}');
    } else {
      const form = await request.formData();
      raw = {
        name: form.get('name'), email: form.get('email'), phone: form.get('phone'),
        subject: form.get('subject'), message: form.get('message'),
        website: form.get('website'), ts: form.get('ts'),
        turnstileToken: form.get('cf-turnstile-response'),
      };
    }
  } catch {
    return json({ ok: false, code: 'bad-request', message: 'We could not read that submission.' }, 400);
  }

  const env = await resolveEnv(context);
  const outcome = await handleContact(request, env, raw);

  if (wantsJson(request)) {
    return json({ ok: outcome.ok, code: outcome.code, message: outcome.message, errors: outcome.errors }, outcome.status);
  }

  const target = outcome.ok ? '/contact/sent' : '/contact?error=' + encodeURIComponent(outcome.code);
  return new Response(null, { status: 303, headers: { location: target, 'cache-control': 'no-store' } });
}

export async function GET(): Promise<Response> {
  return json({ ok: false, code: 'method-not-allowed', message: 'Use POST.' }, 405);
}