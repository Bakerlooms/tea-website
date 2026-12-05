# Production infrastructure — active Cloudflare zone

## Configuration and safe sequencing
- Legacy root assets object {"directory":"./dist"} may be removed only if it exactly matches the reviewed historical configuration. The Astro adapter generates the final Worker entry and client asset directory; the release guard verifies both. Unexpected root routes, assets settings or environment overrides stop the affected module; no broad override.
- Recovery of revision 8f6c303: Google NS/MX/SPF/DKIM checks passed; Cloudflare NS condition failed without recording the answer; four dependent modules skipped. The cause of the differing answer is not established. Both recursive resolvers are still mandatory; the verifier now logs all eight observations, compares NS sets and normalized DKIM TXT values, retries boundedly and fails closed on disagreement. No DNS changes or cache-purge requests.
- Namecheap remains registrar. Zoho MX/SPF/DKIM and verification records stay unchanged. Attach apex bakerlooms.com to existing tea-website Worker in dashboard before running this updater. Cloudflare creates the custom-domain record. www uses proxied placeholder A 192.0.2.0 and Cloudflare redirect rule (http*://www.bakerlooms.com/* -> https://bakerlooms.com/${2}, preserve query). Never replace mail records or enable inbound Email Routing.
- Add bakerlooms.com to the existing Turnstile widget hostname list without changing keys or removing the temporary hostname until acceptance. Existing verifier checks actual hostname/action. Verify real forms manually on apex. Do not infer acceptance from negative CAPTCHA tests.
- Source of truth: wrangler.jsonc routes; Astro site and robots sitemap canonical are apex. Keep workers.dev during acceptance; preview_urls false. New deployment guard checks generated config before actual deploy. Historical updaters expecting old URL or no email are not current deployment workflows; use guarded publisher. Restrict workers.dev after domain and actual browser acceptance with --lockdown; use canonical tests thereafter.
- Before lockdown, verify apex HTTPS, www redirect, HTTP-to-HTTPS, both genuine forms, checkout-disabled behaviour, mail, and account firewall. A failed live test is not a rollback of an already accepted deployment; inspect actual state, do not rerun blindly.
- Optional --owner-email-ready only after Cloudflare Email Sending onboarded send.bakerlooms.com and verified recipient quality@bakerlooms.com. Binding restricted to that recipient and sender fixed in code configuration. No customer emails, no automatic retries of historic records; provider accepted is not delivered. Actual inbox test required. Cloudflare free only supports verified destination addresses. Customer notifications and durable retry/outbox remain separate launch gates.
- Free managed WAF, explicit block for public Keystatic endpoints, endpoint rate limits, HTTPS, DMARC monitoring, DNSSEC after stable delegation, account MFA and passkeys require dashboard owner verification. Do not challenge payment webhooks or blindly turn on global Bot Fight Mode. Do not use HSTS preload/includeSubDomains before confirming every subdomain. Never treat a DNS record alone as evidence of mail delivery or DNSSEC validation.
- Existing CSP report-only candidate stays in report-only pending real browser tests; no automatic strict CSP switch. Security retention/regulated logs, Cashfree and full security acceptance remain pending. Private D1 backup check is a point-in-time export/isolated restore, not encrypted automated backup scheduling. Keep backups encrypted locally and review retention.
- Read docs/DOMAIN_EMAIL_CUTOVER.md and docs/SECURITY_HARDENING.md alongside this guide. Cloudflare docs: https://developers.cloudflare.com/workers/configuration/routing/custom-domains/ ; https://developers.cloudflare.com/rules/url-forwarding/examples/redirect-www-to-root/ ; https://developers.cloudflare.com/email-service/configuration/send-bindings/ ; https://developers.cloudflare.com/dns/dnssec/ .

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
