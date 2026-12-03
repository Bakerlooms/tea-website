# Order number rules (for the checkout Worker, not yet built)

- Format: `BL-` followed by 10 characters from the alphabet `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`
  (no 0, O, 1, I, so numbers can be read out over the phone without mistakes). Total 13 characters.
- Generated on the server with `crypto.getRandomValues`, never in the browser.
- Generated only inside the payment webhook handler, after the Razorpay signature is verified.
  Before that, the order row has status `pending` and no order_number.
- Insert uses the UNIQUE index on `orders.order_number`. If the insert fails with a
  uniqueness error, generate a new number and retry (up to 5 times).
- Each payment event id is stored in `payment_events.event_id` (UNIQUE) so a repeated
  webhook cannot create a second order.
- The number is stored once and never edited. Status changes update `status` only.
- Customer-facing emails and the thank-you page show the order number exactly as stored.