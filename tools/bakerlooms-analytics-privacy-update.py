"""Guarded analytics privacy hardening, private DNS review, reporting readiness.
No tracking activation, DNS change, secret update or customer-data export.
"""
from pathlib import Path
from datetime import datetime
import contextlib, importlib.util, json, re, shutil, sys
ROOT=Path.cwd()
BASE='faae5fb'
REPORT=Path.home()/'bakerlooms-analytics-privacy-results.txt'
SELF='tools/bakerlooms-analytics-privacy-update.py'
BROWSER='src/lib/analytics-browser.mjs'
EVENTS='src/lib/analytics-events.mjs'
TEST='tools/test-analytics-consent.mjs'
GUIDE='docs/ANALYTICS_ACTIVATION.md'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md','docs/ANALYTICS_SETUP.md','docs/DOMAIN_EMAIL_CUTOVER.md']

def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def patch_once(s,old,new):
    if s.count(old)!=1:raise RuntimeError('Unexpected exact analytics source anchor')
    return s.replace(old,new,1)

REFERRER=r'''
// A provider may collect automatic metadata in addition to our custom parameters.
// Permit empty referrers, origin-only external referrers, and approved internal public pages.
export function tagSafeReferrer(ref,origin){
  if(!ref)return true;
  try{
    const u=new URL(ref);
    if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.search||u.hash)return false;
    return u.origin===origin ? Boolean(publicPage(u.pathname)) : u.pathname==='/';
  }catch{return false;}
}
'''

def browser_source(old):
    s=patch_once(old,'attachEngagement,safeSource}', 'attachEngagement,safeSource,tagSafeReferrer}')
    s=patch_once(s,"  function allowed(){return choice==='allow';}","  function allowed(){try{return choice==='allow'&&readConsent(localStorage)==='allow';}catch{return false;}}")
    s=patch_once(s,"if(started||!allowed()||!page||(!ga&&!clarity))return;","if(started||!allowed()||!page||(!ga&&!clarity)||!tagSafeReferrer(document.referrer,location.origin))return;")
    s=patch_once(s,"    if(panel)panel.hidden=saved;deny(saved);", "    // If writing deny fails, attempt to remove the old allow value.\n    if(!saved){try{localStorage.removeItem(CONSENT_KEY);saved=localStorage.getItem(CONSENT_KEY)===null;}catch{}}\n    if(panel)panel.hidden=saved;deny(saved);")
    s=patch_once(s,"  window.addEventListener('storage',e=>{if(e.key===CONSENT_KEY||e.key===null){let v='unset';try{v=readConsent(localStorage);}catch{}if(v!=='allow'&&allowed())deny(true);}});", "  function syncConsent(){\n    let v='unset';try{v=readConsent(localStorage);}catch{}\n    if(v!=='allow'&&choice==='allow')deny(true);\n  }\n  window.addEventListener('storage',e=>{if(e.key===CONSENT_KEY||e.key===null)syncConsent();});\n  // A restored BFCache page may have missed a storage event while frozen.\n  window.addEventListener('pageshow',syncConsent);\n  window.addEventListener('focus',syncConsent);\n  document.addEventListener('visibilitychange',syncConsent);")
    return s

