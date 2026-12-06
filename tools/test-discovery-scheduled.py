import importlib.util, tempfile, unittest, json, io
from pathlib import Path
from urllib.error import HTTPError
p=Path(__file__).with_name('bakerlooms-discovery-scheduled.py');s=importlib.util.spec_from_file_location('scheduled',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
    def test_date(self):
        self.assertEqual(m.provider_date('/Date(1316156400000-0700)/'),'2011-09-16')
        with self.assertRaises(Exception):m.provider_date('bad')
    def test_site(self):
        self.assertEqual(m.verified_site('fake',lambda *x:[{'Url':'https://bakerlooms.com/','IsVerified':True}]),m.SITE)
        with self.assertRaises(m.SafeError):m.verified_site('fake',lambda *x:[{'Url':'https://bakerlooms.com.evil/','IsVerified':True}])
    def test_api_retry(self):
        class Op:
            n=0
            def open(self,req,timeout):
                self.n+=1
                if self.n==1:raise HTTPError(req.full_url,429,'rate',{},io.BytesIO())
                return io.BytesIO(b'{"d":[]}')
        o=Op();self.assertEqual(m.bing_request('GetCrawlStats','secret',opener=o,sleep=lambda n:None),[]);self.assertEqual(o.n,2)
    def test_api_no_redirect_or_mutation(self):
        self.assertIsNone(m.NoRedirect().redirect_request(None,None,None,None,None,None))
        with self.assertRaises(m.SafeError):m.bing_request('SubmitUrl','secret')
    def test_error_redacted(self):
        class Op:
            def open(self,req,timeout):raise HTTPError(req.full_url,403,'secret',{},io.BytesIO())
        with self.assertRaisesRegex(m.SafeError,'^Bing HTTP 403$'):m.bing_request('GetCrawlStats','secret',opener=Op())
        self.assertEqual(m.safe_reason(ValueError('secret')),'ValueError')
    def test_daily(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.sqlite';r=[{'Date':'2020-01-01','Clicks':2,'Impressions':8}]
            self.assertEqual(m.daily(r,'bing_search',{'Clicks':'clicks','Impressions':'impressions'},p),2)
            m.daily(r,'bing_search',{'Clicks':'clicks','Impressions':'impressions'},p)
            with m.D.connect(p) as db:self.assertEqual(db.execute('select count(*) from daily').fetchone()[0],2)
            p.unlink()
    def test_privacy(self):
        r={'Date':'2020-01-01','Clicks':1,'Impressions':2,'Query':'personal@example.com'}
        self.assertNotIn('personal',str(m.query_summary([r])))
        self.assertEqual(m.page_rows([r,{**r,'Query':'https://bakerlooms.com/cart/'},{**r,'Query':'https://bakerlooms.com/tea/?secret=x'}]),[])
        self.assertEqual(len(m.page_rows([{**r,'Query':'https://bakerlooms.com/tea/'}])),1)
    def test_atomic(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'report.json';m.atomic_json(p,{'count':1});m.atomic_json(p,{'count':2});self.assertEqual(json.loads(p.read_text()),{'count':2})
if __name__=='__main__':unittest.main()
