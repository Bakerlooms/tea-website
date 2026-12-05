import importlib.util, unittest, tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('dns',Path(__file__).with_name('bakerlooms-dns-preflight.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Preflight(unittest.TestCase):
 def test_records(self):
  x={'Status':0,'Answer':[{'name':'BAKERLOOMS.COM.','type':15,'data':'10 MX.ZOHO.IN.'},{'name':'other.example.','type':15,'data':'10 bad.example.'}]}
  self.assertEqual(m.parse_response(x,m.DOMAIN,'MX')['records'],['10 mx.zoho.in'])
  self.assertEqual(m.parse_response({'Status':0},m.DOMAIN,'MX')['state'],'NODATA');self.assertEqual(m.parse_response({'Status':3},m.DOMAIN,'MX')['state'],'NXDOMAIN');self.assertEqual(m.parse_response({'Status':2},m.DOMAIN,'MX')['state'],'ERROR')
  self.assertRaises(ValueError,m.parse_response,{'Status':0,'TC':True},m.DOMAIN,'MX')
 def test_names(self):
  self.assertEqual(m.safe_name('Zoho._domainkey.Bakerlooms.com.'),'zoho._domainkey.bakerlooms.com')
  for n in ('evil.example','bakerlooms.com.evil.example','https://bakerlooms.com','a b.bakerlooms.com'):self.assertRaises(ValueError,m.safe_name,n)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'snap';p.write_text('zoho._domainkey.bakerlooms.com. TXT example');self.assertEqual(m.from_snapshot(p),['zoho._domainkey.bakerlooms.com'])
 def test_comparison(self):
  def q(provider,name,typ):
   if typ=='MX' and name==m.DOMAIN:return {'state':'PRESENT','status':0,'records':['10 mx.zoho.in']}
   if typ=='TXT' and name==m.DOMAIN:return {'state':'PRESENT','status':0,'records':['"v=spf1 include:zoho.in ~all"']}
   return {'state':'NODATA','status':0,'records':[]}
  rows=m.collect(query=q);s=m.summarize(rows);self.assertEqual(s['mx'],'ZOHO MX observed');self.assertEqual(s['dnssec'],'No DS observed');self.assertEqual(s['apex_spf_record_count'],1);self.assertFalse(s['migration_approved'])
 def test_failure(self):
  def q(provider,name,typ):
   if provider=='google':raise RuntimeError('fixture')
   return {'state':'PRESENT','status':0,'records':['dummy']}
  s=m.summarize(m.collect(query=q));self.assertEqual(s['unverified'],s['query_pairs']);self.assertEqual(s['mx'],'REVIEW');self.assertFalse(s['migration_approved'])
if __name__=='__main__':unittest.main(verbosity=2)
