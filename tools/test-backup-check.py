import pathlib, importlib.util, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('backup',ROOT/'tools/bakerlooms-backup-check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_restore(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'bakerlooms-db-20261205-180000-000001.sql';p.write_text(''.join(f'CREATE TABLE {t}(id INTEGER);' for t in m.REQUIRED));self.assertEqual(m.verify(p,p.parent)['integrity'],'ok');p.write_text('CREATE TABLE orders(id);')
   with self.assertRaises(RuntimeError):m.verify(p,p.parent)
   with self.assertRaises(ValueError):m.verify(p,p.parent/'other')
if __name__=='__main__':unittest.main()
