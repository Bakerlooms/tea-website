"""Functional smoke tests for Bakerlooms. No real contact submissions."""
from pathlib import Path
import argparse, json, os, socket, subprocess, time, urllib.request, urllib.error, uuid

ROOT = Path(__file__).resolve().parent.parent
LIVE = 'https://tea-website.bakerlooms.workers.dev'


# Bakerlooms Windows curl transport
def request(base, route, method='GET', data=None, headers=None):
    import tempfile

    hdr = {
        'User-Agent': 'Bakerlooms-Smoke-Test/1.1',
        'Cache-Control': 'no-cache',
        **(headers or {})
    }

    timeout = 90 if (
        route == '/api/contact'
        and method == 'POST'
        and data
        and b'Bakerlooms System Test' in data
    ) else 30

    local = base.startswith('http://127.0.0.1:')

    command = [
        'curl.exe',
        '--disable',
        '--silent',
        '--show-error',
        '--connect-timeout', '8',
        '--max-time', str(timeout),
        '--proto', '=http,https',
        '--request', method,
        '--write-out', '\n%{http_code}',
        '--config', '-'
    ]

    if local:
        command += ['--noproxy', '*']

    protected = any(
        name.lower() == 'x-diag-key'
        for name in hdr
    )

    if method == 'GET' and not protected:
        command += [
            '--location',
            '--max-redirs', '5',
            '--proto-redir',
            '=http' if local else '=https'
        ]

    def config_quote(value):
        value = str(value)

        if '\n' in value or '\r' in value:
            raise RuntimeError("Invalid HTTP header.")

        return '"' + value.replace(
            '\\', '\\\\'
        ).replace('"', '\\"') + '"'

    config = '\n'.join(
        'header = ' + config_quote(f'{name}: {value}')
        for name, value in hdr.items()
    ) + '\n'

    with tempfile.TemporaryDirectory() as folder:
        if data is not None:
            payload = Path(folder) / 'request-body.bin'
            payload.write_bytes(data)

            command += [
                '--data-binary',
                '@' + str(payload)
            ]

        command.append(base + route)

        result = subprocess.run(
            command,
            input=config.encode('utf-8'),
            capture_output=True,
            timeout=timeout + 10
        )

    if result.returncode != 0:
        detail = result.stderr.decode(
            'utf-8', errors='replace'
        ).strip()

        message = (
            f"HTTP transport failed: {method} {route}; "
            f"curl exit {result.returncode}; {detail}"
        )

        if local and result.returncode in (7, 28):
            raise urllib.error.URLError(message)

        raise RuntimeError(message)

    body, separator, status = result.stdout.rpartition(b'\n')

    if not separator or not status.isdigit():
        raise RuntimeError("Invalid HTTP verification response.")

    return int(status), body.decode(
        'utf-8', errors='replace'
    )


def check(ok, name):
    if not ok: raise RuntimeError('FAIL: '+name)
    print('PASS: '+name, flush=True)

def verify(base):
    from bakerlooms_shop_verify import verify_shop
    verify_shop(base, request, check)
    code, body = request(base,'/api/health')
    check(code == 200 and json.loads(body).get('ok') is True and json.loads(body).get('runtime') == 'worker', 'Worker health')
    public = json.loads(body)
    if base == LIVE:
        check('database' not in public and 'smtpPassword' not in public, 'Public health does not expose protected diagnostics')
    routes = {'/':'<main','/tea/':'<main','/about/':'<main','/contact/':'data-contact-form', '/policies/':'<main'}
    routes['/bulk-order/']='bulk-form'
    routes['/articles/']='<main'
    status, _ = request(base,'/tea/bakerlooms-ctc-5kg-bulk/')
    check(status == 404,'Retired 5 kg route absent')
    status, body = request(base,'/api/bulk-order','POST',b'{}',{'Content-Type':'application/json','Origin':base})
    check(status == 422 and json.loads(body).get('ok') is False,'Invalid bulk enquiry rejected')
    status, _ = request(base,'/api/bulk-order','POST',b'{}',{'Content-Type':'application/json','Origin':'https://example.invalid'})
    check(status == 403,'Cross-origin bulk enquiry rejected')
    for p in (ROOT/'src/content/products').glob('*.json'):
        product = json.loads(p.read_text(encoding='utf-8-sig'))
        if not product.get('hidden') and product.get('sku'):
            routes['/tea/'+p.stem+'/'] = product['sku']
    for p in (ROOT/'src/content/legal').glob('*.json'):
        routes['/policies/'+p.stem+'/'] = '<main'
    for route, marker in routes.items():
        status, html = request(base,route)
        check(status == 200 and marker in html, route)
    status, body = request(base,'/shipping-rates.json')
    rates = json.loads(body)
    check(status == 200 and rates.get('mode') in ('pending','pincode','flat','courier'), 'Shipping endpoint')
    cfg = json.loads((ROOT/'src/content/shipping/index.json').read_text(encoding='utf-8-sig'))
    if cfg.get('mode') == 'pincode' and not any(r.get('enabled', True) for r in cfg.get('rules',[])) and not cfg.get('allowUnlistedPincodes'):
        check(rates['mode']=='pending', 'Unconfigured shipping fails closed')
    headers = {'Content-Type':'application/json','Accept':'application/json'}
    for payload, expected in [(b'null',400),(b'[]',400),(b'{',400),(b'{}',422),(b'"'+b'a'*21000+b'"',413)]:
        status, body = request(base,'/api/contact','POST',payload,headers)
        check(status == expected and json.loads(body).get('ok') is False, 'Contact rejects invalid input (HTTP '+str(expected)+')')
    status, body = request(base,'/api/contact','POST',b'{}',{**headers,'Origin':'https://example.invalid'})
    check(status == 403, 'Cross-origin contact request rejected')
    status, body = request(base,'/api/contact')
    check(status == 405, 'Contact GET rejected')
    if base == LIVE:
        status, body = request(base,'/keystatic')
        check(status == 404, 'Keystatic not exposed on production')
        key = ''
        p = ROOT/'.dev.vars'
        if p.is_file():
            for line in p.read_text(encoding='utf-8-sig').splitlines():
                name, sep, value = line.partition('=')
                if sep and name.strip() == 'DIAG_KEY': key = value.strip().strip('"').strip("'")
        if key:
            status, body = request(base,'/api/health',headers={'x-diag-key':key})
            result = json.loads(body)
            if 'database' in result:
                check(status == 200 and result.get('database')=='bound' and not result.get('databaseError') and isinstance(result.get('messagesStored'),int), 'Protected D1 read query')
                print('Email provider:',result.get('emailProvider','unknown'))
                print('SMTP password:',result.get('smtpPassword','unknown'))
                print('Turnstile:',result.get('turnstile','unknown'))
                print('Messages stored:',result.get('messagesStored'))
                print('Messages not emailed:',result.get('messagesNotEmailed'))
            else:
                print('NOT VERIFIED: diagnostic key not accepted; check Worker DIAG_KEY.')
        else:
            print('NOT VERIFIED: local DIAG_KEY unavailable.')
    print('HTTP smoke tests passed. Actual storage and inbox delivery are separate tests.',flush=True)

