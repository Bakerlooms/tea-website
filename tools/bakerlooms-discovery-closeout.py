"""Private advanced audit results and strictly gated merchant file compiler."""
import base64, tempfile, shutil, csv, hashlib, importlib.util, io, json, math, os, re, subprocess, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
def load(n):
 s=importlib.util.spec_from_file_location(n,ROOT/'tools'/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
F=load('bakerlooms-discovery-functional.py');R=F.R;D=F.D;B=F.B;HOME=D.HOME
ADV=HOME/'advanced-browser.json';BASE=HOME/'visual-baseline.json';TOOLS=HOME/'browser-audit-tools';MERCHANT=HOME/'merchant-validated-status.json';GATE=HOME/'merchant-release-approval.json';CANDIDATE=HOME/'google-merchant-VALIDATED-PRIVATE.tsv'
# Never publish a catalog here. Require separately accepted commercial state, visible Offer,
# exact product metadata and explicit evidence of authentic image, delivery and returns.
FIELDS=('id','title','description','link','image_link','availability','price','condition','brand','gtin','mpn','identifier_exists')
AVAIL={'https://schema.org/InStock':'in_stock','https://schema.org/OutOfStock':'out_of_stock'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def product_candidate(folder,approval,settings):
 rows=[];issues=[]
 if settings.get('paymentsEnabled') is not True or settings.get('onlineOrdersEnabled') is not True: return [],['Checkout disabled; no merchant publication']
 if not isinstance(approval,dict) or approval.get('commerceAccepted') is not True or approval.get('shippingReviewed') is not True or approval.get('returnsReviewed') is not True or approval.get('merchantAccountReviewed') is not True: return [],['Separate commercial, shipping, returns and merchant acceptance required']
 products=approval.get('products',{})
 if not isinstance(products,dict):return [],['Invalid approved product evidence']
 for url,(route,p) in sorted(B.scan(folder).items()):
  if not re.fullmatch(r'/tea/[a-z0-9-]+/',route):continue
  for s in p.schemas:
   if s.get('@type')!='Product':continue
   sku=s.get('sku');a=products.get(sku,{}) if isinstance(sku,str) else {};offer=s.get('offers');imgs=B.images_for(p,folder)
   try:
    if not isinstance(a,dict) or a.get('pageHash')!=B.page_hash(p) or a.get('authenticImage') is not True or a.get('identifiersReviewed') is not True:raise ValueError
    if not isinstance(offer,dict) or offer.get('@type')!='Offer' or offer.get('priceCurrency')!='INR' or offer.get('availability') not in AVAIL or offer.get('itemCondition')!='https://schema.org/NewCondition' or offer.get('url')!=url:raise ValueError
    raw=offer.get('price');price=Decimal(str(raw));
    if not price.is_finite() or not 0<price<=Decimal('1000000') or price!=price.quantize(Decimal('.01')):raise ValueError
    brand=s.get('brand',{}).get('name') if isinstance(s.get('brand'),dict) else s.get('brand');title=s.get('name');desc=s.get('description')
    if not all(isinstance(x,str) and x.strip() for x in (sku,title,desc,brand)) or len(sku)>50 or len(title)>150 or len(desc)>5000 or len(brand)>70 or not imgs or a.get('imageUrl') not in imgs:raise ValueError
    # Approved identifiers must match public schema. Do not invent GTIN/MPN or claim no identifiers from absence alone.
    gtin=a.get('gtin','');mpn=a.get('mpn','');exists=a.get('identifierExists')
    if type(exists) is not bool or not isinstance(gtin,str) or not isinstance(mpn,str):raise ValueError
    if gtin and (not re.fullmatch(r'\d{8}|\d{12,14}',gtin) or (sum(int(v)*(3 if i%2 else 1) for i,v in enumerate(reversed(gtin)))%10) or gtin not in [s.get(k) for k in ('gtin','gtin8','gtin12','gtin13','gtin14')]):raise ValueError
    if mpn and (len(mpn)>70 or mpn!=s.get('mpn')):raise ValueError
    if (exists and not (gtin or mpn)) or (not exists and (gtin or mpn)):raise ValueError
    row=dict(zip(FIELDS,(sku,title,desc,url,a['imageUrl'],AVAIL[offer['availability']],f'{price:.2f} INR','new',brand,gtin,mpn,'yes' if exists else 'no')))
    if any(any(ord(c)<32 for c in v) or v.lstrip().startswith(('=','+','-','@')) for v in row.values()):raise ValueError
    if any(r['id']==sku for r in rows):raise ValueError
    rows.append(row)
   except (ValueError,TypeError,InvalidOperation,KeyError):issues.append('Product offer, identity, image or approval not verified: '+route)
 # All-or-nothing private output; never advertise incomplete catalog.
 return ([],issues) if issues else (rows,[])
def merchant():
 dest=D.outside(CANDIDATE);dest.unlink(missing_ok=True)
 try:
  cfg=json.loads((ROOT/'src/content/settings/index.json').read_text(encoding='utf-8-sig'));approval=R.read_json(GATE);rows,issues=product_candidate(ROOT/'dist/client',approval,cfg)
  if rows:
   out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=FIELDS,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows);R.atomic(dest,out.getvalue())
  R.atomic(MERCHANT,json.dumps({'checked_at':D.utc(),'status':'PRIVATE VALIDATED CANDIDATE — recheck live checkout, feed policy and current stock before upload' if rows else 'WITHHELD','rows':len(rows),'issues':issues or ([] if rows else ['No eligible offers'])},ensure_ascii=False));return len(rows)
 except Exception:
  dest.unlink(missing_ok=True);R.atomic(MERCHANT,json.dumps({'checked_at':D.utc(),'status':'FAILED — no candidate retained','rows':0}));raise

def compare(rows,baseline):
 old={r['route']:r for r in baseline if isinstance(r,dict) and 'route' in r}
 out=[]
 for r in rows:
  ref=old.get(r['route']);status='NO APPROVED BASELINE'
  if ref and (ref.get('browser')!=r.get('browser') or ref.get('browser_version')!=r.get('browser_version')):status='BROWSER CHANGED — not comparable'
  elif ref:status='MATCH' if ref.get('screenshot_sha256')==r.get('screenshot_sha256') else 'CHANGED — visual review required'
  metrics=[]
  if ref and not status.startswith('BROWSER CHANGED'):
   for key in ('load_ms','slow_load_ms','first_contentful_paint_ms','observed_lcp_ms'):
    prior=ref.get(key);current=r.get(key)
    if type(prior) is int and type(current) is int and prior>0 and current-prior>=250 and current>=prior*1.25:metrics.append(key)
  out.append({'route':r['route'],'visual_status':status,'performance_review':', '.join(metrics) if metrics else 'No threshold breach in comparable observations' if ref and not status.startswith('BROWSER CHANGED') else 'No comparable approved observation'})
 return out

def validated_advanced(rows,routes):
 if not F.valid_rows(rows,routes):return False
 return all(isinstance(r.get('screenshot_sha256'),str) and re.fullmatch(r'[a-f0-9]{64}',r['screenshot_sha256']) and isinstance(r.get('browser_version'),str) and re.fullmatch(r'[A-Za-z]+/[0-9.]{1,40}',r['browser_version']) and all(type(r.get(k)) is int and 0<=r[k]<=10**8 for k in ('unlabelled_controls','broken_images','slow_load_ms')) and all(r.get(k) is None or type(r[k]) is int and 0<=r[k]<=10**8 for k in ('first_contentful_paint_ms','observed_lcp_ms','observed_layout_shift_sum_milli')) and r['slow_load_ms']>0 for r in rows)

def tools_path():
 """Only use an explicitly installed private toolchain with recorded versions/hash."""
 meta=R.read_json(TOOLS/'approved.json')
 if not meta:return None
 p=D.outside(TOOLS/'node_modules/axe-core/axe.min.js');lh=D.outside(TOOLS/'node_modules/lighthouse/core/index.js');lock=D.outside(TOOLS/'package-lock.json')
 if any(not x.is_file() for x in (p,lh,lock)) or sha(p)!=meta.get('axe_sha256') or sha(lock)!=meta.get('lock_sha256') or sha(lh)!=meta.get('lighthouse_entry_sha256'):raise RuntimeError('Private browser toolchain changed; re-review required')
 return p,lh

def install_tools():
 # Explicit optional activation; no production dependency or lifecycle scripts. Lock resolution and audit must pass before execution.
 if tools_path():return 0
 dest=D.outside(TOOLS)
 if dest.exists():raise RuntimeError('Unreviewed existing private browser tool directory')
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='audit-tools-',dir=dest.parent) as temp:
  root=Path(temp)/'package';root.mkdir();(root/'package.json').write_text(json.dumps({'name':'bakerlooms-private-browser-audit','version':'1.0.0','private':True,'dependencies':{'axe-core':'4.14.1','lighthouse':'13.6.0'}}),encoding='utf-8')
  def npm(*args):
   # No secret configuration or provider output copied into logs.
   cmd=['cmd.exe','/d','/c','npm.cmd',*args] if os.name=='nt' else ['npm',*args]
   cp=subprocess.run(cmd,cwd=root,capture_output=True,encoding='utf-8',errors='replace',timeout=600)
   if cp.returncode:raise RuntimeError('Private npm '+args[0]+' failed')
   return cp.stdout
  opts=('--ignore-scripts','--registry=https://registry.npmjs.org')
  npm('install','--package-lock-only','--no-audit','--no-fund',*opts)
  lock=root/'package-lock.json';data=json.loads(lock.read_text(encoding='utf-8'))
  for name,obj in data.get('packages',{}).items():
   if name and (not obj.get('resolved','').startswith('https://registry.npmjs.org/') or not obj.get('integrity','').startswith('sha512-')):raise RuntimeError('Unreviewed package origin or integrity')
  audit=json.loads(npm('audit','--json','--registry=https://registry.npmjs.org'))
  if not audit.get('metadata',{}).get('vulnerabilities') or audit['metadata']['vulnerabilities'].get('total')!=0:raise RuntimeError('Private browser dependency audit not clean')
  npm('ci','--no-audit','--no-fund',*opts)
  for name,version in (('axe-core','4.14.1'),('lighthouse','13.6.0')):
   if json.loads((root/'node_modules'/name/'package.json').read_text(encoding='utf-8')).get('version')!=version:raise RuntimeError('Private browser package version mismatch')
  a=root/'node_modules/axe-core/axe.min.js';l=root/'node_modules/lighthouse/core/index.js';(root/'approved.json').write_text(json.dumps({'axe_sha256':sha(a),'lighthouse_entry_sha256':sha(l),'lock_sha256':sha(lock)}),encoding='utf-8');root.rename(dest)
 return 2

