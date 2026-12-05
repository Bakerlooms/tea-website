import { singleton, fields } from '@keystatic/core';

export const settingsSingleton = singleton({
  label: 'Store settings',
  path: 'src/content/settings/',
  format: { data: 'json' },
  schema: {
    onlineOrdersEnabled: fields.checkbox({
      label: 'Accept online orders',
      defaultValue: true,
      description: 'Turn off to pause online ordering. Use each product’s In stock checkbox for the Sold Out badge.',
    }),
    orderingDisabledMessage: fields.text({
      label: 'Message shown when online orders are off',
      multiline: true,
    }),
    soldOutBadgeText: fields.text({ label: 'Sold out badge text', defaultValue: 'Sold Out' }),
    alwaysShowMarketplaces: fields.checkbox({
      label: 'Show marketplace links even when online orders are on',
      defaultValue: false,
    }),
    marketplaceSectionHeading: fields.text({ label: 'Marketplace section heading', defaultValue: 'Also available on' }),
    marketplaceSectionNote: fields.text({ label: 'Marketplace section note', multiline: true }),
    defaultMarketplaceLinks: fields.array(
      fields.object({
        name: fields.text({ label: 'Marketplace name' }),
        url: fields.url({ label: 'Link to the shop or product page' }),
        logo: fields.image({
          label: 'Marketplace logo',
          directory: 'public/images/marketplaces',
          publicPath: '/images/marketplaces/',
          validation: { isRequired: false },
        }),
        logoAlt: fields.text({ label: 'Logo alt text' }),
        note: fields.text({ label: 'Small note under the button' }),
        enabled: fields.checkbox({ label: 'Show this marketplace', defaultValue: true }),
      }),
      { label: 'Default marketplace links', itemLabel: (p) => p.fields.name.value || 'Marketplace' }
    ),

    announcementEnabled: fields.checkbox({ label: 'Show announcement bar', defaultValue: false }),
    announcementText: fields.text({ label: 'Announcement text' }),
    announcementLinkLabel: fields.text({ label: 'Announcement link label' }),
    announcementLinkUrl: fields.text({ label: 'Announcement link URL' }),

    teaPageHeading: fields.text({ label: 'Tea page heading', defaultValue: 'Our tea' }),
    teaPageIntro: fields.text({ label: 'Tea page intro', multiline: true }),
    currencySymbol: fields.text({ label: 'Currency symbol', defaultValue: '\u20B9' }),

    legalName: fields.text({ label: 'Registered business name' }),
    tradeName: fields.text({ label: 'Trading name', defaultValue: 'Bakerlooms' }),
    addressLine1: fields.text({ label: 'Address line 1' }),
    addressLine2: fields.text({ label: 'Address line 2' }),
    city: fields.text({ label: 'City' }),
    state: fields.text({ label: 'State' }),
    postcode: fields.text({ label: 'PIN code' }),
    country: fields.text({ label: 'Country', defaultValue: 'India' }),
    fssaiNumber: fields.text({ label: 'FSSAI licence number' }),
    gstin: fields.text({ label: 'GSTIN' }),
    phone: fields.text({ label: 'Phone number' }),
    whatsapp: fields.text({ label: 'WhatsApp number', description: 'Digits with country code, for example 919000000000.' }),
    email: fields.text({ label: 'Contact email', defaultValue: 'quality@bakerlooms.com' }),
    supportHours: fields.text({ label: 'Support hours' }),
    grievanceOfficerName: fields.text({ label: 'Grievance officer full name' }),
    grievanceOfficerDesignation: fields.text({ label: 'Grievance officer designation' }),
    grievanceOfficerEmail: fields.text({ label: 'Grievance officer email' }),
    grievanceOfficerPhone: fields.text({ label: 'Grievance officer contact number' }),

    shippingSummary: fields.text({ label: 'Shipping summary', multiline: true }),
    freeShippingThreshold: fields.integer({ label: 'Free shipping above (rupees)', validation: { isRequired: false } }),
    flatShippingRate: fields.integer({ label: 'Flat shipping rate (rupees)', validation: { isRequired: false } }),
    dispatchTime: fields.text({ label: 'Dispatch time' }),
    returnsSummary: fields.text({ label: 'Returns summary', multiline: true }),

    paymentsEnabled: fields.checkbox({ label: 'Online payments are live', defaultValue: false }),
    paymentMethodsNote: fields.text({ label: 'Payment methods note' }),

    usps: fields.array(
      fields.object({
        title: fields.text({ label: 'Title' }),
        text: fields.text({ label: 'Text' }),
      }),
      { label: 'Reasons to buy strip', itemLabel: (p) => p.fields.title.value || 'Item' }
    ),

    siteName: fields.text({ label: 'Site name', defaultValue: 'Bakerlooms' }),
    defaultSeoTitle: fields.text({ label: 'Default SEO title' }),
    defaultSeoDescription: fields.text({ label: 'Default SEO description', multiline: true }),
    defaultSeoImage: fields.image({
      label: 'Default share image',
      directory: 'public/images/settings',
      publicPath: '/images/settings/',
      validation: { isRequired: false },
    }),
    twitterHandle: fields.text({ label: 'X or Twitter handle' }),
    analyticsId: fields.text({ label: 'Analytics ID', description: 'Stored for later. Not yet loaded on the site.' }),

    socialLinks: fields.array(
      fields.object({
        platform: fields.text({ label: 'Platform' }),
        url: fields.url({ label: 'URL' }),
      }),
      { label: 'Social links', itemLabel: (p) => p.fields.platform.value || 'Link' }
    ),
  },
});
