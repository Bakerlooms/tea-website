"""Repair shared Turnstile flow at the verified 2268851 revision; never bypass CAPTCHA.
Run from the Windows project root. Records actual outcomes and preserves private credentials.
"""
from pathlib import Path
from datetime import datetime
import getpass, importlib.util, json, re, shutil, subprocess, sys, time, uuid, webbrowser, warnings
ROOT=Path.cwd(); REPORT=Path.home()/'bakerlooms-captcha-repair.txt'
BASE='226885150903761b3e4a882a4b3a4b1f3eb8980b'; LIVE='https://tea-website.bakerlooms.workers.dev'
CTX='AI_WEBSITE_CONTEXT.md'; SELF='tools/bakerlooms-captcha-repair.py'; stage='preflight'; ready=False; published=False; results=[]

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

SERVER=r'''export type TurnstileResult = { configured: boolean; ok: boolean; detail: string };
// Only fixed diagnostic categories may leave this module. Never log raw tokens, secrets or provider payloads.
const providerCodes: Record<string,string> = {
  'missing-input-secret':'TS-02', 'invalid-input-secret':'TS-02',
  'missing-input-response':'TS-01', 'invalid-input-response':'TS-03',
  'timeout-or-duplicate':'TS-04', 'bad-request':'TS-05', 'internal-error':'TS-06'
};
export async function verifyTurnstile(env: any, token: string, ip: string, hostname: string, action: string): Promise<TurnstileResult> {
  const rawSecret = env?.TURNSTILE_SECRET_KEY;
  if (rawSecret === undefined || rawSecret === null || rawSecret === '') return { configured: false, ok: true, detail: 'skipped' };
  const reject = (detail: string): TurnstileResult => ({ configured: true, ok: false, detail });
  const secret = typeof rawSecret === 'string' ? rawSecret.trim() : '';
  if (!secret) return reject('TS-02');
  if (typeof token !== 'string' || !token || token.length > 2048) return reject('TS-01');
  const body: Record<string,string> = { secret, response:token };
  if (ip) body.remoteip = ip;
  try {
    const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(8000)
    });
    if (!response.ok) return reject('TS-06');
    const data: any = await response.json();
    if (data?.success !== true) {
      const codes = Array.isArray(data?.['error-codes']) ? data['error-codes'] : [];
      for (const code of ['missing-input-secret','invalid-input-secret','missing-input-response','timeout-or-duplicate','invalid-input-response','bad-request','internal-error']) {
        if (codes.includes(code)) return reject(providerCodes[code]);
      }
      return reject('TS-09');
    }
    if (data.hostname !== hostname) return reject('TS-07');
    if (data.action !== action) return reject('TS-08');
    return { configured: true, ok: true, detail: 'passed' };
  } catch { return reject('TS-06'); }
}
'''
CLIENT=r'''// Shared browser token collection; do not submit an empty or expired token.
// The automatic widget refreshes expired challenges. No token is stored outside the current form.
export async function readEnquiryToken(form, api=()=>globalThis.turnstile, pause=()=>new Promise(r=>setTimeout(r,250)), attempts=60) {
  if (!form.querySelector('.cf-turnstile')) return '';
  for (let i=0;i<attempts;i++) {
    const widget=api();
    const field=form.querySelector('input[name="cf-turnstile-response"]');
    let token=field?.value || '';
    if (widget && typeof widget.getResponse==='function') {
      try {
        if (widget.isExpired && widget.isExpired()) token='';
        else token=widget.getResponse() || token;
      } catch { /* use documented form field if widget lookup is unavailable */ }
    }
    if (typeof token==='string' && token.length>0 && token.length<=2048) return token;
    await pause();
  }
  throw new Error('captcha-not-ready');
}
'''
TEST=r'''import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyTurnstile} from '../src/lib/server/turnstile.ts';
import {readEnquiryToken} from '../src/lib/enquiry-token.mjs';
test('safe verification categories, JSON transport, trim secret, context checks',async()=>{
 const old=globalThis.fetch;const env={TURNSTILE_SECRET_KEY:' test-secret \n'};
 const verify=()=>verifyTurnstile(env,'token','1.2.3.4','example.com','contact');
 try {
  globalThis.fetch=async(url,options)=>{assert.equal(options.headers['Content-Type'],'application/json');assert.deepEqual(JSON.parse(options.body),{secret:'test-secret',response:'token',remoteip:'1.2.3.4'});return Response.json({success:true,hostname:'example.com',action:'contact'});};
  assert.equal((await verify()).detail,'passed');
  for(const [code,ref] of [['invalid-input-secret','TS-02'],['invalid-input-response','TS-03'],['timeout-or-duplicate','TS-04'],['bad-request','TS-05'],['internal-error','TS-06'],['arbitrary-private-value','TS-09']]) {
    globalThis.fetch=async()=>Response.json({success:false,'error-codes':[code]});assert.equal((await verify()).detail,ref);
  }
  globalThis.fetch=async()=>Response.json({success:true,hostname:'wrong',action:'contact'});assert.equal((await verify()).detail,'TS-07');
  globalThis.fetch=async()=>Response.json({success:true,hostname:'example.com',action:'bulk-order'});assert.equal((await verify()).detail,'TS-08');
  assert.equal((await verifyTurnstile(env,'','','example.com','contact')).detail,'TS-01');
  assert.equal((await verifyTurnstile({TURNSTILE_SECRET_KEY:' '},'token','','example.com','contact')).detail,'TS-02');
 } finally {globalThis.fetch=old;}
});
test('browser waits for token; expired, missing and unconfigured widget paths',async()=>{
 const form={querySelector:s=>s==='.cf-turnstile'?{}:null};let n=0;
 assert.equal(await readEnquiryToken(form,()=>({getResponse:()=>++n===2?'ready':'',isExpired:()=>false}),async()=>{},3),'ready');
 await assert.rejects(readEnquiryToken(form,()=>({getResponse:()=> 'expired',isExpired:()=>true}),async()=>{},2));
 await assert.rejects(readEnquiryToken(form,()=>undefined,async()=>{},2));
 assert.equal(await readEnquiryToken({querySelector:()=>null},()=>undefined,async()=>{},1),'');
});
'''
REFS={'TS-01':'missing/oversized token','TS-02':'secret missing or rejected by provider','TS-03':'invalid challenge token (check matching widget keys)','TS-04':'expired or already used token','TS-05':'verification request rejected','TS-06':'verification service unavailable','TS-07':'hostname mismatch','TS-08':'action mismatch','TS-09':'other provider rejection','TS-10':'browser widget/token not ready'}

