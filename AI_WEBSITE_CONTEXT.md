# Bakerlooms Website: AI Project Context

Last updated: 05 December 2026

## Purpose of this file

This is the permanent technical and decision record for the Bakerlooms website. Any AI or developer working on the site must read this file before making changes and update it after ## Waiting on the owner

| # | Task | Blocks | Where |
|---|------|--------|-------|
| 1 | Verify a destination address for Cloudflare email, or create a Resend API key | Email delivery. Messages are stored safely in D1 meanwhile | Cloudflare dashboard > Email Routing, or resend.com |
| 2 | Create Turnstile site key and secret | Nothing. Honeypot, timing trap and rate limit are active | Cloudflare dashboard > Turnstile |
| 3 | Enter footer text, store business details and the four legal pages | Razorpay approval; finished footer and policy pages | /keystatic |
| 4 | Enter shipping zones and charges | Accurate delivery charges at checkout | /keystatic |
| 5 | Razorpay KYC: PAN, bank, business registration, GST, FSSAI | Live payments (sandbox can be built first) | razorpay.com |
| 6 | Move bakerlooms.com nameservers to Cloudflare; verify Zoho Mail | Live domain | Namecheap + Cloudflare |
every feature, design, configuration or deployment change.

Never store passwords, API keys, payment secrets or private customer information in this file.

## Owner workflow

- The owner has no website-development experience.
- Computer: Windows.
- Terminal: PowerShell.
- Code editor: Visual Studio Code.
- Do not ask the owner to edit code files manually.
- Provide file changes as complete PowerShell commands that create or update files.
- Bundle as many sensible related website updates as possible into each PowerShell operation. Pause only when a design choice, business fact, image or approval is required.
- Explain errors in simple language.
- Test changes locally before publishing.
- Run large updates as one guarded PowerShell script block so a failed check stops publication and cannot print a false success message.
- Preserve a working version in Git before major changes.

## Brand

- Brand name: Bakerlooms.
- Product: CTC tea.
- The tea pouch must be the first product visitors see when the website opens.
- The exact visual design and tagline are not final.
- The current pouch image is temporary and will be replaced.
- Desired visual character: premium, realistic, warm and suitable for a household tea brand.

## Main experience

The website will eventually include a scroll-controlled product animation similar to premium headphone or electronics websites.

This is not planned as real-time 3D. The preferred method is a sequence of optimised still-image frames. Scrolling forwards or backwards changes the displayed frame, creating the appearance of the product opening, moving or revealing its contents.

The animation concept and source images have not yet been decided. Do not build the frame sequence until the story, imagery and required shots are approved.

The essential content, pouch, navigation and buying controls must load before the animation. Slow connections and weaker phones must receive a lighter fallback.

## Required website features

- Product pouch prominently visible in the first viewport.
- Responsive layout for mobile, tablet and desktop.
- Optimised AVIF and WebP images with appropriate mobile sizes.
- Scroll-controlled image-sequence animation later.
- Contact form that sends messages to the owner's email inbox.
- A stored backup of contact messages.
- Product catalogue and shopping cart.
- Order creation and payment collection.
- Hosted payment checkout so the website never handles card numbers, CVV or UPI PIN.
- Order records and verified payment webhooks.
- Legal, privacy, refund, cancellation, shipping and contact pages.
- Strong security headers, server-side validation, rate limiting and bot protection.
- Low fixed hosting cost and portability to another provider.

## Current technology

- Astro for the website.
- Tailwind CSS for styling.
- Motion for animation.
- Cloudflare Workers with static assets for hosting.
- Git and a private GitHub repository for source control.
- Wrangler for Cloudflare deployment.
- Keystatic is installed and configured as the local visual content editor.

Planned only when required:

- Hono for API routes.
- Cloudflare D1 for products, orders and contact-message records.
- Drizzle for database access and migrations.
- Razorpay hosted checkout, subject to final payment-provider decision.
- Turnstile for bot protection.
- R2 only if separate object storage becomes necessary.
- FFmpeg later for preparing scroll-animation frames.

## Accounts

Created:

- GitHub account.
- Cloudflare account.
- Existing Namecheap account holding the domain.

Payment-provider setup has not started.

## Local environment

- Local project path: C:\Users\Francis\Projects\tea-website
- Node.js: v26.13.1
- Git: 2.55.0.windows.5
- GitHub repository: https://github.com/Bakerlooms/tea-website
- Git branch: main

## Hosting

- Cloudflare Worker name: tea-website
- Temporary Workers address: https://tea-website.bakerlooms.workers.dev
- Custom Namecheap domain has not yet been connected.
- Production deployment currently uses Wrangler.
- Automatic GitHub-to-Cloudflare deployment has not yet been configured.

## Current implementation

Completed:

1. Created the Astro project from the basic starter.
2. Installed project dependencies.
3. Installed and tested Tailwind CSS.
4. Installed and tested Motion.
5. Created a basic animated Bakerlooms homepage.
6. Created the private GitHub repository and pushed the project.
7. Added Wrangler configuration.
8. Built and deployed the website to Cloudflare Workers.
9. Added a temporary pouch image.
10. Updated the first screen so the pouch appears before the brand text.
11. Configured Astro to generate AVIF and WebP pouch variants.
12. Added an entrance animation for the pouch and introductory text.

## Current pouch asset

- Keystatic-managed image directory: src/assets/managed/homepage.
- Current managed image: src/assets/managed/homepage/pouchImage.jpg.
- Original fallback image retained at src/assets/pouch.jpg.
- The owner can replace the visible pouch through the Keystatic Homepage editor.
- Homepage images selected through Keystatic remain inside the project and Git repository.
- Astro generates responsive AVIF and WebP versions during the website build.
## Current homepage

The homepage currently has:

- Homepage content loaded from src/content/homepage.yaml through the Keystatic Reader API.
- Editable brand name, product type, tagline, pouch image and pouch description.
- A warm cream background.
- The tea pouch centred in the first screen.
- A CTC Tea label.
- A Bakerlooms heading.
- Placeholder tagline: Strong, full-bodied chai for every home.
- Motion-based entrance animation.
- Responsive AVIF and WebP image generation through Astro.
- The original pouch file as a fallback if no Keystatic image is available.

The design remains an early technical test, not the final website design.
## Performance rules

- The pouch must be visible quickly without waiting for animation JavaScript.
- Images must have responsive sizes.
- Large originals must not be sent directly to small phones.
- AVIF should be preferred, with WebP fallback where appropriate.
- Below-the-fold media should load lazily.
- Scroll animation must be loaded only when needed.
- A static or reduced-frame fallback must be available for slow connections, Save-Data users and reduced-motion users.
- Avoid layout shifts by reserving image dimensions.
- Test on a real mid-range Android phone before launch.
- Checkout and forms must never depend on decorative animation.

## Security rules

- Never put secrets in browser code, GitHub or this context file.
- Use Cloudflare encrypted secrets for production credentials.
- Never trust prices submitted by the browser.
- Product prices and totals must be calculated on the server.
- Use hosted payment checkout.
- Mark an order paid only after verifying a signed payment webhook.
- Make webhook processing idempotent.
- Validate and limit all public form inputs.
- Rate-limit contact and checkout endpoints.
- Use Turnstile where appropriate.
- Keep database exports, source-code backups and original media backups.
- No public website can be guaranteed completely unhackable or flawless; use testing, monitoring, recovery and a small attack surface.

## Content editing plan

Keystatic is installed in local mode.

It should eventually allow the owner to edit:

- Brand name.
- Hero label, heading and tagline.
- Pouch image.
- Product names, descriptions, weights and prices.
- General website images.
- Contact details.
- Policy-page text.
- Future scroll-sequence content where practical.

Keystatic should store editable content in ordinary project files so the content remains portable and version-controlled.

Structural layout changes and complex animation logic will continue to be supplied as PowerShell scripts.

## Immediate next task

Cart and server-priced checkout: cart state, server-side price lookup, honour the online-orders switch, re-check availability, requote shipping with quoteShipping(), server-side quantity limits. Then the Razorpay sandbox with webhook-only order creation.

## Change log






### 2026-12-05 - Zoho email, environment resolver fix, database index repair

- `src/lib/server/env.ts` now uses a top-level `import { env } from 'cloudflare:workers'`. The previous dynamic import failed silently, which could leave `DB` unbound and make every contact submission answer "our message system is being set up".
- `src/lib/server/email.ts` rewritten for Zoho. Providers: `zoho-smtp` (default, through worker-mailer over TCP sockets) and `zeptomail` (HTTP API) for later. Cloudflare Email Routing and Resend were removed.
- Sender is now quality@bakerlooms.com, because Zoho refuses to relay mail whose From address is not the authenticated mailbox or an alias. The customer's address goes in Reply-To.
- SMTP settings are variables: `SMTP_HOST` (smtp.zoho.in for free organisations, smtppro.zoho.in for paid domain mailboxes), `SMTP_PORT` 465, `SMTP_USER`, `SMTP_PASSWORD` (application-specific password, stored as a Cloudflare secret).
- `database/schema/001_orders.sql`: removed the obsolete `contact_requests` table. Its indexes were named `idx_contact_email` and `idx_contact_created`, the same names 002 wanted, so those two indexes were never created on `contact_messages`.
- Added `database/schema/003_fix_contact_indexes.sql` to drop the stale table and rebuild the indexes on the live database.
- `GET /api/health` now returns full diagnostics when called with the `DIAG_KEY` secret (header `x-diag-key` or `?key=`), including binding status, email provider, stored message count and how many are not yet emailed. Without the key it returns only `{ok:true}`.
- Added `public/.assetsignore` and `observability.enabled` in the Wrangler config.
- `output: 'server'` and a root `main` field were deliberately NOT added. Per-route `prerender = false` is the documented approach, and pointing `main` at a file that only exists after the build is what crashed the earlier attempt.
- New tools: `tools/Set-Bakerlooms-Email-Secrets.ps1` (stores the Zoho password) and `tools/Test-Bakerlooms-Contact.ps1` (read-only live check).

### 2026-12-04 - Contact form API (Cloudflare adapter + Vite plugin, D1 storage)

- Confirmed the project uses @astrojs/cloudflare v13/v14 on @cloudflare/vite-plugin. The adapter sets `main` and the ASSETS binding itself and writes its own wrangler.json into the build output, which `wrangler deploy` reads. Setting `main`/`assets` in the root config broke the earlier builds; both are now left to the adapter.
- Root wrangler config: added `nodejs_compat` and the D1 binding `DB` only. Any stale `_worker.js` main field is stripped.
- D1 database `bakerlooms-db` (id `000cd3fa-3bb8-430d-911d-2021f36a02b2`) bound as `DB`, schema applied locally and remotely.
- Server modules in `src/lib/server/`: validate, hash, db, ratelimit, turnstile, email, contact, env (binding resolver that works with both `locals.runtime.env` and `cloudflare:workers`).
- `POST /api/contact`: same-origin check, 20 KB cap, JSON and form encoding, rate limit 5 per IP per 10 minutes, honeypot and timing traps, Turnstile (skipped until configured), store in D1 first, then email. Email failure never fails the request.
- `GET /api/health`: `{ok:true}` publicly; binding details in dev only.
- `ContactForm.astro` added to the contact page; `/contact/sent` thank-you page for the no-JavaScript path.
- `database/schema/002_contact_messages.sql` is the authoritative contact table.
- `.dev.vars` created locally with a random IP salt (gitignored); `.dev.vars.example` documents every variable.
- Follow-up: the old "form will be added when configured" placeholder line on the contact page can be removed on the next edit.

### 2026-12-04 - Footer, legal pages, shipping rate table, orders schema

- Keystatic singleton `Footer` (`src/keystatic/footer.ts`, data `src/content/footer/index.json`, read by `src/lib/footer.ts`): tagline, toggles for business details / FSSAI / GSTIN / contact / social, link columns, legal column heading, auto-list legal pages, payment note, copyright with `{year}`, bottom small print. Rendered by `Footer.astro` which is now included in BaseLayout.
- Keystatic collection `Legal pages` (`src/keystatic/legal.ts`, entries `src/content/legal/<slug>.json`, read by `src/lib/legal.ts`): title, order, show in footer, last updated, summary, intro, numbered sections (heading, text, bullets), closing text, contact block toggle, pincode checker toggle, SEO fields, noindex. Pages served at `/policies/<slug>` by `src/pages/policies/[slug].astro`; index at `/policies`.
- Seeded empty legal pages: terms, privacy, refunds, shipping. All text to be entered by the owner. Refunds are not offered; the owner writes the policy accordingly. Empty pages show a "being prepared" notice.
- Keystatic singleton `Shipping and delivery charges` (`src/keystatic/shipping.ts`, data `src/content/shipping/index.json`, read by `src/lib/shipping.ts`): mode (flat / pincode table / courier API), charge label, free-above threshold, flat rate, pincode rate table (zone label, match by exact / prefix / range, base charge, hidden extra charge, delivery estimate, COD flag, enabled), weight steps with hidden add-on, overweight add-on, unlisted pincode handling with default base + hidden extra, unserviced message, COD switch and fee, courier provider name (keys are Worker secrets, never in Keystatic), fallback to table if courier fails, pending message, checker heading and button, pickup option, dispatch note.
- Extra charges are never displayed separately. `quoteShipping()` returns a single `charge` = base + extra + weight add-on, shown under one label. The database keeps `shipping_base_paise` and `shipping_extra_paise` separately for the owner's records only.
- `src/pages/shipping-rates.json.ts` publishes a static JSON of combined totals (never the split) for the browser checker. `PincodeChecker.astro` is on every product page (uses the product weight) and on any legal page with the checker toggle on. Checkout must requote on the server with `quoteShipping()`; the browser figure is a preview only.
- `database/schema/001_orders.sql` (not yet applied): customers, addresses (shipping and billing), orders, order_items (sku, unit weight, packaging type, qty, max qty at purchase, unit price, line total, hsn, bulk acknowledgement + time), payment_events (unique event id for idempotency), contact_requests, and view `order_lookup` so any one of name / email / phone / pincode / order number returns the full order. Money stored in paise as integers.
- `database/ORDER_NUMBERS.md`: order number = `BL-` + 10 random characters from an unambiguous alphabet, generated server-side with `crypto.getRandomValues` only after webhook signature verification, UNIQUE index with retry on collision, never edited.
- No customer accounts. Customers are rows keyed by details, not logins.

### 2026-12-04 - Store settings singleton and full product schema

- Added Keystatic singleton `Store settings` in `src/keystatic/settings.ts`, data at `src/content/settings/index.json`, read by `src/lib/settings.ts`.
- Store settings controls: accept online orders (global switch), message when ordering is off, sold out badge text, always show marketplaces, marketplace heading and note, default marketplace links (name, URL, logo, alt, note, enabled), announcement bar (on/off, text, link), tea page heading and intro, currency symbol, business details (legal name, trade name, address, FSSAI, GSTIN, phone, WhatsApp, email, support hours), shipping summary, free-shipping threshold, flat rate, dispatch time, returns summary, payments enabled flag, payment methods note, reasons-to-buy strip, site name, default SEO title/description/share image, X handle, analytics ID (stored only), social links.
- Products schema (`src/keystatic/products.ts`) expanded with: brand, hidden, per-product online ordering switch, badge, MRP, price note, min qty, net quantity label, pack type, gallery, ingredients, shelf life, storage, country of origin, product FSSAI (falls back to store), manufacturer details (falls back to store address), HSN code, brewing instructions, tasting notes, best for, specification rows, FAQs, use-default-marketplaces toggle, per-product marketplace links, SEO title/description/share image, search keywords, noindex, related products.
- Sold-out logic in `availability()` (`src/lib/products.ts`): store switch off OR product switch off OR out of stock = sold out. Sold-out products show the badge under the image on `/tea` and on the product page, the quantity form is replaced by a message, and marketplace buttons appear (per-product links merged with store defaults unless the product opts out). `alwaysShowMarketplaces` shows them even when ordering is on.
- New components: `src/components/shop/AnnouncementBar.astro` and `src/components/shop/MarketplaceLinks.astro`. Marketplace links open in a new tab with `rel="noopener nofollow"`.
- Product pages emit schema.org Product JSON-LD (name, sku, brand, image, weight, offer with InStock/OutOfStock when a price exists).
- Logos for marketplaces upload to `public/images/marketplaces/`, settings images to `public/images/settings/`.
- Cart stub still writes to `localStorage` `bakerlooms_cart` (now also stores `minQty`). Server checkout must re-check `availability()` and the store switch before accepting any order.
- Nothing yet reads `paymentsEnabled`, `analyticsId`, `freeShippingThreshold` or `flatShippingRate`; they are stored for the checkout and layout work.

