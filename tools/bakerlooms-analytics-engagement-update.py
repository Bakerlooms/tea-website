"""Guarded Cloudflare dependency remediation and default-off engagement instrumentation.
No credentials, payment, mail, DNS or database writes. Private detailed report; one terminal status.
"""
from pathlib import Path
from datetime import datetime
import contextlib, importlib.util, json, shutil, sys, tempfile
ROOT=Path.cwd()
BASE='ef520823bd83c26cf6450949740f2e2862562eb5'
REPORT=Path.home()/'bakerlooms-analytics-engagement-results.txt'
SELF='tools/bakerlooms-analytics-engagement-update.py'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md','docs/ANALYTICS_SETUP.md']
CORE='src/lib/analytics-core.mjs'
CLIENT='src/components/AnalyticsConsent.astro'
CONFIG='src/content/analytics/config.json'
EVENTS='src/lib/analytics-events.mjs'
BROWSER='src/lib/analytics-browser.mjs'
TEST='tools/test-analytics-engagement.mjs'
# Exact transition recorded in the owner's audit report; no generic beta allowance.
TRANSITIONS={
'node_modules/@cloudflare/vite-plugin':('1.72.0','1.72.1'),
'node_modules/@cloudflare/vite-plugin/node_modules/ws':('8.22.0',None),
'node_modules/@cloudflare/workers-utils':('0.60.0','0.61.0'),
'node_modules/miniflare':('5.20261129.0-beta','5.20261201.0-beta'),
'node_modules/minimatch':('11.0.9','11.0.10'),
'node_modules/workerd':('1.20261129.1','1.20261201.1'),
'node_modules/wrangler':('4.170.0','4.171.0'),
'node_modules/ws':('8.21.0','8.23.1'),
}
for platform in ('darwin-64','darwin-arm64','linux-64','linux-arm64','windows-64'):
    TRANSITIONS['node_modules/@cloudflare/workerd-'+platform]=('1.20261129.1','1.20261201.1')

def reviewed(a,b,manifest_old,manifest_new):
    if manifest_old!=manifest_new:return False,'root manifest changed'
    if a.get('lockfileVersion')!=b.get('lockfileVersion'):return False,'lockfile format changed'
    old,new=a.get('packages',{}),b.get('packages',{})
    if not old or not new or old.get('')!=new.get(''):return False,'root package changed'
    changed={}
    for path in set(old)|set(new):
        x,y=old.get(path),new.get(path)
        if x==y:continue
        if not path:return False,'root record changed'
        xv,yv=(x or {}).get('version'),(y or {}).get('version')
        # Even same-version metadata changes outside the approved paths are rejected.
        if path not in TRANSITIONS:return False,'unexpected changed path '+path
        if (xv,yv)!=TRANSITIONS[path]:return False,'unexpected transition '+path+' '+str((xv,yv))
        changed[path]=(xv,yv)
        if y:
            if y.get('link') or not str(y.get('resolved','')).startswith('https://registry.npmjs.org/') or not str(y.get('integrity','')).startswith(('sha512-','sha1-')):return False,'unverified registry metadata '+path
            if y.get('hasInstallScript') and not (x or {}).get('hasInstallScript'):return False,'new install script '+path
    if changed!=TRANSITIONS:return False,'candidate no longer matches complete reviewed transition'
    return True,'exact reviewed Cloudflare SDK transition including existing beta channel, deduplicated ws; manifest unchanged'