TEST_SOURCE=r'''import test from 'node:test';
import assert from 'node:assert/strict';
import {mountAnalytics} from '../src/lib/analytics-browser.mjs';
import {tagSafeReferrer} from '../src/lib/analytics-events.mjs';
import {CONSENT_KEY} from '../src/lib/analytics-core.mjs';
const origin='https://bakerlooms.com';
function fixture({path='/',search='',hash='',ref='',stored=null,failWrite=false,failRemove=false,ga='G-TEST12345',cl='test12345'}={}){
 const scripts=[],handlers={},elements={},alerts=[];let reloads=0,v=stored;
 const root={dataset:{measurement:ga,clarity:cl}};
 for(const id of ['choice','settings','allow','deny'])elements['bl-analytics-'+id]={hidden:true,addEventListener:(k,f)=>handlers[id+':'+k]=f};
 const doc={referrer:ref,visibilityState:'visible',hasFocus:()=>true,documentElement:{scrollHeight:1200},querySelectorAll:()=>[],getElementById:k=>elements[k],createElement:()=>({}),head:{append:s=>scripts.push(s)},addEventListener:(k,f)=>{(handlers['doc:'+k]??=[]).push(f)},removeEventListener:()=>{}};
 const loc={origin,hostname:'bakerlooms.com',pathname:path,search,hash,reload:()=>reloads++};
 const win={location:loc,performance:{now:()=>0},innerHeight:600,scrollY:0,setInterval:()=>1,clearInterval:()=>{},addEventListener:(k,f)=>{(handlers['win:'+k]??=[]).push(f)},removeEventListener:()=>{},alert:s=>alerts.push(s)};
 const storage={getItem:k=>{assert.equal(k,CONSENT_KEY);return v},setItem:(k,x)=>{if(failWrite)throw Error('fixture');v=x},removeItem:()=>{if(failRemove)throw Error('fixture');v=null}};
 Object.assign(globalThis,{window:win,document:doc,location:loc,localStorage:storage});
 mountAnalytics(root);
 return {root,win,scripts,alerts,click:id=>handlers[id+':click'](),emit:(k,e={})=>(handlers[k]||[]).forEach(f=>f(e)),get reloads(){return reloads},get stored(){return v},change:x=>v=x};
}
test('no provider loading before consent, reject stays off',()=>{
 const f=fixture();assert.equal(f.scripts.length,0);f.click('deny');assert.equal(f.stored,'deny');assert.equal(f.scripts.length,0);assert.equal(f.reloads,0);
});
test('allow loads exactly one tag per provider, ad permissions remain denied',()=>{
 const f=fixture();f.click('allow');f.click('allow');assert.equal(f.scripts.length,2);assert.equal(f.stored,'allow');assert.match(f.scripts[0].src,/googletagmanager/);assert.match(f.scripts[1].src,/clarity\.ms/);
 const calls=f.win.dataLayer.map(x=>Array.from(x));assert.equal(calls[0][2].ad_storage,'denied');assert.equal(calls.find(x=>x[0]==='config')[2].send_page_view,false);assert.equal(f.win.clarity.q[0][1].ad_Storage,'denied');assert.equal(f.win.clarity.q[0][1].analytics_Storage,'granted');
 f.click('deny');assert.equal(f.stored,'deny');assert.equal(f.reloads,1);assert.equal(f.win['ga-disable-G-TEST12345'],true);assert.equal(f.win.clarity.q.at(-1)[1].analytics_Storage,'denied');
});
test('sensitive routes and unsafe URLs never start either provider',()=>{
 for(const opts of [{path:'/contact/'},{path:'/cart/'},{path:'/bulk-order/'},{path:'/api/health'},{search:'?email=private'},{hash:'#private'},{ref:origin+'/contact/?email=private'},{ref:'https://other.test/private'}]){
  const f=fixture({...opts,stored:'allow'});assert.equal(f.scripts.length,0,JSON.stringify(opts));
 }
 assert.equal(fixture({stored:'allow',search:'?utm_medium=qr'}).scripts.length,1);
 assert.equal(fixture({stored:'allow',ref:'https://www.google.com/'}).scripts.length,2);
});
test('referrer guard permits public route or origin only',()=>{
 for(const ref of ['',origin+'/',origin+'/articles/tea/','https://chatgpt.com/'])assert.equal(tagSafeReferrer(ref,origin),true);
 for(const ref of [origin+'/cart/',origin+'/?private=x','https://other.test/path','https://other.test/?x=1','https://name:password@other.test/','bad'])assert.equal(tagSafeReferrer(ref,origin),false);
});
test('storage changes and restored pages recheck consent',()=>{
 for(const event of ['win:storage','win:pageshow','win:focus','doc:visibilitychange']){
  const f=fixture({stored:'allow'});assert.equal(f.scripts.length,2);f.change('deny');f.emit(event,{key:CONSENT_KEY});assert.equal(f.reloads,1,event);assert.equal(f.win['ga-disable-G-TEST12345'],true);
 }
});
test('failed deny write clears old permission when possible; otherwise warns',()=>{
 let f=fixture({stored:'allow',failWrite:true});f.click('deny');assert.equal(f.stored,null);assert.equal(f.reloads,1);assert.equal(f.alerts.length,0);
 f=fixture({stored:'allow',failWrite:true,failRemove:true});f.click('deny');assert.equal(f.reloads,0);assert.equal(f.alerts.length,1);assert.equal(f.win['ga-disable-G-TEST12345'],true);assert.equal(f.win.clarity.q.at(-1)[1].analytics_Storage,'denied');
});
'''

