export type MarketplaceLink = {
  name: string;
  url: string;
  logo: string | null;
  logoAlt: string;
  note: string;
  enabled: boolean;
};

export type Usp = { title: string; text: string };
export type SocialLink = { platform: string; url: string };

const settingsModules = import.meta.glob('/src/content/settings/*.json', { eager: true });

function firstRaw(): any {
  const values = Object.values(settingsModules) as any[];
  if (!values.length) return {};
  const mod = values[0];
  return mod?.default ?? mod ?? {};
}

function str(v: any, fallback = ''): string {
  return typeof v === 'string' && v.length ? v : fallback;
}
function bool(v: any, fallback = false): boolean {
  return typeof v === 'boolean' ? v : fallback;
}
function num(v: any): number | null {
  return v === null || v === undefined || v === '' ? null : Number(v);
}

function marketplaces(v: any): MarketplaceLink[] {
  if (!Array.isArray(v)) return [];
  return v
    .map((m: any) => ({
      name: str(m?.name),
      url: str(m?.url),
      logo: m?.logo ?? null,
      logoAlt: str(m?.logoAlt, str(m?.name)),
      note: str(m?.note),
      enabled: bool(m?.enabled, true),
    }))
    .filter((m) => m.enabled && m.name && m.url);
}

const raw = firstRaw();

export const settings = {
  onlineOrdersEnabled: bool(raw.onlineOrdersEnabled, true),
  orderingDisabledMessage: str(raw.orderingDisabledMessage, 'Online ordering is paused at the moment.'),
  soldOutBadgeText: str(raw.soldOutBadgeText, 'Sold out'),
  alwaysShowMarketplaces: bool(raw.alwaysShowMarketplaces, false),
  marketplaceSectionHeading: str(raw.marketplaceSectionHeading, 'Also available on'),
  marketplaceSectionNote: str(raw.marketplaceSectionNote),
  defaultMarketplaceLinks: marketplaces(raw.defaultMarketplaceLinks),

  announcementEnabled: bool(raw.announcementEnabled, false),
  announcementText: str(raw.announcementText),
  announcementLinkLabel: str(raw.announcementLinkLabel),
  announcementLinkUrl: str(raw.announcementLinkUrl),

  teaPageHeading: str(raw.teaPageHeading, 'Our tea'),
  teaPageIntro: str(raw.teaPageIntro),
  currencySymbol: str(raw.currencySymbol, '\u20B9'),

  legalName: str(raw.legalName),
  tradeName: str(raw.tradeName, 'Bakerlooms'),
  addressLine1: str(raw.addressLine1),
  addressLine2: str(raw.addressLine2),
  city: str(raw.city),
  state: str(raw.state),
  postcode: str(raw.postcode),
  country: str(raw.country, 'India'),
  fssaiNumber: str(raw.fssaiNumber),
  gstin: str(raw.gstin),
  phone: str(raw.phone),
  whatsapp: str(raw.whatsapp),
  email: str(raw.email, 'quality@bakerlooms.com'),
  supportHours: str(raw.supportHours),
  grievanceOfficerName: str(raw.grievanceOfficerName),
  grievanceOfficerDesignation: str(raw.grievanceOfficerDesignation),
  grievanceOfficerEmail: str(raw.grievanceOfficerEmail),
  grievanceOfficerPhone: str(raw.grievanceOfficerPhone),

  shippingSummary: str(raw.shippingSummary),
  freeShippingThreshold: num(raw.freeShippingThreshold),
  flatShippingRate: num(raw.flatShippingRate),
  dispatchTime: str(raw.dispatchTime),
  returnsSummary: str(raw.returnsSummary),

  paymentsEnabled: bool(raw.paymentsEnabled, false),
  paymentMethodsNote: str(raw.paymentMethodsNote),

  usps: (Array.isArray(raw.usps) ? raw.usps : [])
    .map((u: any) => ({ title: str(u?.title), text: str(u?.text) }))
    .filter((u: Usp) => u.title) as Usp[],

  siteName: str(raw.siteName, 'Bakerlooms'),
  defaultSeoTitle: str(raw.defaultSeoTitle, 'Bakerlooms'),
  defaultSeoDescription: str(raw.defaultSeoDescription),
  defaultSeoImage: raw.defaultSeoImage ?? null,
  twitterHandle: str(raw.twitterHandle),
  analyticsId: str(raw.analyticsId),

  socialLinks: (Array.isArray(raw.socialLinks) ? raw.socialLinks : [])
    .map((s: any) => ({ platform: str(s?.platform), url: str(s?.url) }))
    .filter((s: SocialLink) => s.platform && s.url) as SocialLink[],
};

export function businessAddress(): string {
  return [
    settings.legalName || settings.tradeName,
    settings.addressLine1,
    settings.addressLine2,
    [settings.city, settings.state, settings.postcode].filter(Boolean).join(' '),
    settings.country,
  ]
    .filter(Boolean)
    .join(', ');
}
