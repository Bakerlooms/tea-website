import { collection, fields } from '@keystatic/core';

export const productsCollection = collection({
  label: 'Products',
  slugField: 'name',
  path: 'src/content/products/*',
  format: { data: 'json' },
  columns: ['name', 'sku'],
  schema: {
    name: fields.slug({
      name: { label: 'Product name' },
      slug: { label: 'URL slug', description: 'Appears in the page address, e.g. /tea/your-slug' },
    }),
    sku: fields.text({ label: 'SKU', description: 'Used later on invoices and orders.' }),
    weightGrams: fields.integer({ label: 'Net weight in grams' }),
    price: fields.integer({
      label: 'Price in rupees',
      validation: { isRequired: false },
      description: 'Leave blank until prices are decided. Blank shows "Price coming soon".',
    }),
    maxQty: fields.integer({ label: 'Maximum packets per order', defaultValue: 10 }),
    branded: fields.checkbox({ label: 'Branded retail packaging', defaultValue: true }),
    requiresBulkAck: fields.checkbox({
      label: 'Require plain packaging acknowledgement',
      defaultValue: false,
      description: 'Shows a pop-up the customer must accept before adding this product.',
    }),
    inStock: fields.checkbox({ label: 'In stock', defaultValue: true }),
    order: fields.integer({ label: 'Sort order on the tea page', defaultValue: 1 }),
    shortDescription: fields.text({ label: 'Short description', multiline: true }),
    longDescription: fields.text({
      label: 'Long description',
      multiline: true,
      description: 'Leave one blank line between paragraphs.',
    }),
    features: fields.array(fields.text({ label: 'Feature' }), {
      label: 'Features',
      itemLabel: (props) => props.value,
    }),
    packagingNote: fields.text({
      label: 'Packaging acknowledgement text',
      multiline: true,
      validation: { isRequired: false },
    }),
    image: fields.image({
      label: 'Product image',
      directory: 'public/images/products',
      publicPath: '/images/products/',
      validation: { isRequired: false },
    }),
    imageAlt: fields.text({ label: 'Image alt text', validation: { isRequired: false } }),
  },
});