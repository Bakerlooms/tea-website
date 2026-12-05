"""Install read-only DNS preflight and free email cutover instructions. No DNS, deployment, database or secret writes."""
from pathlib import Path
from datetime import datetime, timezone
import contextlib, importlib.util, json, shutil, sys
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-domain-readiness-results.txt'
SELF='tools/bakerlooms-domain-readiness-update.py'
TOOL='tools/bakerlooms-dns-preflight.py'
TEST='tools/test-dns-preflight.py'
GUIDE='docs/DOMAIN_EMAIL_CUTOVER.md'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
SOURCE=r'''"""Read-only public DNS observations; NOT a complete authoritative zone export or migration approval."""
import argparse, json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
DOMAIN='bakerlooms.com'
ENDPOINTS={'google':'https://dns.google/resolve','cloudflare':'https://cloudflare-dns.com/dns-query'}
TYPES={'A':1,'NS':2,'CNAME':5,'SOA':6,'MX':15,'TXT':16,'AAAA':28,'SRV':33,'DS':43,'CAA':257}
BASE=[(DOMAIN,t) for t in ('NS','SOA','DS','MX','TXT','A','AAAA','CAA')]+[('www.'+DOMAIN,t) for t in ('A','AAAA','CNAME')]+[('_dmarc.'+DOMAIN,'TXT'),('send.'+DOMAIN,'TXT'),('_dmarc.send.'+DOMAIN,'TXT'),('cf-bounce.send.'+DOMAIN,'MX'),('cf-bounce.send.'+DOMAIN,'TXT'),('cf-bounce._domainkey.send.'+DOMAIN,'TXT')]

def safe_name(s):
    s=s.strip().lower().rstrip('.')
    if len(s)>253 or not re.fullmatch(r'[a-z0-9_-]+(?:\.[a-z0-9_-]+)+',s) or not (s==DOMAIN or s.endswith('.'+DOMAIN)):
        raise ValueError('Only Bakerlooms DNS record names are permitted')
    return s

def from_snapshot(path):
    # Discover candidate DNS names only. This is not a parser for arbitrary zone file syntax.
    if not path.is_file():return []
    names=set()
    for name in re.findall(r'(?i)(?:[a-z0-9_-]+\.)+bakerlooms\.com\b',path.read_text(encoding='utf-8-sig',errors='replace')):
        if '._domainkey.' in name.lower():names.add(safe_name(name))
    return sorted(names)

def parse_response(data,name,typ):
    if not isinstance(data,dict) or type(data.get('Status')) is not int or data.get('TC') is True:raise ValueError('Unexpected or truncated DNS response')
    status=data['Status']
    if status not in (0,3):return {'state':'ERROR','status':status,'records':[]}
    answer=data.get('Answer',[])
    if not isinstance(answer,list):raise ValueError('Invalid answer list')
    records=[]
    for r in answer:
        if not isinstance(r,dict):raise ValueError('Invalid answer')
        if str(r.get('name','')).lower().rstrip('.')!=name or r.get('type')!=TYPES[typ]:continue
        d=r.get('data')
        if not isinstance(d,str) or len(d)>8192:raise ValueError('Invalid DNS record')
        if typ in ('NS','CNAME','MX'):
            d=d.strip().lower().rstrip('.')
        # TXT chunks may be split by resolvers. Preserve exact representation for review.
        records.append(d)
    return {'state':'NXDOMAIN' if status==3 else ('PRESENT' if records else 'NODATA'),'status':status,'records':sorted(set(records))}

def lookup(provider,name,typ):
    name=safe_name(name)
    if provider not in ENDPOINTS or typ not in TYPES:raise ValueError('Unknown resolver or type')
    p=subprocess.run(['curl.exe','--disable','--silent','--show-error','--fail','--proto','=https','--connect-timeout','5','--max-time','10','--get','--header','accept: application/dns-json','--data-urlencode','name='+name,'--data-urlencode','type='+typ,ENDPOINTS[provider]],capture_output=True,timeout=15)
    if p.returncode:raise RuntimeError('DNS HTTPS request failed')
    if len(p.stdout)>262144:raise ValueError('DNS response too large')
    return parse_response(json.loads(p.stdout),name,typ)

def compare(a,b):
    if any(x['state']=='ERROR' for x in (a,b)):return 'UNVERIFIED'
    return 'AGREE' if a==b else 'REVIEW'

def collect(extra=(),query=lookup):
    rows=[]
    names=list(dict.fromkeys(BASE+[(safe_name(n),'TXT') for n in extra]))
    for name,typ in names:
        results={}
        for provider in ENDPOINTS:
            try:results[provider]=query(provider,name,typ)
            except Exception:results[provider]={'state':'ERROR','status':None,'records':[]}
        rows.append({'name':name,'type':typ,'comparison':compare(*results.values()),'results':results})
    return rows

def summarize(rows):
    mx=next(r for r in rows if r['name']==DOMAIN and r['type']=='MX')
    ds=next(r for r in rows if r['name']==DOMAIN and r['type']=='DS')
    spf=next(r for r in rows if r['name']==DOMAIN and r['type']=='TXT')
    def agreed(r):return r['comparison']=='AGREE'
    def values(r):return r['results']['google']['records']
    mail='REVIEW'
    if agreed(mx) and values(mx) and all(re.fullmatch(r'\d+\s+(?:[a-z0-9-]+\.)*zoho\.(?:in|com|eu|com\.au|jp|ca)',v) for v in values(mx)):mail='ZOHO MX observed'
    dnssec='REVIEW'
    if agreed(ds):dnssec='DS observed' if values(ds) else ('No DS observed' if ds['results']['google']['state']=='NODATA' else 'REVIEW')
    spf_count=sum(1 for v in values(spf) if v.strip('"').lower().startswith('v=spf1')) if agreed(spf) else None
    return {'query_pairs':len(rows),'agree':sum(r['comparison']=='AGREE' for r in rows),'review':sum(r['comparison']=='REVIEW' for r in rows),'unverified':sum(r['comparison']=='UNVERIFIED' for r in rows),'mx':mail,'dnssec':dnssec,'apex_spf_record_count':spf_count,'migration_approved':False,'limitations':'Recursive DNS observations only; manual complete zone inventory, DKIM selector confirmation, target zone record comparison and inbox tests required.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dkim',action='append',default=[],help='Exact DKIM record FQDN from Zoho admin');a=p.parse_args()
    if len(a.dkim)>20:raise ValueError('Too many selector names')
    extra=from_snapshot(Path('backups/dns-before-cloudflare-2026-12-01.txt'))+a.dkim
    rows=collect(extra); summary=summarize(rows)
    # Reports are outside repository, never customer data and never a zone import file.
    out=Path.home()/('bakerlooms-dns-observation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    out.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'summary':summary,'observations':rows},indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False));print('Local DNS observation: '+str(out));return summary
if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAILED — DNS observation: '+type(exc).__name__,file=sys.stderr);sys.exit(1)
'''
TEST_SOURCE=r'''import importlib.util, unittest, tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('dns',Path(__file__).with_name('bakerlooms-dns-preflight.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Preflight(unittest.TestCase):
 def test_records(self):
  x={'Status':0,'Answer':[{'name':'BAKERLOOMS.COM.','type':15,'data':'10 MX.ZOHO.IN.'},{'name':'other.example.','type':15,'data':'10 bad.example.'}]}
  self.assertEqual(m.parse_response(x,m.DOMAIN,'MX')['records'],['10 mx.zoho.in'])
  self.assertEqual(m.parse_response({'Status':0},m.DOMAIN,'MX')['state'],'NODATA');self.assertEqual(m.parse_response({'Status':3},m.DOMAIN,'MX')['state'],'NXDOMAIN');self.assertEqual(m.parse_response({'Status':2},m.DOMAIN,'MX')['state'],'ERROR')
  self.assertRaises(ValueError,m.parse_response,{'Status':0,'TC':True},m.DOMAIN,'MX')
 def test_names(self):
  self.assertEqual(m.safe_name('Zoho._domainkey.Bakerlooms.com.'),'zoho._domainkey.bakerlooms.com')
  for n in ('evil.example','bakerlooms.com.evil.example','https://bakerlooms.com','a b.bakerlooms.com'):self.assertRaises(ValueError,m.safe_name,n)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'snap';p.write_text('zoho._domainkey.bakerlooms.com. TXT example');self.assertEqual(m.from_snapshot(p),['zoho._domainkey.bakerlooms.com'])
 def test_comparison(self):
  def q(provider,name,typ):
   if typ=='MX' and name==m.DOMAIN:return {'state':'PRESENT','status':0,'records':['10 mx.zoho.in']}
   if typ=='TXT' and name==m.DOMAIN:return {'state':'PRESENT','status':0,'records':['"v=spf1 include:zoho.in ~all"']}
   return {'state':'NODATA','status':0,'records':[]}
  rows=m.collect(query=q);s=m.summarize(rows);self.assertEqual(s['mx'],'ZOHO MX observed');self.assertEqual(s['dnssec'],'No DS observed');self.assertEqual(s['apex_spf_record_count'],1);self.assertFalse(s['migration_approved'])
 def test_failure(self):
  def q(provider,name,typ):
   if provider=='google':raise RuntimeError('fixture')
   return {'state':'PRESENT','status':0,'records':['dummy']}
  s=m.summarize(m.collect(query=q));self.assertEqual(s['unverified'],s['query_pairs']);self.assertEqual(s['mx'],'REVIEW');self.assertFalse(s['migration_approved'])
if __name__=='__main__':unittest.main(verbosity=2)
'''
GUIDE_TEXT='''# Domain and email cutover — no migration has been authorized by this update

## Fixed decisions
- Registration stays at Namecheap; Cloudflare authoritative DNS and Worker custom domain are planned near launch. Preserve Zoho Forever Free at quality@bakerlooms.com. Do not use Zoho mailbox SMTP for automated transactional mail. No paid email service. Cashfree remains final-phase only.
- Outbound website notifications: proposed notifications@send.bakerlooms.com via Cloudflare Email Sending on Workers Free, only to verified quality@bakerlooms.com. The owner previously confirmed destination verification; recheck dashboard at activation. Do not enable Cloudflare inbound Email Routing at the apex; preserve Zoho incoming email. Free sending does not cover arbitrary customer recipients. Owner replies manually using Zoho.
- A successful Worker send is provider acceptance, not proof of inbox arrival; existing `emailed` flag must be interpreted as accepted by provider, not delivered. Verify Activity log and mailbox separately. Do not bulk resend past enquiries; individually review pending messages and duplicate risk.

## Read-only preflight
Run `python -X utf8 tools/bakerlooms-dns-preflight.py` from the repository. Optional `--dkim <exact-selector>._domainkey.bakerlooms.com` can be repeated after reading the selector in Zoho Mail Admin. The tool compares public Google and Cloudflare recursive DNS answers for known names; saves an observation outside Git. It does not discover every DNS record, prove authoritative configuration, check proxy status, or authorize cutover. NODATA, NXDOMAIN and errors differ. Resolver agreement is not proof of correctness; TXT chunk formatting can differ. Never import the JSON observation into DNS. Use the actual full zone inventory from current provider, not just this tool or an old snapshot.

## Cutover checklist (later, in this order)
1. Confirm website launch readiness and access to Namecheap, Cloudflare and Zoho Mail Admin. Export/screenshot the complete current zone from Namecheap, including exact MX priorities, TXT verification, single SPF policy, every active DKIM selector, DMARC, CAA, SRV, redirects, subdomains, any existing website records and DNSSEC state. Keep private backup outside Git. Check actual send/receive with external mailbox before changes.
2. Add/inspect Cloudflare zone on Free. Compare every current record to target DNS dashboard, especially all Zoho verification records and DKIM. Mail/verification records must remain DNS-only where applicable. Never substitute guessed generic Zoho MX values. Confirm both assigned Cloudflare nameservers. Check apex/WWW conflict and intended canonical hostname. Do not remove unrelated records blindly. Re-run public observations and compare with current dashboard; confirm exact target records manually even if pending delegation cannot resolve.
3. If DNSSEC is active, disable old DS at registrar following provider instructions; verify old DS removed from parent before switching. Do not change nameservers while stale DS is published. Keep old zone intact. Change only nameservers in Namecheap to the two assigned by Cloudflare, not registrar transfer. Verify activation and delegation from multiple resolvers; allow existing TTLs to expire. Check every mail record again and send/receive external tests. Rollback requires restoring old delegation and compatible DNSSEC, not a random record edit. Re-enable DNSSEC only once Cloudflare is authoritative and publish its exact DS at Namecheap; verify validation.
4. Attach bakerlooms.com to the existing Worker using Custom Domains; configure canonical www redirect with HTTPS and path/query preservation. Do not guess IP addresses. Update Astro site/canonical URL, sitemap/robots, Turnstile host allowlist, analytics stream, provider settings and link origins together. Confirm Workers preview remains usable as needed, HTTP redirects, certificate, assets, API same-origin and genuine form submissions. Keep checkout off until Cashfree final acceptance.
5. In Cloudflare Compute > Email Service > Email Sending, onboard the dedicated send.bakerlooms.com subdomain only. Verify generated bounce MX, SPF, DKIM and DMARC against actual dashboard; leave apex Zoho MX/SPF/DKIM untouched. Confirm Free plan and verified owner destination. Do not activate inbound routing. Sender proposed notifications@send.bakerlooms.com. Restrict `send_email` binding named `BAKERLOOMS_MAIL` to `destination_address: quality@bakerlooms.com`; configure `EMAIL_PROVIDER=cloudflare`, `CONTACT_FROM=notifications@send.bakerlooms.com` only after sender and recipient verified. Inspect generated dist/server/wrangler.json to ensure adapter preserved binding/vars before deploy. Current adapter already uses documented structured send with replyTo. Review result/error handling and timestamp formatting before activation. No secret is required for native binding. No API token in source.
6. Send one labelled genuine synthetic enquiry per form. Verify exact D1 message record, provider acceptance and Cloudflare Activity log, actual Zoho inbox/spam receipt, reply-to, body completeness and IST timestamp. Do not infer inbox receipt from API success. Record results without customer data. Existing unsent records remain; no automatic resend until safe idempotent retry controls and manual approval. If email fails, retain enquiry and diagnose without losing the stored row. Roll back notification binding/selection independently from DNS.

References (checked 2026-12-05): https://developers.cloudflare.com/dns/zone-setups/full-setup/setup/ ; https://www.namecheap.com/support/knowledgebase/article.aspx/767/10/how-to-change-dns-for-a-domain/ ; https://developers.cloudflare.com/email-service/configuration/subdomains/ ; https://developers.cloudflare.com/email-service/configuration/send-bindings/ ; https://developers.cloudflare.com/email-service/api/send-emails/workers-api/ ; https://developers.cloudflare.com/email-service/observability/logs/ ; https://developers.cloudflare.com/changelog/post/2026-11-24-email-sending-workers-free/ . Verify current documentation again at actual cutover.
'''

