"""Synthetic console tests. Never contact live D1 or write real records."""
import importlib.util, sqlite3, unittest, threading, http.client, urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:',check_same_thread=False);self.db.row_factory=sqlite3.Row
        for name in ('001_orders.sql','002_contact_messages.sql','003_fix_contact_indexes.sql','004_checkout.sql'):
            self.db.executescript((ROOT/'database/schema'/name).read_text(encoding='utf-8-sig'))
        self.db.executemany('INSERT INTO contact_messages (name,email,phone,subject,message,source,turnstile,created_at) VALUES (?,?,?,?,?,?,?,?)',[
            ('Synthetic','test@example.invalid','0000000000','Test','<script>alert(1)</script>', 'website','passed','2026-12-04 18:29:59'),
            ('Synthetic','test@example.invalid','0000000000','Test','O\'Brien = test','bulk-order','passed','2026-12-04 18:30:00'),
            ('Synthetic','test@example.invalid','0000000000','Test','=1+1','website','passed','2026-12-05 18:29:59'),
            ('Synthetic','test@example.invalid','0000000000','Test','End boundary','website','passed','2026-12-05 18:30:00')])
        self.original=m.query
        def q(sql):
            rows=[dict(r) for r in self.db.execute(sql).fetchall()];self.db.commit();return rows
        m.query=q
    def tearDown(self):
        m.query=self.original;self.db.close()
    def test_ist(self):
        self.assertEqual(m.timestamp('2026-12-04 18:30:00'),'05 Dec 2026, 12:00:00 AM IST')
        self.assertEqual(m.timestamp('2026-12-04T18:30:00Z'),m.timestamp('2026-12-04 18:30:00'))
        self.assertEqual(m.timestamp('2026-12-05T00:00:00+05:30'),m.timestamp('2026-12-04 18:30:00'))
        self.assertEqual(m.timestamp(None),'')
    def test_filters(self):
        rows=m.query(m.list_sql('pending',{'start':'2026-12-05','end':'2026-12-05'}));self.assertEqual([r['id'] for r in rows],[3,2])
        self.assertEqual(len(m.query(m.list_sql('bulk',{'term':"O'Brien"}))),1)
        self.assertEqual(len(m.query(m.list_sql('contacts',{'term':"' OR 1=1 --"}))),0)
        for p in ({'start':'2026-02-30'},{'page':'-1'},{'state':'evil'},{'start':'2026-12-06','end':'2026-12-05'}):
            with self.assertRaises(ValueError):m.list_sql('contacts',p)
    def test_status(self):
        self.assertEqual(m.update_status({'id':'1','old':'new','new':'read','confirm':'yes'})[1],'Status saved.')
        self.assertIn('No update',m.update_status({'id':'1','old':'new','new':'closed','confirm':'yes'})[1])
        with self.assertRaises(ValueError):m.update_status({'id':'1','old':'read','new':'closed','confirm':'no'})
        self.assertEqual(m.get_detail(1)['status'],'read');self.assertEqual(m.get_detail(1)['message'],'<script>alert(1)</script>')
    def test_render_csv(self):
        self.assertIn('&lt;script&gt;',m.detail(1));self.assertNotIn('<script>',m.detail(1));self.assertIn('IST',m.detail(1))
        self.assertIn("'=1+1",m.csv_text(m.query(m.list_sql('contacts',{},True))))
        self.assertIn('Today (IST)',m.overview());self.assertIn('No matching records',m.listing('orders',{}))
        self.assertIn('Order not found',m.order_detail('BL-ABCDEFGHJK'))
    def test_http(self):
        with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            try:
                port=server.server_port;origin=f'http://127.0.0.1:{port}'
                def req(method,path,body=None,headers=None):
                    c=http.client.HTTPConnection('127.0.0.1',port,timeout=10);c.request(method,path,body=body,headers=headers or {});r=c.getresponse();data=r.read();result=(r.status,dict(r.getheaders()),data);c.close();return result
                self.assertEqual(req('GET','/')[0],404)
                self.assertEqual(req('GET',m.PREFIX,headers={'Host':'evil.example'})[0],404)
                st,h,b=req('GET',m.PREFIX+'detail/1');self.assertEqual(st,200);self.assertEqual(h['Cache-Control'],'no-store');self.assertIn(b'&lt;script&gt;',b)
                payload=urllib.parse.urlencode({'id':1,'old':'new','new':'read','confirm':'yes'})
                headers={'Content-Type':'application/x-www-form-urlencoded','Origin':'https://evil.example'}
                self.assertEqual(req('POST',m.PREFIX+'status',payload,headers)[0],404);self.assertEqual(m.get_detail(1)['status'],'new')
                headers['Origin']=origin;self.assertEqual(req('POST',m.PREFIX+'status',payload,headers)[0],200);self.assertEqual(m.get_detail(1)['status'],'read')
                self.assertEqual(req('POST',m.PREFIX+'filter/contacts','term=x&term=y',headers)[0],400)
                st,h,b=req('POST',m.PREFIX+'export/contacts','page=1',headers);self.assertEqual(st,200);self.assertIn('attachment',h['Content-Disposition']);self.assertIn(b"'=1+1",b)
            finally:server.shutdown();th.join()
if __name__=='__main__':unittest.main(verbosity=2)
