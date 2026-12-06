"""Private functional discovery exports, browser smoke tests and deduplicated local alerts."""
import csv,io,json,os,shutil,subprocess,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone
import importlib.util
ROOT=Path(__file__).resolve().parents[1]
def load(n):
 s=importlib.util.spec_from_file_location(n,ROOT/'tools'/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R=load('bakerlooms-discovery-readiness.py');B=R.B;D=R.D
HOME=D.HOME
FIELDS=('id','title','description','link','image_link','availability','price','brand')
def merchant_preview(folder):
 # No actionable commercial feed until a separate verified commerce release. Draft data is for private editing only.
 rows=[]
 for url,(route,p) in B.scan(folder).items():
  if not route.startswith('/tea/') or route=='/tea/':continue
  for s in p.schemas:
   if s.get('@type')!='Product':continue
   imgs=B.images_for(p,folder)
   rows.append(dict(id=s.get('sku',''),title=s.get('name',''),description=s.get('description',''),link=url,image_link=imgs[0] if imgs else '',availability='',price='',brand=s.get('brand',{}).get('name','') if isinstance(s.get('brand'),dict) else s.get('brand','')))
 return rows

def safe_cell(x):
 # Prevent spreadsheet formula execution when opening a private draft CSV.
 x=str(x or '');return "'"+x if x.lstrip().startswith(('=','+','-','@','\t','\r')) else x

def exports():
 rows=merchant_preview(ROOT/'dist/client');out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=FIELDS);w.writeheader();w.writerows([{k:safe_cell(r[k]) for k in FIELDS} for r in rows]);R.atomic(HOME/'merchant-DRAFT-NOT-FOR-UPLOAD.csv',out.getvalue());R.atomic(HOME/'merchant-export-status.json',json.dumps({'checked_at':D.utc(),'draft_rows':len(rows),'status':'WITHHELD — no upload-ready offers; commercial verification required'}));return len(rows)

def browser_path():
 candidates=[]
 for env in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'):
  if os.environ.get(env):
   p=Path(os.environ[env]);candidates.extend([p/'Google/Chrome/Application/chrome.exe',p/'Microsoft/Edge/Application/msedge.exe'])
 for n in ('chromium','google-chrome','msedge'):
  if shutil.which(n):candidates.append(Path(shutil.which(n)))
 return next((p for p in candidates if p.is_file()),None)

def browser():
 p=browser_path();state=HOME/'browser-smoke.json';now=D.utc()
 if not p:
  R.atomic(state,json.dumps({'checked_at':now,'status':'NOT AVAILABLE — compatible Chromium browser not found','rows':[]}));return 0
 folder=ROOT/'dist/client';pages=B.scan(folder);routes=[r for _,(r,_) in sorted(pages.items())];routes=sorted(routes,key=lambda x:(x!='/',x not in ('/about/','/tea/','/contact/'),x))[:8]
 try:
  cp=subprocess.run(['node',str(ROOT/'tools/bakerlooms-browser-audit.mjs'),'run',str(folder),str(p),*routes],capture_output=True,encoding='utf-8',errors='replace',timeout=180)
  if cp.returncode:raise RuntimeError('Browser runner exited '+str(cp.returncode))
  rows=json.loads(cp.stdout)
  if not isinstance(rows,list) or [x.get('route') for x in rows]!=routes:raise ValueError('Browser report route mismatch')
  R.atomic(state,json.dumps({'checked_at':now,'status':'PASS — observations recorded; advisory only','rows':rows},indent=2));return len(rows)
 except Exception:
  R.atomic(state,json.dumps({'checked_at':now,'status':'FAILED — browser acceptance unavailable','rows':[]}));raise RuntimeError('Browser smoke test failed; inspect local browser access and policy') from None

def merge_alerts(old,findings,now):
 # One persistent active incident per fixed finding; record resolution and reopening without repeated notifications.
 rows={r['id']:dict(r) for r in old};active=set()
 for text in sorted(set(findings))[:200]:
  if not isinstance(text,str) or len(text)>500:continue
  key=hashlib.sha256(text.encode()).hexdigest()[:24];active.add(key);r=rows.get(key)
  if r and r.get('status')=='OPEN':r['last_seen']=now
  else:rows[key]={'id':key,'finding':text,'status':'OPEN','first_seen':now,'last_seen':now,'resolved_at':''}
 for k,r in rows.items():
  if k not in active and r.get('status')=='OPEN':r.update(status='RESOLVED',resolved_at=now)
 return sorted(rows.values(),key=lambda x:(x['status']!='OPEN',x['last_seen']),reverse=False)[:500]

def alerts():
 path=HOME/'discovery-alert-history.json';old=R.read_json(path);s=R.read_json(HOME/'scheduled-status.json');l=R.read_json(HOME/'live-discovery-audit.json');now=datetime.now(timezone.utc)
 # If source evidence is unavailable, do not mark existing incidents resolved.
 if not s or not l:return 0
 findings=R.alerts(s,l,now)
 for row in old.get('rows',[]):
  prefix='Scheduled check failed: '
  if row.get('status')=='OPEN' and row.get('finding','').startswith(prefix) and s.get('checks',{}).get(row['finding'][len(prefix):],{}).get('status') not in ('PASS','FAIL'):findings.append(row['finding'])
 rows=merge_alerts(old.get('rows',[]),findings,D.utc());R.atomic(path,json.dumps({'checked_at':D.utc(),'rows':rows},indent=2));return len(rows)

def report(table):
 out='<h3>Private merchant draft export</h3><p>Not for upload. Blank price and availability intentionally prevent commercial use.</p>'
 data=R.read_json(HOME/'merchant-export-status.json');out+=table([data]) if data else '<p>No draft export yet.</p>'
 data=R.read_json(HOME/'browser-smoke.json');out+='<h3>Local mobile Chromium smoke audit</h3><p>Local loopback, blocked third-party requests. Not Lighthouse, field Core Web Vitals or full WCAG validation.</p>'+(table([{k:v for k,v in data.items() if k!='rows'}])+table(data.get('rows',[])) if data else '<p>No browser observation yet.</p>')
 data=R.read_json(HOME/'discovery-alert-history.json');out+='<h3>Deduplicated local incident history</h3><p>Owner email delivery is separately configured.</p>'+(table(data.get('rows',[])) if data else '<p>No complete alert evidence yet.</p>');return out
if __name__=='__main__':
 try:
  actions={'exports':exports,'browser':browser,'alerts':alerts};print('SUCCESS — '+str(actions[sys.argv[1]]())+' records processed.')
 except Exception as e:print('FAILED — '+type(e).__name__+'; inspect private diagnostic state.');sys.exit(1)
