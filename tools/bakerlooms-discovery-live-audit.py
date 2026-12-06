"""Bounded public discovery audit; ordinary anonymous requests, no crawler impersonation."""
import argparse, importlib.util, json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
D=load('bakerlooms-discovery-intelligence.py'); B=load('bakerlooms-discovery-build.py')
ORIGIN=B.ORIGIN; STATE=D.HOME/'live-discovery-audit.json'; NS='{'+B.S+'}'
SITEMAPS={ORIGIN+'/sitemap-'+k+'.xml' for k in ('pages','products','articles','images')}
LIMIT=4_000_000; MAX_PAGES=100
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
OPENER=build_opener(NoRedirect())
def allowed(url):
    return url in SITEMAPS or url in {ORIGIN+'/'+x for x in ('robots.txt','sitemap-index.xml','rss.xml','llms.txt','feeds/brand.json','feeds/products.json','feeds/media.json','feeds/text/index.json','atom.xml','indexnow-verification.txt')} or (isinstance(url,str) and bool(re.fullmatch(re.escape(ORIGIN)+r'/feeds/text/(?:[a-z0-9-]+/)*index\.md',url))) or (isinstance(url,str) and url.startswith(ORIGIN+'/') and B.route_ok(url[len(ORIGIN):]))
def fetch(url):
    if not allowed(url):raise ValueError('Unexpected audit URL')
    try:
        with OPENER.open(Request(url,headers={'User-Agent':'Bakerlooms-Public-Discovery-Audit/1.0','Accept-Encoding':'identity'}),timeout=12) as r:
            raw=r.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError('Response limit')
            return r.status,dict(r.headers.items()),raw
    except HTTPError as e:
        code=e.code;e.close();return code,{},b''
def locations(raw,rootname,childname):
    # No DTD/entity declarations; only parse bounded same-origin sitemap XML.
    if len(raw)>LIMIT or re.search(br'<!\s*(?:DOCTYPE|ENTITY)',raw,re.I):raise ValueError('Unsafe XML')
    root=ET.fromstring(raw)
    if root.tag!=NS+rootname:raise ValueError('Unexpected XML root')
    out=[]
    for node in root:
        if node.tag!=NS+childname:raise ValueError('Unexpected sitemap element')
        items=node.findall(NS+'loc')
        if len(items)!=1 or not items[0].text:raise ValueError('Missing sitemap URL')
        out.append(items[0].text)
    if len(set(out))!=len(out) or len(out)>50000:raise ValueError('Duplicate or excessive sitemap URLs')
    return out