def prepare():
    edits={}
    p='src/lib/server/turnstile.ts';s=text(p);check('challenge-context-mismatch' in s and 'siteverify' in s,'Expected deployed verifier');edits[p]=SERVER
    p='src/lib/server/contact.ts';s=text(p)
    s=replace(s,"'We could not confirm you are a person. Please reload the page and try again.'", "'We could not verify the security check. Please try again, or email quality@bakerlooms.com. Reference: ' + turnstile.detail",p)
    # Never expose an exception message, raw provider response or token.
    edits[p]=s
    for p in ['src/components/ContactForm.astro','src/pages/bulk-order.astro']:
        s=text(p);s=replace(s,'data-sitekey={siteKey}', 'data-sitekey={siteKey} data-refresh-expired="auto" data-refresh-timeout="auto"',p)
        s=replace(s,'<script>','<script>\n import { readEnquiryToken } from \'../lib/enquiry-token.mjs\';',p)
        if 'ContactForm' in p:
            s=replace(s,"      var payload = {};\n      new FormData(form).forEach(function(value, key) { payload[key] = value; });\n      payload.turnstileToken = payload['cf-turnstile-response'] || '';\n\n      try {", "      try {\n        var token = await readEnquiryToken(form);\n        var payload = {};\n        new FormData(form).forEach(function(value, key) { payload[key] = value; });\n        payload.turnstileToken = token;\n        delete payload['cf-turnstile-response'];",p)
            s=replace(s,"failure.textContent = 'We could not reach the server. Please try again, or email us directly.';", "failure.textContent = err instanceof Error && err.message === 'captcha-not-ready' ? 'Security check is not ready. Please wait for the widget and try again, or email quality@bakerlooms.com. Reference: TS-10' : 'We could not confirm submission. Please email us before trying again.';",p)
        else:
            s=replace(s,"try{const data=Object.fromEntries(new FormData(f));const res=", "try{const token=await readEnquiryToken(f);const data=Object.fromEntries(new FormData(f));data['cf-turnstile-response']=token;const res=",p)
            s=replace(s,"catch{status.textContent='Could not confirm submission. Please contact us by email before trying again.';}","catch(err){status.textContent=err instanceof Error&&err.message==='captcha-not-ready'?'Security check is not ready. Please wait for the widget and try again, or email quality@bakerlooms.com. Reference: TS-10':'Could not confirm submission. Please contact us by email before trying again.';}",p)
        s=replace(s,'(window as any).turnstile?.reset();','try { (window as any).turnstile?.reset(); } catch { /* widget not ready */ }',p)
        edits[p]=s
    for p,s in [('src/lib/enquiry-token.mjs',CLIENT),('tools/test-captcha-repair.mjs',TEST)]:
        check(not (ROOT/p).exists(),'New helper path unused: '+p);edits[p]=s
    return edits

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
            check(code==403,route+' rejected '+('forged' if token else 'missing')+' token');m=re.search(r'TS-0[1-9]',json.loads(res).get('message',''));check(bool(m),'Safe failure reference returned');ref=m.group();log(route+' '+ref+' '+REFS[ref]);refs.append(ref)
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
            all_ok=False;out='FAIL: '+route+' genuine acceptance not verified; stored='+str(row['n'])+' valid='+str(row['valid'])+'; owner reference='+ (ans+' '+REFS[ans] if ans in REFS else 'not available')+'.'
        results.append(out);log(out)
        if not all_ok:
            log('Stopping additional browser submissions until this failure is understood.');break
    return all_ok

