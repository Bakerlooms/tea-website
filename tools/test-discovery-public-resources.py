import importlib.util,json,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
T=Path(__file__).parent
def load(n):
 s=importlib.util.spec_from_file_location(n,T/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('bakerlooms-discovery-build.py');P=load('bakerlooms-discovery-public-resources.py')
class Tests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.f=Path(t.name)/'dist';self.config=Path(t.name)/'media.json'
  for r in ('/','/about/','/contact/','/cart/','/articles/test/'):
   d=self.f/r.strip('/')/'index.html';d.parent.mkdir(parents=True,exist_ok=True);d.write_text(f'<title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="{B.ORIGIN}{r}"><main>Public tea<script>hidden script</script></main>'+('<script type="application/ld+json">{"@type":"BlogPosting","headline":"Tea","datePublished":"2026-01-01"}</script>' if 'test' in r else ''),encoding='utf-8')
  B.generate(self.f)
 def test_public(self):
  self.assertEqual(P.generate(self.f,B,self.config),(3,0,1));data=json.loads((self.f/'feeds/text/index.json').read_text());self.assertEqual(len(data['pages']),3);self.assertFalse((self.f/'feeds/text/contact/index.md').exists());self.assertNotIn('hidden script',(self.f/'feeds/text/index.md').read_text());self.assertIn('Public tea',(self.f/'feeds/text/index.md').read_text());self.assertTrue((self.f/'atom.xml').exists());self.assertEqual(len(ET.parse(self.f/'atom.xml').getroot().findall('{'+P.ATOM+'}entry')),1)
 def test_route_scope(self):
  self.assertTrue(P.text_eligible("/ml/articles/"));self.assertTrue(B.route_ok("/ml/articles/"));self.assertFalse(P.text_eligible("/api/health/"));self.assertFalse(P.text_eligible("/keystatic/"));self.assertFalse(P.text_eligible("/contact/"));self.assertRaises(ValueError,P.text_path,"/../secret/")
 def test_repeat(self):
  P.generate(self.f,B,self.config);P.generate(self.f,B,self.config);self.assertEqual((self.f/'llms.txt').read_text().count('Additional public representations'),1)
 def test_media(self):
  f=self.f/'images/tea.png';f.parent.mkdir();f.write_bytes(b'approved asset');self.config.write_text(json.dumps({'assets':[dict(approved=True,path='/images/tea.png',title='Tea',usage='Editorial use with credit'),dict(approved=False,path='/bad')]}))
  self.assertEqual(P.generate(self.f,B,self.config)[1],1);self.assertIn('tea.png',(self.f/'feeds/media.json').read_text())
 def test_reject(self):
  self.config.write_text(json.dumps({'assets':[dict(approved=True,path='/images/../tea.png',title='Tea',usage='Credit')]}));self.assertRaises(ValueError,P.generate,self.f,B,self.config)
 def test_no_atom_without_date(self):
  (self.f/'articles/test/index.html').unlink();B.generate(self.f);P.generate(self.f,B,self.config);self.assertFalse((self.f/'atom.xml').exists())
if __name__=='__main__':unittest.main()
