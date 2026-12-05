import { settings } from './settings';

export type WeightSlab = { uptoGrams: number; addCharge: number };

export type ShippingRule = {
  label: string;
  matchType: 'exact' | 'prefix' | 'range';
  values: string[];
  rangeFrom: number | null;
  rangeTo: number | null;
  baseCharge: number;
  extraCharge: number;
  deliveryEstimate: string;
  codAvailable: boolean;
  enabled: boolean;
};

const mods = import.meta.glob('/src/content/shipping/*.json', { eager: true });

function rawShipping(): any {
  const values = Object.values(mods) as any[];
  if (!values.length) return {};
  const mod = values[0];
  return mod?.default ?? mod ?? {};
}

function s(v: any, fallback = ''): string { return typeof v === 'string' && v.length ? v : fallback; }
function b(v: any, fallback = false): boolean { return typeof v === 'boolean' ? v : fallback; }
function i(v: any, fallback = 0): number { const n = Number(v); return Number.isFinite(n) ? n : fallback; }
function iOrNull(v: any): number | null { if (v === null || v === undefined || v === '') return null; const n = Number(v); return Number.isFinite(n) ? n : null; }

function splitValues(v: any): string[] {
  if (typeof v !== 'string') return [];
  return v.split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean);
}

const raw = rawShipping();

export const shipping = {
  mode: (['flat', 'pincode', 'courier'].includes(raw.mode) ? raw.mode : 'pincode') as 'flat' | 'pincode' | 'courier',
  chargeLabel: s(raw.chargeLabel, 'Shipping charges'),
  freeAbove: iOrNull(raw.freeAbove),
  flatRate: iOrNull(raw.flatRate),
  rules: (Array.isArray(raw.rules) ? raw.rules : [])
    .map((r: any): ShippingRule => ({
      label: s(r?.label),
      matchType: (['exact', 'prefix', 'range'].includes(r?.matchType) ? r.matchType : 'prefix'),
      values: splitValues(r?.values),
      rangeFrom: iOrNull(r?.rangeFrom),
      rangeTo: iOrNull(r?.rangeTo),
      baseCharge: i(r?.baseCharge, 0),
      extraCharge: i(r?.extraCharge, 0),
      deliveryEstimate: s(r?.deliveryEstimate),
      codAvailable: b(r?.codAvailable, false),
      enabled: b(r?.enabled, true),
    }))
    .filter((r: ShippingRule) => r.enabled),
  weightSlabs: (Array.isArray(raw.weightSlabs) ? raw.weightSlabs : [])
    .map((w: any): WeightSlab => ({ uptoGrams: i(w?.uptoGrams, 0), addCharge: i(w?.addCharge, 0) }))
    .filter((w: WeightSlab) => w.uptoGrams > 0)
    .sort((a: WeightSlab, c: WeightSlab) => a.uptoGrams - c.uptoGrams),
  overweightAddCharge: i(raw.overweightAddCharge, 0),
  allowUnlistedPincodes: b(raw.allowUnlistedPincodes, false),
  defaultBaseCharge: i(raw.defaultBaseCharge, 0),
  defaultExtraCharge: i(raw.defaultExtraCharge, 0),
  defaultEstimate: s(raw.defaultEstimate),
  defaultCod: b(raw.defaultCod, false),
  unservicedMessage: s(raw.unservicedMessage, 'We do not deliver to this pincode yet.'),
  codEnabled: b(raw.codEnabled, false),
  codFee: iOrNull(raw.codFee),
  courierProvider: s(raw.courierProvider),
  courierFallbackToTable: b(raw.courierFallbackToTable, true),
  courierPendingMessage: s(raw.courierPendingMessage, 'Shipping is calculated at checkout.'),
  checkerHeading: s(raw.checkerHeading, 'Check delivery to your pincode'),
  checkerButtonLabel: s(raw.checkerButtonLabel, 'Check'),
  pickupAvailable: b(raw.pickupAvailable, false),
  pickupNote: s(raw.pickupNote),
  dispatchNote: s(raw.dispatchNote),
};

export function shippingConfigured(): boolean {
  if (shipping.mode === 'courier') return false; // No courier integration yet.
  if (shipping.mode === 'flat') return shipping.flatRate !== null && shipping.flatRate >= 0;
  return shipping.rules.length > 0 || shipping.allowUnlistedPincodes;
}

function weightAddition(grams: number): number {
  const slabs = shipping.weightSlabs;
  if (!slabs.length) return 0;
  for (const slab of slabs) {
    if (grams <= slab.uptoGrams) return slab.addCharge;
  }
  return shipping.overweightAddCharge;
}

