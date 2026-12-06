import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('status',Path(__file__).with_name('bakerlooms-discovery-status.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_missing_is_unknown(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);r=m.checks(p,p/'missing.json');self.assertTrue(any(x['status']=='UNKNOWN' for x in r));self.assertTrue(any(x['status']=='PENDING' for x in r));self.assertFalse(any(x['status']=='PASS' for x in r))
if __name__=='__main__':unittest.main()
