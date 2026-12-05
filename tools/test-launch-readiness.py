import importlib.util,pathlib,unittest,tempfile,json
ROOT=pathlib.Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('ready',ROOT/'tools/bakerlooms-launch-readiness.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_pending(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)
   for name in ('products/bakerlooms-ctc-250g.json','settings/index.json','shipping/index.json','analytics/config.json','security/intelligence.json',*('legal/'+x+'.json' for x in ('privacy','terms','shipping','refunds'))):
    f=p/'src/content'/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{}')
   rows=m.checks(p);self.assertEqual(len(rows),19);self.assertTrue(all(r['status']!='Configured — verify' for r in rows));self.assertFalse(m.money(True));self.assertFalse(m.money(3.123));self.assertTrue(m.money(3.12))
if __name__=='__main__':unittest.main()
