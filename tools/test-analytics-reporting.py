import importlib.util, unittest, json, tempfile
from pathlib import Path
from datetime import datetime, timezone
spec=importlib.util.spec_from_file_location('reports',Path(__file__).with_name('bakerlooms-analytics-reporting.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Reports(unittest.TestCase):
 def test_dates(self):
  p=m.payload(7,('deviceCategory',),('sessions',),None,datetime(2026,12,5,20,0,tzinfo=timezone.utc));self.assertEqual(p['dateRanges'],[{'startDate':'2026-11-30','endDate':'2026-12-06'}]);self.assertRaises(ValueError,m.payload,8,(),(),None)
 def test_payload(self):
  p=m.payload(30,('customEvent:bl_source',),('eventCount',),'page_view');self.assertEqual(p['dimensionFilter']['filter']['stringFilter']['value'],'page_view');self.assertEqual(p['limit'],'100')
 def test_render(self):
  d={'rows':[{'dimensionValues':[{'value':'<script>bad</script>'}],'metricValues':[{'value':'42'}]}], 'rowCount':101};s=m.render_report('Test',('deviceCategory',),('sessions',),d,None);self.assertIn('&lt;script&gt;',s);self.assertNotIn('<script>',s);self.assertIn('Top 100',s);self.assertIn('No rows',m.render_report('Test',(),(),{},None))
 def test_api(self):
  class Response:
   status_code=200
   def json(self):return {'rows':[]}
  class Client:
   def post(self,url,**kw):
    assert url=='https://analyticsdata.googleapis.com/v1beta/properties/12345:runReport';assert kw['allow_redirects'] is False;return Response()
  self.assertEqual(m.fetch_report(Client(),'12345',{})[0],{'rows':[]});self.assertRaises(ValueError,m.fetch_report,Client(),'../evil',{})
 def test_paths(self):
  self.assertRaises(ValueError,m.outside_repo,m.ROOT/'credentials.json')
if __name__=='__main__':unittest.main()