def selftest_gate():
    root={'name':'test','version':'1.0.0'}
    old={'':root};new={'':root}
    for p,(x,y) in TRANSITIONS.items():
        if x:old[p]={'version':x,'resolved':'https://registry.npmjs.org/x','integrity':'sha512-synthetic'}
        if y:new[p]={'version':y,'resolved':'https://registry.npmjs.org/y','integrity':'sha512-synthetic'}
    a={'lockfileVersion':3,'packages':old};b={'lockfileVersion':3,'packages':new}
    assert reviewed(a,b,root,root)[0]
    import copy
    c=copy.deepcopy(b);c['packages']['node_modules/miniflare']['version']='5.20261202.0-beta';assert not reviewed(a,c,root,root)[0]
    c=copy.deepcopy(b);c['packages']['node_modules/other']={'version':'1.0.0'};assert not reviewed(a,c,root,root)[0]
    c=copy.deepcopy(b);c['packages']['node_modules/ws']['resolved']='https://untrusted.example/x';assert not reviewed(a,c,root,root)[0]
    assert not reviewed(a,b,root,{'name':'other'})[0]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    a=load('foundation','tools/bakerlooms-analytics-foundation-update.py');a.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=a.log
    check=a.check;git=a.git;run=a.run
    check(git('rev-parse','HEAD',show=False)==BASE,'Expected latest journal revision')
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export()
    check(h.text(CORE).rstrip()==a.CORE_TEXT.rstrip(),'Exact analytics helper baseline')
    check(h.text(CLIENT).rstrip()==a.CLIENT_TEXT.rstrip(),'Exact consent component baseline')
    check(json.loads(h.text(CONFIG))==json.loads(a.CONFIG_TEXT),'Analytics remains disabled and unconfigured')
    for p in (EVENTS,BROWSER,TEST,SELF):check(not (ROOT/p).exists(),'New path unused: '+p)
    selftest_gate();a.log('PASS: Exact dependency transition acceptance and rejection tests')
    backup=ROOT/'.backups'/('analytics-engagement-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [*DOCS,CORE,CLIENT,CONFIG,'package.json','package-lock.json']:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    a.log('Private source backup: '+str(backup))
    global VALIDATED
    VALIDATED=True
    # Reuse tested install/rollback routine but substitute the exact transition gate.
    original_audit=a.audit
    candidate_clean=False
    def audit_checked(cwd):
        nonlocal candidate_clean
        result=original_audit(cwd)
        if Path(cwd).resolve()!=ROOT.resolve():
            candidate_clean=result['total']==0
        return result
    def gated_review(*args):
        if not candidate_clean:return False,'candidate audit did not reach zero findings'
        return reviewed(*args)
    a.audit=audit_checked
    a.candidate_review=gated_review
    changed,before,after,reason=a.dependency();a.log(reason)
    # Default-disabled provider configuration; no analytics collection until a later explicit activation.
    h.write(CONFIG,json.dumps({'enabled':False,'ga4MeasurementId':'','clarityEnabled':False,'clarityProjectId':''},indent=2))
    h.write(CORE,a.CORE_TEXT.replace('bakerlooms_analytics_consent_v1','bakerlooms_analytics_consent_v2'))
    markup=a.CLIENT_TEXT.split('<script>',1)[0]
    markup=markup.replace("import { validMeasurementId } from '../lib/analytics-core.mjs';", "import { validMeasurementId } from '../lib/analytics-core.mjs';\nimport { validClarityId } from '../lib/analytics-events.mjs';")
    markup=markup.replace('const active = config.enabled === true && validMeasurementId(config.ga4MeasurementId);',"const clarity = config.clarityEnabled === true && validClarityId(config.clarityProjectId) ? config.clarityProjectId : '';\nconst active = config.enabled === true && (validMeasurementId(config.ga4MeasurementId) || Boolean(clarity));")
    markup=markup.replace('data-measurement={config.ga4MeasurementId}', 'data-measurement={config.ga4MeasurementId} data-clarity={clarity}')
    markup=markup.replace('Allow optional analytics to help us understand which pages visitors use.', 'Allow optional analytics (Google Analytics and, when enabled, Microsoft Clarity heatmaps and session recordings) to help us understand which pages visitors use.')
    h.write(CLIENT,markup+"<script>\nimport { mountAnalytics } from '../lib/analytics-browser.mjs';\nmountAnalytics(document.getElementById('bl-analytics'));\n</script>\n")
    for p,content in [(EVENTS,EVENTS_TEXT),(BROWSER,BROWSER_TEXT),(TEST,TEST_TEXT)]:h.write(p,content)
    run(['node','--test',TEST]);a.regress()
    # Verify disabled pages really contain no rendered loader UI or direct third-party scripts.
    for rel in ('index.html','contact/index.html','bulk-order/index.html','cart/index.html','articles/index.html'):
        page=(ROOT/'dist/client'/rel).read_text(encoding='utf-8');check('id="bl-analytics"' not in page,'Disabled analytics UI absent: '+rel)
        import re
        check(not re.search(r'<script[^>]+src=[\"\']https://(?:www\.googletagmanager\.com|www\.clarity\.ms)/',page,re.I),'No direct analytics tags: '+rel)
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'''## {stamp} - Coordinated Cloudflare SDK remediation and analytics engagement

- Prior candidate audit (report 2026-12-05, journal ef52082) reduced five findings to zero, but a generic no-prerelease gate rejected the installed-beta to newer-beta Miniflare transition. Exact dependency path/version review now permits only the observed coordinated SDK change, including ws deduplication, not an arbitrary beta upgrade. Official release: https://github.com/cloudflare/workers-sdk/releases/tag/wrangler@4.171.0
- Audit before {json.dumps(before)}; after {json.dumps(after)}. {reason} Full graph and advisories retained privately in the diagnostic report. No forced upgrades. Rollback on local install or regression failure.
- Installed consent-gated event helpers and browser loader, with both GA4 and Clarity disabled by default. No provider account, tracking data, or production conversion verified. Bounded category-only link events, public page views, sampled foreground page/section milliseconds, scroll depth, approximate article-read event, strict allowlisted QR/social campaign landing parameters; excludes sensitive pages and arbitrary query/fragment values. Clarity excludes all query/fragment pages. No custom session identifier or PII in custom events. Native provider reporting, actual account setup, confirmed database-backed conversions and integrated dashboard remain pending.
- Source files, tests and setup register updated. Owner-facing timestamps remain IST; database UTC. Cashfree deferred; no payment, DNS, email or secret changes. Actual publication result follows. Detailed report stays local; success requires no upload.''')
    h.append(DOCS[1],f'''## {stamp} - Overly restrictive dependency gate

Observed: npm audit candidate zero findings, rejected solely because the existing Miniflare beta was upgraded within its current channel. Review exact transitions, official release and integrity metadata rather than blanket beta rejection; install and test before deploying. {reason} Audit before {json.dumps(before)}; after {json.dumps(after)}. Remaining findings must not be marked resolved.''')
    h.append(DOCS[2],'''## Coordinated SDK upgrades and privacy-preserving engagement

A toolchain can legitimately depend on a prerelease internally; compare the actual installed and proposed channel/version and vendor release, not just a generic semver predicate. Permit a narrowly reviewed graph, keep manifest and compatibility date fixed, require audit and real Worker regression gates. Do not equate a zero npm audit with zero security risk. Instrument analytics behind explicit default-off settings; bounded category labels, foreground-only sampled time, distinguish inferred reads and click intent from confirmed conversions, and verify network consent/revocation before activation. Never claim full session coverage from consent-limited analytics.''')
    h.append(DOCS[3],'''## Engagement layer and future provider activation

This section supersedes the earlier foundation-only limitations. Both providers remain OFF (`enabled:false`, `clarityEnabled:false`, empty IDs). Consent v2 local preference; previous v1 preference is intentionally not reused. Activate only after configuring GA4 and Clarity accounts, approving privacy policy, strict masking in Clarity, disabling advertising and GA4 enhanced measurement, and checking all provider requests for raw URL/referrer/PII leakage. Microsoft Clarity may collect cookieless data after a denied consent signal; do not load its tag before consent, and verify withdrawal/reload behavior before enabling. No provider data has been collected or verified yet.

- `bl_page_engagement`: incremental foreground/focused page milliseconds, not session length; one-second samples capped at two seconds, flush every 15s and on pagehide. Short visits and interrupted samples may be lost. GA4 session metrics/device dimensions are native provider reports, not custom fingerprinting.
- `bl_section_engagement`: incremental milliseconds assigned to dominant visible `main section`, ordinal `section_1`...`section_20` within `bl_page`; mapping can change after redesign. Add stable semantic section labels after cinematic layout is final.
- `bl_scroll_depth`: threshold 25/50/75/90 of document visible depth, not proof of reading. `bl_article_read`: heuristic of >=30s foreground time and >=50% visible depth, once per page instance. `bl_link_click`: bounded categories, no raw links/text; CTA clicks are intent, not confirmed form or purchase conversions. Button-based cart events and verified conversions still pending.
- QR landing links may use ONLY `?utm_medium=qr`; analogous `social`/`social-media` allowed. GA4 uses explicit sanitized page URL and categorized referrer; arbitrary query/fragment pages and sensitive forms/cart/confirmation are excluded. Clarity excludes even approved tagged URLs. Unknown referrers remain direct/unknown. Register `bl_page`, `bl_source`, `bl_section`, `bl_link_category`, `bl_article`, `bl_depth` custom dimensions as appropriate and `bl_duration_ms` numeric metric (milliseconds). Verify Realtime/DebugView, actual network, no pre-consent tag, decline, allow, withdraw, across tabs, sensitive and tagged URLs; no real customer PII in tests.
- Official docs: https://developers.google.com/analytics/devguides/collection/ga4/events ; https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-consent-api-v2 . Remaining: provider setup, consent verification, private read-only GA4 Data API and Clarity reporting integration, Search Console/Bing, stored-enquiry and paid-order conversions, inventory and fulfilment. Do not equate partial coverage with complete visitor monitoring.''')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    paths=[*DOCS,CORE,CLIENT,CONFIG,EVENTS,BROWSER,TEST,SELF]+(['package-lock.json'] if changed else [])
    git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed paths staged')
    run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Coordinated SDK security review and default-off engagement instrumentation'],timeout=1200)
    h.sync();check(h.clean(),'Published working directory clean')
    m=load('fetchcheck','tools/bakerlooms-worker-fetch-recovery.py');m.REPORT=REPORT;m.log=a.log
    v=m.mod('verify','tools/bakerlooms-verify.py');m.health(v);check(m.negative(v)==['TS-01','TS-03','TS-01','TS-03'],'Live CAPTCHA negative checks remain valid')
    app=git('rev-parse','HEAD',show=False);final=a.audit(ROOT)
    h.append(DOCS[0],f'### {datetime.now().isoformat(timespec="seconds")} - Actual publication outcome\n\n- Application revision {app}. Build, local/production smoke tests, engagement unit tests, owner-console tests and live CAPTCHA negative tests passed. Final npm production audit {json.dumps(final)}. GA4 and Clarity OFF; real account and consent network acceptance still pending. No new enquiries submitted.')
    h.commit([DOCS[0]],'Record engagement publication and final dependency audit')
    return final['total'],git('rev-parse','--short','HEAD',show=False)

