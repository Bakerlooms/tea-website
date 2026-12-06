import { collection, fields } from '@keystatic/core';
export const articlesCollection = collection({
  label: 'Articles', slugField: 'title', path: 'src/content/articles/*',
  format: { contentField: 'body' },
  schema: {
    title: fields.slug({ name: { label: 'Article title', validation: { isRequired: true } } }),
    subtitle: fields.text({ label: 'Subtitle' }),
    summary: fields.text({ label: 'Summary', multiline: true }),
    author: fields.text({ label: 'Author' }),
    date: fields.date({ label: 'Publication date' }),
    published: fields.checkbox({ label: 'Publish on website', defaultValue: false }),
    seoTitle: fields.text({ label: 'SEO title' }),
    seoDescription: fields.text({ label: 'SEO description', multiline: true }),
    category: fields.text({ label: 'Category' }),
    tags: fields.text({ label: 'Topics (comma-separated)' }),
    coverImage: fields.image({ label: 'Cover image', directory: 'public/images/articles', publicPath: '/images/articles/', validation: { isRequired: false } }),
    coverAlt: fields.text({ label: 'Cover image description (required to show image)' }),
    sources: fields.array(fields.object({ label: fields.text({ label: 'Source title' }), url: fields.text({ label: 'Public source URL (https)' }) }), { label: 'References and sources', itemLabel: props => props.fields.label.value || 'Source' }),
    body: fields.markdoc({ label: 'Article body' }),
  },
});
