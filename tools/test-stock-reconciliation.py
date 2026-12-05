import importlib.util, pathlib, sqlite3, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('stock',ROOT/'tools/bakerlooms-stock-reconciliation.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_chain(self):
  with sqlite3.connect(':memory:') as db:
   db.row_factory=sqlite3.Row;db.executescript((ROOT/'database/schema/006_inventory_movements.sql').read_text());q=lambda sql:[dict(r) for r in db.execute(sql)]
   self.assertEqual(m.summary(q),dict(movements=0,discontinuities=0,balance=None))
   db.execute("INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units) VALUES(?, 'BL-CTC-250',0,'count',10,0,10)",('1'*32,))
   db.execute("INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units) VALUES(?, 'BL-CTC-250',1,'receipt',3,10,13)",('2'*32,))
   self.assertEqual(m.summary(q),dict(movements=2,discontinuities=0,balance=13));self.assertIn('05 Dec 2026',m.export(q,lambda s:'05 Dec 2026, 12:00:00 AM IST'))
   db.execute('UPDATE inventory_movements SET before_units=9,after_units=12 WHERE movement_id=2');self.assertEqual(m.summary(q)['discontinuities'],1)
 def test_export_limit(self):
  with self.assertRaises(ValueError):m.export(lambda sql:[{}]*1001,lambda s:s)
if __name__=='__main__':unittest.main()
