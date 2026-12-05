import { WorkerMailer } from 'worker-mailer';

export type EmailProvider = 'none' | 'zoho-smtp' | 'zeptomail' | 'cloudflare';

export type ContactEmail = {
  id: number | null; name: string; email: string; phone: string;
  subject: string; message: string; receivedAt: string;
};

export type SendResult = { provider: EmailProvider; sent: boolean; error: string };

function str(v: any, fallback = ''): string {
  return typeof v === 'string' && v.length ? v : fallback;
}

export function contactTo(env: any): string {
  return str(env && env.CONTACT_TO, 'quality@bakerlooms.com');
}

// Zoho refuses to relay mail whose From address is not the authenticated
// mailbox or one of its aliases, so this defaults to the real inbox.
export function contactFrom(env: any): string {
  return str(env && env.CONTACT_FROM, 'quality@bakerlooms.com');
}

export function smtpHost(env: any): string {
  return str(env && env.SMTP_HOST, 'smtp.zoho.in');
}

export function smtpPort(env: any): number {
  const n = Number(env && env.SMTP_PORT ? env.SMTP_PORT : 465);
  return Number.isFinite(n) && n > 0 ? n : 465;
}

export function detectProvider(env: any): EmailProvider {
  // Owner requires a free-only workflow. Never auto-select SMTP or paid APIs.
  if (env?.EMAIL_PROVIDER === 'cloudflare' && env?.BAKERLOOMS_MAIL && env?.CONTACT_FROM) return 'cloudflare';
  return 'none';
}

function headerSafe(v: string): string {
  return String(v || '').replace(/[\r\n]+/g, ' ').trim();
}

function subjectLine(msg: ContactEmail): string {
  return headerSafe('Website enquiry: ' + (msg.subject || msg.name));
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

async function sendViaZohoSmtp(env: any, msg: ContactEmail): Promise<SendResult> {
  try {
    const port = smtpPort(env);
    const implicitTls = port === 465;
    const from = contactFrom(env);

    await WorkerMailer.send(
      {
        host: smtpHost(env),
        port,
        secure: implicitTls,
        startTls: !implicitTls,
        credentials: {
          username: str(env && env.SMTP_USER, from),
          password: String((env && env.SMTP_PASSWORD) || ''),
        },
        authType: ['plain', 'login'],
        socketTimeoutMs: 15000,
        responseTimeoutMs: 15000,
        name: 'bakerlooms.com',
      },
      {
        from: { name: 'Bakerlooms Website', email: from },
        to: [{ email: contactTo(env) }],
        reply: { name: headerSafe(msg.name), email: headerSafe(msg.email) },
        subject: subjectLine(msg),
        text: plainBody(msg),
      }
    );

    return { provider: 'zoho-smtp', sent: true, error: '' };
  } catch (e: any) {
    return {
      provider: 'zoho-smtp',
      sent: false,
      error: String(e && e.message ? e.message : e).slice(0, 300),
    };
  }
}

async function sendViaZeptomail(env: any, msg: ContactEmail): Promise<SendResult> {
  try {
    const url = str(env && env.ZEPTOMAIL_URL, 'https://cpaas.zoho.com/v1.1/email');
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        authorization: 'Zoho-enczapikey ' + String(env.ZEPTOMAIL_TOKEN),
        'content-type': 'application/json',
        accept: 'application/json',
      },
      body: JSON.stringify({
        from: { address: contactFrom(env), name: 'Bakerlooms Website' },
        to: [{ email_address: { address: contactTo(env) } }],
        reply_to: [{ address: msg.email, name: msg.name }],
        subject: subjectLine(msg),
        textbody: plainBody(msg),
      }),
    });

    if (!response.ok) {
      const detail = await response.text();
      return {
        provider: 'zeptomail',
        sent: false,
        error: ('http ' + response.status + ' ' + detail).slice(0, 300),
      };
    }
    return { provider: 'zeptomail', sent: true, error: '' };
  } catch (e: any) {
    return {
      provider: 'zeptomail',
      sent: false,
      error: String(e && e.message ? e.message : e).slice(0, 300),
    };
  }
}

export async function sendContactEmail(env: any, msg: ContactEmail): Promise<SendResult> {
  const provider = detectProvider(env);
  if (provider === 'cloudflare') {
    try {
      await env.BAKERLOOMS_MAIL.send({from:contactFrom(env),to:'quality@bakerlooms.com',replyTo:msg.email,subject:subjectLine(msg),text:plainBody(msg)});
      return {provider:'cloudflare',sent:true,error:''};
    } catch { return {provider:'cloudflare',sent:false,error:'cloudflare-email-send-failed'}; }
  }
  if (provider === 'zoho-smtp') return sendViaZohoSmtp(env, msg);
  if (provider === 'zeptomail') return sendViaZeptomail(env, msg);
  return { provider: 'none', sent: false, error: 'no-email-provider-configured' };
}