### 2026-12-03 - Product pages and Keystatic products collection

- Added Keystatic collection `products` in `src/keystatic/products.ts`, registered in `keystatic.config.ts`.
- Product entries are JSON files at `src/content/products/<slug>.json`. Images upload to `public/images/products/`.
- Fields per product: name, slug, SKU, weight (g), price (blank until set), max qty per order, branded flag, plain-packaging acknowledgement flag, in-stock toggle, sort order, short description, long description, features list, packaging note, image and alt text.
- Products created: `bakerlooms-ctc-250g` (250 g retail, max 10/order) and `bakerlooms-ctc-5kg-bulk` (5 kg plain pack, max 5/order, acknowledgement required).
- Added `src/lib/products.ts`: reads JSON entries, exposes `getAllProducts`, `getProduct`, `formatWeight`, `formatPrice`, `paragraphs`.
- Replaced `src/pages/tea.astro` with `src/pages/tea/index.astro` (product grid) and `src/pages/tea/[slug].astro` (detail page). Old file is in the backup folder.
- Quantity selector is clamped server-side to `maxQty`. 5 kg products show a plain-packaging acknowledgement modal before adding to order.
- Selections stored in `localStorage` under `bakerlooms_cart`: slug, sku, name, qty, maxQty, bulkPackagingAcknowledged, acknowledgedAt, updatedAt. This is a stub until the server cart is built. Billing must re-read prices and qty limits from the server and must record `bulkPackagingAcknowledged` against every 5 kg order line.
- Prices intentionally null, show "Price coming soon". Set them in Keystatic when ready.
- No claims or guarantees in product descriptions: blend of selected CTC teas from estates across India, taste, colour and aroma only.

### 30 November 2026: Initial project record

- Added this permanent AI handover and project-context file.
- Recorded all known decisions, requirements, completed work and future plans from the website-building conversation.
- Established the rule that this file must be updated with every website change.
### 30 November 2026: Installed Keystatic dependencies

- Added React and Markdoc integrations required by Keystatic.
- Installed @keystatic/core and @keystatic/astro.
- Keystatic configuration and the editing screen are the next task.
### 30 November 2026: Installed Keystatic dependencies

- Added React and Markdoc integrations required by Keystatic.
- Installed @keystatic/core and @keystatic/astro.
- Keystatic configuration and the editing screen are the next task.
### 1 December 2026: Configured the local Keystatic editor

- Added the Keystatic integration to Astro development mode.
- Keystatic is intentionally local-only; its editing interface is excluded from production builds.
- Created an editable Homepage section.
- Added fields for the brand name, product type, tagline, pouch image and image description.
- Created the initial content file at src/content/homepage.yaml.
- Configured uploaded homepage images to be stored under public/images/homepage.
- Confirmed that the existing static Cloudflare deployment architecture remains unchanged.
- The public homepage is not yet connected to these fields; that is the next task.
### 1 December 2026: Confirmed the Keystatic dashboard

- Fixed the development-mode configuration that initially caused a 404 error.
- Confirmed that the local Keystatic dashboard opens at http://127.0.0.1:4321/keystatic.
- The local development server must remain running while Keystatic is used.
- The next task is to connect the public homepage and pouch image to the Keystatic fields.
### 1 December 2026: Connected the homepage to Keystatic

- Connected the public homepage to the Keystatic Homepage singleton.
- The brand name, product type, tagline, pouch image and image description are now editable through Keystatic.
- Moved the managed pouch copy into src/assets/managed/homepage.
- Retained src/assets/pouch.jpg as a safe fallback.
- Kept the pouch inside Astro's asset pipeline so responsive AVIF and WebP images are generated during builds.
- Confirmed that the production website builds successfully.
- The pouch remains the first product visitors see.
### 1 December 2026: Published website update

- Summary: Added the safe publishing workflow and published the editable Bakerlooms homepage
- Files included in this update:
- .gitignore
- AI_WEBSITE_CONTEXT.md
- Publish-Bakerlooms.ps1
- src/assets/managed/homepage/pouchImage.jpg
- src/assets/managed/homepage/pouchImage.png
- src/content/homepage.yaml
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 1 December 2026: Added one-click Keystatic editor access

- Created tools/Open-Bakerlooms-Editor.ps1.
- Created an Edit Bakerlooms Website shortcut on the Windows desktop.
- The launcher starts the Astro development server if it is not already running.
- The launcher waits for Keystatic to become available, then opens http://127.0.0.1:4321/keystatic.
- The development-server PowerShell window must remain open while editing.
- The desktop shortcut is local to the owner's computer; the reusable launcher script is stored in GitHub.
### 1 December 2026: Published website update

- Summary: Added a one-click Keystatic website editor launcher
- Files included in this update:
- AI_WEBSITE_CONTEXT.md
- tools/
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 1 December 2026: Added the site foundation and expanded the editor

- Added src/layouts/BaseLayout.astro with shared head tags, page title, description, Open Graph tags, skip link, header, footer and scroll-reveal script.
- Added src/components/Header.astro with sticky navigation, active-link styling and an accessible mobile menu.
- Added src/components/Footer.astro with brand summary, contact details, policy links, social links, FSSAI line and copyright.
- Added src/components/Prose.astro for simple editor-written text, supporting ## headings and - bullet lines.
- Added src/lib/site.ts exporting the shared Keystatic reader and site settings with safe defaults.
- Added src/lib/managed-images.ts to resolve Keystatic-selected images into Astro optimised images.
- Added src/lib/text.ts to convert plain editor text into headings, lists and paragraphs.
- Scroll reveal uses IntersectionObserver plus Motion, respects prefers-reduced-motion, and keeps content visible when JavaScript is unavailable.
- Expanded Keystatic with site settings, an extended homepage, about page, contact page, four policy pages and a products collection.
- Homepage now supports editable highlights, story sections and a closing call to action.
- Rebuilt the homepage on the shared layout while keeping the pouch as the first thing visitors see.
### 1 December 2026: Added the editable tea, about, contact and policy pages

- Added the public Our Tea page at /tea.
- Added the public About page at /about.
- Added the public Contact page at /contact.
- Added editable draft Terms and Conditions, Privacy, Refunds and Cancellations, and Shipping policy pages.
- Added an editable products collection to Keystatic.
- Added the first draft Bakerlooms CTC Tea product with no invented price or pack weight.
- The first product is marked Coming soon and cannot be purchased.
- Copied the temporary pouch image into the Keystatic-managed products image directory.
- Product cards support optimised AVIF and WebP images, pack sizes, prices, descriptions, stock status and display ordering.
- Contact details are read from the shared Site Settings editor.
- The contact page does not expose a non-working form. Its secure form-to-inbox function remains a later server-side task.
- Policy pages are visibly marked as drafts because legal business details, delivery rules and refund rules are not yet confirmed.
- Added a shared policy-page component.
- Added a custom 404 page.
- Added public/robots.txt.
- Confirmed that all public pages are produced by the Astro build before publication.
- The scroll-controlled image sequence has not been implemented because the creative concept and source images are still undecided.
### 1 December 2026: Repaired and validated the expanded website

- The first publication attempt for the expanded website failed during the Astro build.
- The previous live Cloudflare deployment remained safe and unchanged during the failure.
- Corrected malformed content in src/content/contact.yaml.
- Ensured that src/content/products exists.
- Ensured that the draft Bakerlooms CTC Tea product record and temporary product image exist.
- Scanned editable content files for accidental pasted PowerShell code.
- Confirmed that the homepage, tea, about, contact, four policy pages and custom 404 page are generated successfully.
- Changed the update workflow so future large changes run inside one guarded PowerShell operation.
- A failed validation must stop GitHub publication and Cloudflare deployment.
## Confirmed domain and email

- Public domain: bakerlooms.com.
- Registrar: Namecheap.
- Cloudflare will become the authoritative DNS provider while registration remains at Namecheap.
- Existing email provider: Zoho Mail.
- Existing business inbox: quality@bakerlooms.com.
- Website contact messages must be delivered to quality@bakerlooms.com.
- Zoho Mail must remain operational throughout the DNS migration.
- Before changing nameservers, the exact Zoho MX, SPF, DKIM and domain-verification records must exist in Cloudflare DNS.
- Current public DNS snapshot: backups/dns-before-cloudflare-2026-12-01.txt.
- Reusable domain test: tools/Test-Bakerlooms-Domain.ps1.
### 1 December 2026: Prepared the custom domain and Zoho Mail migration

- Confirmed bakerlooms.com as the Bakerlooms public domain.
- Confirmed Namecheap as the registrar.
- Confirmed Zoho Mail as the existing email provider.
- Added quality@bakerlooms.com to the editable website settings.
- Confirmed quality@bakerlooms.com as the destination for future website contact messages.
- Created a pre-migration DNS snapshot under backups.
- Created tools/Test-Bakerlooms-Domain.ps1 for website, nameserver, MX and TXT checks.
- Established that nameservers must not be changed until Cloudflare contains the exact Zoho Mail records.
### 1 December 2026: Published website update

- Summary: Added the Bakerlooms domain, Zoho contact email and DNS migration safeguards
- Files included in this update:
- AI_WEBSITE_CONTEXT.md
- backups/
- src/content/site-settings.yaml
- tools/Test-Bakerlooms-Domain.ps1
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 1 December 2026: Postponed the custom-domain migration until launch preparation

- Decided to continue development at https://tea-website.bakerlooms.workers.dev.
- No Namecheap nameserver changes have been made.
- bakerlooms.com and quality@bakerlooms.com remain on their existing DNS configuration.
- Zoho Mail must remain uninterrupted throughout development.
- The Cloudflare DNS migration, Worker custom domain and www redirect will be completed together near launch.
- The domain will be connected before production payment activation.
### 1 December 2026: Added brand typography, the scroll story and the full homepage structure

- Added the Fraunces and Inter web fonts, loaded with preconnect and display swap.
- Defined font tokens in src/styles/global.css using the Tailwind theme block.
- Added a canonical link, Open Graph URL and the site address to the Astro configuration.
- Installed @astrojs/sitemap and enabled automatic sitemap generation.
- Updated public/robots.txt to reference the sitemap.
- Added src/components/ScrollStory.astro, a scroll-controlled picture-sequence section.
- The scroll story reads numbered pictures from src/assets/managed/scroll and optimises them to WebP at build time.
- While that folder is empty, the section shows an editable still picture with a gentle scroll-linked scale, so the website always works.
- The scroll story is disabled automatically for reduced-motion users and for browsers reporting Save-Data or a 2G connection.
- Frames are preloaded before sequence playback begins, and scroll handling is throttled with requestAnimationFrame.
- Added src/assets/managed/scroll/README.txt with the frame naming and shooting rules.
- Expanded the Keystatic homepage with a scroll-story group, brewing steps and a common-questions list.
- Rebuilt the homepage with hero, highlights, scroll story, story sections, brewing steps, an accessible questions accordion and the closing call to action.
- Replaced the placeholder draft wording with publishable copy that contains no invented claims, prices, awards or origin facts.
- Kept the pouch as the first thing visitors see.
- Build validation now also checks the sitemap, robots file and key homepage content before publication.
### 2 December 2026: Published website update

- Summary: Added brand fonts, the scroll story section and the full homepage structure
- Files included in this update:
- AI_WEBSITE_CONTEXT.md
- astro.config.mjs
- keystatic.config.ts
- package.json
- package-lock.json
- public/robots.txt
- src/assets/managed/scroll/
- src/components/ScrollStory.astro
- src/content/homepage.yaml
- src/layouts/BaseLayout.astro
- src/pages/index.astro
- src/styles/global.css
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 3 December 2026: Published website update

- Summary: Add product pages, Keystatic products collection and bulk packaging acknowledgement
- Files included in this update:
- .gitignore
- AI_WEBSITE_CONTEXT.md
- keystatic.config.ts
- public/images/
- src/content/products/bakerlooms-ctc-250g.json
- src/content/products/bakerlooms-ctc-5kg-bulk.json
- src/keystatic/
- src/lib/products.ts
- src/pages/tea.astro
- src/pages/tea/
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 4 December 2026: Published website update

- Summary: Add store settings, full product schema, sold-out mode and marketplace links
- Files included in this update:
- AI_WEBSITE_CONTEXT.md
- keystatic.config.ts
- public/images/marketplaces/
- public/images/settings/
- src/components/shop/
- src/content/products/bakerlooms-ctc-250g.json
- src/content/products/bakerlooms-ctc-5kg-bulk.json
- src/content/settings/
- src/keystatic/products.ts
- src/keystatic/settings.ts
- src/lib/products.ts
- src/lib/settings.ts
- src/pages/tea/[slug].astro
- src/pages/tea/index.astro
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 4 December 2026: Published website update

- Summary: Add footer, legal pages, shipping rate table, pincode checker and orders schema
- Files included in this update:
- AI_WEBSITE_CONTEXT.md
- database/
- keystatic.config.ts
- src/components/Footer.astro
- src/components/shop/PincodeChecker.astro
- src/content/footer/
- src/content/legal/
- src/content/shipping/
- src/keystatic/footer.ts
- src/keystatic/legal.ts
- src/keystatic/shipping.ts
- src/lib/footer.ts
- src/lib/legal.ts
- src/lib/shipping.ts
- src/pages/policies/[slug].astro
- src/pages/policies/index.astro
- src/pages/shipping-rates.json.ts
- src/pages/tea/[slug].astro
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 4 December 2026: Published website update

- Summary: Add contact form API: D1 storage, rate limit, traps, email adapter
- Files included in this update:
- .dev.vars.example
- AI_WEBSITE_CONTEXT.md
- astro.config.mjs
- database/schema/001_orders.sql
- database/schema/002_contact_messages.sql
- package.json
- package-lock.json
- src/components/ContactForm.astro
- src/lib/server/
- src/pages/api/
- src/pages/contact.astro
- src/pages/contact/
- src/pages/policies/[slug].astro
- wrangler.jsonc
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
### 5 December 2026: Published website update

- Summary: Zoho email, static env resolver, contact index repair, protected health endpoint
- Files included in this update:
- .dev.vars.example
- AI_WEBSITE_CONTEXT.md
- database/schema/003_fix_contact_indexes.sql
- package.json
- package-lock.json
- public/.assetsignore
- src/lib/server/email.ts
- src/lib/server/env.ts
- src/pages/api/contact.ts
- src/pages/api/health.ts
- tools/Set-Bakerlooms-Email-Secrets.ps1
- tools/Test-Bakerlooms-Contact.ps1
- wrangler.jsonc
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.

### 05 December 2026 - Runtime and Keystatic recovery

- Cloudflare runtime logs confirmed that the removed
  Astro.locals.runtime.env interface caused HTTP 500 errors.
- The environment resolver now uses the direct Cloudflare
  Workers environment import exclusively.
- Local npm run dev enables Keystatic without the
  Cloudflare adapter.
- Production builds and previews retain the Cloudflare adapter.
- Removed the duplicate legacy product collection declaration
  that overrode the complete JSON product collection.
- Existing product content files have been retained.
- Added Store settings, Shipping, Footer and Legal records
  to the Keystatic navigation.
- Corrected singleton paths to match existing index.json files.
- No dependency versions, database schemas, DNS records,
  credentials or animation files were changed.
- Local editor, production preview and live endpoint
  validation are required before declaring recovery complete.
- Legacy policy routes and missing product detail routes
  remain subject to a separate audit.

### 2026-12-05 12:32 - Foundation recovery batch

- Owner confirmed that runtime repair build passed and local Keystatic opened.
- Restored static product detail pages from the current JSON catalogue. Checkout remains unavailable until server-priced cart and checkout are implemented.
- Legal pages now use current JSON records; old YAML drafts remain available as a fallback and in the legacy editor group. Empty legal pages remain drafts and noindex.
- Unconfigured shipping returns pending, rather than implying free shipping. No prices, actual shipping charges or DNS changes were introduced.
- Contact API rejects malformed/non-object JSON, oversized request bodies and cross-origin requests; diagnostic key accepted only via header.
- Guarded publisher runs a build, local Worker smoke tests, Git backup, deployment and live HTTP checks. See tools/bakerlooms-verify.py.
- Actual contact message storage and SMTP delivery can be checked with tools/bakerlooms-verify.py contact-test (one explicitly labelled test); inbox arrival remains a manual check. Concurrency-safe rate limiting, email retries, cart/checkout, legal/business facts, security headers/CSP, domain and animation still require verification or implementation.
- Future updates should be grouped into large compatible, guarded batches. Use this file and current Git status/log as the handover; never include secrets.
- These changes are candidates until the local and live verification commands pass.