GUIDE_TEXT='''# Analytics activation — gates, reporting and privacy review

Tracking remains OFF. This guide is not legal advice or approval of a public privacy policy.

## Account settings (complete before collection)
- GA4: use the existing Bakerlooms property and web data stream. Set reporting timezone India and currency INR; Enhanced measurement OFF, Google Signals and ads personalization OFF; no separately installed tags. Confirm the public G- measurement ID matches the configured data stream. Set user/event-data retention to the shortest suitable available period (proposed two months, owner approval required); check provider controls and their scope. Do not enable ads integration.
- In GA4 Admin > Custom definitions, create event-scoped dimensions with exact event parameters `bl_page`, `bl_source`, `bl_section`, `bl_link_category`, `bl_article`, `bl_depth`. Create event-scoped numeric metric `bl_duration_ms` using standard numeric units (values represent milliseconds). Definitions are not retroactive and need processing time. Never register IP, email, telephone, exact location or fingerprint values.
- Clarity: select the existing Bakerlooms project, verify Strict masking and cookie-consent configuration in Settings. If either control is unavailable or unconfirmed, keep Clarity disabled. Do not install a second Clarity tag. Confirm masking via actual recording review using synthetic public content; do not record contact, bulk-order, cart, checkout or payment pages. No personal identifiers passed to Identify API.
- Read-only aggregate reporting is independent: see docs/ANALYTICS_SETUP.md. Authorize a Viewer-only GA4 service account, enable Google Analytics Data API, keep its key and local profile outside Git. Prefer keyless credentials if practical (current helper uses service-account JSON only). Never send keys or report rows to AI. No actual reporting access is implied by the public G- ID.

## Owner review before any public activation
Confirm legal business identity, privacy contact (quality@bakerlooms.com), purposes, data categories, processor disclosures and links, withdrawal process, retention for enquiry/order/security data and provider analytics, rights/contact procedure and any applicable legal obligations. Existing public legal content is not assumed final. Expanded security monitoring is a separate purpose and remains OFF. Finalize actual legal pages through Keystatic, not this technical checklist. Do not make unsupported legal or privacy claims.

Proposed disclosure for owner/legal review (not a finalized policy): optional GA4 analytics measures public-page traffic, approximate geography/device categories, referral categories and engagement. Optional Clarity measures public-page interactions and masked session recordings. Both load only following explicit analytics permission, with ads permissions denied, and exclude sensitive routes; changing privacy choices stops custom analytics and requests provider consent withdrawal. Providers may process ordinary technical network/browser metadata; consult their privacy notices. Refusing analytics does not prevent enquiries or purchase. Explain necessary security/transactional processing separately. Provide actual approved retention periods and rights/contact instructions. Do not promise complete anonymization, cookie deletion, or instantaneous provider-side deletion on withdrawal.

## Acceptance checklist before enabling live providers
1. Run the automated browser-loader synthetic tests. These test control flow with stubbed DOM and provider queues, not real browser network behaviour or vendor compliance.
2. In a separate test build/property (never public live data without approval), use a clean browser profile and inspect DevTools Network and Application storage. Unset/deny: no Google or Clarity requests; accept: only approved provider loaders on approved public pages; verify no duplicate tags or sensitive custom parameters; check actual provider cookies and consent state. Test reload, new tab, withdrawal, back/forward cache and failed-storage behaviour. Check all form/cart/payment routes and query/referrer exclusion. Check a real QR tagged URL and a synthetic article read. Inspect actual provider requests and masked recordings for unexpected PII. Record pass/fail, not actual visitor data.
3. Verify GA4 Realtime and the Data API separately; reporting lag is expected. Validate custom dimensions after registration. Clarity is optional; if unverified, leave it disabled. Set approved retention and finish privacy disclosure before collection. No consent means no optional provider scripts. Test production configuration and current legal/privacy notices before activating any provider, and repeat after final custom domain migration.
4. If a provider behaves unexpectedly, disable its collection immediately, investigate and record evidence. A successful network response does not prove the provider recorded the correct event. A mock test is not a real network acceptance test.

References checked 2026-12-05: https://support.google.com/analytics/answer/9216061 ; https://support.google.com/analytics/answer/14240153 ; https://developers.google.com/analytics/devguides/reporting/data/v1/quickstart ; https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-consent-api-v2 ; https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-masking .
'''

