"""Post-verified-deployment discovery notification. Public canonical URLs only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, os, re, sys, tempfile, urllib.request, urllib.error
ROOT=Path(__file__).resolve().parent.parent
STATE=Path.home()/'Bakerlooms-Discovery'/'indexnow-state.json'
REPORT=Path.home()/'bakerlooms-indexnow-results.txt'
ORIGIN='https://bakerlooms.com'
KEY_FILE='indexnow-verification.txt'
spec=importlib.util.spec_from_file_location('discovery_build',ROOT/'tools/bakerlooms-discovery-build.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
OPENER=urllib.request.build_opener(NoRedirect())
def request(url,body=None):
    req=urllib.request.Request(url,data=body,headers={'User-Agent':'Bakerlooms-Discovery-Verification/1.0',**({'Content-Type':'application/json; charset=utf-8'} if body is not None else {})})
    try:
        with OPENER.open(req,timeout=20) as r:return r.status,r.read(4_000_001)
    except urllib.error.HTTPError as e:return e.code,b''
def valid_url(url):
    return isinstance(url,str) and url.startswith(ORIGIN+'/') and build.route_ok(url[len(ORIGIN):])
def read_state():
    if not STATE.exists():return {}
    data=json.loads(STATE.read_text(encoding='utf-8'));assert isinstance(data,dict) and all(valid_url(u) and isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h) for u,h in data.get('accepted',{}).items()),'Invalid local IndexNow state';return data
def save(data):
    STATE.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=STATE.parent,prefix='indexnow-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,indent=2)
        os.replace(tmp,STATE)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def delta(previous,current):return sorted(u for u in previous.keys()|current.keys() if previous.get(u)!=current.get(u))
def submit():
    old=read_state();previous=old.get('accepted',{});current={u:build.page_hash(p) for u,(_,p) in build.scan(ROOT/'dist/client').items()};assert all(valid_url(u) for u in current),'Unsafe discovery URL'
    changed=delta(previous,current);now=datetime.now(timezone.utc).isoformat()
    if not changed:save({**old,'accepted':previous,'lastCheckedUTC':now,'status':'No changes','pending':0});return 'No changed URLs'
    assert len(changed)<=10000,'IndexNow batch exceeds limit'
    key=(ROOT/'public'/KEY_FILE).read_text(encoding='utf-8').strip();assert re.fullmatch('[0-9a-f]{32}',key),'Invalid public verification key'
    code,data=request(ORIGIN+'/'+KEY_FILE);assert code==200 and data.decode().strip()==key,'Live key file not verified'
    # Check each modified or deleted URL against its live response before notifying.
    for url in changed:
        status,raw=request(url)
        if url in current:
            assert status==200 and len(raw)<=4_000_000,'Live page unavailable: '+url
            p=build.parse(raw.decode('utf-8'));assert not p.noindex and p.canon==[url] and build.page_hash(p)==current[url],'Live content differs: '+url
        else:
            assert status in (404,410) or (status==200 and build.parse(raw.decode('utf-8')).noindex),'Removal not verified: '+url
    body=json.dumps({'host':'bakerlooms.com','key':key,'keyLocation':ORIGIN+'/'+KEY_FILE,'urlList':changed}).encode()
    code,_=request('https://api.indexnow.org/indexnow',body)
    if code not in (200,202):
        save({**old,'accepted':previous,'lastCheckedUTC':now,'status':'HTTP '+str(code),'pending':len(changed)});raise RuntimeError('IndexNow HTTP '+str(code)+'; retry only after reviewing provider response')
    save({'accepted':current,'lastCheckedUTC':now,'lastAcceptedUTC':now,'status':'HTTP '+str(code),'pending':0});return f'{len(changed)} URL notifications accepted (HTTP {code}); indexing not guaranteed'
if __name__=='__main__':
    try:print('IndexNow: '+submit())
    except Exception as e:
        REPORT.write_text(datetime.now(timezone.utc).isoformat()+'\n'+type(e).__name__+': '+str(e)[:500]+'\n',encoding='utf-8')
        try:
            old=read_state();save({**old,'lastCheckedUTC':datetime.now(timezone.utc).isoformat(),'status':'Verification or submission failed; see private report','pending':'unknown'})
        except Exception:pass
        print('IndexNow FAILED — report: '+str(REPORT));sys.exit(2)
