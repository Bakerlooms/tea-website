"""Bakerlooms security closeout. Run on Windows from the project root.
No DNS, email, payment or production schema changes. One controlled test per form.
"""
from pathlib import Path
from datetime import datetime
import importlib.util, json, re, shutil, subprocess, sys, tempfile, time, uuid, webbrowser

ROOT = Path.cwd()
REPORT = Path.home() / 'bakerlooms-security-closeout.txt'
BASE = '0afea34b2d75908751fb05ef91ada77825f2210c'
LIVE = 'https://tea-website.bakerlooms.workers.dev'
CTX = Path('AI_WEBSITE_CONTEXT.md')
SELF = Path('tools/bakerlooms-security-closeout.py')
OUT = []
JOURNAL = False
STAGE = 'preflight'


def log(s):
    print(s, flush=True)
    with REPORT.open('a', encoding='utf-8') as f:
        f.write(str(s) + '\n')


def note(s):
    OUT.append(s)
    log(s)


def check(ok, s):
    if not ok:
        raise RuntimeError(s)
    log('PASS: ' + s)


def run(args, *, cwd=ROOT, allowed=(0,), show=False, timeout=600):
    p = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    if show:
        if p.stdout: log(p.stdout.rstrip())
        if p.stderr: log(p.stderr.rstrip())
    if p.returncode not in allowed:
        raise RuntimeError(f'{args[0]} failed with exit {p.returncode}')
    return p


def git(*args, **kw):
    return run(['git', *args], **kw).stdout.strip()


def head():
    return git('rev-parse', 'HEAD')


def clean():
    return not git('status', '--porcelain', '--untracked-files=all')


def sync():
    check(git('ls-remote', '--exit-code', 'origin', 'refs/heads/main').split()[0] == head(),
          'GitHub main matches local HEAD')


def npm(*args, **kw):
    return run(['cmd.exe', '/d', '/c', 'npm.cmd', *args], **kw)


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def audit(cwd, label, details=True):
    result = npm('audit', '--omit=dev', '--json', '--registry=https://registry.npmjs.org/',
                 '--force=false', cwd=cwd, allowed=(0, 1), timeout=180)
    data = json.loads(result.stdout)
    counts = data.get('metadata', {}).get('vulnerabilities')
    vulnerabilities = data.get('vulnerabilities')
    check(isinstance(counts, dict) and isinstance(vulnerabilities, dict) and 'total' in counts,
          label + ' audit returned valid advisory data')
    log(label + ' counts: ' + json.dumps(counts, sort_keys=True))
    if details:
        for name, item in sorted(vulnerabilities.items()):
            fix = item.get('fixAvailable')
            if isinstance(fix, dict):
                fix = {k: fix.get(k) for k in ('name', 'version', 'isSemVerMajor')}
            row = {'package': name, 'severity': item.get('severity'), 'direct': item.get('isDirect'),
                   'range': item.get('range'), 'nodes': item.get('nodes'), 'effects': item.get('effects'),
                   'fix': fix, 'via': [({k: x.get(k) for k in ('source', 'name', 'title', 'url', 'severity', 'range')}
                                        if isinstance(x, dict) else x) for x in item.get('via', [])]}
            note(label + ' advisory: ' + json.dumps(row, ensure_ascii=True))
    return counts, vulnerabilities


def version(v):
    m = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)', str(v))
    return tuple(map(int, m.groups())) if m else None


def patch_review(old, new):
    """Narrow allowlist: identical package paths, ordinary patch upgrades only.
    Reject new/missing package nodes, prereleases, major/minor and non-registry changes.
    """
    if old.get('lockfileVersion') != new.get('lockfileVersion'):
        return False, ['lockfile format changed']
    a, b = old.get('packages', {}), new.get('packages', {})
    if not a or set(a) != set(b) or a.get('') != b.get(''):
        return False, ['dependency graph or root manifest changed']
    edits, blocked = [], []
    for path in sorted(a):
        if a[path] == b[path]:
            continue
        before, after = a[path], b[path]
        v, w = before.get('version'), after.get('version')
        if v == w:
            # Even metadata-only changes can alter dependency resolution or install behaviour.
            blocked.append(path + ': metadata changed without version change')
            continue
        x, y = version(v), version(w)
        edits.append(f'{path}: {v} -> {w}')
        if not x or not y or x[:2] != y[:2] or y <= x:
            blocked.append(path + ': not a strictly increasing patch release')
        for entry in (before, after):
            if not str(entry.get('resolved', '')).startswith('https://registry.npmjs.org/') or not entry.get('integrity'):
                blocked.append(path + ': nonstandard registry source or missing integrity')
        if before.get('hasInstallScript', False) != after.get('hasInstallScript', False):
            blocked.append(path + ': install script flag changed')
    return bool(edits) and not blocked, edits + blocked