def review_dns():
    # Resolve exact saved observation from preceding run, never publish record values.
    path=Path.home()/'bakerlooms-domain-readiness-results.txt'
    if not path.is_file():return ['Saved preflight report unavailable; fresh review required.']
    lines=path.read_text(encoding='utf-8-sig',errors='replace').splitlines()
    found=[x.split('Private DNS observation: ',1)[1].strip() for x in lines if x.startswith('Private DNS observation: ')]
    if len(found)!=1:return ['Saved observation path not uniquely identified; fresh review required.']
    p=Path(found[0]).resolve()
    if p.parent!=Path.home().resolve() or not re.fullmatch(r'bakerlooms-dns-observation-\d{8}T\d{6}Z\.json',p.name) or not p.is_file() or p.stat().st_size>1000000:return ['Saved observation unavailable or invalid; fresh review required.']
    data=json.loads(p.read_text(encoding='utf-8-sig'));d=load('dns','tools/bakerlooms-dns-preflight.py')
    rows=data.get('observations',[])
    if not isinstance(rows,list) or not rows or len(rows)>100:raise ValueError('Invalid saved DNS observations')
    result=[]
    for row in rows:
        name=d.safe_name(row['name']);typ=row['type'];assert typ in d.TYPES
        x,y=(row['results'][k] for k in ('google','cloudflare'))
        status=d.compare(x,y)
        if status!='AGREE':result.append(f'{name} {typ}: {status} (Google {x["state"]}, Cloudflare {y["state"]})')
    return result or ['All saved comparisons agree; full zone review still required.']

def reporting_status():
    m=load('reporting','tools/bakerlooms-analytics-reporting.py')
    try:
        profile=m.load_profile()
        if not profile:return 'Not configured (numeric property ID and read-only credential profile required).'
        client=m.open_client(profile[1])
        try:
            data,error=m.fetch_report(client,profile[0],m.payload(7,(),('sessions',),None))
            if error:return 'Read-only provider request unavailable: '+error
            return 'Read-only GA4 Data API returned a valid response; no report rows logged.'
        finally:client.close()
    except Exception as exc:return 'Read-only reporting unavailable ('+type(exc).__name__+'); check private configuration.'

