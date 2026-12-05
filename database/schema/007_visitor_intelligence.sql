-- Additive DDL only. No example records. Activation requires a verified purge job.
CREATE TABLE IF NOT EXISTS visitor_intelligence_batches (
 id TEXT PRIMARY KEY, session_id TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
 page TEXT NOT NULL, device_json TEXT NOT NULL CHECK(json_valid(device_json)),
 edge_json TEXT NOT NULL CHECK(json_valid(edge_json)), events_json TEXT NOT NULL CHECK(json_valid(events_json))
);
CREATE INDEX IF NOT EXISTS visitor_intelligence_time ON visitor_intelligence_batches(created_at);
CREATE INDEX IF NOT EXISTS visitor_intelligence_expiry ON visitor_intelligence_batches(expires_at);
CREATE INDEX IF NOT EXISTS visitor_intelligence_session ON visitor_intelligence_batches(session_id,created_at);
CREATE TABLE IF NOT EXISTS intelligence_maintenance (job TEXT PRIMARY KEY, last_success TEXT NOT NULL);
-- Same reviewed security-event schema as database/security/005_security_events.proposed.sql.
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
CREATE INDEX IF NOT EXISTS security_events_time ON security_events(created_at);
