# Website engineering playbook — transferable practices

Updated 2026-12-05. Read alongside INCIDENT_REGISTER.md and the current project's journal. These practices are derived from Bakerlooms, but are not a mandate to use the same stack. Validate current official docs and the target project's constraints before applying them. Examples are historical unless marked verified.

## 1. Start a new website or recover an existing one
- Establish scope, budget, user journeys, ownership, country, legal obligations, accessibility, hosting, editorial workflow, email, payment and analytics requirements. Record open decisions instead of inventing business facts.
- For an existing site, inspect actual source, lockfile, environment versions, Git status, remote revision, deployment state, database schemas and external configuration. Do not recreate working code blindly. Capture a source-only backup and a separate private database backup before risky changes.
- For a new site choose the simplest maintainable architecture: static for content; server endpoints for secrets, validation, writes, payments; hybrid if both are needed. Select CMS and hosting according to actual requirements. Astro, Keystatic, Cloudflare Workers and D1 are one verified combination for this project, not universal defaults.
- Use repository version control from the first change. Commit source, assets, lockfile, migrations, tests, configuration templates, documentation; ignore credentials, private data, build outputs, local runtime state and backup files. Inspect tracked files for accidentally committed private content. A filename filter is not a secret scanner.
- Capture reproducible tool versions and installation commands. Use npm ci from reviewed lockfile for Node projects, not arbitrary latest versions. Keep deploy and local editor modes separate if runtime compatibility requires it.

## 2. Implementation order and release gates
1. Requirements and architecture, local repository and repeatable installation.
2. Minimal working page and production-like preview; verify target deployment, protected diagnostics and rollback route.
3. Content model, responsive layouts, navigation, accessibility, semantic markup, stable URLs, sitemap, canonical URLs, error pages and draft exclusion.
4. Database migrations, backend validation, permissions, forms, authenticated admin, backup and restore.
5. Security and genuine browser acceptance before public use; apply consent controls before optional analytics.
6. Business workflows, inventory, fulfilment, notification delivery, monitoring, operational reporting.
7. Provider integrations according to user priority, including payments if needed, and approved production data/settings.
8. Domain migration only after DNS inventory and service-preservation plan; verify DNS, HTTPS, email and custom domain.
9. End-to-end production acceptance, rollback readiness, performance, mobile, keyboard and assistive technology tests, then launch.

Group compatible changes to reduce repeated interactions, but isolate active outages, migrations and provider changes when simultaneous changes would obscure causality. Use short phases within one guarded updater. Stop on unexpected revision or dirty working tree. Never reset, force-push or overwrite user changes to resolve a mismatch. Record the exact reviewed paths. Run unstaged and staged git diff --check before release; fix offending lines instead of disabling checks. Git commit and push are not proof of deployment. Build with the actual target adapter and inspect the generated config; verify runtime after deployment. Record source commit, documentation commit, deploy version, date, test evidence and pending status separately.

## 3. Runtime compatibility and external API integration
- Check framework/adapter/runtime compatibility dates, feature flags, generated configuration and lockfile, not just package docs for latest versions. Static prerendering and live Worker runtime differ; do not use build-time environment values for runtime secrets. Mocked Node tests do not prove Workers behavior.
- Test third-party communication first using safe dummy requests from the actual target runtime. Distinguish missing input, local runtime exception, timeout, HTTP status, schema, upstream errors, credentials, context mismatch, business rules and storage. Keep sensitive details out of public errors. Protected diagnostic probes must be authenticated, bounded, fixed-destination and data-minimal; remove or restrict temporary probes after diagnosis.
- For outbound credentialed requests use a fixed HTTPS endpoint, TLS verification, bounded timeout and no forwarding of credentials to redirects. Check whether redirect options are supported by deployed runtime. For the recorded Workers compatibility date 2026-11-01, manual redirect with explicit 3xx rejection worked; redirect:error did not. Recheck current docs on new projects.
- Use official APIs/SDKs where compatible with runtime; validate all responses. Handle external retries deliberately, using provider idempotency where available. Never treat HTTP 200 alone as a business success.