def save_screenshots(rows):
 for r in rows:
  data=base64.b64decode(r.pop('screenshot_png'),validate=True)
  if len(data)>6_000_000 or not data.startswith(b'\x89PNG\r\n\x1a\n') or hashlib.sha256(data).hexdigest()!=r['screenshot_sha256']:raise RuntimeError('Invalid screenshot evidence')
  dest=D.outside(HOME/'visual-current'/('home.png' if r['route']=='/' else 'tea.png'));dest.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:tmp=Path(f.name);f.write(data)
  try:os.replace(tmp,dest)
  finally:tmp.unlink(missing_ok=True)

def advanced(native_only=False):
 folder=ROOT/'dist/client';pages=B.scan(folder);routes=[r for r in ('/','/tea/') if B.ORIGIN+r in pages]
 if not routes:raise RuntimeError('No advanced browser routes')
 attempts=[];optional=None if native_only else tools_path();rows=None
 for p in F.browser_candidates():
  name=F.browser_name(p)
  cmd=['node',str(ROOT/'tools/bakerlooms-browser-audit.mjs'),'advanced',str(folder),str(p),str(optional[0]) if optional else '-',str(optional[1]) if optional else '-',*routes]
  try:
   cp=subprocess.run(cmd,capture_output=True,encoding='utf-8',errors='replace',timeout=400)
   if cp.returncode:code=F.browser_code(cp.stderr)
   else:
    try:r=json.loads(cp.stdout)
    except ValueError:r=None
    if validated_advanced(r,routes) and (not optional or (all(isinstance(x.get('axe'),dict) for x in r) and isinstance(r[0].get('lighthouse'),dict) and all(type(r[0]['lighthouse'].get(k)) is int and 0<=r[0]['lighthouse'][k]<=100 for k in ('performance','accessibility','best-practices','seo')))):rows=[{**x,'browser':name} for x in r];attempts.append({'browser':name,'result':'PASS'});break
    code='REPORT_INVALID'
  except subprocess.TimeoutExpired:code='TIMEOUT'
  except OSError:code='NODE_LAUNCH'
  attempts.append({'browser':name,'result':code})
  if code in ('TIMEOUT','CLEANUP','NODE_LAUNCH','NODE_WEBSOCKET'):break
 if not rows:
  R.atomic(ADV,json.dumps({'checked_at':D.utc(),'status':'FAILED — no advanced observations','attempts':attempts,'rows':[]}));raise RuntimeError('Advanced browser observations unavailable')
 save_screenshots(rows)
 bas=R.read_json(BASE).get('rows',[]);visual=compare(rows,bas)
 R.atomic(ADV,json.dumps({'checked_at':D.utc(),'status':'PASS — local simulated observations; advisory only','attempts':attempts,'toolchain':'approved local axe and Lighthouse' if optional else 'native CDP only; full axe/Lighthouse not activated','rows':rows,'visual':visual},ensure_ascii=False,indent=2));return len(rows)

