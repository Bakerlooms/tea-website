"""Isolate Siteverify transport failures at revision a11eb9d; never bypass CAPTCHA.
Run from the Windows project root. Records actual outcomes and preserves private credentials.
"""
from pathlib import Path
from datetime import datetime
import getpass, importlib.util, json, re, shutil, subprocess, sys, time, uuid, webbrowser, warnings
ROOT=Path.cwd(); REPORT=Path.home()/'bakerlooms-siteverify-recovery.txt'
BASE='a11eb9de3b6b1a749e6e69ad29bc4b6a33f54323'; LIVE='https://tea-website.bakerlooms.workers.dev'
CTX='AI_WEBSITE_CONTEXT.md'; SELF='tools/bakerlooms-siteverify-recovery.py'; stage='preflight'; ready=False; published=False; results=[]

def log(s):
    print(s,flush=True)
    with REPORT.open('a',encoding='utf-8') as f:f.write(str(s)+'\n')
def check(ok,s):
    if not ok:raise RuntimeError(s)
    log('PASS: '+s)
def run(args,show=True,timeout=600,data=None):
    p=subprocess.run([str(a) for a in args],cwd=ROOT,input=data,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if show:
        if p.stdout:log(p.stdout.rstrip())
        if p.stderr:log(p.stderr.rstrip())
    if p.returncode:raise RuntimeError(str(args[0])+' failed (exit '+str(p.returncode)+')')
    return p.stdout.strip()
def git(*a,**kw):return run(['git',*a],**kw)
def clean():return not git('status','--porcelain','--untracked-files=all',show=False)
def sync():check(git('ls-remote','--exit-code','origin','refs/heads/main',show=False).split()[0]==git('rev-parse','HEAD',show=False),'GitHub main matches local HEAD')
def text(p):return (ROOT/p).read_text(encoding='utf-8-sig')
def write(p,s):
    f=ROOT/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s.rstrip()+'\n',encoding='utf-8',newline='\n')
def append(s):write(CTX,text(CTX).rstrip()+'\n\n### '+datetime.now().isoformat(timespec='seconds')+' - '+s)
def mod(n,p):
    sp=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def wrangler(*args,**kw):
    pkg=ROOT/'node_modules/wrangler/package.json';b=json.loads(pkg.read_text(encoding='utf-8'))['bin'];cli=pkg.parent/(b['wrangler'] if isinstance(b,dict) else b)
    return run(['node',cli,*args],**kw)
def health(v):
    key=''
    for line in text('.dev.vars').splitlines():
        k,sep,val=line.partition('=')
        if sep and k.strip()=='DIAG_KEY':key=val.strip().strip('"').strip("'")
    check(bool(key),'Local protected diagnostic key available (not printed)')
    code,body=v.request(LIVE,'/api/health',headers={'x-diag-key':key});h=json.loads(body)
    check(code==200 and h.get('database')=='bound' and not h.get('databaseError'),'Production database diagnostics passed')
    check(h.get('turnstile')=='configured' and h.get('emailProvider')=='none','CAPTCHA remains active; email remains inactive')

def replace(s,a,b,p):
    check(s.count(a)==1,'Exact source anchor: '+p);return s.replace(a,b,1)