## 4. Form security and CAPTCHA acceptance
- Validate allowed origin, size, content type, shape, types, lengths and business constraints server-side. Reject invalid inputs before paid or expensive upstream operations. Use parameterized queries and atomic rate-limit checks; do not trust arbitrary forwarded IP headers. Minimize PII and logs; define retention.
- CAPTCHA sitekey is public, secret private. Confirm widget/hostname/action and exact runtime binding; use local test credentials only in isolated tests. Securely preflight a production secret with a deliberately invalid token before activating; a recognized invalid-token response demonstrates a usable credential/transport, not positive acceptance. Never log raw secrets or real tokens. A browser success badge is not proof of server success. Validate token server-side, success, hostname/action, expiry and replay. Fail closed on upstream failure and provide alternate contact channel. Test missing, forged, expired, reused and valid tokens; do not ask owner to repeat positive tests until negative checks show working transport and credential recognition. Confirm exactly one labelled DB record after real browser submission. Avoid blind key rotation and repeat deployments.
- Use security headers for static assets and dynamic responses, separate public/private cache rules, CSP compatible with required integrations, clickjacking and MIME protections. Audit headers on live pages and APIs. Strict script CSP, monitoring and retention need separate validation.

## 5. Database, administration and commerce
- Version schema changes in migrations. Inspect live schema and backup before applying only unapplied migrations. Never use production data for unapproved test restores. Use local/isolated restore and integrity checks; actual provider recovery needs a separate rehearsal.
- Keep PII out of CMS/Git. Administrative access needs auth, least privilege, loopback or appropriately secured server, audit trail and input validation. Read-only query validation is not proof of editing or fulfillment support. Use parameterized search and safe exports; exclude or label synthetic tests. Prevent CSV formula injection when adding CSV exports.
- Derive pricing, currency, inventory and shipping on server; integer minor units, quantity limits, valid product IDs and fail closed for missing commercial settings. Ignore browser totals. Use transactions and idempotency for order/payment processing. Verify provider webhook raw-body signature/timestamp per current provider docs, captured status, amount, currency and reference before creating paid orders. Handle retries, duplicate events, failure, refunds and reconciliation. Never turn on live payments before approved test-mode acceptance. Provider-specific code must be replaced when owner changes provider; never activate old credentials.

## 6. DNS, mail, analytics and content
- Keep registrar and DNS hosting roles separate. Inventory authoritative DNS plus account records, priorities, verification TXT, DKIM, SPF, DMARC, other services and DNSSEC/DS before migration. Compare imported records with originals; never assume automatic import is complete. Verify nameserver delegation, TLS, apex/www redirect and inbound/outbound mail after change. Do not replace an existing mail service's MX merely to send notifications. Check provider policies, quotas, pricing and account eligibility; free tiers may not allow arbitrary customer messages. Persist enquiries before attempting mail, distinguish stored from delivered, and implement retry/idempotency when needed.
- For analytics use consent before nonessential tracking, do not collect PII in analytics, mask forms in session replay, and use tagged links for QR/campaign attribution. Direct traffic is ambiguous. GA4/Clarity and search webmaster tools were planned for Bakerlooms but not yet activated at this checkpoint. Validate actual event collection and data availability, not just links to dashboards. Decide retention and reporting requirements.
- Verify CMS draft/publish behavior, rich text and links, image accessibility, internal/external linking, SEO and sitemap before production. Empty-content warnings are not automatically errors. Test real editor-produced records and production rendering separately.

## 7. Dependency and incident management
- Record full advisories, affected versions, dependency chains, severity and runtime reachability. Do not equate audit counts with independently exploitable defects. Evaluate remediation in an isolated clone or temp directory; review manifest/lockfile graph changes, run install/build/regression/preview; only deploy accepted candidate. Never use npm audit fix --force by default. If blocked, document risk, compensating controls and follow-up. Do not falsely mark vulnerabilities fixed.
- Incident workflow: identify exact failure stage and symptoms; preserve evidence, revision, runtime and inputs (sanitized); separate hypothesis from proven cause; compare actual source and generated deployment configuration; reproduce narrowly; fix minimally; test failure AND success on target runtime; record remaining risks and rollback. Avoid changing credentials before transport reaches provider. Avoid guessing from a generic error. Document each failed attempt to prevent repeating it.
- Use an append-only journal for every batch (including failure); update incident register when an incident changes; record user decisions and superseded plans, source paths and exact command procedures. GitHub synchronization and handoff export follow clean committed source. On failed push, record local-only state; do not advertise a synced snapshot. A live site can differ from the latest documentation-only Git revision.

