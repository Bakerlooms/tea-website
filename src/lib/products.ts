export type Product = {
  slug: string;
  name: string;
  sku: string;
  weightGrams: number;
  price: number | null;
  maxQty: number;
  branded: boolean;
  requiresBulkAck: boolean;
  inStock: boolean;
  order: number;
  shortDescription: string;
  longDescription: string;
  features: string[];
  packagingNote: string;
  image: string | null;
  imageAlt: string;
};

const modules = import.meta.glob('/src/content/products/**/*.json', { eager: true });

function slugFromPath(path: string): string {
  const parts = path.split('/');
  const file = parts[parts.length - 1].replace(/\.json$/, '');
  return file === 'index' ? parts[parts.length - 2] : file;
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
      name: raw.name ?? slug,
      sku: raw.sku,
      weightGrams: Number(raw.weightGrams ?? 0),
      price: raw.price === null || raw.price === undefined ? null : Number(raw.price),
      maxQty: Math.max(1, Number(raw.maxQty ?? 1)),
      branded: raw.branded !== false,
      requiresBulkAck: raw.requiresBulkAck === true,
      inStock: raw.inStock !== false,
      order: Number(raw.order ?? 99),
      shortDescription: raw.shortDescription ?? '',
      longDescription: raw.longDescription ?? '',
      features: Array.isArray(raw.features) ? raw.features : [],
      packagingNote: raw.packagingNote ?? '',
      image: raw.image ?? null,
      imageAlt: raw.imageAlt ?? '',
    });
  }
  return list.sort((a, b) => a.order - b.order || a.name.localeCompare(b.name));
}

export function getProduct(slug: string): Product | undefined {
  return getAllProducts().find((p) => p.slug === slug);
}

export function formatWeight(grams: number): string {
  return grams >= 1000 ? `${grams / 1000} kg` : `${grams} g`;
}

export function formatPrice(price: number | null): string {
  return price === null ? 'Price coming soon' : `&#8377;${price.toLocaleString('en-IN')}`;
}

export function paragraphs(text: string): string[] {
  return text.split(/\n\s*\n/).map((t) => t.trim()).filter(Boolean);
}