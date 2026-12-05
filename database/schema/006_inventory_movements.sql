-- Additive manual counted-stock ledger. No payment or checkout integration.
CREATE TABLE IF NOT EXISTS inventory_movements (
  movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
  operation_id TEXT NOT NULL UNIQUE CHECK(length(operation_id)=32),
  sku TEXT NOT NULL CHECK(sku='BL-CTC-250'),
  previous_sequence INTEGER NOT NULL CHECK(previous_sequence>=0),
  reason TEXT NOT NULL CHECK(reason IN ('count','receipt','offline_sale','damage','other_removal')),
  quantity INTEGER NOT NULL CHECK(typeof(quantity)='integer' AND quantity BETWEEN 0 AND 1000000),
  before_units INTEGER NOT NULL CHECK(typeof(before_units)='integer' AND before_units BETWEEN 0 AND 1000000),
  after_units INTEGER NOT NULL CHECK(typeof(after_units)='integer' AND after_units BETWEEN 0 AND 1000000),
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(sku,previous_sequence),
  CHECK(previous_sequence>0 OR (reason='count' AND before_units=0)),
  CHECK(reason='count' OR quantity>0),
  CHECK(after_units=CASE reason WHEN 'count' THEN quantity WHEN 'receipt' THEN before_units+quantity ELSE before_units-quantity END)
);
CREATE INDEX IF NOT EXISTS inventory_movements_sku_seq ON inventory_movements(sku,movement_id DESC);
