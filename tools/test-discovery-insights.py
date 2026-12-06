import importlib.util, tempfile, unittest, json, sqlite3
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
p=Path(__file__).with_name('bakerlooms-discovery-insights.py');s=importlib.util.spec_from_file_location('insights',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
U='https://bakerlooms.com/'; DAY='2025-01-01'
class Test(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'private.sqlite';self.evidence=Path(self.temp.name)/'evidence.sqlite';self.state=Path(self.temp.name)/'state.json'
    def tearDown(self):self.temp.cleanup()
    def crawler(self,**kw):return dict(date=DAY,crawler='googlebot',http_bucket='403',requests='2',**kw)
    def test_upsert(self):
        r=self.crawler();m.save('crawler',[r],self.path);r['requests']='5';m.save('crawler',[r],self.path)
        with m.db(self.path) as c:self.assertEqual(c.execute('select requests from crawler').fetchall()[0][0],5)
        with self.assertRaises(sqlite3.ProgrammingError):c.execute('select 1')
        self.path.unlink()
    def test_rejection(self):
        r=self.crawler();r['crawler']='spoofed-googlebot';self.assertRaises(ValueError,m.save,'crawler',[r],self.path)
        r=self.crawler();r['requests']='NaN';self.assertRaises(ValueError,m.save,'crawler',[r],self.path)
        self.assertRaises(ValueError,m.save,'crawler',[self.crawler()]*2,self.path)
        self.assertFalse(self.path.exists())
    def test_citation(self):
        r=dict(start=DAY,end='2025-01-07',url=U,citations='3');m.save('citation',[r],self.path,{U});r['url']=U+'api/secret';self.assertRaises(ValueError,m.save,'citation',[r],self.path,{U})
        with m.db(self.path) as c:self.assertEqual(c.execute('select count(*) from citation').fetchone()[0],1)
    def test_pages(self):
        payload={'rows':[dict(keys=[U],clicks=1,impressions=100,position=8),dict(keys=[U+'api/'],clicks=1,impressions=100,position=8)]}
        with patch.object(m.D,'post',return_value=payload) as f:
            self.assertEqual(m.pull_pages(None,self.path,{U},date(2025,1,31)),1);self.assertEqual(f.call_args.args[2]['dimensions'],['page'])
        with m.db(self.path) as c:self.assertEqual(c.execute('select count(*) from page_window').fetchone()[0],1)
        with patch.object(m.D,'post',return_value={}):m.pull_pages(None,self.path,{U},date(2025,1,31))
        with m.db(self.path) as c:self.assertEqual(c.execute('select count(*) from page_window').fetchone()[0],0);self.assertEqual(c.execute('select rows from page_runs').fetchone()[0],0)
    def test_opportunities(self):
        a=m.opportunities([dict(url=U,clicks=1,impressions=100,position=8),dict(url=U,clicks=0,impressions=0,position=0)]);self.assertIn('Review title',a[0]['action']);self.assertIsNone(a[1]['ctr_percent'])
    def test_warnings(self):
        now=datetime(2025,1,5,tzinfo=timezone.utc);self.state.write_text(json.dumps({'checked_at':'2025-01-01T00:00:00+00:00','checks':{'Bing traffic':{'status':'FAIL'}}}));m.save('crawler',[self.crawler()],self.path)
        with m.D.connect(self.evidence,True) as c:c.execute('INSERT INTO inspection VALUES(?,?,?,?,?)',(U,'2025-01-01T00:00:00+00:00','FAIL','x',''))
        a=m.warnings(self.evidence,self.state,self.path,now);self.assertEqual({x['issue'] for x in a},{'Reporting stale','Retrieval failed','Google indexing review','Crawler response review'})
    def test_decline_and_missing(self):
        end=date(2025,1,31);rows=[dict(provider='google_search',date=str(end-timedelta(days=i)),metric='impressions',value=1 if i<7 else 100) for i in range(14)]
        m.D.save_daily(rows[:-1],self.evidence);self.assertNotIn('Impression decline',[x['issue'] for x in m.warnings(self.evidence,self.state,self.path)])
        m.D.save_daily(rows[-1:],self.evidence);self.assertIn('Impression decline',[x['issue'] for x in m.warnings(self.evidence,self.state,self.path)])
    def test_locale(self):
        r=dict(source_url=U,language='ml-IN',proposed_path='/ml/',review_status='draft');self.assertEqual(len(m.locale_plan([r],{U})),1);self.assertRaises(ValueError,m.locale_plan,[r,r],{U});r['proposed_path']='/api/';self.assertRaises(ValueError,m.locale_plan,[r],{U})
    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with m.db(self.path,True) as c:c.execute('insert into crawler values(?,?,?,?,?)',(DAY,'bingbot','2xx',1,'x'));raise RuntimeError()
        with m.db(self.path) as c:self.assertEqual(c.execute('select count(*) from crawler').fetchone()[0],0)
        self.path.unlink()
    def test_templates(self):
        with patch.object(m.D,'HOME',Path(self.temp.name)):
            m.templates();p=Path(self.temp.name)/'benchmark-worklist.csv';original=p.read_bytes();m.templates();self.assertEqual(p.read_bytes(),original);self.assertEqual(len(p.read_text(encoding='utf-8-sig').splitlines()),41)
if __name__=='__main__':unittest.main()
