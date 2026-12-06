"""Read-only production operations checks. No private record contents or credentials printed."""
from pathlib import Path
import argparse, importlib.util, json, subprocess, sys
ROOT=Path(__file__).resolve().parent.parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def check(ok,msg):
    if not ok:raise RuntimeError(msg)

def config():
    d=json.loads((ROOT/'wrangler.jsonc').read_text(encoding='utf-8-sig'));check(d.get('workers_dev') is False and d.get('preview_urls') is False,'Alternate access config changed');check(d.get('routes')==[{'pattern':'bakerlooms.com','custom_domain':True}],'Custom domain config changed');check(d.get('send_email')==[{'name':'BAKERLOOMS_MAIL','destination_address':'quality@bakerlooms.com'}],'Owner email restriction changed')

def backlog():
    c=load('completion','tools/bakerlooms-completion-readiness-update.py');rows=c.sql('--remote',"SELECT COUNT(*) AS pending FROM contact_messages WHERE COALESCE(emailed,0)=0")
    check(len(rows)==1 and isinstance(rows[0]['pending'],int),'Unexpected aggregate');print('Unsent enquiry aggregate (includes historical records; not a retry queue):',rows[0]['pending'])

def headers():
    for path in ('/','/contact/','/api/health'):
        r=subprocess.run(['curl.exe','--disable','--silent','--show-error','--fail','--connect-timeout','10','--max-time','25','--proto','=https','--dump-header','-','--output','NUL','https://bakerlooms.com'+path],capture_output=True,timeout=30)
        check(r.returncode==0,'Public header transport failed '+path);h={l.partition(':')[0].lower() for l in r.stdout.decode('iso-8859-1').splitlines() if ':' in l};kind='content-security-policy' if path.startswith('/api/') else 'content-security-policy-report-only';check(kind in h,'Expected CSP header missing '+path)

def audit():
    r=subprocess.run(['cmd.exe','/d','/c','npm.cmd','audit','--omit=dev','--json'],cwd=ROOT,capture_output=True,timeout=180);d=json.loads(r.stdout);v=d.get('metadata',{}).get('vulnerabilities',{});check(r.returncode==0 and v.get('total')==0,'Production audit findings or unavailable audit');print('Production npm audit: no reported vulnerabilities')

def main():
    p=load('production','tools/bakerlooms-production-infrastructure-update.py');a=load('acceptance','tools/bakerlooms-production-security-acceptance.py');results={}
    def dns():check(all(a.assess(a.observe()).values()),'DNSSEC or DMARC observation mismatch')
    def alternate():
        code,_,_=p.curl('https://tea-website.bakerlooms.workers.dev/api/health');check(code in (403,404,410,530),'Unexpected alternate-domain HTTP status')
    for name,fn in [('Persistent route and restricted binding',config),('Public apex health',p.health),('Canonical redirects',p.redirect_checks),('Canonical metadata',p.live_metadata),('Alternate domain HTTP denial',alternate),('Authenticated DNS',dns),('CSP header presence',headers),('Unsent enquiry aggregate',backlog),('Production dependency audit',audit)]:
        try:fn();results[name]=True;print('PASS: '+name)
        except Exception as e:results[name]=False;print('FAIL: '+name+' — '+type(e).__name__)
    return results

if __name__=='__main__':
    r=main();print('SUCCESS' if all(r.values()) else 'PARTIAL');sys.exit(0 if all(r.values()) else 2)