### 2026-12-05 12:32 - Publication candidate

- Foundation recovery, product pages, legal pages, shipping safety and API validation
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.


### 05 December 2026 - HTTPS verification transport recovery

- Foundation publisher encountered an SSL-related Python
  HTTP verification failure.
- Verification requests now use Windows curl.exe.
- HTTPS certificate verification remains enabled.
- Local loopback requests bypass proxy settings.
- Protected diagnostic headers are supplied through standard
  input, not included in URLs or process arguments.
- Protected requests do not follow redirects.
- HTTP response status and body validation remain active.
- Existing foundation source changes are preserved.
- Actual deployment and email delivery must still be verified.

### 2026-12-05 13:01 - Publication candidate

- Foundation recovery and Windows HTTPS verification
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 05 December 2026 - Backend and sandbox commerce implementation

- Prior verified revision ef2119c passed 15 public routes; D1 stored a contact; no email provider active. Owner verified quality@bakerlooms.com as Cloudflare destination. Retain Zoho Forever Free; do not use ordinary SMTP for automation or move DNS early.
- Added persistent versioned cart, server quote, integer-paise totals, quantity caps, stock and store switches, bulk acknowledgement, pincode/weight shipping breakdown and guest shipping/billing details. Existing prices and rates preserved.
- Added test-only Razorpay order creation, private checkout snapshots, raw-body HMAC webhook and atomic order creation in existing orders/customer/address/item/payment_events tables. Order references generated only from verified capture. Replay/duplicate provider IDs guarded. Sandbox is disabled until explicit secrets and CMS switch are set. Live keys intentionally rejected.
- Added private Wrangler CLI for contact/order search, status updates, pending notifications and backups, not a public admin dashboard.
- Cloudflare free contact notification provider prepared but unbound until approved sending domain is ready. Existing messages preserved, no customer email sending or DNS changes.
- Added automated unit, SQLite webhook/transaction and local/live HTTP smoke checks. Publication candidate; actual results recorded in backend report.
- Read database/BACKEND_SETUP.md for setup, sandbox testing, remaining launch blockers and admin operations. No real payment, email delivery, live refund, COD, or shipping courier integration verified or enabled.

### 05 December 2026 - Revised business model and publishing

- Supersedes every earlier plan for the 5 kg product. Retire BL-CTC-5KG completely from the catalogue, related links and purchase path; keep historical database schema/records and Git history. The earlier two-SKU backend is already deployed at 9058d02; this update supersedes its bulk purchasing path while preserving checkout and webhook functionality.
- Retail product remains 250 g, max 10 per order; actual prices and shipping rates not invented.
- Bulk Order is enquiry-only, quantity in kg, name, company/shop, phone, email, optional WhatsApp with same-phone checkbox and message. Uses existing validated D1 contact pipeline, source bulk-order, subject Bulk Order Enquiry and labelled structured details in message body. No price/payment. Future private dashboard should distinguish these from general contacts.
- Added Keystatic Articles collection with title, subtitle, summary, date, author, draft/publish toggle, SEO fields and native Markdoc rich text links. Published articles alone have public routes. Local editing followed by guarded publication.
- Owner requests browser-based private business console (orders, customer search, bulk enquiries, contacts, activity, analytics); no customer details in Keystatic files or Git. Keep local editor private.
- Research recommendation: GA4 standard for aggregate acquisition, conversions and engagement; optional Microsoft Clarity for consented UX heatmaps; Search Console/Bing Webmaster Tools for search performance; custom event tags for section dwell, CTA clicks and articles; private dashboard combines authorized reports with D1 counts. No tracking service or credentials activated by this patch. Never collect typed form values or customer details in analytics. Unknown source stays unknown; QR codes use tagged URLs.
- Retain free-only email destination setup, Zoho mailbox and deferred DNS migration.
- Source candidate only until build, local and live tests pass. Checkout/payment backend adapted for retail-only sales; historical order columns retained for compatibility. Local read-only business console added (tools/bakerlooms-owner.py); loopback random URL, live authenticated Wrangler queries, no public admin route. Write operations, analytics data integration, article publishing workflow verification and consent remain outstanding.

### 2026-12-05 14:44 - Retail/bulk/articles local closeout

- Ten commerce tests, local Worker checks, Keystatic-created test draft exclusion and published article hyperlink rendering passed. Test draft backed up and removed before publication.
- Labelled local bulk test stored exactly once with source, quantity and same-phone WhatsApp confirmed. Private read-only console queries verified against live D1.
- Live deployment and live bulk storage verification remain pending. Email sending, DNS migration, Turnstile, sandbox end-to-end payment and analytics activation remain pending.
- Outstanding sequence: finish current release and live bulk test; reconcile test-mode Razorpay credentials, real prices and shipping configuration without live payments; configure spam/security and business console operational controls, refunds/reconciliation, inventory and retention; prepare GA4/Clarity consent and article/CTA tracking and owner reports; finish real business/legal content and cinematic assets; compare existing Namecheap DNS and Cloudflare DNS against backups/dns-before-cloudflare-2026-12-01.txt before nameserver change; preserve Zoho MX/SPF/DKIM/verification and other records, check DNSSEC, attach Worker custom domain and www redirect, verify HTTPS/mail and activate free Cloudflare owner notifications; final sandbox/live readiness checks, search tools and go-live approval. Customer email solution remains unresolved under free-only constraints.

### 2026-12-05 14:45 - Publication candidate

- Verified retail-only commerce, bulk enquiries, articles and private business console
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.


## Authoritative handoff and incident reconciliation — 5 December 2026

This section supersedes conflicting older descriptions, but older entries remain historical evidence. Owner requires the existing `AI_WEBSITE_CONTEXT.md` to be the cumulative, local and GitHub-synchronized project record: requirements, design choices, dependencies/versions, files, commands, incidents (symptom, root cause, repair and evidence), tests, deployments, external settings, rollback and open tasks. Never claim an operation succeeded without evidence. After each change batch record local versus deployed versus externally activated status; commit reviewed source and journal to main and push; after verification append the actual outcome with release commit and test results, commit/push the documentation separately if needed. If push fails, retain the local record and report pending sync. Do not overwrite earlier history. Do not commit secret values, private D1 records/backups, raw private reports or account credentials. Store those separately and only document names, provisioning and recovery procedures. Do not treat a GitHub push as a Worker deployment.

### Reconciled incidents and verified milestones (historical)

