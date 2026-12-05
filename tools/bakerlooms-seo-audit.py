"""Read-only static output SEO/accessibility audit. Reports findings, not guarantees."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import json, sys
ROOT=Path(__file__).resolve().parent.parent
ROUTES=('index.html','about/index.html','tea/index.html','tea/bakerlooms-ctc-250g/index.html','articles/index.html','contact/index.html','bulk-order/index.html','policies/privacy/index.html','policies/terms/index.html','policies/shipping/index.html','policies/refunds/index.html')
class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.title='';self.in_title=False;self.descriptions=[];self.canonicals=[];self.h1=0;self.missing_alt=0;self.lang='';self.ids=set();self.duplicate_ids=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='html':self.lang=a.get('lang','')
        if tag=='title':self.in_title=True
        if tag=='h1':self.h1+=1
        if tag=='meta' and a.get('name','').lower()=='description':self.descriptions.append(a.get('content',''))
        if tag=='link' and 'canonical' in a.get('rel','').lower().split():self.canonicals.append(a.get('href',''))
        if tag=='img' and 'alt' not in a:self.missing_alt+=1
        if a.get('id'):
            if a['id'] in self.ids:self.duplicate_ids+=1
            self.ids.add(a['id'])
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
    def handle_data(self,s):
        if self.in_title:self.title+=s

def findings(source):
    p=Page();p.feed(source);result=[]
    if not p.lang:result.append('HTML language missing')
    if not p.title.strip():result.append('Title missing')
    if len(p.descriptions)!=1 or not p.descriptions[0].strip():result.append('Description missing or duplicated')
    if len(p.canonicals)!=1 or urlsplit(p.canonicals[0]).scheme!='https' or not urlsplit(p.canonicals[0]).netloc:result.append('Absolute HTTPS canonical missing or duplicated')
    if p.h1!=1:result.append('H1 count '+str(p.h1))
    if p.missing_alt:result.append('Images without alt attribute '+str(p.missing_alt))
    if p.duplicate_ids:result.append('Duplicate HTML IDs '+str(p.duplicate_ids))
    return result

def audit(folder):
    folder=Path(folder);out=[]
    for route in ROUTES:
        p=folder/route
        out.append({'route':route,'findings':findings(p.read_text(encoding='utf-8')) if p.is_file() else ['Built page missing']})
    return out
if __name__=='__main__':
    folder=ROOT/'dist/client';print(json.dumps(audit(folder),indent=2));print('Static checks only; not a WCAG or search ranking certification.')
