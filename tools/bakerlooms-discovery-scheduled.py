"""Private scheduled retrieval; no publishing or production mutations."""
import argparse, contextlib, getpass, importlib.util, json, math, os, re, subprocess, sys, tempfile, time, warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
ROOT=Path(__file__).resolve().parents[1]
def load():
    s=importlib.util.spec_from_file_location('discovery',ROOT/'tools/bakerlooms-discovery-intelligence.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
D=load(); HOME=D.HOME; KEY=HOME/'bing-key.dpapi'; STATE=HOME/'scheduled-status.json'; CONFIG=Path.home()/'Bakerlooms-private-config/analytics-reporting.json'
SITE='https://bakerlooms.com/'; METHODS={'GetUserSites','GetRankAndTrafficStats','GetCrawlStats','GetQueryStats','GetPageStats'}
CRAWL={'CrawledPages','InIndex','BlockedByRobotsTxt','CrawlErrors','Code2xx','Code4xx','Code5xx','Code301','Code302','InLinks','ContainsMalware','AllOtherCodes'}
class SafeError(RuntimeError):pass
# Microsoft ApiErrorCode enum; never log provider Message, response body, URL or headers.
FAULTS={0:'None',1:'InternalError',2:'UnknownError',3:'InvalidApiKey',4:'ThrottleUser',5:'ThrottleHost',6:'UserBlocked',7:'InvalidUrl',8:'InvalidParameter',9:'TooManySites',10:'UserNotFound',11:'NotFound',12:'AlreadyExists',13:'NotAllowed',14:'NotAuthorized',15:'UnexpectedState',16:'Deprecated'}
def fault_code(error):
    try:
        raw=error.read(16385)
        if len(raw)>16384:return None
        obj=json.loads(raw)
        code=obj.get('ErrorCode') if isinstance(obj,dict) else None
        return code if type(code) is int and 0<=code<=999 else None
    except Exception:return None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def bing_request(method,key,site=SITE,opener=None,sleep=time.sleep):
    if method not in METHODS or site.rstrip('/')!=SITE.rstrip('/'):raise SafeError('Disallowed API request')
    args={'apikey':key}
    if method!='GetUserSites':args['siteUrl']=site
    req=Request('https://ssl.bing.com/webmaster/api.svc/json/'+method+'?'+urlencode(args),headers={'Accept':'application/json','Content-Type':'application/json; charset=utf-8','User-Agent':'Bakerlooms-Private-Reporting/1.0'})
    op=opener or build_opener(NoRedirect())
    for n in range(3):
        try:
            with op.open(req,timeout=30) as r:
                raw=r.read(8_000_001)
            if len(raw)>8_000_000:raise SafeError('Bing response exceeds limit')
            obj=json.loads(raw); data=obj.get('d')
            if not isinstance(data,list) or len(data)>30000 or not all(isinstance(x,dict) for x in data):raise SafeError('Unexpected Bing response shape')
            return data
        except HTTPError as e:
            code=e.code
            try:fault=fault_code(e)
            finally:e.close()
            if code not in (429,500,502,503,504) or n==2:
                detail=('; API code '+str(fault)+' ('+FAULTS.get(fault,'Unmapped')+')') if fault is not None else '; no recognized API code'
                raise SafeError('Bing '+method+' HTTP '+str(code)+detail) from None
        except (URLError,TimeoutError,OSError):
            if n==2:raise SafeError('Bing transport unavailable') from None
        sleep(2**n)
    raise SafeError('Bing retry exhausted')

def verified_site(key,request=bing_request):
    for row in request('GetUserSites',key):
        u=row.get('Url','')
        if isinstance(u,str) and u.rstrip('/')==SITE.rstrip('/') and row.get('IsVerified') is True:return u
    raise SafeError('Exact HTTPS Bakerlooms property not verified in Bing API')

def provider_date(value):
    # Microsoft WCF timestamp contains UTC epoch milliseconds and original offset.
    if not isinstance(value,str):raise SafeError('Invalid Bing date')
    m=re.fullmatch(r'/Date\((-?\d{1,15})([+-])(\d{2})(\d{2})\)/',value)
    if m:
        ms,sign,h,minute=m.groups();h=int(h);minute=int(minute)
        if h>14 or minute>59:raise SafeError('Invalid Bing offset')
        tz=timezone(timedelta(minutes=(h*60+minute)*(1 if sign=='+' else -1)))
        d=datetime.fromtimestamp(int(ms)/1000,timezone.utc).astimezone(tz).date().isoformat()
    elif re.fullmatch(r'/Date\(-?\d{1,15}\)/',value):
        d=datetime.fromtimestamp(int(value[6:-2])/1000,timezone.utc).date().isoformat()
    elif re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):d=value
    else:raise SafeError('Unsupported Bing date format')
    return D.day(d)