def approve_visual():
 state=R.read_json(ADV);rows=state.get('rows',[])
 if not rows or not state.get('status','').startswith('PASS'):raise RuntimeError('No successful observation to approve')
 for r in rows:
  name='home.png' if r['route']=='/' else 'tea.png';src=D.outside(HOME/'visual-current'/name);dest=D.outside(HOME/'visual-baseline'/name)
  if sha(src)!=r['screenshot_sha256']:raise RuntimeError('Current screenshot does not match observation')
  dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
 R.atomic(BASE,json.dumps({'checked_at':D.utc(),'rows':[{k:r[k] for k in ('route','browser','browser_version','screenshot_sha256','load_ms','slow_load_ms','first_contentful_paint_ms','observed_lcp_ms')} for r in rows]},indent=2));return len(rows)

def intake():
 # Only owner-normalized CSV files explicitly placed in this private directory. Never import arbitrary raw exports.
 I=load('bakerlooms-discovery-insights.py');dest=D.outside(HOME/'discovery-intake');dest.mkdir(parents=True,exist_ok=True);state=HOME/'discovery-intake-status.json';previous=R.read_json(state).get('files',{});results={};n=0;errors=0
 for name,fields,save in [('crawler.csv',I.CRAWL_FIELDS,lambda rows:I.save('crawler',rows)),('bing-ai-pages.csv',I.CITE_FIELDS,lambda rows:I.save('citation',rows)),('benchmark.csv',D.BENCH,D.benchmark)]:
  path=dest/name
  if not path.exists():continue
  try:
   if path.is_symlink() or path.stat().st_size>2_000_000:raise ValueError('Invalid input')
   digest=sha(path)
   if previous.get(name,{}).get('sha256')==digest and previous[name].get('status')=='PASS':results[name]=previous[name];continue
   rows=D.rows_csv(str(path),fields);count=save(rows);results[name]={'sha256':digest,'status':'PASS','rows':count,'imported_at':D.utc()};n+=count
  except Exception:results[name]={'status':'FAIL','reason':'Check normalized template and current public URL eligibility'};errors+=1
 R.atomic(state,json.dumps({'checked_at':D.utc(),'files':results},indent=2))
 if errors:raise RuntimeError('One or more normalized report imports failed')
 return n

