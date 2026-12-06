import { collection, fields } from '@keystatic/core';
export const translationsCollection = collection({
  label: 'Reviewed informational translations', slugField: 'title', path: 'src/content/translations/*',
  format: { data: 'json' },
  schema: {
    title: fields.slug({ name: { label: 'Translated title', validation: { isRequired: true } } }),
    language: fields.select({ label: 'Language', options: [{label:'Hindi',value:'hi'},{label:'Malayalam',value:'ml'}], defaultValue:'ml' }),
    sourceUrl: fields.text({ label: 'Exact English canonical URL (About, brand facts or article)' }),
    sourceHash: fields.text({ label: 'English source hash from private review packet' }),
    description: fields.text({ label: 'Translated description', multiline: true }),
    paragraphs: fields.array(fields.text({ label: 'Translated paragraph', multiline: true }), { label:'Reviewed translated paragraphs' }),
    reviewed: fields.checkbox({ label: 'Owner has reviewed the complete translation', defaultValue:false }),
    publish: fields.checkbox({ label: 'Publish translation', defaultValue:false }),
  },
});
