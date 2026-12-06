# Incident register — evidence and preventive lessons

As of 2026-12-05, summarized from available project reports and the cumulative journal. This is not a verbatim transcript. For all later updates and detailed history, read the newest AI_WEBSITE_CONTEXT.md alongside this register. Keep entries even if later superseded. Status labels distinguish resolved, partially resolved and pending.

| Incident | Symptom / evidence | Cause and response | Status / prevention |
|---|---|---|---|
| Foundation editor/runtime | Keystatic exports error; Worker HTTP 500; initial foundation reports | Astro environment accessor incompatible; local editor separated from Cloudflare adapter; production runtime env resolver repaired; duplicate product collection removed | Resolved in earlier verified foundation. Verify actual runtime, not only build. |
| Windows HTTPS and reporting | Python TLS verification failed; native command logs incomplete | Windows curl.exe used with TLS enabled, no proxy for loopback and secret headers through stdin; Python reports capture actual results | Resolved; do not disable TLS. |
| Missing prices/shipping | Checkout or shipping unavailable | Business configuration deliberately unset; server rejects incomplete or retired products | Intentional; never invent prices or bypass server validation. |
| Email notifications | D1 stored but no inbox delivery | Provider none, free Zoho plan not selected for automated transactional mail; Cloudflare destination verified, sending configuration pending | Pending; distinguish submission storage and delivery; preserve Zoho DNS. |
| Bulk updater revision mismatch | Original updater stopped at 9058d02 instead of expected ef2119c | Stale baseline; corrected updater against current source; preserve historical DB and removed 5kg product | Resolved; revision guards prevent overwrites. |
| Git publication exit 2 | Staged src/pages/api/bulk-order.ts:21 trailing whitespace, 27 reviewed staged paths | Space-only line; fixed and improved publisher; e339fa6 deployed and 8aa58c9 journal synced | Resolved; staged and unstaged diff checks before deployment. |
| Empty articles warning | glob-loader no .mdoc after synthetic draft removed | Empty collection intentional; local publish/link/draft/sitemap tests completed | Expected nonfatal warning; genuine editorial content pending. |
| Dependency audit | 4 high, 1 low finding; closeout report shows @cloudflare/vite-plugin, miniflare, wrangler and ws linked, minimatch separately | Candidate audit zero but changed graph or root manifest, rejected by patch-only guard; actual packages unchanged | Pending manual compatible upgrade, isolated test and deployment. ws GHSA-37g9-w4hg-h9qr, minimatch GHSA-3924-r96c-gp9w as recorded. |
| First CAPTCHA acceptance failure | Both forms blocked, zero stored; browser tests at journal 2268851 | Generic verification error lacked provider reason. Improved browser token collection, reset and safe errors; re-entered secret but TS-06 persisted | Original cause not proven; security remains fail closed. |
| Siteverify transport investigation | TS-06 even for forged input; subsequent TS-06-FETCH-TYPE after transport revision | URL encoding, timeout, JSON/status classification added; mocked tests passed, production TypeError persisted | Transport defect subsequently confirmed; mocks alone not sufficient. |
| Worker redirect compatibility | Protected production probe at ee12f25: manual-form and manual-json reached provider (400 invalid-input-secret for dummy secret); old error mode threw exact Invalid redirect value TypeError | Compatibility date 2026-11-01 and no fetch_redirect_error flag. Manual redirect plus explicit 3xx rejection restored transport | Confirmed resolved transport defect. Check runtime date/flags and use safe target-runtime probes. Does not prove cause of original first failure. |
| Current Turnstile credential rejection | At 3e48be4, both actual endpoints reject forged input with TS-02 while missing tokens TS-01; no further browser testing | Provider secret missing/rejected category; presence in protected diagnostics and earlier format validation do not prove correct credential. Direct preflight against Siteverify required before replacement; validate exact widget and destination | Pending. CAPTCHA mandatory; positive acceptance not verified. Do not rotate or bypass blindly. |

## Current evidence and remaining tasks
- Latest application ee12f25, documentation 3e48be4d21ddf2e95968575530d3168acda4f8fa; Cloudflare d98fb95a-9467-43c9-9def-c8f6d3c1e952. 16/16 automated tests, build, local/live HTTP checks passed; genuine CAPTCHA acceptance still pending. Evidence bakerlooms-worker-fetch-recovery.txt, 2026-12-05 16:32.
- Cashfree only, integration deferred until final phase. Old Razorpay endpoints hard-disabled. Dependencies, advanced Business Console, inventory, fulfilment, analytics, content/SEO, DNS, Zoho preservation, email, cinematic media, commercial settings and launch remain pending.
- Actual live outcome can change after this checkpoint. Read full latest journal for subsequent incidents and results. Do not use historical status as current verification.

