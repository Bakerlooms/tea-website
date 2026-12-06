import importlib.util, tempfile, unittest, json, xml.etree.ElementTree as ET
from pathlib import Path
spec=importlib.util.spec_from_file_location('discovery',Path(__file__).with_name('bakerlooms-discovery-build.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_outputs(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t)
   def page(route,schema=None,noindex=False):
    path=d/route.strip('/')/'index.html';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(f'<html><title>Tea &amp; more</title><meta name="description" content="Tea"><link rel="canonical" href="{m.ORIGIN}{route}">'+('<meta name="robots" content="noindex">' if noindex else '')+(f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else '')+'<main>Visible tea<script>secret-script</script></main></html>',encoding='utf-8')
   page('/');page('/tea/retail/',{'@type':'Product','name':'Tea','sku':'X','inventory':991,'price':100});page('/tea/hidden/',noindex=True);page('/cart/');page('/contact/sent/');page('/articles/test/',{'@type':'BlogPosting','headline':'Tea','datePublished':'2026-01-01'});page('/keystatic/');r=m.generate(d)
   self.assertEqual(len(r),3);self.assertNotIn('hidden',(d/'sitemap-0.xml').read_text());self.assertNotIn('cart',(d/'llms.txt').read_text());self.assertNotIn('991',(d/'feeds/products.json').read_text());self.assertNotIn('price',(d/'feeds/products.json').read_text());self.assertEqual(len(ET.parse(d/'rss.xml').findall('./channel/item')),1);self.assertNotIn('secret-script',m.parse((d/'index.html').read_text()).text)
 def test_hash(self):
  self.assertNotEqual(m.page_hash(m.parse('<main>one</main>')),m.page_hash(m.parse('<main>two</main>')))
  self.assertEqual(m.page_hash(m.parse('<main>one<script>foo</script></main>')),m.page_hash(m.parse('<main>one<script>bar</script></main>')))
 def test_route(self):self.assertFalse(m.route_ok('/api/health/'));self.assertFalse(m.route_ok('/contact/sent/'));self.assertTrue(m.route_ok('/articles/tea/'))
 def test_brand_facts_route(self):
  self.assertTrue(m.route_ok('/about/facts/'));self.assertFalse(m.route_ok('/about/private/'))
if __name__=='__main__':unittest.main()
