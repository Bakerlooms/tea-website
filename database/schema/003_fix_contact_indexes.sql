-- The old contact_requests table used the same index names as contact_messages.
-- SQLite index names are unique across the whole database, so the indexes in
-- 002 were silently skipped. This drops the stale table and its index names,
-- then rebuilds the indexes on the table that is actually used.

DROP INDEX IF EXISTS idx_contact_email;
DROP INDEX IF EXISTS idx_contact_created;
DROP TABLE IF EXISTS contact_requests;

CREATE INDEX IF NOT EXISTS idx_contact_created ON contact_messages (created_at);
CREATE INDEX IF NOT EXISTS idx_contact_email   ON contact_messages (email);