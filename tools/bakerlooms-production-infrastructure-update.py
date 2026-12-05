"""Bakerlooms active-zone cutover. Attach apex in dashboard first; never edit DNS/MX here.
Optional owner-only mail after sender onboarding; no automatic resend or customer mail.
Default keeps workers.dev until genuine domain acceptance. Run from project root.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse, contextlib, hashlib, importlib.util, json, re, subprocess, sys, time
from urllib.parse import urlsplit
from html.parser import HTMLParser
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-production-infrastructure-closeout-results.txt'
SELF='tools/bakerlooms-production-infrastructure-update.py'
ORIGINAL_SHA='f63fc9bf319d788cb37568dc3fe5f900ab7b8e90270c61934eb8c7de579e2e16'
GUARD='tools/bakerlooms-production-config.py'
TEST='tools/test-production-config.py'
GUIDE='docs/PRODUCTION_INFRASTRUCTURE.md'
OLD='https://tea-website.bakerlooms.workers.dev'
LIVE='https://bakerlooms.com'
APEX='bakerlooms.com'
SENDER='notifications@send.bakerlooms.com'
RECIPIENT='quality@bakerlooms.com'
ROUTE={'pattern':APEX,'custom_domain':True}
MAIL={'name':'BAKERLOOMS_MAIL','destination_address':RECIPIENT}
GUARD_SOURCE=r'''"""Guard actual generated Worker routing and optional restricted mail binding before deployment."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parent.parent
APEX='bakerlooms.com'
MAIL={'name':'BAKERLOOMS_MAIL','destination_address':'quality@bakerlooms.com'}
def require(ok, label):
    if not ok:raise ValueError(label)
def validate(root, generated):
    require(root.get('name')==generated.get('name')=='tea-website','Worker name changed')
    require(root.get('routes')==[{'pattern':APEX,'custom_domain':True}],'Unexpected root routes')
    routes=generated.get('routes')
    require(isinstance(routes,list) and len(routes)==1 and routes[0].get('pattern')==APEX and routes[0].get('custom_domain') is True,'Generated apex route missing or unexpected routes')
    for key in ('workers_dev','preview_urls'):
        require(type(root.get(key)) is bool and generated.get(key) is root[key],'Generated '+key+' differs from reviewed root')
    require(not root.get('main') and not root.get('assets'),'Root config must leave entry and assets to adapter')
    require(generated.get('main') in ('entry.mjs','./entry.mjs'),'Generated Worker entry unexpected')
    require(isinstance(generated.get('assets'),dict) and generated['assets'].get('directory') in ('../client','../client/','..\\\\client'),'Generated client asset directory unexpected')
    db=root.get('d1_databases',[]); built=generated.get('d1_databases',[])
    require(any(x.get('binding')=='DB' and x.get('database_id') and any(y.get('binding')=='DB' and y.get('database_id')==x['database_id'] for y in built) for x in db),'Production DB binding changed or missing')
    rv=root.get('vars',{});gv=generated.get('vars',{})
    if rv.get('EMAIL_PROVIDER')=='cloudflare':
        require(rv.get('CONTACT_FROM')=='notifications@send.bakerlooms.com','Unexpected sender')
        require(gv.get('EMAIL_PROVIDER')=='cloudflare' and gv.get('CONTACT_FROM')==rv['CONTACT_FROM'],'Generated mail settings missing')
        require(root.get('send_email')==[MAIL] and generated.get('send_email')==[MAIL],'Restricted mail binding missing or changed')
    else:
        require(not root.get('send_email') and not generated.get('send_email'),'Unexpected mail binding')
        require(gv.get('EMAIL_PROVIDER') in (None,'none',''),'Unexpected generated mail provider')
    return True
if __name__=='__main__':
    try:
        validate(json.loads((ROOT/'wrangler.jsonc').read_text(encoding='utf-8-sig')),json.loads((ROOT/'dist/server/wrangler.json').read_text(encoding='utf-8-sig')))
        print('Production config verified: exact apex route, alternate URL settings, DB and restricted mail configuration.')
    except Exception as e:print('PRODUCTION CONFIG STOP: '+str(e)[:200],file=sys.stderr);sys.exit(1)
