"""Local synthetic tests only; no live customer data or API calls."""
import importlib.util, http.client, threading, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_repeated_rejected_posts(self):
        original=m.query
        def forbidden(*args):raise AssertionError('Rejected request must not query D1')
        m.query=forbidden
        try:
            with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
                th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
                try:
                    port=server.server_port
                    for i in range(24):
                        headers={'Origin':'https://example.invalid','Content-Type':'application/x-www-form-urlencoded'}
                        if i%3==1:headers['Host']='example.invalid';headers['Origin']=f'http://127.0.0.1:{port}'
                        elif i%3==2:headers.pop('Origin')
                        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                        try:
                            c.request('POST',m.PREFIX+'status','id=1&old=new&new=closed&confirm=yes',headers)
                            r=c.getresponse();self.assertEqual(r.status,404);self.assertEqual(r.read(),b'Not found')
                        finally:c.close()
                finally:server.shutdown();th.join()
        finally:m.query=original
    def test_rejection_never_invokes_query(self):
        # Direct handler method with a fake connection: malformed or excessive
        # length/transfer framing must not read any bytes.
        from email.message import Message
        from types import SimpleNamespace
        class Fake:
            def read(self,n):raise AssertionError('Must not read invalid or excessive body')
        for pairs in [[('Content-Length','99999')],[('Content-Length','5'),('Content-Length','5')],[('Content-Length','3'),('Transfer-Encoding','chunked')],[]]:
            headers=Message()
            for k,v in pairs:headers[k]=v
            observed=[];f=SimpleNamespace(headers=headers,rfile=Fake(),send=lambda body,status:observed.append((body,status)))
            m.Handler.reject_post(f);self.assertTrue(f.close_connection);self.assertEqual(observed,[('Not found',404)])
if __name__=='__main__':unittest.main(verbosity=2)
