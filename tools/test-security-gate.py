import importlib.util, unittest
from pathlib import Path
p=Path(__file__).resolve().parent/'bakerlooms-security-gate.py'
s=importlib.util.spec_from_file_location('gate',p);g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
class Tests(unittest.TestCase):
    def test_paths(self):
        for name in ['dist/client/.git/config','dist/client/ga4-service-account.json','dist/client/keystatic/index.html','dist/client/a.js.map','dist/client/data.sql']:
            self.assertTrue(g.forbidden(name,True))
        self.assertFalse(g.forbidden('public/tea.png'));self.assertFalse(g.forbidden('.env.example'));self.assertTrue(g.forbidden('.env.example',True))
    def test_signatures(self):
        s=b'-----BEGIN '+b'PRIVATE KEY-----\n'+b'A'*48
        self.assertTrue(any(p.search(s) for p in g.SECRETS));self.assertFalse(any(p.search(b'G-EXAMPLE1234') for p in g.SECRETS))
    def test_version(self):
        for v in ('7.4.13','7.4.14-beta.1'):
            with self.assertRaises(RuntimeError):g.versions({'packages':{'node_modules/astro':{'version':v}}})
        self.assertTrue(g.versions({'packages':{'node_modules/astro':{'version':'7.4.14'}}}))
if __name__=='__main__':unittest.main()
