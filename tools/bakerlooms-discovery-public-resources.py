"""Public, deterministic text representations, Atom discovery and approved media index.
All derived from actual indexable built pages or explicit approved public assets.
No content negotiation or licensing side effect, no commercial feed publication.
"""
import json, re, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone
ATOM='http://www.w3.org/2005/Atom'
MAX_PAGES=1000
MAX_TEXT=500_000

def md(s):
    return re.sub(r'([\\`*{}\[\]()#+.!|<>_~])',r'\\\1',' '.join(str(s).split()))

def text_eligible(route):
    # No forms, policies, cart or arbitrary file traversal; informational/catalog pages only.
    return route=='/' or bool(re.fullmatch(r'/(?:hi/|ml/)?(?:about/(?:facts/)?|articles/(?:[a-z0-9-]+/)?|tea/(?:[a-z0-9-]+/)?)',route))

def text_path(route):
    if not text_eligible(route):raise ValueError('Not an approved public text route')
    return 'feeds/text/'+(route.strip('/')+'/index.md' if route!='/' else 'index.md')

def approved_media(folder,config):
    if not config.exists():return []
    if config.is_symlink() or config.stat().st_size>100_000:raise ValueError('Unsafe media registry')
    obj=json.loads(config.read_text(encoding='utf-8-sig'))
    if not isinstance(obj,dict) or set(obj)!={'assets'}:raise ValueError('Invalid media registry')
    rows=obj['assets']
    if not isinstance(rows,list) or len(rows)>30:raise ValueError('Invalid media registry')
    out=[];seen=set()
    for r in rows:
        if not isinstance(r,dict) or r.get('approved') is not True:continue
        if set(r)!={'approved','path','title','usage'}:raise ValueError('Unexpected media fields')
        path=r['path'];title=r['title'];usage=r['usage']
        if not isinstance(path,str) or not re.fullmatch(r'/images/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:png|jpg|jpeg|webp|avif)',path,re.I):raise ValueError('Invalid approved raster asset path')
        if not all(isinstance(x,str) and 0<len(x.strip())<=500 and not any(ord(c)<32 for c in x) for x in (title,usage)):raise ValueError('Incomplete media attribution or usage statement')
        f=folder/path[1:];real=f.resolve()
        if folder.resolve() not in real.parents or f.is_symlink() or not f.is_file() or not 0<f.stat().st_size<=20_000_000 or path in seen:raise ValueError('Invalid or duplicate approved media asset')
        seen.add(path);out.append({'title':title,'url':'https://bakerlooms.com'+path,'usage':usage,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
    return out

def generate(folder,build,config):
    pages=build.scan(folder);selected=[(u,r,p) for u,(r,p) in sorted(pages.items()) if text_eligible(r)]
    if len(selected)>MAX_PAGES:raise ValueError('Public text page limit; review before expansion')
    root=folder/'feeds/text';root.mkdir(parents=True,exist_ok=True)
    # Build directory is fresh in guarded publication. Delete only our own prior generated index.md paths on repeat.
    for old in root.rglob('index.md'):
        if old.is_symlink() or root.resolve() not in old.resolve().parents:raise ValueError('Unsafe generated text path')
        old.unlink()
    entries=[]
    for url,route,p in selected:
        if not p.text:continue
        rel=text_path(route);target=folder/rel;target.parent.mkdir(parents=True,exist_ok=True)
        content='# '+md(p.title)+'\n\nCanonical HTML: '+url+'\n\n'+md(p.description)+'\n\n'+'\n\n'.join(md(x) for x in p.text)+'\n'
        if len(content.encode('utf-8'))>MAX_TEXT:raise ValueError('Public text content exceeds bound')
        target.write_bytes(content.encode('utf-8'));entries.append({'canonical':url,'markdown':build.ORIGIN+'/'+rel,'source_sha256':build.page_hash(p)})
    (root/'index.json').write_text(json.dumps({'purpose':'Text representations of public pages; canonical HTML is authoritative','pages':entries},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    media=approved_media(folder,config)
    (folder/'feeds/media.json').write_text(json.dumps({'brand':'Bakerlooms','assets':media},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Atom only when published articles have genuine dates; no invented lastmod or freshness.
    articles=[]
    for u,(r,p) in sorted(pages.items()):
        if not re.fullmatch(r'/articles/[a-z0-9-]+/',r):continue
        for s in p.schemas:
            if s.get('@type')!='BlogPosting' or not s.get('datePublished'):continue
            try:
                date=datetime.fromisoformat(s.get('dateModified') or s['datePublished']);date=date.replace(tzinfo=timezone.utc) if date.tzinfo is None else date.astimezone(timezone.utc)
            except (ValueError,TypeError):raise ValueError('Invalid editorial date') from None
            articles.append((date,u,s))
    atom=folder/'atom.xml'
    if articles:
        def tag(k):return '{'+ATOM+'}'+k
        def add(e,k,v):ET.SubElement(e,tag(k)).text=v
        # Use an explicit prefix to avoid changing the existing sitemap namespace registry.
        ET.register_namespace('atom',ATOM);feed=ET.Element(tag('feed'));add(feed,'id',build.ORIGIN+'/articles/');add(feed,'title','Bakerlooms Tea Journal');add(feed,'updated',max(x[0] for x in articles).isoformat());ET.SubElement(feed,tag('link'),rel='self',href=build.ORIGIN+'/atom.xml');ET.SubElement(feed,tag('link'),href=build.ORIGIN+'/articles/');add(ET.SubElement(feed,tag('author')),'name','Bakerlooms')
        for date,u,s in sorted(articles,key=lambda x:(x[0],x[1]),reverse=True):
            entry=ET.SubElement(feed,tag('entry'));add(entry,'id',u);add(entry,'title',s.get('headline') or u);add(entry,'updated',date.isoformat());add(entry,'summary',s.get('description',''));ET.SubElement(entry,tag('link'),href=u)
        ET.ElementTree(feed).write(atom,encoding='utf-8',xml_declaration=True)
    else:atom.unlink(missing_ok=True)
    llms=folder/'llms.txt';s=llms.read_text(encoding='utf-8');marker='\n## Additional public representations\n';s=s.split(marker,1)[0].rstrip()+marker+'- [Public Markdown directory]('+build.ORIGIN+'/feeds/text/index.json)\n- [Approved brand media directory]('+build.ORIGIN+'/feeds/media.json)\n'
    if articles:s+='- [Tea journal Atom]('+build.ORIGIN+'/atom.xml)\n'
    llms.write_text(s,encoding='utf-8');return len(entries),len(media),len(articles)
