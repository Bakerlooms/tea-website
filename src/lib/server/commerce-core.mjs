export class ShopError extends Error {
  constructor(status, code, message) { super(message); this.status = status; this.code = code; }
}
export const fail = (status, code, message) => { throw new ShopError(status, code, message); };
export const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
export function paise(value) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > 10000000 || Math.abs(value * 100 - Math.round(value * 100)) > 0.00001) fail(503,'configuration','Pricing or delivery configuration requires review.');
  return Math.round(value * 100);
}
export function quoteItems(raw, products, storeEnabled) {
  if (!storeEnabled) fail(409,'store-closed','Online ordering is paused.');
  if (!Array.isArray(raw) || raw.length < 1 || raw.length > 10) fail(422,'cart','Select between one and ten distinct products.');
  const seen = new Set(), seenSku = new Set();
  let subtotal = 0, grams = 0;
  const items = raw.map(line => {
    if (!record(line) || typeof line.slug !== 'string' || line.slug.length > 100 || seen.has(line.slug)) fail(422,'cart','Invalid or duplicate product.');
    seen.add(line.slug);
    const p = products.find(p => p.slug === line.slug);
    if (!p || p.hidden || !p.inStock || !p.onlineOrderingEnabled) fail(409,'unavailable','A selected product is unavailable.');
    if (typeof p.sku !== 'string' || !p.sku || seenSku.has(p.sku)) fail(422,'cart','Duplicate or invalid product SKU.');
    seenSku.add(p.sku);
    if (!Number.isSafeInteger(p.minQty) || !Number.isSafeInteger(p.maxQty) || p.minQty < 1 || p.maxQty < p.minQty || p.maxQty > 100 || !Number.isSafeInteger(p.weightGrams) || p.weightGrams <= 0 || p.weightGrams > 50000) fail(503,'configuration','A product requires configuration review.');
    // Fixed upper limits preserve the agreed restrictions even if CMS data is accidentally changed.
    const cap = p.sku === 'BL-CTC-250' ? 10 : p.sku === 'BL-CTC-5KG' ? 5 : p.maxQty;
    const max = Math.min(p.maxQty, cap);
    if (!Number.isSafeInteger(line.qty) || line.qty < p.minQty || line.qty > max) fail(422,'quantity',`Quantity for ${p.name} must be ${p.minQty}–${max}.`);
    const bulk = p.requiresBulkAck || !p.branded || p.sku === 'BL-CTC-5KG';
    if (bulk && line.bulkPackagingAcknowledged !== true) fail(422,'bulk-ack','Confirm plain, non-branded packaging for the bulk pack.');
    if (typeof p.price !== 'number' || p.price <= 0) fail(409,'price-pending','A selected product does not yet have a selling price.');
    const unit = paise(p.price), total = unit * line.qty;
    subtotal += total; grams += p.weightGrams * line.qty;
    return {slug:p.slug, sku:p.sku, name:p.name, qty:line.qty, maxQty:max, unitWeightGrams:p.weightGrams, packaging:bulk?'plain':'branded', acknowledged:bulk, unitPaise:unit, totalPaise:total, hsn:p.hsnCode || ''};
  });
  if (subtotal > 100000000 || grams > 100000) fail(422,'cart-limit','Please contact us for larger orders.');
  return {items, subtotalPaise:subtotal, grams};
}
export function pincode(value) {
  if (typeof value !== 'string' || !/^[1-9]\d{5}$/.test(value.trim())) fail(422,'pincode','Enter a valid six-digit Indian pincode.');
  return value.trim();
}
function field(value, label, min, max) {
  if (typeof value !== 'string') fail(422,'address',`Enter ${label}.`);
  const text = value.trim();
  if (text.length < min || text.length > max || /[\x00-\x1f\x7f]/.test(text)) fail(422,'address',`Check ${label}.`);
  return text;
}
export function customerDetails(raw, pin) {
  if (!record(raw)) fail(422,'address','Enter your contact and delivery details.');
  const name = field(raw.name,'full name',2,80);
  const email = field(raw.email,'email',3,120).toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) fail(422,'email','Enter a valid email address.');
  const phone = field(raw.phone,'phone number',10,20).replace(/[\s()+-]/g,'');
  const mobile = phone.length === 12 && phone.startsWith('91') ? phone.slice(2) : phone;
  if (!/^[6-9]\d{9}$/.test(mobile)) fail(422,'phone','Enter a valid Indian mobile number.');
  const address = input => {
    if (!record(input)) fail(422,'address','Enter an address.');
    return { name:field(input.name ?? name,'address name',2,80), line1:field(input.line1,'address line 1',5,150), line2:field(input.line2 ?? '','address line 2',0,150), city:field(input.city,'city',2,80), state:field(input.state,'state',2,80), pincode:pincode(input.pincode), phone:mobile, country:'India' };
  };
  const shipping = address(raw.shipping);
  if (shipping.pincode !== pin) fail(422,'pincode','Delivery pincode must match your quote.');
  const billing = raw.billingSame === true ? {...shipping} : address(raw.billing);
  return {name,email,phone:mobile,shipping,billing};
}
export function orderNumber() {
  const chars = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ';
  const bytes = crypto.getRandomValues(new Uint8Array(10));
  return 'BL-' + Array.from(bytes, b => chars[b & 31]).join('');
}
export async function validWebhook(bytes, signature, secret) {
  if (typeof signature !== 'string' || !/^[0-9a-fA-F]{64}$/.test(signature) || typeof secret !== 'string' || secret.length < 16) return false;
  const key = await crypto.subtle.importKey('raw',new TextEncoder().encode(secret),{name:'HMAC',hash:'SHA-256'},false,['verify']);
  const sig = Uint8Array.from(signature.match(/../g), x=>parseInt(x,16));
  return crypto.subtle.verify('HMAC',key,sig,bytes);
}
export function capturedPayment(event) {
  if (event?.event !== 'payment.captured') return null;
  const p = event?.payload?.payment?.entity;
  if (!p || typeof p.id !== 'string' || !/^pay_[A-Za-z0-9]+$/.test(p.id) || typeof p.order_id !== 'string' || !/^order_[A-Za-z0-9]+$/.test(p.order_id) || p.status !== 'captured' || p.captured !== true || p.currency !== 'INR' || !Number.isSafeInteger(p.amount) || p.amount <= 0) fail(422,'payment-mismatch','Invalid captured payment.');
  return {id:p.id, orderId:p.order_id, amount:p.amount};
}
