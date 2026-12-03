-- Bakerlooms orders schema. Not applied yet. Applied when the D1 database is created.
-- No customer accounts and no passwords. Customers are identified by their details only.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS customers (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  name            TEXT NOT NULL,
  email           TEXT NOT NULL,
  phone           TEXT NOT NULL,
  created_at      TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_customers_email ON customers (email);
CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers (phone);
CREATE INDEX IF NOT EXISTS idx_customers_name  ON customers (name);

CREATE TABLE IF NOT EXISTS addresses (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  customer_id     INTEGER NOT NULL REFERENCES customers (id),
  kind            TEXT NOT NULL CHECK (kind IN ('shipping','billing')),
  full_name       TEXT NOT NULL,
  phone           TEXT NOT NULL,
  line1           TEXT NOT NULL,
  line2           TEXT,
  landmark        TEXT,
  city            TEXT NOT NULL,
  state           TEXT NOT NULL,
  pincode         TEXT NOT NULL,
  country         TEXT NOT NULL DEFAULT 'India',
  created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_addresses_customer ON addresses (customer_id);
CREATE INDEX IF NOT EXISTS idx_addresses_pincode  ON addresses (pincode);

-- order_number is the public order id. Generated on the server, at least 10 characters,
-- unique, never reused, and only created after a payment webhook is verified.
CREATE TABLE IF NOT EXISTS orders (
  id                      INTEGER PRIMARY KEY AUTOINCREMENT,
  order_number            TEXT NOT NULL UNIQUE,
  customer_id             INTEGER NOT NULL REFERENCES customers (id),
  shipping_address_id     INTEGER NOT NULL REFERENCES addresses (id),
  billing_address_id      INTEGER NOT NULL REFERENCES addresses (id),
  status                  TEXT NOT NULL DEFAULT 'pending'
                          CHECK (status IN ('pending','paid','packed','shipped','delivered','cancelled','failed')),
  currency                TEXT NOT NULL DEFAULT 'INR',
  items_total_paise       INTEGER NOT NULL,
  shipping_total_paise    INTEGER NOT NULL DEFAULT 0,
  shipping_base_paise     INTEGER NOT NULL DEFAULT 0,
  shipping_extra_paise    INTEGER NOT NULL DEFAULT 0,
  cod_fee_paise           INTEGER NOT NULL DEFAULT 0,
  discount_paise          INTEGER NOT NULL DEFAULT 0,
  grand_total_paise       INTEGER NOT NULL,
  shipping_pincode        TEXT NOT NULL,
  shipping_zone_label     TEXT,
  shipping_source         TEXT CHECK (shipping_source IN ('flat','pincode','courier')),
  payment_provider        TEXT,
  payment_order_id        TEXT,
  payment_id              TEXT,
  payment_signature_ok    INTEGER NOT NULL DEFAULT 0,
  paid_at                 TEXT,
  customer_note           TEXT,
  internal_note           TEXT,
  created_at              TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at              TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_number   ON orders (order_number);
CREATE INDEX IF NOT EXISTS idx_orders_customer        ON orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status          ON orders (status);
CREATE INDEX IF NOT EXISTS idx_orders_payment_id      ON orders (payment_id);
CREATE INDEX IF NOT EXISTS idx_orders_created         ON orders (created_at);

CREATE TABLE IF NOT EXISTS order_items (
  id                          INTEGER PRIMARY KEY AUTOINCREMENT,
  order_id                    INTEGER NOT NULL REFERENCES orders (id),
  product_slug                TEXT NOT NULL,
  sku                         TEXT NOT NULL,
  product_name                TEXT NOT NULL,
  unit_weight_grams           INTEGER NOT NULL,
  packaging_type              TEXT NOT NULL CHECK (packaging_type IN ('branded','plain')),
  quantity                    INTEGER NOT NULL CHECK (quantity > 0),
  max_qty_at_purchase         INTEGER NOT NULL,
  unit_price_paise            INTEGER NOT NULL,
  line_total_paise            INTEGER NOT NULL,
  hsn_code                    TEXT,
  bulk_packaging_acknowledged INTEGER NOT NULL DEFAULT 0,
  acknowledged_at             TEXT
);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items (order_id);
CREATE INDEX IF NOT EXISTS idx_items_sku   ON order_items (sku);

CREATE TABLE IF NOT EXISTS payment_events (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  provider        TEXT NOT NULL,
  event_id        TEXT NOT NULL UNIQUE,
  event_type      TEXT NOT NULL,
  order_id        INTEGER REFERENCES orders (id),
  signature_ok    INTEGER NOT NULL DEFAULT 0,
  payload         TEXT NOT NULL,
  received_at     TEXT NOT NULL DEFAULT (datetime('now')),
  processed_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_order ON payment_events (order_id);

CREATE TABLE IF NOT EXISTS contact_requests (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  name            TEXT NOT NULL,
  email           TEXT NOT NULL,
  phone           TEXT,
  subject         TEXT,
  message         TEXT NOT NULL,
  ip_hash         TEXT,
  emailed         INTEGER NOT NULL DEFAULT 0,
  created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_contact_email   ON contact_requests (email);
CREATE INDEX IF NOT EXISTS idx_contact_created ON contact_requests (created_at);

-- One row per order with the customer and address details joined,
-- so searching by name, email, phone, pincode or order number returns everything.
CREATE VIEW IF NOT EXISTS order_lookup AS
SELECT
  o.order_number,
  o.status,
  o.created_at,
  o.paid_at,
  o.grand_total_paise,
  o.items_total_paise,
  o.shipping_total_paise,
  c.id            AS customer_id,
  c.name          AS customer_name,
  c.email         AS customer_email,
  c.phone         AS customer_phone,
  s.full_name     AS ship_name,
  s.phone         AS ship_phone,
  s.line1         AS ship_line1,
  s.line2         AS ship_line2,
  s.landmark      AS ship_landmark,
  s.city          AS ship_city,
  s.state         AS ship_state,
  s.pincode       AS ship_pincode,
  b.full_name     AS bill_name,
  b.line1         AS bill_line1,
  b.line2         AS bill_line2,
  b.city          AS bill_city,
  b.state         AS bill_state,
  b.pincode       AS bill_pincode,
  o.payment_provider,
  o.payment_id,
  (SELECT group_concat(oi.quantity || ' x ' || oi.product_name, '; ')
     FROM order_items oi WHERE oi.order_id = o.id) AS items_summary
FROM orders o
JOIN customers c ON c.id = o.customer_id
JOIN addresses s ON s.id = o.shipping_address_id
JOIN addresses b ON b.id = o.billing_address_id;

-- Example searches (any one detail returns the full order):
--   SELECT * FROM order_lookup WHERE order_number = 'BL-7K3M9X2QW4';
--   SELECT * FROM order_lookup WHERE customer_email = 'someone@example.com';
--   SELECT * FROM order_lookup WHERE customer_phone LIKE '%98765%';
--   SELECT * FROM order_lookup WHERE customer_name LIKE '%Sharma%';
--   SELECT * FROM order_lookup WHERE ship_pincode = '560001';