import importlib.util,pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('seo',ROOT/'tools/bakerlooms-seo-audit.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_findings(self):
  good='<html lang="en"><head><title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="https://example.invalid/"></head><body><h1>Tea</h1><img alt=""></body></html>'
  self.assertEqual(m.findings(good),[]);self.assertIn('H1 count 2',m.findings(good+'<h1>Extra</h1>'));self.assertIn('Images without alt attribute 1',m.findings(good+'<img>'))
  self.assertIn('Title missing',m.findings(''))
if __name__=='__main__':unittest.main()
