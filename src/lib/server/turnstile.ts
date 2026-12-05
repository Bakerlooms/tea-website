export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };
// Only fixed diagnostic categories may leave this module. Never log raw tokens, secrets or provider payloads.
const providerCodes: Record<string,string> = {
  'missing-input-secret':'TS-02', 'invalid-input-secret':'TS-02',
  'missing-input-response':'TS-01', 'invalid-input-response':'TS-03',
  'timeout-or-duplicate':'TS-04', 'bad-request':'TS-05', 'internal-error':'TS-06'
};
export async function verifyTurnstile(env: any, token: string, _ip: string, hostname: string, action: string): Promise<TurnstileResult> {
  const rawSecret = env?.TURNSTILE_SECRET_KEY;
  if (rawSecret === undefined || rawSecret === null || rawSecret === '') return { configured: false, ok: true, detail: 'skipped' };
  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });
  const secret = typeof rawSecret === 'string' ? rawSecret.trim() : '';
  if (!secret) return reject('TS-02');
  if (typeof token !== 'string' || !token || token.length > 2048) return reject('TS-01');
  // Cloudflare's Worker example uses URL-encoded form data. remoteip is optional;
  // omit it to isolate transport from IP formatting, not to relax token checks.
  const body = new URLSearchParams({ secret, response: token }).toString();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  try {
    let response: Response;
    try {
      response = await globalThis.fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
        method: 'POST', headers: {'Content-Type':'application/x-www-form-urlencoded'},
        body, signal: controller.signal, redirect: 'manual'
      });
    } catch (err) {
      // Fixed categories only. Never include exception messages or request contents.
      const name = err instanceof Error ? err.name : '';
      return reject(controller.signal.aborted || name === 'AbortError' || name === 'TimeoutError' ? 'TS-06-TIMEOUT' : name === 'TypeError' ? 'TS-06-FETCH-TYPE' : 'TS-06-FETCH');
    }
    const http = Number.isInteger(response.status) && response.status >= 100 && response.status <= 599 ? String(response.status) : 'UNKNOWN';
    // Do not forward credentials to a redirect destination. Manual mode works on the existing compatibility date.
    if (response.status >= 300 && response.status < 400) return reject('TS-06-HTTP-' + http);
    let data: any;
    try { data = await response.json(); }
    catch { return reject(controller.signal.aborted ? 'TS-06-TIMEOUT' : 'TS-06-JSON-' + http); }
    if (data?.success === false) {
      const codes = Array.isArray(data['error-codes']) ? data['error-codes'] : [];
      // Interpret documented negative responses even if HTTP is not 200.
      for (const code of ['missing-input-secret','invalid-input-secret','missing-input-response','timeout-or-duplicate','invalid-input-response','bad-request','internal-error']) {
        if (codes.includes(code)) return reject(code === 'internal-error' ? 'TS-06-PROVIDER-' + http : providerCodes[code]);
      }
      return reject(response.ok ? 'TS-09' : 'TS-06-HTTP-' + http);
    }
    if (!response.ok) return reject('TS-06-HTTP-' + http);
    if (data?.success !== true) return reject('TS-06-SCHEMA-' + http);
    if (data.hostname !== hostname) return reject('TS-07');
    if (data.action !== action) return reject('TS-08');
    return { configured: true, ok: true, detail: 'passed' };
  } finally { clearTimeout(timer); }
}

// Owner-only health probe. Uses fixed deliberately invalid dummy values, never the configured secret or a real visitor token.
export async function probeSiteverifyTransport(): Promise<unknown[]> {
  const results: unknown[] = [];
  const url = 'https://challenges.cloudflare.com/turnstile/v0/siteverify';
  const dummy = { secret: 'bakerlooms-diagnostic-invalid-secret', response: 'bakerlooms-diagnostic-invalid-token' };
  for (const mode of ['manual-form','previous-error-mode','manual-json'] as const) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    try {
      const isJson = mode === 'manual-json';
      const response = await globalThis.fetch(url, {
        method: 'POST',
        headers: {'Content-Type': isJson ? 'application/json' : 'application/x-www-form-urlencoded'},
        body: isJson ? JSON.stringify(dummy) : new URLSearchParams(dummy).toString(),
        signal: controller.signal,
        redirect: mode === 'previous-error-mode' ? 'error' : 'manual'
      });
      let codes: string[] = [];
      if (response.status < 300 || response.status >= 400) {
        try {
          const data: any = await response.json();
          if (Array.isArray(data?.['error-codes'])) codes = data['error-codes'].filter((code: unknown) => typeof code === 'string' && Object.prototype.hasOwnProperty.call(providerCodes,code));
        } catch { /* Status alone is useful; do not return upstream content. */ }
      }
      results.push({mode, status: response.status, codes});
    } catch (error) {
      // This protected probe has no production secret, token, or customer information in its request.
      // The error message is useful here, but never expose it via the public submission endpoints.
      const message = error instanceof Error ? error.message.replace(/[\r\n\t]/g,' ').slice(0,240) : 'non-Error exception';
      results.push({mode, error: error instanceof Error ? error.name : 'Unknown', message});
    } finally { clearTimeout(timer); }
  }
  return results;
}
