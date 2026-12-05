import importlib.util, tempfile, unittest, subprocess, os
from pathlib import Path
from unittest.mock import patch
s=importlib.util.spec_from_file_location('cleanup',Path(__file__).resolve().parent/'bakerlooms-preview-cleanup.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.r=Path(self.t.name)
        (self.r/'dist/server/.prerender').mkdir(parents=True);(self.r/'.dev.vars').write_text('SYNTHETIC=local-original');(self.r/'dist/server/worker.js').write_text('export default {}');(self.r/'dist/server/.dev.vars').write_text('SYNTHETIC=generated')
    def test_generated_only_and_repeat(self):
        (self.r/'dist/server/.prerender/.dev.vars').write_text('SYNTHETIC=preview');(self.r/'dist/server/.env').write_text('unrecognized');(self.r/'dist/client').mkdir();(self.r/'dist/client/.dev.vars').write_text('unrecognized')
        with patch.object(m,'disposable',return_value=True):
            self.assertEqual(m.clean(self.r),2);self.assertEqual(m.clean(self.r),0)
        self.assertEqual((self.r/'.dev.vars').read_text(),'SYNTHETIC=local-original');self.assertTrue((self.r/'dist/server/worker.js').exists());self.assertTrue((self.r/'dist/server/.env').exists());self.assertTrue((self.r/'dist/client/.dev.vars').exists())
    def test_unapproved_path(self):
        with patch.object(m,'disposable',return_value=False),self.assertRaises(RuntimeError):m.clean(self.r)
        self.assertTrue((self.r/'dist/server/.dev.vars').exists())
    def test_missing_original(self):
        (self.r/'.dev.vars').unlink()
        with patch.object(m,'disposable',return_value=True),self.assertRaises(RuntimeError):m.clean(self.r)
        self.assertTrue((self.r/'dist/server/.dev.vars').exists())
    def test_git_scope(self):
        subprocess.run(['git','init','-q'],cwd=self.r,check=True,capture_output=True);(self.r/'.gitignore').write_text('dist/\n')
        self.assertTrue(m.disposable(self.r,m.TARGETS[0]));subprocess.run(['git','add','-f',m.TARGETS[0]],cwd=self.r,check=True,capture_output=True);self.assertFalse(m.disposable(self.r,m.TARGETS[0]))
    def test_hardlink(self):
        p=self.r/'dist/server/.dev.vars';p.unlink()
        try:os.link(self.r/'.dev.vars',p)
        except OSError:self.skipTest('hard links unavailable')
        with patch.object(m,'disposable',return_value=True),self.assertRaises(RuntimeError):m.clean(self.r)
        self.assertTrue((self.r/'.dev.vars').exists())
if __name__=='__main__':unittest.main()
