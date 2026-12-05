"""Local release gate. No external scanner installation, no credential contents in output."""
from pathlib import Path
import argparse, hashlib, json, os, re, subprocess, sys
ROOT=Path(__file__).resolve().parent.parent
PRIVATE=Path.home()/'Bakerlooms-security-local'
# Detect high-confidence credential forms, not public IDs, tokens in test fixtures, or general text.
SECRETS=[re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----\s+[A-Za-z0-9+/]{24,}'),re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b'),re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b'),re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b')]
PRIVATE_NAMES={'.git','.dev.vars','.npmrc','credentials.json','ga4-service-account.json','analytics-reporting.json'}
def forbidden(path,build=False):
    parts=Path(path).parts;low=[p.lower() for p in parts];name=low[-1]
    if not build and name=='.npmrc':return False
    if any(p in PRIVATE_NAMES or p.startswith('.dev.vars.') or p=='.env' or p.startswith('.env.') for p in low):
        return not (not build and name.endswith('.example'))
    if name.endswith(('.pem','.p12','.pfx','.key','.sqlite','.sqlite3','.db','.sql.gz')):return True
    if build and 'client' in low and (name.endswith(('.sql','.map','.py')) or any(p in ('keystatic','_keystatic','__keystatic') for p in low)):return True
    return False
def command(args):
    p=subprocess.run(args,cwd=ROOT,capture_output=True,timeout=240)
    if p.returncode:raise RuntimeError('Command failed: '+args[0])
    return p.stdout
def npm_audit(dev):
    npm=['cmd.exe','/d','/c','npm.cmd'] if os.name=='nt' else ['npm']
    p=subprocess.run(npm+['audit','--json','--registry=https://registry.npmjs.org/']+([] if dev else ['--omit=dev']),cwd=ROOT,capture_output=True,timeout=240)
    try:
        d=json.loads(p.stdout);c=d['metadata']['vulnerabilities'];assert isinstance(d['vulnerabilities'],dict) and all(type(c[k]) is int and c[k]>=0 for k in ('total','high','critical'))
    except Exception:raise RuntimeError('npm audit unavailable or invalid; do not treat as clean') from None
    if p.returncode not in (0,1):raise RuntimeError('npm audit transport failed')
    print(('Full' if dev else 'Production')+' npm audit: '+json.dumps(c,sort_keys=True))
    if (c['high'] or c['critical']) if dev else c['total']:raise RuntimeError('Unresolved dependency advisory; review before publication')
    return c
def versions(lock):
    rows=lock.get('packages',{});astro=[v for p,v in rows.items() if p=='node_modules/astro' or p.endswith('/node_modules/astro')]
    if not astro:raise RuntimeError('Astro missing from lockfile')
    for row in astro:
        v=row.get('version','');m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',v)
        if not m or tuple(map(int,m.groups()))<(7,4,14):raise RuntimeError('Astro is below reviewed security floor or version not recognized')
    return rows
def files():
    return [Path(os.fsdecode(p)) for p in command(['git','ls-files','-z','--cached','--others','--exclude-standard']).split(b'\0') if p]
def scan(paths,build=False):
    findings=[];checked=0
    for path in paths:
        full=ROOT/path
        if not full.exists():continue
        if full.is_symlink() or forbidden(path,build):findings.append(str(path)+' (private or unsupported artifact)');continue
        if not full.is_file():continue
        # Public/build and actual app source only: fixtures and updater source embed examples.
        if not build and (not path.parts or path.parts[0] not in ('src','public','.github','.npmrc')):continue
        if full.suffix.lower() not in ('.js','.mjs','.cjs','.ts','.tsx','.jsx','.astro','.html','.json','.css','.txt','.md','.mdoc','.yaml','.yml','.svg',''):continue
        if full.stat().st_size>32*1024*1024:findings.append(str(path)+' (text scan size limit)');continue
        checked+=1
        data=full.read_bytes()
        if any(p.search(data) for p in SECRETS) or (full.name=='.npmrc' and re.search(rb'(?im)^\s*[^\r\n=]*(?:_authToken|_auth|_password)\s*=\s*(?!\$\{)[^\s]+',data)):findings.append(str(path)+' (credential signature)')
    if findings:
        print('\n'.join(findings[:100]));raise RuntimeError('Security scan found blocked paths or signatures; inspect locally')
    print(f'Scanned {checked} text files; high-confidence signatures only, not a full secret audit')
def inventory(rows):
    PRIVATE.mkdir(exist_ok=True)
    data=[{'path':p,'version':r.get('version'),'integrity':r.get('integrity'),'installScript':bool(r.get('hasInstallScript'))} for p,r in sorted(rows.items()) if p]
    (PRIVATE/'dependency-inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    # Review hints; findings are not confirmed vulnerabilities.
    sinks=re.compile(r'\b(?:eval\s*\(|new\s+Function\s*\(|innerHTML\s*=|outerHTML\s*=|set:html\b|dangerouslySetInnerHTML\b|shell\s*=\s*True|child_process\b)')
    hints=[]
    for base in ('src','tools'):
        for p in (ROOT/base).rglob('*'):
            if p.is_file() and p.suffix in ('.ts','.tsx','.js','.mjs','.astro','.py') and (not p.name.startswith(('test-','bakerlooms-')) or p.name in ('bakerlooms-owner.py','bakerlooms-visitor-intelligence.py','bakerlooms-order-operations.py')):
                for i,line in enumerate(p.read_text(encoding='utf-8',errors='replace').splitlines(),1):
                    if sinks.search(line):hints.append({'path':str(p.relative_to(ROOT)),'line':i})
    (PRIVATE/'source-review-hints.json').write_text(json.dumps(hints,indent=2),encoding='utf-8');print('Local dependency inventory and source review hints saved; manual triage required.')
def main():
    a=argparse.ArgumentParser();a.add_argument('phase',choices=['pre','post']);args=a.parse_args()
    if args.phase=='pre':
        rows=versions(json.loads((ROOT/'package-lock.json').read_text(encoding='utf-8')))
        installed=json.loads((ROOT/'node_modules/astro/package.json').read_text(encoding='utf-8'))
        if installed.get('version')!=rows['node_modules/astro'].get('version'):raise RuntimeError('Installed Astro differs from reviewed lock')
        scan(files());inventory(rows);npm_audit(False);npm_audit(True)
    else:
        for p in ('dist/client/index.html','dist/server/wrangler.json'):
            if not (ROOT/p).is_file():raise RuntimeError('Build output missing')
        paths=[p.relative_to(ROOT) for p in (ROOT/'dist').rglob('*') if p.is_file() or p.is_symlink()];scan(paths,True)
        PRIVATE.mkdir(exist_ok=True)
        manifest={str(p):hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths if (ROOT/p).is_file()}
        (PRIVATE/'build-integrity.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Security gate '+args.phase+' passed (limited checks).')
if __name__=='__main__':
    try:main()
    except Exception as e:print('SECURITY GATE STOP: '+str(e)[:240],file=sys.stderr);sys.exit(1)