OLD_SERVER="export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };\n// Only fixed diagnostic categories may leave this module. Never log raw tokens, secrets or provider payloads.\nconst providerCodes: Record<string,string> = {\n  'missing-input-secret':'TS-02', 'invalid-input-secret':'TS-02',\n  'missing-input-response':'TS-01', 'invalid-input-response':'TS-03',\n  'timeout-or-duplicate':'TS-04', 'bad-request':'TS-05', 'internal-error':'TS-06'\n};\nexport async function verifyTurnstile(env: any, token: string, ip: string, hostname: string, action: string): Promise<TurnstileResult> {\n  const rawSecret = env?.TURNSTILE_SECRET_KEY;\n  if (rawSecret === undefined || rawSecret === null || rawSecret === '') return { configured: false, ok: true, detail: 'skipped' };\n  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });\n  const secret = typeof rawSecret === 'string' ? rawSecret.trim() : '';\n  if (!secret) return reject('TS-02');\n  if (typeof token !== 'string' || !token || token.length > 2048) return reject('TS-01');\n  const body: Record<string,string> = { secret, response:token };\n  if (ip) body.remoteip = ip;\n  try {\n    const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {\n      method: 'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(8000)\n    });\n    if (!response.ok) return reject('TS-06');\n    const data: any = await response.json();\n    if (data?.success !== true) {\n      const codes = Array.isArray(data?.['error-codes']) ? data['error-codes'] : [];\n      for (const code of ['missing-input-secret','invalid-input-secret','missing-input-response','timeout-or-duplicate','invalid-input-response','bad-request','internal-error']) {\n        if (codes.includes(code)) return reject(providerCodes[code]);\n      }\n      return reject('TS-09');\n    }\n    if (data.hostname !== hostname) return reject('TS-07');\n    if (data.action !== action) return reject('TS-08');\n    return { configured: true, ok: true, detail: 'passed' };\n  } catch { return reject('TS-06'); }\n}\n"
OLD_TEST="import test from 'node:test';\nimport assert from 'node:assert/strict';\nimport {verifyTurnstile} from '../src/lib/server/turnstile.ts';\nimport {readEnquiryToken} from '../src/lib/enquiry-token.mjs';\ntest('safe verification categories, JSON transport, trim secret, context checks',async()=>{\n const old=globalThis.fetch;const env={TURNSTILE_SECRET_KEY:' test-secret \\n'};\n const verify=()=>verifyTurnstile(env,'token','1.2.3.4','example.com','contact');\n try {\n  globalThis.fetch=async(url,options)=>{assert.equal(options.headers['Content-Type'],'application/json');assert.deepEqual(JSON.parse(options.body),{secret:'test-secret',response:'token',remoteip:'1.2.3.4'});return Response.json({success:true,hostname:'example.com',action:'contact'});};\n  assert.equal((await verify()).detail,'passed');\n  for(const [code,ref] of [['invalid-input-secret','TS-02'],['invalid-input-response','TS-03'],['timeout-or-duplicate','TS-04'],['bad-request','TS-05'],['internal-error','TS-06'],['arbitrary-private-value','TS-09']]) {\n    globalThis.fetch=async()=>Response.json({success:false,'error-codes':[code]});assert.equal((await verify()).detail,ref);\n  }\n  globalThis.fetch=async()=>Response.json({success:true,hostname:'wrong',action:'contact'});assert.equal((await verify()).detail,'TS-07');\n  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'bulk-order'});assert.equal((await verify()).detail,'TS-08');\n  assert.equal((await verifyTurnstile(env,'','','example.com','contact')).detail,'TS-01');\n  assert.equal((await verifyTurnstile({TURNSTILE_SECRET_KEY:' '},'token','','example.com','contact')).detail,'TS-02');\n } finally {globalThis.fetch=old;}\n});\ntest('browser waits for token; expired, missing and unconfigured widget paths',async()=>{\n const form={querySelector:s=>s==='.cf-turnstile'?{}:null};let n=0;\n assert.equal(await readEnquiryToken(form,()=>({getResponse:()=>++n===2?'ready':'',isExpired:()=>false}),async()=>{},3),'ready');\n await assert.rejects(readEnquiryToken(form,()=>({getResponse:()=> 'expired',isExpired:()=>true}),async()=>{},2));\n await assert.rejects(readEnquiryToken(form,()=>undefined,async()=>{},2));\n assert.equal(await readEnquiryToken({querySelector:()=>null},()=>undefined,async()=>{},1),'');\n});\n"
SERVER="export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };\n// Only fixed diagnostic categories may leave this module. Never log raw tokens, secrets or provider payloads.\nconst providerCodes: Record<string,string> = {\n  'missing-input-secret':'TS-02', 'invalid-input-secret':'TS-02',\n  'missing-input-response':'TS-01', 'invalid-input-response':'TS-03',\n  'timeout-or-duplicate':'TS-04', 'bad-request':'TS-05', 'internal-error':'TS-06'\n};\nexport async function verifyTurnstile(env: any, token: string, _ip: string, hostname: string, action: string): Promise<TurnstileResult> {\n  const rawSecret = env?.TURNSTILE_SECRET_KEY;\n  if (rawSecret === undefined || rawSecret === null || rawSecret === '') return { configured: false, ok: true, detail: 'skipped' };\n  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });\n  const secret = typeof rawSecret === 'string' ? rawSecret.trim() : '';\n  if (!secret) return reject('TS-02');\n  if (typeof token !== 'string' || !token || token.length > 2048) return reject('TS-01');\n  // Cloudflare's Worker example uses URL-encoded form data. remoteip is optional;\n  // omit it to isolate transport from IP formatting, not to relax token checks.\n  const body = new URLSearchParams({ secret, response: token });\n  const controller = new AbortController();\n  const timer = setTimeout(() => controller.abort(), 10000);\n  try {\n    let response: Response;\n    try {\n      response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {\n        method: 'POST', headers: {'Content-Type':'application/x-www-form-urlencoded'},\n        body, signal: controller.signal, redirect: 'error'\n      });\n    } catch (err) {\n      // Fixed categories only. Never include exception messages or request contents.\n      const name = err instanceof Error ? err.name : '';\n      return reject(controller.signal.aborted || name === 'AbortError' || name === 'TimeoutError' ? 'TS-06-TIMEOUT' : name === 'TypeError' ? 'TS-06-FETCH-TYPE' : 'TS-06-FETCH');\n    }\n    const http = Number.isInteger(response.status) && response.status >= 100 && response.status <= 599 ? String(response.status) : 'UNKNOWN';\n    let data: any;\n    try { data = await response.json(); }\n    catch { return reject(controller.signal.aborted ? 'TS-06-TIMEOUT' : 'TS-06-JSON-' + http); }\n    if (data?.success === false) {\n      const codes = Array.isArray(data['error-codes']) ? data['error-codes'] : [];\n      // Interpret documented negative responses even if HTTP is not 200.\n      for (const code of ['missing-input-secret','invalid-input-secret','missing-input-response','timeout-or-duplicate','invalid-input-response','bad-request','internal-error']) {\n        if (codes.includes(code)) return reject(code === 'internal-error' ? 'TS-06-PROVIDER-' + http : providerCodes[code]);\n      }\n      return reject(response.ok ? 'TS-09' : 'TS-06-HTTP-' + http);\n    }\n    if (!response.ok) return reject('TS-06-HTTP-' + http);\n    if (data?.success !== true) return reject('TS-06-SCHEMA-' + http);\n    if (data.hostname !== hostname) return reject('TS-07');\n    if (data.action !== action) return reject('TS-08');\n    return { configured: true, ok: true, detail: 'passed' };\n  } finally { clearTimeout(timer); }\n}\n"
TEST="import test from 'node:test';\nimport assert from 'node:assert/strict';\nimport {verifyTurnstile} from '../src/lib/server/turnstile.ts';\nimport {readEnquiryToken} from '../src/lib/enquiry-token.mjs';\ntest('safe verification categories, URL-encoded transport, trim secret, context checks',async()=>{\n const old=globalThis.fetch;const env={TURNSTILE_SECRET_KEY:' test-secret \\n'};\n const verify=()=>verifyTurnstile(env,'token','1.2.3.4','example.com','contact');\n try {\n  globalThis.fetch=async(url,options)=>{assert.equal(options.headers['Content-Type'],'application/x-www-form-urlencoded');assert.deepEqual(Object.fromEntries(options.body),{secret:'test-secret',response:'token'});assert.equal(options.redirect,'error');return Response.json({success:true,hostname:'example.com',action:'contact'});};\n  assert.equal((await verify()).detail,'passed');\n  for(const [code,ref] of [['invalid-input-secret','TS-02'],['invalid-input-response','TS-03'],['timeout-or-duplicate','TS-04'],['bad-request','TS-05'],['internal-error','TS-06-PROVIDER-200'],['arbitrary-private-value','TS-09']]) {\n    globalThis.fetch=async()=>Response.json({success:false,'error-codes':[code]});assert.equal((await verify()).detail,ref);\n  }\n  globalThis.fetch=async()=>Response.json({success:true,hostname:'wrong',action:'contact'});assert.equal((await verify()).detail,'TS-07');\n  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'bulk-order'});assert.equal((await verify()).detail,'TS-08');\n  assert.equal((await verifyTurnstile(env,'','','example.com','contact')).detail,'TS-01');\n  assert.equal((await verifyTurnstile({TURNSTILE_SECRET_KEY:' '},'token','','example.com','contact')).detail,'TS-02');\n } finally {globalThis.fetch=old;}\n});\ntest('browser waits for token; expired, missing and unconfigured widget paths',async()=>{\n const form={querySelector:s=>s==='.cf-turnstile'?{}:null};let n=0;\n assert.equal(await readEnquiryToken(form,()=>({getResponse:()=>++n===2?'ready':'',isExpired:()=>false}),async()=>{},3),'ready');\n await assert.rejects(readEnquiryToken(form,()=>({getResponse:()=> 'expired',isExpired:()=>true}),async()=>{},2));\n await assert.rejects(readEnquiryToken(form,()=>undefined,async()=>{},2));\n assert.equal(await readEnquiryToken({querySelector:()=>null},()=>undefined,async()=>{},1),'');\n});\n\ntest('transport failures are distinguishable and always fail closed',async()=>{\n const original=globalThis.fetch; const verify=()=>verifyTurnstile({TURNSTILE_SECRET_KEY:'unit-secret'},'token','','example.com','contact');\n try {\n  globalThis.fetch=async()=>Response.json({success:false,'error-codes':['invalid-input-response']},{status:400}); assert.equal((await verify()).detail,'TS-03');\n  globalThis.fetch=async()=>new Response('<html>upstream</html>',{status:403}); assert.equal((await verify()).detail,'TS-06-JSON-403');\n  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'contact'},{status:503}); assert.equal((await verify()).detail,'TS-06-HTTP-503');\n  globalThis.fetch=async()=>Response.json({unexpected:true}); assert.equal((await verify()).detail,'TS-06-SCHEMA-200');\n  globalThis.fetch=async()=>{throw new TypeError('private details must not appear');}; assert.equal((await verify()).detail,'TS-06-FETCH-TYPE');\n  globalThis.fetch=async()=>{throw new DOMException('private detail','TimeoutError');}; assert.equal((await verify()).detail,'TS-06-TIMEOUT');\n  globalThis.fetch=async()=>{throw new Error('private details');}; assert.equal((await verify()).detail,'TS-06-FETCH');\n } finally {globalThis.fetch=original;}\n});\n"
REFS={'TS-01':'missing/oversized token','TS-02':'secret missing or rejected by provider','TS-03':'invalid challenge token (check matching widget keys)','TS-04':'expired or already used token','TS-05':'verification request rejected','TS-06':'verification service unavailable','TS-07':'hostname mismatch','TS-08':'action mismatch','TS-09':'other provider rejection','TS-10':'browser widget/token not ready'}
def journal(title,lines):
    append(title+'\n\n'+'\n'.join('- '+s for s in lines))