EVENTS_TEXT="import {pageKey, sourceCategory} from './analytics-core.mjs';\nexport function publicPage(path, search='', hash='') {\n  const page=pageKey(path);\n  if (!page || hash || ['/contact/','/bulk-order/','/cart/','/contact/sent/'].includes(page)) return null;\n  if (search && !/^\\?utm_medium=(qr|social|social-media)$/.test(search)) return null;\n  return page;\n}\nexport function validClarityId(id) { return typeof id==='string' && /^[a-z0-9]{6,20}$/i.test(id); }\nexport function linkCategory(href, origin) {\n  try {\n    const u=new URL(href,origin);\n    if (!['http:','https:'].includes(u.protocol) || u.username || u.password) return null;\n    if (u.origin!==origin) return 'external';\n    const p=pageKey(u.pathname);\n    if (!p) return null;\n    if (p==='/contact/') return 'contact';\n    if (p==='/bulk-order/') return 'bulk_order';\n    if (p==='/cart/') return 'cart';\n    if (p==='/tea/') return 'catalogue';\n    if (p.startsWith('/tea/')) return 'product';\n    if (p==='/articles/') return 'articles';\n    if (p.startsWith('/articles/')) return 'article';\n    return 'other_internal';\n  } catch { return null; }\n}\nexport function dominantSection(rects, height) {\n  if (!(height>0)) return null;\n  let best=null, score=0;\n  for (const r of rects.slice(0,20)) {\n    const visible=Math.max(0,Math.min(r.bottom,height)-Math.max(r.top,0));\n    if (visible>=Math.min(height,Math.max(0,r.bottom-r.top))*0.5 && visible>score) {best=r.id;score=visible;}\n  }\n  return best;\n}\nexport function boundedDelta(now, previous, visible) {\n  const elapsed=now-previous;\n  return visible && Number.isFinite(elapsed) && elapsed>0 ? Math.min(2000,elapsed) : 0;\n}\nexport function depthPercent(scroll, height, total) {\n  return total>0 ? Math.max(0,Math.min(100,Math.round((scroll+height)/total*100))) : 0;\n}\n// No custom identifiers, raw URLs, form values, link text or referrer strings are emitted.\nexport function attachEngagement({win=window, doc=document, page, emit, allowed}) {\n  const sections=[...doc.querySelectorAll('main section')].slice(0,20);\n  let last=win.performance.now(), total=0, pending=0, sectionMs=new Map(), maxDepth=0, sentDepth=0, read=false;\n  const article=page.startsWith('/articles/')&&page!=='/articles/';\n  function sample() {\n    const now=win.performance.now(), active=allowed()&&doc.visibilityState==='visible'&&doc.hasFocus();\n    const dt=boundedDelta(now,last,active);last=now;\n    if (!dt) return;\n    total+=dt;pending+=dt;\n    const section=dominantSection(sections.map((el,i)=>{const r=el.getBoundingClientRect();return {id:'section_'+(i+1),top:r.top,bottom:r.bottom};}),win.innerHeight);\n    if(section) sectionMs.set(section,(sectionMs.get(section)||0)+dt);\n    maxDepth=Math.max(maxDepth,depthPercent(win.scrollY,win.innerHeight,doc.documentElement.scrollHeight));\n    for(const threshold of [25,50,75,90]) if(maxDepth>=threshold&&sentDepth<threshold){emit('bl_scroll_depth',{bl_depth:threshold});sentDepth=threshold;}\n    if(article&&!read&&total>=30000&&maxDepth>=50){emit('bl_article_read',{});read=true;}\n    if(pending>=15000)flush();\n  }\n  function flush(){\n    if(!allowed()){pending=0;sectionMs.clear();return;}\n    if(pending>=1){emit('bl_page_engagement',{bl_duration_ms:Math.round(pending)});pending=0;}\n    for(const [section,ms] of sectionMs) if(ms>=1)emit('bl_section_engagement',{bl_section:section,bl_duration_ms:Math.round(ms)});\n    sectionMs.clear();\n  }\n  const timer=win.setInterval(sample,1000);\n  const transition=()=>{last=win.performance.now();if(doc.visibilityState!=='visible'||!doc.hasFocus())flush();};\n  doc.addEventListener('visibilitychange',transition);win.addEventListener('blur',transition);win.addEventListener('focus',transition);\n  win.addEventListener('pagehide',flush);\n  function click(e){\n    if(!allowed()||!e.isTrusted)return;\n    const a=e.target?.closest?.('a[href]'); if(!a)return;\n    const category=linkCategory(a.getAttribute('href'),win.location.origin);\n    if(category)emit('bl_link_click',{bl_link_category:category,bl_article:article?'yes':'no'});\n  }\n  doc.addEventListener('click',click,true);\n  return ()=>{win.clearInterval(timer);doc.removeEventListener('visibilitychange',transition);win.removeEventListener('blur',transition);win.removeEventListener('focus',transition);win.removeEventListener('pagehide',flush);doc.removeEventListener('click',click,true);pending=0;sectionMs.clear();};\n}\nexport function safeSource(ref, host, search) { return sourceCategory(ref,host,search); }\n"
BROWSER_TEXT="import {validMeasurementId,readConsent,writeConsent,CONSENT_KEY} from './analytics-core.mjs';\nimport {publicPage,validClarityId,attachEngagement,safeSource} from './analytics-events.mjs';\nexport function mountAnalytics(root){\n  if(!root||root.dataset.mounted)return;\n  root.dataset.mounted='yes';\n  const id=root.dataset.measurement||'', clarityId=root.dataset.clarity||'';\n  const ga=validMeasurementId(id), clarity=validClarityId(clarityId);\n  const panel=document.getElementById('bl-analytics-choice');\n  const page=publicPage(location.pathname,location.search,location.hash);\n  let choice='unset', started=false, clarityStarted=false, stop=()=>{};\n  try{choice=readConsent(localStorage);}catch{}\n  function allowed(){return choice==='allow';}\n  function start(){\n    if(started||!allowed()||!page||(!ga&&!clarity))return;\n    started=true;\n    const w=window;\n    if(ga){\n      w.dataLayer=w.dataLayer||[];w.gtag=function(){w.dataLayer.push(arguments);};\n      w.gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});\n      w.gtag('consent','update',{analytics_storage:'granted'});\n      w.gtag('js',new Date());\n      const pageUrl=location.origin+page;\n      w.gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:pageUrl,page_referrer:''});\n      const emit=(event,params)=>{if(allowed())w.gtag('event',event,{...params,bl_page:page,page_location:pageUrl,page_referrer:''});};\n      emit('page_view',{bl_source:safeSource(document.referrer,location.hostname,location.search)});\n      const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(id);script.referrerPolicy='no-referrer';document.head.append(script);\n      stop=attachEngagement({page,emit,allowed});\n    }\n    // Clarity records page URLs; exclude ALL query/fragment-bearing URLs and sensitive routes.\n    if(clarity&&!location.search&&!location.hash){\n      clarityStarted=true;\n      w.clarity=w.clarity||function(){(w.clarity.q=w.clarity.q||[]).push(arguments);};\n      w.clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'granted'});\n      const s=document.createElement('script');s.async=true;s.src='https://www.clarity.ms/tag/'+encodeURIComponent(clarityId);s.referrerPolicy='no-referrer';document.head.append(s);\n    }\n  }\n  function deny(reload){\n    choice='deny';stop();\n    if(ga&&started){window['ga-disable-'+id]=true;window.gtag?.('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});}\n    if(clarityStarted)window.clarity?.('consentv2',{ad_Storage:'denied',analytics_Storage:'denied'});\n    if(reload&&(started||clarityStarted))location.reload();\n  }\n  if(panel)panel.hidden=choice!=='unset';\n  if(allowed())start();\n  document.getElementById('bl-analytics-settings')?.addEventListener('click',()=>{if(panel)panel.hidden=!panel.hidden;});\n  document.getElementById('bl-analytics-allow')?.addEventListener('click',()=>{\n    let saved=false;try{saved=writeConsent(localStorage,'allow');}catch{}\n    if(!saved)return;choice='allow';if(panel)panel.hidden=true;start();\n  });\n  document.getElementById('bl-analytics-deny')?.addEventListener('click',()=>{\n    let saved=false;try{saved=writeConsent(localStorage,'deny');}catch{}\n    if(panel)panel.hidden=saved;deny(saved);\n    if(!saved){if(panel)panel.hidden=false;window.alert('Your privacy choice could not be saved. Analytics events have been stopped on this page; check browser storage before continuing.');}\n  });\n  window.addEventListener('storage',e=>{if(e.key===CONSENT_KEY||e.key===null){let v='unset';try{v=readConsent(localStorage);}catch{}if(v!=='allow'&&allowed())deny(true);}});\n}\n"
TEST_TEXT="import test from 'node:test';\nimport assert from 'node:assert/strict';\nimport {publicPage,validClarityId,linkCategory,dominantSection,boundedDelta,depthPercent,safeSource,attachEngagement} from '../src/lib/analytics-events.mjs';\ntest('allowlisted campaign URLs only; sensitive pages and raw query blocked',()=>{\n assert.equal(publicPage('/','?utm_medium=qr'),'/');assert.equal(publicPage('/','?utm_medium=qr&email=x'),null);assert.equal(publicPage('/','?utm_medium=qr&utm_medium=qr'),null);assert.equal(publicPage('/contact/'),null);assert.equal(publicPage('/bulk-order/'),null);assert.equal(publicPage('/cart/'),null);assert.equal(publicPage('/articles/tea/','','#a'),null);assert.equal(publicPage('/articles/tea/'),'/articles/tea/');assert.equal(safeSource('','bakerlooms.com','?utm_medium=qr'),'qr');assert.equal(validClarityId('abc12345'),true);assert.equal(validClarityId('https://evil.test'),false);\n});\ntest('click classification never emits links, credentials or visitor values',()=>{\n const o='https://bakerlooms.com';assert.equal(linkCategory('/bulk-order/?name=private',o),'bulk_order');assert.equal(linkCategory('https://other.test/a?email=secret',o),'external');assert.equal(linkCategory('mailto:foo@example.test',o),null);assert.equal(linkCategory('javascript:alert(1)',o),null);assert.equal(linkCategory('https://user:secret@other.test/',o),null);assert.equal(linkCategory('/api/health',o),null);\n});\ntest('foreground time and visibility calculations are bounded',()=>{\n assert.equal(boundedDelta(1000,0,true),1000);assert.equal(boundedDelta(30000,0,true),2000);assert.equal(boundedDelta(1000,0,false),0);assert.equal(boundedDelta(0,1000,true),0);assert.equal(dominantSection([{id:'a',top:-200,bottom:250},{id:'b',top:250,bottom:900}],600),'b');assert.equal(dominantSection([{id:'a',top:700,bottom:900}],600),null);assert.equal(depthPercent(400,600,2000),50);\n});\ntest('engagement sends only bounded categories and stops after withdrawal',()=>{\n let t=0, cb, active=true, focused=true;const events=[];const handlers={};\n const doc={querySelectorAll:()=>[{getBoundingClientRect:()=>({top:0,bottom:600})}],visibilityState:'visible',hasFocus:()=>focused,documentElement:{scrollHeight:1200},addEventListener:(k,f)=>handlers[k]=f,removeEventListener:()=>{}};\n const win={performance:{now:()=>t},innerHeight:600,scrollY:0,location:{origin:'https://bakerlooms.com'},setInterval:f=>{cb=f;return 1},clearInterval:()=>{},addEventListener:(k,f)=>handlers[k]=f,removeEventListener:()=>{}};\n const stop=attachEngagement({win,doc,page:'/articles/tea/',emit:(e,p)=>events.push([e,p]),allowed:()=>active});\n for(let i=0;i<30;i++){t+=1000;cb();}assert.equal(events.filter(x=>x[0]==='bl_article_read').length,1);assert.equal(events.filter(x=>x[0]==='bl_page_engagement').reduce((n,x)=>n+x[1].bl_duration_ms,0),30000);assert.equal(events.filter(x=>x[0]==='bl_section_engagement').reduce((n,x)=>n+x[1].bl_duration_ms,0),30000);\n focused=false;t+=1000;cb();const n=events.length;active=false;focused=true;t+=1000;cb();handlers.click({isTrusted:true,target:{closest:()=>({getAttribute:()=>'/tea/'})}});assert.equal(events.length,n);stop();\n});\n"

VALIDATED=False
if __name__=='__main__':
    REPORT.write_text('Bakerlooms engagement and coordinated dependency recovery '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            remaining,rev=main()
        if remaining:
            print(f'PARTIAL — engagement published; {remaining} dependency findings remain. Revision {rev}. Report: {REPORT}');sys.exit(2)
        print(f'SUCCESS — dependency audit clean; engagement installed (analytics OFF); GitHub/handoff synced. Revision {rev}.');sys.exit(0)
    except (Exception,KeyboardInterrupt) as e:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(e).__name__+': '+str(e)[:500]+'\n')
        if VALIDATED:
            try:
                p=ROOT/DOCS[0];p.write_text(p.read_text(encoding='utf-8-sig').rstrip()+'\n\n### '+datetime.now().isoformat(timespec='seconds')+' - Interrupted engagement update\n\n- Verification interrupted. See private bakerlooms-analytics-engagement-results.txt. Reconcile source, GitHub and deployment state before retrying; do not commit incomplete changes.\n',encoding='utf-8',newline='\n')
            except Exception:pass
        print('FAILED — update stopped at a verification gate. Report: '+str(REPORT));sys.exit(1)
