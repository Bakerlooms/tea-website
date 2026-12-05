"""Bakerlooms consolidated application hardening. Run in existing Windows project.
Independent source modules; no DNS, payment or tracking changes. Reviewed dependency patch only.
"""
from pathlib import Path
from datetime import datetime,timezone
import contextlib, importlib.util, json, re, shutil, subprocess, sys, tempfile
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-application-security-results.txt'
SELF='tools/bakerlooms-application-security-update.py'
BASE='755b967'
JOURNALS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
PAYLOADS={'src/lib/server/enquiry-input.mjs': '// Bounded, flat form parsing. Treat text as data; output encoding and prepared SQL remain mandatory.\nconst contact = new Set([\'name\',\'email\',\'phone\',\'subject\',\'message\',\'website\',\'ts\',\'turnstileToken\',\'cf-turnstile-response\']);\nconst bulk = new Set([\'name\',\'company\',\'email\',\'phone\',\'whatsapp\',\'samePhone\',\'quantity\',\'message\',\'website\',\'ts\',\'cf-turnstile-response\',\'turnstileToken\']);\nconst control = /[\\u0000-\\u0008\\u000b\\u000c\\u000e-\\u001f\\u007f]/u;\nconst unpaired = /[\\uD800-\\uDFFF]/u;\nfunction accept(out,key,value,kind){\n  const permitted = kind===\'contact\'?contact:kind===\'bulk\'?bulk:null;\n  if(!permitted?.has(key)||Object.hasOwn(out,key))throw new Error(\'invalid-field\');\n  if(key===\'ts\'&&typeof value===\'number\'&&Number.isSafeInteger(value)&&value>=0)value=String(value);\n  if(typeof value!==\'string\'||value.length>4096||control.test(value)||unpaired.test(value))throw new Error(\'invalid-value\');\n  if(key!==\'message\'&&/[\\r\\n\\t]/u.test(value))throw new Error(\'invalid-line\');\n  out[key]=value;\n}\nexport function flatJson(text,kind){\n  if(typeof text!==\'string\'||text.length>20480)throw new Error(\'invalid-size\');\n  // JSON grammar limited to a flat object of scalars. A sticky token parser detects duplicate decoded keys.\n  let i=0;const out=Object.create(null);\n  const space=()=>{while(i<text.length&&/[ \\t\\r\\n]/.test(text[i]))i++;};\n  const ch=(c)=>{space();if(text[i++]!==c)throw new Error(\'invalid-json\');};\n  const token=/"(?:[^"\\\\\\u0000-\\u001f]|\\\\(?:["\\\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null/y;\n  function read(){space();token.lastIndex=i;const m=token.exec(text);if(!m)throw new Error(\'invalid-json\');i=token.lastIndex;return JSON.parse(m[0]);}\n  ch(\'{\');space();if(text[i]===\'}\'){i++;space();if(i!==text.length)throw new Error(\'invalid-json\');return out;}\n  for(let n=0;n<16;n++){\n    const key=read();if(typeof key!==\'string\')throw new Error(\'invalid-key\');ch(\':\');accept(out,key,read(),kind);space();\n    if(text[i]===\'}\'){i++;space();if(i!==text.length)throw new Error(\'invalid-json\');return out;}\n    ch(\',\');\n  }\n  throw new Error(\'too-many-fields\');\n}\nexport function flatForm(entries,kind){\n  const out=Object.create(null);let n=0;\n  for(const [key,value] of entries){if(++n>16)throw new Error(\'too-many-fields\');accept(out,key,value,kind);}\n  return out;\n}\nexport function formMediaType(header){return String(header||\'\').split(\';\',1)[0].trim().toLowerCase();}\nexport function enquiryEnvelope(request){\n  const h=request.headers;\n  if(h.get(\'sec-fetch-site\')===\'cross-site\')return 403;\n  const coding=h.get(\'content-encoding\');if(coding&&coding.toLowerCase()!==\'identity\')return 415;\n  const length=h.get(\'content-length\');\n  if(length!==null&&(!/^\\d{1,10}$/.test(length)||Number(length)>20480))return 413;\n  return 0;\n}\n', 'tools/test-enquiry-input.mjs': 'import test from \'node:test\';\nimport assert from \'node:assert/strict\';\nimport {flatJson,flatForm,formMediaType,enquiryEnvelope} from \'../src/lib/server/enquiry-input.mjs\';\ntest(\'ordinary Indian names, punctuation and multiline text remain data\',()=>{\n const v=flatJson(JSON.stringify({name:"അരുൺ O\'Neil",message:\'Tea & <sample>\\nNext line\',ts:123,phone:\'+91 1234567890\'}),\'contact\');\n assert.equal(v.name,"അരുൺ O\'Neil");assert.equal(v.message,\'Tea & <sample>\\nNext line\');assert.equal(v.ts,\'123\');assert.equal(Object.getPrototypeOf(v),null);\n});\ntest(\'reject ambiguous, malformed or nested JSON and unknown fields\',()=>{\n for(const s of [\'{"name":"a","name":"b"}\',\'{"name":"a","\\\\u006eame":"b"}\',\'{"__proto__":"x"}\',\'{"message":{}}\',\'{"name":[]}\',\'{"name":null}\',\'{"name":true}\',\'{"name":"x",}\',\'{"name":"x"} trailing\',\'["x"]\',\'{"name":"\\\\ud800"}\'])assert.throws(()=>flatJson(s,\'contact\'));\n});\ntest(\'reject header controls, oversized values and duplicate form fields\',()=>{\n for(const v of [\'a\\r\\nb\',\'a\\0b\',\'a\'.repeat(4097)])assert.throws(()=>flatForm([[\'email\',v]],\'contact\'));\n assert.throws(()=>flatForm([[\'name\',\'a\'],[\'name\',\'b\']],\'contact\'));\n assert.throws(()=>flatForm([[\'message\',new Blob([\'x\'])]],\'contact\'));\n assert.equal(flatForm([[\'company\',\'Example & Co\'],[\'quantity\',\'12.5\'],[\'samePhone\',\'yes\']],\'bulk\').quantity,\'12.5\');\n});\ntest(\'request metadata and exact media type\',()=>{\n const req=(headers)=>new Request(\'https://example.invalid/api/contact\',{method:\'POST\',headers});\n assert.equal(enquiryEnvelope(req({})),0);assert.equal(enquiryEnvelope(req({\'sec-fetch-site\':\'cross-site\'})),403);assert.equal(enquiryEnvelope(req({\'content-encoding\':\'gzip\'})),415);assert.equal(enquiryEnvelope(req({\'content-length\':\'20481\'})),413);\n assert.equal(formMediaType(\'Application/JSON; charset=UTF-8\'),\'application/json\');assert.notEqual(formMediaType(\'text/application/json\'),\'application/json\');\n});\n', 'src/lib/server/commerce-request-json.mjs': '// Limited JSON grammar for commercial browser requests. Do not use on signed webhook bodies.\nexport function boundedCommerceJson(text){\n if(typeof text!==\'string\'||text.length>16384)throw new Error(\'json-size\');\n let i=0,nodes=0;\n const token=/"(?:[^"\\\\\\u0000-\\u001f]|\\\\(?:["\\\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null/y;\n const space=()=>{while(i<text.length&&/[ \\t\\r\\n]/.test(text[i]))i++;};\n const eat=(c)=>{space();if(text[i]===c){i++;return true;}return false;};\n const need=(c)=>{if(!eat(c))throw new Error(\'json-structure\');};\n const scalar=()=>{space();token.lastIndex=i;const m=token.exec(text);if(!m)throw new Error(\'json-token\');i=token.lastIndex;const v=JSON.parse(m[0]);if(typeof v===\'number\'&&!Number.isFinite(v))throw new Error(\'json-number\');if(typeof v===\'string\'&&(v.length>4096||/[\\u0000-\\u0008\\u000b\\u000c\\u000e-\\u001f\\u007f\\uD800-\\uDFFF]/u.test(v)))throw new Error(\'json-string\');return v;};\n function value(depth){\n  if(++nodes>512||depth>8)throw new Error(\'json-complexity\');\n  if(eat(\'{\')){\n   const result=Object.create(null);if(eat(\'}\'))return result;\n   for(let k=0;k<64;k++){\n    const key=scalar();if(typeof key!==\'string\'||key.length>80||[\'__proto__\',\'constructor\',\'prototype\'].includes(key)||Object.hasOwn(result,key))throw new Error(\'json-key\');\n    need(\':\');result[key]=value(depth+1);if(eat(\'}\'))return result;need(\',\');\n   }throw new Error(\'json-fields\');\n  }\n  if(eat(\'[\')){\n   const result=[];if(eat(\']\'))return result;\n   for(let k=0;k<64;k++){result.push(value(depth+1));if(eat(\']\'))return result;need(\',\');}throw new Error(\'json-array\');\n  }\n  return scalar();\n }\n const out=value(0);space();if(i!==text.length||out===null||Array.isArray(out)||typeof out!==\'object\')throw new Error(\'json-root\');return out;\n}\n', 'tools/test-commerce-request-json.mjs': 'import test from \'node:test\';import assert from \'node:assert/strict\';import {boundedCommerceJson as parse} from \'../src/lib/server/commerce-request-json.mjs\';\ntest(\'legitimate cart and customer data preserved\',()=>{const a={items:[{slug:\'bakerlooms-ctc-250g\',qty:2}],pincode:\'695024\',customer:{name:"O\'Neil",address:\'Road, Kerala\'}};assert.equal(JSON.stringify(parse(JSON.stringify(a))),JSON.stringify(a));});\ntest(\'duplicate nested fields, reserved object keys, complexity, invalid JSON and nonfinite numbers refused\',()=>{for(const s of [\'{"items":[{"qty":1,"qty":2}]}\',\'{"\\\\u005f_proto__":{}}\',\'{"constructor":{}}\',\'{"a":1e999}\',\'{"a":"\\\\ud800"}\',\'{"a":1,}\',\'{"a":[1,]}\',\'{"a":1}x\',\'[1]\',\'{"a":\'+ \'[\'.repeat(10)+\'0\'+\']\'.repeat(10)+\'}\',\'{"a":[\'+\'0,\'.repeat(64)+\'0]}\'])assert.throws(()=>parse(s));});\n', 'tools/bakerlooms-security-gate.py': '"""Local release gate. No external scanner installation, no credential contents in output."""\nfrom pathlib import Path\nimport argparse, hashlib, json, os, re, subprocess, sys\nROOT=Path(__file__).resolve().parent.parent\nPRIVATE=Path.home()/\'Bakerlooms-security-local\'\n# Detect high-confidence credential forms, not public IDs, tokens in test fixtures, or general text.\nSECRETS=[re.compile(rb\'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----\\s+[A-Za-z0-9+/]{24,}\'),re.compile(rb\'\\bgh[pousr]_[A-Za-z0-9]{30,}\\b\'),re.compile(rb\'\\bgithub_pat_[A-Za-z0-9_]{40,}\\b\'),re.compile(rb\'\\b(?:AKIA|ASIA)[A-Z0-9]{16}\\b\')]\nPRIVATE_NAMES={\'.git\',\'.dev.vars\',\'.npmrc\',\'credentials.json\',\'ga4-service-account.json\',\'analytics-reporting.json\'}\ndef forbidden(path,build=False):\n    parts=Path(path).parts;low=[p.lower() for p in parts];name=low[-1]\n    if not build and name==\'.npmrc\':return False\n    if any(p in PRIVATE_NAMES or p.startswith(\'.dev.vars.\') or p==\'.env\' or p.startswith(\'.env.\') for p in low):\n        return not (not build and name.endswith(\'.example\'))\n    if name.endswith((\'.pem\',\'.p12\',\'.pfx\',\'.key\',\'.sqlite\',\'.sqlite3\',\'.db\',\'.sql.gz\')):return True\n    if build and \'client\' in low and (name.endswith((\'.sql\',\'.map\',\'.py\')) or any(p in (\'keystatic\',\'_keystatic\',\'__keystatic\') for p in low)):return True\n    return False\ndef command(args):\n    p=subprocess.run(args,cwd=ROOT,capture_output=True,timeout=240)\n    if p.returncode:raise RuntimeError(\'Command failed: \'+args[0])\n    return p.stdout\ndef npm_audit(dev):\n    npm=[\'cmd.exe\',\'/d\',\'/c\',\'npm.cmd\'] if os.name==\'nt\' else [\'npm\']\n    p=subprocess.run(npm+[\'audit\',\'--json\',\'--registry=https://registry.npmjs.org/\']+([] if dev else [\'--omit=dev\']),cwd=ROOT,capture_output=True,timeout=240)\n    try:\n        d=json.loads(p.stdout);c=d[\'metadata\'][\'vulnerabilities\'];assert isinstance(d[\'vulnerabilities\'],dict) and all(type(c[k]) is int and c[k]>=0 for k in (\'total\',\'high\',\'critical\'))\n    except Exception:raise RuntimeError(\'npm audit unavailable or invalid; do not treat as clean\') from None\n    if p.returncode not in (0,1):raise RuntimeError(\'npm audit transport failed\')\n    print((\'Full\' if dev else \'Production\')+\' npm audit: \'+json.dumps(c,sort_keys=True))\n    if (c[\'high\'] or c[\'critical\']) if dev else c[\'total\']:raise RuntimeError(\'Unresolved dependency advisory; review before publication\')\n    return c\ndef versions(lock):\n    rows=lock.get(\'packages\',{});astro=[v for p,v in rows.items() if p==\'node_modules/astro\' or p.endswith(\'/node_modules/astro\')]\n    if not astro:raise RuntimeError(\'Astro missing from lockfile\')\n    for row in astro:\n        v=row.get(\'version\',\'\');m=re.fullmatch(r\'(\\d+)\\.(\\d+)\\.(\\d+)\',v)\n        if not m or tuple(map(int,m.groups()))<(7,4,14):raise RuntimeError(\'Astro is below reviewed security floor or version not recognized\')\n    return rows\ndef files():\n    return [Path(os.fsdecode(p)) for p in command([\'git\',\'ls-files\',\'-z\',\'--cached\',\'--others\',\'--exclude-standard\']).split(b\'\\0\') if p]\ndef scan(paths,build=False):\n    findings=[];checked=0\n    for path in paths:\n        full=ROOT/path\n        if not full.exists():continue\n        if full.is_symlink() or forbidden(path,build):findings.append(str(path)+\' (private or unsupported artifact)\');continue\n        if not full.is_file():continue\n        # Public/build and actual app source only: fixtures and updater source embed examples.\n        if not build and (not path.parts or path.parts[0] not in (\'src\',\'public\',\'.github\',\'.npmrc\')):continue\n        if full.suffix.lower() not in (\'.js\',\'.mjs\',\'.cjs\',\'.ts\',\'.tsx\',\'.jsx\',\'.astro\',\'.html\',\'.json\',\'.css\',\'.txt\',\'.md\',\'.mdoc\',\'.yaml\',\'.yml\',\'.svg\',\'\'):continue\n        if full.stat().st_size>32*1024*1024:findings.append(str(path)+\' (text scan size limit)\');continue\n        checked+=1\n        data=full.read_bytes()\n        if any(p.search(data) for p in SECRETS) or (full.name==\'.npmrc\' and re.search(rb\'(?im)^\\s*[^\\r\\n=]*(?:_authToken|_auth|_password)\\s*=\\s*(?!\\$\\{)[^\\s]+\',data)):findings.append(str(path)+\' (credential signature)\')\n    if findings:\n        print(\'\\n\'.join(findings[:100]));raise RuntimeError(\'Security scan found blocked paths or signatures; inspect locally\')\n    print(f\'Scanned {checked} text files; high-confidence signatures only, not a full secret audit\')\ndef inventory(rows):\n    PRIVATE.mkdir(exist_ok=True)\n    data=[{\'path\':p,\'version\':r.get(\'version\'),\'integrity\':r.get(\'integrity\'),\'installScript\':bool(r.get(\'hasInstallScript\'))} for p,r in sorted(rows.items()) if p]\n    (PRIVATE/\'dependency-inventory.json\').write_text(json.dumps(data,indent=2),encoding=\'utf-8\')\n    # Review hints; findings are not confirmed vulnerabilities.\n    sinks=re.compile(r\'\\b(?:eval\\s*\\(|new\\s+Function\\s*\\(|innerHTML\\s*=|outerHTML\\s*=|set:html\\b|dangerouslySetInnerHTML\\b|shell\\s*=\\s*True|child_process\\b)\')\n    hints=[]\n    for base in (\'src\',\'tools\'):\n        for p in (ROOT/base).rglob(\'*\'):\n            if p.is_file() and p.suffix in (\'.ts\',\'.tsx\',\'.js\',\'.mjs\',\'.astro\',\'.py\') and (not p.name.startswith((\'test-\',\'bakerlooms-\')) or p.name in (\'bakerlooms-owner.py\',\'bakerlooms-visitor-intelligence.py\',\'bakerlooms-order-operations.py\')):\n                for i,line in enumerate(p.read_text(encoding=\'utf-8\',errors=\'replace\').splitlines(),1):\n                    if sinks.search(line):hints.append({\'path\':str(p.relative_to(ROOT)),\'line\':i})\n    (PRIVATE/\'source-review-hints.json\').write_text(json.dumps(hints,indent=2),encoding=\'utf-8\');print(\'Local dependency inventory and source review hints saved; manual triage required.\')\ndef main():\n    a=argparse.ArgumentParser();a.add_argument(\'phase\',choices=[\'pre\',\'post\']);args=a.parse_args()\n    if args.phase==\'pre\':\n        rows=versions(json.loads((ROOT/\'package-lock.json\').read_text(encoding=\'utf-8\')))\n        installed=json.loads((ROOT/\'node_modules/astro/package.json\').read_text(encoding=\'utf-8\'))\n        if installed.get(\'version\')!=rows[\'node_modules/astro\'].get(\'version\'):raise RuntimeError(\'Installed Astro differs from reviewed lock\')\n        scan(files());inventory(rows);npm_audit(False);npm_audit(True)\n    else:\n        for p in (\'dist/client/index.html\',\'dist/server/wrangler.json\'):\n            if not (ROOT/p).is_file():raise RuntimeError(\'Build output missing\')\n        paths=[p.relative_to(ROOT) for p in (ROOT/\'dist\').rglob(\'*\') if p.is_file() or p.is_symlink()];scan(paths,True)\n        PRIVATE.mkdir(exist_ok=True)\n        manifest={str(p):hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths if (ROOT/p).is_file()}\n        (PRIVATE/\'build-integrity.json\').write_text(json.dumps(manifest,indent=2),encoding=\'utf-8\')\n    print(\'Security gate \'+args.phase+\' passed (limited checks).\')\nif __name__==\'__main__\':\n    try:main()\n    except Exception as e:print(\'SECURITY GATE STOP: \'+str(e)[:240],file=sys.stderr);sys.exit(1)\n', 'tools/test-security-gate.py': "import importlib.util, unittest\nfrom pathlib import Path\np=Path(__file__).resolve().parent/'bakerlooms-security-gate.py'\ns=importlib.util.spec_from_file_location('gate',p);g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\nclass Tests(unittest.TestCase):\n    def test_paths(self):\n        for name in ['dist/client/.git/config','dist/client/ga4-service-account.json','dist/client/keystatic/index.html','dist/client/a.js.map','dist/client/data.sql']:\n            self.assertTrue(g.forbidden(name,True))\n        self.assertFalse(g.forbidden('public/tea.png'));self.assertFalse(g.forbidden('.env.example'));self.assertTrue(g.forbidden('.env.example',True))\n    def test_signatures(self):\n        s=b'-----BEGIN '+b'PRIVATE KEY-----\\n'+b'A'*48\n        self.assertTrue(any(p.search(s) for p in g.SECRETS));self.assertFalse(any(p.search(b'G-EXAMPLE1234') for p in g.SECRETS))\n    def test_version(self):\n        for v in ('7.4.13','7.4.14-beta.1'):\n            with self.assertRaises(RuntimeError):g.versions({'packages':{'node_modules/astro':{'version':v}}})\n        self.assertTrue(g.versions({'packages':{'node_modules/astro':{'version':'7.4.14'}}}))\nif __name__=='__main__':unittest.main()\n", 'docs/SECURITY_HARDENING.md': "# Security hardening and release acceptance\n\nScope: Bakerlooms application and local administrative tooling, independent of DNS migration. No provider switches, DNS records, payment activation, raw IP security settings or stock data changed by this batch.\n\n## Controls\n- GHSA-3285-4h5r-3q5x (2 Dec 2026): Astro 7.4.14 is the minimum patched release for this advisory. Applicability depends on Astro Actions authorization patterns. Use handler-level checks. A compatible patch candidate must retain graph paths, reject unreviewed sources, major/minor upgrades and new lifecycle scripts; install without lifecycle scripts; verify build and local runtime. Never force an audit fix. New advisories still need review.\n- Enquiry APIs: bounded flat JSON/form parser rejects duplicate decoded keys, unknown keys, nested values, non-text form parts, controls and malformed Unicode; exact media type and cross-site/compressed request checks; keep existing per-field validation, CAPTCHA and atomic rate limits. This is not a blacklist of SQL/HTML words. Parameterized queries and output encoding remain required. Commerce, visitor event and payment payloads have different schemas and must not use this flat form parser. Commerce browser requests separately reject duplicate keys, reserved prototype-related keys, nested complexity, nonfinite numbers and malformed text while retaining existing business validation. This parser does not alter raw signed webhook bodies. Visitor endpoint retains existing schema checks; its further parser audit remains open.\n- Existing API CSP gains default-src none; static public responses get an additional report-only candidate CSP, not enforcement. Browser developer console inspection required with consent states, Turnstile, analytics, articles, cinematic media and eventual Cashfree. No CSP report payload collection is enabled. Do not add unsafe-inline or unsafe-eval to script-src to silence findings. Use measured hashes/nonces or external scripts and exact origins before enforcement. Keep the existing enforced anti-framing, object and base restrictions. Test all actual response paths; static headers may not apply to Worker-generated pages.\n- Local console: deny cross-site and same-site fetch metadata (local same-origin, direct navigation and non-browser requests still use existing token/Host/Origin checks), verify escaping and CSV regressions. This does not protect against compromised owner computer, extensions or credentials.\n- Publisher security gate: before build, check Astro lock floor, high-confidence secret signatures/private file paths, dependency inventory and npm audit (zero production findings; zero high/critical full-tree findings). After build, scan output and record local SHA-256 manifest; block client admin, source maps, database files and credential signatures. Gate unavailable is not pass. Audit only sees known advisories; inventory is not a formal CycloneDX SBOM. Source hints are limited static heuristics, not a certified scan. No raw values printed. Local reports outside repository: ~/Bakerlooms-security-local. For production deployment continue existing live HTTP verification; no destructive scans or synthetic payments on live customer data.\n\n## Owner actions and residual launch gates\n- Confirm Namecheap and Cloudflare MFA/passkeys and registrar lock; GitHub MFA, least-privilege access and alerts; Zoho/GA4/Clarity/Cashfree/email-provider MFA where supported. Secure Windows, device encryption, Defender and updates. Restrict private credentials/backup paths to authorized account. Never share JSON keys. Revoke and rotate compromised credentials immediately.\n- After active zone: compare DNS and test external inbound/outbound Zoho delivery; attach Worker custom domains, validate HTTPS and TLS, canonical URLs, Turnstile host list. Cloudflare Free Managed rules and selective endpoint-specific WAF/rate limit; don't challenge gateway webhooks or search crawlers indiscriminately. Only after tests restrict alternate Workers and preview routes. DNSSEC after migration stable; DMARC monitor then enforce after all legitimate senders aligned; HSTS initially short after HTTPS, no preload or includeSubDomains until all subdomains verified. No blanket Bot Fight Mode before Cashfree compatibility. Zone controls are not installed by application batch.\n- Review all API handlers and output sinks, especially stored enquiry messages, quote/status, visitor event schema, future order lookup, payment callbacks and outbound mail. Review SQL binding, HTML escaping, URL allowlists, SSRF, CSRF, resource quotas, replay and no caching. Validate private order access independently of order number. Test genuine browser flows, DAST in isolated local/staging only, secret scanning with vetted Gitleaks and SAST/OSV/ZAP as available. Do not assume every historical attack is prevented. Scope and evidence must be recorded per control.\n- Keep live Cashfree disabled until sandbox signature, exact amount/currency, reconciliation, late events, idempotency, stock reservations/deductions, refund authorization and fulfilment tests pass. Verify script restrictions for checkout; no card entry on our site.\n- Expanded security IP logging stays off until purpose/retention, applicable CERT-In/DPDP obligations including India log storage, trusted edge metadata and cron verified. Do not log raw input payloads, credentials, card data or unnecessary customer identifiers. No blanket fingerprinting. No automatic accusation based on location/ISP.\n- Configure recurring security audit/monitoring only after choosing secure execution environment, quotas and notification channel. Existing gate runs on guarded publication; no daily task or remote alert service installed by this batch. Check known exploited vulnerabilities and provider advisories regularly. Use trusted tooling with reviewed versions; never install arbitrary scanners with elevated permissions.\n- Backup: existing private D1 backup and isolated restore tools. Verify backup retention, local encryption, access controls and offline recovery before scheduling automatic copies. Do not restore live data casually. A passing database backup test is not proof of a current production backup.\n\n## Incident response\n1. Preserve time, deployment ID, relevant logs and transaction references privately; do not collect secrets or unnecessary PII. Identify affected scope and potential customer impact.\n2. Contain through approved dashboard controls (disable checkout or affected routes, isolate compromised deployment, revoke sessions, restrict tokens). Do not remove forensic evidence or indiscriminately block customers.\n3. Rotate affected credentials, patch root cause, restore reviewed code, restore verified backup only with explicit owner approval and reconciliation plan. Reconcile Cashfree independently before resuming orders.\n4. Document incident and verify applicable notification obligations with counsel. CERT-In directions require specified incidents within six hours for covered entities and 180-day ICT log retention; assess applicability and storage jurisdiction. Do not delay required notifications pending complete investigation.\n5. Test all impacted operations and record actual outcomes before resuming. No security certification or claim of invulnerability.\n\n## References\n- https://github.com/withastro/astro/security/advisories/GHSA-3285-4h5r-3q5x\n- https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html\n- https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html\n- https://docs.npmjs.com/cli/commands/npm-ci/\n- https://docs.npmjs.com/cli/commands/npm-audit/\n"}

