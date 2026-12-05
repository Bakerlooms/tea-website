"""Private local-only business console. No data is written to Git or sent to analytics."""
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs
import html, json, subprocess, secrets, webbrowser
ROOT=Path(__file__).resolve().parent.parent
TOKEN=secrets.token_urlsafe(32)
PREFIX='/'+TOKEN+'/'

def query(sql):
    pkg=ROOT/'node_modules/wrangler/package.json'
    b=json.loads(pkg.read_text(encoding='utf-8'))['bin']; cli=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    r=subprocess.run(['node',str(cli),'d1','execute','DB','--remote','--command',sql,'--json'],cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=60)
    if r.returncode:raise RuntimeError('Database query unavailable. Check Wrangler login and schema.')
    d=json.loads(r.stdout)
    if not d or not d[0].get('success'):raise RuntimeError('Database query not confirmed.')
    return d[0]['results']

def esc(s):return html.escape('' if s is None else str(s),quote=True)
def table(rows):
    if not rows:return '<p>No matching records.</p>'
    keys=list(rows[0]);return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(k.replace('_',' '))+'</th>' for k in keys)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(row.get(k))+'</td>' for k in keys)+'</tr>' for row in rows)+'</tbody></table></div>'

def page(view,term=''):
    links=[('','Overview'),('orders','Orders'),('contacts','Customer enquiries'),('bulk','Bulk order enquiries'),('pending','Unsent notifications')]
    menu=' '.join(f'<a href="{PREFIX}{k}">{v}</a>' for k,v in links)
    title=dict(links).get(view,'Order search')
    form=f'<form method="post" action="{PREFIX}search"><label>Find order by name, email, phone, pincode or order reference <input name="term" required maxlength="120" value="{esc(term)}"></label> <button>Search</button></form>'
    try:
        if view=='':
            data=query("SELECT COUNT(*) AS total_enquiries, COALESCE(SUM(source='bulk-order'),0) AS bulk_enquiries, COALESCE(SUM(emailed=0),0) AS unsent FROM contact_messages")
            result=table(data)
            try:result+=table(query('SELECT COUNT(*) AS orders FROM orders'))
            except Exception:result+='<p>Order tables not yet available.</p>'
            result+='<h2>Analytics services (setup pending)</h2><p>These links open the provider dashboards; they do not imply tracking is active.</p><p><a href="https://analytics.google.com/">Google Analytics</a> · <a href="https://clarity.microsoft.com/">Clarity</a> · <a href="https://search.google.com/search-console/">Search Console</a> · <a href="https://www.bing.com/webmasters/">Bing Webmaster Tools</a></p>'
        elif view=='orders':result=table(query('SELECT order_number,status,payment_provider,grand_total_paise,created_at,items_summary FROM order_lookup ORDER BY created_at DESC LIMIT 100'))
        elif view in ('contacts','bulk','pending'):
            where={'contacts':"COALESCE(source,'') <> 'bulk-order'",'bulk':"source='bulk-order'",'pending':'emailed=0'}[view]
            result=table(query('SELECT id,created_at,name,email,phone,subject,message,status,emailed FROM contact_messages WHERE '+where+' ORDER BY id DESC LIMIT 100'))
        elif view=='search':
            if not term or len(term)>120 or any(ord(c)<32 for c in term):raise ValueError('Invalid search')
            lit="'"+term.lower().replace("'","''")+"'"
            where=' OR '.join(f'instr(lower(COALESCE({col},\'\')),{lit})>0' for col in ('order_number','customer_name','customer_email','customer_phone','ship_pincode'))
            result=table(query('SELECT * FROM order_lookup WHERE '+where+' ORDER BY created_at DESC LIMIT 100'))
        else:result='<p>Unknown section.</p>'
    except Exception:result='<p>Data unavailable. Check the local Wrangler authentication and database schema. No records were modified.</p>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Bakerlooms private business console</title><style>body{{font:16px system-ui;color:#183529;background:#faf9f5;margin:0;padding:2rem}}nav{{display:flex;gap:1rem;flex-wrap:wrap;margin:1rem 0}}a{{color:#07583e}}input,button{{font:inherit;padding:.5rem;border:1px solid #9daaa3;border-radius:.35rem}}button{{background:#183529;color:white}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;border-bottom:1px solid #ddd;padding:.6rem;white-space:pre-wrap;vertical-align:top;max-width:30rem;overflow-wrap:anywhere}}th{{background:#eceee9}}form{{margin:1rem 0}}</style></head><body><h1>Bakerlooms business console</h1><p>Private, read-only live database view. Latest 100 records per list. Close the console window when finished.</p><nav>{menu}<a href="http://127.0.0.1:4321/keystatic">Keystatic content editor (start editor first)</a></nav>{form}<h2>{esc(title)}</h2>{result}</body></html>'''

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}' and self.path.startswith(PREFIX)
    def send(self,body,status=200):
        data=body.encode('utf-8');self.send_response(status)
        for k,v in {'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}.items():self.send_header(k,v)
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.allowed():return self.send('Not found',404)
        view=self.path[len(PREFIX):]
        if view not in ('','orders','contacts','bulk','pending'):return self.send('Not found',404)
        self.send(page(view))
    def do_POST(self):
        origin=f'http://127.0.0.1:{self.server.server_port}'
        if not self.allowed() or self.path!=PREFIX+'search' or self.headers.get('Origin') != origin:return self.send('Not found',404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=2048:raise ValueError()
            term=parse_qs(self.rfile.read(size).decode('utf-8')).get('term',[''])[0].strip()
        except Exception:return self.send('Invalid search',400)
        self.send(page('search',term))

if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        webbrowser.open(f'http://127.0.0.1:{server.server_port}'+PREFIX)
        print('Private business console opened. Press Ctrl+C to close. Do not share the local console URL.',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
