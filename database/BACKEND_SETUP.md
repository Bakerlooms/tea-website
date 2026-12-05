# CURRENT PAYMENT PROCESSOR DECISION

Cashfree Payments is the approved payment processor.
Integration is deferred until the final development phase.

Razorpay-specific instructions below are retained solely for
historical reference. Do not activate the old integration.

---

# Bakerlooms backend operational guide

## Safety state
- Checkout code is intentionally test-only. No live Razorpay keys are accepted. Real payments remain disabled even if the CMS payment switch is changed.
- Existing prices, shipping rates and business information remain unchanged. Do not invent prices or delivery charges. Quotes fail closed if products are unpriced or delivery is unconfigured. Only prepaid sandbox checkout is supported; COD is not implemented.
- All orders currently created by this backend are labelled `razorpay-test`. Never fulfil these orders or send them to customers.
- Only a verified `payment.captured` webhook creates an order. Browser callbacks merely poll status. Provider order IDs, payment IDs and event IDs are unique; customer, addresses, order and item records are written in an atomic D1 batch.
- The sandbox stores an opaque checkout token in sessionStorage, not an address or payment credential. Failed or abandoned checkout snapshots remain private in D1 and require a retention/reconciliation policy before launch. Do not delete a pending session without checking Razorpay first. The status endpoint returns no customer information.

## Configure sandbox when ready (not part of foundation deployment)
1. Create a Razorpay account, switch to Test Mode, create the test API key ID and secret. Do not send them to an AI or include them in Git.
2. Add a Test Mode webhook at `https://tea-website.bakerlooms.workers.dev/api/payments/razorpay`, subscribe to `payment.captured`, choose a separate random webhook secret of at least 16 characters. Enable automatic capture in the test dashboard.
3. Add Cloudflare Worker secrets using `npx.cmd --no-install wrangler secret put NAME --name tea-website`. Names: `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_TEST_ENABLED`. Keep the last value false until ready for a controlled test. Existing `IP_SALT` is required. Keep test and eventual live keys/webhook secrets separate.
4. Enter genuine prices and shipping rates, or arrange an isolated local test configuration. The store CMS `paymentsEnabled` and `onlineOrdersEnabled` switches must be true for sandbox checkout. The Worker secret `RAZORPAY_TEST_ENABLED` must be exactly `true`. Do not enable this on the public site until the owner explicitly agrees to a labelled sandbox test; use fictional contact/address data. The UI says no real money. Pay using official Razorpay test payment methods, verify the captured event, D1 order and replay behaviour.
5. After tests, set `RAZORPAY_TEST_ENABLED` to `false` to block new sessions. Keep the webhook secret until all outstanding sandbox payments are reconciled. A production-mode implementation, live KYC, separate keys, reconciliation/refunds and operational review are still required.

## Private administration (Wrangler authentication required)
Run from the project directory:
- `python tools/bakerlooms-admin.py summary` — aggregate counts; safe to share.
- `python tools/bakerlooms-admin.py orders` — list order references/statuses/mode.
- `python tools/bakerlooms-admin.py find "BL-..."` — search by order number, name, email, phone or pincode. Private output.
- `python tools/bakerlooms-admin.py contacts` — read contact enquiries; private output.
- `python tools/bakerlooms-admin.py pending` — inspect unsent enquiries; private output.
- `python tools/bakerlooms-admin.py mark-contact 1 read` — confirm and mark contact status.
- `python tools/bakerlooms-admin.py advance-test BL-XXXXXXXXXX packed` — confirm and test a sandbox fulfilment transition. Never dispatch a sandbox order.
- `python tools/bakerlooms-admin.py backup` — export D1 to a private directory outside Git. Encrypt and protect backups; do not upload customer data to chat.

## Free owner email notifications
The `cloudflare` provider is prepared in code but not activated. Destination `quality@bakerlooms.com` was verified by the owner. No paid email service, Zoho SMTP password or DNS changes are needed for this code update. At domain migration, verify a sending domain (proposed `send.bakerlooms.com`), add a Cloudflare `send_email` binding named `BAKERLOOMS_MAIL` restricted to the verified recipient and approved sender; set `EMAIL_PROVIDER=cloudflare` and `CONTACT_FROM=notifications@send.bakerlooms.com` through the appropriate Worker configuration. Check the exact Cloudflare configuration schema then. Never replace Zoho MX records. The free plan only sends to verified destinations; customer email notifications require a separate compliant solution or manual correspondence. Existing unsent contacts remain stored. Automated retries are not activated; use the private administration list until a reliable sending workflow is available.

## Before launch
Turnstile, payment reconciliation and refund handling, live payment implementation, inventory/stock operations, customer order confirmation delivery, private administration access model, data-retention policy, security/performance audit, legal/business details, domain migration and cinematic media remain outstanding. No real payments or DNS changes were made by this batch.

## Revised retail-only model
The 5 kg SKU is retired. Bulk orders are enquiries, not cart items. Old schema fields remain for history; new retail orders do not require packaging acknowledgement. Owner console: `python tools/bakerlooms-owner.py` (private loopback, read-only).

## Private Business Console (current)

Run `python -X utf8 tools/bakerlooms-owner.py` from the project directory. All displayed dates and exports are IST; D1 remains UTC. Use enquiry ID links to see complete messages and explicitly confirm new/read/replied/closed status changes. Order references show read-only details. Filter by local dates and search fields; CSV exports are private and limited to 1,000 records. No email retry or fulfilment action enabled yet. Offline regression: `python -X utf8 tools/test-owner-console.py`. The older read-only-only console description above is superseded for enquiry status changes only.

## 2026-12-05T18:45:30 - Private physical stock ledger

See docs/INVENTORY_LEDGER.md. Migration 006 introduces manual physical count and stock movements for retail packets. Do not use the ledger as a reservation or payment reconciliation; Cashfree remains deferred.
