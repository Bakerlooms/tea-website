import importlib.util, tempfile, unittest, json
from pathlib import Path
from datetime import datetime, timezone, timedelta
p=Path(__file__).with_name('bakerlooms-discovery-readiness.py');s=importlib.util.spec_from_file_location('readiness',p);R=importlib.util.module_from_spec(s);s.loader.exec_module(R)
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name);self.dist=self.root/'dist';self.dist.mkdir();self.write('/', '<h1>Tea</h1><p>Hello</p>')
    def write(self,route,body,head=''):
        p=self.dist/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('<html lang="en"><head><title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="https://bakerlooms.com'+route+'">'+head+'</head><body><main>'+body+'</main></body></html>',encoding='utf-8')
    def test_static(self):
        (self.dist/'test.png').write_bytes(b'x'*400001);self.write('/','<h1>Tea</h1><img src="/test.png"/><img src="/test.png"/><img src="https://elsewhere.example/x.png"/>');r=R.static_report(self.dist)['rows'][0];self.assertEqual(r['eager_image_bytes'],400001);self.assertEqual(r['unmeasured_asset_refs'],1);self.assertIn('eager_image_bytes',r['budget_findings']);self.assertIn('Missing image alt',r['accessibility_findings'])
    def test_excluded(self):
        self.write('/api/','<h1>private</h1>');self.write('/about/','<h1>draft</h1>','<meta name="robots" content="noindex">');self.assertEqual(R.static_report(self.dist)['eligible_pages'],1);self.assertNotIn('private</',R.markdown_preview(self.dist));self.assertNotIn('draft',R.markdown_preview(self.dist))
    def test_label(self):
        p=R.Markup();p.feed('<html lang="en"><main><h1>Tea</h1><label for="a">name</label><input id="a"><input id="b" aria-label="b"><label>c<input></label></main></html>');self.assertEqual(p.findings(),[]);p.feed('<input>');self.assertIn('Potential unlabelled form control',p.findings())
    def test_paths(self):
        (self.dist/'x.js').write_text('x');self.assertEqual(R.local_asset(self.dist,'https://bakerlooms.com/','/x.js'),self.dist/'x.js');self.assertIsNone(R.local_asset(self.dist,'https://bakerlooms.com/','https://evil.example/x.js'));self.assertIsNone(R.local_asset(self.dist,'https://bakerlooms.com/','/x.js?q=1'))
    def test_merchant(self):
        self.write('/tea/test/','<h1>Tea</h1>');p=self.root/'src/content/settings';p.mkdir(parents=True);(p/'index.json').write_text('{}');p=self.root/'src/content/products';p.mkdir();(p/'test.json').write_text(json.dumps({'name':'Tea','sku':'x','brand':'B','price':True}));r=R.merchant_report(self.root,self.dist)[0];self.assertEqual(r['status'],'WITHHELD');self.assertIn('Valid INR price missing',r['reasons']);self.assertIn('Checkout disabled',r['reasons']);self.assertFalse((self.dist/'feeds').exists())
    def test_alerts(self):
        now=datetime.now(timezone.utc);x=R.alerts({'checked_at':(now-timedelta(days=3)).isoformat(),'checks':{'Google':{'status':'FAIL'},'Bing':{'status':'NOT_DUE'}}},{'checks':[{'check':'robots','status':'FAIL'}]},now);self.assertIn('Scheduled reporting stale',x);self.assertIn('Scheduled check failed: Google',x);self.assertNotIn('Scheduled check failed: Bing',x);self.assertIn('Live audit failed: robots',x)
    def test_atomic(self):
        p=self.root/'state.json';R.atomic(p,'a');R.atomic(p,'b');self.assertEqual(p.read_text(),'b');self.assertEqual(list(self.root.glob('.readiness-*')),[])
if __name__=='__main__':unittest.main()