def docs_sync(title):
    git('add','--',CTX);git('diff','--cached','--check');git('commit','-m',title);git('push');sync();run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py'])
def q(sql):
    j=json.loads(wrangler('d1','execute','DB','--remote','--command',sql,'--json',show=False,timeout=90));check(j[0].get('success') is True,'Protected D1 test query');return j[0]['results'][0]
def negative(v):
    refs=[]
    for route,body in [('/api/contact',{'name':'Bakerlooms Security Test','email':'verification@example.invalid','message':'Security rejection test only.'}),('/api/bulk-order',{'name':'Bakerlooms Security Test','email':'verification@example.invalid','phone':'0000000000','company':'Internal verification','quantity':'25','message':'Security rejection test only.'})]:
        for token in ('','invalid-security-test-token'):
            body.update(website='',ts=str(int(time.time()*1000)-5000),turnstileToken=token);body['cf-turnstile-response']=token
            code,res=v.request(LIVE,route,'POST',json.dumps(body).encode(),{'Content-Type':'application/json','Origin':LIVE,'Accept':'application/json'})
            check(code==403,route+' rejected '+('forged' if token else 'missing')+' token');m=re.search(r'\bTS-0[1-9](?:-(?:TIMEOUT|FETCH-TYPE|FETCH|(?:JSON|HTTP|PROVIDER|SCHEMA)-(?:[1-5][0-9]{2}|UNKNOWN)))?\b',json.loads(res).get('message',''));check(bool(m),'Safe failure reference returned');ref=m.group();log(route+' '+ref+' '+REFS.get(ref,'Siteverify transport diagnostic'));refs.append(ref);check(token != '' or ref=='TS-01','Missing token rejected before provider call')
    return refs