'''
TEST_SOURCE=r'''import copy, importlib.util, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('guard',Path(__file__).parent/'bakerlooms-production-config.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
class Test(unittest.TestCase):
    def config(self):return {'name':'tea-website','routes':[{'pattern':'bakerlooms.com','custom_domain':True}],'workers_dev':True,'preview_urls':False,'d1_databases':[{'binding':'DB','database_id':'fixture-id'}]}
    def built(self,a):return dict(copy.deepcopy(a),main='entry.mjs',assets={'directory':'../client'})
    def test_valid(self):
        a=self.config();self.assertTrue(g.validate(a,self.built(a)))
    def test_route_and_alternate(self):
        for field,val in [('routes',[]),('workers_dev',False),('preview_urls',True)]:
            a=self.config();b=self.built(a);b[field]=val
            with self.assertRaises(ValueError):g.validate(a,b)
    def test_database(self):
        a=self.config();b=self.built(a);b['d1_databases'][0]['database_id']='other'
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_mail(self):
        a=self.config();a['vars']={'EMAIL_PROVIDER':'cloudflare','CONTACT_FROM':'notifications@send.bakerlooms.com'};a['send_email']=[dict(g.MAIL)];b=self.built(a);self.assertTrue(g.validate(a,b));b['send_email'][0].pop('destination_address')
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_assets(self):
        a=self.config();b=self.built(a);b['assets']['directory']='../'
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_unexpected_binding(self):
        a=self.config();b=self.built(a);b['send_email']=[{'name':'unrestricted'}]
        with self.assertRaises(ValueError):g.validate(a,b)
if __name__=='__main__':unittest.main()
'''
GUIDE_SOURCE='''# Production infrastructure — active Cloudflare zone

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
'''

def load(name,p):
    spec=importlib.util.spec_from_file_location(name,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def text(p):return (ROOT/p).read_text(encoding='utf-8-sig')
def config(p):return json.loads(text(p))
def dump(x):return json.dumps(x,indent=2,ensure_ascii=False)+'\n'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
    print('PASS: '+msg)
def replace_one(s,old,new):
    if s.count(old)==1 and new not in s:return s.replace(old,new,1)
    if s.count(new)==1 and old not in s:return s
    raise RuntimeError('Unexpected source anchor; inspect locally')

def route_config(d,lockdown=False):
    if not isinstance(d,dict):raise ValueError('Root Wrangler configuration must be an object')
    d=json.loads(json.dumps(d))
    # Report shape only, not bindings, IDs, arbitrary routes or variable values.
    print('Root configuration shape: '+json.dumps({
        'expected_worker':d.get('name')=='tea-website',
        'main_present':bool(d.get('main')),
        'assets_present':d.get('assets') is not None,
        'known_legacy_assets':d.get('assets')=={'directory':'./dist'},
        'route_count':len(d['routes']) if isinstance(d.get('routes'),list) else None,
        'exact_apex_route':d.get('routes')==[ROUTE],
        'environment_overrides_present':bool(d.get('env')),
        'single_route_present':bool(d.get('route'))
    },sort_keys=True))
    if d.get('name')!='tea-website':raise ValueError('Unexpected Worker name')
    if d.get('main'):raise ValueError('Unexpected root main entry; adapter ownership not established')
    if d.get('env') or d.get('route'):raise ValueError('Unexpected named environment or singular route; manual review')
    if d.get('assets')=={'directory':'./dist'}:
        # Exact legacy configuration documented in the pre-hardening project snapshot.
        # Astro/Vite owns generated assets. Never remove an explicit asset binding,
        # routing rule, or any other settings from an unfamiliar assets object.
        del d['assets']
        print('PASS: Removed only reviewed legacy root assets directory; adapter generates assets')
    elif d.get('assets') is not None:
        raise ValueError('Unexpected root assets configuration; manual review')
    if d.get('routes') not in (None,[],[ROUTE]):
        raise ValueError('Unexpected existing routes; manual review')
    if any(k in d and type(d[k]) is not bool for k in ('workers_dev','preview_urls')):
        raise ValueError('Unexpected alternate URL setting type')
    db=d.get('d1_databases')
    if not isinstance(db,list) or len([x for x in db if isinstance(x,dict) and x.get('binding')=='DB' and x.get('database_name')=='bakerlooms-db' and x.get('database_id')])!=1:
        raise ValueError('Expected unique Bakerlooms DB binding missing')
    d['routes']=[dict(ROUTE)]
    d['workers_dev']=False if lockdown or d.get('workers_dev') is False else True
    d['preview_urls']=False
    return d

def route_self_test():
    import copy
    base={'name':'tea-website','compatibility_date':'2026-11-01','compatibility_flags':['nodejs_compat'],
          'd1_databases':[{'binding':'DB','database_name':'bakerlooms-db','database_id':'fixture-id'}],
          'vars':{'EMAIL_PROVIDER':'none'},'observability':{'enabled':True}}
    legacy=dict(base,assets={'directory':'./dist'})
    expected=dict(base,routes=[ROUTE],workers_dev=True,preview_urls=False)
    need(route_config(legacy)==expected,'Legacy assets fixture normalizes, all unrelated settings preserved')
    need(route_config(base)==expected,'Adapter-owned fixture accepted')
    need(route_config(expected)==expected,'Route update idempotent')
    locked=route_config(expected,True)
    need(locked['workers_dev'] is False and route_config(locked)==locked,'Lockdown cannot be reopened')
    for field,val in [('assets',{'directory':'./dist','binding':'ASSETS'}),('assets',{'directory':'./other'}),('main','other.js'),('routes',[{'pattern':'other.example','custom_domain':True}]),('route','other.example/*'),('env',{'prod':{}}),('name','other'),('d1_databases',[]),('workers_dev','false')]:
        candidate=copy.deepcopy(base);candidate[field]=val
        try:route_config(candidate)
        except ValueError:print('PASS: Route fixture rejects unexpected '+field)
        else:raise AssertionError('Route fixture unexpectedly accepted '+field)

def mail_config(d):
    d=json.loads(json.dumps(d));vs=d.setdefault('vars',{})
    if not isinstance(vs,dict) or vs.get('EMAIL_PROVIDER') not in (None,'none','','cloudflare') or vs.get('CONTACT_FROM') not in (None,'',SENDER) or d.get('send_email') not in (None,[],[MAIL]):raise ValueError('Unexpected existing mail configuration; no overwrite')
    d['send_email']=[dict(MAIL)];vs.update(EMAIL_PROVIDER='cloudflare',CONTACT_FROM=SENDER);return d

class Canonical(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=='link' and 'canonical' in (a.get('rel') or '').lower().split():self.links.append(a.get('href'))

def check_canonical(html,path):
    p=Canonical();p.feed(html)
    need(len(p.links)==1 and urlsplit(p.links[0]).scheme=='https' and urlsplit(p.links[0]).netloc==APEX and urlsplit(p.links[0]).path.rstrip('/')==path.rstrip('/'),'Canonical '+path)

def curl(url):
    # Never follow redirects, never send secrets; TLS verification stays on.
    r=subprocess.run(['curl.exe','--disable','--silent','--show-error','--connect-timeout','10','--max-time','25','--proto','=http,https','--write-out','\n%{http_code}\n%{redirect_url}',url],capture_output=True,timeout=30)
    if r.returncode:raise RuntimeError('Public HTTPS/HTTP request failed: '+urlsplit(url).netloc)
    body,code,redirect=r.stdout.rsplit(b'\n',2)
    return int(code),body.decode('utf-8',errors='replace'),redirect.decode('utf-8',errors='replace')

def health():
    code,body,_=curl(LIVE+'/api/health')
    need(code==200 and json.loads(body)=={'ok':True,'runtime':'worker'},'Apex HTTPS public Worker health; no protected diagnostic fields')

def redirect_checks():
    path='/about/?bl_verify=domain'
    for url in ('https://www.bakerlooms.com'+path,'http://bakerlooms.com'+path):
        code,_,location=curl(url)
        need(code in (301,302,307,308) and location==LIVE+path,'HTTPS canonical redirect preserves path and query: '+urlsplit(url).netloc+' '+urlsplit(url).scheme)

def live_metadata():
    for path in ('/','/about/','/contact/','/tea/bakerlooms-ctc-250g/'):
        code,body,_=curl(LIVE+path);need(code==200,'Apex public route '+path);check_canonical(body,path)
    for path in ('/robots.txt','/sitemap-index.xml'):
        code,body,_=curl(LIVE+path);need(code==200 and LIVE in body and OLD not in body,'Apex '+path)

def txt_value(value):
    # DNS TXT records may contain several quoted character strings. Concatenate
    # within one RR, never concatenate separate RRs. Do not guess escape syntax.
    value=value.strip()
    if not value.startswith('"'):return value
    if not re.fullmatch(r'"[^"\\]*"(?:\s+"[^"\\]*")*',value):raise ValueError('Unsupported quoted TXT representation')
    return ''.join(re.findall(r'"([^"\\]*)"',value))

def dns_assessment(observations):
    errors=[]; names={}; keys={}
    expected=['10 mx.zoho.in','20 mx2.zoho.in','50 mx3.zoho.in']
    for provider in ('google','cloudflare'):
        rows=observations.get(provider,{})
        for typ in ('NS','MX','SPF','DKIM'):
            row=rows.get(typ,{})
            if row.get('state')!='PRESENT' or row.get('status')!=0 or not isinstance(row.get('records'),list) or not all(isinstance(x,str) for x in row['records']):
                errors.append(provider+' '+typ+' unavailable or invalid')
                continue
            values=row['records']
            try:
                if typ=='NS':
                    names[provider]=sorted(set(x.lower().rstrip('.') for x in values))
                    if len(names[provider])!=2 or not all(re.fullmatch(r'[a-z0-9-]+\.ns\.cloudflare\.com',n) for n in names[provider]):errors.append(provider+' unexpected nameserver set')
                elif typ=='MX':
                    if sorted(values)!=expected:errors.append(provider+' unexpected Zoho MX records')
                elif typ=='SPF':
                    spf=[x for x in map(txt_value,values) if x.lower().startswith('v=spf1')]
                    if spf!=['v=spf1 include:zoho.in ~all']:errors.append(provider+' unexpected Zoho SPF')
                else:
                    if len(values)!=1:errors.append(provider+' unexpected DKIM record count')
                    else:
                        key=txt_value(values[0]);keys[provider]=key
                        if not re.search(r'(?:^|;)\s*p\s*=\s*[A-Za-z0-9+/=]+\s*(?:;|$)',key):errors.append(provider+' missing DKIM public key')
            except (TypeError,ValueError):errors.append(provider+' '+typ+' unsupported representation')
    if len(names)!=2 or names.get('google')!=names.get('cloudflare'):errors.append('Resolver nameserver sets do not agree')
    if len(keys)!=2 or keys.get('google')!=keys.get('cloudflare'):errors.append('Resolver DKIM values do not agree')
    return errors

def dns_observations(lookup):
    out={}
    for provider in ('google','cloudflare'):
        rows={};out[provider]=rows
        for label,name,typ in (('NS',APEX,'NS'),('MX',APEX,'MX'),('SPF',APEX,'TXT'),('DKIM','zmail._domainkey.'+APEX,'TXT')):
            try:row=lookup(provider,name,typ)
            except Exception as exc:
                row={'state':'ERROR','status':None,'records':[]};print('DNS lookup error: '+provider+' '+label+' '+type(exc).__name__)
            rows[label]=row
            # Nameserver and MX names are public. Never print TXT verification tokens.
            info={'state':row.get('state'),'status':row.get('status'),'count':len(row.get('records',[]))}
            if label in ('NS','MX'):info['records']=row.get('records',[])
            elif label=='SPF':
                try:info['spf_count']=sum(txt_value(v).lower().startswith('v=spf1') for v in row.get('records',[]))
                except ValueError:info['spf_count']='unparsed'
            else:
                try:info['value_sha256']=[hashlib.sha256(txt_value(v).encode()).hexdigest() for v in row.get('records',[])]
                except ValueError:info['value_sha256']='unparsed'
            print('DNS '+provider+' '+label+': '+json.dumps(info,ensure_ascii=True))
    return out

def mail_dns():
    dns=load('dns','tools/bakerlooms-dns-preflight.py')
    for attempt in range(1,4):
        print('DNS recursive verification attempt '+str(attempt)+'/3')
        errors=dns_assessment(dns_observations(dns.lookup))
        if not errors:
            print('PASS: Both recursive resolvers agree on Cloudflare nameservers and expected Zoho MX/SPF/DKIM.')
            print('Recursive observations do not establish parent delegation, dashboard key equivalence or mail delivery; owner inbox tests remain required.')
            return
        print('DNS REVIEW: '+'; '.join(errors))
        if attempt<3:time.sleep(10)
    raise RuntimeError('Recursive DNS agreement or Zoho checks still failed; see DNS observations. No deployment permitted.')

def dns_self_test():
    import copy
    def row(*values):return {'state':'PRESENT','status':0,'records':list(values)}
    a={'NS':row('first.ns.cloudflare.com','second.ns.cloudflare.com'),'MX':row('10 mx.zoho.in','20 mx2.zoho.in','50 mx3.zoho.in'),'SPF':row('"v=spf1 include:zoho.in ~all"','unrelated-verification'),'DKIM':row('"v=DKIM1; k=rsa; p=AAAA" "BBBB"')}
    good={'google':a,'cloudflare':copy.deepcopy(a)}
    good['cloudflare']['DKIM']=row('v=DKIM1; k=rsa; p=AAAABBBB')
    good['cloudflare']['NS']['records'].reverse()
    need(not dns_assessment(good),'DNS fixtures: both resolvers agree, TXT chunks equivalent')
    for label,typ,value in (
        ('stale delegation','NS',row('dns1.registrar-servers.com','dns2.registrar-servers.com')),
        ('different Cloudflare pair','NS',row('third.ns.cloudflare.com','fourth.ns.cloudflare.com')),
        ('missing response','NS',{'state':'ERROR','status':2,'records':[]}),
        ('wrong MX priority','MX',row('10 mx.zoho.in','20 mx2.zoho.in','30 mx3.zoho.in')),
        ('duplicate SPF','SPF',row('v=spf1 include:zoho.in ~all','v=spf1 -all')),
        ('unexpected SPF','SPF',row('v=spf1 +all')),
        ('different DKIM','DKIM',row('v=DKIM1; p=CCCC')),
        ('revoked DKIM','DKIM',row('v=DKIM1; p=')),
        ('malformed TXT','DKIM',row('"v=DKIM1; p=AAAA')),
        ('NXDOMAIN with records','NS',{'state':'NXDOMAIN','status':3,'records':a['NS']['records']}),
    ):
        x=copy.deepcopy(good);x['cloudflare'][typ]=value
        need(bool(dns_assessment(x)),'DNS fixtures reject '+label)
    # The old verifier stopped before checking the remaining records. Ensure all
    # eight requests are attempted even after a lookup failure.
    calls=[]
    def fake(provider,name,typ):
        calls.append((provider,name,typ))
        if len(calls)==1:raise RuntimeError('synthetic')
        label='DKIM' if name.startswith('zmail.') else ('SPF' if typ=='TXT' else typ)
        return good[provider][label]
    result=dns_observations(fake)
    need(len(calls)==8 and bool(dns_assessment(result)),'DNS fixtures collect all observations after first failure')

def source_changes(v,args):
    d=route_config(config('wrangler.jsonc'),args.lockdown)
    changes={'wrangler.jsonc':dump(d),'astro.config.mjs':replace_one(text('astro.config.mjs'),"site: '"+OLD+"'","site: '"+LIVE+"'"),'public/robots.txt':replace_one(text('public/robots.txt'),OLD+'/sitemap-index.xml',LIVE+'/sitemap-index.xml'),'tools/bakerlooms-verify.py':replace_one(text('tools/bakerlooms-verify.py'),"LIVE = '"+OLD+"'","LIVE = '"+LIVE+"'")}
    p='Publish-Bakerlooms.ps1';s=text(p);post="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','post')";guard="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-production-config.py')";deploy="Run-Checked 'npx.cmd' @('--no-install','wrangler','deploy')"
    if s.count(post)!=1 or s.count(deploy)!=1:raise RuntimeError('Unexpected publisher anchors')
    if guard not in s:s=s.replace(post,post+'\n'+guard,1)
    need(s.count(guard)==1 and s.index(post)<s.index(guard)<s.index(deploy),'Permanent generated-config gate before deployment')
    changes[p]=s.replace(OLD,LIVE)
    for k,val in ((GUARD,GUARD_SOURCE),(TEST,TEST_SOURCE)):
        if (ROOT/k).exists() and text(k)!=val:raise RuntimeError('Unexpected existing helper '+k)
        compile(val,k,'exec');changes[k]=val
    return changes

def main(args):
    installed=text(SELF); running=Path(__file__).read_text(encoding='utf-8-sig')
    need(installed==running or hashlib.sha256(installed.encode()).hexdigest()==ORIGINAL_SHA,'Exact installed production updater or reviewed original')
    dns_self_test();route_self_test()
    v=load('security','tools/bakerlooms-application-security-update.py');c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py');b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    v.check(v.clean() and v.git('branch','--show-current')=='main','Clean main branch');v.git('merge-base','--is-ancestor','92803e5','HEAD');h.sync();h.verify_export();e.validate_tree(v.git('rev-parse','HEAD'))
    switches=['src/content/analytics/config.json','src/content/security/intelligence.json','src/content/shipping/index.json','src/content/cinematic/config.json','src/content/settings/index.json']+[str(p.relative_to(ROOT)) for p in (ROOT/'src/content/products').glob('*.json')]
    original={p:(ROOT/p).read_bytes() for p in switches if (ROOT/p).is_file()}
    results={}
    def module(name,fn,deps=()):
        need(v.clean(),'Clean shared boundary')
        missing=[d for d in deps if results.get(d,('FAIL',''))[0]!='PASS']
        if missing:results[name]=('SKIP',', '.join(missing));print('SKIP: '+name+'; '+', '.join(missing));return
        print('\n===== '+name+' =====')
        try:results[name]=('PASS',str(fn() or 'verified'))
        except Exception as ex:results[name]=('FAIL',type(ex).__name__+': '+str(ex)[:220]);print('MODULE FAILED: '+name+' | '+results[name][1])
        need(v.clean(),'Clean module exit')
    def guarded_build():
        v.run([sys.executable,'-X','utf8',TEST]);v.run([sys.executable,'-X','utf8','tools/bakerlooms-security-gate.py','pre']);v.npm('run','build');v.run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240);v.run([sys.executable,'-X','utf8','tools/bakerlooms-preview-cleanup.py']);v.run([sys.executable,'-X','utf8','tools/bakerlooms-security-gate.py','post']);v.run([sys.executable,'-X','utf8',GUARD]);check_canonical(text('dist/client/index.html'),'/')
    module('Recursive DNS agreement and Zoho observations',mail_dns)
    module('Existing custom-domain HTTPS',health)
    module('WWW and HTTP redirects',redirect_checks,('Existing custom-domain HTTPS',))
    # Backup read/export is independent, never uploaded. No DB schema changes here.
    module('Private backup and isolated restore',lambda:v.run([sys.executable,'-X','utf8','tools/bakerlooms-backup-check.py','create'],timeout=480))
    def install():
        if args.lockdown:need(args.domain_accepted and results.get('WWW and HTTP redirects',('FAIL',))[0]=='PASS','Explicit completed domain/real browser acceptance and redirects required for lockdown')
        return c.transact('canonical production domain and persistent routing guard',source_changes(v,args),guarded_build,e)
    module('Canonical URLs and persistent Worker route',install,('Recursive DNS agreement and Zoho observations','Existing custom-domain HTTPS'))
    if args.owner_email_ready:
        def mail():
            need('env.BAKERLOOMS_MAIL.send' in text('src/lib/server/email.ts') and "to:'quality@bakerlooms.com'" in text('src/lib/server/email.ts'),'Existing restricted owner notification adapter')
            return c.transact('restricted free owner notification configuration',{'wrangler.jsonc':dump(mail_config(config('wrangler.jsonc')))},guarded_build,e)
        module('Restricted owner email binding',mail,('Canonical URLs and persistent Worker route',))
    module('Full application regressions',b.all_regressions)
    def publish():
        v.run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Verified canonical domain and production route'],timeout=1800)
    module('Guarded deployment',publish,('Canonical URLs and persistent Worker route','Full application regressions'))
    def live():
        health();live_metadata();w=load('fetch','tools/bakerlooms-worker-fetch-recovery.py');q=load('verify','tools/bakerlooms-verify.py');w.LIVE=LIVE;w.REPORT=REPORT
        # Negative tests only: no real enquiry inserted. Existing verifier handles safe protected diagnostic retrieval.
        need(w.negative(q)==['TS-01','TS-03','TS-01','TS-03'],'Apex CAPTCHA missing and forged token rejection')
        # Check provider through protected diagnostic without printing key or response data.
        key=''
        for line in text('.dev.vars').splitlines():
            k,sep,val=line.partition('=')
            if sep and k.strip()=='DIAG_KEY':key=val.strip().strip('"').strip("'")
        need(bool(key),'Protected diagnostic key available')
        code,body=q.request(LIVE,'/api/health',headers={'x-diag-key':key});data=json.loads(body)
        need(code==200 and data.get('database')=='bound' and not data.get('databaseError') and data.get('turnstile')=='configured','Apex database and Turnstile diagnostic')
        provider=config('wrangler.jsonc').get('vars',{}).get('EMAIL_PROVIDER');need(data.get('emailProvider')==('cloudflare' if provider=='cloudflare' else 'none'),'Expected owner email provider; inbox delivery unverified')
        if args.lockdown:
            code,body,_=curl(OLD+'/api/health');need(code>=400,'Temporary Worker health no longer public')
    module('Live apex metadata, DB and negative CAPTCHA',live,('Guarded deployment',))
    need(all((ROOT/p).read_bytes()==x for p,x in original.items()),'Business, tracking, regulated security and media switches unchanged')
    note='\n\n## '+datetime.now(timezone.utc).isoformat(timespec='seconds')+' — Production infrastructure cutover\n\nRecovery from 4db5385: recursive DNS agreement, HTTPS, redirects and backup passed. Root config compatibility guard rejected existing configuration before edits; historic snapshots show legacy assets directory ./dist. Accept only that exact legacy assets shape and remove it so Astro/Vite owns generated assets; reject unknown settings, validate generated client asset path and entry before deploying, preserve D1 and unrelated config. Actual source shape and outcome recorded below. Prior recovery from 8f6c303: first Cloudflare recursive NS condition failed; original response not captured. HTTPS and redirects passed; backup restored and 61 JS tests passed. Repaired verifier logs both resolver observations including failures and retries, requires matching Cloudflare NS and preserved Zoho records; no weakening or DNS mutations. Owner confirmed active zone. Manual custom-domain attachment and Turnstile hostname prerequisite; source route, canonical site, robots and live verifier updated only after HTTPS health and Zoho observations pass. No DNS mutations from script. Generated configuration checked during guarded publication; keep alternate host during acceptance unless explicit --lockdown --domain-accepted. Email binding optional only with --owner-email-ready; no arbitrary recipients or historical retries. Actual browser/Zoho receipt, firewall, DNSSEC, DMARC, CSP enforcement, encrypted backup scheduling, regulated logging and Cashfree remain separate verified gates.\n\n'+'\n'.join('- '+n+': '+r[0]+' — '+r[1][:180] for n,r in results.items())+'\n'
    files={p:v.text(p).rstrip()+note for p in v.JOURNALS};files[SELF]=Path(__file__).read_text(encoding='utf-8-sig');files[GUIDE]=GUIDE_SOURCE
    c.transact('production infrastructure outcomes and permanent knowledge',files,lambda:None,e)
    v.git('push',show=True);h.sync();need(v.clean(),'Final source clean');v.run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export();return results,v.git('rev-parse','--short','HEAD')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--owner-email-ready',action='store_true');p.add_argument('--lockdown',action='store_true');p.add_argument('--domain-accepted',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:dns_self_test();route_self_test();sys.exit(0)
    REPORT.write_text('Bakerlooms production infrastructure '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main(a)
        failed=[n for n,r in results.items() if r[0]!='PASS'];passed=sum(r[0]=='PASS' for r in results.values());print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending: actual browser/Zoho delivery acceptance, account/WAF/DNSSEC/DMARC, CSP enforcement, regulated logging, customer notification retries, encrypted backup scheduling, Cashfree. Payments unchanged.');sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:400]+'\n')
        print('FAILED — shared safety or synchronization stopped. Report: '+str(REPORT));sys.exit(1)
