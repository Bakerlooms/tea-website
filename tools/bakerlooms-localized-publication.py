"""Publish explicitly approved informational translations, never commerce or forms."""
import html,json,re
from pathlib import Path
LANGS={'hi':'हिन्दी','ml':'മലയാളം'}
INFO=re.compile(r'^/(?:about/(?:facts/)?|articles/(?:[a-z0-9-]+/)?)$')

def eligible(route):return bool(INFO.fullmatch(route))
def esc(v):return html.escape(v,quote=True)
def text(v,limit):return isinstance(v,str) and 0<len(v.strip())<=limit and not any(ord(c)<32 and c not in '\n\t\r' for c in v)
def publish(folder,records,build):
    pages=build.scan(folder); approved={}; seen=set()
    if not records.exists():return 0
    if records.is_symlink():raise ValueError('Unsafe translation directory')
    for f in sorted(records.glob('*.json')):
        if f.is_symlink() or f.stat().st_size>1000000:raise ValueError('Unsafe translation record')
        r=json.loads(f.read_text(encoding='utf-8-sig'))
        if r.get('publish') is not True:continue
        url=r.get('sourceUrl');lang=r.get('language');key=(url,lang)
        if lang not in LANGS or url not in pages or key in seen:raise ValueError('Invalid or duplicate approved translation')
        seen.add(key);route,p=pages[url]
        if not eligible(route) or r.get('sourceHash')!=build.page_hash(p):raise ValueError('Approved translation source changed or ineligible; unpublish or review again')
        title=r.get('title');desc=r.get('description');body=r.get('paragraphs')
        if not text(title,200) or not text(desc,500) or not isinstance(body,list) or not body or len(body)>300 or not all(text(x,10000) for x in body):raise ValueError('Incomplete approved translation')
        if r.get('reviewed') is not True:raise ValueError('Owner review required')
        approved.setdefault(route,{})[lang]=(title,desc,body)
    for route,translations in approved.items():
        urls={'en':build.ORIGIN+route,**{lang:build.ORIGIN+'/'+lang+route for lang in translations}}
        alternate=''.join(f'<link rel="alternate" hreflang="{k}" href="{esc(v)}">' for k,v in urls.items())+f'<link rel="alternate" hreflang="x-default" href="{esc(urls["en"])}">'
        nav='<nav aria-label="Language" data-bakerlooms-language-links style="padding:1rem;display:flex;gap:1rem;flex-wrap:wrap">'+''.join(f'<a lang="{k}" hreflang="{k}" href="{esc(v)}">{esc(LANGS.get(k,"English"))}</a>' for k,v in urls.items())+'</nav>'
        source=folder/route.strip('/')/'index.html';raw=source.read_text(encoding='utf-8')
        if raw.count('</head>')!=1 or raw.count('</body>')!=1 or 'data-bakerlooms-language-links' in raw:raise ValueError('Expected fresh English build')
        source.write_text(raw.replace('</head>',alternate+'</head>').replace('</body>',nav+'</body>'),encoding='utf-8')
        for lang,(title,desc,body) in translations.items():
            dest=folder/lang/route.strip('/')/'index.html'
            if dest.exists():raise ValueError('Localized path collision')
            dest.parent.mkdir(parents=True,exist_ok=True)
            graph={'@context':'https://schema.org','@type':'WebPage','url':urls[lang],'name':title,'description':desc,'inLanguage':lang,'isPartOf':{'@id':build.ORIGIN+'/#website'}}
            js=json.dumps(graph,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
            labels={'hi':('परिचय','चाय पत्रिका','संपर्क (English)'), 'ml':('ഞങ്ങളെക്കുറിച്ച്','ചായ ജേർണൽ','ബന്ധപ്പെടുക (English)')}[lang]
            destinations=['/about/','/articles/','/contact/']
            local_nav='<nav aria-label="Site" style="padding:1rem;display:flex;gap:1rem;flex-wrap:wrap">'+''.join(f'<a href="{esc(build.ORIGIN+("/"+lang if lang in approved.get(r,{}) else "")+r)}">{esc(label if lang in approved.get(r,{}) or r=="/contact/" else label+" (English)")}</a>' for r,label in zip(destinations,labels))+'</nav>'
            paragraphs=''.join('<p>'+esc(x)+'</p>' for x in body)
            dest.write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{esc(urls[lang])}">{alternate}<script type="application/ld+json">{js}</script></head><body>{nav}{local_nav}<main style="max-width:48rem;margin:auto;padding:1.5rem;line-height:1.75"><h1>{esc(title)}</h1>{paragraphs}</main></body></html>',encoding='utf-8')
    return sum(map(len,approved.values()))
