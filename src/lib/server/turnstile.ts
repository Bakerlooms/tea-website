export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };
// Only fixed diagnostic categories may leave this module. Never log raw tokens, secrets or provider payloads.
const providerCodes: Record<string,string> = {
  'missing-input-secret':'TS-02', 'invalid-input-secret':'TS-02',
  'missing-input-response':'TS-01', 'invalid-input-response':'TS-03',
  'timeout-or-duplicate':'TS-04', 'bad-request':'TS-05', 'internal-error':'TS-06'
};
export async function verifyTurnstile(env: any, token: string, ip: string, hostname: string, action: string): Promise<TurnstileResult> {
  const rawSecret = env?.TURNSTILE_SECRET_KEY;
  if (rawSecret === undefined || rawSecret === null || rawSecret === '') return { configured: false, ok: true, detail: 'skipped' };
  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });
  const secret = typeof rawSecret === 'string' ? rawSecret.trim() : '';
  if (!secret) return reject('TS-02');
  if (typeof token !== 'string' || !token || token.length > 2048) return reject('TS-01');
  const body: Record<string,string> = { secret, response:token };
  if (ip) body.remoteip = ip;
  try {
    const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(8000)
    });
    if (!response.ok) return reject('TS-06');
    const data: any = await response.json();
    if (data?.success !== true) {
      const codes = Array.isArray(data?.['error-codes']) ? data['error-codes'] : [];
      for (const code of ['missing-input-secret','invalid-input-secret','missing-input-response','timeout-or-duplicate','invalid-input-response','bad-request','internal-error']) {
        if (codes.includes(code)) return reject(providerCodes[code]);
      }
      return reject('TS-09');
    }
    if (data.hostname !== hostname) return reject('TS-07');
    if (data.action !== action) return reject('TS-08');
    return { configured: true, ok: true, detail: 'passed' };
  } catch { return reject('TS-06'); }
}
