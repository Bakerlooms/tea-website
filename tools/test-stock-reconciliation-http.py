"""End-to-end private stock CSV tests with synthetic isolated SQLite only."""
import importlib.util, http.client, threading, sqlite3, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_private_stock_export(self):
        db=sqlite3.connect(':memory:',check_same_thread=False);db.row_factory=sqlite3.Row
        db.executescript((ROOT/'database/schema/006_inventory_movements.sql').read_text(encoding='utf-8-sig'))
        db.execute("INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units,created_at) VALUES(?, 'BL-CTC-250',0,'count',11,0,11,'2026-12-04 18:30:00')",('1'*32,));db.commit()
        original=m.query
        def query(sql):
            if not sql.lstrip().upper().startswith(('SELECT','WITH')):raise AssertionError('Read-only stock view')
            return [dict(r) for r in db.execute(sql)]
        m.query=query
        try:
            with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
                th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
                try:
                    port=server.server_port; origin=f'http://127.0.0.1:{port}'
                    def req(method,path,body=None,request_origin=None):
                        h={'Content-Type':'application/x-www-form-urlencoded'}
                        if request_origin:h['Origin']=request_origin
                        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                        try:
                            c.request(method,path,body,h);r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
                        finally:c.close()
                    st,h,b=req('GET',m.PREFIX+'reconciliation');self.assertEqual(st,200);self.assertIn(b'Stock reconciliation',b);self.assertIn(b'consistent',b)
                    self.assertEqual(req('POST',m.PREFIX+'reconciliation/export','confirm=yes','https://example.invalid')[0],404)
                    self.assertEqual(req('POST',m.PREFIX+'reconciliation/export','confirm=no',origin)[0],400)
                    st,h,b=req('POST',m.PREFIX+'reconciliation/export','confirm=yes',origin);self.assertEqual(st,200);self.assertIn('attachment',h['Content-Disposition']);self.assertEqual(h['Cache-Control'],'no-store');self.assertIn(b'05 Dec 2026, 12:00:00 AM IST',b);self.assertIn(b',count,11,0,11',b)
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0],1)
                finally:server.shutdown();th.join()
        finally:m.query=original;db.close()
if __name__=='__main__':unittest.main(verbosity=2)
