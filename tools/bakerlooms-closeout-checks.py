"""Bakerlooms release closeout. Run from the project root, --local or --live.
Local mode verifies a draft explicitly created by the owner; live mode is read-only
except for one uniquely labelled bulk test (never automatically repeated).
No DNS, payment, migration, publication or credential changes.
"""
from pathlib import Path
from datetime import datetime
import importlib.util, json, re, subprocess, sys, time
ROOT=Path.cwd()
SLUG='bakerlooms-verification-test'
ARTICLE=ROOT/'src/content/articles'/f'{SLUG}.mdoc'
TITLE='Bakerlooms Verification Test'
BASE='https://tea-website.bakerlooms.workers.dev'
REPORT=None

def log(s):
    print(s,flush=True)
    with REPORT.open('a',encoding='utf-8') as f:f.write(str(s)+'\n')

def check(ok,s):
    log(('PASS: ' if ok else 'FAIL: ')+s)
    if not ok:raise RuntimeError(s)

def run(args, timeout=600, output=True):
    p=subprocess.run(args,cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if output:
        if p.stdout:log(p.stdout.rstrip())
        if p.stderr:log(p.stderr.rstrip())
    if p.returncode:raise RuntimeError('Command failed: '+str(args[0])+' (exit '+str(p.returncode)+')')
    return p.stdout

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def build():
    run(['cmd.exe','/d','/c','npm.cmd','run','build'])

def d1(mode,sql):
    pkg=ROOT/'node_modules/wrangler/package.json';b=json.loads(pkg.read_text(encoding='utf-8'))['bin'];cli=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    raw=run(['node',str(cli),'d1','execute','DB','--'+mode,'--command',sql,'--json'],timeout=90,output=False)
    data=json.loads(raw)
    check(bool(data) and data[0].get('success') is True,mode+' D1 query succeeded')
    return data[0]['results']

def bulk_count(mode,marker):
    # Marker is a fixed local constant, never user input.
    rows=d1(mode,"SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN source='bulk-order' AND phone='0000000000' AND message LIKE '%WhatsApp: 0000000000%' AND message LIKE '%Quantity required (kg): 25%' THEN 1 ELSE 0 END),0) AS good FROM contact_messages WHERE name='Bakerlooms System Test' AND email='verification@example.invalid' AND instr(message,'"+marker+"')>0")
    return rows[0]

def submit(v,base,marker):
    payload={'name':'Bakerlooms System Test','company':'Internal Verification Only','phone':'0000000000','email':'verification@example.invalid','samePhone':'yes','whatsapp':'1111111111','quantity':'25','message':marker+' - internal system verification, not a customer enquiry.','website':'','ts':str(int(time.time()*1000)-5000)}
    code,body=v.request(base,'/api/bulk-order','POST',json.dumps(payload).encode('utf-8'),{'Content-Type':'application/json','Accept':'application/json','Origin':base})
    check(code==200 and json.loads(body).get('ok') is True,'Bulk submission HTTP success (storage checked separately)')

def article_absent():
    check(not (ROOT/'dist/client/articles'/SLUG/'index.html').exists(),'Draft has no generated article page')
    index=(ROOT/'dist/client/articles/index.html').read_text(encoding='utf-8')
    check(SLUG not in index,'Draft absent from article listing')
    for p in (ROOT/'dist/client').glob('sitemap*.xml'):
        check(SLUG not in p.read_text(encoding='utf-8'),'Draft absent from '+p.name)

def dashboard():
    owner=module('bakerlooms_owner',ROOT/'tools/bakerlooms-owner.py')
    for view in ('','orders','contacts','bulk','pending','search'):
        rendered=owner.page(view,'Bakerlooms verification nonexistent order' if view=='search' else '')
        check('Data unavailable.' not in rendered and 'Order tables not yet available.' not in rendered,'Private console '+(view or 'overview')+' query rendered')
    log('Dashboard used authenticated Wrangler read queries only; no customer data copied to report.')

def local(v):
    check(run(['git','rev-parse','HEAD'],output=False).strip()=='9058d02817d19e6da40d9a0bf040f1567811cb55','Expected base commit')
    check(ARTICLE.is_file(),'Keystatic-created test article exists at '+str(ARTICLE.relative_to(ROOT)))
    check(not (ROOT/'src/content/products/bakerlooms-ctc-5kg-bulk.json').exists(),'Retired product record absent')
    original=ARTICLE.read_bytes(); text=original.decode('utf-8-sig')
    check(TITLE in text and 'https://example.com/' in text and '/tea/' in text,'Test article has expected title and two links')
    m=re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)',text,re.S)
    check(m is not None,'Article has frontmatter from Keystatic')
    front=m.group(1)
    check(not re.search(r'^published:\s*true\s*$',front,re.M|re.I),'Test article is saved as draft')
    flags=re.findall(r'^published:[ \t]*([^\r\n]*)',front,re.M)
    check(not flags or flags==['false'],'Draft publish flag is absent or false')
    backup=ROOT/'.backups'/('closeout-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir(parents=True)
    (backup/ARTICLE.name).write_bytes(original)
    run(['git','diff','--check']);run(['node','--test','tools/test-commerce.mjs','tools/commerce-db-test.mjs','tools/commerce-webhook-test.mjs'])
    build();article_absent()
    published=re.sub(r'^published:[^\r\n]*$','published: true',front,flags=re.M) if re.search(r'^published:',front,re.M) else front+'\npublished: true'
    article='---\n'+published+'\n---\n'+text[m.end():]
    try:
        ARTICLE.write_text(article,encoding='utf-8');build()
        html=(ROOT/'dist/client/articles'/SLUG/'index.html').read_text(encoding='utf-8')
        check(TITLE in html and 'href="/tea/"' in html and 'href="https://example.com/"' in html,'Published test article rendered with internal and external hyperlinks')
        check(SLUG in (ROOT/'dist/client/articles/index.html').read_text(encoding='utf-8'),'Published article appears in article list')
    finally:
        ARTICLE.write_bytes(original)
        # Remove the temporary published build even if a link assertion fails.
        build()
    article_absent()
    cfg=json.loads((ROOT/'dist/server/wrangler.json').read_text(encoding='utf-8'))
    check(not any(x.get('remote') for x in cfg.get('d1_databases',[])),'Local preview D1 binding not marked remote')
    check(not cfg.get('send_email'),'No configured sending binding in preview')
    marker='BL-CLOSEOUT-LOCAL-20261205'
    prior=bulk_count('local',marker)
    original_verify=v.verify
    def verify(base):
        original_verify(base)
        check(base.startswith('http://127.0.0.1:'),'Bulk test targets local preview only')
        if prior['n']==0:submit(v,base,marker)
        else:log('Existing labelled local test found; not resubmitting.')
    v.verify=verify
    try:v.local()
    finally:v.verify=original_verify
    row=bulk_count('local',marker)
    check(row['n']==1 and row['good']==1,'Exactly one local bulk enquiry stored; quantity, source and same-phone values verified')
    dashboard()
    check(ARTICLE.read_bytes()==original,'Original test draft restored')
    ARTICLE.unlink();log('Removed only the owner-created verification draft; backup: '+str(backup))
    build();article_absent()
    note='\n### '+datetime.now().strftime('%Y-%m-%d %H:%M')+' - Retail/bulk/articles local closeout\n\n- Ten commerce tests, local Worker checks, Keystatic-created test draft exclusion and published article hyperlink rendering passed. Test draft backed up and removed before publication.\n- Labelled local bulk test stored exactly once with source, quantity and same-phone WhatsApp confirmed. Private read-only console queries verified against live D1.\n- Live deployment and live bulk storage verification remain pending. Email sending, DNS migration, Turnstile, sandbox end-to-end payment and analytics activation remain pending.\n- Outstanding sequence: finish current release and live bulk test; reconcile test-mode Razorpay credentials, real prices and shipping configuration without live payments; configure spam/security and business console operational controls, refunds/reconciliation, inventory and retention; prepare GA4/Clarity consent and article/CTA tracking and owner reports; finish real business/legal content and cinematic assets; compare existing Namecheap DNS and Cloudflare DNS against backups/dns-before-cloudflare-2026-12-01.txt before nameserver change; preserve Zoho MX/SPF/DKIM/verification and other records, check DNSSEC, attach Worker custom domain and www redirect, verify HTTPS/mail and activate free Cloudflare owner notifications; final sandbox/live readiness checks, search tools and go-live approval. Customer email solution remains unresolved under free-only constraints.\n'
    with (ROOT/'AI_WEBSITE_CONTEXT.md').open('a',encoding='utf-8') as f:f.write(note)
    log('LOCAL CLOSEOUT PASSED. No deployment or production database writes. Review Git status before guarded publication.')

def live(v):
    check(not run(['git','status','--porcelain'],output=False).strip(),'Clean Git working directory after publication')
    check(run(['git','rev-parse','HEAD'],output=False).strip()!='9058d02817d19e6da40d9a0bf040f1567811cb55','New revision committed')
    check(run(['git','rev-parse','HEAD'],output=False).strip()==run(['git','rev-parse','origin/main'],output=False).strip(),'Local and GitHub tracking revisions match')
    v.verify(BASE)
    status,_=v.request(BASE,'/articles/'+SLUG+'/');check(status==404,'Test article absent from live website')
    # Confirm sending is inactive before using a synthetic address.
    key=''
    for line in (ROOT/'.dev.vars').read_text(encoding='utf-8-sig').splitlines():
        k,sep,value=line.partition('=')
        if sep and k.strip()=='DIAG_KEY':key=value.strip().strip('"').strip("'")
    check(bool(key),'Protected diagnostics key available (not printed)')
    code,body=v.request(BASE,'/api/health',headers={'x-diag-key':key});h=json.loads(body)
    check(code==200 and h.get('database')=='bound' and not h.get('databaseError'),'Protected production database diagnostics')
    check(h.get('emailProvider')=='none' and h.get('turnstile')=='not-configured','Controlled test permitted; email disabled and CAPTCHA not yet configured')
    marker='BL-CLOSEOUT-LIVE-20261205';prior=bulk_count('remote',marker)
    if prior['n']==0:submit(v,BASE,marker)
    else:log('Existing labelled live test found; no duplicate submission.')
    row=bulk_count('remote',marker)
    check(row['n']==1 and row['good']==1,'Exactly one labelled production bulk enquiry stored; fields verified')
    dashboard();log('LIVE CLOSEOUT PASSED. Test record retained for audit. No payment, email or DNS changes.')

if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ('--local','--live'):
        print('Usage: python bakerlooms-closeout-checks.py --local OR --live');sys.exit(2)
    mode=sys.argv[1][2:];REPORT=Path.home()/('bakerlooms-closeout-'+mode+'.txt');REPORT.write_text('Bakerlooms '+mode+' closeout\n',encoding='utf-8')
    try:
        check((ROOT/'tools/bakerlooms-verify.py').is_file(),'Project verifier available')
        sys.path.insert(0,str(ROOT/'tools'));v=module('bakerlooms_verify',ROOT/'tools/bakerlooms-verify.py');v.check=check
        (local if mode=='local' else live)(v)
    except Exception as exc:
        # Do not dump exceptions that may contain credentials or customer data.
        log('STOP: '+type(exc).__name__+((': '+str(exc)) if isinstance(exc,RuntimeError) else ' (see preceding check)'))
        log('Do not publish or repeat a failed submission blindly. Upload report: '+str(REPORT));sys.exit(1)
    log('Report: '+str(REPORT))
