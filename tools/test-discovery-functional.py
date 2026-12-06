import importlib.util, tempfile, unittest, json
from pathlib import Path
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
if __name__=='__main__':unittest.main()