def count(v):
    if type(v) is not int or not 0<=v<=10**12:raise SafeError('Invalid Bing count')
    return v

def daily(data,provider,fields,path=D.DB):
    rows=[]
    for r in data:
        d=provider_date(r['Date'])
        for field,metric in fields.items():
            if field in r:rows.append(dict(provider=provider,date=d,metric=metric,value=count(r[field])))
    return D.save_daily(rows,path,'bing-api') if rows else 0

def page_rows(data):
    rows=[]
    for r in data:
        u=r.get('Query','');p=urlsplit(u) if isinstance(u,str) else None
        if not p or p.scheme!='https' or p.netloc!='bakerlooms.com' or p.query or p.fragment or not re.fullmatch(r'/[A-Za-z0-9/_-]*',p.path or '/') or (p.path or '/').startswith(('/api','/keystatic','/cart','/checkout','/order','/admin')):continue
        rows.append({'url':SITE.rstrip('/')+(p.path or '/'),'date':provider_date(r['Date']),'clicks':count(r['Clicks']),'impressions':count(r['Impressions'])})
    return sorted(rows,key=lambda r:(r['date'],r['impressions']),reverse=True)[:200]

def query_summary(data):
    # Retain aggregate counts only; search strings can contain personal data.
    groups={}
    for r in data:
        d=provider_date(r['Date']);g=groups.setdefault(d,{'date':d,'returned_query_rows':0,'reported_clicks':0,'reported_impressions':0})
        g['returned_query_rows']+=1;g['reported_clicks']+=count(r['Clicks']);g['reported_impressions']+=count(r['Impressions'])
    return sorted(groups.values(),key=lambda x:x['date'],reverse=True)[:90]

def atomic_json(p,obj):
    p=D.outside(p);p.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=p.parent,prefix='.discovery-');temp=Path(name)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
        os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)

def dpapi(value,decrypt=False):
    if os.name!='nt':raise SafeError('Windows DPAPI required')
    # No secret in arguments, shell history, logs or environment. DPAPI current-user scope.
    code=('$s=[Console]::In.ReadToEnd();$x=ConvertTo-SecureString $s;'
          '$p=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($x);try{[Console]::Write([Runtime.InteropServices.Marshal]::PtrToStringBSTR($p))}finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($p)}' if decrypt else '$s=[Console]::In.ReadToEnd();ConvertFrom-SecureString (ConvertTo-SecureString $s -AsPlainText -Force)')
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],input=value,text=True,capture_output=True,timeout=30)
    if p.returncode or not p.stdout.strip():raise SafeError('Windows credential protection failed')
    return p.stdout.strip()

def get_key():
    return dpapi(D.outside(KEY).read_text(encoding='ascii'),True)

def activate_key():
    if KEY.exists():return verified_site(get_key())
    if not sys.stdin.isatty():raise SafeError('Use interactive PowerShell to enter Bing key')
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        key=getpass.getpass('Paste Bing Webmaster API key (hidden), then Enter: ').strip()
    if not re.fullmatch(r'[A-Za-z0-9_-]{12,256}',key):raise SafeError('Unexpected Bing key format')
    site=verified_site(key); encrypted=dpapi(key)
    p=D.outside(KEY);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='ascii') as f:f.write(encrypted)
    return site

def google_credential():
    p=D.outside(CONFIG);v=json.loads(p.read_text(encoding='utf-8-sig'))['credential_path'];p=D.outside(v)
    if not p.is_file():raise SafeError('Google credential unavailable')
    return p

def safe_reason(ex):
    if isinstance(ex,SafeError):return str(ex)
    if isinstance(ex,RuntimeError) and re.fullmatch(r'Google API HTTP \d{3}',str(ex)):return str(ex)
    return type(ex).__name__