def report(table):
 data=R.read_json(ADV);out='<h3>Advanced browser observations</h3><p>Local cold cache and simulated slower network; short-window LCP and summed layout shifts (not standard CLS), not field Core Web Vitals. Exact screenshot fingerprint changes require visual review. An approved same-browser baseline is flagged for metric increases of at least 25% and 250 ms; single observations are advisory.</p>'
 if data:out+=table([{k:v for k,v in data.items() if k not in ('rows','visual')}])+table(data.get('rows',[]))+table(data.get('visual',[]))
 else:out+='<p>No advanced browser report yet.</p>'
 intake_state=R.read_json(HOME/'discovery-intake-status.json');out+='<h3>Owner-normalized discovery intake</h3><p>Place normalized CSV files in the private intake folder; unchanged accepted files are not reimported.</p>'+table([{'file':k,**{a:b for a,b in v.items() if a!='sha256'}} for k,v in intake_state.get('files',{}).items()]);m=R.read_json(MERCHANT);return out+'<h3>Merchant file compiler</h3><p>Private validated candidate only; no publication or automatic offer activation.</p>'+(table([m]) if m else '<p>Awaiting assessment.</p>')
if __name__=='__main__':
 try:
  a=sys.argv[1];n={'advanced':advanced,'merchant':merchant,'intake':intake,'approve-visual':approve_visual,'install-tools':install_tools,'advanced-native':lambda:advanced(True)}[a]();print('SUCCESS — '+str(n)+' records processed.')
 except Exception as ex:print('FAILED — '+type(ex).__name__+'; inspect private status.');sys.exit(1)
