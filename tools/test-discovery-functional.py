import importlib.util, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
p=Path(__file__).with_name('bakerlooms-discovery-functional.py');s=importlib.util.spec_from_file_location('functional',p);F=importlib.util.module_from_spec(s);s.loader.exec_module(F)
class Tests(unittest.TestCase):
 def test_alerts(self):
  a=F.merge_alerts([],['problem','problem'],'1');self.assertEqual(len(a),1);b=F.merge_alerts(a,['problem'],'2');self.assertEqual(b[0]['first_seen'],'1');self.assertEqual(b[0]['last_seen'],'2');c=F.merge_alerts(b,[],'3');self.assertEqual(c[0]['status'],'RESOLVED');d=F.merge_alerts(c,['problem'],'4');self.assertEqual(d[0]['first_seen'],'4')
 def test_csv(self):self.assertEqual(F.safe_cell('=1+1'),"'=1+1");self.assertEqual(F.safe_cell('Tea'),'Tea')
 def test_draft(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)
   for route in ('/','/tea/tea/'):
    p=f/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f'<title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="{F.B.ORIGIN}{route}"><main>Tea</main>'+('<script type="application/ld+json">'+json.dumps({'@type':'Product','name':'Tea','sku':'BL','offers':{'price':100,'availability':'InStock'},'stock':999})+'</script>' if route!='/' else ''))
   a=F.merchant_preview(f);self.assertEqual(len(a),1);self.assertEqual(a[0]['price'],'');self.assertEqual(a[0]['availability'],'');self.assertNotIn('stock',a[0]);self.assertNotIn('offers',a[0])
 def test_browser_codes(self):
  self.assertEqual(F.browser_code('private path /secret\nBL-BROWSER-NAVIGATION\n'),'NAVIGATION');self.assertEqual(F.browser_code('BL-BROWSER-UNKNOWN_PRIVATE'),'RUNNER_EXIT')
 def test_browser_fallback_and_redaction(self):
  row={'route':'/','document_lang':'en','dom_content_loaded_ms':1,'load_ms':2,'missing_img_alt':0,'empty_buttons':0,'h1':1,'horizontal_overflow':False}
  with tempfile.TemporaryDirectory() as d,patch.object(F,'HOME',Path(d)),patch.object(F,'browser_candidates',return_value=[Path('chrome.exe'),Path('msedge.exe')]),patch.object(F.B,'scan',return_value={'https://bakerlooms.com/':('/',None)}),patch.object(F.subprocess,'run',side_effect=[SimpleNamespace(returncode=1,stderr='private-path\nBL-BROWSER-DEBUG_PORT',stdout=''),SimpleNamespace(returncode=0,stderr='',stdout=json.dumps([row]))]):
   self.assertEqual(F.browser(),1);state=(Path(d)/'browser-smoke.json').read_text();self.assertNotIn('private-path',state);self.assertEqual(json.loads(state)['attempts'],[{'browser':'Chrome','result':'DEBUG_PORT'},{'browser':'Edge','result':'PASS'}])
 def test_browser_missing_and_malformed(self):
  self.assertFalse(F.valid_rows([],[]));self.assertFalse(F.valid_rows([{'route':'/'}],['/']))
  with tempfile.TemporaryDirectory() as d,patch.object(F,'HOME',Path(d)),patch.object(F,'browser_candidates',return_value=[]):
   with self.assertRaisesRegex(RuntimeError,'NO_BROWSER'):F.browser()
   self.assertEqual(json.loads((Path(d)/'browser-smoke.json').read_text())['rows'],[])
if __name__=='__main__':unittest.main()