def browser():
    all_ok=True
    for route,source in [('/contact/','website'),('/bulk-order/','bulk-order')]:
        marker='BL-CAPTCHA-'+uuid.uuid4().hex[:12];sql="SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN turnstile='passed' AND source='"+source+"' THEN 1 ELSE 0 END),0) AS valid FROM contact_messages WHERE name='Bakerlooms Security Test' AND email='verification@example.invalid' AND instr(message,'"+marker+"')>0"
        check(q(sql)['n']==0,'New unique synthetic test marker')
        log('Open '+LIVE+route+'?verify='+marker+' in your browser; wait for the widget, submit ONCE.');log('Name: Bakerlooms Security Test | Email: verification@example.invalid | Phone: 0000000000')
        if source=='bulk-order':log('Company: Internal Verification Only | Quantity: 25 | WhatsApp: Same as phone')
        else:log('Subject: Internal security verification')
        log('Message: '+marker+' - internal system verification only, not a customer enquiry.')
        webbrowser.open(LIVE+route+'?verify='+marker)
        ans=input('If successful type DONE; if rejected enter the displayed TS-xx reference; otherwise type FAIL: ').strip().upper();row=q(sql)
        if row['n']==1 and row['valid']==1:out='PASS: '+route+' genuine CAPTCHA and exactly one stored record.'
        else:
            all_ok=False;out='FAIL: '+route+' genuine acceptance not verified; stored='+str(row['n'])+' valid='+str(row['valid'])+'; owner reference='+ (ans if re.fullmatch(r'TS-(?:0[1-9]|10)(?:-(?:TIMEOUT|FETCH-TYPE|FETCH|(?:JSON|HTTP|PROVIDER|SCHEMA)-(?:[1-5][0-9]{2}|UNKNOWN)))?',ans) else 'not available')+'.'
        results.append(out);log(out)
        if not all_ok:
            log('Stopping additional browser submissions until this failure is understood.');break
    return all_ok

