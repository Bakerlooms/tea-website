export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };
export async function verifyTurnstile(env: any, token: string, ip: string, hostname: string, action: string): Promise<TurnstileResult> {
  const secret = typeof env?.TURNSTILE_SECRET_KEY === 'string' ? env.TURNSTILE_SECRET_KEY : '';
  if (!secret) return { configured: false, ok: true, detail: 'skipped' };
  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });
  if (typeof token !== 'string' || !token || token.length > 2048) return reject('invalid-token');
  const body = new FormData(); body.append('secret', secret); body.append('response', token);
  if (ip) body.append('remoteip', ip);
  try {
    const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body, signal: AbortSignal.timeout(8000) });
    if (!response.ok) return reject('verify-error');
    const data: any = await response.json();
    if (data?.success !== true) return reject('challenge-rejected');
    if (data.hostname !== hostname || data.action !== action) return reject('challenge-context-mismatch');
    return { configured: true, ok: true, detail: 'passed' };
  } catch { return reject('verify-error'); }
}
