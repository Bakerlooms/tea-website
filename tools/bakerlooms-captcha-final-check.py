"""Recheck the deployed credential after a secret-only update; no code deploy or secret writes."""
from pathlib import Path
import importlib.util
import datetime
import shutil
import sys
import time
import json
import re

ROOT = Path.cwd()
BASE = '66d1abb04a13fc69b1aebdd216e756abc702e0bd'
REPORT = Path.home() / 'bakerlooms-captcha-final-check.txt'
SELF = 'tools/bakerlooms-captcha-final-check.py'
DOCS = ['AI_WEBSITE_CONTEXT.md', 'docs/INCIDENT_REGISTER.md', 'docs/WEBSITE_ENGINEERING_PLAYBOOK.md']

def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def main():
    REPORT.write_text('Bakerlooms CAPTCHA post-credential verification ' + datetime.datetime.now().isoformat() + '\n', encoding='utf-8')
    h = load('handoff_helpers', 'tools/bakerlooms-handoff-update.py')
    h.REPORT = REPORT
    h.check(h.git('rev-parse', 'HEAD', show=False) == BASE, 'Expected latest handoff revision')
    h.check(h.clean() and h.git('branch', '--show-current', show=False) == 'main', 'Clean main branch')
    h.sync()
    h.verify_export()
    h.check(not (ROOT / SELF).exists(), 'New verification helper path unused')
    m = h.helper()
    v = m.mod('current_verifier', 'tools/bakerlooms-verify.py')
    backup = ROOT / '.backups' / ('captcha-final-check-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for path in DOCS:
        dest = backup / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / path, dest)
    h.log('Private journal backup: ' + str(backup))
    observations = []
    accepted = False
    ready = False
    stage = 'Protected health and endpoint checks'
    try:
        m.health(v)
        # This command is read-only; log only version UUIDs and percentage fields, never binding values.
        try:
            raw = m.wrangler('deployments', 'status', '--name', 'tea-website', '--json', show=False, timeout=60)
            data = json.loads(raw)
            def versions(obj):
                if isinstance(obj, list):
                    for child in obj:
                        yield from versions(child)
                elif isinstance(obj, dict):
                    version = obj.get('version_id')
                    pct = obj.get('percentage')
                    if isinstance(version, str) and re.fullmatch(r'[0-9a-fA-F-]{36}', version) and isinstance(pct, (float, int)):
                        yield version, pct
                    for child in obj.values():
                        if isinstance(child, (list, dict)):
                            yield from versions(child)
            rows = list(dict.fromkeys(versions(data)))
            if rows:
                for version, pct in rows:
                    h.log('Active deployment version: ' + version + '; traffic percentage: ' + str(pct))
                observations.append('Read-only active deployment status: ' + '; '.join(str(x) for x in rows))
            else:
                h.log('Deployment status returned; no recognized version/percentage fields. No raw output recorded.')
        except (Exception, KeyboardInterrupt) as e:
            if isinstance(e, KeyboardInterrupt):
                raise
            h.log('Optional deployment status unavailable (' + type(e).__name__ + '); no settings changed.')
        # Two consecutive rounds with the expected exact invalid-token result.
        # Do not interpret an expired/duplicate response or a missing token as credential recognition.
        consecutive = 0
        for i in range(3):
            refs = m.negative(v)
            detail = 'Round ' + str(i + 1) + ': ' + ', '.join(refs)
            observations.append(detail)
            h.log(detail)
            consecutive = consecutive + 1 if refs == ['TS-01', 'TS-03', 'TS-01', 'TS-03'] else 0
            if consecutive >= 2:
                ready = True
                break
            if i < 2:
                time.sleep(4)
        if ready:
            h.log('Both endpoints consistently recognize credential and reject forged tokens. Proceeding to genuine browser acceptance.')
            stage = 'Genuine browser acceptance'
            accepted = m.browser()
            observations.extend(m.results)
        else:
            h.log('STOP: endpoint responses did not converge. No browser tests or secret changes; investigate version/binding scope next.')
    except (Exception, KeyboardInterrupt) as e:
        observations.extend(x for x in m.results if x not in observations)
        observations.append(stage + ' interrupted: ' + type(e).__name__)
        h.log(observations[-1])
    conclusion = ('Both genuine forms verified with exactly one stored, CAPTCHA-passed test record per form.' if accepted else
                  'Genuine acceptance remains pending or failed; see observations. Do not bypass CAPTCHA.')
    stamp = datetime.datetime.now().isoformat(timespec='seconds')
    entry = ('## ' + stamp + ' - Post-credential deployment verification\n\n'
             '- Prior report: direct Siteverify preflight recognized the secret; secret-only Worker update succeeded; immediate checks returned mixed TS-02/TS-03. Deployment propagation was a hypothesis, not established.\n'
             '- No secret, runtime code, DNS, payment, email or dependency changes in this verification batch.\n'
             '- ' + conclusion + '\n'
             + '\n'.join('- ' + line for line in observations) + '\n'
             '- Evidence: bakerlooms-handoff-update.txt and bakerlooms-captcha-final-check.txt. Current application source remains ee12f25; secret-only deployment version may differ.\n'
             '- Dependency findings (four high, one low), advanced administration, analytics, DNS/email and final Cashfree integration remain outstanding.')
    h.append(DOCS[0], entry)
    h.append(DOCS[1], entry)
    h.append(DOCS[2], '## Credential-only deployment acceptance\n\nAfter a recognized direct provider preflight and a successful secret update, do not immediately rotate or upload the secret again solely because one live request rejects it. Inspect active deployment versions and repeat bounded, harmless negative checks against each affected endpoint. Require consistent invalid-token rejection before genuine browser acceptance. Mixed results can indicate propagation, traffic splitting, binding scope or provider variation; do not assert causation without evidence. Record actual outcomes, not just command success. Never record secret values.')
    shutil.copy2(Path(__file__).resolve(), ROOT / SELF)
    h.commit([*DOCS, SELF], 'Record post-credential CAPTCHA acceptance and engineering lessons')
    h.log(conclusion)
    h.log('Report: ' + str(REPORT))
    return 0 if accepted else 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as e:
        # Do not echo third-party exception text, which could contain confidential configuration.
        message = 'STOP: ' + type(e).__name__ + '. Preserve current files and upload report; do not rerun blindly.'
        print(message, flush=True)
        with REPORT.open('a', encoding='utf-8') as f:
            f.write(message + '\n')
        sys.exit(1)