def main():
    global stage,ready,published
    REPORT.write_text('Bakerlooms CAPTCHA repair '+datetime.now().isoformat()+'\n',encoding='utf-8')
    check(git('rev-parse','HEAD',show=False)==BASE,'Expected closeout revision');check(clean() and git('branch','--show-current',show=False)=='main','Clean main branch');sync()
    v=mod('captcha_verifier','tools/bakerlooms-verify.py');health(v)
    edits=prepare();check(not (ROOT/SELF).exists(),'New repair tool path unused')
    backup=ROOT/'.backups'/('captcha-repair-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir(parents=True)
    for p in list(edits)+[CTX]:
        if (ROOT/p).exists():
            dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    log('Private source backup: '+str(backup));ready=True;stage='source and regression'
    for p,s in edits.items():write(p,s)
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    journal('CAPTCHA browser rejection and shared verification repair (prepublication)',[
        'At revision 2268851, both genuine contact and bulk enquiry submissions were rejected with the generic human-verification message. D1 verification found zero rows for both markers. Missing/forged tokens had been rejected but genuine acceptance was not verified. Cause remains unconfirmed: previous verifier discarded Cloudflare error codes and combined context checks.',
        'Retain mandatory CAPTCHA, strict hostname/action comparison, atomic D1 rate limiting, trap checks, IP hashing and all existing payment restrictions. No test keys or bypass. Shared browser waits for a valid-length token; automatic widget refresh enabled; Siteverify now uses documented JSON transport and trims configured secret. Failure messages expose fixed TS-01 to TS-10 references only; no token, raw response or credential recorded.',
        'Dependency audit remains 4 high and 1 low findings; isolated candidate reported zero but was not accepted because graph/manifest changed. Separate compatibility review still pending; avoid mixing dependency upgrades with current form outage.',
        'Cashfree only, deferred. No DNS or email changes. All prior pending work remains. This entry describes intended edits, not production success.' ])
    git('diff','--check');run(['node','--test','tools/test-commerce.mjs','tools/commerce-db-test.mjs','tools/commerce-webhook-test.mjs','tools/test-security.mjs','tools/test-captcha-repair.mjs'])
    git('add','--',*edits,SELF,CTX);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(edits)|{CTX,SELF},'Only reviewed paths staged')
    stage='guarded publication';run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Repair shared CAPTCHA token handling and safe diagnostics'],timeout=1200);published=True;sync();check(clean(),'Published tree clean');release=git('rev-parse','HEAD',show=False);results.append('Application revision '+release+'; guarded build, local and live HTTP smoke checks passed.')
    stage='production negative checks';health(v);refs=negative(v)
    # If the provider explicitly rejects the secret, or the owner chooses to re-enter it, use the matching widget only.
    public=re.search(r'TURNSTILE_SITE_KEY\s*=\s*"([^"\n]+)"',text('src/lib/turnstile-public.ts'));check(bool(public),'Public widget identifier available')
    log('Open Cloudflare Dashboard > Turnstile > Bakerlooms Website. Confirm allowed hostname tea-website.bakerlooms.workers.dev and this PUBLIC site key: '+public.group(1))
    log('If the site key differs, stop; do not use another widget secret. If it matches, you may re-enter that same widget secret to correct a potential mismatch. Never share it in chat.')
    if input('Type MATCH to confirm site key and hostname match, or Enter to skip browser testing: ').strip().upper()!='MATCH':
        results.append('Widget match not confirmed by owner; genuine acceptance deferred.');ok=False
    else:
        if 'TS-02' in refs:log('Provider rejected the current secret. Re-enter the secret from the confirmed widget.')
        ans=input('Type REENTER to replace the Worker secret with the matching widget secret, or Enter to retain the current secret: ').strip().upper()
        if ans=='REENTER':
            with warnings.catch_warnings():
                warnings.simplefilter('error',getpass.GetPassWarning);secret=getpass.getpass('Matching widget SECRET (hidden): ').strip()
            check(bool(re.fullmatch(r'[A-Za-z0-9_-]{20,200}',secret)) and not secret.startswith(('1x','2x','3x')),'Secret format validated; value not recorded')
            wrangler('secret','put','TURNSTILE_SECRET_KEY','--name','tea-website',show=False,data=secret+'\n',timeout=180);secret='';health(v);refs=negative(v);results.append('Matching widget secret re-entered by owner; value not recorded. Negative checks passed.')
        stage='real browser acceptance';ok=browser()
    results.append('Genuine browser acceptance: '+('BOTH PASSED' if ok else 'INCOMPLETE/FAILED')+'. No verification bypass applied.')
    stage='final journal';journal('CAPTCHA repair actual outcome',results+['Evidence: bakerlooms-captcha-repair.txt. No customer information, raw tokens, secrets, DNS or payments changed. Synthetic records retained where actually stored. Dependency review remains pending.']);docs_sync('Record CAPTCHA repair and actual verification outcome');check(clean(),'Final working directory clean');log('CAPTCHA REPAIR '+('VERIFIED' if ok else 'NOT YET VERIFIED')+'; see recorded references.');return 0 if ok else 1

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as exc:
        log('STOP at '+stage+': '+(str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__))
        if ready:
            try:
                journal('CAPTCHA repair interrupted',['Stage: '+stage+'. Failure: '+type(exc).__name__+'. Published source confirmed: '+str(published)+'. Do not rerun blindly; inspect Git and report first. No CAPTCHA bypass.'])
                # Only synchronize a documentation-only failure if the application tree is otherwise clean.
                paths=git('status','--porcelain','--untracked-files=all',show=False).splitlines()
                if len(paths)==1 and paths[0][3:]==CTX:docs_sync('Record interrupted CAPTCHA repair')
            except Exception:log('Could not synchronize interruption note; retain local context and report.')
        log('Report: '+str(REPORT));sys.exit(1)
