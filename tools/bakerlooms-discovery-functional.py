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

BROWSER_CODES=frozenset('PROFILE SERVER LAUNCH DEBUG_PORT TARGET SOCKET NODE_WEBSOCKET CDP_SETUP ROUTE NAVIGATION LOAD MEASUREMENT CLEANUP UNEXPECTED'.split())
def browser_candidates():
 candidates=[]
 for env in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'):
  if os.environ.get(env):
   p=Path(os.environ[env]);candidates.extend([p/'Google/Chrome/Application/chrome.exe',p/'Microsoft/Edge/Application/msedge.exe'])
 for n in ('chromium','google-chrome','msedge'):
  if shutil.which(n):candidates.append(Path(shutil.which(n)))
 seen=set();result=[]
 for p in candidates:
  key=os.path.normcase(str(p.resolve()))
  if p.is_file() and key not in seen:seen.add(key);result.append(p)
 return result[:3]

def browser_name(p):
 n=p.name.lower()
 return 'Edge' if 'edge' in n else 'Chrome' if 'chrome' in n else 'Chromium'

def browser_code(stderr):
 # Only fixed codes; never persist raw browser output, paths or URLs.
 for line in stderr.splitlines():
  if line.startswith('BL-BROWSER-') and line[11:] in BROWSER_CODES:return line[11:]
 return 'RUNNER_EXIT'

def valid_rows(rows,routes):
 if not isinstance(rows,list) or not rows or any(not isinstance(x,dict) for x in rows):return False
 if [x.get('route') for x in rows]!=routes:return False
 return all(isinstance(x.get('document_lang'),str) and x['document_lang'].strip() and all(type(x.get(k)) is int and x[k]>=0 for k in ('dom_content_loaded_ms','load_ms','missing_img_alt','empty_buttons','h1')) and type(x.get('horizontal_overflow')) is bool for x in rows)

def browser():
 state=HOME/'browser-smoke.json';now=D.utc();attempts=[]
 def save(status,rows):R.atomic(state,json.dumps({'checked_at':now,'status':status,'attempts':attempts,'rows':rows},indent=2))
 candidates=browser_candidates()
 if not candidates:
  save('NOT AVAILABLE — compatible Chromium browser not found',[]);raise RuntimeError('Browser audit: NO_BROWSER')
 folder=ROOT/'dist/client';pages=B.scan(folder);routes=[r for _,(r,_) in sorted(pages.items())];routes=sorted(routes,key=lambda x:(x!='/',x not in ('/about/','/tea/','/contact/'),x))[:8]
 if not routes:save('FAILED — NO_ROUTES',[]);raise RuntimeError('Browser audit: NO_ROUTES')
 for p in candidates:
  name=browser_name(p)
  try:
   cp=subprocess.run(['node',str(ROOT/'tools/bakerlooms-browser-audit.mjs'),'run',str(folder),str(p),*routes],capture_output=True,encoding='utf-8',errors='replace',timeout=200)
   if cp.returncode:code=browser_code(cp.stderr)
   else:
    try:rows=json.loads(cp.stdout)
    except (ValueError,TypeError):rows=None
    if valid_rows(rows,routes):
     attempts.append({'browser':name,'result':'PASS'});save('PASS — observations recorded; advisory only',rows);return len(rows)
    code='REPORT_INVALID'
  except subprocess.TimeoutExpired:code='TIMEOUT'
  except OSError:code='NODE_LAUNCH'
  attempts.append({'browser':name,'result':code})
  # Never repeatedly start browsers after timeout or incomplete profile cleanup.
  if code in ('TIMEOUT','CLEANUP','NODE_LAUNCH','NODE_WEBSOCKET'):break
 save('FAILED — '+', '.join(a['browser']+': '+a['result'] for a in attempts),[])
 raise RuntimeError('Browser audit: '+', '.join(a['browser']+': '+a['result'] for a in attempts))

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
 # Include bounded existing search/index/crawler warnings in the same owner-only incident stream.
 # Stable messages avoid new incidents merely because a crawler count changed.
 try:
  I=load('bakerlooms-discovery-insights.py')
  for item in I.warnings():
   issue=item['issue'];detail=item['detail']
   if issue=='Crawler response review':
    import re
    match=re.match(r'^([a-z-]+): \d+ reported (403|429|5xx) requests',detail)
    if match:findings.append('Crawler response review: '+match.group(1)+' '+match.group(2))
   elif issue in ('Google indexing review','Impression decline','IndexNow review','Indexing evidence unavailable','Crawler evidence unavailable'):
    findings.append(issue+': '+detail)
 except Exception:
  findings.append('Discovery insight evidence unavailable')
  for item in old.get('rows',[]):
   if item.get('status')=='OPEN' and item.get('finding','').startswith(('Crawler response review:','Google indexing review:','Impression decline:','IndexNow review:')):findings.append(item['finding'])
 advanced=R.read_json(HOME/'advanced-browser.json')
 if advanced.get('status','').startswith('PASS'):
  for v in advanced.get('visual',[]):
   route=v.get('route')
   if route not in ('/','/tea/'):continue
   if v.get('visual_status')=='CHANGED — visual review required':findings.append('Approved screenshot changed: '+route)
   if v.get('performance_review') not in (None,'No threshold breach in comparable observations','No comparable approved observation'):findings.append('Approved performance threshold exceeded: '+route)
 else:
  for item in old.get('rows',[]):
   if item.get('status')=='OPEN' and item.get('finding','').startswith(('Approved screenshot changed:','Approved performance threshold exceeded:')):findings.append(item['finding'])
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
 except Exception as e:
  print('FAILED — '+(str(e) if sys.argv[1:2]==['browser'] and isinstance(e,RuntimeError) and str(e).startswith('Browser audit: ') else type(e).__name__+'; inspect private diagnostic state.'));sys.exit(1)
