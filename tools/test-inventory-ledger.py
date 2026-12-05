import importlib.util, sqlite3, unittest, threading, http.client, urllib.parse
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
