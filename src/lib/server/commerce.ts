import { boundedCommerceJson } from './commerce-request-json.mjs';
import { getAllProducts } from '../products';
import { settings } from '../settings';
import { shipping, quoteShipping, matchRule } from '../shipping';
import { quoteItems, pincode, paise, fail, record, ShopError, customerDetails, orderNumber, capturedPayment, validWebhook } from './commerce-core.mjs';
import { clientIp, hashIp } from './hash';
export const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), {status, headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'}});
export async function safeBody(request: Request, max = 16384): Promise<Uint8Array> {
  if (Number(request.headers.get('content-length') || 0) > max) fail(413,'too-large','Request too large.');
  const reader = request.body?.getReader();
  if (!reader) fail(400,'body','Missing request body.');
  const chunks: Uint8Array[] = []; let size = 0;
  try { while (true) { const {done,value} = await reader!.read(); if (done) break; size += value.length; if (size > max) { await reader!.cancel(); fail(413,'too-large','Request too large.'); } chunks.push(value); } } finally { reader!.releaseLock(); }
  const out = new Uint8Array(size); let offset = 0; for (const chunk of chunks) { out.set(chunk,offset); offset += chunk.length; } return out;
}
export async function browserBody(request: Request): Promise<any> {
  if (request.headers.get('sec-fetch-site') === 'cross-site' || request.headers.get('origin') !== new URL(request.url).origin) fail(403,'origin','Request blocked.');
  if (request.headers.get('content-encoding') && request.headers.get('content-encoding')?.toLowerCase() !== 'identity') fail(415,'content-type','Unsupported encoding.');
  if (request.headers.get('content-type')?.split(';',1)[0].trim().toLowerCase() !== 'application/json') fail(415,'content-type','JSON required.');
  const bytes = await safeBody(request); let data: any;
  try { data = boundedCommerceJson(new TextDecoder('utf-8',{fatal:true}).decode(bytes)); } catch { fail(400,'json','Invalid JSON.'); }
  if (!record(data)) fail(400,'json','Expected a JSON object.'); return data;
}
export function apiError(error: unknown) {
  if (error instanceof ShopError) return json({ok:false,code:error.code,message:error.message},error.status);
  // Do not log customer addresses, tokens, credentials or raw provider errors.
  console.error('Bakerlooms commerce request failed'); return json({ok:false,code:'server-error',message:'Unable to complete this request. Please try later.'},500);
}
export function sandboxReady(_env: any) {
  return false; // Cashfree only, deferred until the final phase.
}
export function makeQuote(raw: any) {
  const q = quoteItems(raw.items,getAllProducts(),settings.onlineOrdersEnabled);
  const pin = pincode(raw.pincode);
  const rate = quoteShipping(pin,q.grams,q.subtotalPaise/100);
  if (!rate.serviceable) return {...q,pincode:pin,serviceable:false,shippingPaise:null,totalPaise:null,estimate:'',message:rate.message};
  // Reconstruct the private base/extra split from the same configured rate and weight rule.
  const rule = shipping.mode === 'pincode' ? matchRule(pin) : null;
  const base = shipping.mode === 'flat' ? shipping.flatRate : rule ? rule.baseCharge : shipping.defaultBaseCharge;
  const weight = !shipping.weightSlabs.length ? 0 : (shipping.weightSlabs.find(s=>q.grams<=s.uptoGrams)?.addCharge ?? shipping.overweightAddCharge);
  const extra = (shipping.mode === 'flat' ? 0 : rule ? rule.extraCharge : shipping.defaultExtraCharge);
  const basePaise = paise(base), extraPaise = paise(extra)+paise(weight), total = paise(rate.charge);
  if (total !== (rate.freeApplied ? 0 : basePaise+extraPaise)) fail(503,'shipping-config','Delivery configuration requires review.');
  return {...q,pincode:pin,serviceable:true,shippingPaise:total,totalPaise:q.subtotalPaise+total,estimate:rate.estimate,message:'',shippingBasePaise:rate.freeApplied?0:basePaise,shippingExtraPaise:rate.freeApplied?0:extraPaise,shippingSource:shipping.mode,shippingZone:rule?.label || ''};
}
export function publicQuote(q: any) { const {shippingBasePaise,shippingExtraPaise,shippingSource,shippingZone,...safe} = q; return safe; }
async function limit(env: any, request: Request) {
  const hash = await hashIp(clientIp(request),env.IP_SALT); const bucket = Math.floor(Date.now()/900000);
  const row = await env.DB.prepare('INSERT INTO checkout_rate_limits(ip_hash,bucket,hits) VALUES(?,?,1) ON CONFLICT(ip_hash,bucket) DO UPDATE SET hits=hits+1 RETURNING hits').bind(hash,bucket).first();
  if (!row || row.hits > 8) fail(429,'rate-limit','Too many checkout attempts. Try again later.');
}
export async function createCheckout(env: any, request: Request, raw: any) {
  if (!sandboxReady(env)) fail(503,'payments-disabled','Online payments are not enabled.');
  if (!env.DB) fail(503,'storage','Checkout storage unavailable.');
  if (raw.testAcknowledged !== true) fail(422,'test-mode','Confirm that this is a test payment. No real money is accepted.');
  const q = makeQuote(raw); if (!q.serviceable || q.totalPaise === null || q.totalPaise < 100) fail(422,'shipping','Delivery is not available for this order.');
  if (raw.expectedTotalPaise !== q.totalPaise) fail(409,'price-changed','The order total changed. Recheck your quote.');
  const customer = customerDetails(raw.customer,q.pincode);
  await limit(env,request);
  const token = crypto.randomUUID(); const snapshot = JSON.stringify({quote:q,customer,acknowledgedAt:new Date().toISOString()});
  await env.DB.prepare('INSERT INTO checkout_sessions(token,snapshot,amount_paise,mode) VALUES(?,?,?,\'test\')').bind(token,snapshot,q.totalPaise).run();
  try {
    const res = await fetch('https://api.razorpay.com/v1/orders',{method:'POST',headers:{authorization:'Basic '+btoa(env.RAZORPAY_KEY_ID+':'+env.RAZORPAY_KEY_SECRET),'content-type':'application/json'},body:JSON.stringify({amount:q.totalPaise,currency:'INR',receipt:'BL-'+token.replace(/-/g,''),partial_payment:false}),signal:AbortSignal.timeout(15000)});
    if (!res.ok) throw new Error('provider'); const order: any = await res.json();
    if (!/^order_[A-Za-z0-9]+$/.test(String(order.id)) || order.amount !== q.totalPaise || order.currency !== 'INR') throw new Error('provider-mismatch');
    await env.DB.prepare("UPDATE checkout_sessions SET provider_order_id=?,state='ready',updated_at=datetime('now') WHERE token=? AND state='creating'").bind(order.id,token).run();
    return {token,keyId:env.RAZORPAY_KEY_ID,orderId:order.id,amountPaise:q.totalPaise,currency:'INR',mode:'test'};
  } catch { try { await env.DB.prepare("UPDATE checkout_sessions SET state='failed',updated_at=datetime('now') WHERE token=? AND state='creating'").bind(token).run(); } catch {} fail(502,'provider','Could not prepare test payment. No payment has been initiated.'); }
}
function randomId() { const b = crypto.getRandomValues(new Uint8Array(6)); return b.reduce((n,x)=>n*256+x,0) || 1; }
export async function webhook(env: any, request: Request) {
  // Keep accepting previously-created sandbox payments if new checkout is switched off.
  if (typeof env.RAZORPAY_WEBHOOK_SECRET !== 'string' || env.RAZORPAY_WEBHOOK_SECRET.length < 16) fail(503,'webhook-disabled','Webhook not configured.');
  const bytes = await safeBody(request,65536);
  if (!await validWebhook(bytes,request.headers.get('x-razorpay-signature'),env.RAZORPAY_WEBHOOK_SECRET)) fail(401,'signature','Invalid signature.');
  let event: any; try { event = JSON.parse(new TextDecoder().decode(bytes)); } catch { fail(400,'json','Invalid JSON.'); }
  const p = capturedPayment(event); if (!p) return {ok:true,ignored:true};
  const eventId = request.headers.get('x-razorpay-event-id') || '';
  if (!/^[A-Za-z0-9_-]{1,150}$/.test(eventId)) fail(400,'event-id','Invalid event identifier.');
  if (!env.DB) fail(503,'storage','Storage unavailable.');
  const db = env.DB;
  const session = await db.prepare('SELECT * FROM checkout_sessions WHERE provider_order_id=? AND mode=\'test\'').bind(p.orderId).first();
  if (!session) fail(503,'unknown-order','Order is not available for reconciliation.');
  if (session.amount_paise !== p.amount) fail(422,'amount','Payment amount does not match.');
  if (session.state === 'paid') { if (session.payment_id !== p.id) fail(409,'payment-conflict','Payment conflict.'); return {ok:true,duplicate:true}; }
  if (session.state !== 'ready') fail(503,'order-state','Order not ready.');
  const {quote:q,customer:c,acknowledgedAt} = JSON.parse(session.snapshot);
  if (q.totalPaise !== p.amount || !q.serviceable) fail(503,'snapshot','Checkout snapshot mismatch.');
  const cid=randomId(), sid=randomId(), bid=randomId(), oid=randomId(), number=orderNumber();
  const stmt=(sql:string,...values:any[])=>db.prepare(sql).bind(...values);
  const address=(id:number,kind:string,a:any)=>stmt('INSERT INTO addresses(id,customer_id,kind,full_name,phone,line1,line2,city,state,pincode,country) VALUES(?,?,?,?,?,?,?,?,?,?,?)',id,cid,kind,a.name,a.phone,a.line1,a.line2,a.city,a.state,a.pincode,a.country);
  const statements=[stmt('INSERT INTO customers(id,name,email,phone) VALUES(?,?,?,?)',cid,c.name,c.email,c.phone),address(sid,'shipping',c.shipping),address(bid,'billing',c.billing),stmt(`INSERT INTO orders(id,order_number,customer_id,shipping_address_id,billing_address_id,status,currency,items_total_paise,shipping_total_paise,shipping_base_paise,shipping_extra_paise,grand_total_paise,shipping_pincode,shipping_zone_label,shipping_source,payment_provider,payment_order_id,payment_id,payment_signature_ok,paid_at) VALUES(?,?,?,?,?,'paid','INR',?,?,?,?,?,?,?,?,'razorpay-test',?,?,1,datetime('now'))`,oid,number,cid,sid,bid,q.subtotalPaise,q.shippingPaise,q.shippingBasePaise,q.shippingExtraPaise,q.totalPaise,q.pincode,q.shippingZone,q.shippingSource,p.orderId,p.id)];
  for (const item of q.items) statements.push(stmt('INSERT INTO order_items(order_id,product_slug,sku,product_name,unit_weight_grams,packaging_type,quantity,max_qty_at_purchase,unit_price_paise,line_total_paise,hsn_code,bulk_packaging_acknowledged,acknowledged_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',oid,item.slug,item.sku,item.name,item.unitWeightGrams,item.packaging,item.qty,item.maxQty,item.unitPaise,item.totalPaise,item.hsn,item.acknowledged?1:0,item.acknowledged?acknowledgedAt:null));
  statements.push(stmt("INSERT INTO payment_events(provider,event_id,event_type,order_id,signature_ok,payload,processed_at) VALUES('razorpay-test',?,'payment.captured',?,1,?,datetime('now'))",eventId,oid,JSON.stringify({paymentId:p.id,providerOrderId:p.orderId,amount:p.amount,currency:'INR'})));
  statements.push(stmt("UPDATE checkout_sessions SET state='paid',order_number=?,payment_id=?,snapshot='{}',updated_at=datetime('now') WHERE token=? AND state='ready'",number,p.id,session.token));
  try { await db.batch(statements); } catch { const existing = await db.prepare('SELECT state,payment_id FROM checkout_sessions WHERE token=?').bind(session.token).first(); if (existing?.state==='paid' && existing.payment_id===p.id) return {ok:true,duplicate:true}; throw new Error('order-transaction'); }
  return {ok:true};
}
