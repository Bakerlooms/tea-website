import io, json, unittest, importlib.util
from pathlib import Path
p=Path(__file__).with_name('bakerlooms-discovery-email.py');s=importlib.util.spec_from_file_location('alerts_email',p);E=importlib.util.module_from_spec(s);s.loader.exec_module(E)
class Tests(unittest.TestCase):
 def test_send(self):
  class Op:
   def open(self,req,timeout):
    d=json.loads(req.data);assert d['to']==E.RECIPIENT and d['from']==E.SENDER;assert 'token' not in req.full_url;return io.BytesIO(json.dumps({'success':True,'result':{'queued':[E.RECIPIENT]}}).encode())
  self.assertEqual(E.send('a'*32,'b'*32,'Subject','Content',Op()),'QUEUED')
 def test_false_success(self):
  class Op:
   def open(self,req,timeout):return io.BytesIO(b'{"success":true,"result":{}}')
  self.assertRaises(RuntimeError,E.send,'a'*32,'b'*32,'Subject','Content',Op())
 def test_signature(self):
  x={'id':'id','first_seen':'one','status':'OPEN'};self.assertEqual(E.signature([x]),E.signature([dict(x,last_seen='later')]));self.assertNotEqual(E.signature([x]),E.signature([dict(x,first_seen='two')]))
if __name__=='__main__':unittest.main()
