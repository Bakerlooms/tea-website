"""Public HTML inventory for CSP review. Does not collect visitor data or change headers."""
from html.parser import HTMLParser
from urllib.parse import urlsplit
from pathlib import Path
import importlib.util, json
ROOT=Path(__file__).resolve().parent.parent
PATHS=('/','/about/','/contact/','/tea/bakerlooms-ctc-250g/')
class Inventory(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.inline=0;self.external=0;self.handlers=0;self.js_urls=0;self.origins=set();self.active=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        self.handlers+=sum(k.startswith('on') and len(k)>2 for k,_ in attrs)
        self.js_urls+=sum(k in ('href','src','action','formaction') and (v or '').strip().lower().startswith('javascript:') for k,v in attrs)
        if tag!='script':return
        typ=(d.get('type') or '').strip().lower().split(';')[0]
        if typ not in ('','module','importmap','speculationrules','text/javascript','application/javascript','text/ecmascript','application/ecmascript'):return
        if d.get('src'):
            self.external+=1;u=urlsplit(d['src']);self.origins.add('external' if u.netloc and u.netloc!='bakerlooms.com' else 'same-origin')
        else:self.inline+=1
    def result(self):return {'inline_active_script_tags':self.inline,'external_active_script_tags':self.external,'inline_event_handlers':self.handlers,'javascript_urls':self.js_urls,'script_origin_categories':sorted(self.origins)}
def inspect(html):
    p=Inventory();p.feed(html);return p.result()
def main():
    s=importlib.util.spec_from_file_location('production',ROOT/'tools/bakerlooms-production-infrastructure-update.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
    out={}
    for path in PATHS:
        code,html,_=p.curl('https://bakerlooms.com'+path)
        if code!=200:raise RuntimeError('Public HTML review failed at '+path)
        out[path]=inspect(html);print(path,json.dumps(out[path],sort_keys=True))
    print('Static HTML inventory only; dynamically loaded resources, consent states, provider flows and browser CSP violations require separate testing. No CSP enforcement change.')
    return out
if __name__=='__main__':main()
