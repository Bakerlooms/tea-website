"""Install local security intelligence view and default-off security event preparation."""
from pathlib import Path
from datetime import datetime
import importlib.util, json, shutil, sys, contextlib, sqlite3
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-security-intelligence-results.txt'
SELF='tools/bakerlooms-security-intelligence-update.py'
OWNER='tools/bakerlooms-owner.py'
REPORTER='tools/bakerlooms-analytics-reporting.py'
CORE='src/lib/server/security-intelligence.mjs'
TEST='tools/test-security-intelligence.mjs'
SCHEMA='database/security/005_security_events.proposed.sql'
CONFIG='src/content/security/intelligence.json'
GUIDE='docs/SECURITY_INTELLIGENCE.md'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md','docs/ANALYTICS_SETUP.md']
MODULE=r'''// Dormant preparation only: no middleware, scheduled task or live collection is installed.
// Call only after privacy/retention review and production metadata acceptance.
const routes=new Set(['/api/contact','/api/bulk-order','/api/shop/quote','/api/shop/checkout']);
const statuses=new Set([401,403,413,429]);
const clean=(v,max)=>typeof v==='string'?v.replace(/[\u0000-\u001f\u007f]/g,'').trim().slice(0,max):'';
export function classify(path,status,method){
  if(method!=='POST'||typeof path!=='string'||!statuses.has(status))return null;
  const route=path.replace(/\/$/,'');
  if(!routes.has(route))return null;
  return {route,kind:({401:'unauthorized',403:'rejected',413:'oversized',429:'rate_limited'})[status]};
}
export function metadata(request){
  const cf=request.cf||{};
  return {city:clean(cf.city,80),region:clean(cf.region,80),country:/^[A-Z]{2}$/.test(cf.country||'')?cf.country:'',asn:Number.isSafeInteger(cf.asn)&&cf.asn>0&&cf.asn<=4294967295?cf.asn:null,network:clean(cf.asOrganization,120),ray:clean(request.headers.get('cf-ray'),80)};
}
export async function eventRecord(request,status,config,salt,now=Date.now()){
  if(config?.enabled!==true)return null;
  const ttl=config.retentionDays;
  if(!Number.isInteger(ttl)||ttl<1||ttl>365||typeof salt!=='string'||salt.length<32)throw new Error('Security configuration incomplete');
  const category=classify(new URL(request.url).pathname,status,request.method);
  if(!category)return null;
  // Only use the edge header, never a browser-provided forwarding chain.
  // Actual production header provenance and IPv6 handling must be validated before activation.
  const ip=request.headers.get('cf-connecting-ip')||'';
  if(!ip||ip.length>45||!/^[0-9a-fA-F:.]+$/.test(ip))return null;
  const encoder=new TextEncoder();
  const key=await crypto.subtle.importKey('raw',encoder.encode(salt),{name:'HMAC',hash:'SHA-256'},false,['sign']);
  const signature=await crypto.subtle.sign('HMAC',key,encoder.encode(ip));
  const networkKey=Array.from(new Uint8Array(signature),b=>b.toString(16).padStart(2,'0')).join('');
  return {...category,status,...metadata(request),networkKey,ip:config.retainRawIp===true?ip:null,createdAt:new Date(now).toISOString(),expiresAt:new Date(now+ttl*86400000).toISOString()};
}
'''
SQL='''-- Proposed migration only. NOT in active migrations directory. Do not apply before retention approval.
CREATE TABLE IF NOT EXISTS security_events (
 event_id TEXT PRIMARY KEY,
 created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
 route TEXT NOT NULL, kind TEXT NOT NULL,
 http_status INTEGER NOT NULL CHECK(http_status IN (401,403,413,429)),
 network_key TEXT NOT NULL, raw_ip TEXT,
 city TEXT, region TEXT, country TEXT, asn INTEGER, network TEXT, ray TEXT
);
CREATE INDEX IF NOT EXISTS security_events_expiry ON security_events(expires_at);
CREATE INDEX IF NOT EXISTS security_events_network ON security_events(network_key,created_at);
'''
TESTS=r'''import test from 'node:test';
import assert from 'node:assert/strict';
import {classify,metadata,eventRecord} from '../src/lib/server/security-intelligence.mjs';
const fixture=()=>({url:'https://example.invalid/api/contact?private=not-logged',method:'POST',headers:new Headers({'cf-connecting-ip':'192.0.2.42','x-forwarded-for':'203.0.113.42','cf-ray':'test-ray'}),cf:{city:'Test City',region:'Test State',country:'IN',asn:64500,asOrganization:'Test Network'}});
const cfg={enabled:true,retentionDays:30,retainRawIp:false},salt='synthetic-test-key-never-production-1234';
test('only selected rejected POSTs; normal traffic and private diagnostics excluded',()=>{assert.equal(classify('/api/contact',200,'POST'),null);assert.equal(classify('/api/health',403,'POST'),null);assert.equal(classify('/api/contact',403,'GET'),null);assert.deepEqual(classify('/api/bulk-order/',429,'POST'),{route:'/api/bulk-order',kind:'rate_limited'});});
test('default off and invalid configuration fail closed',async()=>{assert.equal(await eventRecord(fixture(),403,{enabled:false},''),null);await assert.rejects(()=>eventRecord(fixture(),403,{enabled:true},salt));});
test('minimal network records, HMAC, expiry, no query or forwarding header',async()=>{const r=await eventRecord(fixture(),403,cfg,salt,0);assert.equal(r.ip,null);assert.match(r.networkKey,/^[a-f0-9]{64}$/);assert.equal(r.expiresAt,'1970-01-31T00:00:00.000Z');assert.equal(r.city,'Test City');assert.equal(r.asn,64500);assert.equal(r.route,'/api/contact');assert.ok(!JSON.stringify(r).includes('private'));assert.ok(!JSON.stringify(r).includes('203.0.113.42'));assert.equal((await eventRecord(fixture(),403,{...cfg,retainRawIp:true},salt)).ip,'192.0.2.42');assert.notEqual((await eventRecord(fixture(),403,cfg,salt+'2')).networkKey,r.networkKey);});
test('missing edge IP does not use client-provided forwarding chain',async()=>{const r=fixture();r.headers.delete('cf-connecting-ip');assert.equal(await eventRecord(r,403,cfg,salt),null);assert.equal(metadata({headers:new Headers()}).asn,null);});
'''
PAGE='''def security_page():
    # Existing contact hashes are evidence of submitted enquiries, not visitor/session tracking.
    rows=query("SELECT substr(ip_hash,1,16) AS network_reference, COUNT(*) AS enquiries, SUM(CASE WHEN turnstile='passed' THEN 1 ELSE 0 END) AS captcha_passed, MAX(created_at) AS last_seen_at FROM contact_messages WHERE ip_hash IS NOT NULL AND ip_hash<>'' GROUP BY ip_hash ORDER BY COUNT(*) DESC, MAX(created_at) DESC LIMIT 100")
    body='<p>Expanded network collection: OFF. Existing pseudonymous enquiry network references only; these are not full IP addresses or a list of all visitors. Shared IPs do not identify individuals. Showing up to 100 groups.</p>'+table(rows)
    body+='<h3>Security event monitoring — setup pending</h3><p>Prepared fields: rejected API route, HTTP status, approximate city, region, country, ASN, network operator and Cloudflare Ray ID. Full IP retention is a separate restricted option. No new security event collection is active.</p><p><a href="https://dash.cloudflare.com/">Cloudflare dashboard</a> · See docs/SECURITY_INTELLIGENCE.md for activation prerequisites.</p>'
    return body

'''
DOC='''# Security and visitor intelligence

## Current status
Local Business Console shows up to 100 grouped pseudonymous existing enquiry network references with counts and IST timestamps. These are not unique people, complete traffic records, or a finding of malicious activity. Existing records cannot be reversed into full IP addresses. Native GA4 aggregate reports add OS, screen resolution and approximate geography, subject to provider authorization and collection being enabled; both provider collection flags remain OFF. No new IP data is collected by this batch.

## Proposed security collection (not activated)
Cloudflare edge CF-Connecting-IP, request.cf.city, region, country, asn, asOrganization and CF-Ray may support investigation. City can be absent or inaccurate; ASN owner may be a VPN, hosting provider, carrier, or shared network rather than actual ISP. No precise location, device fingerprint, personal identity, raw query string, request body, credentials, cookies, or cross-site tracking. Do not send security identifiers to GA4 or Clarity. Log selected rejected POSTs (401/403/413/429) only; ordinary visits are not raw-IP logs. 403 can also be an ordinary validation or expired CAPTCHA failure, not proof of malice. Module and proposed schema are not wired to middleware or active migrations. No live D1 writes or public deployment.

## Required before activation
1. Review applicable privacy disclosure, purpose, legal requirements and retention period (including Indian DPDP and applicable security-log obligations); do not assume a universal retention duration. Set approved retentionDays and whether narrowly scoped raw IP is necessary. Inform visitors of security processing; keep marketing consent separate. Obtain explicit approval before enabling. Do not collect location through browser GPS.
2. Test the actual deployed Worker request metadata and trusted header provenance, including IPv6, subrequests and static asset routing. Astro middleware may not receive request.cf; use a verified Worker boundary if necessary. Do not claim static/cache traffic is covered without testing. Separate security HMAC key from existing contact key; rotate under a defined policy. Do not store secrets in Git or reports.
3. Install an additive migration only after private backup; implement bounded writes, deduplication/rate limiting, quota protection, fail-safe logging and an independent scheduled expiry purge (including backups). Validate purge and legal holds; filter expired records from UI. Implement owner-only access, no public export, no logs of raw addresses. The prepared event function has no persistence or purge job. Do not activate until these are implemented and tested.
4. Test invalid/expired CAPTCHA, actual 429/413, normal forms, no false attribution, storage and expiry, dashboard, and no network identifiers sent to providers. Monitor Cloudflare security events/WAF once custom domain is connected; plan availability varies. Do not auto-block based on country, ASN or shared IP alone. Use behavioural thresholds, review and temporary rules.
5. Analytics activation still requires GA4/Clarity IDs, approved privacy settings, Clarity strict masking and consent, network tests for accept/decline/withdrawal and sensitive page exclusion, plus read-only reporting profile. No provider account data claimed.

References: https://developers.cloudflare.com/workers/runtime-apis/request/ ; https://developers.cloudflare.com/fundamentals/reference/http-headers/ ; https://support.google.com/analytics/answer/6004245 ; https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa
'''
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    a=load('foundation','tools/bakerlooms-analytics-foundation-update.py');a.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=a.log
    check=a.check;git=a.git;run=a.run
    check(git('rev-parse','--short=7','HEAD',show=False)=='9e63c25','Expected reporting revision')
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export()
    check(not json.loads(h.text('src/content/analytics/config.json'))['enabled'],'Analytics collection remains disabled')
    r=load('reporting_update','tools/bakerlooms-analytics-reporting-update.py')
    check(h.text(REPORTER).rstrip()==r.MODULE.rstrip(),'Exact reporting helper baseline')
    for p in (CORE,TEST,SCHEMA,CONFIG,GUIDE,SELF):check(not (ROOT/p).exists(),'Unused path '+p)
    owner=h.text(OWNER); report=h.text(REPORTER)
    def patch(s,old,new):
        check(s.count(old)==1,'Unique reviewed source anchor');return s.replace(old,new,1)
    owner=patch(owner,'def shell(title,body):',PAGE+'def shell(title,body):')
    owner=patch(owner,"**VIEWS,'analytics':'Analytics reports'","**VIEWS,'analytics':'Analytics reports','security':'Security intelligence'")
    owner=patch(owner,"elif path=='analytics':self.send(shell('Analytics reports',analytics_page()))","elif path=='security':self.send(shell('Security intelligence',security_page()))\n            elif path=='analytics':self.send(shell('Analytics reports',analytics_page()))")
    report=patch(report," ('Browsers',('browser',),('sessions',),None),"," ('Browsers',('browser',),('sessions',),None),\n ('Operating systems',('operatingSystem',),('sessions',),None),\n ('Screen resolution',('screenResolution',),('sessions',),None),\n ('Approximate geography',('country','region','city'),('sessions',),None),")
    paths=[OWNER,REPORTER,CORE,TEST,SCHEMA,CONFIG,GUIDE,SELF,*DOCS]
    backup=ROOT/'.backups'/('security-intelligence-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [OWNER,REPORTER,*DOCS]:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    for p,s in [(OWNER,owner),(REPORTER,report),(CORE,MODULE),(TEST,TESTS),(SCHEMA,SQL),(CONFIG,json.dumps({'enabled':False,'retainRawIp':False,'retentionDays':None},indent=2)),(GUIDE,DOC)]:h.write(p,s)
    run(['node','--test',TEST,'tools/test-analytics.mjs','tools/test-analytics-engagement.mjs'])
    run([sys.executable,'-X','utf8','tools/test-owner-console.py']);run([sys.executable,'-X','utf8','tools/test-analytics-reporting.py'])
    with sqlite3.connect(':memory:') as db:
        db.executescript(SQL);check(db.execute("SELECT count(*) FROM security_events").fetchone()[0]==0,'Proposed schema creates empty isolated table')
    o=load('owner',OWNER)
    # Read-only aggregate query; no records, hashes, addresses or customer details in report.
    rows=o.query("SELECT count(*) AS total, COALESCE(SUM(CASE WHEN ip_hash IS NOT NULL AND ip_hash<>'' THEN 1 ELSE 0 END),0) AS hashed FROM contact_messages")
    check(len(rows)==1 and isinstance(rows[0]['hashed'],int),'Existing enquiry hash aggregate readable')
    o.query=lambda sql:[{'network_reference':'test<fixture>','enquiries':2,'captcha_passed':2,'last_seen_at':'2026-12-05 12:00:00'}]
    page=o.security_page();check('test&lt;fixture&gt;' in page and '05 Dec 2026, 05:30:00 PM IST' in page,'Security view escapes records and shows IST')
    check('Security intelligence' in o.shell('test',page),'Private navigation includes new section')
    audit=a.audit(ROOT)
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'## {stamp} - Security intelligence preparation\n\n- Owner requested IP-derived town/state/country, ISP/ASN and malicious-activity investigation. Existing enquiry hash grouping shown in private console, aggregate OS/screen/geography reports added. Proposed default-off security event schema and helper tested using synthetic data; not wired or deployed. No expanded data collection, remote database migration, tracking activation or public redeployment. Raw IP only proposed for selected security events, subject to retention/disclosure review; no identifiers forwarded to analytics. See {GUIDE}. Owner success-only reporting retained. Current npm audit {json.dumps(audit)}. Local tests and read-only aggregate query passed; production event metadata, bounded writer, retention purge, and privacy review pending.')
    h.append(DOCS[1],f'## {stamp} - Network attribution and security evidence\n\nIP addresses, cities and ASNs are not reliable identities or proof of malicious intent. Existing hashes are not reversible. Request metadata may be absent in framework/static paths; validate at the real edge. Separate security collection from marketing and do not activate without retention and quota controls. No live event capture verified.')
    h.append(DOCS[2],'## Security telemetry design\n\nSeparate bounded security evidence from consented aggregate analytics. Use trusted edge metadata, fixed route/status categories, pseudonymous HMAC correlation, no request bodies/query strings/credentials, narrow raw IP access only if necessary, legal retention review, independent purge and quota controls. Never infer identity or maliciousness solely from IP geography or ASN. Preserve UTC storage/IST presentation. Test real runtime metadata and routing coverage; do not imply historical reconstruction or complete visitor coverage.')
    h.append(DOCS[3],'## Additional reporting dimensions\n\nThe private GA4 report helper now requests aggregate operatingSystem, screenResolution and country/region/city reports. Collection remains OFF; authorization and provider acceptance pending. Security network identifiers are separate and must not enter GA4 or Clarity.')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    h.commit(paths,'Prepare restricted security intelligence and extend private analytics reports')
    return audit['total'],git('rev-parse','--short','HEAD',show=False)

if __name__=='__main__':
    REPORT.write_text('Bakerlooms security intelligence '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):remaining,rev=main()
        if remaining:print(f'PARTIAL — security preparation installed; {remaining} dependency findings. Revision {rev}. Report: {REPORT}');sys.exit(2)
        print(f'SUCCESS — private security view installed; expanded collection OFF; GitHub/handoff synced. Revision {rev}.')
    except (Exception,KeyboardInterrupt) as exc:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(exc).__name__+': '+str(exc)[:400]+'\n')
        print('FAILED — security intelligence update stopped. Report: '+str(REPORT));sys.exit(1)
