"""Private local business console. Live D1 via authenticated Wrangler; never publish this server."""
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs
from datetime import datetime, date, timedelta, timezone
import csv, html, io, json, subprocess, secrets, webbrowser, re, importlib.util
ROOT=Path(__file__).resolve().parent.parent
PREFIX='/'+secrets.token_urlsafe(32)+'/'
IST=timezone(timedelta(hours=5,minutes=30),'IST')
STATES=('new','read','replied','closed')
VIEWS={'contacts':'Customer enquiries','bulk':'Bulk order enquiries','pending':'Unsent notifications','orders':'Orders'}
LIMIT=50

def analytics_page(days=None):
    spec=importlib.util.spec_from_file_location("analytics_reports",ROOT/"tools/bakerlooms-analytics-reporting.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.page(PREFIX,days)

def query(sql):
    pkg=ROOT/'node_modules/wrangler/package.json'
    b=json.loads(pkg.read_text(encoding='utf-8'))['bin']; cli=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    r=subprocess.run(['node',str(cli),'d1','execute','DB','--remote','--command',sql,'--json'],cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=90)
    if r.returncode:raise RuntimeError('Database query unavailable.')
    d=json.loads(r.stdout)
    if not d or not d[0].get('success'):raise RuntimeError('Database query not confirmed.')
    return d[0]['results']

def esc(s):return html.escape('' if s is None else str(s),quote=True)
def lit(s):return "'"+s.replace("'","''")+"'"
def timestamp(s):
    if not s:return ''
    try:
        d=datetime.fromisoformat(str(s).replace('Z','+00:00'))
        if d.tzinfo is None:d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(IST).strftime('%d %b %Y, %I:%M:%S %p IST')
    except (ValueError,OverflowError):return str(s)+' (unparsed source time)'
def date_bound(s,end=False):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):raise ValueError('Invalid date')
    d=date.fromisoformat(s)+(timedelta(days=1) if end else timedelta())
    return datetime.combine(d,datetime.min.time(),IST).astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
def filters(view,p):
    if view not in VIEWS:raise ValueError('Unknown list')
    term=p.get('term','').strip(); start=p.get('start',''); end=p.get('end',''); state=p.get('state',''); number=p.get('page','1')
    if len(term)>120 or any(ord(c)<32 for c in term):raise ValueError('Invalid search')
    if state and (state not in STATES or view=='orders'):raise ValueError('Invalid status')
    if not re.fullmatch(r'[1-9]\d{0,3}',number):raise ValueError('Invalid page')
    page=int(number); parts=[]
    if view=='contacts':parts.append("COALESCE(source,'') <> 'bulk-order'")
    if view=='bulk':parts.append("source='bulk-order'")
    if view=='pending':parts.append('emailed=0')
    if start:parts.append('datetime(created_at)>='+lit(date_bound(start)))
    if end:parts.append('datetime(created_at)<'+lit(date_bound(end,True)))
    if start and end and start>end:raise ValueError('Start date after end date')
    if state:parts.append('status='+lit(state))
    if term:
        cols=('order_number','customer_name','customer_email','customer_phone','ship_pincode') if view=='orders' else ('CAST(id AS TEXT)','name','email','phone','subject','message')
        parts.append('('+' OR '.join(f'instr(lower(COALESCE({c},\'\')),{lit(term.lower())})>0' for c in cols)+')')
    return (' WHERE '+' AND '.join(parts) if parts else ''),page

def list_sql(view,p,export=False):
    where,page=filters(view,p)
    if view=='orders':
        cols='order_number,status,payment_provider,grand_total_paise,created_at,items_summary'; table='order_lookup'; sort='created_at DESC,order_number DESC'
    else:
        cols='id,created_at,source,name,email,phone,subject,message,status,turnstile,emailed,emailed_at'; table='contact_messages'; sort='id DESC'
    return 'SELECT '+cols+' FROM '+table+where+' ORDER BY '+sort+(' LIMIT 1001' if export else f' LIMIT {LIMIT+1} OFFSET {(page-1)*LIMIT}')
