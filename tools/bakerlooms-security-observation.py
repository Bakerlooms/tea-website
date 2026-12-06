"""Bounded anonymous security observation. No response bodies, cookie values, IPs or secrets persisted."""
from pathlib import Path
from datetime import datetime, timezone
import http.client, ssl, socket, json, os, tempfile, re, sys
from urllib.parse import urlsplit
HOST='bakerlooms.com'
HOME=Path.home()/'Bakerlooms-discovery-local'
# Keep reports with existing private security reports, not under Git or public assets.
REPORT=Path.home()/'Bakerlooms-security-local'/'transport-headers.json'
PAGES=('/', '/about/', '/about/facts/', '/tea/', '/tea/bakerlooms-ctc-250g/', '/contact/', '/bulk-order/', '/cart/')
APIS=('/api/health','/api/contact')

def request(path, https=True):
    if path not in (*PAGES,*APIS):raise ValueError('Unreviewed route')
    c=(http.client.HTTPSConnection(HOST,timeout=12,context=ssl.create_default_context()) if https else http.client.HTTPConnection(HOST,timeout=12))
    try:
        c.request('GET',path,headers={'User-Agent':'Bakerlooms-owner-security-observation/1.0','Accept':'*/*','Accept-Encoding':'gzip, br','Connection':'close'})
        r=c.getresponse();return r.status,r.headers
    finally:c.close()

def hsts(h):
    fields=h.get_all('Strict-Transport-Security',[])
    if not fields:return 'absent',0
    if len(fields)!=1:return 'ambiguous',0
    value=fields[0];parts=[x.strip().lower() for x in value.split(';') if x.strip()]
    m=[re.fullmatch(r'max-age\s*=\s*(\d{1,12})',x) for x in parts if x.startswith('max-age')]
    if len(m)!=1 or not m[0] or ',' in value:return 'ambiguous',0
    return ('extended' if any(x!='' and not x.startswith('max-age') for x in parts) else 'plain'),int(m[0].group(1))

def directives(policy):
    out={}
    for segment in policy.split(';'):
        tokens=segment.strip().split()
        if tokens:out.setdefault(tokens[0].lower(),tokens[1:])
    return out

def restricted(h, name, value):
    # Multiple enforced CSPs intersect; require at least one real policy that contains the restriction.
    for raw in h.get_all('Content-Security-Policy',[]):
        for policy in raw.split(','):
            if directives(policy).get(name)==[value]:return True
    return False

def cookies(h):
    rows=[]
    for raw in h.get_all('Set-Cookie',[])[:20]:
        attrs={x.split('=',1)[0].strip().lower() for x in raw.split(';')[1:]}
        rows.append({'secure':'secure' in attrs,'httponly':'httponly' in attrs,'samesite':'samesite' in attrs})
    return {'cookies_observed':len(rows),'without_secure':sum(not x['secure'] for x in rows),'without_httponly':sum(not x['httponly'] for x in rows),'without_samesite':sum(not x['samesite'] for x in rows)}

def summarize(path, status, h):
    api=path in APIS;kind,age=hsts(h)
    row={'route':path,'status_code':status,'hsts_kind':kind,'hsts_max_age':age,
         'nosniff':h.get('X-Content-Type-Options','').lower()=='nosniff',
         'frame_denied':restricted(h,'frame-ancestors',"'none'") or h.get('X-Frame-Options','').upper()=='DENY',
         'object_denied':restricted(h,'object-src',"'none'"),
         'event_handlers_denied':restricted(h,'script-src-attr',"'none'"),
         'api_default_none':restricted(h,'default-src',"'none'"),
         'report_only_present':bool(h.get_all('Content-Security-Policy-Report-Only',[])),
         'coop_compatible':h.get('Cross-Origin-Opener-Policy','').strip().lower() in ('same-origin','same-origin-allow-popups'),
         'corp_same_origin':h.get('Cross-Origin-Resource-Policy','').strip().lower()=='same-origin',
         'legacy_xss_disabled':h.get('X-XSS-Protection','').strip()=='0',
         'no_store':'no-store' in {v.strip().lower() for v in ','.join(h.get_all('Cache-Control',[])).split(',')},
         'content_encoding':h.get('Content-Encoding','').lower() if h.get('Content-Encoding','').lower() in ('gzip','br','deflate','zstd') else 'none-or-other'}
    row.update(cookies(h));issues=[]
    if status not in ((200,) if not api or path=='/api/health' else (400,401,403,405,422)):issues.append('unexpected-status')
    if kind not in ('plain','extended') or age<86400:issues.append('hsts')
    for k in ('nosniff','frame_denied','object_denied','legacy_xss_disabled'):
        if not row[k]:issues.append(k)
    if api:
        for k in ('api_default_none','corp_same_origin','no_store'):
            if not row[k]:issues.append(k)
    else:
        for k in ('event_handlers_denied','report_only_present','coop_compatible'):
            if not row[k]:issues.append(k)
    row['required_findings']=', '.join(issues)
    return row