def load(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run(args,timeout=300,show=True,cwd=None,allowed=(0,)):
    r=subprocess.run([str(x) for x in args],cwd=cwd or ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if show:
        if r.stdout:print(r.stdout.rstrip())
        if r.stderr:print(r.stderr.rstrip())
    if r.returncode not in allowed:raise RuntimeError(Path(str(args[0])).name+' exit '+str(r.returncode))
    return r.stdout.strip()
def git(*args,show=False):return run(['git',*args],show=show)
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
    print('PASS: '+msg)
def text(p):return (ROOT/p).read_text(encoding='utf-8-sig')
def clean():return not git('status','--porcelain','--untracked-files=all')
def patch(s,a,b):
    if s.count(a)!=1:raise RuntimeError('Unexpected source anchor: '+a[:90])
    return s.replace(a,b,1)
def new(p):
    if (ROOT/p).exists() and text(p)!=PAYLOADS[p].rstrip()+'\n':raise RuntimeError('Unexpected existing source: '+p)
    return PAYLOADS[p]
def npm(*a,**kw):return run(['cmd.exe','/d','/c','npm.cmd',*a],timeout=kw.pop('timeout',600),**kw)
def ver(s):
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',str(s));return tuple(map(int,m.groups())) if m else None

# Scope from official astro@7.4.14 release notes (2026-12-01).
REVIEWED_PATCHES={'astro':'7.4.14','@astrojs/runtime':'0.1.3','@astrojs/vite-plugin-astro':'0.1.4','@astrojs/internal-helpers':'0.13.3'}
LOCK_FLAGS={'dev','optional','devOptional','peer'}
def package_name(p):
    name=p.rsplit('node_modules/',1)[-1]
    if not re.fullmatch(r'(?:@[a-z0-9._-]+/)?[a-z0-9._-]+',name) or not p.endswith('node_modules/'+name):raise RuntimeError('Unexpected package path: '+p)
    return name

def artifact(row):return {k:v for k,v in row.items() if k not in LOCK_FLAGS}

def registry_artifact(name,row):
    # Exact published artifact and HTTPS registry URL; no package lifecycle execution.
    v=row.get('version');data=json.loads(npm('view',name+'@'+v,'version','dist','--json','--registry=https://registry.npmjs.org/',show=False))
    dist=data.get('dist',{})
    check(data.get('version')==v and row.get('resolved')==dist.get('tarball') and row.get('integrity')==dist.get('integrity'),'Registry artifact matches: '+name+'@'+v)

def review_lock(old,new,om,nm):
    a,b=old.get('packages',{}),new.get('packages',{})
    check(old.get('lockfileVersion')==new.get('lockfileVersion')==3 and a and b,'Lockfile format preserved')
    check({k:v for k,v in old.items() if k!='packages'}=={k:v for k,v in new.items() if k!='packages'},'Non-package lock metadata unchanged')
    expected=json.loads(json.dumps(om));expected['dependencies']['astro']='7.4.14'
    check(nm==expected,'Only direct Astro manifest pin changed')
    root=json.loads(json.dumps(a['']));root['dependencies']['astro']='7.4.14'
    check(b['']==root,'Only reviewed root lock entry changed')
    check(b.get('node_modules/astro',{}).get('version')=='7.4.14','Patched Astro resolved')
    changed=[p for p in sorted(set(a)|set(b)) if p and a.get(p)!=b.get(p)]
    for p in changed:print('LOCK DIFF: '+p+' | '+str(a.get(p,{}).get('version','absent'))+' -> '+str(b.get(p,{}).get('version','absent')))
    check(len(changed)<=80,'Bounded dependency graph changes')
    prior={};after={}
    for p,row in a.items():
        if p:prior.setdefault(package_name(p),[]).append(row)
    for p,row in b.items():
        if p:after.setdefault(package_name(p),[]).append(row)
    verified=set()
    for p in changed:
        if p not in b:continue
        row=b[p];name=package_name(p);older=prior.get(name,[])
        if any(artifact(x)==artifact(row) for x in older):continue
        target=REVIEWED_PATCHES.get(name);y=ver(row.get('version'))
        check(target is not None and row.get('version')==target and y is not None and any(ver(x.get('version')) and ver(x['version'])[:2]==y[:2] and ver(x['version'])<y for x in older),'Only named upstream patch versions permitted: '+p)
        check(str(row.get('resolved','')).startswith('https://registry.npmjs.org/') and bool(re.fullmatch(r'sha512-[A-Za-z0-9+/]+={0,2}',str(row.get('integrity','')))) and not row.get('link') and not row.get('hasInstallScript'),'Registry, integrity and no new lifecycle script: '+p)
        if name not in verified:registry_artifact(name,row);verified.add(name)
    for name,rows in prior.items():
        for row in rows:
            if any(artifact(row)==artifact(x) for x in after.get(name,[])):continue
            target=REVIEWED_PATCHES.get(name);x=ver(row.get('version'));y=ver(target)
            check(target and x and y and x[:2]==y[:2] and x<y and any(z.get('version')==target for z in after.get(name,[])),'Removed artifact only superseded by reviewed patch: '+name)
    for name,rows in after.items():
        if name in ('astro','@astrojs/internal-helpers'):
            floor=ver(REVIEWED_PATCHES[name]);check(all(ver(r.get('version')) is not None and ver(r['version'])>=floor for r in rows),'All '+name+' lock entries meet security floor')

def dependency(c,e):
    man='package.json';lock='package-lock.json';om=json.loads(text(man));old=json.loads(text(lock));v=ver(old.get('packages',{}).get('node_modules/astro',{}).get('version'))
    check(v is not None,'Recognized installed lockfile version')
    def installed():
        data=json.loads(text('node_modules/astro/package.json'));check(ver(data.get('version')) is not None and ver(data['version'])>=(7,4,14),'Installed Astro patched');npm('run','build');run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240)
    if v>=(7,4,14):
        for p,row in old['packages'].items():
            if p=='node_modules/astro' or p.endswith('/node_modules/astro'):check(ver(row.get('version')) is not None and ver(row['version'])>=(7,4,14),'All Astro entries meet floor')
        installed();return 'already patched'
    check(v==(7,4,13),'Unexpected Astro baseline; manual compatibility review required')
    with tempfile.TemporaryDirectory(prefix='bakerlooms-reviewed-astro-') as d:
        tmp=Path(d);shutil.copy2(ROOT/man,tmp/man);shutil.copy2(ROOT/lock,tmp/lock)
        npm('install','astro@7.4.14','--save-exact','--package-lock-only','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org/','--force=false',cwd=tmp)
        nm=json.loads((tmp/man).read_text(encoding='utf-8'));candidate=json.loads((tmp/lock).read_text(encoding='utf-8'));review_lock(old,candidate,om,nm)
        edits={man:(tmp/man).read_bytes(),lock:(tmp/lock).read_bytes()}
    def verify():
        npm('ci','--ignore-scripts','--no-audit','--no-fund','--force=false','--registry=https://registry.npmjs.org/');installed()
    before=git('rev-parse','HEAD')
    try:return c.transact('reviewed Astro security patch',edits,verify,e)
    except Exception:
        # Restore runtime dependency tree only if the module transaction actually rolled back both tracked files.
        if git('rev-parse','HEAD')==before and clean() and json.loads(text(lock))==old and json.loads(text(man))==om:
            try:npm('ci','--ignore-scripts','--no-audit','--no-fund','--force=false','--registry=https://registry.npmjs.org/');npm('run','build')
            except Exception as exc:raise SharedStop('Dependency restoration failed; stop build/deployment') from exc
        else:raise SharedStop('Dependency state uncertain; no deployment')
        raise
class SharedStop(RuntimeError):pass

def enquiry_changes():
    p='src/pages/api/contact.ts';s=text(p)
    imp="import { flatJson, flatForm, formMediaType, enquiryEnvelope } from '../../lib/server/enquiry-input.mjs';\n"
    if 'enquiry-input.mjs' not in s:
        s=imp+s
        s=patch(s,"  const {request,url} = context;","  const {request,url} = context;\n  const envelope=enquiryEnvelope(request);\n  if(envelope)return error(envelope,'invalid-envelope','Request blocked.');")
        s=patch(s,"const isJson = type.includes('application/json');","const media = formMediaType(type);\n  const isJson = media === 'application/json';")
        s=patch(s,"raw = JSON.parse(new TextDecoder().decode(bytes) || '{}');","raw = flatJson(new TextDecoder('utf-8',{fatal:true}).decode(bytes) || '{}','contact');")
        s=patch(s,"type.includes('application/x-www-form-urlencoded') || type.includes('multipart/form-data')","media === 'application/x-www-form-urlencoded' || media === 'multipart/form-data'")
        s=patch(s,"      raw = {name:form.get('name')","      flatForm(form.entries(),'contact');\n      raw = {name:form.get('name')")
    q='src/pages/api/bulk-order.ts';t=text(q)
    if 'enquiry-input.mjs' not in t:
        t=imp+t;t=patch(t,' const r=context.request;',' const r=context.request;\n const envelope=enquiryEnvelope(r);if(envelope)return reply(envelope,\'Request blocked.\');')
        t=patch(t,"if(type.includes('application/json'))raw=JSON.parse(text);else if(type.includes('application/x-www-form-urlencoded'))raw=Object.fromEntries(new URLSearchParams(text));","if(formMediaType(type)==='application/json')raw=flatJson(text,'bulk');else if(formMediaType(type)==='application/x-www-form-urlencoded')raw=flatForm(new URLSearchParams(text),'bulk');")
    return {p:s,q:t,**{k:new(k) for k in ('src/lib/server/enquiry-input.mjs','tools/test-enquiry-input.mjs')}}

def commerce_changes():
    p='src/lib/server/commerce.ts';s=text(p)
    if 'commerce-request-json.mjs' not in s:
        s="import { boundedCommerceJson } from './commerce-request-json.mjs';\n"+s
        s=patch(s,"  if (request.headers.get('origin') !== new URL(request.url).origin)","  if (request.headers.get('sec-fetch-site') === 'cross-site' || request.headers.get('origin') !== new URL(request.url).origin)")
        s=patch(s,"  if (!request.headers.get('content-type')?.toLowerCase().startsWith('application/json'))", "  if (request.headers.get('content-encoding') && request.headers.get('content-encoding')?.toLowerCase() !== 'identity') fail(415,'content-type','Unsupported encoding.');\n  if (request.headers.get('content-type')?.split(';',1)[0].trim().toLowerCase() !== 'application/json')")
        s=patch(s,"data = JSON.parse(new TextDecoder().decode(bytes));","data = boundedCommerceJson(new TextDecoder('utf-8',{fatal:true}).decode(bytes));")
    return {p:s,**{k:new(k) for k in ('src/lib/server/commerce-request-json.mjs','tools/test-commerce-request-json.mjs')}}

def headers_changes():
    p='public/_headers';s=text(p)
    policy="default-src 'none'; script-src 'self' https://challenges.cloudflare.com https://www.googletagmanager.com https://www.clarity.ms https://scripts.clarity.ms; connect-src 'self' https://challenges.cloudflare.com https://*.google-analytics.com https://*.analytics.google.com https://*.clarity.ms; img-src 'self' data: https://*.google-analytics.com https://*.clarity.ms; style-src 'self' 'unsafe-inline'; font-src 'self' data:; media-src 'self' blob:; frame-src https://challenges.cloudflare.com; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    if 'Content-Security-Policy-Report-Only:' not in s:
        check(s.count('/*\n')==1 and 'frame-ancestors' in s,'Known static header file');s=patch(s,'/*\n','/*\n  Content-Security-Policy-Report-Only: '+policy+'\n')
    q='src/middleware.ts';t=text(q)
    if "headers.set('Content-Security-Policy', \"default-src" not in t:
        t=patch(t,"headers.set('Cache-Control','no-store');", "headers.set('Cache-Control','no-store');\n  headers.set('Content-Security-Policy', \"default-src 'none'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'\");")
    return {p:s,q:t}

def console_changes():
    p='tools/bakerlooms-owner.py';s=text(p)
    a="self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}' and self.path.startswith(PREFIX)"
    b=a+" and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site')"
    if b not in s:s=patch(s,a,b)
    return {p:s}

def gate_changes():
    p='Publish-Bakerlooms.ps1';s=text(p)
    pre="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','pre')"
    post="Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','post')"
    anchor="Run-Checked 'npm.cmd' @('run','build')"
    if pre not in s and post not in s:s=patch(s,anchor,pre+'\n'+anchor+'\n'+post)
    else:check(pre in s and post in s,'Both publication gates present')
    return {p:s,**{k:new(k) for k in ('tools/bakerlooms-security-gate.py','tools/test-security-gate.py')}}

def main():
    c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py');b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    check(clean() and git('branch','--show-current')=='main','Clean main branch');git('merge-base','--is-ancestor',BASE,'HEAD');h.sync();h.verify_export();e.validate_tree(git('rev-parse','HEAD'))
    switches=['src/content/analytics/config.json','src/content/security/intelligence.json','src/content/shipping/index.json','src/content/cinematic/config.json','src/content/settings/index.json']
    original={p:(ROOT/p).read_bytes() for p in switches if (ROOT/p).is_file()}
    results={}
    def module(name,fn,deps=()):
        if not clean():raise SharedStop('Dirty shared boundary')
        missing=[d for d in deps if results.get(d,('FAIL',''))[0]!='PASS']
        if missing:results[name]=('SKIP',', '.join(missing));print('SKIP: '+name+'; '+', '.join(missing));return
        print('\n===== '+name+' =====')
        try:v=fn();results[name]=('PASS',str(v or 'verified'))
        except SharedStop:raise
        except Exception as ex:
            print('MODULE FAILED: '+name+' | '+type(ex).__name__+': '+str(ex)[:300]);results[name]=('FAIL',str(ex)[:220])
        if not clean():raise SharedStop('Uncertain source state after '+name)
    def install(n,gen,test):return c.transact(n,gen(),test,e)
    def build():npm('run','build');run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240)
    def enquiry_test():run(['node','--test','tools/test-enquiry-input.mjs','tools/test-security.mjs']);build()
    def commerce_test():run(['node','--test','tools/test-commerce-request-json.mjs','tools/test-commerce.mjs','tools/test-order-storage.mjs']);build()
    def header_test():
        check('Content-Security-Policy-Report-Only:' in text('public/_headers'),'Report-only candidate present');check("default-src 'none'" in text('src/middleware.ts'),'Restricted API CSP present');build()
    def console_test():
        for p in ('tools/test-owner-console.py','tools/test-inventory-ledger.py','tools/test-stock-reconciliation.py'):run([sys.executable,'-X','utf8',p])
    def gate_test():run([sys.executable,'-X','utf8','tools/test-security-gate.py'])
    module('Astro security patch',lambda:dependency(c,e))
    module('Enquiry input and encoding protections',lambda:install('enquiry input and encoding protections',enquiry_changes,enquiry_test))
    module('Commercial JSON request protection',lambda:install('commercial JSON request protection',commerce_changes,commerce_test))
    module('CSP preparation and API response hardening',lambda:install('CSP preparation and API response hardening',headers_changes,header_test))
    module('Private console fetch isolation',lambda:install('private console fetch isolation',console_changes,console_test))
    module('Guarded publication and local scan tooling',lambda:install('guarded publication security checks',gate_changes,gate_test))
    module('Security operations and incident response guide',lambda:install('security operations and incident response guide',lambda:{'docs/SECURITY_HARDENING.md':new('docs/SECURITY_HARDENING.md')},lambda:None))
    def unchanged():check(all((ROOT/p).read_bytes()==v for p,v in original.items()),'Existing analytics/security/shipping/media settings unchanged')
    module('Configuration invariants',unchanged)
    module('Complete application regression suite',b.all_regressions)
    gate='tools/bakerlooms-security-gate.py'
    module('Release preflight and dependency audit',lambda:run([sys.executable,'-X','utf8',gate,'pre']),('Guarded publication and local scan tooling','Astro security patch'))
    module('Production build and output gate',lambda:(build(),run([sys.executable,'-X','utf8',gate,'post'])),('Release preflight and dependency audit',))
    deps=('Astro security patch','Enquiry input and encoding protections','Commercial JSON request protection','CSP preparation and API response hardening','Private console fetch isolation','Guarded publication and local scan tooling','Configuration invariants','Complete application regression suite','Production build and output gate')
    module('Guarded public deployment',lambda:run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Application security hardening and reviewed dependency patch'],timeout=1800),deps)
    module('Live HTTP and CAPTCHA regression',b.live_verify,('Guarded public deployment',))
    check(clean(),'Safe final boundary')
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds');summary='\n'.join('- '+n+': '+v[0]+' — '+str(v[1])[:200] for n,v in results.items());note='\n\n## '+stamp+' - Application security hardening\n\n'+summary+'\n\nSee docs/SECURITY_HARDENING.md for controls, decisions, pending browser enforcement, domain/account/payment tasks and incident response. No claim of full penetration-test coverage. No DNS, provider flags or payments changed. Prior updater failures and exact-source checks preserved.\n'
    files={p:text(p).rstrip()+note for p in JOURNALS};files[SELF]=Path(__file__).read_text(encoding='utf-8-sig')
    c.transact('application security outcomes and permanent engineering knowledge',files,lambda:None,e)
    git('push',show=True);h.sync();check(clean(),'Final source clean');run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export();return results,git('rev-parse','--short','HEAD')
if __name__=='__main__':
    REPORT.write_text('Bakerlooms application security '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[n for n,v in results.items() if v[0]!='PASS'];passed=sum(v[0]=='PASS' for v in results.values())
        print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending: browser CSP enforcement and full security review; DNS/account security, regulated logging, Cashfree and acceptance. Payments unchanged.');sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:350]+'\n')
        print('FAILED — shared safety or synchronization stopped; earlier commits may be preserved. Report: '+str(REPORT));sys.exit(1)
