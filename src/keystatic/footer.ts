import { singleton, fields } from '@keystatic/core';

export const footerSingleton = singleton({
  label: 'Footer',
  path: 'src/content/footer/',
  format: { data: 'json' },
  schema: {
    tagline: fields.text({ label: 'Tagline under the logo', multiline: true }),
    showBusinessDetails: fields.checkbox({ label: 'Show business name and address', defaultValue: true }),
    showFssai: fields.checkbox({ label: 'Show FSSAI licence number', defaultValue: true }),
    showGstin: fields.checkbox({ label: 'Show GSTIN', defaultValue: false }),
    showContact: fields.checkbox({ label: 'Show email and phone', defaultValue: true }),
    showSocial: fields.checkbox({ label: 'Show social links', defaultValue: true }),
    columns: fields.array(
      fields.object({
        title: fields.text({ label: 'Column heading' }),
        links: fields.array(
          fields.object({
            label: fields.text({ label: 'Link text' }),
            url: fields.text({ label: 'Link address', description: 'Internal, for example /tea, or a full https address.' }),
            newTab: fields.checkbox({ label: 'Open in a new tab', defaultValue: false }),
          }),
          { label: 'Links', itemLabel: (p) => p.fields.label.value || 'Link' }
        ),
      }),
      { label: 'Link columns', itemLabel: (p) => p.fields.title.value || 'Column' }
    ),
    legalHeading: fields.text({ label: 'Legal column heading', defaultValue: 'Policies' }),
    autoListLegalPages: fields.checkbox({
      label: 'List the legal pages automatically',
      defaultValue: true,
      description: 'Lists every legal page that has "Show in footer" ticked.',
    }),
    paymentNote: fields.text({ label: 'Payment note', description: 'For example which payment methods you accept.' }),
    copyrightText: fields.text({
      label: 'Copyright line',
      description: 'Use {year} where the current year should appear.',
      defaultValue: '\u00A9 {year} Bakerlooms. All rights reserved.',
    }),
    bottomNote: fields.text({ label: 'Small print under the copyright', multiline: true }),
  },
});