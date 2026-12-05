"""Recover only failed application-security release modules; preserve successful commits.
No DNS, tracking, payment, stock or business settings changes. Fail closed on unreviewed dependencies.
"""
from pathlib import Path
from datetime import datetime,timezone
import contextlib, hashlib, json, sys, importlib.util
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-application-security-recovery-results.txt'
TARGET='tools/bakerlooms-application-security-update.py'
SELF='tools/bakerlooms-application-security-recovery.py'
OLD_SHA='e333b7b42de69ab3530b5d8cd2bb7fc7a4ead84847ab8f9d28d30df32e2e67e1'
NEW_SHA='1c503c2c21a527f32343366f6c81944a1fe9048255435264b1611bf9e89d6890'
OLD="def review_lock(old,new,om,nm):\n    a,b=old.get('packages',{}),new.get('packages',{})\n    check(old.get('lockfileVersion')==new.get('lockfileVersion') and a and set(a)==set(b),'Dependency graph paths and lock format unchanged')\n    expected=json.loads(json.dumps(om));expected['dependencies']['astro']='7.4.14'\n    check(nm==expected,'Only direct Astro manifest pin changed')\n    root=json.loads(json.dumps(a['']));root['dependencies']['astro']='7.4.14'\n    check(b['']==root,'Only reviewed root lock entry changed')\n    check(b['node_modules/astro'].get('version')=='7.4.14','Patched Astro resolved')\n    for p in sorted(a):\n        if not p or a[p]==b[p]:continue\n        x,y=ver(a[p].get('version')),ver(b[p].get('version'))\n        check(x and y and x[:2]==y[:2] and y>x,'Reviewed patch-only dependency change: '+p)\n        check(str(b[p].get('resolved','')).startswith('https://registry.npmjs.org/') and b[p].get('integrity') and not b[p].get('link') and bool(b[p].get('hasInstallScript'))==bool(a[p].get('hasInstallScript')),'Registry, integrity and lifecycle metadata acceptable: '+p)\n    for p,v in b.items():\n        if p=='node_modules/astro' or p.endswith('/node_modules/astro'):\n            check(ver(v.get('version')) is not None and ver(v['version'])>=(7,4,14),'Astro lock floor: '+p)\n"
NEW="# Scope from official astro@7.4.14 release notes (2026-12-01).\nREVIEWED_PATCHES={'astro':'7.4.14','@astrojs/runtime':'0.1.3','@astrojs/vite-plugin-astro':'0.1.4','@astrojs/internal-helpers':'0.13.3'}\nLOCK_FLAGS={'dev','optional','devOptional','peer'}\ndef package_name(p):\n    name=p.rsplit('node_modules/',1)[-1]\n    if not re.fullmatch(r'(?:@[a-z0-9._-]+/)?[a-z0-9._-]+',name) or not p.endswith('node_modules/'+name):raise RuntimeError('Unexpected package path: '+p)\n    return name\n\ndef artifact(row):return {k:v for k,v in row.items() if k not in LOCK_FLAGS}\n\ndef registry_artifact(name,row):\n    # Exact published artifact and HTTPS registry URL; no package lifecycle execution.\n    v=row.get('version');data=json.loads(npm('view',name+'@'+v,'version','dist','--json','--registry=https://registry.npmjs.org/',show=False))\n    dist=data.get('dist',{})\n    check(data.get('version')==v and row.get('resolved')==dist.get('tarball') and row.get('integrity')==dist.get('integrity'),'Registry artifact matches: '+name+'@'+v)\n\ndef review_lock(old,new,om,nm):\n    a,b=old.get('packages',{}),new.get('packages',{})\n    check(old.get('lockfileVersion')==new.get('lockfileVersion')==3 and a and b,'Lockfile format preserved')\n    check({k:v for k,v in old.items() if k!='packages'}=={k:v for k,v in new.items() if k!='packages'},'Non-package lock metadata unchanged')\n    expected=json.loads(json.dumps(om));expected['dependencies']['astro']='7.4.14'\n    check(nm==expected,'Only direct Astro manifest pin changed')\n    root=json.loads(json.dumps(a['']));root['dependencies']['astro']='7.4.14'\n    check(b['']==root,'Only reviewed root lock entry changed')\n    check(b.get('node_modules/astro',{}).get('version')=='7.4.14','Patched Astro resolved')\n    changed=[p for p in sorted(set(a)|set(b)) if p and a.get(p)!=b.get(p)]\n    for p in changed:print('LOCK DIFF: '+p+' | '+str(a.get(p,{}).get('version','absent'))+' -> '+str(b.get(p,{}).get('version','absent')))\n    check(len(changed)<=80,'Bounded dependency graph changes')\n    prior={};after={}\n    for p,row in a.items():\n        if p:prior.setdefault(package_name(p),[]).append(row)\n    for p,row in b.items():\n        if p:after.setdefault(package_name(p),[]).append(row)\n    verified=set()\n    for p in changed:\n        if p not in b:continue\n        row=b[p];name=package_name(p);older=prior.get(name,[])\n        if any(artifact(x)==artifact(row) for x in older):continue\n        target=REVIEWED_PATCHES.get(name);y=ver(row.get('version'))\n        check(target is not None and row.get('version')==target and y is not None and any(ver(x.get('version')) and ver(x['version'])[:2]==y[:2] and ver(x['version'])<y for x in older),'Only named upstream patch versions permitted: '+p)\n        check(str(row.get('resolved','')).startswith('https://registry.npmjs.org/') and bool(re.fullmatch(r'sha512-[A-Za-z0-9+/]+={0,2}',str(row.get('integrity','')))) and not row.get('link') and not row.get('hasInstallScript'),'Registry, integrity and no new lifecycle script: '+p)\n        if name not in verified:registry_artifact(name,row);verified.add(name)\n    for name,rows in prior.items():\n        for row in rows:\n            if any(artifact(row)==artifact(x) for x in after.get(name,[])):continue\n            target=REVIEWED_PATCHES.get(name);x=ver(row.get('version'));y=ver(target)\n            check(target and x and y and x[:2]==y[:2] and x<y and any(z.get('version')==target for z in after.get(name,[])),'Removed artifact only superseded by reviewed patch: '+name)\n    for name,rows in after.items():\n        if name in ('astro','@astrojs/internal-helpers'):\n            floor=ver(REVIEWED_PATCHES[name]);check(all(ver(r.get('version')) is not None and ver(r['version'])>=floor for r in rows),'All '+name+' lock entries meet security floor')\n"

