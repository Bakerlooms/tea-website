import importlib.util, tempfile, json, unittest
from pathlib import Path
T=Path(__file__).parent
def load(n):
 s=importlib.util.spec_from_file_location(n,T/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('bakerlooms-discovery-build.py');L=load('bakerlooms-localized-publication.py')
class Tests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.f=Path(t.name)/'dist';self.r=Path(t.name)/'records';self.r.mkdir()
  for route in ('/','/about/'):
   p=self.f/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f'<html><head><title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="{B.ORIGIN}{route}"></head><body><main>Tea</main></body></html>')
  self.record=dict(title='ചായ',description='ചായ',paragraphs=['<script>bad</script>'],language='ml',sourceUrl=B.ORIGIN+'/about/',sourceHash=B.page_hash(B.scan(self.f)[B.ORIGIN+'/about/'][1]),reviewed=True,publish=True)
 def write(self): (self.r/'tea.json').write_text(json.dumps(self.record))
 def test_publish(self):
  self.write();self.assertEqual(L.publish(self.f,self.r,B),1);p=self.f/'ml/about/index.html';self.assertIn('lang="ml"',p.read_text());self.assertIn('&lt;script&gt;',p.read_text());self.assertIn('hreflang="ml"',(self.f/'about/index.html').read_text());self.assertEqual(B.page_hash(B.scan(self.f)[B.ORIGIN+'/about/'][1]),self.record['sourceHash']);self.assertIn(B.ORIGIN+'/ml/about/',B.generate(self.f))
 def test_draft(self):
  self.record['publish']=False;self.write();self.assertEqual(L.publish(self.f,self.r,B),0)
 def test_stale(self):
  self.record['sourceHash']='bad';self.write();self.assertRaises(ValueError,L.publish,self.f,self.r,B)
 def test_not_reviewed(self):
  self.record['reviewed']=False;self.write();self.assertRaises(ValueError,L.publish,self.f,self.r,B)
 def test_restrict(self):
  self.assertFalse(B.route_ok('/ml/api/health/'));self.assertFalse(B.route_ok('/hi/tea/product/'));self.assertFalse(L.eligible('/contact/'))
if __name__=='__main__':unittest.main()
