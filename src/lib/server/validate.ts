export type RawContact = {
  name?: string; email?: string; phone?: string; subject?: string; message?: string;
  website?: string; ts?: string | number; turnstileToken?: string;
};

export type CleanContact = {
  name: string; email: string; phone: string; subject: string; message: string;
};

export type ValidationResult = {
  ok: boolean;
  errors: Record<string, string>;
  value: CleanContact;
  spamScore: number;
  trap: string;
};

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i;
const CONTROL_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;

function clean(value: unknown, max: number): string {
  if (typeof value !== 'string') return '';
  return value.replace(CONTROL_RE, '').trim().slice(0, max);
}

function countUrls(text: string): number {
  const matches = text.match(/https?:\/\/|www\./gi);
  return matches ? matches.length : 0;
}

export function validateContact(raw: RawContact, nowMs: number): ValidationResult {
  const errors: Record<string, string> = {};

  const name = clean(raw.name, 80);
  const email = clean(raw.email, 120).toLowerCase();
  const phoneRaw = clean(raw.phone, 30);
  const subject = clean(raw.subject, 120);
  const message = clean(raw.message, 3000);

  if (name.length < 2) errors.name = 'Please enter your name.';
  if (!EMAIL_RE.test(email)) errors.email = 'Please enter a valid email address.';

  const digits = phoneRaw.replace(/\D/g, '');
  if (phoneRaw && (digits.length < 7 || digits.length > 15)) errors.phone = 'Please enter a valid phone number, or leave it blank.';

  if (message.length < 10) errors.message = 'Please write at least a short message.';

  let trap = '';
  if (clean(raw.website, 200).length > 0) trap = 'honeypot';

  const started = Number(raw.ts);
  if (!trap && Number.isFinite(started) && started > 0) {
    const elapsed = nowMs - started;
    if (elapsed < 3000) trap = 'too-fast';
    if (elapsed > 1000 * 60 * 60 * 6) trap = 'stale';
  }

  let spamScore = 0;
  const urls = countUrls(message) + countUrls(subject);
  if (urls >= 2) spamScore += 1;
  if (urls >= 4) spamScore += 2;
  if (/\b(viagra|casino|crypto airdrop|seo services|backlinks|loan offer)\b/i.test(message)) spamScore += 3;
  if (message === message.toUpperCase() && message.length > 40) spamScore += 1;

  return {
    ok: Object.keys(errors).length === 0,
    errors,
    value: { name, email, phone: phoneRaw, subject, message },
    spamScore,
    trap,
  };
}