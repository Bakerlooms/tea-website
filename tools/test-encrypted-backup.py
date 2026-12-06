"""Isolated validation for backup and monitoring helpers; no live service or encryption invocation."""
import importlib.util, pathlib, tempfile, unittest, json
from unittest.mock import patch
BASE=pathlib.Path(__file__).resolve().parent

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,BASE/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
b=load('backup','bakerlooms-encrypted-backup.py')
class Tests(unittest.TestCase):
    def test_recipient(self):
        self.assertTrue(b.valid_recipient('age1'+'q'*58));self.assertTrue(b.valid_recipient('age1pq1'+'q'*1960))
        for s in ['','age1plugin1'+'q'*100,'age1x1'+'q'*55,'ssh-ed25519 test','age1'+'q'*57,'age1'+'q'*57+'\n',None]:self.assertFalse(b.valid_recipient(s))
    def test_external(self):
        with self.assertRaises(RuntimeError):b.external(b.ROOT/'secret')
        with tempfile.TemporaryDirectory() as d:self.assertEqual(b.external(d),pathlib.Path(d).resolve())
    def test_atomic_status(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'status.json';b.atomic_json(p,{'state':'success'});b.atomic_json(p,{'state':'failed'});self.assertEqual(json.loads(p.read_text()),{'state':'failed'});self.assertEqual(list(p.parent.iterdir()),[p])
    def test_name(self):self.assertRegex(b.new_name()+'.age',b.NAME)
    def test_latest(self):
        with tempfile.TemporaryDirectory() as d,patch.object(b,'DEST',pathlib.Path(d)):
            for name in ['bakerlooms-db-20261205-000000-000000.sql.age','bakerlooms-db-20261206-000000-000000.sql.age','zzz.age']:(b.DEST/name).write_bytes(b'x')
            self.assertIn('20261206',b.latest().name)
if __name__=='__main__':unittest.main()
