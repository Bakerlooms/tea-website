import importlib.util,sqlite3,unittest,json
from datetime import datetime,timezone,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('visitor','tools/bakerlooms-visitor-intelligence.py');o=load('owner','tools/bakerlooms-owner.py')
class Tests(unittest.TestCase):
 def test_ist(self):self.assertEqual(m.interval(1,datetime(2026,12,5,19,tzinfo=timezone.utc)),'2026-12-05T18:30:00.000Z')
 def test_sql_insert_and_purge(self):
  db=sqlite3.connect(':memory:');db.executescript((ROOT/'database/schema/007_visitor_intelligence.sql').read_text())
  src=(ROOT/'src/lib/server/visitor-intelligence-store.mjs').read_text();insert=src.split('export const INSERT=`',1)[1].split('`;',1)[0];purge=src.split('export const PURGE_VISITOR=`',1)[1].split('`;',1)[0]
  p=('id','session','2026-12-05T00:00:00.000Z','2027-01-04T00:00:00.000Z','/','{}','{}','[]','2026-12-05T00:00:00.000Z','2026-12-04T23:00:00.000Z','session','2026-12-05T00:00:00.000Z')
  self.assertEqual(db.execute(insert,p).rowcount,1);self.assertEqual(db.execute(insert,p).rowcount,0);self.assertEqual(db.execute(purge,('2027-01-04T00:00:00.000Z',1000)).rowcount,1);db.close()
 def test_reports(self):
  db=sqlite3.connect(':memory:');db.row_factory=sqlite3.Row;db.executescript((ROOT/'database/schema/007_visitor_intelligence.sql').read_text());q=lambda sql:[dict(r) for r in db.execute(sql)]
  orig=m.configs;m.configs=lambda:({'enabled':True,'firstPartyEnabled':True},{'enabled':True,'retainRawIp':True})
  try:
   self.assertIn('No matching records',m.report(q,o.table,'/fixture/',7));now=datetime.now(timezone.utc);t=lambda x:x.isoformat(timespec='milliseconds').replace('+00:00','Z');sid='00000000-0000-4000-8000-000000000002';events=[{'name':'page_view','label':'google','value':1},{'name':'bl_page_engagement','label':'','value':15000}];db.execute('INSERT INTO visitor_intelligence_batches VALUES(?,?,?,?,?,?,?,?)',('fixture',sid,t(now),t(now+timedelta(days=30)),'/',json.dumps({'device':'mobile'}),json.dumps({'city':'<script>bad</script>','network':'Test'}),json.dumps(events)))
   s=m.report(q,o.table,'/fixture/',7);self.assertIn('google',s);self.assertIn('&lt;script&gt;',s);self.assertNotIn('<script>bad',s);self.assertIn('15.0',s);self.assertIn('IST',s);self.assertIn('page_view',m.timeline(q,o.table,sid));self.assertIn('Security event records',m.security(q,o.table));self.assertRaises(ValueError,m.timeline,q,o.table,"' OR 1=1 --")
   db.execute('UPDATE visitor_intelligence_batches SET expires_at=?',(t(now-timedelta(days=1)),));self.assertNotIn('google',m.report(q,o.table,'/fixture/',7));self.assertIn('No matching records',m.timeline(q,o.table,sid))
  finally:m.configs=orig;db.close()
if __name__=='__main__':unittest.main(verbosity=2)
