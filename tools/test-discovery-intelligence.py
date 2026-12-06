import importlib.util, tempfile, unittest, sqlite3, json
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from datetime import date, datetime, timedelta
spec=importlib.util.spec_from_file_location('intel',Path(__file__).with_name('bakerlooms-discovery-intelligence.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Response:
 status_code=200
 def __init__(self,data):self.data=data
 def json(self):return self.data
class Client:
 def post(self,url,**kw):
  assert url.startswith('https://www.googleapis.com/webmasters/v3/sites/sc-domain%3Abakerlooms.com/') and kw['allow_redirects'] is False and kw['json']['dataState']=='final'
  return Response({'rows':[{'keys':[kw['json']['endDate']],'clicks':4,'impressions':100,'position':2.5}]})
class Tests(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name)/'private.sqlite3';self.d='2020-01-01'
 def tearDown(self):self.t.cleanup()
 def row(self,**kw):return dict(provider='google_search',date=self.d,metric='clicks',value=3)|kw
 def test_import_idempotent_and_correction(self):
  m.save_daily([self.row()],self.p);m.save_daily([self.row(value=7)],self.p)
  with closing(sqlite3.connect(self.p)) as db:self.assertEqual(db.execute('SELECT value FROM daily').fetchall(),[(7.0,)])
 def test_invalid_atomic(self):
  for val in ('nan','inf',-1,2.5):
   with self.assertRaises(ValueError):m.save_daily([self.row(value=val)],self.p)
  with self.assertRaises(ValueError):m.save_daily([self.row(),self.row()],self.p)
  self.assertFalse(self.p.exists())
 def test_unknown_metric(self):
  with self.assertRaises(ValueError):m.validate(self.row(metric='private_ip'))
 def test_api_priority(self):
  m.save_daily([self.row(value=4)],self.p,'google-api');m.save_daily([self.row(value=7)],self.p)
  with closing(sqlite3.connect(self.p)) as db:self.assertEqual(db.execute('SELECT value,evidence FROM daily').fetchone(),(4.0,'google-api'))
 def test_google(self):self.assertEqual(m.pull_google(Client(),7,self.p),3)
 def test_benchmark(self):
  r=dict(zip(m.BENCH,[self.d,'chatgpt','1','1','yes','yes','unknown']));m.benchmark([r],self.p);m.benchmark([r],self.p)
  with closing(sqlite3.connect(self.p)) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM benchmark').fetchone()[0],1)
  with self.assertRaises(ValueError):m.benchmark([r|{'question_id':'99'}],self.p)
 def test_readonly_and_missing(self):
  self.assertIn('No imported',m.report(str,path=self.p));self.assertFalse(self.p.exists());m.save_daily([self.row()],self.p)
  with m.connect(self.p) as db:
   with self.assertRaises(sqlite3.OperationalError):db.execute('DELETE FROM daily')
  self.assertIn('Daily search CTR',m.report(str,path=self.p))
 def test_snapshot(self):
  state=Path(self.t.name)/'state.json';state.write_text(json.dumps({'lastCheckedUTC':'2020-01-01T00:00:00+00:00','status':'HTTP 200','accepted':{'a':'b'},'pending':0}));m.snapshot_indexnow(self.p,state);m.snapshot_indexnow(self.p,state)
  with closing(sqlite3.connect(self.p)) as db:self.assertEqual(db.execute('SELECT accepted_urls FROM indexnow').fetchall(),[(1,)])
 def test_csv(self):
  f=Path(self.t.name)/'x.csv';f.write_text('provider,date,metric,value\ngoogle_search,2020-01-01,clicks,1\n');self.assertEqual(len(m.rows_csv(f,m.FIELDS)),1)
  f.write_text('provider,date,metric,value,private\ngoogle_search,2020-01-01,clicks,1,x\n');self.assertRaises(ValueError,m.rows_csv,f,m.FIELDS)
 def test_no_repo_data(self):self.assertRaises(ValueError,m.outside,m.ROOT/'private.sqlite3')
 def test_connection_closed_and_committed(self):
  with m.connect(self.p,True) as db:
   db.execute("INSERT INTO daily VALUES('google_search','2020-01-01','clicks',3,'owner-import','2020-01-01')")
  with self.assertRaises(sqlite3.ProgrammingError):db.execute('SELECT 1')
  with m.connect(self.p) as reader:self.assertEqual(reader.execute('SELECT value FROM daily').fetchone(),(3.0,))
  with self.assertRaises(sqlite3.ProgrammingError):reader.execute('SELECT 1')
  self.p.unlink();self.assertFalse(self.p.exists())
 def test_connection_closed_and_rolled_back_on_exception(self):
  with self.assertRaisesRegex(RuntimeError,'synthetic rollback'):
   with m.connect(self.p,True) as db:
    db.execute("INSERT INTO daily VALUES('google_search','2020-01-01','clicks',3,'owner-import','2020-01-01')")
    raise RuntimeError('synthetic rollback')
  with self.assertRaises(sqlite3.ProgrammingError):db.execute('SELECT 1')
  with m.connect(self.p) as reader:self.assertEqual(reader.execute('SELECT COUNT(*) FROM daily').fetchone(),(0,))
  self.p.unlink();self.assertFalse(self.p.exists())
 def test_connection_closed_on_schema_failure(self):
  class Broken(sqlite3.Connection):
   def executescript(self,sql):raise sqlite3.OperationalError('synthetic schema failure')
  real=sqlite3.connect;opened=[]
  def broken(*args,**kwargs):
   db=real(*args,factory=Broken,**kwargs);opened.append(db);return db
  with patch.object(m.sqlite3,'connect',side_effect=broken):
   with self.assertRaisesRegex(sqlite3.OperationalError,'synthetic schema failure'):
    with m.connect(self.p,True):self.fail('Must not yield failed connection')
  self.assertEqual(len(opened),1)
  with self.assertRaises(sqlite3.ProgrammingError):opened[0].execute('SELECT 1')
  self.p.unlink();self.assertFalse(self.p.exists())
if __name__=='__main__':unittest.main()