def run(request=fetch,folder=ROOT/'dist/client'):
    findings=[]; seen=set()
    def mark(check,status,detail):findings.append({'check':check,'status':status,'detail':detail})
    def get(url):
        if not allowed(url):raise ValueError('Unapproved audit target')
        code,headers,raw=request(url)
        if code!=200:raise ValueError('HTTP '+str(code))
        if len(raw)>LIMIT:raise ValueError('Response limit')
        return {k.lower():v for k,v in headers.items()},raw
    def test(name,fn):
        try:detail=fn();mark(name,'PASS',detail or 'Verified')
        except Exception as ex:
            safe={'Response limit','Missing sitemap','Robots differs from reviewed build','Invalid child sitemap','Invalid public sitemap URL','Unexpected image sitemap page','Duplicate page across categories','Sitemap and local build differ','Discovery output differs','Not HTML','Header blocks indexing','Canonical or content mismatch','Unsafe XML','Unexpected XML root','Unexpected sitemap element','Missing sitemap URL','Duplicate or excessive sitemap URLs'}
            detail=str(ex) if isinstance(ex,ValueError) and (str(ex) in safe or re.fullmatch(r'HTTP \d{3}',str(ex))) else type(ex).__name__
            mark(name,'FAIL',detail)
    def robots():
        _,raw=get(ORIGIN+'/robots.txt');text=raw.decode('utf-8');lines=[x.split('#',1)[0].strip().lower() for x in text.splitlines()]
        if 'sitemap: '+ORIGIN+'/sitemap-index.xml' not in lines:raise ValueError('Missing sitemap')
        # Compare exact public deployed policy to reviewed build (not a general robots interpreter).
        local=(folder/'robots.txt').read_text(encoding='utf-8');
        if text.splitlines()!=local.splitlines():raise ValueError('Robots differs from reviewed build')
        return 'Matches local build; crawler firewall access not proven'
    test('robots.txt',robots)
    expected={}
    try:expected=B.scan(folder)
    except Exception:mark('Local public build','FAIL','Local canonical build unavailable')
    def sitemaps():
        _,raw=get(ORIGIN+'/sitemap-index.xml');children=locations(raw,'sitemapindex','sitemap')
        if not children or not set(children)<=SITEMAPS:raise ValueError('Invalid child sitemap')
        for child in children:
            _,raw=get(child);urls=locations(raw,'urlset','url')
            if not urls or not all(u.startswith(ORIGIN+'/') and B.route_ok(u[len(ORIGIN):]) for u in urls):raise ValueError('Invalid public sitemap URL')
            if child.endswith('/sitemap-images.xml'):
                if not set(urls)<=set(expected):raise ValueError('Unexpected image sitemap page')
            else:
                if seen.intersection(urls):raise ValueError('Duplicate page across categories')
                seen.update(urls)
        if seen!=set(expected):raise ValueError('Sitemap and local build differ')
        return str(len(seen))+' unique public URLs match local build'
    test('Master and child sitemaps',sitemaps)
    def endpoint(name):
        headers,raw=get(ORIGIN+'/'+name)
        if name.endswith('.md') and ('text/markdown' not in headers.get('content-type','').lower() or 'noindex' not in headers.get('x-robots-tag','').lower()):raise ValueError('Markdown content type or noindex missing')
        local=(folder/name).read_bytes()
        if raw.replace(b'\r\n',b'\n')!=local.replace(b'\r\n',b'\n'):raise ValueError('Discovery output differs')
        return 'Matches local build'
    for path in ('rss.xml','llms.txt','feeds/brand.json','feeds/products.json','indexnow-verification.txt'):test(path,lambda p=path:endpoint(p))
    for path in ('feeds/media.json','feeds/text/index.json','atom.xml'):
        if (folder/path).is_file():test(path,lambda p=path:endpoint(p))
    if (folder/'feeds/text/index.md').is_file():test('feeds/text/index.md',lambda:endpoint('feeds/text/index.md'))
    def page(url,p):
        headers,raw=get(url)
        if 'text/html' not in headers.get('content-type','').lower():raise ValueError('Not HTML')
        if re.search(r'\b(?:noindex|none)\b',headers.get('x-robots-tag',''),re.I):raise ValueError('Header blocks indexing')
        live=B.parse(raw.decode('utf-8'))
        if live.noindex or live.canon!=[url] or B.page_hash(live)!=B.page_hash(p):raise ValueError('Canonical or content mismatch')
        return 'HTTP 200; canonical and content match local build'
    for url,(_,p) in sorted(expected.items())[:MAX_PAGES]:test(url,lambda u=url,p=p:page(u,p))
    if len(expected)>MAX_PAGES:mark('Coverage','LIMITED',f'{MAX_PAGES} of {len(expected)} pages checked; bounded run')
    return findings

def retrieve():
    from tempfile import NamedTemporaryFile
    import os
    results=run();p=D.outside(STATE);p.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        tmp=Path(f.name);json.dump({'checked_at':D.utc(),'checks':results},f,ensure_ascii=False,indent=2)
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
    if any(x['status']=='FAIL' for x in results):raise RuntimeError('Live discovery findings; inspect private audit report')
    return len(results)
def report(table):
    try:
        data=json.loads(D.outside(STATE).read_text(encoding='utf-8'))
        return '<h3>Live public discovery audit</h3><p>Anonymous HTTP checks against the local build. Not proof of verified crawler access or indexing.</p>'+table([{'checked_at':data['checked_at'],**x} for x in data['checks']])
    except Exception:return '<h3>Live public discovery audit</h3><p>No valid local audit evidence yet.</p>'
if __name__=='__main__':
    try:print('SUCCESS — '+str(retrieve())+' live discovery checks recorded.')
    except Exception:print('FAILED — inspect private live-discovery-audit.json');sys.exit(1)
