"""Generate discovery representations from actual built public HTML, not drafts or database records."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from email.utils import format_datetime
from datetime import datetime, timezone
import hashlib, importlib.util, json, re, sys, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
ORIGIN='https://bakerlooms.com'
S='http://www.sitemaps.org/schemas/sitemap/0.9'
I='http://www.google.com/schemas/sitemap-image/1.1'
ET.register_namespace('',S);ET.register_namespace('image',I)
PUBLIC=re.compile(r'^/(?:about/(?:facts/)?|tea/(?:[a-z0-9-]+/)?|articles/(?:[a-z0-9-]+/)*|contact/|bulk-order/|policies/(?:[a-z0-9-]+/)?)?$')
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.canon=[];self.noindex=False;self.title='';self.description='';self.main=False;self.text=[];self.capture=None;self.buffer=[];self.schemas=[];self.ignore=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='link' and 'canonical' in a.get('rel','').lower().split():self.canon.append(a.get('href',''))
        if tag=='meta':
            if a.get('name','').lower() in ('robots','googlebot','bingbot') and re.search(r'\b(?:noindex|none)\b',a.get('content',''),re.I):self.noindex=True
            if a.get('name','').lower()=='description':self.description=a.get('content','')
        if tag=='main':self.main=True
        if tag=='title' or (tag=='script' and a.get('type')=='application/ld+json'):self.capture=tag;self.buffer=[]
        if tag in ('script','style','template','noscript'):self.ignore=tag
    def handle_endtag(self,tag):
        if tag==self.capture:
            value=''.join(self.buffer)
            if tag=='title':self.title=value
            else:self.schemas.append(json.loads(value))
            self.capture=None;self.buffer=[]
        if tag==self.ignore:self.ignore=None
        if tag=='main':self.main=False
    def handle_data(self,text):
        if self.capture:self.buffer.append(text)
        if self.main and not self.ignore and text.strip():self.text.append(' '.join(text.split()))
def parse(html):p=Page();p.feed(html);p.close();return p
def route_ok(path):return (bool(PUBLIC.fullmatch(path)) and path not in ('/contact/sent/','/cart/','/404/')) or bool(re.fullmatch(r'/(?:hi|ml)/(?:about/(?:facts/)?|articles/(?:[a-z0-9-]+/)?)',path))
def page_hash(p):return hashlib.sha256(json.dumps([p.title,p.description,p.text,p.schemas],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def scan(folder):
    result={}
    for f in sorted(folder.rglob('index.html')):
        route='/'+'/'.join(f.relative_to(folder).parts[:-1]);route=route.rstrip('/')+'/'
        if not route_ok(route):continue
        p=parse(f.read_text(encoding='utf-8'))
        if p.noindex:continue
        if p.canon!=[ORIGIN+route] and p.canon!=[ORIGIN+route.rstrip('/')]:raise ValueError('Missing or inconsistent canonical: '+route)
        if not p.title.strip() or not p.description.strip():raise ValueError('Missing public metadata: '+route)
        url=p.canon[0];result[url]=(route,p)
    if ORIGIN+'/' not in result:raise ValueError('Homepage missing from public index')
    return result
def write_xml(folder,name,root):ET.ElementTree(root).write(folder/name,encoding='utf-8',xml_declaration=True)
def urlset(rows):
    root=ET.Element('{'+S+'}urlset')
    for url,images in rows:
        row=ET.SubElement(root,'{'+S+'}url');ET.SubElement(row,'{'+S+'}loc').text=url
        for image in images:ET.SubElement(ET.SubElement(row,'{'+I+'}image'),'{'+I+'}loc').text=image
    return root
def images_for(p,folder):
    found=set()
    for s in p.schemas:
        if s.get('@type') not in ('Product','BlogPosting'):continue
        images=s.get('image',[]);images=[images] if isinstance(images,str) else images
        for img in images:
            if not isinstance(img,str):continue
            u=urlsplit(img)
            if u.scheme=='https' and u.netloc=='bakerlooms.com' and not u.query and not u.fragment and '..' not in u.path and re.fullmatch(r'/(?:images|_astro)/[a-zA-Z0-9_./-]+\.(?:avif|webp|png|jpe?g|svg)',u.path,re.I) and (folder/u.path.lstrip('/')).is_file():found.add(img)
    return sorted(found)
def generate(folder):
    pages=scan(folder);groups={k:[] for k in ('pages','products','articles','images')};catalog=[];articles=[];brand=None
    for url,(route,p) in pages.items():
        kind='products' if route.startswith('/tea/') and route!='/tea/' else 'articles' if route.startswith('/articles/') and route!='/articles/' else 'pages'
        groups[kind].append((url,[]));imgs=images_for(p,folder)
        if imgs:groups['images'].append((url,imgs))
        for s in p.schemas:
            if s.get('@type')=='Product' and kind=='products':
                # Strict projection; no live stock, price, hidden inventory, or arbitrary private fields.
                catalog.append({k:s[k] for k in ('name','sku','description','weight','countryOfOrigin','additionalProperty') if k in s}|{'url':url,'images':imgs,'onlinePurchaseStatus':'not advertised'})
            if s.get('@type')=='BlogPosting' and kind=='articles':articles.append((url,s))
            if route=='/' and isinstance(s.get('@graph'),list):
                for e in s['@graph']:
                    if e.get('@type')=='Organization':brand={k:e[k] for k in ('name','legalName','url','address','contactPoint','sameAs') if k in e}
    index=ET.Element('{'+S+'}sitemapindex')
    for group,rows in groups.items():
        name=f'sitemap-{group}.xml';write_xml(folder,name,urlset(rows))
        if rows:ET.SubElement(ET.SubElement(index,'{'+S+'}sitemap'),'{'+S+'}loc').text=ORIGIN+'/'+name
    write_xml(folder,'sitemap-index.xml',index)
    # Keep the previously generated sitemap URL valid and remove stale generated extra sitemap files.
    for f in folder.glob('sitemap-[0-9]*.xml'):
        if f.name!='sitemap-0.xml':f.unlink()
    write_xml(folder,'sitemap-0.xml',urlset([(url,[]) for url in pages]))
    rss=ET.Element('rss',version='2.0');ch=ET.SubElement(rss,'channel')
    for k,v in [('title','Bakerlooms Tea Journal'),('link',ORIGIN+'/articles/'),('description','Published Bakerlooms tea articles'),('language','en')]:ET.SubElement(ch,k).text=v
    for url,s in sorted(articles,key=lambda x:(x[1].get('datePublished',''),x[0]),reverse=True):
        item=ET.SubElement(ch,'item')
        for k,v in [('title',s.get('headline','')),('link',url),('guid',url),('description',s.get('description',''))]:ET.SubElement(item,k).text=v
        if s.get('datePublished'):
            ET.SubElement(item,'pubDate').text=format_datetime(datetime.fromisoformat(s['datePublished']).replace(tzinfo=timezone.utc))
    write_xml(folder,'rss.xml',rss)
    feeds=folder/'feeds';feeds.mkdir(exist_ok=True)
    for name,data in [('products',{'catalog':catalog,'commerceEnabled':False}),('brand',brand or {})]:
        (feeds/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Only an index of public HTML; not a purported ranking mechanism or training license.
    lines=['# Bakerlooms','','> Official Bakerlooms website and public tea information.','','## Public pages']
    for url,(_,p) in pages.items():lines.append('- ['+re.sub(r'[\[\]\r\n]',' ',p.title)+']('+url+')')
    lines+=['','## Machine-readable public information','- [Product catalog]('+ORIGIN+'/feeds/products.json)','- [Brand facts]('+ORIGIN+'/feeds/brand.json)','- [Tea journal RSS]('+ORIGIN+'/rss.xml)']
    (folder/'llms.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return {url:page_hash(p) for url,(_,p) in pages.items()}
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('localized',ROOT/'tools/bakerlooms-localized-publication.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    print('Reviewed localized pages: '+str(m.publish(ROOT/'dist/client',ROOT/'src/content/translations',sys.modules[__name__])))
    data=generate(ROOT/'dist/client')
    spec=importlib.util.spec_from_file_location('resources',ROOT/'tools/bakerlooms-discovery-public-resources.py');resources=importlib.util.module_from_spec(spec);spec.loader.exec_module(resources)
    counts=resources.generate(ROOT/'dist/client',sys.modules[__name__],ROOT/'src/content/brand-media.json')
    spec=importlib.util.spec_from_file_location('csp_build',ROOT/'tools/bakerlooms-csp-build.py');csp=importlib.util.module_from_spec(spec);spec.loader.exec_module(csp)
    csp.prepare(ROOT/'dist/client')
    print(f'Discovery output validated: {len(data)} public URLs; {counts[0]} Markdown pages; {counts[1]} approved media; {counts[2]} Atom entries; commercial feeds withheld.')