def improved(before, after):
    return (after['total'] < before['total'] and
            all(after.get(k, 0) <= before.get(k, 0) for k in ('critical', 'high', 'moderate', 'low', 'info')))


def regression():
    run(['node', '--test', 'tools/test-commerce.mjs', 'tools/commerce-db-test.mjs',
         'tools/commerce-webhook-test.mjs', 'tools/test-security.mjs'], show=True)
    npm('run', 'build', show=True)
    run([sys.executable, '-X', 'utf8', 'tools/bakerlooms-verify.py', 'local'], show=True)


def dependency_review():
    global STAGE
    STAGE = 'dependency audit'
    before, _ = audit(ROOT, 'Current production')
    if not before['total']:
        note('Dependency audit currently reports zero production vulnerabilities; no changes needed.')
        return False
    lock = ROOT / 'package-lock.json'
    manifest = ROOT / 'package.json'
    original = lock.read_bytes()
    original_manifest = manifest.read_bytes()
    STAGE = 'isolated npm repair proposal'
    try:
        with tempfile.TemporaryDirectory(prefix='bakerlooms-audit-') as tmp:
            temp = Path(tmp)
            shutil.copy2(lock, temp / lock.name)
            shutil.copy2(manifest, temp / manifest.name)
            # No force, no scripts, no installation into the project.
            npm('audit', 'fix', '--package-lock-only', '--ignore-scripts', '--omit=dev',
                '--force=false', '--registry=https://registry.npmjs.org/', '--json',
                cwd=temp, allowed=(0, 1), timeout=240)
            candidate = (temp / lock.name).read_bytes()
            counts, _ = audit(temp, 'Candidate production')
            ok, diff = patch_review(json.loads(original), json.loads(candidate))
            for item in diff: log('Candidate: ' + item)
            if (temp / manifest.name).read_bytes() != original_manifest:
                ok = False
                log('Candidate rejected: package.json changed.')
            if not ok or not improved(before, counts):
                note('No automatically acceptable dependency repair: candidate must use patch-only upgrades, preserve package paths and manifest, reduce findings and increase no severity count. Actual project dependencies unchanged. Manual advisory review required.')
                return False
    except Exception as exc:
        note('Isolated audit-fix proposal unavailable (' + type(exc).__name__ + '); actual project dependencies unchanged. Manual review required.')
        return False

    STAGE = 'patch installation and local regression'
    backup = ROOT / '.backups' / ('dependency-closeout-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True)
    (backup / lock.name).write_bytes(original)
    (backup / manifest.name).write_bytes(original_manifest)
    log('Dependency backup: ' + str(backup))
    check(clean(), 'Working directory still clean before applying candidate')
    try:
        lock.write_bytes(candidate)
        npm('ci', '--no-audit', '--no-fund', '--force=false', show=True, timeout=600)
        check(manifest.read_bytes() == original_manifest and lock.read_bytes() == candidate,
              'npm ci preserved reviewed manifest and lockfile')
        check(git('diff', '--name-only') == 'package-lock.json' and
              not git('diff', '--cached', '--name-only') and
              not git('ls-files', '--others', '--exclude-standard'), 'Only reviewed lockfile changed')
        git('diff', '--check')
        counts, _ = audit(ROOT, 'Installed production')
        check(improved(before, counts), 'Installed dependency audit improved without increased severity counts')
        regression()
    except Exception as exc:
        note('Candidate failed installation or local regression (' + str(exc)[:200] + '); restoring original lockfile and reinstalling locked dependencies. No publication attempted.')
        lock.write_bytes(original)
        if manifest.read_bytes() != original_manifest:
            # Unexpected manifest changes need human review, not overwriting other work.
            raise RuntimeError('Unexpected manifest modification; lock restored; review package.json before recovery.')
        npm('ci', '--no-audit', '--no-fund', '--force=false', show=True, timeout=600)
        check(clean(), 'Original source restored; clean Git working directory')
        regression()
        note('Original dependencies restored; regression passed. Remaining advisories need manual repair.')
        return False
    note('Reviewed patch-only dependency changes passed installation, audit and local regression. Before: ' + json.dumps(before) + '; after: ' + json.dumps(counts) + '.')
    for item in diff: note('Applied dependency change: ' + item)
    return True


def production_health():
    v = mod('bakerlooms_verify_closeout', 'tools/bakerlooms-verify.py')
    key = ''
    for line in (ROOT / '.dev.vars').read_text(encoding='utf-8-sig').splitlines():
        k, sep, val = line.partition('=')
        if sep and k.strip() == 'DIAG_KEY': key = val.strip().strip('"').strip("'")
    check(bool(key), 'Protected diagnostic key available (not printed)')
    status, body = v.request(LIVE, '/api/health', headers={'x-diag-key': key})
    h = json.loads(body)
    check(status == 200 and h.get('database') == 'bound' and not h.get('databaseError'), 'Production D1 diagnostics')
    check(h.get('turnstile') == 'configured' and h.get('emailProvider') == 'none', 'Turnstile active; email notifications remain inactive')
    return v


def query(sql):
    # SQL is constructed only from fixed literals and locally generated hex marker.
    pkg = ROOT / 'node_modules/wrangler/package.json'
    b = json.loads(pkg.read_text(encoding='utf-8'))['bin']
    cli = pkg.parent / (b['wrangler'] if isinstance(b, dict) else b)
    r = run(['node', cli, 'd1', 'execute', 'DB', '--remote', '--command', sql, '--json'], timeout=90)
    result = json.loads(r.stdout)
    check(bool(result) and result[0].get('success') is True, 'Production D1 verification query')
    return result[0]['results']


def browser():
    global STAGE
    STAGE = 'genuine browser CAPTCHA'
    production_health()
    if input('\nRun genuine browser verification now? Type YES (recommended), or Enter to defer: ').strip().upper() != 'YES':
        note('Genuine browser CAPTCHA acceptance still deferred; security closeout incomplete.')
        return False
    all_ok = True
    for route, source in [('/contact/', 'website'), ('/bulk-order/', 'bulk-order')]:
        marker = 'BL-CAPTCHA-' + uuid.uuid4().hex[:12]
        log('Controlled test marker for ' + route + ': ' + marker)
        sql = ("SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN turnstile='passed' AND source='" + source + "'" +
               (" AND phone='0000000000' AND message LIKE '%WhatsApp: 0000000000%' AND message LIKE '%Quantity required (kg): 25%'" if source == 'bulk-order' else '') +
               " THEN 1 ELSE 0 END),0) AS valid FROM contact_messages WHERE name='Bakerlooms Security Test' AND email='verification@example.invalid' AND instr(message,'" + marker + "')>0")
        check(query(sql)[0]['n'] == 0, 'No pre-existing record for marker')
        log('Open ' + LIVE + route + ' in your normal browser. Submit exactly once:')
        log('Name: Bakerlooms Security Test | Email: verification@example.invalid | Phone: 0000000000')
        if source == 'bulk-order':
            log('Company: Internal Verification Only | Quantity: 25 kg | WhatsApp: Same as phone')
        else:
            log('Subject: Internal security verification')
        log('Message: ' + marker + ' - internal system verification only, not a customer enquiry.')
        webbrowser.open(LIVE + route)
        answer = input('After ONE submission, type DONE if it succeeds, FAIL if it fails, or Enter to defer: ').strip().upper()
        row = query(sql)[0]
        if row['n'] == 1 and row['valid'] == 1:
            note('Genuine browser CAPTCHA and exact stored fields verified for ' + route + '; labelled test retained. Marker: ' + marker)
        else:
            all_ok = False
            note('NOT VERIFIED: ' + route + ' browser acceptance; owner response=' + (answer if answer in ('DONE','FAIL') else 'deferred') + '; matching rows=' + str(row['n']) + '; valid rows=' + str(row['valid']) + '; marker=' + marker + '. Do not repeat blindly.')
            if answer == 'FAIL':
                options = {'1': 'widget missing', '2': 'challenge failed', '3': 'submission rejected', '4': 'other browser error'}
                category = input('Error category: 1 widget missing, 2 challenge failed, 3 submission rejected, 4 other, Enter unknown: ').strip()
                note('Owner-reported form error category: ' + options.get(category, 'unknown'))
    return all_ok


def journal(title):
    original = (ROOT / CTX).read_text(encoding='utf-8-sig')
    date = datetime.now().isoformat(timespec='seconds')
    entry = '\n\n### ' + date + ' - ' + title + '\n\n'
    entry += '- Starting security journal revision: ' + BASE + '.\n'
    entry += '- Prior security batch: 12/12 unit tests and seven SQL rate-limit checks passed; private D1 export restored in isolated SQLite; production security headers and rejection of missing/forged CAPTCHA verified; Razorpay endpoints hard-disabled; production audit reported four high and one low findings. Genuine browser acceptance was not recorded.\n'
    entry += '\n'.join('- ' + s.replace('\r', ' ').replace('\n', ' ') for s in OUT) + '\n'
    entry += '- Commands: npm audit --omit=dev --json; isolated npm audit fix --package-lock-only --ignore-scripts --omit=dev --force=false; apply only reviewed patch candidate, then npm ci, regression and guarded publisher if applicable. No forced or automatic major/minor upgrades.\n'
    entry += '- Evidence: bakerlooms-security-closeout.txt. No secret values, real customer data, private backup or payment credentials recorded. Cashfree remains deferred; Namecheap migration, free email, analytics, advanced console and all previous pending tasks retained.\n'
    (ROOT / CTX).write_text(original.rstrip() + entry, encoding='utf-8', newline='\n')


def publish_docs(title, paths):
    git('add', '--', *map(str, paths))
    git('diff', '--cached', '--check')
    git('commit', '-m', title, show=True)
    git('push', show=True)
    sync()


def main():
    global JOURNAL, STAGE
    check(head() == BASE, 'Expected security journal revision')
    check(git('branch', '--show-current') == 'main' and clean(), 'Clean main branch')
    sync()
    check(not (ROOT / SELF).exists(), 'New closeout helper path unused')
    production_health()
    JOURNAL = True
    changed = dependency_review()
    STAGE = 'record and synchronize dependency review'
    shutil.copy2(Path(__file__).resolve(), ROOT / SELF)
    journal('Security closeout: dependency advisory review')
    if changed:
        git('add', '--', 'package-lock.json', str(CTX), str(SELF))
        git('diff', '--cached', '--check')
        check(set(git('diff', '--cached', '--name-only').splitlines()) == {'package-lock.json', CTX.as_posix(), SELF.as_posix()}, 'Only reviewed patch and documentation staged')
        STAGE = 'guarded dependency publication'
        run(['powershell.exe', '-NoProfile', '-File', str(ROOT / 'Publish-Bakerlooms.ps1'), '-Summary', 'Reviewed patch-only dependency remediation and security closeout'], show=True)
        check(clean(), 'Publisher completed with clean working directory')
        sync()
        OUT.clear()
        note('Reviewed dependency patch deployed and guarded live HTTP checks passed at application revision ' + head() + '. Keystatic browser interaction after dependency changes remains to be checked.')
    else:
        publish_docs('Record dependency advisories and preserve security closeout tool', [CTX, SELF])
        OUT.clear()
        note('No dependency changes deployed. Advisory review retained in previous journal entry.')
    verified = browser()
    STAGE = 'final documentation and handoff'
    journal('Security closeout: actual browser verification')
    publish_docs('Record genuine CAPTCHA acceptance results', [CTX])
    run([sys.executable, '-X', 'utf8', 'tools/bakerlooms-handoff.py'], show=True)
    check(clean(), 'Final working directory clean')
    log('SECURITY CLOSEOUT REPORT COMPLETE. Browser acceptance: ' + ('PASS' if verified else 'PENDING/FAILED') + '. See latest dependency audit; unresolved findings remain pending.')


if __name__ == '__main__':
    REPORT.write_text('Bakerlooms security closeout ' + datetime.now().isoformat() + '\n', encoding='utf-8')
    try:
        main()
    except Exception as exc:
        log('STOP at ' + STAGE + ': ' + (str(exc)[:300] if isinstance(exc, RuntimeError) else type(exc).__name__))
        if JOURNAL:
            try:
                was_clean = clean()
                note('Interrupted at ' + STAGE + '; review report before any retry. Source revision: ' + head() + '.')
                journal('Interrupted security closeout')
                if was_clean:
                    sync()
                    publish_docs('Record interrupted security closeout', [CTX])
                    run([sys.executable, '-X', 'utf8', 'tools/bakerlooms-handoff.py'], show=True)
                else:
                    log('Failure recorded locally; uncommitted work retained for review.')
            except Exception:
                log('Journal synchronization incomplete; retain this report and local work.')
        sys.exit(1)
    finally:
        log('Report: ' + str(REPORT))
