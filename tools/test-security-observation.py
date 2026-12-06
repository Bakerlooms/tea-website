import importlib.util,unittest,tempfile
from pathlib import Path
from email.message import Message
HERE=Path(__file__).parent
def load(n):
    s=importlib.util.spec_from_file_location(n,HERE/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
O=load('bakerlooms-security-observation.py');C=load('bakerlooms-csp-build.py')
class Tests(unittest.TestCase):
    def test_hsts(self):
        h=Message();self.assertEqual(O.hsts(h),('absent',0));h['Strict-Transport-Security']='max-age=86400';self.assertEqual(O.hsts(h),('plain',86400));h['Strict-Transport-Security']='max-age=0';self.assertEqual(O.hsts(h),('ambiguous',0))
    def test_extended(self):
        h=Message();h['Strict-Transport-Security']='max-age=31536000; includeSubDomains';self.assertEqual(O.hsts(h),('extended',31536000))
    def test_cookie_values_not_retained(self):
        h=Message();h['Set-Cookie']='secret=private-value; Secure; HttpOnly; SameSite=Lax';d=O.cookies(h);self.assertEqual(d['without_secure'],0);self.assertNotIn('private-value',str(d));self.assertNotIn('secret',str(d))
    def test_api_header_checks(self):
        h=Message()
        for k,v in {'Strict-Transport-Security':'max-age=86400','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; object-src 'none'",'Cross-Origin-Resource-Policy':'same-origin','Cache-Control':'no-store','X-XSS-Protection':'0'}.items():h[k]=v
        self.assertEqual(O.summarize('/api/health',200,h)['required_findings'],'');self.assertIn('unexpected-status',O.summarize('/api/health',403,h)['required_findings'])
    def test_script_hash_and_event(self):
        p=C.inspect('<script>console.log("x")</script><script type="application/ld+json">{}</script><script src="/x.js"></script><button onclick="a()">x</button>');self.assertEqual(len(p.hashes),1);self.assertEqual(p.handlers,1)
    def test_javascript_url(self):self.assertEqual(C.inspect('<a href="java&#x09;script:alert(1)">x</a>').js_urls,1)
    def test_build_policy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'index.html').write_text('<script>ok()</script>',encoding='utf-8');(root/'_headers').write_text("/*\n  Content-Security-Policy-Report-Only: default-src 'none'; script-src 'self'; object-src 'none'\n",encoding='utf-8');self.assertEqual(C.prepare(root)[1],1);self.assertIn('sha256-',(root/'_headers').read_text())
    def test_fail_on_handler(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'index.html').write_text('<button onclick="x()">x</button>',encoding='utf-8');(root/'_headers').write_text('unchanged',encoding='utf-8');self.assertRaises(RuntimeError,C.prepare,root);self.assertEqual((root/'_headers').read_text(),'unchanged')
if __name__=='__main__':unittest.main()
