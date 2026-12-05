-- Proposed migration only. NOT in active migrations directory. Do not apply before retention approval.
CREATE TABLE IF NOT EXISTS security_events (
 event_id TEXT PRIMARY KEY,
 created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
 route TEXT NOT NULL, kind TEXT NOT NULL,
 http_status INTEGER NOT NULL CHECK(http_status IN (401,403,413,429)),
 network_key TEXT NOT NULL, raw_ip TEXT,
 city TEXT, region TEXT, country TEXT, asn INTEGER, network TEXT, ray TEXT
);
CREATE INDEX IF NOT EXISTS security_events_expiry ON security_events(expires_at);
CREATE INDEX IF NOT EXISTS security_events_network ON security_events(network_key,created_at);
