"""Create private translation review packets and detect stale source revisions. Never publishes routes."""
import argparse, hashlib, importlib.util, json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    s=importlib.util.spec_from_file_location(name,ROOT/'tools'/name);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R=load('bakerlooms-discovery-readiness.py');B=R.B;D=R.D
LANGS={'hi-IN':'hi','ml-IN':'ml'}
PACKETS=D.HOME/'translation-review';STATE=D.HOME/'translation-review-status.json'
FIELDS={'source_url','source_hash','language','proposed_path','source_title','source_description','source_paragraphs','translated_title','translated_description','translated_paragraphs','review_status'}
def proposed(route,lang):return '/'+LANGS[lang]+route

def packet(url,route,page,lang):
    return {'source_url':url,'source_hash':B.page_hash(page),'language':lang,'proposed_path':proposed(route,lang),'source_title':page.title,'source_description':page.description,'source_paragraphs':page.text,'translated_title':'','translated_description':'','translated_paragraphs':[],'review_status':'draft'}
def prepare(folder=ROOT/'dist/client',dest=PACKETS):
    pages=B.scan(folder);dest=D.outside(dest);dest.mkdir(parents=True,exist_ok=True);created=0
    for url,(route,page) in sorted(pages.items())[:100]:
        if route.startswith(('/hi/','/ml/')):continue
        for lang in LANGS:
            obj=packet(url,route,page,lang);p=dest/(lang+'-'+hashlib.sha256(url.encode()).hexdigest()[:20]+'.json');p=D.outside(p)
            if p.exists():continue
            with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
            created+=1
    return created

def assess(obj,pages):
    if not isinstance(obj,dict) or set(obj)!=FIELDS or obj['language'] not in LANGS or obj['source_url'] not in pages:raise ValueError('Invalid or retired translation packet')
    route,page=pages[obj['source_url']];expected=packet(obj['source_url'],route,page,obj['language'])
    if obj['proposed_path']!=expected['proposed_path']:raise ValueError('Invalid proposed path')
    if obj['review_status'] not in ('draft','reviewed'):raise ValueError('Invalid review status')
    if any(obj[k]!=expected[k] for k in ('source_hash','source_title','source_description','source_paragraphs')):return 'STALE — refresh source and review again'
    if obj['review_status']=='draft':return 'DRAFT'
    def valid(v):return isinstance(v,str) and bool(v.strip()) and len(v)<=10000
    v=obj['translated_paragraphs']
    if not valid(obj['translated_title']) or not valid(obj['translated_description']) or not isinstance(v,list) or len(v)!=len(page.text) or not all(valid(x) for x in v):return 'INCOMPLETE — reviewed flag not accepted'
    # Human-reviewed designation is an owner assertion, not machine proof of accuracy.
    return 'REVIEWED — owner asserted; publication withheld'

def status(folder=ROOT/'dist/client',dest=PACKETS):
    pages=B.scan(folder);dest=D.outside(dest);rows=[];seen=set()
    for p in sorted(dest.glob('*.json'))[:400]:
        try:
            if p.is_symlink() or p.stat().st_size>2_000_000:raise ValueError('Unsafe packet')
            obj=json.loads(p.read_text(encoding='utf-8'));result=assess(obj,pages);key=(obj['source_url'],obj['language'])
            if key in seen:raise ValueError('Duplicate packet')
            seen.add(key);rows.append({'source_url':key[0],'language':key[1],'status':result})
        except (ValueError,TypeError,KeyError,OSError):rows.append({'source_url':'','language':'','status':'INVALID packet — inspect local files'})
    return rows

def retrieve():
    rows=status();R.atomic(STATE,json.dumps({'checked_at':D.utc(),'rows':rows},ensure_ascii=False,indent=2));return len(rows)
def report(table):
    obj=R.read_json(STATE);return '<h3>Hindi and Malayalam translation review</h3><p>Private packets only. Private packets do not themselves publish translations; approved CMS records are separately validated at build. Source changes invalidate review.</p>'+ (table([{'checked_at':obj['checked_at'],**r} for r in obj['rows']]) if obj else '<p>No review snapshot yet.</p>')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=('prepare','status'));x=a.parse_args()
    if x.action=='prepare':print('New private packets: '+str(prepare()))
    print('SUCCESS — '+str(retrieve())+' translation packets assessed; publication withheld.')
