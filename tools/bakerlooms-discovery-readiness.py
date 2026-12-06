"""Private discovery readiness, static budgets and evidence alerts. No publication or provider writes."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import argparse, gzip, importlib.util, json, re, os, tempfile, sys
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
D=load('bakerlooms-discovery-intelligence.py');B=load('bakerlooms-discovery-build.py')
STATE=D.HOME/'discovery-readiness.json'
BUDGETS={'html_gzip_bytes':65536,'direct_js_gzip_bytes':102400,'direct_css_gzip_bytes':51200,'eager_image_bytes':400000,'eager_video_bytes':0}
MAX_PAGES=100;MAX_BYTES=64_000_000
class Markup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.assets=set();self.ids=set();self.labels=set();self.controls=[];self.issues=[];self.lang='';self.h1=0;self.main=0;self.heading=0;self.external=set();self.label_depth=0
    def handle_starttag(self,tag,attrs):
        a={k:v or '' for k,v in attrs}
        if tag=='html':self.lang=a.get('lang','')
        if tag=='main':self.main+=1
        if a.get('id'):
            if a['id'] in self.ids:self.issues.append('Duplicate ID')
            self.ids.add(a['id'])
        if re.fullmatch('h[1-6]',tag):
            n=int(tag[1]);self.h1+=n==1
            if self.heading and n>self.heading+1:self.issues.append('Skipped heading level')
            self.heading=n
        if tag=='label':
            if a.get('for'):self.labels.add(a['for'])
            self.label_depth+=1
        if tag in ('input','select','textarea') and a.get('type','').lower() not in ('hidden','submit','button','reset','image'):
            self.controls.append((a.get('id',''),bool(self.label_depth or a.get('aria-label') or a.get('aria-labelledby'))))
        if tag=='img':
            if 'alt' not in a:self.issues.append('Missing image alt attribute')
            if not a.get('width') or not a.get('height'):self.issues.append('Image missing explicit dimensions (CSS may reserve space)')
            if a.get('loading')!='lazy':self.asset('image',a.get('src',''))
        if tag=='script':self.asset('js',a.get('src',''))
        if tag=='link' and 'stylesheet' in a.get('rel','').lower().split():self.asset('css',a.get('href',''))
        if tag=='video' and (a.get('preload','')!='none' or 'autoplay' in a):
            self.issues.append('Video may load before interaction');self.asset('video',a.get('src',''))
    def handle_endtag(self,tag):
        if tag=='label':self.label_depth=max(0,self.label_depth-1)
    def asset(self,kind,url):
        if url:self.assets.add((kind,url))
    def findings(self):
        result=list(self.issues)
        if not self.lang:result.append('Missing document language')
        if self.h1!=1:result.append('H1 count is not one')
        if self.main!=1:result.append('Main landmark count is not one')
        if any(not named and (not i or i not in self.labels) for i,named in self.controls):result.append('Potential unlabelled form control')
        return sorted(set(result))
def local_asset(folder,page,url):
    try:u=urlsplit(urljoin(page,url))
    except ValueError:return None
    if u.scheme!='https' or u.netloc!='bakerlooms.com' or u.query or u.fragment or not re.fullmatch(r'/[A-Za-z0-9_./-]+',u.path) or '..' in u.path.split('/'):return None
    p=(folder/u.path.lstrip('/')).resolve()
    return p if folder.resolve() in p.parents and p.is_file() else None

def static_report(folder):
    pages=B.scan(folder);rows=[];cache={}
    for url,(route,_) in sorted(pages.items())[:MAX_PAGES]:
        raw=(folder/route.strip('/')/'index.html').read_bytes()
        if len(raw)>MAX_BYTES:raise ValueError('Built HTML exceeds inspection bound')
        p=Markup();p.feed(raw.decode('utf-8'));p.close();row={k:0 for k in BUDGETS};row['html_gzip_bytes']=len(gzip.compress(raw,mtime=0));unknown=0;seen=set()
        for kind,ref in p.assets:
            f=local_asset(folder,url,ref)
            if f is None:unknown+=1;continue
            if (kind,f) in seen:continue
            seen.add((kind,f));size=f.stat().st_size
            if kind in ('js','css'):
                if size>MAX_BYTES:raise ValueError('Built asset exceeds inspection bound')
                if f not in cache:cache[f]=len(gzip.compress(f.read_bytes(),mtime=0))
                row['direct_'+kind+'_gzip_bytes']+=cache[f]
            else:row['eager_'+kind+'_bytes']+=size
        row['url']=url;row['unmeasured_asset_refs']=unknown;row['budget_findings']=', '.join(k for k,v in BUDGETS.items() if row[k]>v) or 'None';row['accessibility_findings']='; '.join(p.findings()) or 'None';rows.append(row)
    return {'eligible_pages':len(pages),'inspected_pages':len(rows),'rows':rows}

def clean_text(s):return isinstance(s,str) and bool(s.strip()) and len(s)<=5000

def merchant_report(root,folder):
    """Only eligibility reasons. No external merchant files, no live stock inference."""
    settings=list((root/'src/content/settings').glob('*.json'))
    if len(settings)!=1:raise ValueError('Expected single store settings record')
    s=json.loads(settings[0].read_text(encoding='utf-8-sig'));pages=B.scan(folder);rows=[]
    for f in sorted((root/'src/content/products').rglob('*.json')):
        raw=json.loads(f.read_text(encoding='utf-8-sig'));slug=f.parent.name if f.stem=='index' else f.stem
        if slug=='bakerlooms-ctc-5kg-bulk' or raw.get('sku')=='BL-CTC-5KG' or raw.get('hidden') or raw.get('noindex'):continue
        url=B.ORIGIN+'/tea/'+slug+'/'
        if url not in pages:continue
        reasons=[]
        for key in ('name','sku','brand','shortDescription'):
            if not clean_text(raw.get(key)):reasons.append('Missing '+key)
        try:
            if isinstance(raw.get('price'),bool):raise ValueError()
            n=Decimal(str(raw.get('price')))
            if not n.is_finite() or n<=0 or n.as_tuple().exponent < -2:raise ValueError()
        except (InvalidOperation,ValueError):reasons.append('Valid INR price missing')
        _,page=pages[url]
        if not B.images_for(page,folder):reasons.append('No eligible built product image')
        if not s.get('onlineOrdersEnabled') or not s.get('paymentsEnabled') or not raw.get('onlineOrderingEnabled'):reasons.append('Checkout disabled')
        if not clean_text(s.get('shippingSummary')):reasons.append('Shipping information missing')
        if not clean_text(s.get('returnsSummary')):reasons.append('Return information missing')
        if not any(x.get('@type')=='Product' and x.get('offers') for x in page.schemas):reasons.append('Published Offer unavailable')
        reasons+=['Owner approval, authentic imagery, live price/availability, shipping/returns and checkout acceptance required','Merchant account and country eligibility unverified']
        rows.append({'url':url,'status':'WITHHELD','reasons':'; '.join(reasons)})
    return rows

def markdown_preview(folder):
    # Explicit private preview of text already in indexable public main elements. No HTML, scripts, or private routes.
    def esc(s):return re.sub(r'([\\`*{}\[\]()#+.!|<>_~])',r'\\\1',s)
    pages=B.scan(folder);out=['# Bakerlooms — private text extraction preview','', 'Automatically extracted from built public HTML; review before any publication.']
    for url,(_,p) in sorted(pages.items())[:MAX_PAGES]:
        out+=['','## '+esc(p.title),'',url,'']+[esc(x) for x in p.text]
    return '\n\n'.join(out)+'\n'

def alerts(status,live,now):
    rows=[]
    def add(k):rows.append(k)
    if not status:add('Scheduled reporting evidence unavailable')
    else:
        for k,v in status.get('checks',{}).items():
            if v.get('status')=='FAIL' and k!='Discovery readiness':add('Scheduled check failed: '+k)
        try:
            if (now-datetime.fromisoformat(status['checked_at'])).total_seconds()>48*3600:add('Scheduled reporting stale')
        except (KeyError,ValueError,TypeError):add('Scheduled reporting timestamp unavailable')
    if not live:add('Live discovery audit evidence unavailable')
    else:
        for x in live.get('checks',[]):
            if x.get('status')=='FAIL':add('Live audit failed: '+str(x.get('check','unknown')))
    return sorted(set(rows))
def read_json(p):
    try:return json.loads(D.outside(p).read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}
def atomic(p,text):
    p=D.outside(p);p.parent.mkdir(parents=True,exist_ok=True);fd,n=tempfile.mkstemp(dir=p.parent,prefix='.readiness-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(text)
        os.replace(n,p)
    finally:Path(n).unlink(missing_ok=True)
def retrieve():
    folder=ROOT/'dist/client';result=static_report(folder);result['merchant']=merchant_report(ROOT,folder);result['checked_at']=D.utc()
    result['alerts']=alerts(read_json(D.HOME/'scheduled-status.json'),read_json(D.HOME/'live-discovery-audit.json'),datetime.now(timezone.utc))
    atomic(D.HOME/'public-text-preview.md',markdown_preview(folder));atomic(STATE,json.dumps(result,ensure_ascii=False,indent=2));return result['inspected_pages']
def report(table):
    data=read_json(STATE)
    out='<h2>Performance, accessibility and merchant readiness</h2><p>Static build checks only: approximate gzip sizes, direct referenced assets, no browser timings or WCAG certification. Unmeasured assets and transitive imports are not counted. Budgets are advisory.</p>'
    if not data:return out+'<p>Readiness snapshot unavailable.</p>'
    out+=table([{'checked_at':data['checked_at'],'eligible_pages':data['eligible_pages'],'inspected_pages':data['inspected_pages']}])+table(data['rows'])
    out+='<h3>Merchant publication gates (no feed published)</h3>'+table(data['merchant'])
    out+='<h3>Local discovery alerts (not email notifications)</h3>'+table([{'finding':x} for x in data['alerts']]);return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.parse_args();print('SUCCESS — private readiness snapshot; '+str(retrieve())+' pages inspected. Advisory findings in Business Console.')
