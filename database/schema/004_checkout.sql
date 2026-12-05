-- Additive checkout migration. Existing contact and order tables are preserved.
CREATE TABLE IF NOT EXISTS checkout_sessions (
  token TEXT PRIMARY KEY,
  provider_order_id TEXT UNIQUE,
  snapshot TEXT NOT NULL,
  amount_paise INTEGER NOT NULL CHECK(amount_paise > 0),
  mode TEXT NOT NULL CHECK(mode = 'test'),
  state TEXT NOT NULL DEFAULT 'creating' CHECK(state IN ('creating','ready','failed','paid')),
  order_number TEXT UNIQUE,
  payment_id TEXT UNIQUE,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_checkout_state_date ON checkout_sessions(state, created_at);
CREATE TABLE IF NOT EXISTS checkout_rate_limits (
  ip_hash TEXT NOT NULL,
  bucket INTEGER NOT NULL,
  hits INTEGER NOT NULL CHECK(hits > 0),
  PRIMARY KEY(ip_hash, bucket)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_razorpay_test_order ON orders(payment_order_id) WHERE payment_provider = 'razorpay-test';
CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_razorpay_test_payment ON orders(payment_id) WHERE payment_provider = 'razorpay-test';