## 8. Handoff and fresh-site use
- Read START_HERE.md, the latest manifest, playbook, incident register and full AI_WEBSITE_CONTEXT.md; use the source ZIP for exact project recovery, not as universal template. Verify SHA-256 and safe archive paths before extraction. Clone authorized repository if history is required. Preserve historical snapshots. On a different project do not reuse domains, business identity, IDs, secrets, database contents or provider accounts.
- Recreate approved external resources with fresh authorized credentials, substitute correct account identifiers, inspect and apply schema to new empty DB, install dependencies, build, test and deploy. Source snapshots do not contain live data or credentials and cannot guarantee every external account is available. Review for accidental secrets before sharing.
- For ongoing work, update journal with requirements, changes, commands, tests, actual failures, cause evidence, deployment and unresolved work; commit/push reviewed changes; regenerate handoff and confirm latest pointer. Extend the generic playbook and incident register when a new transferable lesson is established. Do not claim background monitoring or automatic updates outside executed scripts.

## Official reference starting points (verify current versions)
- https://docs.astro.build/ — framework and adapter behavior
- https://keystatic.com/docs — editor integration
- https://developers.cloudflare.com/workers/ — runtime, compatibility, secrets, deployment
- https://developers.cloudflare.com/d1/ — schema, migrations and export
- https://developers.cloudflare.com/turnstile/get-started/server-side-validation/ — verification and provider errors
- https://docs.npmjs.com/cli/ — lockfile and audit
- https://git-scm.com/docs — revision, diff, commit and archive

## Credential-only deployment acceptance

After a recognized direct provider preflight and a successful secret update, do not immediately rotate or upload the secret again solely because one live request rejects it. Inspect active deployment versions and repeat bounded, harmless negative checks against each affected endpoint. Require consistent invalid-token rejection before genuine browser acceptance. Mixed results can indicate propagation, traffic splitting, binding scope or provider variation; do not assert causation without evidence. Record actual outcomes, not just command success. Never record secret values.

## Local business time and administration

Store UTC instants; render the business's explicit timezone in UI and exports. Convert inclusive local-date filters to half-open UTC intervals and test midnight boundaries, naive UTC and explicit ISO offsets. Never rewrite historical data simply to change display. For other regions with daylight saving, use an IANA timezone database rather than a fixed offset; IST has no current seasonal shift. Separate owner observations, exact test marker checks, aggregate counts and inbox confirmation. Keep private admin on authenticated loopback, reject cross-origin writes, escape HTML, validate all input and SQL literals/IDs, restrict state transitions and use optimistic compare-and-set. Test writes using isolated synthetic data, not customer records. Bound pagination and exports; mitigate CSV formula execution, protect exports outside Git, distinguish recorded send from actual delivery. Changes to local tools require tests and source synchronization, not an unnecessary public deployment.

## Dependency repair and analytics launch gates

Generate lockfile repair candidates outside the working tree; inspect dependency graph, registry integrity and runtime compatibility before installation. Preserve rollback lockfile and run real framework build, Worker checks and security regressions. Use default-off analytics, explicit consent, bounded event labels, no PII, provider configuration and real network verification before activation. Detailed diagnostic reports stay private; print concise terminal result and upload only for failures.

## Coordinated SDK upgrades and privacy-preserving engagement

A toolchain can legitimately depend on a prerelease internally; compare the actual installed and proposed channel/version and vendor release, not just a generic semver predicate. Permit a narrowly reviewed graph, keep manifest and compatibility date fixed, require audit and real Worker regression gates. Do not equate a zero npm audit with zero security risk. Instrument analytics behind explicit default-off settings; bounded category labels, foreground-only sampled time, distinguish inferred reads and click intent from confirmed conversions, and verify network consent/revocation before activation. Never claim full session coverage from consent-limited analytics.

## Provider reporting vs collection

