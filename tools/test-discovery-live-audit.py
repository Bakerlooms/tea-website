import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('audit',Path(__file__).with_name('bakerlooms-discovery-live-audit.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name)
  (self.d/'index.html').write_text('<html><title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="https://bakerlooms.com/"><main>Tea</main></html>',encoding='utf8')
  (self.d/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://bakerlooms.com/sitemap-index.xml\n',encoding='utf8')
  (self.d/'indexnow-verification.txt').write_text('test',encoding='utf8');m.B.generate(self.d)
 def tearDown(self):self.t.cleanup()
 def fetch(self,url):
  p=self.d/url.removeprefix(m.ORIGIN+'/');p=p/'index.html' if p.is_dir() else p
  return 200,{'content-type':'text/html'},p.read_bytes()
 def test_good(self):self.assertTrue(all(x['status']=='PASS' for x in m.run(self.fetch,self.d)))
 def test_header(self):
  def fetch(u):
   status,h,b=self.fetch(u)
   if u==m.ORIGIN+'/':h['X-Robots-Tag']='noindex'
   return status,h,b
  self.assertEqual([x['check'] for x in m.run(fetch,self.d) if x['status']=='FAIL'],[m.ORIGIN+'/'])
 def test_sitemap_escape(self):
  def fetch(u):
   status,h,b=self.fetch(u)
   if u.endswith('sitemap-index.xml'):b=b.replace(b'https://bakerlooms.com/sitemap-pages.xml',b'https://elsewhere.example/evil.xml')
   return status,h,b
  self.assertIn('Master and child sitemaps',[x['check'] for x in m.run(fetch,self.d) if x['status']=='FAIL'])
 def test_xml(self):
  with self.assertRaises(ValueError):m.locations(b'<!DOCTYPE a><a/>','urlset','url')
 def test_route(self):
  for u in ('https://example.org/','https://bakerlooms.com/api/health','https://bakerlooms.com/keystatic/','https://bakerlooms.com/?x=1'):self.assertFalse(m.allowed(u))
 def test_content_mismatch(self):
  def fetch(u):
   status,h,b=self.fetch(u)
   if u==m.ORIGIN+'/':b=b.replace(b'<main>Tea',b'<main>Other')
   return status,h,b
  self.assertTrue(any(x['status']=='FAIL' for x in m.run(fetch,self.d)))
if __name__=='__main__':unittest.main()