def local():
    # Use a free loopback port and the installed Astro CLI, without npm downloading anything.
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    pkg = ROOT/'node_modules/astro/package.json'
    b = json.loads(pkg.read_text(encoding='utf-8'))['bin']
    entry = pkg.parent/(b['astro'] if isinstance(b,dict) else b)
    backup = ROOT/'.backups'; backup.mkdir(exist_ok=True)
    log = backup/'foundation-preview.log'
    env = {**os.environ,'npm_lifecycle_event':'preview'}
    with log.open('w',encoding='utf-8') as f:
        proc = subprocess.Popen(['node',str(entry),'preview','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:
            base='http://127.0.0.1:'+str(port)
            for _ in range(60):
                if proc.poll() is not None: raise RuntimeError('Preview exited; see '+str(log))
                try:
                    status, body = request(base,'/api/health')
                    if status == 200: break
                    if status == 500: raise RuntimeError('Preview health HTTP 500; see '+str(log))
                except (urllib.error.URLError,TimeoutError,ConnectionError): pass
                time.sleep(1)
            else: raise RuntimeError('Preview did not become ready; see '+str(log))
            verify(base)
        finally:
            if os.name == 'nt':
                subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            else:
                proc.terminate()
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill()

def contact_test():
    # One explicit test record, never retry automatically or print customer data.
    subject='Bakerlooms system test '+uuid.uuid4().hex[:12]
    payload={'name':'Bakerlooms System Test','email':'quality@bakerlooms.com','subject':subject,'message':'Controlled website contact system verification. No reply required.','website':'','ts':int(time.time()*1000)-5000}
    print('Submitting one labelled live test enquiry:',subject,flush=True)
    status, body = request(LIVE,'/api/contact','POST',json.dumps(payload).encode(),{'Content-Type':'application/json','Accept':'application/json','Origin':LIVE})
    if status==403 or status==429:
        print('NOT VERIFIED: live submission blocked by protection or rate limit; use browser form manually. No automatic retry.'); return
    check(status==200 and json.loads(body).get('ok') is True, 'Live contact submission accepted')
    pkg=ROOT/'node_modules/wrangler/package.json'
    b=json.loads(pkg.read_text(encoding='utf-8'))['bin']
    entry=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    query="SELECT COUNT(*) AS matched, COALESCE(MAX(emailed),0) AS emailed FROM contact_messages WHERE subject = '"+subject+"'"
    result=subprocess.run(['node',str(entry),'d1','execute','DB','--remote','--command',query,'--json'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
    check(result.returncode==0,'Remote D1 verification query')
    row=json.loads(result.stdout)[0]['results'][0]
    check(row['matched']==1,'Exactly one labelled test message stored in D1')
    if row['emailed']==1: print('PASS: application recorded email-provider success. Check the inbox to confirm arrival.')
    else: print('NOT VERIFIED: message saved but email-provider success not recorded. Do not submit again.')
    print('Test record retained for audit:',subject)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['local','live','contact-test']); a=p.parse_args()
    if a.mode=='local': local()
    elif a.mode=='live': verify(LIVE)
    else: contact_test()
