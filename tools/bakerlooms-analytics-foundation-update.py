"""Bakerlooms: guarded dependency remediation and disabled-by-default analytics foundation.
Detailed local report; only a final status line is printed. No payment, DNS, mail or secret changes.
"""
from pathlib import Path
from datetime import datetime
import contextlib, hashlib, importlib.util, json, re, shutil, subprocess, sys, tempfile
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-analytics-foundation-results.txt'
BASE='a2ae5c764f380de67daca102a4cac2e63c68d9cf'
SELF='tools/bakerlooms-analytics-foundation-update.py'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
CONFIG='src/content/analytics/config.json'
CORE='src/lib/analytics-core.mjs'
CLIENT='src/components/AnalyticsConsent.astro'
TEST='tools/test-analytics.mjs'
GUIDE='docs/ANALYTICS_SETUP.md'
LAYOUT='src/layouts/BaseLayout.astro'
FILES=[CONFIG,CORE,CLIENT,TEST,GUIDE,SELF]
VALIDATED=False
CONFIG_TEXT='''{
  "enabled": false,
  "ga4MeasurementId": ""
}
'''
CORE_TEXT=r'''// Pure helpers: no network, no browser identifiers, no raw query or referrer storage.
export const CONSENT_KEY = 'bakerlooms_analytics_consent_v1';
export function validMeasurementId(value) { return typeof value === 'string' && /^G-[A-Z0-9]{5,20}$/.test(value); }
export function readConsent(storage) { try { const v=storage.getItem(CONSENT_KEY); return v==='allow'||v==='deny'?v:'unset'; } catch { return 'unset'; } }
export function writeConsent(storage, value) { if(value!=='allow'&&value!=='deny')return false; try { storage.setItem(CONSENT_KEY,value);return true; }catch{return false;} }
export function pageKey(path) {
  if (typeof path!=='string') return null;
  const fixed=['/','/tea/','/about/','/contact/','/bulk-order/','/articles/','/cart/','/contact/sent/','/policies/','/policies/privacy/','/policies/refunds/','/policies/shipping/','/policies/terms/'];
  if(fixed.includes(path))return path;
  if(/^\/(tea|articles)\/[a-z0-9][a-z0-9-]{0,100}\/$/.test(path))return path;
  return null;
}
export function sourceCategory(referrer, ownHost, search='') {
  // Only explicitly approved source labels are forwarded; never arbitrary UTM strings.
  const q=new URLSearchParams(search); const medium=(q.get('utm_medium')||'').toLowerCase();
  if(medium==='qr')return 'qr';
  if(['social','social-media'].includes(medium))return 'social_campaign';
  if(!referrer)return 'direct_or_unknown';
  let host;try{host=new URL(referrer).hostname.toLowerCase();}catch{return 'other_referral';}
  const match=(d)=>host===d||host.endsWith('.'+d);
  if(host===ownHost||match('bakerlooms.com')||match('tea-website.bakerlooms.workers.dev'))return 'internal';
  if(/^((www|search)\.)?google\.(com|co\.in|co\.uk|de|fr|ca|com\.au)$/.test(host))return 'google';
  if(match('bing.com'))return 'bing'; if(match('yahoo.com'))return 'yahoo';
  if(match('chatgpt.com')||match('chat.openai.com'))return 'chatgpt';
  if(match('perplexity.ai')||match('claude.ai')||match('gemini.google.com')||match('copilot.microsoft.com'))return 'other_ai';
  if(['facebook.com','instagram.com','linkedin.com','youtube.com','x.com','twitter.com','t.co','reddit.com','pinterest.com'].some(match))return 'social_referral';
  return 'other_referral';
}
'''
CLIENT_TEXT=r'''---
import config from '../content/analytics/config.json';
import { validMeasurementId } from '../lib/analytics-core.mjs';
const active = config.enabled === true && validMeasurementId(config.ga4MeasurementId);
---
{active && <div id="bl-analytics" data-measurement={config.ga4MeasurementId}>
  <button id="bl-analytics-settings" type="button" class="fixed bottom-3 right-3 z-40 rounded border bg-white px-3 py-2 text-xs text-emerald-950 shadow">Privacy choices</button>
  <section id="bl-analytics-choice" hidden aria-labelledby="bl-analytics-title" class="fixed bottom-12 right-3 z-50 max-w-[calc(100%-1.5rem)] w-96 rounded-lg border bg-white p-4 text-sm text-emerald-950 shadow-xl">
    <h2 id="bl-analytics-title" class="font-semibold">Optional website analytics</h2>
    <p class="my-2">Allow optional analytics to help us understand which pages visitors use. Rejecting analytics does not affect shopping or enquiries. You can change your choice here at any time.</p>
    <p><a href="/policies/privacy/" class="underline">Privacy policy</a></p>
    <div class="mt-3 flex flex-wrap gap-2"><button type="button" id="bl-analytics-allow" class="rounded bg-emerald-950 px-3 py-2 text-white">Allow analytics</button><button type="button" id="bl-analytics-deny" class="rounded border px-3 py-2">Reject analytics</button></div>
  </section>
</div>}
<script>
import { validMeasurementId, readConsent, writeConsent, pageKey, sourceCategory } from '../lib/analytics-core.mjs';
const root=document.getElementById('bl-analytics');
if(root){
  const id=root.dataset.measurement||'';
  const panel=document.getElementById('bl-analytics-choice');
  let started=false;
  const safePage=pageKey(location.pathname);
  function start(){
    if(started||!validMeasurementId(id)||!safePage||location.search||location.hash)return;
    // Never load analytics on enquiry, cart or confirmation pages. No form or payment data.
    if(['/contact/','/bulk-order/','/cart/','/contact/sent/'].includes(safePage))return;
    started=true;
    const w=window as any;
    w.dataLayer=w.dataLayer||[];
    w.gtag=function(){w.dataLayer.push(arguments);};
    w.gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    w.gtag('consent','update',{analytics_storage:'granted'});
    w.gtag('js',new Date());
    const page=location.origin+safePage;
    w.gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:page,page_referrer:''});
    w.gtag('event','page_view',{page_location:page,page_referrer:'',bl_source:sourceCategory(document.referrer,location.hostname)});
    const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(id);script.referrerPolicy='no-referrer';document.head.append(script);
  }
  let choice='unset';try{choice=readConsent(localStorage);}catch{}
  if(panel)panel.hidden=choice!=='unset';
  if(choice==='allow')start();
  document.getElementById('bl-analytics-settings')?.addEventListener('click',()=>{if(panel)panel.hidden=!panel.hidden;});
  document.getElementById('bl-analytics-allow')?.addEventListener('click',()=>{try{writeConsent(localStorage,'allow');}catch{}if(panel)panel.hidden=true;start();});
  document.getElementById('bl-analytics-deny')?.addEventListener('click',()=>{let saved=false;try{saved=writeConsent(localStorage,'deny');}catch{}if(panel)panel.hidden=true;if(started){const w=window as any;w['ga-disable-'+id]=true;w.gtag?.('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});if(saved)location.reload();}});
}
</script>
'''
TEST_TEXT=r'''import test from 'node:test';
import assert from 'node:assert/strict';
import {validMeasurementId,readConsent,writeConsent,pageKey,sourceCategory} from '../src/lib/analytics-core.mjs';
test('consent defaults to unset, validates choices and handles unavailable storage',()=>{
 const m=new Map(), s={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)};
 assert.equal(readConsent(s),'unset');assert.equal(writeConsent(s,'maybe'),false);assert.equal(writeConsent(s,'allow'),true);assert.equal(readConsent(s),'allow');assert.equal(writeConsent(s,'deny'),true);assert.equal(readConsent(s),'deny');assert.equal(readConsent({getItem(){throw Error()}}),'unset');assert.equal(writeConsent({},'allow'),false);
});
test('only valid IDs and known route shapes accepted',()=>{
 assert.equal(validMeasurementId('G-ABC1234567'),true);assert.equal(validMeasurementId('https://evil.test'),false);assert.equal(pageKey('/articles/tea-history/'),'/articles/tea-history/');assert.equal(pageKey('/api/health'),null);assert.equal(pageKey('/?email=someone@example.com'),null);
});
test('referrers map to fixed categories, never raw URLs or arbitrary campaign values',()=>{
 assert.equal(sourceCategory('https://chatgpt.com/?token=secret','bakerlooms.com'),'chatgpt');assert.equal(sourceCategory('https://www.google.co.in/search?q=private','bakerlooms.com'),'google');assert.equal(sourceCategory('https://chatgpt.com.evil.test/','bakerlooms.com'),'other_referral');assert.equal(sourceCategory('','bakerlooms.com'),'direct_or_unknown');assert.equal(sourceCategory('','bakerlooms.com','?utm_medium=qr'),'qr');assert.equal(sourceCategory('','bakerlooms.com','?utm_medium=private-email'),'direct_or_unknown');
});
'''
GUIDE_TEXT='''# Analytics implementation register (disabled until verified configuration)

- Current foundation: default-off GA4 configuration; explicit allow/reject and reversible privacy controls; no analytics requests until enabled and allowed. Known public content pages only, no query/fragment pages, no contact, bulk, cart or confirmation pages. No identifiers, form data, raw referrer or arbitrary campaign text in custom events. No Clarity tag yet. No actual analytics collection or provider dashboard verified.
- Before enabling: create GA4 property and web stream; set timezone Asia/Kolkata and INR; turn off advertising signals and enhanced measurement (especially form interactions, outbound links, site search and automatic history pageviews); approve accurate privacy notice and retention; set `ga4MeasurementId` and `enabled` in src/content/analytics/config.json; build/test and verify real provider DebugView/Realtime and consent network behavior (fresh visitor, deny, allow, revoke). Do not use test/production PII. No API secret in browser or Git. The current loader excludes query-bearing pages; QR/campaign classification helper is tested but QR tracking is not yet active. Add a safe allowlisted campaign parser before supporting tagged landing pages. No inference that untagged direct traffic is QR, bookmark or typed URL.
- Next implementation: explicit bounded event names and section IDs, foreground-visible section duration, page engagement, device/source aggregate reports, article views and fixed-label CTA clicks, confirmed stored enquiry events (not generic success/anti-spam response), pseudonymous consented session metrics and reporting. Exclude PII and query strings, deduplicate events and account for missing consent/ad blockers. Verify actual events, time units, timezone and date boundaries. No fingerprinting. Do not claim exact individual identity or complete traffic coverage.
- Clarity: configure strict masking, block sensitive pages entirely, disable until consent, verify consent v2 and revocation, test recordings for PII leakage, link private dashboard only. GA4 Data API integration uses authorized read-only access separately; not public endpoint. Search Console and Bing Webmaster Tools after domain verification.
- References: https://developers.google.com/tag-platform/security/guides/consent ; https://developers.google.com/analytics/devguides/collection/ga4/views ; https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-consent-api-v2
'''