- Local Keystatic `exports is not defined` in Cloudflare runner and live health/contact HTTP 500: runtime log showed Astro v6+ removed `Astro.locals.runtime.env`. Replaced env resolver with static `cloudflare:workers` binding; local editor runs without Cloudflare adapter; production keeps adapter. Removed duplicate products collection and corrected singleton paths. Build and local editor subsequently verified. Initial repeated repair correctly stopped on dirty Git state; reviewed expected changes instead of resetting.
- Foundation: restored JSON-backed product detail routes and legal routes; old YAML fallback retained, drafts noindex; unconfigured shipping fails closed; malformed/non-object/oversized/cross-origin contact submissions rejected; diagnostic key only via header. Windows Python HTTPS failure `_ssl.c:1010` during publication resolved by using Windows `curl.exe` verification transport, preserving TLS checking and avoiding secret headers in arguments; recovery commit `ef2119c52d87381d1e5de676aa7fc8f5eb1ff481`. Original transcript reports omitted native command output; later direct Python report verified 15/15 live routes, production Keystatic 404, protected D1 query and local/origin tracking commit match. `bakerlooms-final-verification.txt` recorded one stored contact, zero emailed, provider none, SMTP password missing, IP salt set, Turnstile not configured. A completed smoke test does not establish inbox delivery.
- Owner is retaining Zoho Mail Forever Free; displayed SMTP smtp.zoho.in, port 465 SSL or 587 TLS, authentication required. Do not enable automated Zoho SMTP or buy an email subscription. Owner confirmed Cloudflare destination verification for quality@bakerlooms.com. Free Cloudflare owner notification adapter prepared, binding/sending domain not activated. Proposed `notifications@send.bakerlooms.com`; do not change existing Zoho MX records; no DNS migration yet. Free sending to verified destinations only; arbitrary customer emails still unresolved. Contact and bulk messages remain stored, not automatically retried. SMTP instructions from earlier history superseded.
- Commerce updater succeeded: commit `9058d02817d19e6da40d9a0bf040f1567811cb55` pushed, deployed Worker version `2077fbbb-5323-43fe-98ad-a3354d42c557`, nine offline tests passed, local and remote additive `database/schema/004_checkout.sql` verified, local/live Worker checks passed. Private remote D1 backup created outside repository in `Bakerlooms-private-backups`. Counts then: 0 orders, 0 pending sandbox checkouts, 1 contact unsent. Real and sandbox payments not activated. Evidence: `bakerlooms-backend-results.txt` (owner's local report). Existing payment/order tables must not be dropped.
- Owner changed business model: no 5 kg purchasable product or separate product page, references or bulk acknowledgement in retail cart; preserve historical schema columns/data only. Bulk Order header/mobile and tea listing link go to `/bulk-order/`, form name, phone, email, WhatsApp, same-as-phone checkbox, quantity kg, company/shop, message. Store using validated contact pipeline with source `bulk-order`; no automated bulk price/payment. Retired SKU and slug rejected even if stale carts or CMS changes; remove from persistent cart. Retail 250 g remains. Original bulk/articles updater expected `ef2119c`, stopped before modifications on `9058d02`; do not rerun old updater or roll back commerce. Corrected updater applied 26 files plus product deletion; 10/10 offline tests, build, local HTTP tests passed including retired SKU/route rejection and invalid/cross-origin bulk rejection. Evidence: `bakerlooms-retail-bulk-articles-results.txt`.
- Article publishing uses Keystatic Markdoc with title, subtitle, slug, summary, author/date, published flag, body with hyperlinks, SEO title/description; drafts excluded. Cover/category/tag/related content enhancements pending. Owner-created draft was temporarily published locally to verify internal `/tea/` and external `https://example.com/` links, then restored, backed up and removed. Local closeout passed; exactly one labelled local bulk test stored with source, 25 kg and same-phone WhatsApp verified. Six private read-only console queries (overview, orders, contacts, bulk, pending, search) rendered against live D1 via authenticated Wrangler; no customer data copied to report. Empty article collection warning after removing draft is expected; final build passed. Evidence: `bakerlooms-closeout-local.txt` and `bakerlooms-publication-diagnostics.txt`. No live closeout yet at this point.
- Publication failed at `git diff --cached --check` (exit 2): `src/pages/api/bulk-order.ts:21: trailing whitespace`, a space-only line generated by the updater. Unstaged check returned 0; all 27 expected changes staged, HEAD still `9058d02`; no live deployment from this attempt. This is not a runtime or line-ending configuration failure. Repair only the offending whitespace, keep Git checks enabled, re-stage, check staged and unstaged diffs before build, commit/push/deploy, run live closeout; do not reset or repeat local synthetic submissions. The recovery script records actual outcomes separately.

### Rebuild and recovery runbook (source is authoritative)

- Existing private repo `https://github.com/Bakerlooms/tea-website`, branch main; Windows PowerShell project `C:\Users\Francis\Projects\tea-website`. Obtain authorized GitHub access and clone into a clean directory; alternatively use a committed-source ZIP or portable handoff export. Never upload private database dumps or credentials. Git history is retained in GitHub, not in the source ZIP. `tools/bakerlooms-handoff.py` exports the committed journal, tracked source ZIP, SHA-256 manifest and an optional single-file Markdown with embedded archive outside the repository. Regenerate after each synchronized batch. Review tracked contents before sharing; the export is not a guarantee against accidentally committed secrets.
- Use Node 26.13.1 and Python 3.12 (observed Windows environment), Git and npm; lockfile is source of exact dependency versions (observed Astro 7.4.13, @astrojs/cloudflare 14.4.10, Keystatic Astro 6.0.0/core 0.6.10, React 19.3.1, Tailwind 4.3.5, Wrangler 4.170.0). Run `npm ci` from cloned source, not a wholesale dependency upgrade. Use `npm run dev` for Keystatic local editor (`/keystatic`) or existing editor shortcut; stop editor before build. Production editor must stay excluded. Run `npm run build`; generated Worker config `dist/server/wrangler.json`, static assets `dist/client`. Do not manually substitute old root main/assets settings. Run `node --test tools/test-commerce.mjs tools/commerce-db-test.mjs tools/commerce-webhook-test.mjs` and `python -X utf8 tools/bakerlooms-verify.py local`. Inspect original `wrangler.jsonc`, adapter and generated configuration for each target.
- Cloudflare account: authenticate with `npx.cmd --no-install wrangler login`; existing Worker `tea-website`, current URL `https://tea-website.bakerlooms.workers.dev`, D1 `bakerlooms-db` binding `DB`, adapter-generated SESSION/KV and IMAGES/ASSETS. For a genuinely new account create D1 (`npx.cmd --no-install wrangler d1 create bakerlooms-db`), configure new database ID and correct Worker name/account and required generated bindings; do not reuse someone else's resource IDs. Verify scope and database identity before any migration. For a new empty D1 apply `database/schema/001_orders.sql`, `002_contact_messages.sql`, `003_fix_contact_indexes.sql`, `004_checkout.sql` in numeric order using `npx.cmd --no-install wrangler d1 execute DB --local --file database/schema/<file>` for preview, and separately `--remote` for a new authorized production database after backup and approval. For an existing database inspect schema first and apply only unapplied migrations. Do not restore or export real customer records to an AI; owner controls private backups. Use `tools/bakerlooms-admin.py backup` outside Git, verify backup access and recovery separately.
- Recreate secrets securely, not from this journal: `IP_SALT`, `DIAG_KEY` required; local `.dev.vars` ignored, production via `npx.cmd --no-install wrangler secret put NAME --name tea-website`; never echo values. Inspect current code for other secret names. Sandbox keys `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_TEST_ENABLED` (keep false until approved test). See `database/BACKEND_SETUP.md`; ensure test-only webhook, captured INR, verified HMAC, D1 batch and duplicate controls. No live key acceptance yet. No invented prices, shipping or legal facts; pending shipping and unpriced products fail closed. Production deployment requires reviewed staged source, diff checks, passing build/preview, authorized Git push, `npx.cmd --no-install wrangler deploy` and `python -X utf8 tools/bakerlooms-verify.py live`. Recheck actual Worker URL, custom domain and canonical settings for a new account. Do not deploy to a production domain without authorization. Verify health, protected D1 reads, retired SKU, current routes, draft privacy, contact/bulk storage, checkout protections and private console. Preserve actual source and report hashes/revision; treat docs-only commits separately from Worker source version.
- Business console runs locally with Wrangler authentication (`python tools/bakerlooms-owner.py`), not a public admin route. Private data remains in D1. CLI and backup commands in backend guide. Future publishing must log local/remote checks and errors in this journal, not just a candidate summary. Local reports are in owner home directory; retain evidence privately and write sanitized findings here.
- DNS: registration remains Namecheap; before migration compare current Namecheap and Cloudflare DNS to `backups/dns-before-cloudflare-2026-12-01.txt` and use `tools/Test-Bakerlooms-Domain.ps1`. Check DNSSEC/DS, exact MX priorities, SPF/DKIM/DMARC/verification and all other records; no changes until reviewed. Set Cloudflare-assigned nameservers at Namecheap only after preserving records; verify activation, attach Worker to apex, www redirect and HTTPS, canonical URLs, sitemap and mail both directions. Then configure approved sending subdomain and `BAKERLOOMS_MAIL` restricted to verified owner recipient, `EMAIL_PROVIDER=cloudflare`, `CONTACT_FROM` per current official binding schema. Do not replace Zoho MX. Test owner notification and safe retries. Free customer email limitation remains. External account login, ownership verification, business approvals, actual secrets and assets cannot be reconstructed from a document alone.

### Remaining owner requirements and backlog (not yet implemented/verified unless explicitly stated)

- Finish current release live verification, then controlled Razorpay sandbox end-to-end test and reconcile; genuine 250 g selling price, stock and delivery rates, guest checkout, failed payments, refunds, inventory/fulfilment, order lookup, admin writes, backups/restore/retention, test vs live separation and KYC. Live payments disabled until approved. Turnstile, robust rate limits, security headers, monitoring and abuse testing. No invented business data.
- Owner wants browser-based consolidated activity, orders, enquiries, order search by name/email/phone/pincode/reference, no routine command-line operations. Keystatic remains content editor (not a database/analytics CMS); private Business Console currently read-only. Add fulfillment/enquiry management and reporting UI; use existing libraries, do not expose public admin. GA4 free + Microsoft Clarity free + Google Search Console + Bing Webmaster Tools proposed; no connected analytics/tracking yet. Consider reporting APIs for aggregate metrics, links to Clarity full recordings/heatmaps, D1 authoritative verified orders. Track sessions/unique/new/returning estimates, visits/pages, duration/active section visibility, scroll depth, CTA/link clicks, navigation, device/OS/browser/screen, traffic source/UTM/QR, social/search/referral/AI assistants where available, direct/unknown, geo approximate, performance/errors, funnels, cart/checkout/payment and verified purchases, article reads, links, referral sources, assisted/direct conversions and revenue. Cannot infer exact source if referrer absent or true gaze; no anonymous identity tracking, no PII/form values to analytics, consent, masking, opt-out and retention. Tag packaging QR and campaign links; no invented analytics. Add article cover image/categories/tags/related content, search visibility and SEO. Respect India privacy/legal requirements and actual provider policies when activating.
- Visual direction: premium CTC tea; Impossible Cup cinematic journey, drone forward through tea mountains initially auto 1–1.5 sec, then scroll-controlled transition to milk tea cup and real pouch, owner-provided video/frames pending. Preserve ordinary navigation, reduced motion and lightweight fallback; no invented assets. Finish legal/business details and accessibility/performance; migrate domain and free owner notifications near launch; search ownership and live payments only after readiness verification.

### Publication recovery repair applied locally

- Removed the single whitespace-only line indentation at `src/pages/api/bulk-order.ts:21`; no application logic changed. Publisher now checks staged and unstaged whitespace before writing a publication candidate and identifies the failed command including arguments. Preserved closeout and handoff export helpers in Git. Source backup created at `.backups/publication-recovery-*`. Deployment outcome will be recorded below, not assumed.

### 2026-12-05 14:57 - Publication candidate

- Retail-only commerce, bulk enquiries, articles and verified project handoff
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05 14:59 - Publication recovery result

- Application/source HEAD at this stage: `e339fa6cc77db3079bbde0b179cfb5180fdde082`.
- Publisher exit success: True. Live closeout success: True.
- Guarded publisher build, local and live Worker smoke tests passed; live closeout passed, including exactly one labelled stored bulk enquiry and six private dashboard queries. Test retained for audit. No real payment, email or DNS changes.
- Evidence: `bakerlooms-publication-recovery.txt`, `bakerlooms-closeout-live.txt` if created. The next documentation-only commit does not represent a new Worker deployment.


### 2026-12-05T15:11:43 - Payment processor decision and development priority

- Owner explicitly selected Cashfree Payments instead of Razorpay.
- Payment gateway integration is deferred until the final development phase.
- Previous Razorpay setup instructions and activation plans are superseded.
- Do not execute bakerlooms-razorpay-setup.py.
- Existing Razorpay-specific code is historical test-only infrastructure,
  not the approved production payment implementation.
- Before launch, replace provider-specific checkout, webhook,
  reconciliation, refund and payment-status logic with Cashfree.
- Preserve provider-independent pricing, shipping, database records,
  order references, transaction safety and duplicate protection.
- Use official Cashfree APIs or compatible SDKs where practical.
- Verify Cashfree webhook signatures against the raw request body
  and timestamp according to current official documentation.
- Complete sandbox and production acceptance tests before enabling payments.
- No payment credentials configured or payment activation performed
  by this documentation update.
- Next development priority: security and operational infrastructure.
- Turnstile widget setup requested; activation and testing remain pending.
- Namecheap DNS migration, Zoho preservation, free email notifications,
  comprehensive analytics, Business Console, article improvements,
  cinematic animation and all earlier unresolved work remain pending.
- Preserve the comprehensive documentation and AI handoff workflow
  established at revision 8aa58c9.

### 2026-12-05T15:21:47 - Security batch and Cashfree decision

- Owner selected Cashfree Payments only and deferred integration until the final phase. Do not execute historical Razorpay setup. Existing public checkout and Razorpay webhook endpoints return HTTP 503; quote reports payments disabled even if old flags exist. Historical payment functions/tests retained until replacement; no data migration or real payment.
- Turnstile action and hostname bound to request; malformed, rejected, duplicate/expired and unavailable verification fail closed when secret is configured. Timeout 8 seconds; no raw provider errors exposed. Frontend uses tracked public site key, per-form action and widget reset. Secret never committed; production activation follows successful deployment of matching widget markup. Configured public key without secret returns 503 for otherwise valid enquiries (brief coordinated maintenance gap, not a silent bypass). Widget hostnames: tea-website.bakerlooms.workers.dev, bakerlooms.com, www.bakerlooms.com; managed mode, pre-clearance off. Do not reuse test keys for production.
- Contact and bulk forms share one atomic five-per-IP-hash/ten-minute INSERT SELECT rate limit in existing D1 contact_messages table. Missing IP salt fails closed; only CF-Connecting-IP trusted; no per-request DDL or in-memory fallback. Existing schema/indexes required; no migration in this batch. Honeypot remains separate; no claim of unlimited abuse resistance.
- public/_headers protects static assets; src/middleware.ts protects dynamic API responses. CSP currently enforces framing, object, base and form restrictions; full script/connect CSP, HSTS after custom-domain readiness, analytics compatibility and browser audit remain pending. API responses no-store.
- New tools/test-security.mjs covers mocked Turnstile responses; original commerce tests retained. SQL checked in isolated SQLite. Audit is read-only; no automatic upgrades.
- Existing production application e339fa6 and journal 8aa58c9 verified before this batch. No duplicate successful bulk closeout test; no DNS, Zoho, real prices, shipping or payment changes. Namecheap migration with MX/SPF/DKIM/DMARC preservation, free Cloudflare email sending, advanced admin, analytics/consent, SEO, article enhancements, video, policies, inventory, refunds and Cashfree acceptance remain pending. Outcomes below are not assumed.

### 2026-12-05 15:21 - Publication candidate

- Security hardening, atomic enquiry rate limit, Cashfree decision and Turnstile preparation
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T15:23:20 - Security batch actual results

- Offline rate-limit SQL and security/commerce tests passed.
- npm audit --omit=dev counts: {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}. Findings require review; no dependency versions changed automatically.
- Actual private D1 export restored to ephemeral SQLite; integrity check and core tables passed. No remote restore performed.
- Guarded publisher build, local and live smoke tests passed; source revision 8b620226032579bdb6ec1561411bfc77f31d074d.
- Live static/API security headers and both retired payment endpoints verified.
- Real secret configured; live missing and forged CAPTCHA tokens rejected on both forms.
- Genuine browser CAPTCHA acceptance deferred by owner.
- No test payment or real customer enquiry initiated. Any labelled synthetic browser test is described above. No DNS change.
- Evidence: bakerlooms-security-results.txt. Documentation-only commit does not deploy a new Worker.

### 2026-12-05T15:32:49 - Security closeout: dependency advisory review

- Starting security journal revision: 0afea34b2d75908751fb05ef91ada77825f2210c.
- Prior security batch: 12/12 unit tests and seven SQL rate-limit checks passed; private D1 export restored in isolated SQLite; production security headers and rejection of missing/forged CAPTCHA verified; Razorpay endpoints hard-disabled; production audit reported four high and one low findings. Genuine browser acceptance was not recorded.
- Current production advisory: {"package": "@cloudflare/vite-plugin", "severity": "high", "direct": false, "range": "<=0.0.0-fff677e35 || 0.0.7 - 1.72.0 || 2.0.0-beta.sha-238e489d5 - 2.0.0-rc.8", "nodes": ["node_modules/@cloudflare/vite-plugin"], "effects": [], "fix": true, "via": ["miniflare", "wrangler", "ws"]}
- Current production advisory: {"package": "miniflare", "severity": "high", "direct": false, "range": "<=0.0.0-fff677e35 || 3.20250204.0 - 5.20261129.0-beta", "nodes": ["node_modules/miniflare"], "effects": ["@cloudflare/vite-plugin", "wrangler"], "fix": true, "via": ["ws"]}
- Current production advisory: {"package": "minimatch", "severity": "low", "direct": false, "range": "11.0.6 - 11.0.9", "nodes": ["node_modules/minimatch"], "effects": [], "fix": true, "via": [{"source": 1251593, "name": "minimatch", "title": "minimatch: Proto Key Bypasses Cache-Key Weighting in minimatch's Shared Matcher Cache", "url": "https://github.com/advisories/GHSA-3924-r96c-gp9w", "severity": "low", "range": ">=11.0.6 <=11.0.9"}]}
- Current production advisory: {"package": "wrangler", "severity": "high", "direct": true, "range": "<=0.0.0-kickoff-demo || 3.108.0 - 4.170.0", "nodes": ["node_modules/wrangler"], "effects": ["@cloudflare/vite-plugin"], "fix": true, "via": ["miniflare"]}
- Current production advisory: {"package": "ws", "severity": "high", "direct": false, "range": "8.0.0 - 8.22.2", "nodes": ["node_modules/@cloudflare/vite-plugin/node_modules/ws", "node_modules/ws"], "effects": ["@cloudflare/vite-plugin", "miniflare"], "fix": true, "via": [{"source": 1251030, "name": "ws", "title": "ws: Memory exhaustion DoS via unbounded automatic pong responses", "url": "https://github.com/advisories/GHSA-37g9-w4hg-h9qr", "severity": "high", "range": ">=8.0.0 <8.23.0"}]}
- No automatically acceptable dependency repair: candidate must use patch-only upgrades, preserve package paths and manifest, reduce findings and increase no severity count. Actual project dependencies unchanged. Manual advisory review required.
- Commands: npm audit --omit=dev --json; isolated npm audit fix --package-lock-only --ignore-scripts --omit=dev --force=false; apply only reviewed patch candidate, then npm ci, regression and guarded publisher if applicable. No forced or automatic major/minor upgrades.
- Evidence: bakerlooms-security-closeout.txt. No secret values, real customer data, private backup or payment credentials recorded. Cashfree remains deferred; Namecheap migration, free email, analytics, advanced console and all previous pending tasks retained.

### 2026-12-05T15:37:43 - Security closeout: actual browser verification

- Starting security journal revision: 0afea34b2d75908751fb05ef91ada77825f2210c.
- Prior security batch: 12/12 unit tests and seven SQL rate-limit checks passed; private D1 export restored in isolated SQLite; production security headers and rejection of missing/forged CAPTCHA verified; Razorpay endpoints hard-disabled; production audit reported four high and one low findings. Genuine browser acceptance was not recorded.
- No dependency changes deployed. Advisory review retained in previous journal entry.
- NOT VERIFIED: /contact/ browser acceptance; owner response=FAIL; matching rows=0; valid rows=0; marker=BL-CAPTCHA-e6c53b3ef919. Do not repeat blindly.
- Owner-reported form error category: submission rejected
- NOT VERIFIED: /bulk-order/ browser acceptance; owner response=FAIL; matching rows=0; valid rows=0; marker=BL-CAPTCHA-f369fedbf8ad. Do not repeat blindly.
- Owner-reported form error category: submission rejected
- Commands: npm audit --omit=dev --json; isolated npm audit fix --package-lock-only --ignore-scripts --omit=dev --force=false; apply only reviewed patch candidate, then npm ci, regression and guarded publisher if applicable. No forced or automatic major/minor upgrades.
- Evidence: bakerlooms-security-closeout.txt. No secret values, real customer data, private backup or payment credentials recorded. Cashfree remains deferred; Namecheap migration, free email, analytics, advanced console and all previous pending tasks retained.

### 2026-12-05T15:43:57 - CAPTCHA browser rejection and shared verification repair (prepublication)

- At revision 2268851, both genuine contact and bulk enquiry submissions were rejected with the generic human-verification message. D1 verification found zero rows for both markers. Missing/forged tokens had been rejected but genuine acceptance was not verified. Cause remains unconfirmed: previous verifier discarded Cloudflare error codes and combined context checks.
- Retain mandatory CAPTCHA, strict hostname/action comparison, atomic D1 rate limiting, trap checks, IP hashing and all existing payment restrictions. No test keys or bypass. Shared browser waits for a valid-length token; automatic widget refresh enabled; Siteverify now uses documented JSON transport and trims configured secret. Failure messages expose fixed TS-01 to TS-10 references only; no token, raw response or credential recorded.
- Dependency audit remains 4 high and 1 low findings; isolated candidate reported zero but was not accepted because graph/manifest changed. Separate compatibility review still pending; avoid mixing dependency upgrades with current form outage.
- Cashfree only, deferred. No DNS or email changes. All prior pending work remains. This entry describes intended edits, not production success.

### 2026-12-05 15:43 - Publication candidate

- Repair shared CAPTCHA token handling and safe diagnostics
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T15:50:04 - CAPTCHA repair actual outcome

- Application revision b05edb16ff46490afec14c5ec1a169fc7eb42ba2; guarded build, local and live HTTP smoke checks passed.
- Matching widget secret re-entered by owner; value not recorded. Negative checks passed.
- FAIL: /contact/ genuine acceptance not verified; stored=0 valid=0; owner reference=TS-06 verification service unavailable.
- Genuine browser acceptance: INCOMPLETE/FAILED. No verification bypass applied.
- Evidence: bakerlooms-captcha-repair.txt. No customer information, raw tokens, secrets, DNS or payments changed. Synthetic records retained where actually stored. Dependency review remains pending.

### 2026-12-05T16:26:44 - Siteverify transport failure and targeted repair (prepublication)

- At a11eb9d, previous deployed application b05edb1 passed 14 offline tests and build/local/live smoke checks but genuine contact submission returned TS-06 and D1 contained zero matching rows. Both forged-token checks also returned TS-06 before and after matching secret re-entry. Browser widget displayed success; owner reported hidden cursor at password prompt, expected getpass behavior. Secret format and protected presence checks passed, not proof of correct upstream authentication.
- Prior TS-06 conflated fetch exceptions, non-success HTTP, parsing failure and provider internal-error; exact root cause unknown. This repair adopts documented Worker URL-encoded Siteverify POST, omits optional remoteip, uses AbortController timeout, rejects redirects and separates fixed failure categories. Recognized negative JSON is classified even on non-2xx; acceptance requires HTTP success and exact hostname/action. No CAPTCHA bypass, no test keys, no secret changes or raw error payload logging.
- Reference: https://developers.cloudflare.com/turnstile/spin/ and https://developers.cloudflare.com/turnstile/get-started/server-side-validation/.
- Existing dependency audit (4 high, 1 low) still pending; no dependencies changed in this outage repair. Cashfree only deferred; Namecheap DNS, email, analytics and other pending tasks unchanged.

### 2026-12-05 16:26 - Publication candidate

- Isolate Siteverify transport and provider errors
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T16:27:40 - Siteverify actual outcome

- Application revision 6ad7a71b14c9a9c4f8510be6fc23a9eb4b4333f7; build/local/live smoke checks passed.
- Live contact missing/forged and bulk missing/forged references respectively: TS-01, TS-06-FETCH-TYPE, TS-01, TS-06-FETCH-TYPE.
- Genuine acceptance: NOT VERIFIED. No bypass; no credential change. Original TS-06 root cause is not proven solely by transport changes.
- Evidence: bakerlooms-siteverify-recovery.txt. No payment, DNS, email or dependency changes.

### 2026-12-05T16:32:28 - Worker fetch compatibility recovery (prepublication)

- At c2ea7f1, deployed application 6ad7a71 passed 15 offline tests and build/local/live smoke checks. Both production forged-token requests returned TS-06-FETCH-TYPE. No new genuine submission attempted. Latest previous report bakerlooms-siteverify-recovery.txt. Earlier TS-06 and browser rejection remain historical evidence; original root cause not conclusively established.
- Concrete incompatibility identified in last repair: redirect:error is gated behind fetch_redirect_error for compatibility dates before 2026-12-22. The recorded project config uses 2026-11-01. Confirmed current config evidence in report. Cloudflare documents that disabled mode throws TypeError before sending the request. Reference: https://developers.cloudflare.com/changelog/post/2026-11-28-fetch-redirect-error/ and https://developers.cloudflare.com/workers/configuration/compatibility-flags/#reject-redirects-in-fetch.
- Replace redirect:error with manual plus explicit rejection of every 3xx status before parsing. Use globalThis.fetch with correct receiver and URL-encoded string body. No compatibility date or dependency changes, no credential change, no CAPTCHA bypass. Retain strict success, hostname, action, rate limit and timeout checks.
- Add opt-in owner-only /api/health probe (x-diag-key plus x-siteverify-probe: 1) comparing manual-form, previous error mode, and manual-json with fixed deliberately invalid dummy credentials/token. It never sends actual production secret or a visitor token and never returns raw upstream response content. Public health remains minimal. Probe is for diagnosis, not proof of genuine CAPTCHA acceptance.
- Dependency vulnerabilities, Cashfree only at final phase, Namecheap migration, email, analytics and advanced Business Console remain pending.

### 2026-12-05 16:32 - Publication candidate

- Repair Worker fetch redirect compatibility and protect Siteverify diagnostics
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T16:33:16 - Worker fetch recovery actual outcome

- Application revision ee12f25fd7294366e3d37b8fd1dabb77416bfc11; build/local/live smoke checks passed.
- Protected dummy transport probe: [{"mode": "manual-form", "status": 400, "codes": ["invalid-input-secret"]}, {"mode": "previous-error-mode", "error": "TypeError", "message": "Invalid redirect value. Use \"follow\" or \"manual\". To use \"error\", enable the fetch_redirect_error compatibility flag."}, {"mode": "manual-json", "status": 400, "codes": ["invalid-input-secret"]}].
- Live contact missing/forged and bulk missing/forged references respectively: TS-01, TS-02, TS-01, TS-02.
- Genuine acceptance: NOT VERIFIED. No bypass or credential change. Original failure before redirect:error introduction remains unproven unless evidence establishes it.
- Evidence: bakerlooms-worker-fetch-recovery.txt. No payment, DNS, email or dependency changes.

## 2026-12-05T16:45:28 - Reusable AI engineering knowledge base and latest recovery evidence

- Owner requires the handoff to support both exact Bakerlooms recovery and transferable website engineering, including all prior and future issues, causes, fixes, preventive lessons, tests and open tasks. Keep earlier snapshots; maintain generic playbook and incident register in docs/; current journal remains authoritative for actual latest results. The exporter now includes all three documents in each committed revision snapshot and portable file, checks archive integrity, and atomically updates root START_HERE.md and LATEST.json after export. Every batch must commit and push documentation and regenerate the handoff, or clearly record failed/local-only sync.
- Latest Worker report confirmed original redirect compatibility defect in runtime: manual-form and manual-json reached provider (HTTP 400 invalid-input-secret with dummy values); redirect:error threw exact compatibility TypeError. Actual endpoints now return TS-02 for forged inputs and TS-01 for missing tokens. 16/16 tests and build/local/live checks passed; browser acceptance still pending. Application ee12f25, Worker d98fb95a-9467-43c9-9def-c8f6d3c1e952, prior journal 3e48be4. Evidence bakerlooms-worker-fetch-recovery.txt.
- Provider rejection of the configured credential is now independently distinguishable from transport. Do not bypass CAPTCHA; preflight matching widget secret directly through fixed HTTPS Siteverify before uploading. If direct preflight fails, do not overwrite the binding. If direct preflight passes but live endpoint still rejects, investigate Worker scope/binding.
- Cashfree only at final phase; no DNS, dependency, email, payment or website source changes in this knowledge update. All pending work remains. Generic guidance is not a guarantee of compatibility or error-free builds. Review for private data before sharing.

### 2026-12-05T16:46:47 - Credential closeout result

- Direct credential preflight recognized, Worker upload returned success, but deployed endpoints still returned TS-01, TS-02, TS-01, TS-03. Investigate binding/configuration; no genuine tests attempted.
- Evidence: bakerlooms-handoff-update.txt. No bypass, payment activation, dependency upgrades or DNS changes.

## 2026-12-05T16:54:31 - Post-credential deployment verification

- Prior report: direct Siteverify preflight recognized the secret; secret-only Worker update succeeded; immediate checks returned mixed TS-02/TS-03. Deployment propagation was a hypothesis, not established.
- No secret, runtime code, DNS, payment, email or dependency changes in this verification batch.
- Genuine acceptance remains pending or failed; see observations. Do not bypass CAPTCHA.
- Read-only active deployment status: ('9965ba6c-5073-45d6-94af-e6b4f97288e6', 100)
- Round 1: TS-01, TS-03, TS-01, TS-03
- Round 2: TS-01, TS-03, TS-01, TS-03
- FAIL: /contact/ genuine acceptance not verified; stored=0 valid=0; owner reference=not available.
- Evidence: bakerlooms-handoff-update.txt and bakerlooms-captcha-final-check.txt. Current application source remains ee12f25; secret-only deployment version may differ.
- Dependency findings (four high, one low), advanced administration, analytics, DNS/email and final Cashfree integration remain outstanding.

## 2026-12-05T17:14:16 - Owner acceptance and private Business Console upgrade

- Owner confirmed both contact and bulk enquiry forms displayed successful replies and their submitted messages are visible in the live private console. This is owner-confirmed storage for both forms, not an automated exact-match result. Prior report at a2ae5c7 found zero rows matching all prescribed synthetic contact fields; do not erase that evidence or infer why it differed.
- Read-only reconciliation of earlier marker without name/email constraints: {"marker_rows": 0, "captcha_passed": 0, "contact_rows": 0, "sent": 0}. Production counts by form (all records, including internal tests): [{"kind": "bulk-order", "total": 2, "captcha_passed": 1, "email_sent": 0}, {"kind": "contact", "total": 2, "captcha_passed": 1, "email_sent": 0}]. These aggregate counts alone do not establish identity of particular submissions. No customer data recorded in journal or shareable report.
- Requirement: all Business Console display timestamps and business date filters use Indian Standard Time (IST, UTC+05:30). D1 stays UTC; no stored timestamps modified. SQLite naive UTC and ISO offsets handled; date filters convert inclusive IST dates into half-open UTC boundaries. Unparseable legacy timestamps are labelled rather than silently changed.
- Replaced private tools/bakerlooms-owner.py with responsive overview, today (IST), enquiry totals/new/unsent/CAPTCHA-passed counts, order counts separated from historical sandbox orders, 50-record paging, contact/bulk/unsent/order search and date filters, full enquiry detail, read-only order detail, explicit confirmed new/read/replied/closed status changes with compare-and-set on previous status, and bounded filtered CSV export (max 1000, formula-prefix protection). Status changes never send email. No real order fulfilment or inventory changes enabled.
- Security: existing local-only loopback random token, exact Host and POST Origin, no-store, restrictive CSP, escaped HTML and validated SQL literals/IDs retained; no PII in Git, logs or analytics. CSV contains private data; save outside repository. Sent flag denotes provider-recorded send, not confirmed inbox arrival. No live mutation used for tests.
- Five synthetic Python/SQLite/loopback HTTP test groups passed with current schemas (tools/test-owner-console.py); live read-only overview, four lists, filters and details rendered without exposing records. Actual owner UI status change not tested on production; test only with an internal record if desired.
- Run from repo: python -X utf8 tools/bakerlooms-owner.py; close old console first. Close with Ctrl+C. Run offline tests: python -X utf8 tools/test-owner-console.py. Do not expose loopback server publicly.
- No application deployment, migration, dependency update, secret update, payment, DNS or email changes. Latest public application source ee12f25; active secret-only deployment previously verified 9965ba6c-5073-45d6-94af-e6b4f97288e6. Dependency audit (4 high, 1 low) still pending; next review compatible Cloudflare package set in isolation. Remaining: inventory/fulfilment, analytics consent and reporting, article/SEO, DNS/Zoho/free owner email, cinematic media, pricing/shipping/legal, Cashfree last and launch.
- Evidence: bakerlooms-captcha-final-check.txt, owner confirmation in conversation, bakerlooms-business-console-results.txt. Keep prior history and regenerate latest handoff after commit.

## 2026-12-05T17:32:07 - Dependency and analytics foundation batch

- Owner reports the updated console opened. New workflow: concise terminal result only; detailed private file for failures, no routine upload; continue cumulative GitHub/local records and verified handoff.
- Dependency audit before {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}; after {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}. Candidate rejected: major, prerelease or downgrade node_modules/miniflare. Original dependencies retained. No forced major upgrades. Candidate review in isolated lockfile directory, same-major existing paths, registry integrity, no new install-script flags; actual installed tests required. Full advisory and graph details in local report. Any remaining advisories remain pending, not silently marked resolved.
- Added default-disabled GA4 configuration, consent UI and pure event-source/route helpers, with synthetic tests and provider setup register in docs/ANALYTICS_SETUP.md. No actual tracking active. Clarity, QR campaign tracking, duration/section/event measurement, confirmed conversions, provider APIs and Business Console analytics remain pending.
- Existing UTC database/IST administration, Turnstile, Cashfree deferred, Namecheap/DNS and email unchanged. Regression build and tests passed before publication attempt; live result recorded separately.

### 2026-12-05 17:32 - Publication candidate

- Dependency review and default-disabled analytics foundation
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T17:33:30 - Publication outcome

- Application revision 9efd7472d2086213e5df3fef056161ef7513de65; guarded publisher and production CAPTCHA negative checks passed. No new genuine submissions. Analytics disabled; provider setup pending. Audit remaining: 5.

## 2026-12-05T17:43:39 - Coordinated Cloudflare SDK remediation and analytics engagement

- Prior candidate audit (report 2026-12-05, journal ef52082) reduced five findings to zero, but a generic no-prerelease gate rejected the installed-beta to newer-beta Miniflare transition. Exact dependency path/version review now permits only the observed coordinated SDK change, including ws deduplication, not an arbitrary beta upgrade. Official release: https://github.com/cloudflare/workers-sdk/releases/tag/wrangler@4.171.0
- Audit before {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}; after {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Compatible candidate installed; local build and regressions passed. Full graph and advisories retained privately in the diagnostic report. No forced upgrades. Rollback on local install or regression failure.
- Installed consent-gated event helpers and browser loader, with both GA4 and Clarity disabled by default. No provider account, tracking data, or production conversion verified. Bounded category-only link events, public page views, sampled foreground page/section milliseconds, scroll depth, approximate article-read event, strict allowlisted QR/social campaign landing parameters; excludes sensitive pages and arbitrary query/fragment values. Clarity excludes all query/fragment pages. No custom session identifier or PII in custom events. Native provider reporting, actual account setup, confirmed database-backed conversions and integrated dashboard remain pending.
- Source files, tests and setup register updated. Owner-facing timestamps remain IST; database UTC. Cashfree deferred; no payment, DNS, email or secret changes. Actual publication result follows. Detailed report stays local; success requires no upload.

### 2026-12-05 17:43 - Publication candidate

- Coordinated SDK security review and default-off engagement instrumentation
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T17:44:41 - Actual publication outcome

- Application revision d2665162a5792ede6eaf7258229734b6593e4dc0. Build, local/production smoke tests, engagement unit tests, owner-console tests and live CAPTCHA negative tests passed. Final npm production audit {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. GA4 and Clarity OFF; real account and consent network acceptance still pending. No new enquiries submitted.

## 2026-12-05T18:02:05 - Local analytics reporting and account preparation

- Owner reported previous engagement/SDK batch SUCCESS; current production npm audit {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Private console now includes a read-only Analytics reports page (GA4 Data API, optional dedicated Viewer credentials kept outside Git). Native audience, device, browser aggregates and bounded custom engagement/source/article/link/scroll event reports; dates based on IST. No fabricated rows, no individual session log. Provider UI links for Clarity and search consoles.
- Public IDs staged; both collection flags remain false. No provider activation, actual account data, credential, DNS, database write, payment or public website deployment in this batch. Local tests passed; actual reporting authorization and privacy/consent acceptance remain pending.
- Failure-only reporting and complete GitHub/handoff workflow retained. Next: provider accounts and privacy review, activation with browser verification, inventory/fulfilment, content/SEO, DNS/email, cinematic media, actual pricing/shipping/legal, Cashfree last.

## 2026-12-05T18:11:23 - Security intelligence preparation

- Owner requested IP-derived town/state/country, ISP/ASN and malicious-activity investigation. Existing enquiry hash grouping shown in private console, aggregate OS/screen/geography reports added. Proposed default-off security event schema and helper tested using synthetic data; not wired or deployed. No expanded data collection, remote database migration, tracking activation or public redeployment. Raw IP only proposed for selected security events, subject to retention/disclosure review; no identifiers forwarded to analytics. See docs/SECURITY_INTELLIGENCE.md. Owner success-only reporting retained. Current npm audit {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Local tests and read-only aggregate query passed; production event metadata, bounded writer, retention purge, and privacy review pending.

## 2026-12-05T18:15:55 - Handoff export recovery after security intelligence installation

- Security intelligence commit 9ea9edd pushed cleanly; 11 JavaScript, 5 owner console, 5 reporting tests and isolated schema/IST/HTML checks passed; npm production audit returned zero findings. Only handoff export failed because the new inactive SQL schema was outside database/schema/. Existing LATEST pointer was left at the previous complete export. No application rollback or redeploy required.
- Exporter now accepts only the exact reviewed proposed schema path with SHA-256-pinned LF-normalized content. Both committed tree and archived bytes are checked; modified schema or arbitrary SQL remain rejected. Staged tree is preflighted before commit. Synthetic Git tests verify successful export, checksum, rejection of changed schema, unrelated SQL and secret path, and preservation of latest pointer on rejection. Production security and analytics collection remain OFF. No DB writes, secrets or deployment changes. Detailed success-only/failure-only reporting retained.

## 2026-12-05T18:22:29 - Article publishing and commercial readiness

- Owner confirmed handoff recovery SUCCESS. Added category, tags, optional local cover/alt, grouped article index, related published entries, safe BlogPosting JSON-LD and article sharing metadata; current canonical host retained until DNS migration. Temporary synthetic published/draft fixtures tested locally and removed before publication. Existing Markdoc body, links, draft rules and SEO overrides retained. No fabricated content published.
- Private Operations readiness shows local catalogue flags and Cashfree-signed order counts only. No actual stock counts, reservations, stock deduction, dispatch/refunds or payment integration. Cashfree last, as required. No DB writes.
- Analytics and expanded security logging remain OFF pending owner/provider privacy review, retention and genuine browser/edge verification. No additional visitor collection. IST unchanged. Local regression checks passed; npm production audit {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Actual publication outcome follows. Failure-only report workflow retained.

### 2026-12-05 18:22 - Publication candidate

- Advanced article publishing and private operations readiness
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### Actual publication outcome

- Application commit 4664afa58e0d46492b864b793d0e1ffdca96b646; guarded build, local/live smoke tests, production CAPTCHA negative checks and synthetic route absence passed. No public article fixture, new security collection, payment or database write. Final audit before deployment {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}.

## 2026-12-05T18:30:01 - Domain and free owner email readiness

- Owner reported successful publishing/operations batch. Installed reusable read-only DNS preflight with two recursive resolvers, optional exact DKIM selectors, explicit error/NODATA/NXDOMAIN states, private timestamped observation and no credentials. Synthetic DNS tests and handoff privacy tests passed. Actual observation summary: {"query_pairs": 20, "agree": 18, "review": 2, "unverified": 0, "mx": "ZOHO MX observed", "dnssec": "No DS observed", "apex_spf_record_count": null, "migration_approved": false, "limitations": "Recursive DNS observations only; manual complete zone inventory, DKIM selector confirmation, target zone record comparison and inbox tests required."}. This is not a full zone export or approval for cutover.
- New docs/DOMAIN_EMAIL_CUTOVER.md specifies Namecheap delegation, old DNSSEC/DS sequencing, Zoho exact record and inbox preservation, custom domain/canonical/HTTPS checks, restricted Cloudflare Free outbound sending subdomain, provider acceptance versus inbox proof, and rollback. No DNS, Worker deployment, remote DB writes, email binding, analytics, expanded logging or secret changes. Email activation remains pending; all stored messages remain untouched. Cashfree deferred. Failure-only reporting retained.

## 2026-12-05T18:36:52 - Analytics consent hardening and DNS observation review

- Owner reports domain readiness success faae5fb: 18/20 comparisons agree; no cutover. Local saved non-agree observations (names/types/states only): ["bakerlooms.com TXT: REVIEW (Google PRESENT, Cloudflare PRESENT)", "zmail._domainkey.bakerlooms.com TXT: REVIEW (Google PRESENT, Cloudflare PRESENT)"]. All unresolved observations and complete authoritative-zone comparison remain cutover gates. No nameserver, DNS or mail changes.
- Added referrer guard, current stored-consent checks, BFCache/focus/visibility revalidation, best-effort clearing of old allow when denial write fails. Added six synthetic loader tests; actual browser/provider network acceptance and privacy review are still required. Providers remain disabled. Blocking unsafe referrers can reduce measured visits; intentional data minimization. In storage failure, provider-denied requests and local stopping are not proof of provider-side deletion.
- New activation guide lists exact custom definitions, account controls, proposed privacy disclosure for review (not public policy), real browser verification and provider reporting requirements. Read-only reporting readiness: Not configured (numeric property ID and read-only credential profile required). No credentials, property IDs or report rows logged. Expanded security remains OFF. npm audit: {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Local tests/build and disabled HTML checks passed; publication result follows. No payment, email, DNS, database or credential changes.

### 2026-12-05 18:36 - Publication candidate

- Harden optional analytics consent and review saved DNS observations
- Build, local preview and live checks required by guarded publisher.
- The publication outcome is recorded in the console, not assumed here.

### 2026-12-05T18:37:52 - Publication outcome

Application revision 2f68ccae1d31a119933130d8dec7b46da07f91a9; guarded publisher, local/live HTTP and live CAPTCHA negative checks passed. Analytics and expanded security OFF. Reporting: Not configured (numeric property ID and read-only credential profile required).. Domain cutover still blocked pending full review.

## 2026-12-05T18:45:30 - Manual inventory ledger

Owner reports prior analytics privacy batch successful; providers and expanded security remain OFF. Added private manual stock ledger for BL-CTC-250 only. Initial physical count unknown; no fabricated quantity, no test records in production. Includes count, receipt, offline sale, damage and other removal, IST history, atomic compare-and-insert and idempotent operation IDs; local same-origin POST. Five synthetic SQLite/HTTP groups plus existing console/reporting/handoff tests and zero-finding production audit passed. Private D1 backup restored into isolated SQLite; no private content exported to Git or handoff. Additive migration database/schema/006_inventory_movements.sql; actual migration and read-only production check outcome follows. Checkout, stock flags, reservations, payment-driven deductions and fulfilment remain separate and Cashfree deferred. No public deployment, DNS, email, analytics, credentials or existing customer-record changes.

### 2026-12-05T18:45:48 - Inventory installation outcome

Local and remote additive D1 schema execution succeeded; both ledgers empty. Actual authenticated remote read-only inventory page renders Not counted. No stock adjustment performed against production. Local tests and audit passed. No public Worker deployment needed.

## 2026-12-05T13:31:12+00:00 — Consolidated operations batch

Owner confirmed inventory batch succeeded; explicitly requires maximum compatible modules per run, independent continuation after module failure and failure-only reporting. Module outcomes:
- Consolidated batch protocol: PASS
- Stock reconciliation: FAILED
- Verified backup manager: PASS
- GA4 reporting access setup: PASS
- Bounded security persistence and expiry: PASS
- Static SEO and accessibility audit: PASS
- Launch readiness dashboard: PASS
- Fresh private backup and restore: PASS
- Read-only analytics authorization: PENDING
- Local build, SEO findings and worker checks: PASS
- Complete regression suite and dependency audit: PASS
- Live website and CAPTCHA verification: PASS

Successful local modules committed independently. Failed local modules rolled back only their scoped uncommitted paths where safe; dependent checks skipped. No public deployment, DNS, email, credential, payment, analytics activation, customer-record or stock-movement changes. Actual analytics authorization and live verification outcomes listed separately. Security persistence and expiry primitives remain dormant. See docs/CONSOLIDATED_OPERATIONS.md for all remaining launch gates. Detailed private run report retained outside Git. Final sync/export follows.

## 2026-12-05T13:49:32+00:00 — Consolidated partial-batch recovery

At revision 49a3d69, 10 checks/modules passed; stock reconciliation rolled back after WinError 10053 in an existing cross-origin local HTTP test. Its two new tests passed, and the same existing HTTP test later passed twice. Exact OS-level cause not established. An unread rejected request body is a plausible TCP reset mechanism. Recovery attempts bounded draining of valid small bodies before responding, without parsing or acting on rejected requests; unknown/oversized framing is not read. No retries of production mutations. Recover stock CSV and verify in isolated SQLite plus read-only live chain check; no stock writes. Other successful modules preserved. Actual outcomes:
- Bounded rejected POST handling: PASS
- Stock reconciliation and IST CSV: PASS
- Private backup integrity: PASS
- Read-only GA4 reporting authorization: PENDING
- DNS cutover readiness: PENDING
- Full regression and dependency audit: PASS

No public deployment, DNS, email, credentials, payment, analytics or expanded security activation. External launch inputs remain pending; see docs/CONSOLIDATED_OPERATIONS.md. Detailed report retained privately. Owner requests consolidated batches and failure-only uploads.

## 2026-12-05T15:32:46+00:00 - Consolidated visitor and security intelligence

Owner confirmed previous recovery b4e1ab1 and GA4 read-only access. Owner approved expanded master tracking scope and consolidated independent updates. See docs/VISITOR_INTELLIGENCE.md for exact feature register, runtime scope, limits, provider responsibilities, activation/disable flags and retention requirements. No private report rows, secrets, or raw IPs in documentation.

- Visitor collection and security runtime: PASS — installed and verified
- Private visitor and GA4 reporting: PASS — installed and verified
- D1 intelligence schema: PASS — local and remote tables installed; no production synthetic records
- Retention Worker: PASS — scheduled Worker deployed; first heartbeat pending
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: PASS — build, local/live smoke and negative CAPTCHA checks passed
- Cloudflare metadata probe: PASS — available
- Activation settings: PASS — installed and verified
- Activation publication: PASS — build, local/live smoke and negative CAPTCHA checks passed
- Full regressions and audit: PASS — verified
- Live private reports: PASS — private live views rendered, no rows printed

Pending: Expanded security logging OFF until policy, cron and metadata approval; Await first retention cron heartbeat.

No DNS, email, payment, stock or customer-message changes. Actual live provider network consent/masking, confirmed conversions, full legal policies, media hooks, detailed search authorization and launch acceptance remain separate. Report file is private; share only after checking for sensitive content.

## 2026-12-05T16:03:56+00:00 - Consolidated completion readiness

Owner will supply final cinematic film later; prepare runtime and retain fallback. Cashfree remains final phase; existing order/customer/address tables retained, new migration and internal storage described in docs/COMPLETION_READINESS.md. No live gateway calls, refunds, stock writes, DNS changes, tracking switch changes or credentials. Media not invented. Actual outcomes:
- Prior intelligence baseline: PASS — prior updater present; previous provider/collection acceptance not inferred
- Commerce storage and transaction tests: PASS — installed and verified
- Verified additive D1 commerce migration: PASS — additive tables verified locally and remotely; no customer, payment or stock record created
- Private order operations and detail views: PASS — installed and verified
- Live private commerce reports: PASS — real D1 read-only view verified
- Retired checkout client removal: PASS — installed and verified
- Cinematic homepage preparation: PASS — installed and verified
- Full regressions and dependency audit: PASS — verified
- Public build and SEO verification: PASS — verified
- Public website publication: PASS — public build, local and live smoke passed
- Live smoke and CAPTCHA verification: PASS — verified
- Read-only GA4 reporting authorization: PASS — PASS — read-only GA4 Data API access confirmed
- DNS readiness observations: PENDING — PENDING — full zone comparison, Zoho mailbox acceptance and owner cutover approval required
- Consolidated commercial readiness: PASS — readiness reviewed; missing fields remain owner inputs

Pending: Approved final cinematic MP4; rerun same updater with --media; Actual business identity, package declarations, approved pricing and shipping, legal policies and stock count; GA4/Clarity live collection verification and security retention/activation as applicable; DNS cutover, custom domain HTTPS and verified free email delivery; Cashfree sandbox/live gateway authentication, stock reservation/deduction, refunds, fulfilment and launch acceptance.

If the prior visitor-intelligence run was not confirmed, do not infer activation. Read the latest journal and local report before retrying. All logs stay private.

## 2026-12-05T16:20:35+00:00 - Consolidated visitor and security intelligence

Owner confirmed previous recovery b4e1ab1 and GA4 read-only access. Owner approved expanded master tracking scope and consolidated independent updates. See docs/VISITOR_INTELLIGENCE.md for exact feature register, runtime scope, limits, provider responsibilities, activation/disable flags and retention requirements. No private report rows, secrets, or raw IPs in documentation.

- Visitor collection and security runtime: PASS — already installed, verified
- Private visitor and GA4 reporting: PASS — already installed, verified
- D1 intelligence schema: PASS — local and remote tables installed; no production synthetic records
- Retention Worker: PASS — scheduled expiry heartbeat already verified
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: FAIL — RuntimeError
- Activation settings: SKIP — prerequisite or shared state
- Full regressions and audit: PASS — verified
- Live private reports: PASS — private live views rendered, no rows printed

Pending: Expanded security logging OFF until policy, cron and metadata approval.

No DNS, email, payment, stock or customer-message changes. Actual live provider network consent/masking, confirmed conversions, full legal policies, media hooks, detailed search authorization and launch acceptance remain separate. Report file is private; share only after checking for sensitive content.

## 2026-12-05T16:47:14+00:00 - Business details and consumer policies

# Business identity, editable legal policies and launch conditions

Owner supplied 5 December 2026: Bakerlooms is the brand; Parardha Provisions and Brews is the legal business name; Chackai, Trivandrum, Kerala, PIN 695024, India; support quality@bakerlooms.com; FSSAI 21326133002021, GSTIN 32AAFPX6782K1Z2; Blended CTC Tea, 250 g; manufactured and packed by the same business at the same address; shelf life 12 months from packaging. Identifiers transcribed, not independently registry-verified. GSTIN structural/check-digit check only. Full street/building address, consumer-care phone, grievance officer name/designation/contact, legal form, applicable e-commerce food licence scope, label declarations, tax/HSN, MRP/selling price, dispatch estimate and PIN-code charges still require actual owner confirmation. Prices/rates not invented. Cashfree remains disabled. Inventory counts are private; In stock off in Keystatic shows Sold Out, separate from paused checkout. Do not expose the inventory ledger to public HTML, endpoints or analytics.

## Editing
Open local Keystatic using the existing editor launcher. Use Store settings (canonical identity and grievance fields), Products > bakerlooms-ctc-250g (product details, price, MRP, shelf life, manufacturer/packer override, licence override, In stock checkbox), Footer, Shipping and Legal pages (privacy, terms, refunds, shipping). Product-specific manufacturer and FSSAI overrides left blank to inherit Store settings. Legacy Site settings identity fields are superseded; keep editorial description and social links there. Legacy YAML policy records remain historical fallback only; edit Legal pages JSON, not legacy policy drafts. Review and publish via the existing guarded publisher. Keep the date of policy revision current and retain Git history; final checkout must capture accepted policy revision and affirmative order consent. Do not enable live payments until the launch gate passes.

## Legal research and decisions (5 December 2026)
- Consumer Protection Act 2019 and Consumer Protection (E-Commerce) Rules 2020, especially rules 4 and 7: clear identity/contact and grievance disclosures; acknowledgement within 48 hours and redress within one month; affirmative purchase consent, transparent total and charge breakdown, fair cancellation and refund treatment; preserve mandatory remedies beyond damage, including nonconformity and qualifying late delivery. Source: https://thc.nic.in/Central%20Governmental%20Rules/Consumer%20Protection%20%28E-Commerce%29%20Rules%2C%202020.pdf . Do not require an unboxing video, impose a forfeiture deadline or exclusive consumer jurisdiction. 48-hour reporting is a preference, not bar; reasonable alternative evidence; no threats. Owner policy: cancel before handover; after dispatch and email notice ordinary cancellation unavailable; verified transit damage refunded; lawful remedies prevail. No fee for pre-dispatch cancellation. New proposed operational commitments (owner review): bear reasonable return shipping for accepted claims, no hidden penalty, communicate reason and allow relevant clarification; promptly initiate accepted refunds. Actual bank/processor timing not invented. Build complaint tracking, refund status, shipment evidence and email delivery in final phase. Do not conflate company policy with statutory requirement.
- 2026 E-Commerce Amendment Rules notified, effective 1 January 2027: NCH convergence participation, recorded complaint copy, prior/reduced price disclosure and other transparency requirements. Before launch verify and implement applicable obligations; do not claim membership until confirmed. https://www.pib.gov.in/newsite/erelcontent.aspx?lang=2&reg=48&relid=294532 . National Consumer Helpline https://consumerhelpline.gov.in/public/ .
- Food Safety and Standards (Labelling and Display) Regulations 2020 and Legal Metrology (Packaged Commodities) Rules 2011: online pre-sale mandatory declarations as applicable; verify actual label and licence, price/MRP including taxes, country of origin, quantity, contact, ingredient/allergen/nutrition declarations or lawful exemptions and applicable unit pricing. Actual batch/date information on pack. Verify remaining shelf-life and e-commerce FBO licence/registration conditions; do not claim certification or legal compliance from licence digits alone. https://stg-old.fssai.gov.in/upload/uploadfiles/files/Comp_Labelling%20Display_Version%20VIII_09_09_2025.pdf ; https://www.pib.gov.in/PressReleasePage.aspx?PRID=1843147&lang=2&reg=3 ; https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2072832&lang=2&reg=48 . Check transition/amendment dates and current official text before launch. Tea Trunk and VAHDAM policy patterns consulted for proof, cancellation and shipping only: https://teatrunk.in/policies/refund-policy ; https://www.vahdam.in/pages/shipping-delivery . No text copied and no assumption that competitor clauses are lawful.
- Privacy: IT Act 2000 and applicable rules; DPDP Act 2023 and DPDP Rules 2025 notified 13 November 2025 with phased commencement (core processing provisions generally 18 months after publication, May 2027). https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf . Policy is forward-looking and does not certify compliance. Review current privacy processing, data processors, consent withdrawal, child-data obligations (no tracking of children where prohibited; appropriate age/parental safeguards needed before enabling), rights requests, breach response, actual retention and international transfers. Keep optional analytics disabled for children and until applicable safeguards verified. Existing dynamic analytics/security notice describes enabled features. Main policy avoids claiming collection enabled or guaranteeing location of hosting. CERT-In directions 28 April 2022 require covered entities to retain relevant ICT logs for 180 days and address reporting and location obligations; see applicable FAQ and legal advice before raw-IP activation. https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf . Future DPDP Rule 6 has separate security log requirements; review before commencement. No new tracking or collection enabled by this updater.

## Launch gate
Obtain full postal address and consumer-care number, appoint and publish grievance officer (name, designation, phone/email), confirm support staffing, statutory and FSSAI/Legal Metrology/DPDP/CERT-In obligations, NCH participation when applicable, actual registered information, product label and stock, taxes, prices, pincode serviceability, delivery estimate, verified email delivery and claims workflow, final payment integration and actual complaint/refund testing. Review these policies with qualified Indian legal counsel; templates cannot guarantee immunity from claims or compliance. Actual online checkout remains disabled. Keep current policy archive and do not apply new terms retroactively to accepted orders. No DNS, gateway, data retention or credentials modified in this batch.

Actual batch outcomes:
- Canonical business identity and editable grievance details: PASS — installed and verified
- Retail declarations and private stock presentation: PASS — installed and verified
- Four editable legal policies and cross-links: PASS — installed and verified
- Safety invariants: PASS — verified
- Full regressions and dependency audit: PASS — verified
- Public build and render verification: PASS — verified
- Public website publication: PASS — public deployment and smoke tests completed
- Live smoke and CAPTCHA verification: PASS — verified
- Live business and policy content: PASS — verified

## 2026-12-05T16:55:53+00:00 - Consolidated visitor and security intelligence

Owner confirmed previous recovery b4e1ab1 and GA4 read-only access. Owner approved expanded master tracking scope and consolidated independent updates. See docs/VISITOR_INTELLIGENCE.md for exact feature register, runtime scope, limits, provider responsibilities, activation/disable flags and retention requirements. No private report rows, secrets, or raw IPs in documentation.

- Visitor collection and security runtime: FAIL — RuntimeError
- Private visitor and GA4 reporting: SKIP — prerequisite or shared state
- D1 intelligence schema: SKIP — prerequisite or shared state
- Retention Worker: SKIP — prerequisite or shared state
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: SKIP — prerequisite or shared state
- Activation settings: SKIP — prerequisite or shared state
- Full regressions and audit: PASS — verified

Pending: Expanded security logging OFF until policy, cron and metadata approval.

No DNS, email, payment, stock or customer-message changes. Actual live provider network consent/masking, confirmed conversions, full legal policies, media hooks, detailed search authorization and launch acceptance remain separate. Report file is private; share only after checking for sensitive content.

## 2026-12-05T17:07:58+00:00 - Visitor intelligence rerun compatibility recovery

Revision d29ceb1 reported the first failure at analytics-notice.astro; the later business policy updater a796814 had intentionally centralized the support email. 55 JavaScript tests and executed Python regressions passed; the remaining analytics modules were skipped. Corrected the exact-source allowlist to accept the reviewed centralized notice without reverting it. Unknown changes still fail closed. Skipped prerequisites now logged. No provider, DNS, payment or security switches modified by this repair. Subsequent rerun outcome recorded separately.

## 2026-12-05T17:13:02+00:00 - Consolidated visitor and security intelligence

Owner confirmed previous recovery b4e1ab1 and GA4 read-only access. Owner approved expanded master tracking scope and consolidated independent updates. See docs/VISITOR_INTELLIGENCE.md for exact feature register, runtime scope, limits, provider responsibilities, activation/disable flags and retention requirements. No private report rows, secrets, or raw IPs in documentation.

- Visitor collection and security runtime: PASS — already installed, verified
- Private visitor and GA4 reporting: PASS — already installed, verified
- D1 intelligence schema: PASS — local and remote tables installed; no production synthetic records
- Retention Worker: PASS — scheduled expiry heartbeat already verified
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: PASS — build, local/live smoke and negative CAPTCHA checks passed
- Cloudflare metadata probe: PASS — available
- Activation settings: PASS — installed and verified
- Activation publication: PASS — build, local/live smoke and negative CAPTCHA checks passed
- Full regressions and audit: PASS — verified
- Live private reports: PASS — private live views rendered, no rows printed

Pending: Expanded security logging OFF until policy, cron and metadata approval.

No DNS, email, payment, stock or customer-message changes. Actual live provider network consent/masking, confirmed conversions, full legal policies, media hooks, detailed search authorization and launch acceptance remain separate. Report file is private; share only after checking for sensitive content.

## 2026-12-05T17:54:50+00:00 - Application security hardening

- Astro security patch: FAIL — Dependency graph paths and lock format unchanged
- Enquiry input and encoding protections: PASS — installed and verified
- Commercial JSON request protection: PASS — installed and verified
- CSP preparation and API response hardening: PASS — installed and verified
- Private console fetch isolation: PASS — installed and verified
- Guarded publication and local scan tooling: PASS — installed and verified
- Security operations and incident response guide: PASS — installed and verified
- Configuration invariants: PASS — verified
- Complete application regression suite: PASS — verified
- Release preflight and dependency audit: SKIP — Astro security patch
- Production build and output gate: SKIP — Release preflight and dependency audit
- Guarded public deployment: SKIP — Astro security patch, Production build and output gate
- Live HTTP and CAPTCHA regression: SKIP — Guarded public deployment

See docs/SECURITY_HARDENING.md for controls, decisions, pending browser enforcement, domain/account/payment tasks and incident response. No claim of full penetration-test coverage. No DNS, provider flags or payments changed. Prior updater failures and exact-source checks preserved.

## 2026-12-05T18:16:35+00:00 - Application security release recovery

Revision a6a37a1: dependency candidate rejected by identical lock-path set guard; 61 JS tests and executed Python tests passed; four release modules skipped. Exact original graph delta was not recorded. Official Astro 7.4.14 release lists runtime 0.1.3, vite-plugin-astro 0.1.4 and internal-helpers 0.13.3. Revised guard logs candidate path/version differences and accepts only reviewed package patches and relocations of identical artifacts; exact manifest/root lock, registry integrity, lifecycle, npm ci, audits, build and regression checks remain mandatory. Unknown changes stop deployment.

- Permanent dependency review correction: PASS — installed and verified
- Astro security patch: PASS — installed and verified
- Existing security controls and configuration: PASS — verified
- Complete application regression suite: PASS — verified
- Release preflight and dependency audit: PASS — Scanned 113 text files; high-confidence signatures only, not a full secret audit
Local dependency inventory and source review hints saved; manual triage required.
Production npm audit: {"critical": 0,
- Production build and output gate: FAIL — python.exe exit 1
- Guarded public deployment: SKIP — Production build and output gate
- Live HTTP and CAPTCHA regression: SKIP — Guarded public deployment

No DNS, payment, tracking or stock changes. Report-only CSP browser acceptance and full security review remain outstanding.

## 2026-12-05T18:23:49+00:00 - Security publication closeout

40923ba: Astro 7.4.14 installed and committed, 61 JS tests and executed Python tests passed, production and full npm audits zero. Build and local HTTP passed. Output gate correctly blocked dist/server/.dev.vars; no evidence of public exposure in report. Cloudflare Vite plugin generates local preview vars beside compiled Worker. Fix: retain preview vars through local smoke tests; remove only two known ignored/untracked generated paths (dist/server/.dev.vars and dist/server/.prerender/.dev.vars), refuse links and nonregular files; preserve original .dev.vars and retain full unmodified scanner. All other private artifacts still fail the gate. Publisher now runs local verification before cleanup and post-build scan. Supersedes older security recovery release sequence; do not replay those historical scripts. No DNS, tracking, stock, price or payment changes. Browser CSP enforcement, comprehensive security review, regulated logging, domain/account security and Cashfree remain pending.

- Permanent preview cleanup and publication sequence: PASS — installed and verified
- Existing patched dependency and configuration: PASS — verified
- Complete application regression suite: PASS — verified
- Release preflight and dependency audit: PASS — Scanned 113 text files; high-confidence signatures only, not a full secret audit
Local dependency inventory and source review hints saved; manual triage required.
Production npm au
- Production build and output gate: PASS — verified
- Guarded public deployment: PASS — ===== BUILD =====
Scanned 113 text files; high-confidence signatures only, not a full secret audit
Local dependency inventory and source review hints saved; manual triage required.
- Live HTTP and CAPTCHA regression: PASS — verified

## 2026-12-05T19:27:37+00:00 — Production infrastructure cutover

Owner confirmed active zone. Manual custom-domain attachment and Turnstile hostname prerequisite; source route, canonical site, robots and live verifier updated only after HTTPS health and Zoho observations pass. No DNS mutations from script. Generated configuration checked during guarded publication; keep alternate host during acceptance unless explicit --lockdown --domain-accepted. Email binding optional only with --owner-email-ready; no arbitrary recipients or historical retries. Actual browser/Zoho receipt, firewall, DNSSEC, DMARC, CSP enforcement, encrypted backup scheduling, regulated logging and Cashfree remain separate verified gates.

- Authoritative delegation and Zoho DNS observations: FAIL — RuntimeError: Cloudflare delegation cloudflare
- Existing custom-domain HTTPS: PASS — verified
- WWW and HTTP redirects: PASS — verified
- Private backup and isolated restore: PASS — SUCCESS — private backup bakerlooms-db-20261206-005719-054302.sql restored in isolated SQLite; SHA-256 db4a763bce7cabd825033df66f631b41cf6ae4fb756bbf2e4e5233848542e5ac
- Canonical URLs and persistent Worker route: SKIP — Authoritative delegation and Zoho DNS observations
- Restricted owner email binding: SKIP — Canonical URLs and persistent Worker route
- Full application regressions: PASS — verified
- Guarded deployment: SKIP — Canonical URLs and persistent Worker route
- Live apex metadata, DB and negative CAPTCHA: SKIP — Guarded deployment

## 2026-12-05T19:32:50+00:00 — Production infrastructure cutover

Recovery from 8f6c303: first Cloudflare recursive NS condition failed; original response not captured. HTTPS and redirects passed; backup restored and 61 JS tests passed. Repaired verifier logs both resolver observations including failures and retries, requires matching Cloudflare NS and preserved Zoho records; no weakening or DNS mutations. Owner confirmed active zone. Manual custom-domain attachment and Turnstile hostname prerequisite; source route, canonical site, robots and live verifier updated only after HTTPS health and Zoho observations pass. No DNS mutations from script. Generated configuration checked during guarded publication; keep alternate host during acceptance unless explicit --lockdown --domain-accepted. Email binding optional only with --owner-email-ready; no arbitrary recipients or historical retries. Actual browser/Zoho receipt, firewall, DNSSEC, DMARC, CSP enforcement, encrypted backup scheduling, regulated logging and Cashfree remain separate verified gates.

- Recursive DNS agreement and Zoho observations: PASS — verified
- Existing custom-domain HTTPS: PASS — verified
- WWW and HTTP redirects: PASS — verified
- Private backup and isolated restore: PASS — SUCCESS — private backup bakerlooms-db-20261206-010232-211078.sql restored in isolated SQLite; SHA-256 e159e5ecaf02765f26b0d3f56e4f1d5c55a8aa719a467952e662f40ffd43db69
- Canonical URLs and persistent Worker route: FAIL — ValueError: Unexpected Worker configuration or existing routes; manual review
- Restricted owner email binding: SKIP — Canonical URLs and persistent Worker route
- Full application regressions: PASS — verified
- Guarded deployment: SKIP — Canonical URLs and persistent Worker route
- Live apex metadata, DB and negative CAPTCHA: SKIP — Guarded deployment

## 2026-12-05T19:43:21+00:00 — Production infrastructure cutover

Recovery from 4db5385: recursive DNS agreement, HTTPS, redirects and backup passed. Root config compatibility guard rejected existing configuration before edits; historic snapshots show legacy assets directory ./dist. Accept only that exact legacy assets shape and remove it so Astro/Vite owns generated assets; reject unknown settings, validate generated client asset path and entry before deploying, preserve D1 and unrelated config. Actual source shape and outcome recorded below. Prior recovery from 8f6c303: first Cloudflare recursive NS condition failed; original response not captured. HTTPS and redirects passed; backup restored and 61 JS tests passed. Repaired verifier logs both resolver observations including failures and retries, requires matching Cloudflare NS and preserved Zoho records; no weakening or DNS mutations. Owner confirmed active zone. Manual custom-domain attachment and Turnstile hostname prerequisite; source route, canonical site, robots and live verifier updated only after HTTPS health and Zoho observations pass. No DNS mutations from script. Generated configuration checked during guarded publication; keep alternate host during acceptance unless explicit --lockdown --domain-accepted. Email binding optional only with --owner-email-ready; no arbitrary recipients or historical retries. Actual browser/Zoho receipt, firewall, DNSSEC, DMARC, CSP enforcement, encrypted backup scheduling, regulated logging and Cashfree remain separate verified gates.

- Recursive DNS agreement and Zoho observations: PASS — verified
- Existing custom-domain HTTPS: PASS — verified
- WWW and HTTP redirects: PASS — verified
- Private backup and isolated restore: PASS — SUCCESS — private backup bakerlooms-db-20261206-011101-593669.sql restored in isolated SQLite; SHA-256 e159e5ecaf02765f26b0d3f56e4f1d5c55a8aa719a467952e662f40ffd43db69
- Canonical URLs and persistent Worker route: PASS — installed and verified
- Restricted owner email binding: PASS — installed and verified
- Full application regressions: PASS — verified
- Guarded deployment: PASS — verified
- Live apex metadata, DB and negative CAPTCHA: PASS — verified

## 2026-12-05T20:33:29+00:00 — Production infrastructure cutover

Recovery from 4db5385: recursive DNS agreement, HTTPS, redirects and backup passed. Root config compatibility guard rejected existing configuration before edits; historic snapshots show legacy assets directory ./dist. Accept only that exact legacy assets shape and remove it so Astro/Vite owns generated assets; reject unknown settings, validate generated client asset path and entry before deploying, preserve D1 and unrelated config. Actual source shape and outcome recorded below. Prior recovery from 8f6c303: first Cloudflare recursive NS condition failed; original response not captured. HTTPS and redirects passed; backup restored and 61 JS tests passed. Repaired verifier logs both resolver observations including failures and retries, requires matching Cloudflare NS and preserved Zoho records; no weakening or DNS mutations. Owner confirmed active zone. Manual custom-domain attachment and Turnstile hostname prerequisite; source route, canonical site, robots and live verifier updated only after HTTPS health and Zoho observations pass. No DNS mutations from script. Generated configuration checked during guarded publication; keep alternate host during acceptance unless explicit --lockdown --domain-accepted. Email binding optional only with --owner-email-ready; no arbitrary recipients or historical retries. Actual browser/Zoho receipt, firewall, DNSSEC, DMARC, CSP enforcement, encrypted backup scheduling, regulated logging and Cashfree remain separate verified gates.

- Recursive DNS agreement and Zoho observations: PASS — verified
- Existing custom-domain HTTPS: PASS — verified
- WWW and HTTP redirects: PASS — verified
- Private backup and isolated restore: PASS — SUCCESS — private backup bakerlooms-db-20261206-020111-181204.sql restored in isolated SQLite; SHA-256 0506f03d476b4bee36d07c4b38a9d3e5642ab3d24438aff90d4710fbced5828b
- Canonical URLs and persistent Worker route: PASS — installed and verified
- Restricted owner email binding: PASS — already installed and verified
- Full application regressions: PASS — verified
- Guarded deployment: PASS — verified
- Live apex metadata, DB and negative CAPTCHA: PASS — verified

## 2026-12-05T20:33:37+00:00 — Production acceptance and infrastructure security

Owner confirmed all eight production acceptance checks and all nine infrastructure security checks on 2026-12-06 IST after successful revision 8232c89. Human acceptance: real browser HTTPS, contact and bulk forms with CAPTCHA, owner inbox notifications for both, external Zoho send/reply; firewall/rate limit/TLS, DNSSEC active, DMARC configured or existing identified, account MFA/security, forms and mail retested, checkout disabled. Dashboard settings and inbox contents are owner attestations, not independently read by automation. This supersedes prior pending manual acceptance in the production guide. Preserve separate intelligence retention Worker.

Public verification uses two independent recursive validating resolvers and requires authenticated DS/MX answers with identical DS sets; DMARC requires one authenticated policy and identical parsed tags. No DNS changes. If DNSSEC cannot be confirmed, keep the existing alternate-domain setting; continue independent checks. DMARC monitoring is not enforcement. Domain lockdown delegates to the exact reviewed production closeout (SHA-256 4bce02c907e11c63a5bd6a1f9b403d9affc965b0e6477e408ceb6b7d52c23086), with --lockdown --domain-accepted --owner-email-ready. The existing generated-config guard and full security/build tests are retained. No payment, regulated logging, analytics or media flags changed. Header presence is not CSP browser compatibility.

Results:
- DNSSEC authenticated DS and MX agreement: PASS — validated independent resolver observations
- DMARC authenticated policy agreement: PASS — validated independent resolver observations
- Recursive DNS agreement and Zoho observations: PASS — verified
- Existing custom-domain HTTPS: PASS — verified
- WWW and HTTP redirects: PASS — verified
- Private backup and isolated restore: PASS — SUCCESS — private backup bakerlooms-db-20261206-020111-181204.sql restored in isolated SQLite; SHA-256 0506f03d476b4bee36d07c4b38a9d3e5642ab3d24438aff90d4710fbced5828b
- Canonical URLs and persistent Worker route: PASS — installed and verified
- Restricted owner email binding: PASS — already installed and verified
- Full application regressions: PASS — verified
- Guarded deployment: PASS — verified
- Live apex metadata, DB and negative CAPTCHA: PASS — verified
- Live CSP header presence: PASS — header presence only; browser enforcement compatibility remains unverified

Remaining: verify actual browser behaviour after lockdown; full CSP enforcement only after browser/provider testing; regulated log applicability/retention and storage review; portable encrypted backup and scheduled recovery testing; notification retry/reconciliation and customer delivery; video; Cashfree and final launch. Existing private SQL backups are not certified encrypted. Do not use historical deployment updaters that assume workers.dev or different source configuration.

## 2026-12-06T05:14:04+00:00 — Post-lockdown acceptance and operational resilience

Owner explicitly confirmed all eight post-lockdown acceptance checks on 2026-12-06 IST after revision 560b771. Prior production and infrastructure acceptance are retained. Owner attestations are not independent browser or inbox telemetry. This batch does not deploy, alter DNS, enable payments, change tracking/regulated logging or switch CSP to enforcement. See docs/OPERATIONAL_RESILIENCE.md for the recovery model, browser evidence collection, task limitations and remaining implementation gates.

Outcomes:
- Encrypted backup tooling and isolated fixtures: PASS — installed and verified
- Read-only monitoring tooling and isolated fixtures: PASS — installed and verified
- CSP inventory tooling and isolated fixtures: PASS — installed and verified
- Live read-only production monitoring: PASS — All public and read-only operational observations passed
- Public HTML CSP inventory: PASS — Static HTML inventory: 11 inline active script tags; 0 inline event handlers across 4 routes. Browser compatibility unverified.
- Full application regression suite: PASS — verified

Backup activation requires official age, separately protected offline key, actual decrypted restore, off-device ciphertext copy, then scheduled-run verification. Existing plaintext backups remain; no deletion, retention or automatic retry changes. CSP inventory is not enforcement approval. Notification backlog aggregate is not a retry queue and must never trigger bulk historical resends. Regulatory logging and customer email remain gated. Video and Cashfree deferred.

## 2026-12-06T05:45:20+00:00 — Search & AI discovery engine

Source baseline 3ca306c13df5131499d71d7e85a6e4a959d89fd0. Public metadata, segmented discovery outputs, IndexNow and local discovery status are scoped to reviewed modules. No new payment, inventory, analytics, WAF or DNS changes. See docs/SEARCH_AI_DISCOVERY.md where installed. Merchant feeds, actual crawler access, verified reports and content/translation remain gated. Outcomes:
- Entity metadata and indexing controls: PASS — installed and verified
- Canonical sitemaps RSS and public catalog: PASS — installed and verified
- IndexNow publication integration: PASS — installed and verified
- Private discovery status console: PASS — installed and verified
- Discovery engineering guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Guarded publication and IndexNow: PASS — Guarded publisher and live verification returned success

## 2026-12-06T06:58:08+00:00 — Private Search & AI Discovery Intelligence

Owner reported Google/Bing and Cloudflare discovery configuration verified. Baseline 7f8f4b2. Local-only aggregate evidence store, read-only Google API commands, normalized report import, benchmark and advisory audit; no provider access verified by installation. Reuses consented referral categories. No public deployment, new D1 migration, collection, payment or security configuration changes. See docs/DISCOVERY_INTELLIGENCE.md if installed. Outcomes:
- Private discovery evidence store and report commands: FAIL — RuntimeError: python.exe exited 1
- Business Console discovery intelligence: SKIP — Dependency failed
- Discovery intelligence operating guide: SKIP — Dependency failed
- Full application regressions: PASS — verified

## 2026-12-06T07:05:41+00:00 — Private Search & AI Discovery Intelligence recovery

Incident: six Windows WinError 32 temporary SQLite cleanup errors in the first attempt. Python sqlite3 connection context manages transactions, not connection lifetime. Corrected explicit closure in finally, including schema failure; test-only direct connections now use closing. Added commit, rollback, read-only closure, schema failure closure and deletion assertions. Original installer and partial incident history retained. Owner reported Google/Bing and Cloudflare discovery configuration verified. Baseline 1e16f0362a8d7339503b8e0357a2581578daf014. Local-only aggregate evidence store, read-only Google API commands, normalized report import, benchmark and advisory audit; no provider access verified by installation. Reuses consented referral categories. No public deployment, new D1 migration, collection, payment or security configuration changes. See docs/DISCOVERY_INTELLIGENCE.md if installed. Outcomes:
- Private discovery evidence store and report commands: PASS — installed and verified
- Business Console discovery intelligence: PASS — installed and verified
- Discovery intelligence operating guide: PASS — installed and verified
- Full application regressions: PASS — verified

## 2026-12-06T11:00:42+00:00 — Discovery automation recovery (source)

Previous run installed the scheduled reporting module and operating guide, passed regression suite, but Bing returned HTTP 400 during activation and the run ended with KeyboardInterrupt before final push/handoff. Exact provider fault previously unknown. Numeric allowlisted error decoding (no raw provider messages or keys), JSON Content-Type, single authorization check per reporting run; no production changes.
- Interrupted source baseline: PASS — reviewed local commits
- Bing diagnostics and targeted regression: PASS — reviewed tests passed

## 2026-12-06T11:02:38+00:00 — Discovery automation recovery (activation)

Previous run installed the scheduled reporting module and operating guide, passed regression suite, but Bing returned HTTP 400 during activation and the run ended with KeyboardInterrupt before final push/handoff. Exact provider fault previously unknown. Numeric allowlisted error decoding (no raw provider messages or keys), JSON Content-Type, single authorization check per reporting run; no production changes.
- Interrupted source baseline: PASS — reviewed local commits
- Bing diagnostics and targeted regression: PASS — reviewed tests passed
- Source synchronization: PASS — verified
- Bing key activation: PASS — verified; Windows-protected key available
- Initial provider retrieval: PASS — all checks passed
- Windows daily schedule: PASS — registered

## 2026-12-06T11:18:46+00:00 — Discovery insights (source)

Reviewed owner-reported baseline 07ba483. Private Google page-level weekly report, owner-normalized Bing AI cited-page and Cloudflare verified crawler imports, bounded benchmark worklist, private warning heuristics, regional-language planning only. No source of actual crawler authenticity inferred from user-agent; no raw query text or visitor IPs. SQLite connections explicitly close on every path (Windows resource lifetime). Existing task unchanged; no deployment, D1, payment or security changes. Provider exports and actual AI trials still gated.
- Reviewed baseline and scheduled task: PASS — verified
- Private crawler and citation evidence, page analysis and benchmark tooling: PASS — installed and verified
- Scheduled Google page intelligence and console warnings: PASS — installed and verified
- Discovery evidence and regional-language planning guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Private import templates: PASS — SUCCESS — private import templates and 40-question worklist prepared.

## 2026-12-06T11:19:02+00:00 — Discovery insights (acceptance)

Reviewed owner-reported baseline 07ba483. Private Google page-level weekly report, owner-normalized Bing AI cited-page and Cloudflare verified crawler imports, bounded benchmark worklist, private warning heuristics, regional-language planning only. No source of actual crawler authenticity inferred from user-agent; no raw query text or visitor IPs. SQLite connections explicitly close on every path (Windows resource lifetime). Existing task unchanged; no deployment, D1, payment or security changes. Provider exports and actual AI trials still gated.
- Reviewed baseline and scheduled task: PASS — verified
- Private crawler and citation evidence, page analysis and benchmark tooling: PASS — installed and verified
- Scheduled Google page intelligence and console warnings: PASS — installed and verified
- Discovery evidence and regional-language planning guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Private import templates: PASS — SUCCESS — private import templates and 40-question worklist prepared.
- Source GitHub and handoff: PASS — verified
- Initial scheduled retrieval including Google page intelligence: PASS — SUCCESS — 9 checks passed/not due; 0 failed.

## 2026-12-06T12:02:40+00:00 — Discovery authority (source)

Reviewed owner-confirmed baseline 7f16c00. Public brand facts and optional visible article source references; ordinary HTTP discovery audit, bounded to 100 canonical pages and reviewed same-origin discovery outputs, weekly on existing task. No crawler spoofing, credentials, private response-body persistence, new tracking, payment, D1, WAF or DNS changes. Actual exports, original research, translated publication and merchant onboarding remain gated. Outcomes:
- Reviewed baseline and existing task: PASS — verified
- Official public brand facts and discovery coverage: PASS — installed and verified
- Editorial source attribution and article markup: PASS — installed and verified
- Live public discovery auditor: PASS — installed and verified
- Scheduled audit and private console: PASS — installed and verified
- Authority and evidence operating guide: PASS — installed and verified
- Full application regressions: PASS — verified

## 2026-12-06T12:04:07+00:00 — Discovery authority (acceptance)

Reviewed owner-confirmed baseline 7f16c00. Public brand facts and optional visible article source references; ordinary HTTP discovery audit, bounded to 100 canonical pages and reviewed same-origin discovery outputs, weekly on existing task. No crawler spoofing, credentials, private response-body persistence, new tracking, payment, D1, WAF or DNS changes. Actual exports, original research, translated publication and merchant onboarding remain gated. Outcomes:
- Reviewed baseline and existing task: PASS — verified
- Official public brand facts and discovery coverage: PASS — installed and verified
- Editorial source attribution and article markup: PASS — installed and verified
- Live public discovery auditor: PASS — installed and verified
- Scheduled audit and private console: PASS — installed and verified
- Authority and evidence operating guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Source GitHub and handoff: PASS — verified
- Guarded publication and IndexNow: PASS — Guarded publisher and live verification passed
- Initial public discovery verification: PASS — verified

## 2026-12-06T12:36:34+00:00 — Discovery readiness and translation review

Reviewed owner-confirmed baseline 4329a4cf0df2. Private static budgets and accessibility advisories, merchant eligibility gates (no merchant feed published), public main-text private preview, existing-evidence local warnings and Hindi/Malayalam source-hashed review packets. Existing daily task only; no production deployment, D1, payment, DNS, security, external email, new tracking or public translations. Static checks do not measure Core Web Vitals, browser behavior or verified bot access. Outcomes:
- Reviewed baseline and existing task: PASS — verified
- Static performance accessibility and merchant readiness: PASS — installed and verified
- Private translation review workflow: PASS — installed and verified
- Scheduled readiness and private console: PASS — installed and verified
- Readiness operating guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Initial private readiness snapshot: PASS — verified
- Initial private translation packets and status: PASS — verified

## 2026-12-06T13:14:26+00:00 — Functional discovery (source)

Reviewed owner-confirmed baseline adcac91. CMS opt-in informational translations (stale-source fail closed); reciprocal HTML language links, sitemap and IndexNow; private merchant draft only (no price/availability); bounded loopback Chromium mobile smoke audit, no third-party requests or new browser dependency; deduplicated local incident history and optional fixed-recipient scoped Cloudflare Email Sending REST transport with DPAPI, OFF until explicit activation. Actual translation content, commercial publication, email activation, public Markdown negotiation, brand media and Lighthouse/axe remain gated. No production D1, payment, DNS, WAF or tracking changes. Outcomes:
- Reviewed baseline and existing task: PASS — verified
- Reviewed localized publication and CMS: PASS — installed and verified
- Private merchant drafts browser runner and incident history: PASS — installed and verified
- Optional owner email transport: PASS — installed and verified
- Scheduled functional reporting and console: PASS — installed and verified
- Functional discovery operating guide: PASS — installed and verified
- Full application regressions: PASS — verified

## 2026-12-06T13:15:49+00:00 — Functional discovery (acceptance)

Reviewed owner-confirmed baseline adcac91. CMS opt-in informational translations (stale-source fail closed); reciprocal HTML language links, sitemap and IndexNow; private merchant draft only (no price/availability); bounded loopback Chromium mobile smoke audit, no third-party requests or new browser dependency; deduplicated local incident history and optional fixed-recipient scoped Cloudflare Email Sending REST transport with DPAPI, OFF until explicit activation. Actual translation content, commercial publication, email activation, public Markdown negotiation, brand media and Lighthouse/axe remain gated. No production D1, payment, DNS, WAF or tracking changes. Outcomes:
- Reviewed baseline and existing task: PASS — verified
- Reviewed localized publication and CMS: PASS — installed and verified
- Private merchant drafts browser runner and incident history: PASS — installed and verified
- Optional owner email transport: PASS — installed and verified
- Scheduled functional reporting and console: PASS — installed and verified
- Functional discovery operating guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Source GitHub and handoff: PASS — verified
- Guarded publication and IndexNow: PASS — Guarded publisher and live verification passed
- Live discovery acceptance: PASS — SUCCESS — 20 live discovery checks recorded.
- Initial private merchant draft: PASS — SUCCESS — 1 records processed.
- Initial local incident history: PASS — SUCCESS — 0 records processed.
- Initial browser smoke acceptance: FAIL — RuntimeError: python.exe exited 1

## 2026-12-06T13:22:48+00:00 — Functional discovery browser recovery

Prior functional deployment and live checks passed at 7e8daa1; initial browser acceptance failed with generic diagnostic. Exact original cause not established. Explicit loopback exclusion, debug target readiness, fixed stage codes, bounded browser fallback and nonempty report validation; no policy/sandbox bypass. No public redeployment, payment, D1, DNS, WAF, consent or credential changes. Browser acceptance: PASS — 8 pages observed; local smoke only.

## 2026-12-06T14:30:15+00:00 — Consolidated discovery closeout acceptance

Reviewed baseline b4f9c7b. Explicit Markdown URLs (no Accept-cache policy change), approved brand media, dated Atom, localized information navigation, advanced browser measurements and owner-approved screenshot baseline, private merchant compiler, normalized evidence intake, consolidated alerts. Payments, D1, DNS, WAF and visitor tracking unchanged. Actual translations, media, original evidence, commercial acceptance, platform eligibility and provider configuration remain gated. See docs/DISCOVERY_CLOSEOUT.md for commands and scope. Outcomes:
- Reviewed baseline, task and handoff: PASS — verified
- Public Markdown, Atom, approved media and localized navigation: PASS — installed and verified
- Advanced browser audit, merchant compiler and report intake: PASS — installed and verified
- Scheduled intelligence, console and consolidated alerts: PASS — installed and verified
- Consolidated operating guide: PASS — installed and verified
- Full application regressions: PASS — verified
- Reviewed source GitHub and handoff: PASS — verified
- Guarded website publication: PASS — Guarded publisher and live/IndexNow checks passed
- Initial live discovery verification: PASS — SUCCESS — 23 live discovery checks recorded.
- Current local build: PASS — verified by publisher
- Optional audited Lighthouse and axe installation: PASS — SUCCESS — 2 records processed.
- Private merchant compiler and normalized intake: PASS — private compiler and normalized intake verified; commercial publication withheld
- Advanced browser observation: PASS — 2 local pages observed; approved local axe and Lighthouse
- Updated local incident assessment: PASS — SUCCESS — 1 records processed.
- Owner email activation: GATED — Existing activation command available; no account permission or test email requested

## 2026-12-06T15:26:47+00:00 — Consolidated transport and browser security acceptance

Reviewed baseline 3c8508d. HSTS only if absent (apex max-age=86400), preserve existing edge policy; compatible COOP when absent, API-only CORP, X-XSS-Protection 0, inline event handler restriction with build guard. Hash-enhanced report-only CSP, full enforcement remains gated on genuine consent/Turnstile/payment/media compatibility. No WAF, DNS, TLS dashboard, database, payments, tracking or new account credentials. Daily bounded anonymous monitoring, no cookie values or response bodies retained. Read docs/TRANSPORT_BROWSER_SECURITY.md for remaining owner gates. Outcomes:
- Reviewed baseline, task and handoff: PASS — verified
- Anonymous security auditor and CSP preparation library: PASS — installed and verified
- Current live security baseline and policy conflict review: PASS — add apex one-day HSTS; add compatible COOP
- Static and API response hardening: PASS — installed and verified
- Scheduled security evidence and private console: PASS — installed and verified
- Transport security operating guide and installer source: PASS — installed and verified
- Full application and dependency regressions: PASS — verified
- Reviewed source GitHub and handoff: PASS — verified
- Guarded website publication and existing live regression checks: PASS — Guarded build, preview, live HTTP and IndexNow checks passed
- Live transport and header acceptance: PASS — 10
- Existing local Chromium smoke acceptance: PASS — SUCCESS — 8 records processed.