Use read-only, least-privilege provider credentials outside source control; fixed allowlisted API requests, escaped HTML, bounded date ranges, no query/report data in diagnostic logs. Native aggregate reporting and individual replays are distinct. A dashboard should show unconfigured/empty/error states explicitly rather than fabricate data. Keep reporting setup separate from consent-gated collection, review provider defaults and privacy disclosure before activating tracking.

## Security telemetry design

Separate bounded security evidence from consented aggregate analytics. Use trusted edge metadata, fixed route/status categories, pseudonymous HMAC correlation, no request bodies/query strings/credentials, narrow raw IP access only if necessary, legal retention review, independent purge and quota controls. Never infer identity or maliciousness solely from IP geography or ASN. Preserve UTC storage/IST presentation. Test real runtime metadata and routing coverage; do not imply historical reconstruction or complete visitor coverage.

## Preflight archive safety before committing new file classes

When introducing a proposed schema or unusual extension, validate the staged Git tree using the same export policy before commit/push. Permit exact reviewed schema-only paths with content integrity checks; re-review changed contents. Do not bypass private-file gates or move inactive migrations into an active migration directory. Maintain the prior latest pointer until all new archive checks complete. Test success and rejection in an isolated repository with synthetic fixtures, and separately verify GitHub and handoff synchronization. Path checks are not a secret scanner.

## Editorial SEO and commerce boundaries

Extend CMS schema with backward-compatible optional fields; test generated HTML and draft exclusion with synthetic fixtures, remove them and rebuild before deployment. Use safe JSON serialization in script elements; never interpolate raw HTML or invent dates/authors/ratings. Keep canonical URLs consistent with the real domain. Separate local catalogue flags from deployed configuration, unit inventory, verified payment and fulfilment state; test each business transition separately.

## DNS delegation and transactional email gates

Before a registrar nameserver change, inventory the complete active zone, check mail provider MX priorities, one SPF record, all DKIM selectors, DMARC, verification and non-mail records; compare target zone and DNS-only proxy state. Recursive queries are sampled evidence, not an authoritative export. Resolve DNSSEC delegation in correct order; test independent inbox send/receive before and after, verify HTTPS/canonical paths and preserve rollback. Use a separate sending subdomain when preserving another provider inbound. Restrict outbound recipient, distinguish accepted/queued from delivered and confirm actual inbox; persist enquiries before notifying, never lose records on notification failure. Recheck live plan limits and provider docs at deployment.

## Analytics loader acceptance and cached pages

Recheck persisted consent on cross-tab changes and page restore, focus and visibility. If storage denies writes, attempt to clear prior permission; stop custom events and request provider denial, warn if persistence unavailable. Account for automatic vendor-collected metadata as well as custom parameters. Restrict unsafe referrers; privacy tradeoffs can reduce measured traffic. Verify real network traffic, provider settings, privacy disclosure and actual reporting separately from synthetic control-flow tests.

## Counted inventory and payment integration

Distinguish physical count, availability flag and available-to-promise stock. Use append-only, idempotent ledger entries and one atomic compare-and-insert; reject stale requests and negative balances. Verify with isolated fixtures, preserve private backups, never seed production with invented counts. Link paid-order reservations and reconciliation only after verified payment and cancellation lifecycle is designed. Keep UTC storage and business timezone display.

## Modular batch engineering

Consolidate compatible work. Define a bounded file set and targeted tests for each independent module; stage and validate archive safety before committing. On local failure restore only uncommitted module-owned files, keep earlier commits, skip dependents, continue independent checks. Shared safety failures (dirty tree, Git divergence, uncertain commit or remote effects) block unsafe continuation. Journal actual module-level outcomes, then synchronize and export. Do not confuse pending owner inputs or disabled collection with completed production acceptance. Use concise final status and private detailed failure report only.

## Rejected local HTTP request handling

A server that closes while unread request body bytes remain may cause a TCP reset instead of a readable error on some stacks. Keep authorization checks first; only discard small, valid-length rejected bodies with a short timeout and never parse or execute them. Reject ambiguous framing and do not drain oversized bodies. Do not weaken CSRF controls or suppress test assertions. Distinguish a transport interruption from a failed business invariant, exercise repeated synthetic requests, and never retry an uncertain production mutation without verifying its result. Preserve independent successful modules and journal exact outcomes.

## Separate consented visitor measurement from security evidence

