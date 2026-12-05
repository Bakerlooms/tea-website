import importlib.util,pathlib,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('access',ROOT/'tools/bakerlooms-report-access.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Fake:
 def __init__(self,p):self.PROFILE=p/'profile.json';self.ok=True;self.closed=False
 def outside_repo(self,p):return pathlib.Path(p)
 def open_client(self,p):return self
 def close(self):self.closed=True
 def payload(self,*a):return {}
 def fetch_report(self,*a):return ({},None) if self.ok else (None,'error')
class Test(unittest.TestCase):
 def test_configure_only_after_access(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp);key=p/'synthetic.json';key.touch();f=Fake(p);f.ok=False
   with self.assertRaises(RuntimeError):m.configure('12345',key,f)
   self.assertFalse(f.PROFILE.exists());f.ok=True;m.configure('12345',key,f);self.assertTrue(f.PROFILE.exists());self.assertTrue(f.closed)
   with self.assertRaises(ValueError):m.configure('12345',key,f)
   with self.assertRaises(ValueError):m.validate('G-ID',key,f)
if __name__=='__main__':unittest.main()
