import base64,hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
p=Path(__file__).with_name('bakerlooms-discovery-closeout.py');s=importlib.util.spec_from_file_location('closeout',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.f=Path(t.name);self.url=m.B.ORIGIN+'/tea/tea/';self.img=m.B.ORIGIN+'/images/tea.png'
  f=self.f/'images/tea.png';f.parent.mkdir();f.write_bytes(b'asset')
  self.product={'@type':'Product','name':'Tea','description':'Tea blend','sku':'BL-TEA','brand':{'name':'Bakerlooms'},'image':[self.img],'offers':{'@type':'Offer','url':self.url,'price':'99.50','priceCurrency':'INR','availability':'https://schema.org/InStock','itemCondition':'https://schema.org/NewCondition'}}
  self.settings={'paymentsEnabled':True,'onlineOrdersEnabled':True};self.write()
 def write(self):
  for route in ('/','/tea/tea/'):
   p=self.f/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f'<title>Tea</title><meta name="description" content="Tea"><link rel="canonical" href="{m.B.ORIGIN}{route}"><main>Tea</main>'+('<script type="application/ld+json">'+json.dumps(self.product)+'</script>' if route!='/' else ''),encoding='utf-8')
  self.approval={'commerceAccepted':True,'shippingReviewed':True,'returnsReviewed':True,'merchantAccountReviewed':True,'products':{'BL-TEA':{'authenticImage':True,'identifiersReviewed':True,'identifierExists':False,'imageUrl':self.img,'pageHash':m.B.page_hash(m.B.scan(self.f)[self.url][1])}}}
 def test_withhold(self):self.assertEqual(m.product_candidate(self.f,self.approval,{'paymentsEnabled':False})[0],[]);self.assertEqual(m.product_candidate(self.f,{},self.settings)[0],[])
 def test_valid(self):
  rows,issues=m.product_candidate(self.f,self.approval,self.settings);self.assertFalse(issues);self.assertEqual(rows[0]['price'],'99.50 INR');self.assertEqual(rows[0]['identifier_exists'],'no');self.assertNotIn('stock',rows[0])
 def test_missing_offer(self):
  self.product.pop('offers');self.write();self.assertFalse(m.product_candidate(self.f,self.approval,self.settings)[0])
 def test_invalid_offer_and_stale(self):
  self.product['offers']['price']='NaN';self.write();self.assertFalse(m.product_candidate(self.f,self.approval,self.settings)[0]);self.product['offers']['price']='100';self.write();self.approval['products']['BL-TEA']['pageHash']='bad';self.assertFalse(m.product_candidate(self.f,self.approval,self.settings)[0])
 def test_identifier(self):
  self.product['gtin13']='4006381333931';self.write();a=self.approval['products']['BL-TEA'];a.update(identifierExists=True,gtin='4006381333931');self.assertTrue(m.product_candidate(self.f,self.approval,self.settings)[0]);a['gtin']='4006381333930';self.assertFalse(m.product_candidate(self.f,self.approval,self.settings)[0])
 def test_visual(self):
  r={'route':'/','browser':'Chrome','browser_version':'Chrome/130.1','screenshot_sha256':'a'*64};self.assertIn('NO APPROVED',m.compare([r],[])[0]['visual_status']);self.assertEqual(m.compare([r],[r])[0]['visual_status'],'MATCH');self.assertIn('CHANGED',m.compare([r],[dict(r,screenshot_sha256='b'*64)])[0]['visual_status']);self.assertIn('not comparable',m.compare([r],[dict(r,browser_version='Chrome/131.1')])[0]['visual_status'])
 def test_performance_threshold(self):
  r={"route":"/","browser":"Chrome","browser_version":"Chrome/130.1","screenshot_sha256":"a"*64,"load_ms":1000};self.assertIn("load_ms",m.compare([dict(r,load_ms=1500)],[r])[0]["performance_review"]);self.assertIn("No threshold",m.compare([dict(r,load_ms=1200)],[r])[0]["performance_review"])
 def test_observation(self):
  r={'route':'/','document_lang':'en','dom_content_loaded_ms':1,'load_ms':2,'missing_img_alt':0,'empty_buttons':0,'h1':1,'horizontal_overflow':False,'browser_version':'Chrome/130.1','screenshot_sha256':'a'*64,'first_contentful_paint_ms':None,'observed_lcp_ms':None,'observed_layout_shift_sum_milli':0,'unlabelled_controls':0,'broken_images':0,'slow_load_ms':5};self.assertTrue(m.validated_advanced([r],['/']));self.assertFalse(m.validated_advanced([dict(r,slow_load_ms=0)],['/']));self.assertFalse(m.validated_advanced([dict(r,screenshot_sha256=None)],['/']))
 def test_screenshots(self):
  data=b'\x89PNG\r\n\x1a\nexample';row={'route':'/','screenshot_png':base64.b64encode(data).decode(),'screenshot_sha256':hashlib.sha256(data).hexdigest()}
  with patch.object(m,'HOME',self.f):m.save_screenshots([row]);self.assertEqual((self.f/'visual-current/home.png').read_bytes(),data);self.assertNotIn('screenshot_png',row)
if __name__=='__main__':unittest.main()
