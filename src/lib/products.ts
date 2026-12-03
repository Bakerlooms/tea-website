import { settings, type MarketplaceLink } from './settings';

export type GalleryImage = { asset: string | null; alt: string };
export type SpecRow = { label: string; value: string };
export type Faq = { question: string; answer: string };

export type Product = {
  slug: string;
  name: string;
  sku: string;
  brand: string;
  order: number;
  hidden: boolean;
  inStock: boolean;
  onlineOrderingEnabled: boolean;
  badge: string;
  shortDescription: string;
  longDescription: string;
  features: string[];
  price: number | null;
  mrp: number | null;
  priceNote: string;
  minQty: number;
  maxQty: number;
  weightGrams: number;
  netQuantityLabel: string;
  packType: string;
  branded: boolean;
  requiresBulkAck: boolean;
  packagingNote: string;
  image: string | null;
  imageAlt: string;
  gallery: GalleryImage[];
  ingredients: string;
  shelfLife: string;
  storageInstructions: string;
  countryOfOrigin: string;
  fssaiNumber: string;
  manufacturerDetails: string;
  hsnCode: string;
  brewingInstructions: string;
  tastingNotes: string;
  bestFor: string;
  specifications: SpecRow[];
  faqs: Faq[];
  useDefaultMarketplaces: boolean;
  marketplaceLinks: MarketplaceLink[];
  seoTitle: string;
  seoDescription: string;
  seoImage: string | null;
  searchKeywords: string[];
  noindex: boolean;
  relatedProducts: string[];
};

const modules = import.meta.glob('/src/content/products/**/*.json', { eager: true });

function slugFromPath(path: string): string {
  const parts = path.split('/');
  const file = parts[parts.length - 1].replace(/\.json$/, '');
  return file === 'index' ? parts[parts.length - 2] : file;
}

function s(v: any, fallback = ''): string {
  return typeof v === 'string' && v.length ? v : fallback;
}
function b(v: any, fallback = false): boolean {
  return typeof v === 'boolean' ? v : fallback;
}
function n(v: any): number | null {
  return v === null || v === undefined || v === '' ? null : Number(v);
}

function marketplaceList(v: any): MarketplaceLink[] {
  if (!Array.isArray(v)) return [];
  return v
    .map((m: any) => ({
      name: s(m?.name),
      url: s(m?.url),
      logo: m?.logo ?? null,
      logoAlt: s(m?.logoAlt, s(m?.name)),
      note: s(m?.note),
      enabled: b(m?.enabled, true),
    }))
    .filter((m) => m.enabled && m.name && m.url);
}

