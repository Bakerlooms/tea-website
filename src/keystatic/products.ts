import { collection, fields } from '@keystatic/core';

const marketplaceLink = fields.object({
  name: fields.text({ label: 'Marketplace name', description: 'For example Amazon, Flipkart, Meesho, JioMart.' }),
  url: fields.url({ label: 'Link to this product on that marketplace' }),
  logo: fields.image({
    label: 'Marketplace logo',
    directory: 'public/images/marketplaces',
    publicPath: '/images/marketplaces/',
    validation: { isRequired: false },
  }),
  logoAlt: fields.text({ label: 'Logo alt text' }),
  note: fields.text({ label: 'Small note under the button', description: 'Optional, for example "Prime delivery".' }),
  enabled: fields.checkbox({ label: 'Show this marketplace', defaultValue: true }),
});

export const productsCollection = collection({
  label: 'Products',
  slugField: 'name',
  path: 'src/content/products/*',
  format: { data: 'json' },
  columns: ['name', 'sku'],
  schema: {
    name: fields.slug({
      name: { label: 'Product name' },
      slug: { label: 'URL slug', description: 'Appears in the address, for example /tea/your-slug' },
    }),
    sku: fields.text({ label: 'SKU', description: 'Used later on invoices and orders.' }),
    brand: fields.text({ label: 'Brand', defaultValue: 'Bakerlooms' }),
    order: fields.integer({ label: 'Sort order on the tea page', defaultValue: 1 }),
    hidden: fields.checkbox({ label: 'Hide this product from the website', defaultValue: false }),
    inStock: fields.checkbox({ label: 'In stock', defaultValue: true }),
    onlineOrderingEnabled: fields.checkbox({
      label: 'Accept online orders for this product',
      defaultValue: true,
      description: 'Turn off to show the sold out badge and marketplace links for this product only.',
    }),
    badge: fields.text({ label: 'Badge text', description: 'Optional, for example Bestseller or New.' }),

    shortDescription: fields.text({ label: 'Short description', multiline: true }),
    longDescription: fields.text({ label: 'Long description', multiline: true, description: 'Leave one blank line between paragraphs.' }),
    features: fields.array(fields.text({ label: 'Feature' }), { label: 'Features', itemLabel: (p) => p.value }),

    price: fields.integer({ label: 'Selling price in rupees', validation: { isRequired: false }, description: 'Blank shows "Price coming soon".' }),
    mrp: fields.integer({ label: 'MRP in rupees', validation: { isRequired: false }, description: 'Shown struck through when higher than the selling price.' }),
    priceNote: fields.text({ label: 'Note under the price', defaultValue: 'Inclusive of all taxes' }),
    minQty: fields.integer({ label: 'Minimum packets per order', defaultValue: 1 }),
    maxQty: fields.integer({ label: 'Maximum packets per order', defaultValue: 10 }),

    weightGrams: fields.integer({ label: 'Net weight in grams' }),
    netQuantityLabel: fields.text({ label: 'Net quantity as printed', description: 'For example 250 g.' }),
    packType: fields.text({ label: 'Pack type', description: 'For example sealed pillow pouch.' }),
    branded: fields.checkbox({ label: 'Branded retail packaging', defaultValue: true }),
    requiresBulkAck: fields.checkbox({
      label: 'Require plain packaging acknowledgement',
      defaultValue: false,
      description: 'Shows a pop-up the customer must accept before adding this product.',
    }),
    packagingNote: fields.text({ label: 'Packaging acknowledgement text', multiline: true }),

    image: fields.image({ label: 'Main product image', directory: 'public/images/products', publicPath: '/images/products/', validation: { isRequired: false } }),
    imageAlt: fields.text({ label: 'Main image alt text' }),
    gallery: fields.array(
      fields.object({
        asset: fields.image({ label: 'Image', directory: 'public/images/products', publicPath: '/images/products/', validation: { isRequired: false } }),
        alt: fields.text({ label: 'Alt text' }),
      }),
      { label: 'Extra images', itemLabel: (p) => p.fields.alt.value || 'Image' }
    ),

    ingredients: fields.text({ label: 'Ingredients', multiline: true }),
    shelfLife: fields.text({ label: 'Shelf life', description: 'For example Best before 18 months from packing.' }),
    storageInstructions: fields.text({ label: 'Storage instructions', multiline: true }),
    countryOfOrigin: fields.text({ label: 'Country of origin', defaultValue: 'India' }),
    fssaiNumber: fields.text({ label: 'FSSAI licence number for this product', description: 'Leave blank to use the number from Store settings.' }),
    manufacturerDetails: fields.text({ label: 'Manufacturer or packer details', multiline: true, description: 'Leave blank to use the business address from Store settings.' }),
    hsnCode: fields.text({ label: 'HSN code', description: 'Used later on invoices.' }),

    brewingInstructions: fields.text({ label: 'How to brew', multiline: true }),
    tastingNotes: fields.text({ label: 'Tasting notes', multiline: true }),
    bestFor: fields.text({ label: 'Best for', description: 'For example home kitchens, or restaurants and cafes.' }),

    specifications: fields.array(
      fields.object({
        label: fields.text({ label: 'Label' }),
        value: fields.text({ label: 'Value' }),
      }),
      { label: 'Specification table', itemLabel: (p) => p.fields.label.value || 'Row' }
    ),
    faqs: fields.array(
      fields.object({
        question: fields.text({ label: 'Question' }),
        answer: fields.text({ label: 'Answer', multiline: true }),
      }),
      { label: 'Questions and answers', itemLabel: (p) => p.fields.question.value || 'Question' }
    ),

    useDefaultMarketplaces: fields.checkbox({
      label: 'Use the default marketplace list from Store settings',
      defaultValue: true,
      description: 'Turn off to use only the links listed below for this product.',
    }),
    marketplaceLinks: fields.array(marketplaceLink, {
      label: 'Marketplace links for this product',
      itemLabel: (p) => p.fields.name.value || 'Marketplace',
    }),

    seoTitle: fields.text({ label: 'SEO title', description: 'Blank uses the product name.' }),
    seoDescription: fields.text({ label: 'SEO description', multiline: true, description: 'Blank uses the short description.' }),
    seoImage: fields.image({ label: 'Share image', directory: 'public/images/products', publicPath: '/images/products/', validation: { isRequired: false } }),
    searchKeywords: fields.array(fields.text({ label: 'Keyword' }), { label: 'Search keywords', itemLabel: (p) => p.value }),
    noindex: fields.checkbox({ label: 'Hide this page from search engines', defaultValue: false }),

    relatedProducts: fields.array(
      fields.relationship({ label: 'Related product', collection: 'products' }),
      { label: 'Related products', itemLabel: (p) => p.value ?? 'Select a product' }
    ),
  },
});