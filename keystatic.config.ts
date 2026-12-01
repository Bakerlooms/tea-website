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
          directory: 'src/assets/managed/homepage',
          publicPath: '/src/assets/managed/homepage/',
        }),

        pouchAltText: fields.text({
          label: 'Pouch image description',
          description: 'Describe the pouch for accessibility and search engines.',
          validation: { isRequired: true },
        }),
      },
    }),
  },
});