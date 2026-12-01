import { config, fields, singleton } from '@keystatic/core';

export default config({
  storage: {
    kind: 'local',
  },

  singletons: {
    homepage: singleton({
      label: 'Homepage',
      path: 'src/content/homepage',

      schema: {
        brandName: fields.text({
          label: 'Brand name',
          validation: { isRequired: true },
        }),

        productType: fields.text({
          label: 'Product type',
          validation: { isRequired: true },
        }),

        tagline: fields.text({
          label: 'Tagline',
          multiline: true,
          validation: { isRequired: true },
        }),

        pouchImage: fields.image({
          label: 'Tea pouch image',
          description: 'Upload the main pouch image shown when the website opens.',
          directory: 'public/images/homepage',
          publicPath: '/images/homepage/',
        }),

        pouchAltText: fields.text({
          label: 'Pouch image description',
          description: 'A short description for accessibility and search engines.',
          validation: { isRequired: true },
        }),
      },
    }),
  },
});