def redirect_ok():
    status,h=request('/',False);u=urlsplit(h.get('Location',''))
    return status in (301,302,307,308) and u.scheme=='https' and u.netloc==HOST and u.path in ('','/') and not u.query and not u.fragment

def tls(version):
    try:
        ctx=ssl.create_default_context();ctx.minimum_version=version;ctx.maximum_version=version
        with socket.create_connection((HOST,443),timeout=10) as s:
            with ctx.wrap_socket(s,server_hostname=HOST) as t:
                cipher=t.cipher();return {'version':version.name,'result':'negotiated','cipher':cipher[0] if cipher else 'unknown'}
    except (OSError,ValueError,NotImplementedError):
        # A local SSL stack may not support an old version. Failed handshake is not proof of edge rejection.
        return {'version':version.name,'result':'not negotiated (edge or local client)','cipher':''}

def save(data):
    p=REPORT.resolve();root=Path(__file__).resolve().parent.parent
    if p.is_relative_to(root):raise RuntimeError('Private output must remain outside repository')
    p.parent.mkdir(parents=True,exist_ok=True);fd,name=tempfile.mkstemp(dir=p.parent,prefix='.security-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,indent=2)
        os.replace(name,p)
    finally:Path(name).unlink(missing_ok=True)

def collect(strict=True):
    rows=[]
    for p in (*PAGES,*APIS):
        try:status,h=request(p);rows.append(summarize(p,status,h))
        except (OSError,http.client.HTTPException,ValueError):rows.append({'route':p,'required_findings':'request-unavailable'})
    try:redirect=redirect_ok()
    except (OSError,http.client.HTTPException,ValueError):redirect=False
    tests=[tls(getattr(ssl.TLSVersion,v)) for v in ('TLSv1_2','TLSv1_3','TLSv1','TLSv1_1') if hasattr(ssl.TLSVersion,v)]
    issues=sum(bool(r['required_findings']) for r in rows)+int(not redirect)+sum(t['result']!='negotiated' for t in tests if t['version'] in ('TLSv1_2','TLSv1_3'))+sum(t['result']=='negotiated' for t in tests if t['version'] in ('TLSv1','TLSv1_1'))
    save({'checked_at':datetime.now(timezone.utc).isoformat(),'status':'PASS' if not issues else 'REVIEW','required_findings_count':issues,'redirect_https':redirect,'rows':rows,'tls':tests,'limitations':'Anonymous bounded observations only; no full cipher enumeration, authenticated cookie audit or exploit testing. Legacy handshake failure is inconclusive. Compression presence alone is not BREACH.'})
    print(f'Anonymous transport/header observations: {len(rows)}; review checks: {issues}')
    if strict and issues:raise RuntimeError('Security observation requires review; inspect private status')
    return len(rows)

def report(table):
    title='<h3>Live transport and response-header security</h3><p>Anonymous observations; not a vulnerability certification. No cookie values, request bodies or network identifiers retained.</p>'
    try:d=json.loads(REPORT.read_text(encoding='utf-8'));return title+table([{k:v for k,v in d.items() if k not in ('rows','tls')}])+table(d['rows'])+table(d['tls'])
    except (OSError,ValueError,KeyError):return title+'<p>Security evidence unavailable.</p>'
if __name__=='__main__':
    try:collect('--observe' not in sys.argv)
    except Exception as e:print('FAILED — '+type(e).__name__+'; inspect private security status');sys.exit(1)