def log(s):
    with REPORT.open('a',encoding='utf-8') as f:f.write(str(s)+'\n')
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
    log('PASS: '+msg)
def run(args,cwd=ROOT,allowed=(0,),timeout=600,show=True):
    p=subprocess.run([str(a) for a in args],cwd=cwd,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if show:log(p.stdout);log(p.stderr)
    if p.returncode not in allowed:raise RuntimeError(str(args[0])+' exit '+str(p.returncode))
    return p.stdout.strip()
def git(*a,**kw):return run(['git',*a],**kw)
def npm(*a,**kw):return run(['cmd.exe','/d','/c','npm.cmd',*a],**kw)
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def ver(s):
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',str(s));return tuple(map(int,m.groups())) if m else None
def candidate_review(a,b,manifest_old,manifest_new):
    if manifest_old!=manifest_new:return False,'root manifest changed'
    if a.get('lockfileVersion')!=b.get('lockfileVersion'):return False,'lockfile format changed'
    old=a.get('packages',{});new=b.get('packages',{});
    if not old or not new or old.get('')!=new.get(''):return False,'root package changed'
    direct=set(manifest_old.get('dependencies',{}))|set(manifest_old.get('devDependencies',{}))
    for name in direct:
        key='node_modules/'+name
        if key not in old or key not in new:return False,'missing direct package '+name
        if old[key].get('version')!=new[key].get('version') and name!='wrangler':return False,'unapproved direct package upgrade '+name
    for path,item in new.items():
        if not path or old.get(path)==item:continue
        prev=old.get(path,{})
        if item.get('link') or not str(item.get('resolved','')).startswith('https://registry.npmjs.org/') or not item.get('integrity'):return False,'non-registry or unverified package '+path
        if item.get('hasInstallScript') and not prev.get('hasInstallScript'):return False,'new install script '+path
        if prev and prev.get('version')!=item.get('version'):
            x,y=ver(prev.get('version')),ver(item.get('version'))
            if not x or not y or x[0]!=y[0] or y<x:return False,'major, prerelease or downgrade '+path
    return True,'compatible candidate (same major at existing changed paths; new registry nodes reviewed by policy)'
def audit(cwd):
    data=json.loads(npm('audit','--omit=dev','--json','--registry=https://registry.npmjs.org/','--force=false',cwd=cwd,allowed=(0,1),show=False,timeout=180))
    counts=data.get('metadata',{}).get('vulnerabilities',{});check('total' in counts and isinstance(data.get('vulnerabilities'),dict),'npm audit data valid')
    log(json.dumps({'counts':counts,'advisories':data['vulnerabilities']},ensure_ascii=True));return counts

def regress():
    tests=['tools/test-commerce.mjs','tools/commerce-db-test.mjs','tools/commerce-webhook-test.mjs','tools/test-security.mjs','tools/test-captcha-repair.mjs']
    if (ROOT/TEST).exists():tests.append(TEST)
    run(['node','--test',*tests]);run([sys.executable,'-X','utf8','tools/test-owner-console.py']);npm('run','build');run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'])

def dependency():
    before=audit(ROOT);after=before;lock=ROOT/'package-lock.json';man=ROOT/'package.json';original=lock.read_bytes();origman=man.read_bytes()
    if not before['total']:return False,before,after,'Audit clean before changes.'
    with tempfile.TemporaryDirectory(prefix='bakerlooms-npm-review-') as t:
        temp=Path(t);shutil.copy2(lock,temp/lock.name);shutil.copy2(man,temp/man.name)
        npm('audit','fix','--package-lock-only','--ignore-scripts','--omit=dev','--force=false','--registry=https://registry.npmjs.org/','--json',cwd=temp,allowed=(0,1),timeout=300)
        candidate=(temp/lock.name).read_bytes();candidate_man=(temp/man.name).read_bytes();counts=audit(temp)
        a,b=json.loads(original),json.loads(candidate);ok,reason=candidate_review(a,b,json.loads(origman),json.loads(candidate_man));log(reason)
        for p in sorted(set(a['packages'])|set(b['packages'])):
            x=a['packages'].get(p);y=b['packages'].get(p)
            if x!=y:log('Dependency change: '+p+' '+str((x or {}).get('version'))+' -> '+str((y or {}).get('version')))
        if not ok or counts['total']>=before['total'] or any(counts.get(k,0)>before.get(k,0) for k in ('high','critical','moderate','low','info')):return False,before,after,'Candidate rejected: '+reason+'. Original dependencies retained.'
    try:
        lock.write_bytes(candidate);npm('ci','--no-audit','--no-fund','--force=false','--registry=https://registry.npmjs.org/',timeout=900)
        check(man.read_bytes()==origman and lock.read_bytes()==candidate,'Reviewed lockfile preserved');after=audit(ROOT);check(after['total']==counts['total'],'Installed audit matches candidate');regress()
        return True,before,after,'Compatible candidate installed; local build and regressions passed.'
    except Exception as e:
        log('Dependency candidate rejected during install/test: '+str(e));lock.write_bytes(original);check(man.read_bytes()==origman,'Root manifest unchanged');npm('ci','--no-audit','--no-fund','--force=false','--registry=https://registry.npmjs.org/',timeout=900);regress();return False,before,before,'Candidate failed local regression; original lock and dependencies restored.'

def main():
    global VALIDATED
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=log
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export()
    git('merge-base','--is-ancestor',BASE,'HEAD',show=False)
    previous=load('previous_console','tools/bakerlooms-business-console-update.py')
    check(h.text('tools/bakerlooms-owner.py').rstrip()==previous.SOURCE.rstrip(),'Installed advanced console matches reviewed source')
    check((ROOT/'tools/test-owner-console.py').is_file(),'Owner console test installed')
    for p in FILES:check(not (ROOT/p).exists(),'New path unused: '+p)
    layout=h.text(LAYOUT);check(layout.count('<Footer />')==1 and layout.count('import Footer from "../components/Footer.astro";')==1,'Exact layout anchors')
    check('AnalyticsConsent' not in layout,'Analytics component not already installed')
    backup=ROOT/'.backups'/('analytics-foundation-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [LAYOUT,'package.json','package-lock.json',*DOCS]:
        dst=backup/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dst)
    log('Private backup: '+str(backup))
    VALIDATED=True
    changed,before,after,reason=dependency();log(reason)
    for p,s in [(CONFIG,CONFIG_TEXT),(CORE,CORE_TEXT),(CLIENT,CLIENT_TEXT),(TEST,TEST_TEXT),(GUIDE,GUIDE_TEXT)]:h.write(p,s)
    h.write(LAYOUT,layout.replace('import Footer from "../components/Footer.astro";','import Footer from "../components/Footer.astro";\nimport AnalyticsConsent from "../components/AnalyticsConsent.astro";').replace('<Footer />','<Footer />\n    <AnalyticsConsent />'))
    # Verify disabled build, not merely configuration. No real analytics collection.
    regress();html=(ROOT/'dist/client/index.html').read_text(encoding='utf-8');check('id="bl-analytics"' not in html,'Disabled analytics renders no consent UI');check(not re.search(r'<script[^>]+src=[\"\']https://www\.googletagmanager\.com/',html,re.I),'No direct analytics tag in disabled HTML')
    stamp=datetime.now().isoformat(timespec='seconds')
    entry=f'''## {stamp} - Dependency and analytics foundation batch

- Owner reports the updated console opened. New workflow: concise terminal result only; detailed private file for failures, no routine upload; continue cumulative GitHub/local records and verified handoff.
- Dependency audit before {json.dumps(before)}; after {json.dumps(after)}. {reason} No forced major upgrades. Candidate review in isolated lockfile directory, same-major existing paths, registry integrity, no new install-script flags; actual installed tests required. Full advisory and graph details in local report. Any remaining advisories remain pending, not silently marked resolved.
- Added default-disabled GA4 configuration, consent UI and pure event-source/route helpers, with synthetic tests and provider setup register in docs/ANALYTICS_SETUP.md. No actual tracking active. Clarity, QR campaign tracking, duration/section/event measurement, confirmed conversions, provider APIs and Business Console analytics remain pending.
- Existing UTC database/IST administration, Turnstile, Cashfree deferred, Namecheap/DNS and email unchanged. Regression build and tests passed before publication attempt; live result recorded separately.
'''
    h.append(DOCS[0],entry);h.append(DOCS[1],f'## {stamp} - Dependency review\n\n{reason} Before {json.dumps(before)}; after {json.dumps(after)}. Keep unresolved findings explicit.');h.append(DOCS[2],'## Dependency repair and analytics launch gates\n\nGenerate lockfile repair candidates outside the working tree; inspect dependency graph, registry integrity and runtime compatibility before installation. Preserve rollback lockfile and run real framework build, Worker checks and security regressions. Use default-off analytics, explicit consent, bounded event labels, no PII, provider configuration and real network verification before activation. Detailed diagnostic reports stay private; print concise terminal result and upload only for failures.')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    paths=[*FILES,LAYOUT,*DOCS]+(['package-lock.json'] if changed else [])
    git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed files staged')
    run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Dependency review and default-disabled analytics foundation'],timeout=1200)
    h.sync();check(h.clean(),'Publication tree clean')
    # Confirm secret-backed rejection still works, without submitting any genuine messages.
    m=load('fetchcheck','tools/bakerlooms-worker-fetch-recovery.py');m.REPORT=REPORT;m.log=log
    v=m.mod('verify','tools/bakerlooms-verify.py');m.health(v);refs=m.negative(v);check(refs==['TS-01','TS-03','TS-01','TS-03'],'Production CAPTCHA negative checks remain valid')
    app=git('rev-parse','HEAD',show=False);h.append(DOCS[0],f'### {datetime.now().isoformat(timespec="seconds")} - Publication outcome\n\n- Application revision {app}; guarded publisher and production CAPTCHA negative checks passed. No new genuine submissions. Analytics disabled; provider setup pending. Audit remaining: {after["total"]}.')
    h.commit([DOCS[0]],'Record dependency and analytics foundation publication outcome')
    return int(after['total']),git('rev-parse','--short','HEAD',show=False)

if __name__=='__main__':
    REPORT.write_text('Bakerlooms dependency and analytics foundation '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        # Imported helpers and subprocess output are captured; only status lines visible.
        with REPORT.open('a',encoding='utf-8') as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
            remaining,rev=main()
        if remaining:
            print(f'PARTIAL — update published; {remaining} dependency findings remain. Revision {rev}. Report: {REPORT}');sys.exit(2)
        print(f'SUCCESS — dependencies audit clean, analytics foundation installed (disabled), GitHub/handoff synced. Revision {rev}.');sys.exit(0)
    except (Exception,KeyboardInterrupt) as e:
        log('STOP: '+type(e).__name__+': '+str(e)[:500])
        if VALIDATED:
            try:
                p=ROOT/DOCS[0]; old=p.read_text(encoding='utf-8-sig');p.write_text(old.rstrip()+'\n\n### '+datetime.now().isoformat(timespec='seconds')+' - Interrupted dependency/analytics batch\n\n- Verification gate interrupted the batch ('+type(e).__name__+'). Detailed report: bakerlooms-analytics-foundation-results.txt. Source/deployment state must be reconciled before further publication. This local incident entry is not yet synchronized; do not push incomplete changes.\n',encoding='utf-8',newline='\n')
            except Exception:log('Unable to append local incident entry; report retained.')
        print('FAILED — stopped at a verification gate. Report: '+str(REPORT));sys.exit(1)
