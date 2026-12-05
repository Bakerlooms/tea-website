-- Additive provider-independent commerce storage. No payment gateway is activated.
CREATE TABLE IF NOT EXISTS commerce_intents (
 intent_id TEXT PRIMARY KEY CHECK(length(intent_id)=36),
 mode TEXT NOT NULL CHECK(mode IN ('sandbox','live')),
 merchant_order_id TEXT NOT NULL UNIQUE,
 provider_order_id TEXT,
 snapshot TEXT NOT NULL,
 amount_paise INTEGER NOT NULL CHECK(typeof(amount_paise)='integer' AND amount_paise>0),
 currency TEXT NOT NULL DEFAULT 'INR' CHECK(currency='INR'),
 state TEXT NOT NULL DEFAULT 'creating' CHECK(state IN ('creating','ready','paid','expired','cancelled','review')),
 order_id INTEGER UNIQUE REFERENCES orders(id),
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 expires_at TEXT NOT NULL,
 updated_at TEXT NOT NULL DEFAULT (datetime('now')),
 UNIQUE(mode,provider_order_id),
 CHECK((state='paid' AND order_id IS NOT NULL) OR (state<>'paid' AND order_id IS NULL))
);
CREATE INDEX IF NOT EXISTS commerce_intents_state ON commerce_intents(mode,state,expires_at);
CREATE UNIQUE INDEX IF NOT EXISTS commerce_cashfree_order_unique ON orders(payment_provider,payment_order_id) WHERE payment_provider IN ('cashfree-live','cashfree-sandbox');
CREATE UNIQUE INDEX IF NOT EXISTS commerce_cashfree_payment_unique ON orders(payment_provider,payment_id) WHERE payment_provider IN ('cashfree-live','cashfree-sandbox');
CREATE TABLE IF NOT EXISTS commerce_payment_attempts (
 mode TEXT NOT NULL CHECK(mode IN ('sandbox','live')),
 provider_payment_id TEXT NOT NULL,
 intent_id TEXT NOT NULL REFERENCES commerce_intents(intent_id),
 provider_status TEXT NOT NULL CHECK(provider_status IN ('pending','failed','cancelled','success','review')),
 amount_paise INTEGER NOT NULL CHECK(typeof(amount_paise)='integer' AND amount_paise>0),
 currency TEXT NOT NULL CHECK(currency='INR'),
 method_category TEXT NOT NULL DEFAULT 'unknown',
 provider_paid_at TEXT,
 verification_source TEXT NOT NULL CHECK(verification_source IN ('signed-webhook','authenticated-api')),
 received_at TEXT NOT NULL DEFAULT (datetime('now')),
 updated_at TEXT NOT NULL DEFAULT (datetime('now')),
 PRIMARY KEY(mode,provider_payment_id)
);
CREATE INDEX IF NOT EXISTS commerce_attempts_intent ON commerce_payment_attempts(intent_id);
CREATE TABLE IF NOT EXISTS commerce_refunds (
 refund_id TEXT PRIMARY KEY,
 order_id INTEGER NOT NULL REFERENCES orders(id),
 provider_refund_id TEXT UNIQUE,
 amount_paise INTEGER NOT NULL CHECK(typeof(amount_paise)='integer' AND amount_paise>0),
 state TEXT NOT NULL CHECK(state IN ('requested','pending','succeeded','failed','review')),
 reason TEXT,
 requested_at TEXT NOT NULL DEFAULT (datetime('now')),
 completed_at TEXT,
 updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS commerce_refunds_order ON commerce_refunds(order_id);
CREATE TABLE IF NOT EXISTS commerce_shipments (
 shipment_id TEXT PRIMARY KEY,
 order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
 carrier TEXT,
 tracking_number TEXT,
 state TEXT NOT NULL CHECK(state IN ('packed','shipped','delivered','exception','returned')),
 packed_at TEXT,
 shipped_at TEXT,
 delivered_at TEXT,
 updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS commerce_fulfilment_events (
 event_id TEXT PRIMARY KEY,
 order_id INTEGER NOT NULL REFERENCES orders(id),
 previous_status TEXT NOT NULL,
 next_status TEXT NOT NULL,
 event_at TEXT NOT NULL DEFAULT (datetime('now')),
 actor TEXT NOT NULL CHECK(actor IN ('owner','verified-payment','courier'))
);
CREATE INDEX IF NOT EXISTS commerce_fulfilment_order ON commerce_fulfilment_events(order_id,event_at);
-- The final payment adapter must implement reservation/expiry/reconciliation before enabling live checkout.
-- This migration intentionally does not change physical stock, existing order status or historical data.
CREATE TABLE IF NOT EXISTS commerce_stock_reservations (
 intent_id TEXT PRIMARY KEY REFERENCES commerce_intents(intent_id),
 sku TEXT NOT NULL CHECK(sku='BL-CTC-250'),
 quantity INTEGER NOT NULL CHECK(typeof(quantity)='integer' AND quantity BETWEEN 1 AND 10),
 state TEXT NOT NULL CHECK(state IN ('held','released','consumed')),
 created_at TEXT NOT NULL DEFAULT (datetime('now')),
 review_after TEXT NOT NULL,
 updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS commerce_reservations_state ON commerce_stock_reservations(sku,state);
