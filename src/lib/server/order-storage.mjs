// Internal storage boundary only. No public endpoint imports this module before Cashfree integration.
import {customerDetails,orderNumber} from './commerce-core.mjs';
const require = (ok,msg) => { if(!ok) throw new Error(msg); };
const id = x => typeof x==='string' && /^[A-Za-z0-9_-]{1,128}$/.test(x);
const int = x => Number.isSafeInteger(x) && x>=0 && x<=100000000;
const modeOK = m => m==='sandbox'||m==='live';
const stmt = (db,q,...args) => db.prepare(q).bind(...args);
const first = (db,q,...args) => stmt(db,q,...args).first();
function randomId(){return crypto.getRandomValues(new Uint8Array(6)).reduce((n,x)=>n*256+x,0)||1;}
export function checkedSnapshot(q,rawCustomer){
  require(q?.serviceable===true && /^[1-9]\d{5}$/.test(q.pincode) && Array.isArray(q.items)&&q.items.length===1,'quote');
  const i=q.items[0];
  require(i.sku==='BL-CTC-250'&&i.slug==='bakerlooms-ctc-250g'&&i.packaging==='branded'&&i.unitWeightGrams===250,'retail only');
  require(int(i.qty)&&i.qty>=1&&i.qty<=10&&int(i.maxQty)&&i.maxQty>=i.qty&&i.maxQty<=10&&int(i.unitPaise)&&i.unitPaise>0&&int(i.totalPaise)&&i.totalPaise===i.qty*i.unitPaise,'items');
  require(typeof i.name==='string'&&i.name.length>0&&i.name.length<=200&&typeof i.hsn==='string'&&i.hsn.length<=32,'item details');
  require([q.subtotalPaise,q.shippingPaise,q.shippingBasePaise,q.shippingExtraPaise,q.totalPaise].every(int)&&q.subtotalPaise===i.totalPaise&&q.shippingPaise===q.shippingBasePaise+q.shippingExtraPaise&&q.totalPaise===q.subtotalPaise+q.shippingPaise&&q.totalPaise>0,'totals');
  require(['flat','pincode','courier'].includes(q.shippingSource)&&typeof q.shippingZone==='string'&&q.shippingZone.length<=150,'shipping');
  const c=customerDetails(rawCustomer,q.pincode);
  return {quote:{items:[{slug:i.slug,sku:i.sku,name:i.name,qty:i.qty,maxQty:i.maxQty,unitWeightGrams:250,packaging:'branded',unitPaise:i.unitPaise,totalPaise:i.totalPaise,hsn:i.hsn}],pincode:q.pincode,subtotalPaise:q.subtotalPaise,shippingPaise:q.shippingPaise,shippingBasePaise:q.shippingBasePaise,shippingExtraPaise:q.shippingExtraPaise,totalPaise:q.totalPaise,shippingSource:q.shippingSource,shippingZone:q.shippingZone,serviceable:true},customer:c};
}
// Call only with a freshly computed server quote. Never pass browser prices or unverified stock.
export async function stageIntent(db,mode,q,rawCustomer,expiry){
  require(mode==='sandbox','live staging disabled until verified Cashfree and inventory integration');const now=Date.now();const at=Date.parse(expiry);
  require(typeof expiry==='string'&&Number.isFinite(at)&&at>now&&at<=now+86400000,'expiry');
  const snapshot=checkedSnapshot(q,rawCustomer);const intent=crypto.randomUUID();const merchant='BL-'+intent.replaceAll('-','');
  const result=await stmt(db,'INSERT INTO commerce_intents(intent_id,mode,merchant_order_id,snapshot,amount_paise,expires_at) VALUES(?,?,?,?,?,?)',intent,mode,merchant,JSON.stringify(snapshot),q.totalPaise,new Date(at).toISOString()).run();
  require(result?.success!==false,'intent write');return {intentId:intent,merchantOrderId:merchant};
}
// Provider order creation must use its idempotency key. Ready transition is conditional.
export async function markReady(db,intent,mode,providerOrderId){
  require(modeOK(mode)&&id(providerOrderId),'provider order');
  const r=await stmt(db,"UPDATE commerce_intents SET provider_order_id=?,state='ready',updated_at=datetime('now') WHERE intent_id=? AND mode=? AND state='creating'",providerOrderId,intent,mode).run();
  if(r?.meta?.changes===1)return;
  const row=await first(db,'SELECT state,provider_order_id FROM commerce_intents WHERE intent_id=? AND mode=?',intent,mode);
  require(row?.state==='ready'&&row.provider_order_id===providerOrderId,'ready conflict');
}
// TRUST BOUNDARY: caller must verify provider signature/API and environment before constructing this object.
// This module does NOT authenticate Cashfree. No route invokes it. Live use also needs atomic inventory allocation.
export async function persistVerifiedSuccess(db,p){
  require(modeOK(p?.mode)&&id(p.merchantOrderId)&&id(p.providerOrderId)&&id(p.paymentId)&&int(p.amountPaise)&&p.amountPaise>0&&p.currency==='INR'&&p.status==='success','payment shape');
  require(p.mode==='sandbox','live finalization disabled until verified Cashfree and inventory integration');
  require(['signed-webhook','authenticated-api'].includes(p.verificationSource),'verification boundary');
  const paid=Date.parse(p.paidAt);require(typeof p.paidAt==='string'&&Number.isFinite(paid)&&paid<=Date.now()+300000,'paid time');
  const paidAt=new Date(paid).toISOString();const method=['upi','card','netbanking','wallet','paylater','emi'].includes(p.method)?p.method:'unknown';
  const s=await first(db,'SELECT * FROM commerce_intents WHERE merchant_order_id=? AND mode=?',p.merchantOrderId,p.mode);
  require(s&&s.provider_order_id===p.providerOrderId&&s.amount_paise===p.amountPaise,'intent mismatch');
  const provider='cashfree-'+p.mode;
  const existing=async()=>first(db,'SELECT order_number,payment_id,grand_total_paise FROM orders WHERE payment_provider=? AND payment_order_id=?',provider,p.providerOrderId);
  const replay=async()=>{const o=await existing();require(o?.payment_id===p.paymentId&&o.grand_total_paise===p.amountPaise,'payment conflict');return {orderNumber:o.order_number,duplicate:true};};
  if(s.state==='paid')return replay();
  require(s.state==='ready','intent not ready: reconcile privately');
  const saved=JSON.parse(s.snapshot);const {quote:q,customer:c}=checkedSnapshot(saved.quote,{...saved.customer,billingSame:false});
  require(q.totalPaise===p.amountPaise,'snapshot mismatch');
  const cid=randomId(),sid=randomId(),bid=randomId(),oid=randomId(),number=orderNumber();
  const address=(n,k,a)=>stmt(db,'INSERT INTO addresses(id,customer_id,kind,full_name,phone,line1,line2,city,state,pincode,country) VALUES(?,?,?,?,?,?,?,?,?,?,?)',n,cid,k,a.name,a.phone,a.line1,a.line2,a.city,a.state,a.pincode,a.country);
  const statements=[stmt(db,'INSERT INTO customers(id,name,email,phone) VALUES(?,?,?,?)',cid,c.name,c.email,c.phone),address(sid,'shipping',c.shipping),address(bid,'billing',c.billing),stmt(db,`INSERT INTO orders(id,order_number,customer_id,shipping_address_id,billing_address_id,status,currency,items_total_paise,shipping_total_paise,shipping_base_paise,shipping_extra_paise,grand_total_paise,shipping_pincode,shipping_zone_label,shipping_source,payment_provider,payment_order_id,payment_id,payment_signature_ok,paid_at) VALUES(?,?,?,?,?,'paid','INR',?,?,?,?,?,?,?,?,?,?,?,1,?)`,oid,number,cid,sid,bid,q.subtotalPaise,q.shippingPaise,q.shippingBasePaise,q.shippingExtraPaise,q.totalPaise,q.pincode,q.shippingZone,q.shippingSource,provider,p.providerOrderId,p.paymentId,paidAt)];
  for(const i of q.items)statements.push(stmt(db,'INSERT INTO order_items(order_id,product_slug,sku,product_name,unit_weight_grams,packaging_type,quantity,max_qty_at_purchase,unit_price_paise,line_total_paise,hsn_code) VALUES(?,?,?,?,?,?,?,?,?,?,?)',oid,i.slug,i.sku,i.name,250,'branded',i.qty,i.maxQty,i.unitPaise,i.totalPaise,i.hsn));
  statements.push(stmt(db,`INSERT INTO commerce_payment_attempts(mode,provider_payment_id,intent_id,provider_status,amount_paise,currency,method_category,provider_paid_at,verification_source) VALUES(?,?,?,'success',?,'INR',?,?,?) ON CONFLICT(mode,provider_payment_id) DO UPDATE SET intent_id=CASE WHEN commerce_payment_attempts.intent_id=excluded.intent_id AND commerce_payment_attempts.amount_paise=excluded.amount_paise THEN excluded.intent_id ELSE NULL END,provider_status='success',method_category=excluded.method_category,provider_paid_at=excluded.provider_paid_at,verification_source=excluded.verification_source,updated_at=datetime('now')`,p.mode,p.paymentId,s.intent_id,p.amountPaise,method,paidAt,p.verificationSource));
  statements.push(stmt(db,"INSERT INTO payment_events(provider,event_id,event_type,order_id,signature_ok,payload,processed_at) VALUES(?,?,'payment.success',?,1,?,datetime('now'))",provider,provider+':'+p.paymentId,oid,JSON.stringify({providerOrderId:p.providerOrderId,paymentId:p.paymentId,amountPaise:p.amountPaise,currency:'INR',verificationSource:p.verificationSource})));
  statements.push(stmt(db,"INSERT INTO commerce_fulfilment_events(event_id,order_id,previous_status,next_status,actor) VALUES(?,?,'pending','paid','verified-payment')",crypto.randomUUID(),oid));
  // Guard state transition in the same atomic batch. Constraint failure if state changed concurrently.
  statements.push(stmt(db,"UPDATE commerce_intents SET state='paid',order_id=CASE WHEN state='ready' THEN ? ELSE order_id END,snapshot='{}',updated_at=datetime('now') WHERE intent_id=?",oid,s.intent_id));
  try{const results=await db.batch(statements);require(Array.isArray(results)&&results.every(r=>r.success!==false),'batch failed');}catch(err){const o=await existing();if(o)return replay();throw err;}
  return {orderNumber:number,duplicate:false};
}
// Read-only calculation for final integration. A reservation is never released solely on local expiry:
// a payment can complete late. The adapter must reconcile with Cashfree before releasing/consuming it.
export async function availableStock(db){
  const row=await first(db,"SELECT (SELECT after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1) AS counted, (SELECT COALESCE(SUM(quantity),0) FROM commerce_stock_reservations WHERE sku='BL-CTC-250' AND state='held') AS held");
  return {counted:row?.counted??null,held:row?.held??0,available:row?.counted==null?null:Math.max(0,row.counted-row.held)};
}