Use minimal bounded event schemas, random scoped identifiers, no persistent device fingerprints or raw ordinary IP; allowlist actual public routes, separate security evidence and provider analytics, keep customer records out. Store UTC, display IST, label network/geo unknown or inferred, do not treat network operator as personal identity. Deploy independent retention job with verified heartbeat; fail closed for new collection when stale; expiry is not proof of deletion from backups or legal compliance. Avoid build-system generated config redirection when deploying a separate Worker. Test scoped rollback, empty reports, missing schema/metadata, real consent and provider behaviour. Do not activate tracking by merely installing code.

## Commerce and cinematic readiness without live activation

Separate actual provider authentication from internal storage; validate server quotes and use atomic transactions with unique payment/order IDs, reject wrong environment, prevent late downgrade, and do not count sandbox as revenue. Keep PII in business storage only, never raw webhooks or credentials in Git. Prepared schema is not fulfilment or inventory integration. Reconcile late payments before releasing holds. For video use explicit asset enablement, muted short intro, seekable scroll timeline, skip/reduced motion and fallback; test real assets on supported devices. Check hosting size caps. Independent modules can fail safely while others proceed; additive D1 changes need verified backups and must not be blindly reversed.

## Separate consented visitor measurement from security evidence

Use minimal bounded event schemas, random scoped identifiers, no persistent device fingerprints or raw ordinary IP; allowlist actual public routes, separate security evidence and provider analytics, keep customer records out. Store UTC, display IST, label network/geo unknown or inferred, do not treat network operator as personal identity. Deploy independent retention job with verified heartbeat; fail closed for new collection when stale; expiry is not proof of deletion from backups or legal compliance. Avoid build-system generated config redirection when deploying a separate Worker. Test scoped rollback, empty reports, missing schema/metadata, real consent and provider behaviour. Do not activate tracking by merely installing code.

## Consumer policy and identity engineering

Use one canonical editable identity source, dynamic contact details, product overrides only when necessary, separate public availability flag from private inventory quantity and store/payment gates. Review current statutory effective dates, legal consumer remedies, actual data-processing scope and retention; distinguish industry practice from law. Do not invent IDs, pricing, addresses, complaint officers, processing timelines or certifications. Retain accepted policy version and affirmative consent at checkout; review with local counsel. Publish related legal disclosures as one coherent public release; independently successful source modules remain available after isolated failure.

## Separate consented visitor measurement from security evidence

Use minimal bounded event schemas, random scoped identifiers, no persistent device fingerprints or raw ordinary IP; allowlist actual public routes, separate security evidence and provider analytics, keep customer records out. Store UTC, display IST, label network/geo unknown or inferred, do not treat network operator as personal identity. Deploy independent retention job with verified heartbeat; fail closed for new collection when stale; expiry is not proof of deletion from backups or legal compliance. Avoid build-system generated config redirection when deploying a separate Worker. Test scoped rollback, empty reports, missing schema/metadata, real consent and provider behaviour. Do not activate tracking by merely installing code.

## 2026-12-05T17:07:58+00:00 - Visitor intelligence rerun compatibility recovery

Revision d29ceb1 reported the first failure at analytics-notice.astro; the later business policy updater a796814 had intentionally centralized the support email. 55 JavaScript tests and executed Python regressions passed; the remaining analytics modules were skipped. Corrected the exact-source allowlist to accept the reviewed centralized notice without reverting it. Unknown changes still fail closed. Skipped prerequisites now logged. No provider, DNS, payment or security switches modified by this repair. Subsequent rerun outcome recorded separately.

## Separate consented visitor measurement from security evidence

Use minimal bounded event schemas, random scoped identifiers, no persistent device fingerprints or raw ordinary IP; allowlist actual public routes, separate security evidence and provider analytics, keep customer records out. Store UTC, display IST, label network/geo unknown or inferred, do not treat network operator as personal identity. Deploy independent retention job with verified heartbeat; fail closed for new collection when stale; expiry is not proof of deletion from backups or legal compliance. Avoid build-system generated config redirection when deploying a separate Worker. Test scoped rollback, empty reports, missing schema/metadata, real consent and provider behaviour. Do not activate tracking by merely installing code.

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