def digest(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def repair(s):
    if digest(s)==NEW_SHA:return s
    if digest(s)!=OLD_SHA or s.count(OLD)!=1:raise RuntimeError('Unknown application updater source; do not overwrite')
    result=s.replace(OLD,NEW,1)
    if digest(result)!=NEW_SHA:raise RuntimeError('Recovery patch digest mismatch')
    compile(result,TARGET,'exec');return result

def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    v=load('application_security',TARGET);c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py');b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    v.check(v.clean() and v.git('branch','--show-current')=='main','Clean main branch');v.git('merge-base','--is-ancestor','a6a37a1','HEAD');h.sync();h.verify_export();e.validate_tree(v.git('rev-parse','HEAD'))
    switches=['src/content/analytics/config.json','src/content/security/intelligence.json','src/content/shipping/index.json','src/content/cinematic/config.json','src/content/settings/index.json']
    original={p:(ROOT/p).read_bytes() for p in switches if (ROOT/p).is_file()}
    old=v.text(TARGET);new=repair(old)
    results={}
    def module(name,fn,deps=()):
        if not v.clean():raise RuntimeError('Unclean shared boundary')
        missing=[d for d in deps if results.get(d,('FAIL',''))[0]!='PASS']
        if missing:results[name]=('SKIP',', '.join(missing));print('SKIP: '+name+'; '+', '.join(missing));return
        print('\n===== '+name+' =====')
        try:res=fn();results[name]=('PASS',str(res or 'verified'))
        except v.SharedStop:raise
        except Exception as ex:results[name]=('FAIL',str(ex)[:240]);print('MODULE FAILED: '+name+' | '+type(ex).__name__+': '+str(ex)[:300])
        if not v.clean():raise RuntimeError('Uncertain shared state after '+name)
    def patch_updater():
        def verify():v.check(v.text(TARGET)==new,'Exact repaired updater');compile(new,TARGET,'exec')
        return c.transact('application security dependency review recovery',{TARGET:new},verify,e)
    module('Permanent dependency review correction',patch_updater)
    v=load('application_security_repaired',TARGET)
    def patch_dependency():
        res=v.dependency(c,e)
        lock=json.loads(v.text('package-lock.json'))['packages']
        for p,row in lock.items():
            if not p:continue
            name=v.package_name(p)
            if name in ('astro','@astrojs/internal-helpers'):
                floor=v.ver(v.REVIEWED_PATCHES[name]);v.check(v.ver(row.get('version')) is not None and v.ver(row['version'])>=floor,'Patched lock floor: '+p)
                installed=ROOT/p/'package.json'
                if installed.is_file():v.check(json.loads(installed.read_text(encoding='utf-8')).get('version')==row['version'],'Installed package matches lock: '+p)
        return res
    module('Astro security patch',patch_dependency,('Permanent dependency review correction',))
    def existing():
        for fn in (v.enquiry_changes,v.commerce_changes,v.headers_changes,v.console_changes,v.gate_changes):
            for p,w in fn().items():v.check(v.text(p)==w.rstrip()+'\n','Preserved installed module: '+p)
        v.check(all((ROOT/p).read_bytes()==value for p,value in original.items()),'Business and tracking configurations unchanged')
    module('Existing security controls and configuration',existing)
    module('Complete application regression suite',b.all_regressions)
    gate='tools/bakerlooms-security-gate.py'
    module('Release preflight and dependency audit',lambda:v.run([sys.executable,'-X','utf8',gate,'pre']),('Astro security patch','Existing security controls and configuration'))
    def build():
        v.npm('run','build');v.run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240);v.run([sys.executable,'-X','utf8',gate,'post'])
    module('Production build and output gate',build,('Release preflight and dependency audit',))
    module('Guarded public deployment',lambda:v.run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Application security recovery and verified Astro patch'],timeout=1800),('Production build and output gate','Complete application regression suite','Existing security controls and configuration'))
    module('Live HTTP and CAPTCHA regression',b.live_verify,('Guarded public deployment',))
    v.check(v.clean(),'Final clean boundary');v.check(all((ROOT/p).read_bytes()==value for p,value in original.items()),'Configuration invariants preserved')
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    note='\n\n## '+stamp+' - Application security release recovery\n\nRevision a6a37a1: dependency candidate rejected by identical lock-path set guard; 61 JS tests and executed Python tests passed; four release modules skipped. Exact original graph delta was not recorded. Official Astro 7.4.14 release lists runtime 0.1.3, vite-plugin-astro 0.1.4 and internal-helpers 0.13.3. Revised guard logs candidate path/version differences and accepts only reviewed package patches and relocations of identical artifacts; exact manifest/root lock, registry integrity, lifecycle, npm ci, audits, build and regression checks remain mandatory. Unknown changes stop deployment.\n\n'+ '\n'.join('- '+n+': '+r[0]+' — '+r[1][:200] for n,r in results.items())+'\n\nNo DNS, payment, tracking or stock changes. Report-only CSP browser acceptance and full security review remain outstanding.\n'
    files={p:v.text(p).rstrip()+note for p in v.JOURNALS};files[SELF]=Path(__file__).read_text(encoding='utf-8-sig')
    c.transact('security recovery outcomes and permanent knowledge',files,lambda:None,e)
    v.git('push',show=True);h.sync();v.check(v.clean(),'Final clean source');v.run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export();return results,v.git('rev-parse','--short','HEAD')

if __name__=='__main__':
    REPORT.write_text('Bakerlooms application security recovery '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[n for n,r in results.items() if r[0]!='PASS'];passed=sum(r[0]=='PASS' for r in results.values())
        print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending: browser CSP enforcement, domain/account security, regulated logging, Cashfree and acceptance. Payments unchanged.');sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:400]+'\n')
        print('FAILED — shared safety or synchronization stopped. Report: '+str(REPORT));sys.exit(1)
