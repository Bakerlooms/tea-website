export type FooterLink = { label: string; url: string; newTab: boolean };
export type FooterColumn = { title: string; links: FooterLink[] };

const mods = import.meta.glob('/src/content/footer/*.json', { eager: true });

function s(v: any, fallback = ''): string { return typeof v === 'string' && v.length ? v : fallback; }
function b(v: any, fallback = false): boolean { return typeof v === 'boolean' ? v : fallback; }

function raw(): any {
  const values = Object.values(mods) as any[];
  if (!values.length) return {};
  const mod = values[0];
  return mod?.default ?? mod ?? {};
}

const data = raw();

export const footer = {
  tagline: s(data.tagline),
  showBusinessDetails: b(data.showBusinessDetails, true),
  showFssai: b(data.showFssai, true),
  showGstin: b(data.showGstin, false),
  showContact: b(data.showContact, true),
  showSocial: b(data.showSocial, true),
  columns: (Array.isArray(data.columns) ? data.columns : [])
    .map((c: any): FooterColumn => ({
      title: s(c?.title),
      links: (Array.isArray(c?.links) ? c.links : [])
        .map((l: any): FooterLink => ({ label: s(l?.label), url: s(l?.url), newTab: b(l?.newTab, false) }))
        .filter((l: FooterLink) => l.label && l.url),
    }))
    .filter((c: FooterColumn) => c.title && c.links.length),
  legalHeading: s(data.legalHeading, 'Policies'),
  autoListLegalPages: b(data.autoListLegalPages, true),
  paymentNote: s(data.paymentNote),
  copyrightText: s(data.copyrightText, '\u00A9 {year} Bakerlooms. All rights reserved.'),
  bottomNote: s(data.bottomNote),
};

export function copyrightLine(): string {
  return footer.copyrightText.replace('{year}', String(new Date().getFullYear()));
}