"""Close out security release at 40923ba. No scanner exemption, DNS or commercial changes."""
from pathlib import Path
from datetime import datetime,timezone
import contextlib, importlib.util, json, sys
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-security-publication-closeout-results.txt'
SELF='tools/bakerlooms-security-publication-closeout.py'
HELPER='tools/bakerlooms-preview-cleanup.py'
TEST='tools/test-preview-cleanup.py'
GATE='tools/bakerlooms-security-gate.py'
PUBLISH='Publish-Bakerlooms.ps1'
HELPER_SOURCE='"""Remove only documented, disposable Cloudflare local-preview credential artifacts.\nRun AFTER local preview stops, BEFORE the unchanged post-build gate. Never print values.\n"""\nfrom pathlib import Path\nimport os, stat, subprocess, sys\nROOT=Path(__file__).resolve().parent.parent\nTARGETS=(\'dist/server/.dev.vars\',\'dist/server/.prerender/.dev.vars\')\ndef regular_path(root,rel):\n    p=root\n    for part in Path(rel).parts:\n        p=p/part\n        try:s=p.lstat()\n        except FileNotFoundError:return None\n        if stat.S_ISLNK(s.st_mode) or getattr(s,\'st_file_attributes\',0)&0x400:\n            raise RuntimeError(\'Linked or reparse path refused: \'+rel)\n        if p!=root/rel and not stat.S_ISDIR(s.st_mode):raise RuntimeError(\'Unexpected parent: \'+rel)\n    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise RuntimeError(\'Nonregular or multiply linked file refused: \'+rel)\n    return p\n\ndef disposable(root,rel):\n    a=subprocess.run([\'git\',\'ls-files\',\'--\',rel],cwd=root,capture_output=True)\n    b=subprocess.run([\'git\',\'check-ignore\',\'-q\',\'--\',rel],cwd=root,capture_output=True)\n    return a.returncode==0 and not a.stdout and b.returncode==0\n\ndef clean(root=ROOT):\n    root=root.resolve();targets=[]\n    for rel in TARGETS:\n        p=regular_path(root,rel)\n        if p is not None:\n            if not disposable(root,rel):raise RuntimeError(\'Generated path not confirmed ignored and untracked: \'+rel)\n            targets.append((rel,p))\n    if targets and regular_path(root,\'.dev.vars\') is None:raise RuntimeError(\'Original local credential source not found; inspect locally\')\n    for rel,p in targets:\n        if regular_path(root,rel)!=p or not disposable(root,rel):raise RuntimeError(\'Generated path changed before removal: \'+rel)\n        p.unlink();print(\'Removed generated local-preview artifact: \'+rel)\n    for rel in TARGETS:\n        if regular_path(root,rel) is not None:raise RuntimeError(\'Generated artifact remains: \'+rel)\n    print(\'Preview cleanup complete; original credential source untouched. Full post-build scan still required.\')\n    return len(targets)\nif __name__==\'__main__\':\n    try:clean()\n    except Exception as e:print(\'PREVIEW CLEANUP STOP: \'+str(e)[:200],file=sys.stderr);sys.exit(1)\n'
TEST_SOURCE="import importlib.util, tempfile, unittest, subprocess, os\nfrom pathlib import Path\nfrom unittest.mock import patch\ns=importlib.util.spec_from_file_location('cleanup',Path(__file__).resolve().parent/'bakerlooms-preview-cleanup.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\nclass Tests(unittest.TestCase):\n    def setUp(self):\n        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.r=Path(self.t.name)\n        (self.r/'dist/server/.prerender').mkdir(parents=True);(self.r/'.dev.vars').write_text('SYNTHETIC=local-original');(self.r/'dist/server/worker.js').write_text('export default {}');(self.r/'dist/server/.dev.vars').write_text('SYNTHETIC=generated')\n    def test_generated_only_and_repeat(self):\n        (self.r/'dist/server/.prerender/.dev.vars').write_text('SYNTHETIC=preview');(self.r/'dist/server/.env').write_text('unrecognized');(self.r/'dist/client').mkdir();(self.r/'dist/client/.dev.vars').write_text('unrecognized')\n        with patch.object(m,'disposable',return_value=True):\n            self.assertEqual(m.clean(self.r),2);self.assertEqual(m.clean(self.r),0)\n        self.assertEqual((self.r/'.dev.vars').read_text(),'SYNTHETIC=local-original');self.assertTrue((self.r/'dist/server/worker.js').exists());self.assertTrue((self.r/'dist/server/.env').exists());self.assertTrue((self.r/'dist/client/.dev.vars').exists())\n    def test_unapproved_path(self):\n        with patch.object(m,'disposable',return_value=False),self.assertRaises(RuntimeError):m.clean(self.r)\n        self.assertTrue((self.r/'dist/server/.dev.vars').exists())\n    def test_missing_original(self):\n        (self.r/'.dev.vars').unlink()\n        with patch.object(m,'disposable',return_value=True),self.assertRaises(RuntimeError):m.clean(self.r)\n        self.assertTrue((self.r/'dist/server/.dev.vars').exists())\n    def test_git_scope(self):\n        subprocess.run(['git','init','-q'],cwd=self.r,check=True,capture_output=True);(self.r/'.gitignore').write_text('dist/\\n')\n        self.assertTrue(m.disposable(self.r,m.TARGETS[0]));subprocess.run(['git','add','-f',m.TARGETS[0]],cwd=self.r,check=True,capture_output=True);self.assertFalse(m.disposable(self.r,m.TARGETS[0]))\n    def test_hardlink(self):\n        p=self.r/'dist/server/.dev.vars';p.unlink()\n        try:os.link(self.r/'.dev.vars',p)\n        except OSError:self.skipTest('hard links unavailable')\n        with patch.object(m,'disposable',return_value=True),self.assertRaises(RuntimeError):m.clean(self.r)\n        self.assertTrue((self.r/'.dev.vars').exists())\nif __name__=='__main__':unittest.main()\n"

