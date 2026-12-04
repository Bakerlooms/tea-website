export type EmailProvider = 'none' | 'cloudflare' | 'resend';

export type ContactEmail = {
  id: number | null; name: string; email: string; phone: string;
  subject: string; message: string; receivedAt: string;
};

export type SendResult = { provider: EmailProvider; sent: boolean; error: string };

export function detectProvider(env: any): EmailProvider {
  const forced = env && env.EMAIL_PROVIDER ? String(env.EMAIL_PROVIDER).toLowerCase() : '';
  if (forced === 'none') return 'none';
  if (forced === 'cloudflare' && env && env.SEND_EMAIL) return 'cloudflare';
  if (forced === 'resend' && env && env.RESEND_API_KEY) return 'resend';
  if (env && env.SEND_EMAIL) return 'cloudflare';
  if (env && env.RESEND_API_KEY) return 'resend';
  return 'none';
}

export function contactTo(env: any): string {
  return (env && env.CONTACT_TO) ? String(env.CONTACT_TO) : 'quality@bakerlooms.com';
}

export function contactFrom(env: any): string {
  return (env && env.CONTACT_FROM) ? String(env.CONTACT_FROM) : 'website@bakerlooms.com';
}

function plainBody(msg: ContactEmail): string {
  return [
    'New message from the Bakerlooms website.',
    '',
    'Name:    ' + msg.name,
    'Email:   ' + msg.email,
    'Phone:   ' + (msg.phone || 'not given'),
    'Subject: ' + (msg.subject || 'not given'),
    'Ref:     ' + (msg.id === null ? 'not stored' : '#' + msg.id),
    'Time:    ' + msg.receivedAt,
    '',
    '------------------------------------------',
    msg.message,
    '------------------------------------------',
    '',
    'Reply directly to this email to answer the customer.',
  ].join('\n');
}

function headerSafe(v: string): string { return v.replace(/[\r\n]+/g, ' ').trim(); }

function rawMime(from: string, to: string, msg: ContactEmail): string {
  const subject = 'Website enquiry: ' + (msg.subject || msg.name);
  const id = Math.random().toString(36).slice(2) + Date.now().toString(36);
  return [
    'From: Bakerlooms Website <' + from + '>',
    'To: <' + to + '>',
    'Reply-To: ' + headerSafe(msg.name) + ' <' + headerSafe(msg.email) + '>',
    'Subject: ' + headerSafe(subject),
    'Message-ID: <' + id + '@bakerlooms.com>',
    'Date: ' + new Date().toUTCString(),
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=utf-8',
    'Content-Transfer-Encoding: 8bit',
    '',
    plainBody(msg),
  ].join('\r\n');
}

async function sendViaCloudflare(env: any, msg: ContactEmail): Promise<SendResult> {
  try {
    const mod: any = await import('cloudflare:email');
    const from = contactFrom(env); const to = contactTo(env);
    const email = new mod.EmailMessage(from, to, rawMime(from, to, msg));
    await env.SEND_EMAIL.send(email);
    return { provider: 'cloudflare', sent: true, error: '' };
  } catch (e: any) {
    return { provider: 'cloudflare', sent: false, error: String(e && e.message ? e.message : e) };
  }
}

async function sendViaResend(env: any, msg: ContactEmail): Promise<SendResult> {
  try {
    const response = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: { authorization: 'Bearer ' + env.RESEND_API_KEY, 'content-type': 'application/json' },
      body: JSON.stringify({
        from: 'Bakerlooms Website <' + contactFrom(env) + '>',
        to: [contactTo(env)],
        reply_to: msg.email,
        subject: 'Website enquiry: ' + (msg.subject || msg.name),
        text: plainBody(msg),
      }),
    });
    if (!response.ok) {
      const detail = await response.text();
      return { provider: 'resend', sent: false, error: ('http ' + response.status + ' ' + detail).slice(0, 300) };
    }
    return { provider: 'resend', sent: true, error: '' };
  } catch (e: any) {
    return { provider: 'resend', sent: false, error: String(e && e.message ? e.message : e) };
  }
}

export async function sendContactEmail(env: any, msg: ContactEmail): Promise<SendResult> {
  const p = detectProvider(env);
  if (p === 'cloudflare') return sendViaCloudflare(env, msg);
  if (p === 'resend') return sendViaResend(env, msg);
  return { provider: 'none', sent: false, error: 'no-email-provider-configured' };
}