import pathlib, re, sqlite3, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
class Test(unittest.TestCase):
 def test_caps_and_expiry(self):
  src=(ROOT/'src/lib/server/security-persistence.mjs').read_text();insert=re.search(r'export const INSERT = `([^`]+)`',src).group(1);purge=re.search(r'export const PURGE = `([^`]+)`',src).group(1)
  with sqlite3.connect(':memory:') as db:
   db.executescript((ROOT/'database/security/005_security_events.proposed.sql').read_text());start='2026-12-05T00:00:00.000Z';now='2026-12-05T00:30:00.000Z';expires='2027-01-04T00:30:00.000Z'
   def add(i,key):return db.execute(insert,(str(i),now,expires,'/api/contact','rejected',403,key,None,'','','IN',None,'','',start,key,'/api/contact',start)).rowcount
   for i in range(5):self.assertEqual(add(i,'key'),1)
   self.assertEqual(add(5,'key'),0)
   for i in range(6,501):self.assertEqual(add(i,str(i)),1)
   self.assertEqual(add(501,'new'),0);self.assertEqual(db.execute(purge,(now,500)).rowcount,0);self.assertEqual(db.execute(purge,(expires,20)).rowcount,20);self.assertEqual(db.execute('SELECT COUNT(*) FROM security_events').fetchone()[0],480)
if __name__=='__main__':unittest.main()
