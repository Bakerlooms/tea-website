import { collection, fields } from '@keystatic/core';

export const legalPagesCollection = collection({
  label: 'Legal pages',
  slugField: 'title',
  path: 'src/content/legal/*',
  format: { data: 'json' },
  columns: ['title'],
  schema: {
    title: fields.slug({
      name: { label: 'Page title' },
      slug: { label: 'URL slug', description: 'The address becomes /policies/your-slug' },
    }),
    order: fields.integer({ label: 'Order in the footer', defaultValue: 1 }),
    showInFooter: fields.checkbox({ label: 'Show in footer', defaultValue: true }),
    lastUpdated: fields.date({ label: 'Last updated', validation: { isRequired: false } }),
    summary: fields.text({
      label: 'Short summary',
      multiline: true,
      description: 'Shown at the top of the page and used as the page description.',
    }),
    intro: fields.text({
      label: 'Opening text',
      multiline: true,
      description: 'Leave one blank line between paragraphs.',
    }),
    sections: fields.array(
      fields.object({
        heading: fields.text({ label: 'Section heading' }),
        body: fields.text({ label: 'Section text', multiline: true, description: 'Leave one blank line between paragraphs.' }),
        bullets: fields.array(fields.text({ label: 'Point' }), { label: 'Bullet points', itemLabel: (p) => p.value }),
      }),
      { label: 'Sections', itemLabel: (p) => p.fields.heading.value || 'Section' }
    ),
    closingText: fields.text({ label: 'Closing text', multiline: true }),
    showContactBlock: fields.checkbox({
      label: 'Show the contact details block at the end',
      defaultValue: true,
      description: 'Uses the business details from Store settings.',
    }),
    showPincodeChecker: fields.checkbox({
      label: 'Show the delivery charge checker on this page',
      defaultValue: false,
      description: 'Tick this on the shipping policy page.',
    }),
    seoTitle: fields.text({ label: 'SEO title' }),
    seoDescription: fields.text({ label: 'SEO description', multiline: true }),
    noindex: fields.checkbox({ label: 'Hide from search engines', defaultValue: false }),
  },
});