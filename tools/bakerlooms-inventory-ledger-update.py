"""Manual counted inventory, local owner console; no checkout integration or public deploy."""
from pathlib import Path
from datetime import datetime
import contextlib, importlib.util, json, re, shutil, sqlite3, subprocess, sys
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-inventory-ledger-results.txt'
SELF='tools/bakerlooms-inventory-ledger-update.py'
OWNER='tools/bakerlooms-owner.py'
SCHEMA='database/schema/006_inventory_movements.sql'
TEST='tools/test-inventory-ledger.py'
GUIDE='docs/INVENTORY_LEDGER.md'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md','database/BACKEND_SETUP.md']
SQL='''-- Additive manual counted-stock ledger. No payment or checkout integration.
CREATE TABLE IF NOT EXISTS inventory_movements (
  movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
  operation_id TEXT NOT NULL UNIQUE CHECK(length(operation_id)=32),
  sku TEXT NOT NULL CHECK(sku='BL-CTC-250'),
  previous_sequence INTEGER NOT NULL CHECK(previous_sequence>=0),
  reason TEXT NOT NULL CHECK(reason IN ('count','receipt','offline_sale','damage','other_removal')),
  quantity INTEGER NOT NULL CHECK(typeof(quantity)='integer' AND quantity BETWEEN 0 AND 1000000),
  before_units INTEGER NOT NULL CHECK(typeof(before_units)='integer' AND before_units BETWEEN 0 AND 1000000),
  after_units INTEGER NOT NULL CHECK(typeof(after_units)='integer' AND after_units BETWEEN 0 AND 1000000),
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(sku,previous_sequence),
  CHECK(previous_sequence>0 OR (reason='count' AND before_units=0)),
  CHECK(reason='count' OR quantity>0),
  CHECK(after_units=CASE reason WHEN 'count' THEN quantity WHEN 'receipt' THEN before_units+quantity ELSE before_units-quantity END)
);
CREATE INDEX IF NOT EXISTS inventory_movements_sku_seq ON inventory_movements(sku,movement_id DESC);
'''
PAGE=r'''INVENTORY_SKU='BL-CTC-250'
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

'''
TEST_SOURCE=r'''import importlib.util, sqlite3, unittest, threading, http.client, urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:',check_same_thread=False);self.db.row_factory=sqlite3.Row;self.db.executescript((ROOT/'database/schema/006_inventory_movements.sql').read_text());self.old=m.query
        def q(sql):
            rows=[dict(r) for r in self.db.execute(sql).fetchall()];self.db.commit();return rows
        m.query=q
    def tearDown(self):m.query=self.old;self.db.close()
    def payload(self,i,expected,reason,qty):return dict(operation=f'{i:032x}',expected=str(expected),reason=reason,quantity=str(qty),confirm='yes')
    def save(self,i,e,r,q):return m.inventory_save(self.payload(i,e,r,q))
    def test_initial_and_movements(self):
        self.assertIsNone(m.inventory_current());self.assertIn('Not counted',m.inventory_page());self.assertNotIn('value="receipt"',m.inventory_page())
        with self.assertRaises(ValueError):self.save(1,0,'receipt',5)
        self.assertEqual(self.save(1,0,'count',20),'Stock movement saved.');self.assertEqual(self.save(2,1,'receipt',8),'Stock movement saved.');self.assertEqual(self.save(3,2,'offline_sale',3),'Stock movement saved.');self.assertEqual(self.save(4,3,'damage',2),'Stock movement saved.');self.assertEqual(m.inventory_current()['after_units'],23)
        self.assertEqual(self.save(5,4,'count',0),'Stock movement saved.');self.assertEqual(m.inventory_current()['after_units'],0)
    def test_idempotency_and_stale(self):
        self.save(1,0,'count',10);self.assertIn('already recorded',self.save(1,0,'count',10));self.assertIn('No movement',self.save(2,0,'count',12));self.assertEqual(m.inventory_current()['after_units'],10);self.assertEqual(self.db.execute('SELECT count(*) FROM inventory_movements').fetchone()[0],1)
    def test_bounds_and_invalid(self):
        self.save(1,0,'count',10);self.assertIn('No movement',self.save(2,1,'damage',11));self.assertIn('No movement',self.save(3,1,'receipt',1000000));self.assertEqual(m.inventory_current()['after_units'],10)
        for p in [self.payload(4,1,'receipt',0),self.payload(4,1,'count',-1),self.payload(4,1,'count',1000001),self.payload(4,1,'bad',1),{**self.payload(4,1,'count',1),'operation':"' OR 1=1"},{**self.payload(4,1,'count',1),'confirm':'no'}]:
            with self.assertRaises(ValueError):m.inventory_save(p)
    def test_constraints_and_ist(self):
        self.save(1,0,'count',12);self.db.execute("UPDATE inventory_movements SET created_at='2026-12-04 18:30:00'");self.assertIn('05 Dec 2026, 12:00:00 AM IST',m.inventory_page('<script>'));self.assertIn('&lt;script&gt;',m.inventory_page('<script>'))
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units) VALUES('01234567890123456789012345678901','BL-CTC-250',1,'receipt',3,12,14)")
    def test_private_http(self):
        with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            try:
                port=server.server_port;origin=f'http://127.0.0.1:{port}'
                def req(method,path,body=None,headers=None):
                    c=http.client.HTTPConnection('127.0.0.1',port,timeout=10);c.request(method,path,body=body,headers=headers or {});r=c.getresponse();data=r.read();out=(r.status,dict(r.getheaders()),data);c.close();return out
                self.assertEqual(req('GET','/inventory')[0],404);self.assertEqual(req('GET',m.PREFIX+'inventory',headers={'Host':'evil.invalid'})[0],404)
                self.assertIn(b'Not counted',req('GET',m.PREFIX+'inventory')[2]);payload=urllib.parse.urlencode(self.payload(1,0,'count',9));headers={'Content-Type':'application/x-www-form-urlencoded','Origin':'https://evil.invalid'}
                self.assertEqual(req('POST',m.PREFIX+'inventory/change',payload,headers)[0],404);self.assertIsNone(m.inventory_current());headers['Origin']=origin
                st,h,b=req('POST',m.PREFIX+'inventory/change',payload,headers);self.assertEqual(st,200);self.assertEqual(h['Cache-Control'],'no-store');self.assertIn(b'Stock movement saved',b);self.assertEqual(m.inventory_current()['after_units'],9)
                self.assertIn(b'already recorded',req('POST',m.PREFIX+'inventory/change',payload,headers)[2]);self.assertEqual(self.db.execute('SELECT count(*) FROM inventory_movements').fetchone()[0],1)
            finally:server.shutdown();th.join()
if __name__=='__main__':unittest.main(verbosity=2)
'''
GUIDE_TEXT='''# Manual physical inventory — retail 250 g

Private Business Console > Inventory ledger. Start with a real physical count; unknown is not zero. The only supported SKU is BL-CTC-250 (250 g sealed retail packets); bulk enquiries and retired 5 kg product are not inventory items. A physical count sets the total; receipts add units; offline sales, damage and other removals subtract units. Count zero only if actually counted. Movement history is append-only through the console. Use a new count to correct errors; do not modify earlier rows. UTC storage and IST display. The screen shows the latest 100 movements; underlying rows are preserved. Quantities are integers, capped at 1,000,000; negative balances forbidden. No customer names, notes or personal information.

The private console uses authenticated Wrangler D1 access, loopback, random URL prefix, same-origin POST, bounded body, strict field validation and HTML escaping. One atomic conditional INSERT checks the latest sequence; duplicate operation IDs and unique previous sequence prevent repeated or stale mutations. In uncertain network outcome, reload the ledger and inspect history before submitting a fresh operation. No synthetic movements are made against remote production. Migration 006 is additive, applied to local and remote D1 after private export/restore test and isolated SQLite/HTTP tests. Backup remains outside Git, private, with existing customer data; protect it and manage retention. Do not restore over live data without a separate recovery plan.

This ledger is not available-to-promise inventory. CMS stock flags, storefront purchase limits and live product availability remain independent. No checkout reservation, automatic paid-order deduction, refunds, dispatch, tracking or order status transitions are activated. Cashfree integration at the final phase must design atomic reservations, expiry, capture/reconciliation, cancellation, duplicate webhook safety and fulfilment before exposing actual counted stock to checkout. Establish policy for manual movements versus automatic paid-order deductions to avoid double deduction. No payment, analytics, DNS, email or security collection changes in this batch.
'''

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def patch_owner(s):
    for before,after in [
      ('def shell(title,body):',PAGE+'def shell(title,body):'),
      ("'operations':'Operations readiness'","'operations':'Operations readiness','inventory':'Inventory ledger'"),
      ("elif path=='operations':self.send(shell('Operations readiness',operations_page()))","elif path=='inventory':self.send(shell('Inventory ledger',inventory_page()))\n            elif path=='operations':self.send(shell('Operations readiness',operations_page()))"),
      ("            if path=='status':\n", "            if path=='inventory/change':\n                notice=inventory_save(p);self.send(shell('Inventory ledger',inventory_page(notice)));return\n            if path=='status':\n"),
      ('If an update was attempted, reload the enquiry to verify its status before retrying.', 'If an update was attempted, reload its detail or inventory history to verify the outcome before retrying.')]:
        if s.count(before)!=1:raise RuntimeError('Unexpected owner console source anchor')
        s=s.replace(before,after,1)
    return s