PRE="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','pre')"
POST="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','post')"
CLEAN="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-preview-cleanup.py')"
BUILD="Run-Checked 'npm.cmd' @('run','build')"
LOCAL="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-verify.py','local')"
DEPLOY="Run-Checked 'npx.cmd' @('--no-install','wrangler','deploy')"
def publisher(s):
    if any(s.count(x)!=1 for x in (PRE,POST,BUILD,LOCAL,DEPLOY)):raise RuntimeError('Unexpected publisher anchors')
    if s.count(CLEAN)==0:
        if not s.index(PRE)<s.index(BUILD)<s.index(POST)<s.index(LOCAL)<s.index(DEPLOY):raise RuntimeError('Unexpected original gate ordering')
        s=s.replace(POST+'\n','',1).replace(LOCAL,LOCAL+'\n'+CLEAN+'\n'+POST,1)
    if s.count(CLEAN)!=1 or not s.index(PRE)<s.index(BUILD)<s.index(LOCAL)<s.index(CLEAN)<s.index(POST)<s.index(DEPLOY):raise RuntimeError('Unsafe publication sequence')
    return s

def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    v=load('security','tools/bakerlooms-application-security-update.py');c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py');b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    v.check(v.clean() and v.git('branch','--show-current')=='main','Clean main branch');v.git('merge-base','--is-ancestor','40923ba','HEAD');h.sync();h.verify_export();e.validate_tree(v.git('rev-parse','HEAD'))
    switches=['src/content/analytics/config.json','src/content/security/intelligence.json','src/content/shipping/index.json','src/content/cinematic/config.json','src/content/settings/index.json']
    original={p:(ROOT/p).read_bytes() for p in switches if (ROOT/p).is_file()}
    # Record only original file bytes in process memory to verify no modification; never log values or hashes.
    secret=ROOT/'.dev.vars';secret_before=secret.read_bytes() if secret.is_file() else None
    results={}
    def module(name,fn,deps=()):
        v.check(v.clean(),'Clean shared boundary')
        missing=[d for d in deps if results.get(d,('FAIL',''))[0]!='PASS']
        if missing:results[name]=('SKIP',', '.join(missing));print('SKIP: '+name+'; '+', '.join(missing));return
        print('\n===== '+name+' =====')
        try:r=fn();results[name]=('PASS',str(r or 'verified'))
        except v.SharedStop:raise
        except Exception as ex:results[name]=('FAIL',str(ex)[:220]);print('MODULE FAILED: '+name+' | '+type(ex).__name__+': '+str(ex)[:240])
        v.check(v.clean(),'Clean module exit')
    def invariants():
        v.check(all((ROOT/p).read_bytes()==x for p,x in original.items()),'Business and tracking configuration unchanged')
        v.check((secret.read_bytes() if secret.is_file() else None)==secret_before,'Original local credentials unchanged')
        v.check(v.text(GATE)==v.PAYLOADS[GATE].rstrip()+'\n','Original security scanner unchanged')
    def install():
        s=publisher(v.text(PUBLISH))
        for p,x in ((HELPER,HELPER_SOURCE),(TEST,TEST_SOURCE)):
            v.check(not (ROOT/p).exists() or v.text(p)==x,'Reviewed helper path: '+p);compile(x,p,'exec')
        def verify():
            v.check(publisher(v.text(PUBLISH))==v.text(PUBLISH),'Publisher sequence verified and idempotent');invariants();v.run([sys.executable,'-X','utf8',TEST]);v.run([sys.executable,'-X','utf8','tools/test-security-gate.py'])
        return c.transact('local preview artifact cleanup and guarded publication order',{PUBLISH:s,HELPER:HELPER_SOURCE,TEST:TEST_SOURCE},verify,e)
    module('Permanent preview cleanup and publication sequence',install)
    def patch_floor():
        lock=json.loads(v.text('package-lock.json'))['packages']
        for p,row in lock.items():
            if not p:continue
            name=v.package_name(p)
            if name in ('astro','@astrojs/internal-helpers'):
                floor=v.ver(v.REVIEWED_PATCHES[name]);version=v.ver(row.get('version'));v.check(version is not None and version>=floor,'Reviewed security floor: '+p)
        invariants()
    module('Existing patched dependency and configuration',patch_floor)
    module('Complete application regression suite',b.all_regressions)
    module('Release preflight and dependency audit',lambda:v.run([sys.executable,'-X','utf8',GATE,'pre']),('Permanent preview cleanup and publication sequence','Existing patched dependency and configuration'))
    def build():
        v.npm('run','build');v.run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240);v.run([sys.executable,'-X','utf8',HELPER]);invariants();v.run([sys.executable,'-X','utf8',GATE,'post'])
    module('Production build and output gate',build,('Release preflight and dependency audit',))
    module('Guarded public deployment',lambda:v.run(['powershell.exe','-NoProfile','-File',ROOT/PUBLISH,'-Summary','Verified security patch and preview artifact cleanup'],timeout=1800),('Production build and output gate','Complete application regression suite'))
    module('Live HTTP and CAPTCHA regression',b.live_verify,('Guarded public deployment',))
    invariants();v.check(v.clean(),'Final clean boundary')
    note='\n\n## '+datetime.now(timezone.utc).isoformat(timespec='seconds')+' - Security publication closeout\n\n40923ba: Astro 7.4.14 installed and committed, 61 JS tests and executed Python tests passed, production and full npm audits zero. Build and local HTTP passed. Output gate correctly blocked dist/server/.dev.vars; no evidence of public exposure in report. Cloudflare Vite plugin generates local preview vars beside compiled Worker. Fix: retain preview vars through local smoke tests; remove only two known ignored/untracked generated paths (dist/server/.dev.vars and dist/server/.prerender/.dev.vars), refuse links and nonregular files; preserve original .dev.vars and retain full unmodified scanner. All other private artifacts still fail the gate. Publisher now runs local verification before cleanup and post-build scan. Supersedes older security recovery release sequence; do not replay those historical scripts. No DNS, tracking, stock, price or payment changes. Browser CSP enforcement, comprehensive security review, regulated logging, domain/account security and Cashfree remain pending.\n\n'+'\n'.join('- '+n+': '+r[0]+' — '+r[1][:180] for n,r in results.items())+'\n'
    files={p:v.text(p).rstrip()+note for p in v.JOURNALS};files[SELF]=Path(__file__).read_text(encoding='utf-8-sig')
    c.transact('security publication closeout outcomes and permanent knowledge',files,lambda:None,e)
    v.git('push',show=True);h.sync();v.check(v.clean(),'Final clean source');v.run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export();return results,v.git('rev-parse','--short','HEAD')

if __name__=='__main__':
    REPORT.write_text('Bakerlooms security publication closeout '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[n for n,r in results.items() if r[0]!='PASS'];passed=sum(r[0]=='PASS' for r in results.values())
        print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending: browser CSP enforcement, domain/account security, regulated logging, Cashfree and acceptance. Payments unchanged.');sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:400]+'\n')
        print('FAILED — shared safety or synchronization stopped. Report: '+str(REPORT));sys.exit(1)
