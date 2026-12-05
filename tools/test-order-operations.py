import importlib.util, sqlite3, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('ops',ROOT/'tools/bakerlooms-order-operations.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row
        for s in ('001_orders.sql','006_inventory_movements.sql','008_order_operations.sql'):self.db.executescript((ROOT/'database/schema'/s).read_text())
    def tearDown(self):self.db.close()
    def query(self,sql):return [dict(x) for x in self.db.execute(sql)]
    def table(self,rows,detail=False):return '[table]'
    def test_empty(self):
        self.assertTrue(m.available(self.query));self.assertIn('Fulfilment queue',m.page(self.query,self.table));self.assertIn('Line items',m.order_details(self.query,self.table,'BL-23456789AB'))
    def test_input(self):
        with self.assertRaises(ValueError):m.order_details(self.query,self.table,"BL-x';DROP TABLE orders;")
        self.assertIn('not installed',m.page(lambda _:[],self.table))
if __name__=='__main__':unittest.main()