def display(key,value):
    if key.endswith('_at'):return timestamp(value)
    if key=='emailed':return 'Sent (recorded)' if value==1 else 'Not sent'
    if key.endswith('_paise') and isinstance(value,int):return f'INR {value/100:,.2f}'
    return '' if value is None else str(value)
def table(rows,detail=False):
    if not rows:return '<p>No matching records.</p>'
    keys=list(rows[0]); parts=['<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(k.replace('_',' '))+'</th>' for k in keys)+'</tr></thead><tbody>']
    for row in rows:
        cells=[]
        for k in keys:
            val=display(k,row.get(k))
            if k=='message' and not detail and len(val)>180:val=val[:180]+'…'
            content=esc(val)
            if k=='id' and not detail and isinstance(row.get(k),int):content=f'<a href="{PREFIX}detail/{row[k]}">#{row[k]}</a>'
            if k=='order_number' and not detail and re.fullmatch(r'BL-[2-9A-HJ-NP-Z]{10}',val):content=f'<a href="{PREFIX}order/{val}">{esc(val)}</a>'
            cells.append('<td>'+content+'</td>')
        parts.append('<tr>'+''.join(cells)+'</tr>')
    return ''.join(parts)+'</tbody></table></div>'
def hidden(k,v):return f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">'
def filter_form(view,p):
    options='<option value="">All statuses</option>'+''.join(f'<option value="{s}"'+(' selected' if p.get('state')==s else '')+'>'+s.title()+'</option>' for s in STATES)
    return f'<form method="post" action="{PREFIX}filter/{view}"><label>Search <input name="term" maxlength="120" value="{esc(p.get("term",""))}"></label> <label>From (IST) <input type="date" name="start" value="{esc(p.get("start",""))}"></label> <label>Through (IST) <input type="date" name="end" value="{esc(p.get("end",""))}"></label> '+(f'<label>Status <select name="state">{options}</select></label> ' if view!='orders' else '')+f'<button>Apply filters</button> <a href="{PREFIX}{view}">Clear</a></form>'
def nav_form(view,p,num,label,export=False):
    action=('export/' if export else 'filter/')+view
    return f'<form class="inline" method="post" action="{PREFIX}{action}">'+''.join(hidden(k,p.get(k,'')) for k in ('term','start','end','state'))+hidden('page',str(num))+f'<button>{esc(label)}</button></form>'
def security_page():
    # Existing contact hashes are evidence of submitted enquiries, not visitor/session tracking.
    rows=query("SELECT substr(ip_hash,1,16) AS network_reference, COUNT(*) AS enquiries, SUM(CASE WHEN turnstile='passed' THEN 1 ELSE 0 END) AS captcha_passed, MAX(created_at) AS last_seen_at FROM contact_messages WHERE ip_hash IS NOT NULL AND ip_hash<>'' GROUP BY ip_hash ORDER BY COUNT(*) DESC, MAX(created_at) DESC LIMIT 100")
    body='<p>Existing pseudonymous enquiry network references; these are not full IP addresses or a list of all visitors. Shared IPs do not identify individuals. Showing up to 100 groups.</p>'+table(rows)
    body+=visitor_intelligence_helper().security(query,table)
    return body

def operations_page():
    # CMS source can differ from the deployed site until published; never infer units in stock from a boolean.
    rows=[]
    for p in sorted((ROOT/'src/content/products').glob('*.json')):
        d=json.loads(p.read_text(encoding='utf-8-sig'))
        if p.stem=='bakerlooms-ctc-5kg-bulk' or d.get('sku')=='BL-CTC-5KG':continue
        rows.append({'sku':d.get('sku'),'product':d.get('name'),'visibility':'Hidden' if d.get('hidden') is True else 'Listed','stock_flag':'In stock' if d.get('inStock') is True else 'Unavailable','online_ordering':'On' if d.get('onlineOrderingEnabled') is True else 'Off','configured_price':d.get('price') if d.get('price') is not None else 'Not set','max_per_order':d.get('maxQty')})
    counts=query("SELECT status, COUNT(*) AS orders FROM orders WHERE payment_provider='cashfree' AND payment_signature_ok=1 AND paid_at IS NOT NULL GROUP BY status ORDER BY status")
    return '<p class="notice">Inventory flags below are from local Keystatic content, not a live unit-count inventory. Publish reviewed CMS changes separately. Cashfree is deferred and these order counts are not a payment reconciliation or a fulfilment authorization.</p><h3>Retail catalogue readiness</h3>'+table(rows)+'<p><a href="http://127.0.0.1:4321/keystatic">Open Keystatic to edit catalogue availability</a></p><h3>Cashfree-signed order records by status</h3>'+table(counts)+'<p>Historical test orders are excluded from this view. No dispatch, stock deduction, order mutation or refund controls are enabled. Bulk enquiries do not reserve inventory.</p>'

INVENTORY_SKU='BL-CTC-250'
INVENTORY_REASONS={'count':'Physical stock count / correction','receipt':'Stock received','offline_sale':'Offline sale','damage':'Damaged or written off','other_removal':'Other stock removal'}

def inventory_current():
    rows=query("SELECT movement_id,after_units,created_at FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1")
    return rows[0] if rows else None

def inventory_save(p):
    # Same-origin, tokenized local POST handler supplies p. One conditional INSERT is atomic.
    if set(p)!={'operation','expected','reason','quantity','confirm'} or p['confirm']!='yes':raise ValueError('Invalid stock change')
    op,expected,reason,qty=p['operation'],p['expected'],p['reason'],p['quantity']
    if not re.fullmatch(r'[a-f0-9]{32}',op) or not re.fullmatch(r'0|[1-9][0-9]{0,14}',expected) or reason not in INVENTORY_REASONS or not re.fullmatch(r'0|[1-9][0-9]{0,6}',qty):raise ValueError('Invalid stock change')
    prev,n=int(expected),int(qty)
    if n>1000000 or (reason!='count' and n==0) or (prev==0 and reason!='count'):raise ValueError('First movement must be a physical count; quantities must be in range')
    existing=query('SELECT movement_id FROM inventory_movements WHERE operation_id='+lit(op))
    if existing:return 'This operation was already recorded. No duplicate movement created.'
    q=(f"INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units) "
       f"SELECT {lit(op)},'BL-CTC-250',seq,{lit(reason)},{n},units,CASE {lit(reason)} WHEN 'count' THEN {n} WHEN 'receipt' THEN units+{n} ELSE units-{n} END "
       "FROM (SELECT COALESCE((SELECT movement_id FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1),0) AS seq, "
       "COALESCE((SELECT after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1),0) AS units) "
       f"WHERE seq={prev} AND (seq>0 OR {lit(reason)}='count') AND (CASE {lit(reason)} WHEN 'count' THEN {n} WHEN 'receipt' THEN units+{n} ELSE units-{n} END) BETWEEN 0 AND 1000000 "
       f"AND NOT EXISTS(SELECT 1 FROM inventory_movements WHERE operation_id={lit(op)}) RETURNING movement_id,after_units")
    rows=query(q)
    if len(rows)==1:return 'Stock movement saved.'
    if query('SELECT movement_id FROM inventory_movements WHERE operation_id='+lit(op)):return 'This operation was already recorded. No duplicate movement created.'
    return 'No movement recorded: another change occurred or stock would fall outside the allowed range. Review the latest balance before retrying.'

def inventory_page(notice=''):
    current=inventory_current(); seq=current['movement_id'] if current else 0
    balance=str(current['after_units'])+' packets' if current else 'Not counted'
    options=''.join(f'<option value="{esc(k)}">{esc(v)}</option>' for k,v in INVENTORY_REASONS.items() if seq or k=='count')
    body=('<p class="notice">'+esc(notice)+'</p>' if notice else '')
    body+='<p class="notice">Manual physical stock only. This does not change the public catalogue availability, reserve stock, create orders or deduct paid-order quantities. Bulk enquiries do not reserve stock. Cashfree integration is pending.</p>'
    body+='<div class="grid"><div class="metric">250 g retail packets<strong>'+esc(balance)+'</strong>SKU '+INVENTORY_SKU+'</div><div class="metric">Last count or movement<strong style="font-size:1.1rem">'+esc(timestamp(current['created_at']) if current else 'None')+'</strong></div></div>'
    body+=f'<h3>Record a movement</h3><form method="post" action="{PREFIX}inventory/change">'+hidden('operation',secrets.token_hex(16))+hidden('expected',seq)+f'<label>Movement <select name="reason">{options}</select></label><label>Quantity (packets) <input name="quantity" type="number" min="0" max="1000000" step="1" required></label><label><input type="checkbox" name="confirm" value="yes" required> Confirm actual physical stock change</label><button>Record movement</button></form>'
    body+='<p>Physical count sets the total (including zero if actually counted); receipt adds packets; all removal reasons subtract packets. Correct mistakes with a fresh physical count; previous movements remain in history. Do not record a second deduction for future automated paid-order events.</p><h3>Movement history (latest 100)</h3>'
    rows=query("SELECT movement_id,created_at,reason,quantity,before_units,after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 100")
    for row in rows:row['reason']=INVENTORY_REASONS.get(row['reason'],row['reason'])
    return body+table(rows)+'<p>All times IST. No customer details in this ledger.</p>'

def discovery_page():
    import importlib.util
    spec=importlib.util.spec_from_file_location('discovery_status',ROOT/'tools/bakerlooms-discovery-status.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    spec=importlib.util.spec_from_file_location('discovery_intelligence',ROOT/'tools/bakerlooms-discovery-intelligence.py');intel=importlib.util.module_from_spec(spec);spec.loader.exec_module(intel)
    checks=[r for r in m.checks() if r['check'] not in ('Google Search Console','Bing Webmaster Tools','AI citation and referral performance')]
    return '<p>Local build and notification evidence only. No indexing, citation or traffic counts are inferred.</p>'+table(checks)+intel.report(table,query)+'<p>See docs/DISCOVERY_INTELLIGENCE.md for private report imports and read-only provider access.</p>'

def readiness_page():
    import importlib.util
    s=importlib.util.spec_from_file_location('launch_readiness',ROOT/'tools/bakerlooms-launch-readiness.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return '<p>Local configuration checks only, not production or legal approval. Missing fields are not guessed. Complete external acceptance gates before launch.</p>'+table(m.checks(ROOT),True)+'<p>See docs/CONSOLIDATED_OPERATIONS.md for the single remaining setup checklist.</p>'


def stock_helper():
    import importlib.util
    s=importlib.util.spec_from_file_location('stock_reconciliation',ROOT/'tools/bakerlooms-stock-reconciliation.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def reconciliation_page():
    r=stock_helper().summary(query)
    body='<p>Physical stock only; not available-to-promise stock. No payment-driven deductions or reservation checks.</p>'
    body+=table([r],True)+'<p>'+('Movement chain has a discontinuity; investigate privately.' if r['discontinuities'] else 'Recorded movement chain is consistent; a physical count is still required to verify actual stock.')+'</p>'
    body+=f'<form method="post" action="{PREFIX}reconciliation/export">'+hidden('confirm','yes')+'<button>Download stock history CSV (max 1,000 movements)</button></form><p>Keep exported operational records outside Git. Dates in IST.</p>'
    return body


def visitor_intelligence_helper():
    import importlib.util
    spec=importlib.util.spec_from_file_location('visitor_intelligence',ROOT/'tools/bakerlooms-visitor-intelligence.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def visitor_intelligence_page(days=7):
    return visitor_intelligence_helper().report(query,table,PREFIX,days)

def order_operations_helper():
    import importlib.util
    spec=importlib.util.spec_from_file_location('order_operations',ROOT/'tools/bakerlooms-order-operations.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def order_operations_page():
    return order_operations_helper().page(query,table)

def shell(title,body):
    menu=' '.join(f'<a href="{PREFIX}{k}">{esc(v)}</a>' for k,v in {'':'Overview',**VIEWS,'analytics':'Analytics reports','security':'Security intelligence','operations':'Operations readiness','inventory':'Inventory ledger','order-operations':'Order operations','reconciliation':'Stock reconciliation','visitor-intelligence':'Visitor & network intelligence','readiness':'Launch readiness','discovery':'Search & AI discovery'}.items())
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Bakerlooms | {esc(title)}</title><style>body{{font:16px system-ui;color:#183529;background:#faf9f5;margin:0;padding:clamp(1rem,3vw,2.5rem)}}nav{{display:flex;gap:1rem;flex-wrap:wrap;margin:1.25rem 0}}a{{color:#07583e}}input,button,select{{font:inherit;padding:.55rem;border:1px solid #9daaa3;border-radius:.35rem}}button{{background:#183529;color:white;cursor:pointer}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;border-bottom:1px solid #ddd;padding:.7rem;white-space:pre-wrap;vertical-align:top;max-width:32rem;overflow-wrap:anywhere}}th{{background:#eceee9}}form{{margin:1rem 0;display:flex;gap:.6rem;flex-wrap:wrap;align-items:end}}form.inline{{display:inline-flex;margin-right:.6rem}}label{{display:grid;gap:.25rem}}.notice{{background:#e8ede6;padding:1rem;border-radius:.5rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem}}.metric{{background:white;border:1px solid #dce1d9;padding:1rem;border-radius:.5rem}}.metric strong{{display:block;font-size:2rem}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:white;padding:1rem}}</style></head><body><h1>Bakerlooms Business Console</h1><p>Private live database • All displayed times IST (UTC+05:30) • Do not share this URL or customer data.</p><nav>{menu}<a href="http://127.0.0.1:4321/keystatic">Keystatic (start editor first)</a></nav><h2>{esc(title)}</h2>{body}</body></html>'''
def overview():
    today=datetime.now(IST).date().isoformat(); lo=date_bound(today); hi=date_bound(today,True)
    r=query("SELECT COUNT(*) AS total, COALESCE(SUM(source='bulk-order'),0) AS bulk, COALESCE(SUM(status='new'),0) AS unread, COALESCE(SUM(emailed=0),0) AS unsent, COALESCE(SUM(turnstile='passed'),0) AS captcha_passed, COALESCE(SUM(datetime(created_at)>="+lit(lo)+" AND datetime(created_at)<"+lit(hi)+"),0) AS today FROM contact_messages")[0]
    o=query("SELECT COUNT(*) AS total, COALESCE(SUM(payment_provider='razorpay-test'),0) AS sandbox FROM orders")[0]
    metrics=[('All enquiries',r['total']),('Bulk enquiries',r['bulk']),('New enquiries',r['unread']),('Not emailed',r['unsent']),('CAPTCHA passed',r['captcha_passed']),('Today (IST)',r['today']),('All orders',o['total']),('Historical sandbox orders',o['sandbox'])]
    return '<div class="grid">'+''.join(f'<div class="metric">{esc(k)}<strong>{esc(v)}</strong></div>' for k,v in metrics)+'</div><p>Counts include internal verification records. Email sending and Cashfree payments are not yet configured.</p><h3>Recent enquiries</h3>'+table(query('SELECT id,created_at,source,name,subject,status,emailed FROM contact_messages ORDER BY id DESC LIMIT 10'))+'<h3>Analytics — provider setup and reporting</h3><p><a href="https://analytics.google.com/">Google Analytics</a> · <a href="https://clarity.microsoft.com/">Clarity</a> · <a href="https://search.google.com/search-console/">Search Console</a> · <a href="https://www.bing.com/webmasters/">Bing Webmaster Tools</a></p><p>Use Analytics reports in the navigation for private aggregate reports when configured. No visitor tracking is activated by this console.</p>'
def listing(view,p):
    _,page=filters(view,p);rows=query(list_sql(view,p)); body=filter_form(view,p)+f'<p>Page {page}. Up to {LIMIT} records. Open an enquiry ID or order reference for its complete record.</p>'+table(rows[:LIMIT])
    if page>1:body+=nav_form(view,p,page-1,'Previous')
    if len(rows)>LIMIT:body+=nav_form(view,p,page+1,'Next')
    return body+nav_form(view,p,1,'Download matching CSV (max 1,000)',True)+'<p>CSV contains private customer information. Store securely outside Git; never upload to chat.</p>'
def order_detail(ref):
    if not re.fullmatch(r'BL-[2-9A-HJ-NP-Z]{10}',ref):raise ValueError('Invalid order reference')
    rows=query('SELECT * FROM order_lookup WHERE order_number='+lit(ref))
    if not rows:return '<p>Order not found.</p>'
    return table([{'field':k.replace('_',' '),'value':display(k,v)} for k,v in rows[0].items()],True)+order_operations_helper().order_details(query,table,ref)+ '<p>Read-only. Do not fulfil historical sandbox orders. Live fulfilment, reconciliation and payments remain disabled.</p>'
def get_detail(id):
    if not isinstance(id,int) or not 1<=id<=2**53-1:raise ValueError('Invalid ID')
    rows=query(f'SELECT id,created_at,source,name,email,phone,subject,message,status,turnstile,emailed,emailed_at,email_error FROM contact_messages WHERE id={id}')
    return rows[0] if rows else None
def detail(id,notice=''):
    row=get_detail(id)
    if row is None:return '<p>Enquiry not found.</p>'
    message=row.pop('message'); state=row['status']; row.pop('email_error',None)
    opts=''.join(f'<option value="{s}"'+(' selected' if s==state else '')+'>'+s.title()+'</option>' for s in STATES)
    return ('<p class="notice">'+esc(notice)+'</p>' if notice else '')+table([row],True)+'<h3>Complete message</h3><pre>'+esc(message)+f'</pre><form method="post" action="{PREFIX}status">'+hidden('id',id)+hidden('old',state)+f'<label>Enquiry status <select name="new">{opts}</select></label><label><input type="checkbox" name="confirm" value="yes" required> Confirm change</label><button>Save status</button></form><p>Status changes do not send email or modify the message.</p>'
def update_status(p):
    id=int(p.get('id','0')); old=p.get('old'); new=p.get('new')
    if not 1<=id<=2**53-1 or old not in STATES or new not in STATES or p.get('confirm')!='yes':raise ValueError('Invalid status change')
    rows=query(f'UPDATE contact_messages SET status={lit(new)} WHERE id={id} AND status={lit(old)} RETURNING id,status')
    return id, 'Status saved.' if len(rows)==1 else 'No update: record changed or no longer exists. Review current status.'
def csv_text(rows):
    if not rows:return ''
    def cell(k,v):
        s=display(k,v)
        if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')):s="'"+s
        return s
    stream=io.StringIO(newline=''); w=csv.writer(stream);keys=list(rows[0]);w.writerow([k+' (IST)' if k.endswith('_at') else k for k in keys]);w.writerows([[cell(k,r.get(k)) for k in keys] for r in rows]);return stream.getvalue()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}' and self.path.startswith(PREFIX) and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site')
    def send(self,body,status=200,download=False):
        data=body.encode('utf-8-sig' if download else 'utf-8');self.send_response(status)
        headers={'Content-Type':'text/csv; charset=utf-8' if download else 'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}
        if download:headers['Content-Disposition']='attachment; filename="bakerlooms-private-export.csv"'
        for k,v in headers.items():self.send_header(k,v)
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def safe(self,fn):
        try:fn()
        except (ValueError,OverflowError):self.send(shell('Invalid request','<p>Check filters or status values.</p>'),400)
        except Exception:self.send(shell('Data unavailable','<p>Check local Wrangler authentication and database schema. If an update was attempted, reload its detail or inventory history to verify the outcome before retrying.</p>'),503)
    def do_GET(self):
        if not self.allowed():return self.send('Not found',404)
        path=self.path[len(PREFIX):]
        def work():
            if path=='':self.send(shell('Overview',overview()))
            elif path=='inventory':self.send(shell('Inventory ledger',inventory_page()))
            elif path=='operations':self.send(shell('Operations readiness',operations_page()))
            elif path=='security':self.send(shell('Security intelligence',security_page()))
            elif path=='analytics':self.send(shell('Analytics reports',analytics_page()))
            elif path=='visitor-intelligence':self.send(shell('Visitor & network intelligence',visitor_intelligence_page()))
            elif path=='discovery':self.send(shell('Search & AI discovery',discovery_page()))
            elif path=='readiness':self.send(shell('Launch readiness',readiness_page()))
            elif path=='reconciliation':self.send(shell('Stock reconciliation',reconciliation_page()))
            elif path=='order-operations':self.send(shell('Order operations',order_operations_page()))
            elif path in VIEWS:self.send(shell(VIEWS[path],listing(path,{})))
            elif re.fullmatch(r'detail/[1-9]\d{0,15}',path):self.send(shell('Enquiry detail',detail(int(path.split('/')[1]))))
            elif re.fullmatch(r'order/BL-[2-9A-HJ-NP-Z]{10}',path):self.send(shell('Order detail',order_detail(path.split('/')[1])))
            else:self.send('Not found',404)
        self.safe(work)
    def reject_post(self):
        # Do not parse or act on rejected requests. Consume only a small, fully
        # framed body before closing; unread bytes can cause a TCP reset on Windows.
        self.close_connection=True
        lengths=self.headers.get_all('Content-Length') or []
        if len(lengths)==1 and not self.headers.get('Transfer-Encoding') and re.fullmatch(r'[0-9]{1,4}',lengths[0]):
            size=int(lengths[0])
            if 0<size<=4096:
                previous=self.connection.gettimeout()
                try:
                    self.connection.settimeout(1.0)
                    self.rfile.read(size)
                except (OSError,ValueError):
                    pass
                finally:
                    self.connection.settimeout(previous)
        try:
            self.send('Not found',404)
        except OSError:
            # The peer may already have closed; never invoke a state-changing handler.
            pass

    def do_POST(self):
        origin=f'http://127.0.0.1:{self.server.server_port}'
        if not self.allowed() or self.headers.get('Origin')!=origin:return self.reject_post()
        path=self.path[len(PREFIX):]
        def work():
            if self.headers.get('Content-Type','').split(';')[0]!='application/x-www-form-urlencoded':raise ValueError()
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096:raise ValueError()
            raw=parse_qs(self.rfile.read(size).decode('utf-8'),keep_blank_values=True,max_num_fields=12)
            if any(len(v)!=1 for v in raw.values()):raise ValueError()
            p={k:v[0] for k,v in raw.items()}
            if path=='visitor-intelligence':
                if set(p)!={'days'} or p['days'] not in ('1','7','30'):raise ValueError('Invalid analytics range')
                self.send(shell('Visitor & network intelligence',visitor_intelligence_page(int(p['days']))));return
            if path=='visitor-intelligence/session':
                if set(p)!={'session'}:raise ValueError('Invalid session')
                self.send(shell('Session timeline',visitor_intelligence_helper().timeline(query,table,p['session'])));return
            if path=='analytics':
                if set(p)!={'days'} or p['days'] not in ('7','30','90'):raise ValueError('Invalid analytics range')
                self.send(shell('Analytics reports',analytics_page(int(p['days']))));return
            if path=='reconciliation/export':
                if p!={'confirm':'yes'}:raise ValueError()
                self.send(stock_helper().export(query,timestamp),download=True);return
            if path=='inventory/change':
                notice=inventory_save(p);self.send(shell('Inventory ledger',inventory_page(notice)));return
            if path=='status':
                id,notice=update_status(p);self.send(shell('Enquiry detail',detail(id,notice)));return
            kind,sep,view=path.partition('/')
            if not sep or view not in VIEWS or kind not in ('filter','export'):return self.send('Not found',404)
            if kind=='filter':self.send(shell(VIEWS[view],listing(view,p)))
            else:
                rows=query(list_sql(view,p,True))
                if len(rows)>1000:return self.send(shell('Export limit','<p>More than 1,000 records match. Narrow your date filters.</p>'),400)
                self.send(csv_text(rows),download=True)
        self.safe(work)

if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        url=f'http://127.0.0.1:{server.server_port}'+PREFIX
        webbrowser.open(url)
        print('Private business console opened. Press Ctrl+C to close. Do not share the local console URL.',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