def run_reports(force=False):
    # Windows scheduled task policy prevents task overlap; mutex also covers manual runs.
    import msvcrt
    HOME.mkdir(parents=True,exist_ok=True)
    p=D.outside(HOME/'scheduled.lock');p.touch(exist_ok=True)
    with p.open('r+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SafeError('Another discovery retrieval is active') from None
        try:return _run_reports(force)
        finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def _run_reports(force=False):
    previous=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    last=previous.get('last_success',{}); results={}; now=D.utc()
    def check(name,fn,weekly=False):
        if weekly and not force and name in last and datetime.now(timezone.utc)-datetime.fromisoformat(last[name])<timedelta(days=7):
            results[name]={'status':'NOT_DUE','last_success':last[name]};return
        try:
            value=fn();last[name]=D.utc();results[name]={'status':'PASS','rows':value,'last_success':last[name]}
        except Exception as e:results[name]={'status':'FAIL','reason':safe_reason(e),'last_success':last.get(name,'')}
        atomic_json(STATE,{'checked_at':now,'last_success':last,'checks':results})
    def google(inspect=False):
        with D.google_client(google_credential()) as client:return D.inspect_google(client) if inspect else D.pull_google(client,30)
    check('Google Search Analytics',google)
    check('Google URL Inspection',lambda:google(True),True)
    def page_opportunities():
        with D.google_client(google_credential()) as client:return D.load_helper('bakerlooms-discovery-insights.py').pull_pages(client)
    check('Google page opportunities',page_opportunities,True)
    auth={}
    def bing(method,fn):
        if not auth:
            try:
                if not KEY.is_file():raise SafeError('Bing key not activated')
                key=get_key();auth.update(key=key,site=verified_site(key))
            except Exception as ex:auth['error']=safe_reason(ex)
        if 'error' in auth:raise SafeError(auth['error'])
        return fn(bing_request(method,auth['key'],auth['site']))
    check('Bing traffic',lambda:bing('GetRankAndTrafficStats',lambda data:daily(data,'bing_search',{'Clicks':'clicks','Impressions':'impressions'})))
    check('Bing crawl and index',lambda:bing('GetCrawlStats',lambda data:daily(data,'bing_crawl',{k:k for k in CRAWL})))
    def save_extra(name,rows):atomic_json(HOME/name,{'observed_at':D.utc(),'rows':rows});return len(rows)
    check('Bing page performance',lambda:bing('GetPageStats',lambda x:save_extra('bing-pages.json',page_rows(x))),True)
    check('Bing query coverage',lambda:bing('GetQueryStats',lambda x:save_extra('bing-query-coverage.json',query_summary(x))),True)
    check('IndexNow snapshot',lambda:(D.snapshot_indexnow() or 1))
    check('Technical SEO audit',lambda:save_extra('scheduled-metadata-audit.json',D.audit()))
    check('Live public discovery audit',lambda:D.load_helper('bakerlooms-discovery-live-audit.py').retrieve(),True)
    check('Discovery readiness',lambda:D.load_helper('bakerlooms-discovery-readiness.py').retrieve())
    check('Translation review status',lambda:D.load_helper('bakerlooms-translation-review.py').retrieve())
    check('Private merchant draft export',lambda:D.load_helper('bakerlooms-discovery-functional.py').exports())
    check('Local Chromium smoke audit',lambda:D.load_helper('bakerlooms-discovery-functional.py').browser(),True)
    check('Validated private merchant candidate',lambda:D.load_helper('bakerlooms-discovery-closeout.py').merchant())
    check('Normalized discovery report intake',lambda:D.load_helper('bakerlooms-discovery-closeout.py').intake())
    check('Advanced local browser audit',lambda:D.load_helper('bakerlooms-discovery-closeout.py').advanced(),True)
    check('Live transport and response-header security',lambda:D.load_helper('bakerlooms-security-observation.py').collect())
    check('Deduplicated discovery incidents',lambda:D.load_helper('bakerlooms-discovery-functional.py').alerts())
    check('Owner email alerts',lambda:D.load_helper('bakerlooms-discovery-email.py').dispatch())
    atomic_json(STATE,{'checked_at':now,'last_success':last,'checks':results})
    return results

def main():
    a=argparse.ArgumentParser();a.add_argument('action',choices=('activate','run'));a.add_argument('--force',action='store_true');x=a.parse_args()
    try:
        if x.action=='activate':activate_key();print('SUCCESS — verified Bing property; Windows-protected key stored.');return 0
        r=run_reports(x.force);fails=[k for k,v in r.items() if v['status']=='FAIL'];print(('PARTIAL' if fails else 'SUCCESS')+f' — {len(r)-len(fails)} checks passed/not due; {len(fails)} failed.')
        for k in fails:print('Needs attention: '+k+' — '+r[k]['reason'])
        if fails:print('Private status: '+str(STATE))
        return 2 if fails else 0
    except Exception as e:print('FAILED — '+safe_reason(e));return 1
if __name__=='__main__':sys.exit(main())