def load(n,p):
    s=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda msg:print(msg,flush=True)
    check=h.check;git=h.git
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export()
    h.run(['git','merge-base','--is-ancestor','9ea9edd','HEAD'])
    check((ROOT/'tools/bakerlooms-publishing-operations-update.py').is_file(),'Publishing operations installed')
    check((ROOT/'docs/SECURITY_INTELLIGENCE.md').is_file(),'Security intelligence installed')
    for p in (SELF,TOOL,TEST,GUIDE):check(not (ROOT/p).exists(),'New path unused '+p)
    check(json.loads(h.text('src/content/analytics/config.json')).get('enabled') is False,'Analytics remains disabled')
    check(json.loads(h.text('src/content/security/intelligence.json')).get('enabled') is False,'Expanded security remains disabled')
    e=load('exporter','tools/bakerlooms-handoff.py');e.validate_tree(git('rev-parse','HEAD',show=False))
    backup=ROOT/'.backups'/('domain-readiness-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in DOCS:
        target=backup/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,target)
    for p,s in [(TOOL,SOURCE),(TEST,TEST_SOURCE),(GUIDE,GUIDE_TEXT)]:h.write(p,s)
    h.run([sys.executable,'-X','utf8',TEST]);h.run([sys.executable,'-X','utf8','tools/test-handoff-export.py'])
    d=load('dns',TOOL);old=d.from_snapshot(ROOT/'backups/dns-before-cloudflare-2026-12-01.txt')
    rows=d.collect(old);summary=d.summarize(rows)
    observation=Path.home()/('bakerlooms-dns-observation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    observation.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'summary':summary,'observations':rows},indent=2),encoding='utf-8')
    print('Private DNS observation: '+str(observation));print(json.dumps(summary))
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'## {stamp} - Domain and free owner email readiness\n\n- Owner reported successful publishing/operations batch. Installed reusable read-only DNS preflight with two recursive resolvers, optional exact DKIM selectors, explicit error/NODATA/NXDOMAIN states, private timestamped observation and no credentials. Synthetic DNS tests and handoff privacy tests passed. Actual observation summary: {json.dumps(summary)}. This is not a full zone export or approval for cutover.\n- New docs/DOMAIN_EMAIL_CUTOVER.md specifies Namecheap delegation, old DNSSEC/DS sequencing, Zoho exact record and inbox preservation, custom domain/canonical/HTTPS checks, restricted Cloudflare Free outbound sending subdomain, provider acceptance versus inbox proof, and rollback. No DNS, Worker deployment, remote DB writes, email binding, analytics, expanded logging or secret changes. Email activation remains pending; all stored messages remain untouched. Cashfree deferred. Failure-only reporting retained.')
    h.append(DOCS[1],f'## {stamp} - DNS and email preventive controls\n\nNo new outage observed in this batch. Recursive DNS observations cannot enumerate the zone, identify unknown DKIM selectors, establish proxy status, or prove cutover readiness. Preserve full current DNS inventory and compare exact target records; do not confuse provider acceptance with inbox delivery. Old DS at registrar can break delegation. Keep Zoho inbound and dedicated Cloudflare sending subdomain separate. No paid mail or arbitrary customer sends on free plan.')
    h.append(DOCS[2],'## DNS delegation and transactional email gates\n\nBefore a registrar nameserver change, inventory the complete active zone, check mail provider MX priorities, one SPF record, all DKIM selectors, DMARC, verification and non-mail records; compare target zone and DNS-only proxy state. Recursive queries are sampled evidence, not an authoritative export. Resolve DNSSEC delegation in correct order; test independent inbox send/receive before and after, verify HTTPS/canonical paths and preserve rollback. Use a separate sending subdomain when preserving another provider inbound. Restrict outbound recipient, distinguish accepted/queued from delivered and confirm actual inbox; persist enquiries before notifying, never lose records on notification failure. Recheck live plan limits and provider docs at deployment.')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    paths=[SELF,TOOL,TEST,GUIDE,*DOCS]
    git('diff','--check');git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed paths staged');e.validate_tree(git('write-tree',show=False))
    h.commit(paths,'Install read-only domain preflight and free email cutover runbook')
    return git('rev-parse','--short','HEAD',show=False),summary

if __name__=='__main__':
    REPORT.write_text('Bakerlooms domain readiness '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):rev,s=main()
        print(f'SUCCESS — domain preflight installed; {s["agree"]}/{s["query_pairs"]} DNS comparisons agree; DNS/email unchanged; GitHub/handoff synced. Revision {rev}.')
        if s['review'] or s['unverified'] or s['mx']!='ZOHO MX observed':print('DNS observations need review before cutover; no migration attempted. Details: '+str(REPORT))
    except (Exception,KeyboardInterrupt) as exc:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(exc).__name__+': '+str(exc)[:400]+'\n')
        print('FAILED — domain readiness update stopped. Report: '+str(REPORT));sys.exit(1)
