-- Contact messages table. Stored before any email attempt so a message is never lost.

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
);

CREATE INDEX IF NOT EXISTS idx_contact_created ON contact_messages (created_at);
CREATE INDEX IF NOT EXISTS idx_contact_email   ON contact_messages (email);
CREATE INDEX IF NOT EXISTS idx_contact_iphash  ON contact_messages (ip_hash, created_at);
CREATE INDEX IF NOT EXISTS idx_contact_emailed ON contact_messages (emailed);