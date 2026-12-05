"""Handoff privacy gate: isolated Git fixture; never accesses real handoff or production."""
import hashlib, importlib.util, json, os, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
EXPORTER=Path(__file__).resolve().with_name('bakerlooms-handoff.py')
SCHEMA=Path(__file__).resolve().parents[1]/'database/security/005_security_events.proposed.sql'
NAME='database/security/005_security_events.proposed.sql'
class ExportTests(unittest.TestCase):
    def test_export_privacy(self):
        with tempfile.TemporaryDirectory(prefix='handoff-privacy-test-') as t:
            base=Path(t); repo=base/'repo'; repo.mkdir(); home=base/'home';home.mkdir()
            env=dict(os.environ,HOME=str(home),USERPROFILE=str(home))
            def run(*args,expected=0):
                p=subprocess.run([str(x) for x in args],cwd=repo,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
                self.assertEqual(p.returncode,expected,p.stdout+'\n'+p.stderr);return p
            def write(name,data):
                p=repo/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            def commit(message):
                run('git','add','-A');run('git','commit','-qm',message)
            run('git','init','-q');run('git','config','user.name','Test Fixture');run('git','config','user.email','fixture@example.invalid');run('git','config','core.autocrlf','false');run('git','config','commit.gpgsign','false')
            write('AI_WEBSITE_CONTEXT.md',b'Synthetic journal\n')
            for n in ('START_HERE.md','WEBSITE_ENGINEERING_PLAYBOOK.md','INCIDENT_REGISTER.md'):write('docs/'+n,b'Synthetic fixture\n')
            write(NAME,SCHEMA.read_bytes());commit('reviewed proposed schema')
            run(sys.executable,'-X','utf8',EXPORTER)
            out=home/'Bakerlooms-AI-Handoff';pointer=(out/'LATEST.json').read_bytes();latest=json.loads(pointer)
            archive=out/latest['snapshot']/'bakerlooms-source.zip'
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),latest['source_zip_sha256'])
            with zipfile.ZipFile(archive) as z:self.assertEqual(z.read(NAME),SCHEMA.read_bytes())
            write(NAME,SCHEMA.read_bytes()+b'-- changed fixture\n');commit('changed SQL')
            self.assertIn('Reviewed SQL content changed',run(sys.executable,'-X','utf8',EXPORTER,expected=1).stderr)
            self.assertEqual((out/'LATEST.json').read_bytes(),pointer)
            write(NAME,SCHEMA.read_bytes());write('database/security/private.sql',b'-- dummy private dump\n');commit('unreviewed SQL')
            self.assertIn('Tracked path requires private-file review',run(sys.executable,'-X','utf8',EXPORTER,expected=1).stderr)
            self.assertEqual((out/'LATEST.json').read_bytes(),pointer)
            (repo/'database/security/private.sql').unlink();write('.dev.vars',b'SYNTHETIC=fixture\n');commit('unreviewed secret path')
            self.assertIn('Tracked path requires private-file review',run(sys.executable,'-X','utf8',EXPORTER,expected=1).stderr)
            self.assertEqual((out/'LATEST.json').read_bytes(),pointer)
if __name__=='__main__':unittest.main(verbosity=2)