export function matchRule(pincode: string): ShippingRule | null {
  const pin = String(pincode).trim();
  if (!/^\d{6}$/.test(pin)) return null;
  const num = Number(pin);
  for (const rule of shipping.rules) {
    if (rule.matchType === 'exact' && rule.values.includes(pin)) return rule;
    if (rule.matchType === 'prefix' && rule.values.some((v) => pin.startsWith(v))) return rule;
    if (rule.matchType === 'range' && rule.rangeFrom !== null && rule.rangeTo !== null) {
      if (num >= rule.rangeFrom && num <= rule.rangeTo) return rule;
    }
  }
  return null;
}

export type ShippingQuote = {
  serviceable: boolean;
  charge: number;
  freeApplied: boolean;
  estimate: string;
  codAvailable: boolean;
  message: string;
};

export function quoteShipping(pincode: string, grams: number, orderValue: number): ShippingQuote {
  if (!/^[1-9]\d{5}$/.test(String(pincode).trim()) || !Number.isFinite(grams) || grams < 0 || !Number.isFinite(orderValue) || orderValue < 0 || !shippingConfigured()) {
    return { serviceable: false, charge: 0, freeApplied: false, estimate: '', codAvailable: false, message: shipping.courierPendingMessage };
  }
  const freeApplied = shipping.freeAbove !== null && shipping.freeAbove > 0 && orderValue >= shipping.freeAbove;

  if (shipping.mode === 'flat') {
    const total = (shipping.flatRate ?? 0) + weightAddition(grams);
    return { serviceable: true, charge: freeApplied ? 0 : total, freeApplied, estimate: shipping.defaultEstimate, codAvailable: shipping.codEnabled && shipping.defaultCod, message: '' };
  }

  const rule = matchRule(pincode);
  if (!rule) {
    if (!shipping.allowUnlistedPincodes) {
      return { serviceable: false, charge: 0, freeApplied: false, estimate: '', codAvailable: false, message: shipping.unservicedMessage };
    }
    const total = shipping.defaultBaseCharge + shipping.defaultExtraCharge + weightAddition(grams);
    return { serviceable: true, charge: freeApplied ? 0 : total, freeApplied, estimate: shipping.defaultEstimate, codAvailable: shipping.codEnabled && shipping.defaultCod, message: '' };
  }

  const total = rule.baseCharge + rule.extraCharge + weightAddition(grams);
  return { serviceable: true, charge: freeApplied ? 0 : total, freeApplied, estimate: rule.deliveryEstimate, codAvailable: shipping.codEnabled && rule.codAvailable, message: '' };
}

function chargeLadder(base: number): { uptoGrams: number; total: number }[] {
  const slabs = shipping.weightSlabs;
  if (!slabs.length) return [{ uptoGrams: 0, total: base }];
  return slabs.map((slab) => ({ uptoGrams: slab.uptoGrams, total: base + slab.addCharge }));
}

export function shippingRatesPayload() {
  return {
    mode: shippingConfigured() ? shipping.mode : "pending",
    currency: settings.currencySymbol,
    chargeLabel: shipping.chargeLabel,
    freeAbove: shipping.freeAbove,
    codEnabled: shipping.codEnabled,
    pendingMessage: shipping.courierPendingMessage,
    unservicedMessage: shipping.unservicedMessage,
    flat: shipping.mode === 'flat'
      ? { charges: chargeLadder(shipping.flatRate ?? 0), overweightTotal: (shipping.flatRate ?? 0) + shipping.overweightAddCharge }
      : null,
    rules: shipping.rules.map((rule) => ({
      matchType: rule.matchType,
      values: rule.values,
      from: rule.rangeFrom,
      to: rule.rangeTo,
      estimate: rule.deliveryEstimate,
      cod: shipping.codEnabled && rule.codAvailable,
      charges: chargeLadder(rule.baseCharge + rule.extraCharge),
      overweightTotal: rule.baseCharge + rule.extraCharge + shipping.overweightAddCharge,
    })),
    fallback: {
      allowed: shipping.allowUnlistedPincodes,
      estimate: shipping.defaultEstimate,
      cod: shipping.codEnabled && shipping.defaultCod,
      charges: chargeLadder(shipping.defaultBaseCharge + shipping.defaultExtraCharge),
      overweightTotal: shipping.defaultBaseCharge + shipping.defaultExtraCharge + shipping.overweightAddCharge,
    },
  };
}