export function getAllProducts(): Product[] {
  const seen = new Set<string>();
  const list: Product[] = [];
  for (const [path, mod] of Object.entries(modules)) {
    const raw: any = (mod as any).default ?? mod;
    if (!raw || typeof raw.sku !== 'string') continue;
    const slug = slugFromPath(path);
    if (seen.has(slug)) continue;
    seen.add(slug);
    list.push({
      slug,
      name: s(raw.name, slug),
      sku: raw.sku,
      brand: s(raw.brand, 'Bakerlooms'),
      order: Number(raw.order ?? 99),
      hidden: b(raw.hidden, false),
      inStock: b(raw.inStock, true),
      onlineOrderingEnabled: b(raw.onlineOrderingEnabled, true),
      badge: s(raw.badge),
      shortDescription: s(raw.shortDescription),
      longDescription: s(raw.longDescription),
      features: Array.isArray(raw.features) ? raw.features.filter(Boolean) : [],
      price: n(raw.price),
      mrp: n(raw.mrp),
      priceNote: s(raw.priceNote),
      minQty: Math.max(1, Number(raw.minQty ?? 1)),
      maxQty: Math.max(1, Number(raw.maxQty ?? 1)),
      weightGrams: Number(raw.weightGrams ?? 0),
      netQuantityLabel: s(raw.netQuantityLabel),
      packType: s(raw.packType),
      branded: b(raw.branded, true),
      requiresBulkAck: b(raw.requiresBulkAck, false),
      packagingNote: s(raw.packagingNote),
      image: raw.image ?? null,
      imageAlt: s(raw.imageAlt),
      gallery: (Array.isArray(raw.gallery) ? raw.gallery : [])
        .map((g: any) => ({ asset: g?.asset ?? null, alt: s(g?.alt) }))
        .filter((g: GalleryImage) => g.asset),
      ingredients: s(raw.ingredients),
      shelfLife: s(raw.shelfLife),
      storageInstructions: s(raw.storageInstructions),
      countryOfOrigin: s(raw.countryOfOrigin, 'India'),
      fssaiNumber: s(raw.fssaiNumber),
      manufacturerDetails: s(raw.manufacturerDetails),
      hsnCode: s(raw.hsnCode),
      brewingInstructions: s(raw.brewingInstructions),
      tastingNotes: s(raw.tastingNotes),
      bestFor: s(raw.bestFor),
      specifications: (Array.isArray(raw.specifications) ? raw.specifications : [])
        .map((r: any) => ({ label: s(r?.label), value: s(r?.value) }))
        .filter((r: SpecRow) => r.label && r.value),
      faqs: (Array.isArray(raw.faqs) ? raw.faqs : [])
        .map((f: any) => ({ question: s(f?.question), answer: s(f?.answer) }))
        .filter((f: Faq) => f.question && f.answer),
      useDefaultMarketplaces: b(raw.useDefaultMarketplaces, true),
      marketplaceLinks: marketplaceList(raw.marketplaceLinks),
      seoTitle: s(raw.seoTitle),
      seoDescription: s(raw.seoDescription),
      seoImage: raw.seoImage ?? null,
      searchKeywords: Array.isArray(raw.searchKeywords) ? raw.searchKeywords.filter(Boolean) : [],
      noindex: b(raw.noindex, false),
      relatedProducts: Array.isArray(raw.relatedProducts) ? raw.relatedProducts.filter(Boolean) : [],
    });
  }
  return list.sort((a, c) => a.order - c.order || a.name.localeCompare(c.name));
}

export function getVisibleProducts(): Product[] {
  return getAllProducts().filter((p) => !p.hidden);
}

export function getProduct(slug: string): Product | undefined {
  return getAllProducts().find((p) => p.slug === slug);
}

export type Availability = {
  canOrderOnline: boolean;
  soldOut: boolean;
  reason: 'ok' | 'store-off' | 'product-off' | 'out-of-stock';
  message: string;
};

export function availability(product: Product): Availability {
  if (!settings.onlineOrdersEnabled) {
    return { canOrderOnline: false, soldOut: true, reason: 'store-off', message: settings.orderingDisabledMessage };
  }
  if (!product.onlineOrderingEnabled) {
    return { canOrderOnline: false, soldOut: true, reason: 'product-off', message: 'This pack is not available to order online right now.' };
  }
  if (!product.inStock) {
    return { canOrderOnline: false, soldOut: true, reason: 'out-of-stock', message: 'This pack is out of stock.' };
  }
  return { canOrderOnline: true, soldOut: false, reason: 'ok', message: '' };
}

export function marketplacesFor(product: Product): MarketplaceLink[] {
  const own = product.marketplaceLinks;
  if (!product.useDefaultMarketplaces) return own;
  const merged = [...own];
  for (const link of settings.defaultMarketplaceLinks) {
    if (!merged.some((m) => m.name.toLowerCase() === link.name.toLowerCase())) merged.push(link);
  }
  return merged;
}

export function showMarketplaces(product: Product): boolean {
  const list = marketplacesFor(product);
  if (!list.length) return false;
  return settings.alwaysShowMarketplaces || !availability(product).canOrderOnline;
}

export function formatWeight(grams: number): string {
  if (!grams) return '';
  return grams >= 1000 ? `${grams / 1000} kg` : `${grams} g`;
}

export function formatPrice(price: number | null): string {
  if (price === null) return 'Price coming soon';
  return `${settings.currencySymbol}${price.toLocaleString('en-IN')}`;
}

export function paragraphs(text: string): string[] {
  return text.split(/\n\s*\n/).map((t) => t.trim()).filter(Boolean);
}