def main():
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    a=load('foundation','tools/bakerlooms-analytics-foundation-update.py');a.REPORT=REPORT
    e=load('exporter','tools/bakerlooms-handoff.py')
    check=h.check;git=h.git
    check(git('rev-parse','HEAD',show=False).startswith(BASE),'Expected domain-readiness revision')
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export();e.validate_tree(git('rev-parse','HEAD',show=False))
    c=json.loads(h.text('src/content/analytics/config.json'));check(c.get('enabled') is False and c.get('clarityEnabled') is False,'Analytics collection OFF')
    check(json.loads(h.text('src/content/security/intelligence.json')).get('enabled') is False,'Expanded security OFF')
    old=load('engagement','tools/bakerlooms-analytics-engagement-update.py')
    check(h.text(BROWSER).rstrip()==old.BROWSER_TEXT.rstrip(),'Exact installed browser loader baseline')
    check(h.text(EVENTS).rstrip()==old.EVENTS_TEXT.rstrip(),'Exact installed event helper baseline')
    for p in (SELF,TEST,GUIDE):check(not (ROOT/p).exists(),'New path unused '+p)
    dns=review_dns();print('Saved DNS differences: '+json.dumps(dns));rep=reporting_status();print(rep)
    backup=ROOT/'.backups'/('analytics-privacy-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [BROWSER,EVENTS,*DOCS]:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    h.write(EVENTS,old.EVENTS_TEXT.rstrip()+'\n'+REFERRER);h.write(BROWSER,browser_source(old.BROWSER_TEXT));h.write(TEST,TEST_SOURCE);h.write(GUIDE,GUIDE_TEXT)
    h.run(['node','--test',TEST,'tools/test-analytics.mjs','tools/test-analytics-engagement.mjs','tools/test-security-intelligence.mjs'])
    h.run([sys.executable,'-X','utf8','tools/test-analytics-reporting.py']);h.run([sys.executable,'-X','utf8','tools/test-dns-preflight.py']);h.run([sys.executable,'-X','utf8','tools/test-handoff-export.py'])
    counts=a.audit(ROOT);a.regress()
    for rel in ('index.html','contact/index.html','bulk-order/index.html','cart/index.html','articles/index.html'):
        page=(ROOT/'dist/client'/rel).read_text(encoding='utf-8');check('id="bl-analytics"' not in page,'Disabled analytics UI absent: '+rel)
        check(not re.search(r'<script[^>]+src=[\"\']https://(?:www\.googletagmanager\.com|www\.clarity\.ms)/',page,re.I),'No direct provider tag: '+rel)
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'''## {stamp} - Analytics consent hardening and DNS observation review

- Owner reports domain readiness success faae5fb: 18/20 comparisons agree; no cutover. Local saved non-agree observations (names/types/states only): {json.dumps(dns)}. All unresolved observations and complete authoritative-zone comparison remain cutover gates. No nameserver, DNS or mail changes.
- Added referrer guard, current stored-consent checks, BFCache/focus/visibility revalidation, best-effort clearing of old allow when denial write fails. Added six synthetic loader tests; actual browser/provider network acceptance and privacy review are still required. Providers remain disabled. Blocking unsafe referrers can reduce measured visits; intentional data minimization. In storage failure, provider-denied requests and local stopping are not proof of provider-side deletion.
- New activation guide lists exact custom definitions, account controls, proposed privacy disclosure for review (not public policy), real browser verification and provider reporting requirements. Read-only reporting readiness: {rep} No credentials, property IDs or report rows logged. Expanded security remains OFF. npm audit: {json.dumps(counts)}. Local tests/build and disabled HTML checks passed; publication result follows. No payment, email, DNS, database or credential changes.''')
    h.append(DOCS[1],f'## {stamp} - Consent and DNS preventive review\n\nPotential stale permission on BFCache restore and automatic provider metadata from unsafe referrer were identified in source review, not observed production leaks (tracking OFF). Hardened guards and synthetic checks. Saved DNS comparison review: {json.dumps(dns)}. Do not infer authoritative truth from two recursive resolver responses; no cutover approved.')
    h.append(DOCS[2],'## Analytics loader acceptance and cached pages\n\nRecheck persisted consent on cross-tab changes and page restore, focus and visibility. If storage denies writes, attempt to clear prior permission; stop custom events and request provider denial, warn if persistence unavailable. Account for automatic vendor-collected metadata as well as custom parameters. Restrict unsafe referrers; privacy tradeoffs can reduce measured traffic. Verify real network traffic, provider settings, privacy disclosure and actual reporting separately from synthetic control-flow tests.')
    h.append(DOCS[3],'See docs/ANALYTICS_ACTIVATION.md for consent hardening, exact custom definitions and pre-activation acceptance gates. Collection remains OFF.')
    h.append(DOCS[4],f'## {stamp} - Saved DNS comparison review\n\n{json.dumps(dns)}. No authoritative verification or DNS change performed in this batch. Re-run fresh preflight and compare complete zones before delegation.')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    paths=[SELF,BROWSER,EVENTS,TEST,GUIDE,*DOCS]
    git('diff','--check');git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed paths staged');e.validate_tree(git('write-tree',show=False))
    a.run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Harden optional analytics consent and review saved DNS observations'],timeout=1200)
    h.sync();check(h.clean(),'Publication tree clean')
    m=load('fetchcheck','tools/bakerlooms-worker-fetch-recovery.py');m.REPORT=REPORT;m.log=a.log;v=m.mod('verify','tools/bakerlooms-verify.py');m.health(v);check(m.negative(v)==['TS-01','TS-03','TS-01','TS-03'],'Production CAPTCHA negative checks remain valid')
    app=git('rev-parse','HEAD',show=False);h.append(DOCS[0],f'### {datetime.now().isoformat(timespec="seconds")} - Publication outcome\n\nApplication revision {app}; guarded publisher, local/live HTTP and live CAPTCHA negative checks passed. Analytics and expanded security OFF. Reporting: {rep}. Domain cutover still blocked pending full review.')
    paths=[DOCS[0]];git('add','--',*paths);git('diff','--cached','--check');e.validate_tree(git('write-tree',show=False));h.commit(paths,'Record analytics consent and DNS review publication outcome')
    return git('rev-parse','--short','HEAD',show=False),int(counts['total'])

if __name__=='__main__':
    REPORT.write_text('Bakerlooms analytics consent and DNS review '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):rev,findings=main()
        if findings:
            print(f'PARTIAL — privacy update published; {findings} npm audit findings; analytics OFF; revision {rev}. Report: {REPORT}');sys.exit(2)
        print(f'SUCCESS — consent hardened; DNS review recorded; tracking OFF; GitHub/handoff synced. Revision {rev}.')
    except (Exception,KeyboardInterrupt) as exc:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(exc).__name__+': '+str(exc)[:400]+'\n')
        print('FAILED — update stopped. Report: '+str(REPORT));sys.exit(1)
