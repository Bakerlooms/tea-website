export type LegalSection = { heading: string; body: string; bullets: string[] };

export type LegalPage = {
  slug: string;
  title: string;
  order: number;
  showInFooter: boolean;
  lastUpdated: string | null;
  summary: string;
  intro: string;
  sections: LegalSection[];
  closingText: string;
  showContactBlock: boolean;
  showPincodeChecker: boolean;
  seoTitle: string;
  seoDescription: string;
  noindex: boolean;
};

const mods = import.meta.glob('/src/content/legal/**/*.json', { eager: true });

function s(v: any, fallback = ''): string { return typeof v === 'string' && v.length ? v : fallback; }
function b(v: any, fallback = false): boolean { return typeof v === 'boolean' ? v : fallback; }

function slugFromPath(path: string): string {
  const parts = path.split('/');
  const file = parts[parts.length - 1].replace(/\.json$/, '');
  return file === 'index' ? parts[parts.length - 2] : file;
}

export function getLegalPages(): LegalPage[] {
  const list: LegalPage[] = [];
  for (const [path, mod] of Object.entries(mods)) {
    const raw: any = (mod as any).default ?? mod;
    if (!raw || typeof raw.title !== 'string') continue;
    list.push({
      slug: slugFromPath(path),
      title: raw.title,
      order: Number(raw.order ?? 99),
      showInFooter: b(raw.showInFooter, true),
      lastUpdated: raw.lastUpdated ?? null,
      summary: s(raw.summary),
      intro: s(raw.intro),
      sections: (Array.isArray(raw.sections) ? raw.sections : [])
        .map((x: any) => ({
          heading: s(x?.heading),
          body: s(x?.body),
          bullets: Array.isArray(x?.bullets) ? x.bullets.filter(Boolean) : [],
        }))
        .filter((x: LegalSection) => x.heading || x.body || x.bullets.length),
      closingText: s(raw.closingText),
      showContactBlock: b(raw.showContactBlock, true),
      showPincodeChecker: b(raw.showPincodeChecker, false),
      seoTitle: s(raw.seoTitle),
      seoDescription: s(raw.seoDescription),
      noindex: b(raw.noindex, false),
    });
  }
  return list.sort((a, c) => a.order - c.order || a.title.localeCompare(c.title));
}

export function getLegalPage(slug: string): LegalPage | undefined {
  return getLegalPages().find((p) => p.slug === slug);
}

export function footerLegalLinks() {
  return getLegalPages().filter((p) => p.showInFooter).map((p) => ({ label: p.title, url: `/policies/${p.slug}` }));
}

export function textParagraphs(text: string): string[] {
  return text.split(/\n\s*\n/).map((t) => t.trim()).filter(Boolean);
}