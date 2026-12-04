export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };

export async function verifyTurnstile(env: any, token: string, ip: string): Promise<TurnstileResult> {
  const secret = env && env.TURNSTILE_SECRET_KEY ? String(env.TURNSTILE_SECRET_KEY) : '';
  if (!secret) return { configured: false, ok: true, detail: 'skipped' };
  if (!token) return { configured: true, ok: false, detail: 'missing-token' };

  const body = new FormData();
  body.append('secret', secret);
  body.append('response', token);
  if (ip) body.append('remoteip', ip);

  try {
    const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body });
    const data: any = await response.json();
    if (data && data.success === true) return { configured: true, ok: true, detail: 'passed' };
    const codes = data && data['error-codes'] ? data['error-codes'].join(',') : 'failed';
    return { configured: true, ok: false, detail: String(codes).slice(0, 120) };
  } catch {
    return { configured: true, ok: false, detail: 'verify-error' };
  }
}