def main():
    global stage,ready,published
    REPORT.write_text('Bakerlooms Siteverify transport recovery '+datetime.now().isoformat()+'\n',encoding='utf-8')
    check(git('rev-parse','HEAD',show=False)==BASE,'Expected last journal revision');check(clean() and git('branch','--show-current',show=False)=='main','Clean main branch');sync()
    v=mod('siteverify_verifier','tools/bakerlooms-verify.py');health(v)
    paths=['src/lib/server/turnstile.ts','tools/test-captcha-repair.mjs']
    check(text(paths[0]).strip()==OLD_SERVER.strip(),'Exact prior verifier matches')
    check(text(paths[1]).strip()==OLD_TEST.strip(),'Exact prior test matches')
    check(not (ROOT/SELF).exists(),'New repair tool path unused')
    backup=ROOT/'.backups'/('siteverify-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir(parents=True)
    for p in paths+[CTX]:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    log('Private backup: '+str(backup));ready=True;stage='source and regression'
    write(paths[0],SERVER);write(paths[1],TEST);shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    journal('Siteverify transport failure and targeted repair (prepublication)',[
        'At a11eb9d, previous deployed application b05edb1 passed 14 offline tests and build/local/live smoke checks but genuine contact submission returned TS-06 and D1 contained zero matching rows. Both forged-token checks also returned TS-06 before and after matching secret re-entry. Browser widget displayed success; owner reported hidden cursor at password prompt, expected getpass behavior. Secret format and protected presence checks passed, not proof of correct upstream authentication.',
        'Prior TS-06 conflated fetch exceptions, non-success HTTP, parsing failure and provider internal-error; exact root cause unknown. This repair adopts documented Worker URL-encoded Siteverify POST, omits optional remoteip, uses AbortController timeout, rejects redirects and separates fixed failure categories. Recognized negative JSON is classified even on non-2xx; acceptance requires HTTP success and exact hostname/action. No CAPTCHA bypass, no test keys, no secret changes or raw error payload logging.',
        'Reference: https://developers.cloudflare.com/turnstile/spin/ and https://developers.cloudflare.com/turnstile/get-started/server-side-validation/.',
        'Existing dependency audit (4 high, 1 low) still pending; no dependencies changed in this outage repair. Cashfree only deferred; Namecheap DNS, email, analytics and other pending tasks unchanged.'])
    git('diff','--check');run(['node','--test','tools/test-commerce.mjs','tools/commerce-db-test.mjs','tools/commerce-webhook-test.mjs','tools/test-security.mjs','tools/test-captcha-repair.mjs'])
    git('add','--',*paths,SELF,CTX);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths)|{CTX,SELF},'Only reviewed paths staged')
    stage='guarded publication';run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Isolate Siteverify transport and provider errors'],timeout=1200);published=True;sync();check(clean(),'Published tree clean');results.append('Application revision '+git('rev-parse','HEAD',show=False)+'; build/local/live smoke checks passed.')
    stage='production transport checks';health(v);refs=negative(v);results.append('Live contact missing/forged and bulk missing/forged references respectively: '+', '.join(refs)+'.')
    transport_ok=len(refs)==4 and refs[1] in ('TS-03','TS-04') and refs[3] in ('TS-03','TS-04')
    if transport_ok:
        log('Both endpoints received recognizable invalid-token responses. Proceed to one genuine browser test per form.');stage='genuine acceptance';ok=browser()
    else:
        log('STOP browser testing: Siteverify is not yet returning expected invalid-token responses. No more key entry or browser submissions.');ok=False
    results.append('Genuine acceptance: '+('BOTH PASSED' if ok else 'NOT VERIFIED')+'. No bypass; no credential change. Original TS-06 root cause is not proven solely by transport changes.')
    stage='final journal';journal('Siteverify actual outcome',results+['Evidence: bakerlooms-siteverify-recovery.txt. No payment, DNS, email or dependency changes.']);docs_sync('Record Siteverify transport and actual acceptance outcome');check(clean(),'Final working directory clean');log('SITEVERIFY '+('VERIFIED' if ok else 'PENDING; inspect exact references'));log('Report: '+str(REPORT));return 0 if ok else 1

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as exc:
        log('STOP at '+stage+': '+(str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__))
        if ready:
            try:
                journal('Siteverify recovery interrupted',['Stage: '+stage+'. Failure: '+type(exc).__name__+'. Publication confirmed: '+str(published)+'. Review report and Git before retrying. No bypass.'])
                paths=git('status','--porcelain','--untracked-files=all',show=False).splitlines()
                if len(paths)==1 and paths[0][3:]==CTX:docs_sync('Record interrupted Siteverify recovery')
            except Exception:log('Could not synchronize interruption note; retain local context and report.')
        log('Report: '+str(REPORT));sys.exit(1)
