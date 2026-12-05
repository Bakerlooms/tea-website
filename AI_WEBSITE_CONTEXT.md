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
