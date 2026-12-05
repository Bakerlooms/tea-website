"""Owner-confirmed infrastructure acceptance and guarded alternate-domain lockdown.
No DNS changes, no credentials exported, no payment/analytics/security logging switch changes.
Run only from the existing Bakerlooms repository. --self-test uses synthetic observations.
"""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode
import argparse, contextlib, hashlib, importlib.util, json, re, subprocess, sys, time

ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-production-security-acceptance-results.txt'
SELF='tools/bakerlooms-production-security-acceptance.py'
UPDATER='tools/bakerlooms-production-infrastructure-update.py'
EXPECTED='4bce02c907e11c63a5bd6a1f9b403d9affc965b0e6477e408ceb6b7d52c23086'
APEX='bakerlooms.com'
PROVIDERS={'google':'https://dns.google/resolve','cloudflare':'https://cloudflare-dns.com/dns-query'}
JOURNALS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']


def need(ok,msg):
    if not ok:raise RuntimeError(msg)
    print('PASS: '+msg)


def load(name,p):
    spec=importlib.util.spec_from_file_location(name,ROOT/p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def lookup(provider,name,typ):
    url=PROVIDERS[provider]+'?'+urlencode({'name':name,'type':typ,'do':'true','cd':'false'})
    p=subprocess.run(['curl.exe','--disable','--silent','--show-error','--fail','--connect-timeout','10','--max-time','20','--proto','=https','-H','Accept: application/dns-json',url],capture_output=True,timeout=25)
    if p.returncode:raise RuntimeError('Public DNS transport failed')
    d=json.loads(p.stdout)
    if not isinstance(d,dict):raise ValueError('Unexpected response')
    return d


def records(d,name,typ):
    if not isinstance(d,dict) or d.get('Status')!=0 or d.get('AD') is not True or d.get('CD') is True or d.get('TC') is True:raise ValueError('Response not successfully DNSSEC-authenticated')
    answers=d.get('Answer',[])
    if not isinstance(answers,list):raise ValueError('Malformed DNS answer')
    vals=[x.get('data') for x in answers if isinstance(x,dict) and x.get('type')==typ and str(x.get('name','')).lower().rstrip('.')==name.lower().rstrip('.')]
    if not vals or not all(isinstance(v,str) and v.strip() for v in vals):raise ValueError('Expected authenticated records absent')
    return vals


def ds_value(s):
    fields=s.split()
    if len(fields)!=4 or not all(x.isdigit() for x in fields[:3]) or not re.fullmatch(r'[0-9a-fA-F]+',fields[3]):raise ValueError('Malformed DS record')
    tag,algo,dt=map(int,fields[:3]);digest=fields[3].lower()
    if not 0<=tag<=65535 or not 1<=algo<=255 or dt not in (1,2,4) or len(digest)!={1:40,2:64,4:96}[dt]:raise ValueError('Unexpected DS parameters')
    return f'{tag} {algo} {dt} {digest}'


def txt_value(s):
    s=s.strip()
    if not s.startswith('"'):return s
    if not re.fullmatch(r'"[^"\\]*"(?:\s+"[^"\\]*")*',s):raise ValueError('Unsupported TXT representation')
    return ''.join(re.findall(r'"([^"\\]*)"',s))


def dmarc_value(values):
    candidates=[txt_value(v) for v in values if txt_value(v).lower().startswith('v=dmarc1')]
    if len(candidates)!=1:raise ValueError('Exactly one DMARC policy required')
    parts=[x.strip() for x in candidates[0].split(';') if x.strip()]; tags={}
    for part in parts:
        key,sep,val=part.partition('=');key=key.strip().lower();val=val.strip()
        if not sep or not re.fullmatch(r'[a-z][a-z0-9_-]*',key) or not val or key in tags:raise ValueError('Invalid/duplicate DMARC tag')
        tags[key]=val
    if len(parts)<2 or list(tags)[:2]!=['v','p'] or tags['v']!='DMARC1' or tags['p'] not in ('none','quarantine','reject'):raise ValueError('Invalid DMARC version or policy')
    return tags


def assess(data):
    results={};ds={};dmarc={}
    for provider in PROVIDERS:
        a=data.get(provider,{})
        try:
            ds[provider]=sorted(set(ds_value(v) for v in records(a.get('DS'),APEX,43)))
            records(a.get('MX'),APEX,15)
            print('PASS: '+provider+' authenticated DS and MX; DS count '+str(len(ds[provider])))
        except Exception as e:print('REVIEW: '+provider+' DNSSEC '+str(e)[:160]);ds.pop(provider,None)
        try:
            dmarc[provider]=dmarc_value(records(a.get('DMARC'),'_dmarc.'+APEX,16))
            print('PASS: '+provider+' authenticated DMARC; policy '+dmarc[provider]['p']+'; aggregate reporting '+('configured' if dmarc[provider].get('rua') else 'not configured'))
        except Exception as e:print('REVIEW: '+provider+' DMARC '+str(e)[:160]);dmarc.pop(provider,None)
    results['DNSSEC authenticated DS and MX agreement']=len(ds)==2 and ds['google']==ds['cloudflare']
    results['DMARC authenticated policy agreement']=len(dmarc)==2 and dmarc['google']==dmarc['cloudflare']
    return results


def observe():
    data={}
    for provider in PROVIDERS:
        data[provider]={}
        for label,name,typ in [('DS',APEX,'DS'),('MX',APEX,'MX'),('DMARC','_dmarc.'+APEX,'TXT')]:
            try:data[provider][label]=lookup(provider,name,typ)
            except Exception as e:print('REVIEW: '+provider+' '+label+' '+type(e).__name__)
    return data


def self_test():
    import copy
    def rr(name,typ,*vals):return {'Status':0,'AD':True,'CD':False,'TC':False,'Answer':[{'name':name+'.','type':typ,'data':v} for v in vals]}
    g={'DS':rr(APEX,43,'12345 13 2 '+'a'*64),'MX':rr(APEX,15,'10 mx.zoho.in.'),'DMARC':rr('_dmarc.'+APEX,16,'"v=DMARC1; p=none; " "rua=mailto:quality@bakerlooms.com"')}
    base={'google':g,'cloudflare':copy.deepcopy(g)}
    base['cloudflare']['DMARC']['Answer'][0]['data']='v=DMARC1; p=none; rua=mailto:quality@bakerlooms.com'
    assert all(assess(base).values())
    for label,modify,idx in [
        ('unauthenticated DS',lambda x:x['DS'].update(AD=False),0),
        ('unauthenticated MX',lambda x:x['MX'].update(AD=False),0),
        ('different DS',lambda x:x['DS']['Answer'][0].update(data='12346 13 2 '+'a'*64),0),
        ('missing DS',lambda x:x.pop('DS'),0),
        ('NXDOMAIN',lambda x:x['MX'].update(Status=3),0),
        ('different policy',lambda x:x['DMARC']['Answer'][0].update(data='v=DMARC1; p=reject'),1),
        ('duplicate policies',lambda x:x['DMARC']['Answer'].append(dict(x['DMARC']['Answer'][0])),1),
        ('duplicate policy tag',lambda x:x['DMARC']['Answer'][0].update(data='v=DMARC1; p=none; p=reject'),1),
        ('unauthenticated policy',lambda x:x['DMARC'].update(AD=False),1)]:
        d=copy.deepcopy(base);modify(d['cloudflare']);v=list(assess(d).values());assert not v[idx] and v[1-idx],label
    print('PASS: 10 DNSSEC/DMARC fixtures (valid agreement and nine independent rejection cases)')


def header_observation():
    # Public requests only, no authentication and no header values/body recorded.
    for path,header in [('/','content-security-policy-report-only'),('/api/health','content-security-policy')]:
        proc=subprocess.run(['curl.exe','--disable','--silent','--show-error','--fail','--connect-timeout','10','--max-time','25','--proto','=https','--dump-header','-','--output','NUL','https://'+APEX+path],capture_output=True,timeout=30)
        if proc.returncode:raise RuntimeError('Header observation transport failed '+path)
        names={line.partition(':')[0].lower() for line in proc.stdout.decode('iso-8859-1').splitlines() if ':' in line}
        need(header in names,'Public '+path+' returns '+header)
    return 'header presence only; browser enforcement compatibility remains unverified'


def main():
    self_test()
    source=(ROOT/UPDATER).read_text(encoding='utf-8-sig')
    need(hashlib.sha256(source.encode()).hexdigest()==EXPECTED,'Exact reviewed installed production closeout')
    p=load('production',UPDATER);p.REPORT=REPORT
    c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py')
    need(c.clean() and c.git('branch','--show-current')=='main','Clean main branch')
    c.git('merge-base','--is-ancestor','8232c89','HEAD');h.sync();h.verify_export();e.validate_tree(c.git('rev-parse','HEAD'))
    results={}
    for attempt in range(1,4):
        print('Authenticated public DNS observation '+str(attempt)+'/3');a=assess(observe())
        if all(a.values()):break
        if attempt<3:time.sleep(10)
    for name,ok in a.items():results[name]=('PASS' if ok else 'FAIL','validated independent resolver observations' if ok else 'missing, unauthenticated or disagreeing responses; no DNS mutation')
    def check(name,fn):
        try:results[name]=('PASS',str(fn() or 'verified'))
        except Exception as ex:results[name]=('FAIL',type(ex).__name__+': '+str(ex)[:180]);print('MODULE FAILED: '+name+' | '+results[name][1])
        need(c.clean(),'Clean shared boundary')
    # If DNSSEC itself is uncertain, retain the fallback until verified. DMARC
    # monitoring failure does not block the already accepted website lockdown.
    if a['DNSSEC authenticated DS and MX agreement']:
        more,rev=p.main(argparse.Namespace(lockdown=True,domain_accepted=True,owner_email_ready=True,self_test=False))
        results.update(more)
    else:
        results['Guarded alternate-domain lockdown']=('SKIP','DNSSEC validation not confirmed; preserve fallback')
        check('Existing custom-domain HTTPS',p.health)
        check('WWW and HTTP redirects',p.redirect_checks)
        check('Live canonical metadata',p.live_metadata)
        check('Private backup and isolated restore',lambda:c.run([sys.executable,'-X','utf8','tools/bakerlooms-backup-check.py','create'],timeout=480))
        b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
        check('Full application regressions',b.all_regressions)
    check('Live CSP header presence',header_observation)
    # Record explicit human evidence separately from automated checks; no claims
    # to dashboard access, delivery logs or real browser CSP tests by this script.
    note='\n\n## '+datetime.now(timezone.utc).isoformat(timespec='seconds')+' — Production acceptance and infrastructure security\n\n'
    note+='Owner confirmed all eight production acceptance checks and all nine infrastructure security checks on 2026-12-06 IST after successful revision 8232c89. Human acceptance: real browser HTTPS, contact and bulk forms with CAPTCHA, owner inbox notifications for both, external Zoho send/reply; firewall/rate limit/TLS, DNSSEC active, DMARC configured or existing identified, account MFA/security, forms and mail retested, checkout disabled. Dashboard settings and inbox contents are owner attestations, not independently read by automation. This supersedes prior pending manual acceptance in the production guide. Preserve separate intelligence retention Worker.\n\n'
    note+='Public verification uses two independent recursive validating resolvers and requires authenticated DS/MX answers with identical DS sets; DMARC requires one authenticated policy and identical parsed tags. No DNS changes. If DNSSEC cannot be confirmed, keep the existing alternate-domain setting; continue independent checks. DMARC monitoring is not enforcement. Domain lockdown delegates to the exact reviewed production closeout (SHA-256 '+EXPECTED+'), with --lockdown --domain-accepted --owner-email-ready. The existing generated-config guard and full security/build tests are retained. No payment, regulated logging, analytics or media flags changed. Header presence is not CSP browser compatibility.\n\n'
    note+='Results:\n'+'\n'.join('- '+k+': '+r[0]+' — '+r[1][:180] for k,r in results.items())+'\n\n'
    note+='Remaining: verify actual browser behaviour after lockdown; full CSP enforcement only after browser/provider testing; regulated log applicability/retention and storage review; portable encrypted backup and scheduled recovery testing; notification retry/reconciliation and customer delivery; video; Cashfree and final launch. Existing private SQL backups are not certified encrypted. Do not use historical deployment updaters that assume workers.dev or different source configuration.\n'
    files={k:c.text(k).rstrip()+note for k in JOURNALS}
    files['docs/PRODUCTION_INFRASTRUCTURE.md']=c.text('docs/PRODUCTION_INFRASTRUCTURE.md').rstrip()+note
    files[SELF]=Path(__file__).read_text(encoding='utf-8-sig')
    c.transact('production acceptance and security verification outcomes',files,lambda:None,e)
    c.git('push',show=True);h.sync();need(c.clean(),'Final clean source');c.run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export()
    results['Acceptance documentation and synchronized handoff']=('PASS','verified')
    return results,c.git('rev-parse','--short','HEAD')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--self-test',action='store_true');parser.add_argument('--accepted',action='store_true');args=parser.parse_args()
    if args.self_test:self_test();sys.exit(0)
    if not args.accepted:parser.error('Explicit --accepted required after completed owner checks')
    REPORT.write_text('Bakerlooms production security acceptance '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[n for n,r in results.items() if r[0]!='PASS'];passed=sum(r[0]=='PASS' for r in results.values())
        print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending: post-lockdown browser retest, CSP enforcement, regulated logging, encrypted backup scheduling, customer notification retries, video, Cashfree. Payments unchanged.')
        sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:350]+'\n')
        print('FAILED — shared safety or synchronization stopped. Report: '+str(REPORT));sys.exit(1)