## 2026-12-05T16:46:47 — credential closeout outcome

Direct credential preflight recognized, Worker upload returned success, but deployed endpoints still returned TS-01, TS-02, TS-01, TS-03. Investigate binding/configuration; no genuine tests attempted.

See cumulative journal and report for actual verification. No CAPTCHA bypass.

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

## 2026-12-05T17:14:16 - Genuine form reconciliation and IST display

Owner confirms both messages visible in private console; exact prior synthetic contact marker query originally returned zero and the relaxed marker query now returned {"marker_rows": 0, "captcha_passed": 0, "contact_rows": 0, "sent": 0}. Do not confuse owner confirmation with automated matching. Current form acceptance is owner-confirmed; independent exact-marker proof remains limited to reported counts. Time display issue: UTC timestamps shown without local conversion. Fixed in local console by explicit UTC parsing, conversion to IST and half-open UTC filters. Five synthetic test groups and live read-only queries passed. Email not activated; recorded send flag is not proof of inbox delivery. No public deployment needed.

## 2026-12-05T17:32:07 - Dependency review

Candidate rejected: major, prerelease or downgrade node_modules/miniflare. Original dependencies retained. Before {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}; after {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}. Keep unresolved findings explicit.

## 2026-12-05T17:43:39 - Overly restrictive dependency gate

