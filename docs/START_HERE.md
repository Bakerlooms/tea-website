# Start here — AI website engineering handoff

1. Read LATEST.json in the handoff root to locate the newest complete snapshot. Older revision folders are historical; do not pick one by guesswork. If the root pointer is missing, compare manifest commits with the authorized repository and the current project journal.
2. In the selected snapshot read WEBSITE_ENGINEERING_PLAYBOOK.md (generic methods), INCIDENT_REGISTER.md (known failures and lessons), then AI_WEBSITE_CONTEXT.md (authoritative detailed project history and newest actual outcomes). The latter may supersede old entries in the incident register.
3. For a different website, use the playbook as a process and adapt architecture/providers to its own requirements. Do not copy Bakerlooms account IDs, domains, credentials or commercial facts. For exact Bakerlooms recovery, use authorized GitHub clone or the source ZIP; verify SHA-256 in source-manifest.json. Portable Markdown is an alternative with embedded base64 ZIP; it can exceed AI input limits. Git history is available via authorized GitHub, not the ZIP.
4. Treat source, lockfile, migrations and current official provider docs as authoritative. Distinguish mock/local/live testing, configuration from activation, and unresolved issues from verified fixes. Do not claim all functionality works when a specific acceptance gate failed.
5. Review contents before sharing. No live customer data or secret values should be included. Credentials, external account authorization, database restoration and untracked assets are separate owner-controlled prerequisites. Path filters are not a guarantee that tracked source contains no private data.
6. Every new batch: record requirements, exact changes, errors, causes (confirmed or hypothesis), fixes, evidence, pending items, revisions, commands and recovery steps in AI_WEBSITE_CONTEXT.md. Add new transferable lessons to docs/WEBSITE_ENGINEERING_PLAYBOOK.md and incident summaries to docs/INCIDENT_REGISTER.md. Commit/push reviewed updates, then run tools/bakerlooms-handoff.py. If publication or push fails, preserve local journal and report; do not claim sync. No unattended updates occur unless a separately authorized automation is configured.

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
