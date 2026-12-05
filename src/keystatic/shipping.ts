import { singleton, fields } from '@keystatic/core';

export const shippingSingleton = singleton({
  label: 'Shipping and delivery charges',
  path: 'src/content/shipping/',
  format: { data: 'json' },
  schema: {
    mode: fields.select({
      label: 'How shipping is calculated',
      options: [
        { label: 'One flat rate for everywhere', value: 'flat' },
        { label: 'Rate table by pincode', value: 'pincode' },
        { label: 'Live rates from a courier API', value: 'courier' },
      ],
      defaultValue: 'pincode',
    }),
    chargeLabel: fields.text({
      label: 'Label shown to the customer',
      defaultValue: 'Shipping charges',
      description: 'Customers only ever see one combined figure under this label.',
    }),
    freeAbove: fields.integer({
      label: 'Free shipping on orders above (rupees)',
      validation: { isRequired: false },
      description: 'Leave blank for no free shipping.',
    }),
    flatRate: fields.integer({
      label: 'Flat rate (rupees)',
      validation: { isRequired: false },
      description: 'Used when the mode above is set to flat rate.',
    }),

    rules: fields.array(
      fields.object({
        label: fields.text({ label: 'Zone name', description: 'For you only. Not shown on the website.' }),
        matchType: fields.select({
          label: 'Match pincodes by',
          options: [
            { label: 'Exact pincodes', value: 'exact' },
            { label: 'Pincode starts with', value: 'prefix' },
            { label: 'Pincode number range', value: 'range' },
          ],
          defaultValue: 'prefix',
        }),
        values: fields.text({
          label: 'Pincodes or prefixes',
          multiline: true,
          description: 'Separate with commas or new lines. For example 560001, 560002 or 56, 57.',
        }),
        rangeFrom: fields.text({ label: 'Range starts at', description: 'Only used for a number range.' }),
        rangeTo: fields.text({ label: 'Range ends at', description: 'Only used for a number range.' }),
        baseCharge: fields.integer({ label: 'Shipping charge (rupees)', defaultValue: 0 }),
        extraCharge: fields.integer({
          label: 'Extra charge (rupees)',
          defaultValue: 0,
          description: 'Added silently. Never shown separately. The customer only sees one total.',
        }),
        deliveryEstimate: fields.text({ label: 'Delivery estimate', description: 'For example 3 to 5 working days.' }),
        codAvailable: fields.checkbox({ label: 'Cash on delivery available here', defaultValue: false }),
        enabled: fields.checkbox({ label: 'Use this zone', defaultValue: true }),
      }),
      { label: 'Pincode rate table', itemLabel: (p) => p.fields.label.value || 'Zone' }
    ),

    weightSlabs: fields.array(
      fields.object({
        uptoGrams: fields.integer({ label: 'Up to this weight in grams', defaultValue: 500 }),
        addCharge: fields.integer({
          label: 'Add to the shipping charge (rupees)',
          defaultValue: 0,
          description: 'Added silently into the single total the customer sees.',
        }),
      }),
      { label: 'Weight steps', itemLabel: (p) => 'Up to ' + (p.fields.uptoGrams.value ?? 0) + ' g' }
    ),
    overweightAddCharge: fields.integer({
      label: 'Add for orders heavier than the last weight step (rupees)',
      defaultValue: 0,
    }),

    allowUnlistedPincodes: fields.checkbox({
      label: 'Deliver to pincodes that are not in the table',
      defaultValue: false,
    }),
    defaultBaseCharge: fields.integer({ label: 'Default shipping charge (rupees)', defaultValue: 0 }),
    defaultExtraCharge: fields.integer({
      label: 'Default extra charge (rupees)',
      defaultValue: 0,
      description: 'Added silently to the default charge.',
    }),
    defaultEstimate: fields.text({ label: 'Default delivery estimate' }),
    defaultCod: fields.checkbox({ label: 'Cash on delivery for unlisted pincodes', defaultValue: false }),
    unservicedMessage: fields.text({
      label: 'Message when a pincode is not serviceable',
      multiline: true,
      defaultValue: 'We do not deliver to this pincode yet. Please contact us and we will try to help.',
    }),

    codEnabled: fields.checkbox({ label: 'Offer cash on delivery at all', defaultValue: false }),
    codFee: fields.integer({ label: 'Cash on delivery fee (rupees)', validation: { isRequired: false } }),

    courierProvider: fields.text({
      label: 'Courier or aggregator name',
      description: 'For example Shiprocket or Delhivery. Account keys are never stored here, they are stored as server secrets.',
    }),
    courierFallbackToTable: fields.checkbox({
      label: 'Fall back to the pincode table if the courier API fails',
      defaultValue: true,
    }),
    courierPendingMessage: fields.text({
      label: 'Message while live rates are being fetched',
      defaultValue: 'Shipping is calculated at checkout once you enter your address.',
    }),

    checkerHeading: fields.text({ label: 'Delivery checker heading', defaultValue: 'Check delivery to your pincode' }),
    checkerButtonLabel: fields.text({ label: 'Delivery checker button', defaultValue: 'Check' }),
    pickupAvailable: fields.checkbox({ label: 'Offer collection in person', defaultValue: false }),
    pickupNote: fields.text({ label: 'Collection note', multiline: true }),
    dispatchNote: fields.text({ label: 'Dispatch note', multiline: true }),
  },
});