def main():
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    a=load('foundation','tools/bakerlooms-analytics-foundation-update.py');a.REPORT=REPORT
    e=load('exporter','tools/bakerlooms-handoff.py');check=h.check;git=h.git;run=h.run
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export();e.validate_tree(git('rev-parse','HEAD',show=False))
    run(['git','merge-base','--is-ancestor','faae5fb','HEAD']);check((ROOT/'tools/bakerlooms-analytics-privacy-update.py').is_file(),'Analytics privacy update installed')
    for p in (SCHEMA,TEST,GUIDE,SELF):check(not (ROOT/p).exists(),'New path unused: '+p)
    check(json.loads(h.text('src/content/products/bakerlooms-ctc-250g.json'))['sku']=='BL-CTC-250','Current retail SKU matches')
    check(json.loads(h.text('src/content/analytics/config.json')).get('enabled') is False and json.loads(h.text('src/content/analytics/config.json')).get('clarityEnabled') is False,'Analytics remains OFF')
    check(json.loads(h.text('src/content/security/intelligence.json')).get('enabled') is False,'Expanded security remains OFF')
    old=h.text(OWNER);new=patch_owner(old)
    o=load('existing_owner',OWNER)
    check(not o.query("SELECT name FROM sqlite_master WHERE type='table' AND name='inventory_movements'"),'Remote inventory table not yet installed')
    backup=ROOT/'.backups'/('inventory-ledger-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [OWNER,*DOCS]:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    h.write(OWNER,new);h.write(SCHEMA,SQL);h.write(TEST,TEST_SOURCE);h.write(GUIDE,GUIDE_TEXT)
    run([sys.executable,'-X','utf8',TEST]);run([sys.executable,'-X','utf8','tools/test-owner-console.py']);run([sys.executable,'-X','utf8','tools/test-analytics-reporting.py']);run([sys.executable,'-X','utf8','tools/test-handoff-export.py']);counts=a.audit(ROOT)
    check(counts['total']==0,'Production dependency audit clean')
    # Use the existing authenticated backup tool. Never print SQL or customer rows.
    backup_output=run([sys.executable,'-X','utf8','tools/bakerlooms-admin.py','backup'],show=False,timeout=400)
    match=re.search(r'^Private database backup: (.+)$',backup_output,re.M);check(bool(match),'Private D1 export path reported')
    p=Path(match.group(1).strip()).resolve();check(p.parent==(Path.home()/'Bakerlooms-private-backups').resolve() and p.is_file() and 0<p.stat().st_size<=50*1024*1024,'Private backup retained outside Git; within restore limit')
    try:
        with sqlite3.connect(':memory:') as db:
            db.executescript(p.read_text(encoding='utf-8-sig'));assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert {'contact_messages','orders','checkout_sessions'}.issubset({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")})
    except Exception:raise RuntimeError('Private export restore test failed; no migration attempted') from None
    check(True,'Private D1 export restored in isolated SQLite; core tables and integrity verified')
    # Verify staged privacy policy BEFORE remote schema changes. No backup contents or personal records staged.
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'## {stamp} - Manual inventory ledger\n\nOwner reports prior analytics privacy batch successful; providers and expanded security remain OFF. Added private manual stock ledger for BL-CTC-250 only. Initial physical count unknown; no fabricated quantity, no test records in production. Includes count, receipt, offline sale, damage and other removal, IST history, atomic compare-and-insert and idempotent operation IDs; local same-origin POST. Five synthetic SQLite/HTTP groups plus existing console/reporting/handoff tests and zero-finding production audit passed. Private D1 backup restored into isolated SQLite; no private content exported to Git or handoff. Additive migration {SCHEMA}; actual migration and read-only production check outcome follows. Checkout, stock flags, reservations, payment-driven deductions and fulfilment remain separate and Cashfree deferred. No public deployment, DNS, email, analytics, credentials or existing customer-record changes.')
    h.append(DOCS[1],f'## {stamp} - Inventory preventive controls\n\nUnknown physical stock is not zero. An append-only movement ledger with atomic expected-sequence checks, bounds and operation uniqueness protects against stale forms and duplicate submissions. No test stock in production; restore backup before schema changes. No claim of stock reservation until payment lifecycle is implemented. No observed production inventory error in this batch.')
    h.append(DOCS[2],'## Counted inventory and payment integration\n\nDistinguish physical count, availability flag and available-to-promise stock. Use append-only, idempotent ledger entries and one atomic compare-and-insert; reject stale requests and negative balances. Verify with isolated fixtures, preserve private backups, never seed production with invented counts. Link paid-order reservations and reconciliation only after verified payment and cancellation lifecycle is designed. Keep UTC storage and business timezone display.')
    h.append(DOCS[3],f'## {stamp} - Private physical stock ledger\n\nSee {GUIDE}. Migration 006 introduces manual physical count and stock movements for retail packets. Do not use the ledger as a reservation or payment reconciliation; Cashfree remains deferred.')
    paths=[OWNER,SCHEMA,TEST,GUIDE,SELF,*DOCS]
    git('diff','--check');git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed source paths staged');e.validate_tree(git('write-tree',show=False))
    # Use installed Wrangler, not npx fetching a new package.
    pkg=ROOT/'node_modules/wrangler/package.json';b=json.loads(pkg.read_text(encoding='utf-8'))['bin'];cli=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    for scope in ('--local','--remote'):
        run(['node',str(cli),'d1','execute','DB',scope,'--file',SCHEMA],show=False,timeout=180)
        raw=run(['node',str(cli),'d1','execute','DB',scope,'--command','SELECT COUNT(*) AS movements FROM inventory_movements','--json'],show=False,timeout=90)
        data=json.loads(raw);check(data[0].get('success') and data[0]['results'][0]['movements']==0,'Empty inventory ledger verified '+scope)
    updated=load('updated_owner',OWNER);check(updated.inventory_current() is None and 'Not counted' in updated.inventory_page(),'Live read-only inventory view verified; no production movement inserted')
    h.append(DOCS[0],f'### {datetime.now().isoformat(timespec="seconds")} - Inventory installation outcome\n\nLocal and remote additive D1 schema execution succeeded; both ledgers empty. Actual authenticated remote read-only inventory page renders Not counted. No stock adjustment performed against production. Local tests and audit passed. No public Worker deployment needed.')
    git('add','--',DOCS[0]);git('diff','--cached','--check');e.validate_tree(git('write-tree',show=False));h.commit(paths,'Install private manual retail inventory ledger and verified additive schema')
    return git('rev-parse','--short','HEAD',show=False)

if __name__=='__main__':
    REPORT.write_text('Bakerlooms inventory ledger '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):rev=main()
        print(f'SUCCESS — manual inventory ledger installed; initial stock not counted; GitHub/handoff synced. Revision {rev}.')
    except (Exception,KeyboardInterrupt) as exc:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(exc).__name__+': '+str(exc)[:400]+'\n')
        print('FAILED — inventory update stopped; do not rerun. Report: '+str(REPORT));sys.exit(1)
