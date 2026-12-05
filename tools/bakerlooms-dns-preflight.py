"""Read-only public DNS observations; NOT a complete authoritative zone export or migration approval."""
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
