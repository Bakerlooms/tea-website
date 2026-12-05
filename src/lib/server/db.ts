export type ContactRow = {
  name: string; email: string; phone: string; subject: string; message: string;
  ipHash: string; userAgent: string; spamScore: number; trap: string;
  turnstile: string; source: string;
};

const CREATE_TABLE = `
CREATE TABLE IF NOT EXISTS contact_messages (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL,
  phone         TEXT,
  subject       TEXT,
  message       TEXT NOT NULL,
  ip_hash       TEXT,
  user_agent    TEXT,
  spam_score    INTEGER NOT NULL DEFAULT 0,
  trap          TEXT,
  turnstile     TEXT NOT NULL DEFAULT 'skipped',
  source        TEXT NOT NULL DEFAULT 'website',
  status        TEXT NOT NULL DEFAULT 'new',
  emailed       INTEGER NOT NULL DEFAULT 0,
  email_error   TEXT,
  emailed_at    TEXT,
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
)`;

const INDEXES = [
  `CREATE INDEX IF NOT EXISTS idx_contact_created ON contact_messages (created_at)`,
  `CREATE INDEX IF NOT EXISTS idx_contact_email   ON contact_messages (email)`,
  `CREATE INDEX IF NOT EXISTS idx_contact_iphash  ON contact_messages (ip_hash, created_at)`,
  `CREATE INDEX IF NOT EXISTS idx_contact_emailed ON contact_messages (emailed)`,
];

export function getDb(env: any): any | null {
  return env && env.DB ? env.DB : null;
}

export async function ensureContactTable(db: any): Promise<void> {
  await db.prepare(CREATE_TABLE).run();
  for (const sql of INDEXES) await db.prepare(sql).run();
}

export async function countRecentFromIp(db: any, ipHash: string, minutes: number): Promise<number> {
  if (!ipHash) return 0;
  const row: any = await db
    .prepare(`SELECT COUNT(*) AS n FROM contact_messages WHERE ip_hash = ? AND created_at >= datetime('now', ?)`)
    .bind(ipHash, '-' + minutes + ' minutes')
    .first();
  return Number(row && row.n ? row.n : 0);
}

export async function insertContact(db: any, row: ContactRow, limit: number, minutes: number): Promise<number | null> {
  const result: any = await db
    .prepare(
      `INSERT INTO contact_messages
        (name, email, phone, subject, message, ip_hash, user_agent, spam_score, trap, turnstile, source)
       SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
       WHERE (SELECT COUNT(*) FROM contact_messages WHERE ip_hash = ? AND created_at >= datetime('now', ?)) < ?`
    )
    .bind(row.name, row.email, row.phone, row.subject, row.message,
          row.ipHash, row.userAgent, row.spamScore, row.trap, row.turnstile, row.source, row.ipHash, '-' + minutes + ' minutes', limit)
    .run();
  if (result?.meta?.changes === 0) return null;
  if (result?.meta?.changes !== 1) throw new Error('contact-write-unconfirmed');
  const id = result.meta.last_row_id;
  if (!Number.isSafeInteger(id) || id < 1) throw new Error('contact-id-unconfirmed');
  return typeof id === 'number' ? id : null;
}

export async function markEmailed(db: any, id: number, ok: boolean, error: string): Promise<void> {
  await db
    .prepare(
      `UPDATE contact_messages
          SET emailed = ?, email_error = ?,
              emailed_at = CASE WHEN ? = 1 THEN datetime('now') ELSE emailed_at END
        WHERE id = ?`
    )
    .bind(ok ? 1 : 0, error ? error.slice(0, 300) : null, ok ? 1 : 0, id)
    .run();
}
