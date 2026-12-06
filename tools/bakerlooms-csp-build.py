"""Build-time static CSP preparation; hashes are report-only, not an enforcement trust decision."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,base64,re
ACTIVE={'','module','importmap','speculationrules','text/javascript','application/javascript','text/ecmascript','application/ecmascript'}
class Inventory(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=False);self.hashes=set();self.handlers=0;self.js_urls=0;self.script=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs);self.handlers+=sum(k.startswith('on') and len(k)>2 for k,v in attrs)
        self.js_urls+=sum(k in ('href','src','action','formaction') and re.sub(r'[\x00-\x20]','',v or '').lower().startswith('javascript:') for k,v in attrs)
        if tag=='script' and 'src' not in d and (d.get('type') or '').strip().lower().split(';')[0] in ACTIVE:self.script=[]
    def handle_data(self,text):
        if self.script is not None:self.script.append(text)
    def handle_endtag(self,tag):
        if tag=='script' and self.script is not None:
            data=''.join(self.script).encode('utf-8');self.hashes.add("'sha256-"+base64.b64encode(hashlib.sha256(data).digest()).decode('ascii')+"'");self.script=None

def inspect(html):
    p=Inventory();p.feed(html);p.close();return p

def prepare(folder):
    folder=Path(folder);headers=folder/'_headers';text=headers.read_text(encoding='utf-8');hashes=set();count=0
    for f in sorted(folder.rglob('*.html')):
        if f.is_symlink():raise RuntimeError('Unexpected linked HTML asset')
        p=inspect(f.read_text(encoding='utf-8'));count+=1;hashes.update(p.hashes)
        if p.handlers or p.js_urls:raise RuntimeError('Inline event handlers or javascript URLs require source review: '+f.relative_to(folder).as_posix())
    if not count:raise RuntimeError('No generated HTML for CSP preparation')
    lines=text.splitlines();matched=[i for i,s in enumerate(lines) if s.strip().startswith('Content-Security-Policy-Report-Only:')]
    if len(matched)!=1:raise RuntimeError('Expected exactly one reviewed report-only policy')
    i=matched[0];old=lines[i];m=re.search(r'(?<=script-src )[^;]+',old)
    if not m:raise RuntimeError('Missing report-only script-src')
    candidate=old[:m.end()]+' '+' '.join(sorted(hashes))+old[m.end():] if hashes else old
    # Cloudflare limits each _headers line to 2,000 characters. Never truncate a policy.
    if len(candidate.encode('utf-8'))<=2000:lines[i]=candidate;mode='hashes included'
    else:mode='hash budget exceeded; original report-only policy retained'
    if any(len(s.encode('utf-8'))>2000 for s in lines):raise RuntimeError('Cloudflare static header line exceeds limit')
    headers.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'CSP inventory: {count} HTML assets; {len(hashes)} inline script hashes; {mode}; full script policy remains report-only.')
    return count,len(hashes),mode