// Internal verified provider status recording; never accepts a browser-supplied status.
export async function recordVerifiedAttempt(db,p){
  require(p?.mode==='sandbox'&&id(p.merchantOrderId)&&id(p.providerOrderId)&&id(p.paymentId)&&int(p.amountPaise)&&p.amountPaise>0&&p.currency==='INR','payment attempt');
  require(['pending','failed','cancelled','review'].includes(p.status)&&['signed-webhook','authenticated-api'].includes(p.verificationSource),'non-success verification');
  const s=await first(db,'SELECT intent_id,provider_order_id,amount_paise FROM commerce_intents WHERE merchant_order_id=? AND mode=?',p.merchantOrderId,p.mode);
  require(s&&s.provider_order_id===p.providerOrderId&&s.amount_paise===p.amountPaise,'intent mismatch');
  const prior=await first(db,'SELECT intent_id,amount_paise,provider_status FROM commerce_payment_attempts WHERE mode=? AND provider_payment_id=?',p.mode,p.paymentId);
  if(prior){require(prior.intent_id===s.intent_id&&prior.amount_paise===p.amountPaise,'payment conflict');if(prior.provider_status==='success')return;}
  await stmt(db,`INSERT INTO commerce_payment_attempts(mode,provider_payment_id,intent_id,provider_status,amount_paise,currency,verification_source) VALUES(?,?,?,?,?,'INR',?) ON CONFLICT(mode,provider_payment_id) DO UPDATE SET provider_status=excluded.provider_status,verification_source=excluded.verification_source,updated_at=datetime('now') WHERE commerce_payment_attempts.intent_id=excluded.intent_id AND commerce_payment_attempts.amount_paise=excluded.amount_paise AND commerce_payment_attempts.provider_status<>'success'`,p.mode,p.paymentId,s.intent_id,p.status,p.amountPaise,p.verificationSource).run();
}