Observed: npm audit candidate zero findings, rejected solely because the existing Miniflare beta was upgraded within its current channel. Review exact transitions, official release and integrity metadata rather than blanket beta rejection; install and test before deploying. Compatible candidate installed; local build and regressions passed. Audit before {"info": 0, "low": 1, "moderate": 0, "high": 4, "critical": 0, "total": 5}; after {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Remaining findings must not be marked resolved.

## 2026-12-05T18:02:05 - Analytics account/reporting boundary

Previous exact dependency transition passed according to owner; current audit {"info": 0, "low": 0, "moderate": 0, "high": 0, "critical": 0, "total": 0}. Do not interpret empty GA4 reports, missing custom dimensions or unconfigured provider access as zero traffic. Local console reporting is separate from collection and activation. No production report acceptance claimed.

## 2026-12-05T18:11:23 - Network attribution and security evidence

IP addresses, cities and ASNs are not reliable identities or proof of malicious intent. Existing hashes are not reversible. Request metadata may be absent in framework/static paths; validate at the real edge. Separate security collection from marketing and do not activate without retention and quota controls. No live event capture verified.

## 2026-12-05T18:15:55 - Handoff false-positive SQL classification

Symptom: private-file review stopped export after successful commit 9ea9edd. Root cause: path-only SQL filter rejected an intentionally inactive DDL-only schema under database/security/. Repair: narrow exact path exception with reviewed content digest, validated at tree and ZIP boundaries, plus isolated regression test. Never whitelist entire backup directories or move dormant migrations into active migration paths just to pass an exporter. Commit success and export success are separate acceptance gates. Do not rerun a completed update after downstream export failure.

## 2026-12-05T18:22:29 - Editorial release safeguards

Local synthetic published/draft fixtures checked generated routes, sitemap exclusion, internal/external links, related content and metadata; removed in finally block and rebuilt before staging. Source-only operational flags are not unit inventory. Do not publish test content or infer fulfilment authorization from a status aggregate.

## 2026-12-05T18:30:01 - DNS and email preventive controls

No new outage observed in this batch. Recursive DNS observations cannot enumerate the zone, identify unknown DKIM selectors, establish proxy status, or prove cutover readiness. Preserve full current DNS inventory and compare exact target records; do not confuse provider acceptance with inbox delivery. Old DS at registrar can break delegation. Keep Zoho inbound and dedicated Cloudflare sending subdomain separate. No paid mail or arbitrary customer sends on free plan.

## 2026-12-05T18:36:52 - Consent and DNS preventive review

Potential stale permission on BFCache restore and automatic provider metadata from unsafe referrer were identified in source review, not observed production leaks (tracking OFF). Hardened guards and synthetic checks. Saved DNS comparison review: ["bakerlooms.com TXT: REVIEW (Google PRESENT, Cloudflare PRESENT)", "zmail._domainkey.bakerlooms.com TXT: REVIEW (Google PRESENT, Cloudflare PRESENT)"]. Do not infer authoritative truth from two recursive resolver responses; no cutover approved.

## 2026-12-05T18:45:30 - Inventory preventive controls

Unknown physical stock is not zero. An append-only movement ledger with atomic expected-sequence checks, bounds and operation uniqueness protects against stale forms and duplicate submissions. No test stock in production; restore backup before schema changes. No claim of stock reservation until payment lifecycle is implemented. No observed production inventory error in this batch.

## 2026-12-05T13:31:12+00:00 — Independent module orchestration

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

Do not treat an isolated failure as failure of all modules. Preserve verified commits; never reset unrelated work. Retry only failed scopes after reviewing private report. No production restoration or data activation inferred from local tests.

## 2026-12-05T13:49:32+00:00 — Windows local HTTP rejection interruption

WinError 10053 while reading a 404 to a rejected POST; later unchanged tests passed. Do not classify as an inventory computation defect or proven antivirus/firewall issue. Test repeated synthetic rejection with no database access, preserve exact Origin/Host/token checks, bound reads by length and timeout, keep stock changes read-only. No retry of live mutations. Recovery outcomes:
- Bounded rejected POST handling: PASS
- Stock reconciliation and IST CSV: PASS
- Private backup integrity: PASS
- Read-only GA4 reporting authorization: PENDING
- DNS cutover readiness: PENDING
- Full regression and dependency audit: PASS

## 2026-12-05T15:32:46+00:00 - Consolidated intelligence module outcomes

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

Independent failures remain isolated; no unsupported inference of malicious intent or actual browser/provider collection. Review private diagnostics if a module failed.

## 2026-12-05T16:03:56+00:00 - Completion batch outcomes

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

## 2026-12-05T16:20:35+00:00 - Consolidated intelligence module outcomes

- Visitor collection and security runtime: PASS — already installed, verified
- Private visitor and GA4 reporting: PASS — already installed, verified
- D1 intelligence schema: PASS — local and remote tables installed; no production synthetic records
- Retention Worker: PASS — scheduled expiry heartbeat already verified
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: FAIL — RuntimeError
- Activation settings: SKIP — prerequisite or shared state
- Full regressions and audit: PASS — verified
- Live private reports: PASS — private live views rendered, no rows printed

Independent failures remain isolated; no unsupported inference of malicious intent or actual browser/provider collection. Review private diagnostics if a module failed.

## 2026-12-05T16:47:14+00:00 - Business policy batch

- Canonical business identity and editable grievance details: PASS — installed and verified
- Retail declarations and private stock presentation: PASS — installed and verified
- Four editable legal policies and cross-links: PASS — installed and verified
- Safety invariants: PASS — verified
- Full regressions and dependency audit: PASS — verified
- Public build and render verification: PASS — verified
- Public website publication: PASS — public deployment and smoke tests completed
- Live smoke and CAPTCHA verification: PASS — verified
- Live business and policy content: PASS — verified

Prevent unlawful blanket exclusions: preserve mandatory remedies, allow reasonable alternative evidence and distinguish policy preference from statutory deadline. Missing named grievance officer/phone and legal review remain launch blockers.

## 2026-12-05T16:55:53+00:00 - Consolidated intelligence module outcomes

- Visitor collection and security runtime: FAIL — RuntimeError
- Private visitor and GA4 reporting: SKIP — prerequisite or shared state
- D1 intelligence schema: SKIP — prerequisite or shared state
- Retention Worker: SKIP — prerequisite or shared state
- GA4 read-only access: PASS — PASS — read-only GA4 Data API access confirmed
- Public deployment: SKIP — prerequisite or shared state
- Activation settings: SKIP — prerequisite or shared state
- Full regressions and audit: PASS — verified

Independent failures remain isolated; no unsupported inference of malicious intent or actual browser/provider collection. Review private diagnostics if a module failed.

## 2026-12-05T17:07:58+00:00 - Visitor intelligence rerun compatibility recovery

Revision d29ceb1 reported the first failure at analytics-notice.astro; the later business policy updater a796814 had intentionally centralized the support email. 55 JavaScript tests and executed Python regressions passed; the remaining analytics modules were skipped. Corrected the exact-source allowlist to accept the reviewed centralized notice without reverting it. Unknown changes still fail closed. Skipped prerequisites now logged. No provider, DNS, payment or security switches modified by this repair. Subsequent rerun outcome recorded separately.

## 2026-12-05T17:13:02+00:00 - Consolidated intelligence module outcomes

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

Independent failures remain isolated; no unsupported inference of malicious intent or actual browser/provider collection. Review private diagnostics if a module failed.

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
