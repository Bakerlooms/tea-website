import importlib.util, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('indexnow',Path(__file__).with_name('bakerlooms-indexnow.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_delta(self):self.assertEqual(m.delta({'a':'1','b':'2','c':'3'},{'a':'1','b':'3','d':'4'}),['b','c','d'])
 def test_urls(self):
  for x in ('https://bakerlooms.com.evil.test/tea/','https://bakerlooms.com/api/health/','https://bakerlooms.com/contact/sent/','https://bakerlooms.com/tea/?email=a'):self.assertFalse(m.valid_url(x))
  self.assertTrue(m.valid_url('https://bakerlooms.com/tea/'))
if __name__=='__main__':unittest.main()
