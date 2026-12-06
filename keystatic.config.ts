import { config, fields, singleton } from "@keystatic/core";
import { translationsCollection } from "./src/keystatic/translations";
import { articlesCollection } from './src/keystatic/articles';
import { productsCollection } from './src/keystatic/products';
import { settingsSingleton } from './src/keystatic/settings';
import { legalPagesCollection } from './src/keystatic/legal';
import { shippingSingleton } from './src/keystatic/shipping';
import { footerSingleton } from './src/keystatic/footer';

const multiline = (label: string, description?: string) =>
  fields.text({ label, description, multiline: true });

const policyPage = (label: string, path: string) =>
  singleton({
    label,
    path,
    schema: {
      title: fields.text({
        label: "Page title",
        validation: { isRequired: true },
      }),
      lastUpdated: fields.text({ label: "Last updated" }),
      body: multiline(
        "Page text",
        "Start a line with ## for a heading and - for a bullet point."
      ),
    },
  });

export default config({
  storage: { kind: "local" },

  ui: {
    brand: { name: "Bakerlooms" },
    navigation: {
      Website: ["homepage", "aboutPage", "contactPage"],
      Shop: ["products"],
      Publishing: ["articles", "translations", "brandMedia"],
      "Legacy policy drafts": [
        "policyTerms",
        "policyPrivacy",
        "policyRefunds",
        "policyShipping",
      ],
      Settings: ["siteSettings", "settings", "shipping", "footer"],
      "Legal page records": ["legal"],
    },
  },

  singletons: {
    brandMedia: singleton({
      label: "Approved brand media directory",
      path: "src/content/brand-media",
      format: { data: "json" },
      schema: { assets: fields.array(fields.object({
        path: fields.text({ label: "Existing public raster image URL path (/images/...)" }),
        title: fields.text({ label: "Asset title" }),
        usage: fields.text({ label: "Approved usage and attribution terms" }),
        approved: fields.checkbox({ label: "Authentic asset and rights reviewed; publish in media directory", defaultValue: false }),
      }), { label: "Media assets" }) },
    }),
    shipping: shippingSingleton,
    footer: footerSingleton,
    settings: settingsSingleton,
    siteSettings: singleton({
      label: "Legacy site settings (description and social links; identity in Store settings)",
      path: "src/content/site-settings",
      schema: {
        brandName: fields.text({
          label: "Brand name",
          validation: { isRequired: true },
        }),
        shortDescription: multiline(
          "Short description",
          "Used by search engines and when the site is shared."
        ),
        email: fields.text({ label: "Contact email" }),
        phone: fields.text({ label: "Phone number" }),
        whatsapp: fields.text({
          label: "WhatsApp number",
          description: "Digits only with country code, for example 919876543210.",
        }),
        addressLines: multiline("Business address"),
        fssaiNumber: fields.text({ label: "FSSAI licence number" }),
        instagramUrl: fields.url({ label: "Instagram link" }),
        facebookUrl: fields.url({ label: "Facebook link" }),
      },
    }),

    homepage: singleton({
      label: "Homepage",
      path: "src/content/homepage",
      schema: {
        heroLabel: fields.text({ label: "Small label above the name" }),
        heroHeading: fields.text({
          label: "Large heading",
          validation: { isRequired: true },
        }),
        tagline: multiline("Tagline"),
        pouchImage: fields.image({
          label: "Tea pouch image",
          description: "The first thing visitors see.",
          directory: "src/assets/managed/homepage",
          publicPath: "/src/assets/managed/homepage/",
        }),
        pouchAltText: fields.text({ label: "Pouch image description" }),
        scrollHint: fields.text({ label: "Scroll hint text" }),

        highlights: fields.array(
          fields.object({
            title: fields.text({ label: "Title" }),
            text: multiline("Text"),
          }),
          {
            label: "Highlights",
            itemLabel: (props) => props.fields.title.value || "Highlight",
          }
        ),

        scrollStory: fields.object(
          {
            enabled: fields.checkbox({
              label: "Show the scroll story section",
              defaultValue: true,
            }),
            label: fields.text({ label: "Small label" }),
            heading: fields.text({ label: "Heading" }),
            intro: multiline("Introduction"),
            posterImage: fields.image({
              label: "Still picture",
              description:
                "Shown until the numbered scroll pictures are added to src/assets/managed/scroll.",
              directory: "src/assets/managed/scroll-poster",
              publicPath: "/src/assets/managed/scroll-poster/",
            }),
            posterAlt: fields.text({ label: "Still picture description" }),
            steps: fields.array(
              fields.object({
                caption: fields.text({ label: "Caption" }),
                text: multiline("Text"),
              }),
              {
                label: "Scroll steps",
                itemLabel: (props) => props.fields.caption.value || "Step",
              }
            ),
          },
          { label: "Scroll story" }
        ),

        storySections: fields.array(
          fields.object({
            heading: fields.text({ label: "Heading" }),
            text: multiline("Text"),
            image: fields.image({
              label: "Section image",
              directory: "src/assets/managed/homepage",
              publicPath: "/src/assets/managed/homepage/",
            }),
            imageAlt: fields.text({ label: "Image description" }),
          }),
          {
            label: "Story sections",
            itemLabel: (props) => props.fields.heading.value || "Section",
          }
        ),

        brewHeading: fields.text({ label: "Brewing section heading" }),
        brewIntro: multiline("Brewing section introduction"),
        brewSteps: fields.array(
          fields.object({
            title: fields.text({ label: "Step title" }),
            text: multiline("Step text"),
          }),
          {
            label: "Brewing steps",
            itemLabel: (props) => props.fields.title.value || "Step",
          }
        ),

        faqHeading: fields.text({ label: "Questions section heading" }),
        faqs: fields.array(
          fields.object({
            question: fields.text({ label: "Question" }),
            answer: multiline("Answer"),
          }),
          {
            label: "Common questions",
            itemLabel: (props) => props.fields.question.value || "Question",
          }
        ),

        closingHeading: fields.text({ label: "Closing heading" }),
        closingText: multiline("Closing text"),
      },
    }),

    aboutPage: singleton({
      label: "About page",
      path: "src/content/about",
      schema: {
        heading: fields.text({
          label: "Heading",
          validation: { isRequired: true },
        }),
        intro: multiline("Introduction"),
        image: fields.image({
          label: "About image",
          directory: "src/assets/managed/about",
          publicPath: "/src/assets/managed/about/",
        }),
        imageAlt: fields.text({ label: "Image description" }),
        body: multiline(
          "Page text",
          "Start a line with ## for a heading and - for a bullet point."
        ),
      },
    }),

    contactPage: singleton({
      label: "Contact page",
      path: "src/content/contact",
      schema: {
        heading: fields.text({
          label: "Heading",
          validation: { isRequired: true },
        }),
        intro: multiline("Introduction"),
        note: multiline("Note shown under the contact details"),
      },
    }),

    policyTerms: policyPage(
      "Terms and conditions",
      "src/content/policies/terms"
    ),
    policyPrivacy: policyPage("Privacy policy", "src/content/policies/privacy"),
    policyRefunds: policyPage(
      "Refunds and cancellations",
      "src/content/policies/refunds"
    ),
    policyShipping: policyPage(
      "Shipping policy",
      "src/content/policies/shipping"
    ),
  },

  collections: {
    legal: legalPagesCollection,
    products: productsCollection,
    articles: articlesCollection,
    translations: translationsCollection,
  },
});
