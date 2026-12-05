"""Private read-only commercial administration. No provider calls and no mutations."""
import re
TABLES=('commerce_intents','commerce_payment_attempts','commerce_refunds','commerce_shipments','commerce_fulfilment_events','commerce_stock_reservations')
REF=re.compile(r'BL-[2-9A-HJ-NP-Z]{10}')
def available(query):
    names={r['name'] for r in query("SELECT name FROM sqlite_master WHERE type='table' AND name IN ("+','.join("'"+s+"'" for s in TABLES)+")")}
    return set(TABLES)<=names

def page(query,table):
    if not available(query):return '<p>Order operations tables are not installed. Review the migration status.</p>'
    out='<p>Private commerce records. Live checkout is disabled. Sandbox and live records are kept distinct. Do not fulfil sandbox orders. All displayed times are IST.</p>'
    parts=[('Orders by provider and status',"SELECT COALESCE(payment_provider,'unassigned') AS provider,status,COUNT(*) AS orders,SUM(grand_total_paise) AS total_paise FROM orders GROUP BY payment_provider,status ORDER BY provider,status"),('Checkout intents by environment and state','SELECT mode,state,COUNT(*) AS intents,SUM(amount_paise) AS amount_paise FROM commerce_intents GROUP BY mode,state ORDER BY mode,state'),('Payment attempts by environment and status','SELECT mode,provider_status,method_category,COUNT(*) AS attempts,SUM(amount_paise) AS amount_paise FROM commerce_payment_attempts GROUP BY mode,provider_status,method_category ORDER BY mode,provider_status'),('Refunds by provider and state','SELECT o.payment_provider,r.state,COUNT(*) AS refunds,SUM(r.amount_paise) AS amount_paise FROM commerce_refunds r JOIN orders o ON o.id=r.order_id GROUP BY o.payment_provider,r.state'),('Fulfilment queue (verified live only)',"SELECT order_number,status,paid_at,grand_total_paise,shipping_pincode FROM orders WHERE payment_provider='cashfree-live' AND payment_signature_ok=1 AND status IN ('paid','packed','shipped') ORDER BY paid_at DESC LIMIT 50"),('Counted and held stock',"SELECT (SELECT after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1) AS counted_units,(SELECT COALESCE(SUM(quantity),0) FROM commerce_stock_reservations WHERE state='held' AND sku='BL-CTC-250') AS held_units")]
    for title,sql in parts:out+='<h3>'+title+'</h3>'+table(query(sql))
    return out+'<p>Refund dispatch, live stock allocation, courier updates, and payment reconciliation remain disabled until the final Cashfree acceptance.</p>'

def order_details(query,table,ref):
    if not REF.fullmatch(ref):raise ValueError('Invalid order reference')
    if not available(query):return '<p>Additional commerce tables not installed.</p>'
    predicate=" WHERE o.order_number='"+ref+"'"
    out=''
    for title,sql in [('Line items','SELECT i.product_name,i.sku,i.quantity,i.unit_weight_grams,i.unit_price_paise,i.line_total_paise,i.hsn_code FROM order_items i JOIN orders o ON o.id=i.order_id'+predicate),('Payment attempts','SELECT a.mode,a.provider_payment_id,a.provider_status,a.amount_paise,a.currency,a.method_category,a.provider_paid_at,a.received_at,a.verification_source FROM commerce_payment_attempts a JOIN commerce_intents c ON c.intent_id=a.intent_id JOIN orders o ON o.id=c.order_id'+predicate),('Refunds','SELECT r.refund_id,r.provider_refund_id,r.amount_paise,r.state,r.reason,r.requested_at,r.completed_at FROM commerce_refunds r JOIN orders o ON o.id=r.order_id'+predicate),('Shipment','SELECT s.carrier,s.tracking_number,s.state,s.packed_at,s.shipped_at,s.delivered_at FROM commerce_shipments s JOIN orders o ON o.id=s.order_id'+predicate),('Fulfilment history','SELECT f.previous_status,f.next_status,f.actor,f.event_at FROM commerce_fulfilment_events f JOIN orders o ON o.id=f.order_id'+predicate+' ORDER BY f.event_at DESC LIMIT 100')]:
        out+='<h3>'+title+'</h3>'+table(query(sql),True)
    return out
