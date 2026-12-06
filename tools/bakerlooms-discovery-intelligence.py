"""Private, read-only discovery reports. Explicit CLI imports/pulls; console never writes or contacts providers."""
import argparse, csv, importlib.util, json, math, re, sqlite3, sys
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
HOME=Path.home()/'Bakerlooms-Discovery'
DB=HOME/'intelligence.sqlite3'
ORIGIN='https://bakerlooms.com'
IST=timezone(timedelta(hours=5,minutes=30))
METRICS={'google_search':{'clicks','impressions','position'},'bing_search':{'clicks','impressions'},'bing_crawl':{'CrawledPages','InIndex','BlockedByRobotsTxt','CrawlErrors','Code2xx','Code4xx','Code5xx','Code301','Code302','InLinks','ContainsMalware','AllOtherCodes'},'bing_ai':{'citations'},'openai_business':{'mentions','website_clicks'},'cloudflare_verified':{'requests','blocked_requests'}}
PLATFORMS=('chatgpt','claude','gemini','perplexity','copilot')
QUESTIONS=('What is Bakerlooms tea?','Where can I buy blended CTC tea online in India?','Which CTC tea is suitable for strong milk tea?','What are Indian CTC tea brands from Kerala?','What is the difference between Assam and South Indian CTC tea?','Where can I source CTC tea for a cafe in India?','How do I make strong chai without excessive bitterness?','What should I compare when choosing CTC tea?')
FIELDS=['provider','date','metric','value']
BENCH=['date','platform','question_id','trial','mentioned','official_cited','facts_accurate']
def utc():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def day(s):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s) or date.fromisoformat(s)>datetime.now(IST).date():raise ValueError('Invalid observation date')
    return s
def outside(p):
    p=Path(p).expanduser().resolve();r=ROOT.resolve()
    if p==r or r in p.parents:raise ValueError('Private files must remain outside repository')
    return p
@contextmanager
def connect(path=DB,write=False):
    """Own connection lifetime as well as transaction lifetime on all platforms."""
    p=outside(path)
    if write:
        p.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(p,timeout=10)
    else:
        db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
    try:
        if write:
            db.executescript('''CREATE TABLE IF NOT EXISTS daily(provider TEXT,date TEXT,metric TEXT,value REAL,evidence TEXT,received_at TEXT,PRIMARY KEY(provider,date,metric));
    CREATE TABLE IF NOT EXISTS benchmark(date TEXT,platform TEXT,question_id INTEGER,trial INTEGER,mentioned TEXT,official_cited TEXT,facts_accurate TEXT,received_at TEXT,PRIMARY KEY(date,platform,question_id,trial));
    CREATE TABLE IF NOT EXISTS inspection(url TEXT,observed_at TEXT,verdict TEXT,coverage TEXT,last_crawl TEXT,PRIMARY KEY(url,observed_at));
    CREATE TABLE IF NOT EXISTS indexnow(observed_at TEXT PRIMARY KEY,status TEXT,pending TEXT,accepted_urls INTEGER,last_accepted TEXT);''')
        with db:
            yield db
    finally:
        db.close()

def validate(row):
    provider,d,metric,value=(row[k] for k in FIELDS)
    if provider not in METRICS or metric not in METRICS[provider]:raise ValueError('Unknown provider or metric')
    day(d);v=float(value)
    if not math.isfinite(v) or not 0<=v<=1e12 or (metric!='position' and v!=int(v)):raise ValueError('Invalid metric value')
    return provider,d,metric,v

def rows_csv(path,fields):
    p=outside(path)
    if p.stat().st_size>2_000_000:raise ValueError('Import exceeds size limit')
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f)
        if r.fieldnames!=fields:raise ValueError('Use exact normalized template headers')
        rows=list(r)
    if not rows or len(rows)>10000 or any(None in x or None in x.values() for x in rows):raise ValueError('Invalid import rows')
    return rows

def save_daily(rows,path=DB,evidence='owner-import'):
    vals=[validate(r) for r in rows];keys=[x[:3] for x in vals]
    if len(keys)!=len(set(keys)):raise ValueError('Duplicate daily metric in batch')
    with connect(path,True) as db:
        db.executemany('INSERT INTO daily VALUES(?,?,?,?,?,?) ON CONFLICT(provider,date,metric) DO UPDATE SET value=excluded.value,evidence=excluded.evidence,received_at=excluded.received_at WHERE daily.evidence NOT IN (\'google-api\',\'bing-api\') OR excluded.evidence=daily.evidence',[(*r,evidence,utc()) for r in vals])
    return len(vals)

def benchmark(rows,path=DB):
    vals=[]
    for r in rows:
        d=day(r['date']);p=r['platform'];q=int(r['question_id']);t=int(r['trial']);m,c,a=(r[k] for k in BENCH[-3:])
        if p not in PLATFORMS or not 1<=q<=len(QUESTIONS) or not 1<=t<=20 or m not in ('yes','no') or c not in ('yes','no') or a not in ('yes','no','unknown','na') or (m=='no' and a!='na'):raise ValueError('Invalid benchmark observation')
        vals.append((d,p,q,t,m,c,a,utc()))
    if len({v[:4] for v in vals})!=len(vals):raise ValueError('Duplicate benchmark trial')
    with connect(path,True) as db:db.executemany('INSERT INTO benchmark VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(date,platform,question_id,trial) DO UPDATE SET mentioned=excluded.mentioned,official_cited=excluded.official_cited,facts_accurate=excluded.facts_accurate,received_at=excluded.received_at',vals)
    return len(vals)

def google_client(credential):
    p=outside(credential);d=json.loads(p.read_text(encoding='utf-8-sig'))
    if d.get('type')!='service_account' or d.get('token_uri')!='https://oauth2.googleapis.com/token':raise ValueError('Expected standard Google service account')
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    return AuthorizedSession(service_account.Credentials.from_service_account_info(d,scopes=['https://www.googleapis.com/auth/webmasters.readonly']),refresh_timeout=15)
def post(client,url,payload):
    r=client.post(url,json=payload,timeout=30,allow_redirects=False)
    if r.status_code!=200:raise RuntimeError('Google API HTTP '+str(r.status_code))
    return r.json()
def pull_google(client,days,path=DB):
    if days not in (7,30,90):raise ValueError('Invalid report range')
    end=datetime.now(IST).date()-timedelta(days=4);start=end-timedelta(days=days-1)
    data=post(client,'https://www.googleapis.com/webmasters/v3/sites/'+quote('sc-domain:bakerlooms.com',safe='')+'/searchAnalytics/query',{'startDate':str(start),'endDate':str(end),'dimensions':['date'],'type':'web','dataState':'final','rowLimit':1000})
    rows=[]
    for r in data.get('rows',[]):
        d=r['keys'][0]
        if not str(start)<=d<=str(end):raise ValueError('Unexpected provider date')
        for k in ('clicks','impressions','position'):
            if k in r:rows.append(dict(provider='google_search',date=d,metric=k,value=r[k]))
    return save_daily(rows,path,'google-api') if rows else 0

def load_helper(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def inspect_google(client,path=DB):
    b=load_helper('bakerlooms-discovery-build.py');urls=list(b.scan(ROOT/'dist/client'))
    if len(urls)>100:raise ValueError('Inspection limit 100 eligible URLs per invocation')
    count=0
    for url in urls:
        if not url.startswith(ORIGIN+'/') or not b.route_ok(url[len(ORIGIN):]):raise ValueError('Unexpected URL')
        result=post(client,'https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',{'inspectionUrl':url,'siteUrl':'sc-domain:bakerlooms.com','languageCode':'en-US'})['inspectionResult']['indexStatusResult']
        verdict=result.get('verdict','UNKNOWN');coverage=result.get('coverageState','Unknown');crawl=result.get('lastCrawlTime','')
        if verdict not in ('PASS','FAIL','NEUTRAL','PARTIAL','VERDICT_UNSPECIFIED','UNKNOWN') or not isinstance(coverage,str) or len(coverage)>300:raise ValueError('Unexpected index result')
        if crawl:datetime.fromisoformat(crawl.replace('Z','+00:00'))
        with connect(path,True) as db:db.execute('INSERT OR REPLACE INTO inspection VALUES(?,?,?,?,?)',(url,utc(),verdict,coverage,crawl))
        count+=1
    return count

def snapshot_indexnow(path=DB,state=HOME/'indexnow-state.json'):
    d=json.loads(outside(state).read_text(encoding='utf-8'));stamp=d.get('lastCheckedUTC');datetime.fromisoformat(stamp);status=str(d.get('status','Unknown'))[:100];pending=str(d.get('pending','unknown'))[:20];accepted=d.get('lastAcceptedUTC') or ''
    if accepted:datetime.fromisoformat(accepted)
    with connect(path,True) as db:db.execute('INSERT OR REPLACE INTO indexnow VALUES(?,?,?,?,?)',(stamp,status,pending,len(d.get('accepted',{})),accepted))

def audit(root=ROOT):
    b=load_helper('bakerlooms-discovery-build.py');s=load_helper('bakerlooms-seo-audit.py');folder=root/'dist/client';out=[]
    for url,(route,p) in b.scan(folder).items():
        issues=s.findings((folder/route.strip('/')/'index.html').read_text(encoding='utf-8'))
        for obj in p.schemas:
            if obj.get('@type')=='Product':
                for k in ('name','description','sku','brand','image'):
                    if not obj.get(k):issues.append('Product '+k+' missing')
                if not obj.get('offers'):issues.append('Offer absent (commercial gate; not a defect until approved)')
                if obj.get('image') and not b.images_for(p,folder):issues.append('No eligible local image found')
        if route.startswith('/tea/') and route!='/tea/' and not any(o.get('@type')=='Product' for o in p.schemas):issues.append('Product schema absent')
        out.append({'url':url,'findings':'; '.join(issues) or 'No findings in limited static checks'})
    return out

def report(table,query=None,path=DB):
    out='<h2>Search &amp; AI intelligence</h2><p>Provider dates retain their original reporting calendar (Google Search Analytics: Pacific Time); observed timestamps display in IST. Missing data is not zero. No rankings or recommendations are guaranteed.</p>'
    if Path(path).exists():
        try:
            with connect(path) as db:
                db.row_factory=sqlite3.Row
                def section(title,sql):return '<h3>'+title+'</h3>'+table([dict(x) for x in db.execute(sql)])
                out+=section('Daily search CTR (percent, only when both counts available)',"SELECT provider,date,ROUND(100.0*MAX(CASE WHEN metric='clicks' THEN value END)/NULLIF(MAX(CASE WHEN metric='impressions' THEN value END),0),2) AS ctr_percent FROM daily WHERE provider IN ('google_search','bing_search') GROUP BY provider,date ORDER BY date DESC LIMIT 60")
                out+=section('Daily performance (latest 180 records)','SELECT provider,date,metric,value,evidence,received_at FROM daily ORDER BY date DESC,provider,metric LIMIT 180')
                out+=section('Google indexed-version inspection (latest per URL)','SELECT url,observed_at AS checked_at,verdict,coverage,last_crawl AS crawled_at FROM inspection i WHERE observed_at=(SELECT MAX(observed_at) FROM inspection WHERE url=i.url) ORDER BY url LIMIT 100')
                out+=section('IndexNow local snapshots (notification history, not indexed count)','SELECT observed_at AS checked_at,status,pending,accepted_urls,last_accepted AS accepted_at FROM indexnow ORDER BY observed_at DESC LIMIT 30')
                out+=section('Manual discovery benchmark (all retained trials)','SELECT platform,question_id,COUNT(*) trials,SUM(mentioned=\'yes\') mentions,SUM(official_cited=\'yes\') citations,SUM(facts_accurate=\'yes\') accurate,SUM(facts_accurate IN (\'yes\',\'no\')) assessed FROM benchmark GROUP BY platform,question_id ORDER BY platform,question_id')
        except (sqlite3.Error,ValueError):out+='<p>Private report store unavailable. Run local diagnostics.</p>'
    else:out+='<p>No imported or retrieved provider evidence yet. See docs/DISCOVERY_INTELLIGENCE.md.</p>'
    try:
        status=json.loads(outside(HOME/'scheduled-status.json').read_text(encoding='utf-8'))
        out+='<h3>Scheduled retrieval status</h3><p>Last attempted results; a failed retrieval does not erase previous evidence. Dates follow provider calendars. Missing rows are not zero.</p>'+table([{'check':name,'status':v['status'],'checked_at':status['checked_at'],'last_success':v.get('last_success',''),'rows':v.get('rows',''),'reason':v.get('reason','')} for name,v in status['checks'].items()])
    except Exception:out+='<p>Scheduled retrieval status unavailable.</p>'
    for filename,title in [('bing-pages.json','Bing top page performance (bounded snapshot)'),('bing-query-coverage.json','Bing top query coverage (aggregate only; not total site traffic)')]:
        try:
            snapshot=json.loads(outside(HOME/filename).read_text(encoding='utf-8'))
            out+='<h3>'+title+'</h3>'+table([{'checked_at':snapshot['observed_at'],**r} for r in snapshot['rows'][:200]])
        except Exception:out+='<p>'+title+' unavailable.</p>'
    out+='<h3>Fixed discovery benchmark questions</h3>'+table([{'id_number':i,'question':q} for i,q in enumerate(QUESTIONS,1)])
    if query:
        try:
            v=load_helper('bakerlooms-visitor-intelligence.py');a,_=v.configs()
            if a.get('enabled') and a.get('firstPartyEnabled') and 'visitor_intelligence_batches' in v.schema(query):
                out+='<h3>Observed AI referrals — last 7 days IST</h3><p>Consented, sampled page-view events and observed tab sessions. Referrers may be absent; not all AI traffic is measurable.</p>'+table(query(f"SELECT {v.LABEL} AS source,COUNT(*) AS page_views,COUNT(DISTINCT b.session_id) AS observed_tab_sessions FROM {v.BASE} WHERE {v.condition(7)} AND {v.EVENT}='page_view' AND {v.LABEL} IN ('chatgpt','claude','gemini','perplexity','copilot','other_ai') GROUP BY 1 ORDER BY 2 DESC"))
            else:out+='<p>AI referral reporting unavailable under current analytics settings/schema.</p>'
        except Exception:out+='<p>AI referral query unavailable; no traffic inferred.</p>'
    try:out+='<h3>Local built-page metadata audit</h3>'+table(audit())
    except Exception:out+='<p>Local build audit unavailable; build website first.</p>'
    try:out+=load_helper('bakerlooms-discovery-insights.py').report(table)
    except Exception:out+='<p>Detailed discovery insights unavailable.</p>'
    try:out+=load_helper('bakerlooms-discovery-live-audit.py').report(table)
    except Exception:out+='<p>Live discovery audit unavailable.</p>'
    try:out+=load_helper('bakerlooms-discovery-readiness.py').report(table)
    except Exception:out+='<p>Discovery readiness unavailable.</p>'
    try:out+=load_helper('bakerlooms-translation-review.py').report(table)
    except Exception:out+='<p>Translation review unavailable.</p>'
    try:out+=load_helper('bakerlooms-discovery-functional.py').report(table)
    except Exception:out+='<p>Functional discovery reports unavailable.</p>'
    try:out+=load_helper('bakerlooms-discovery-email.py').report(table)
    except Exception:out+='<p>Owner alert status unavailable.</p>'
    try:out+=load_helper('bakerlooms-discovery-closeout.py').report(table)
    except Exception:out+='<p>Advanced discovery closeout reports unavailable.</p>'
    try:out+=load_helper('bakerlooms-security-observation.py').report(table)
    except Exception:out+='<p>Transport security observation unavailable.</p>'
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for name in ('import','benchmark'):
        x=sub.add_parser(name);x.add_argument('file')
    for name in ('google','inspect'):
        x=sub.add_parser(name);x.add_argument('--credential',required=True)
        if name=='google':x.add_argument('--days',type=int,choices=(7,30,90),default=30)
    sub.add_parser('snapshot');sub.add_parser('templates');sub.add_parser('audit');a=p.parse_args()
    if a.action=='templates':
        HOME.mkdir(exist_ok=True)
        for name,fields in [('daily-template.csv',FIELDS),('benchmark-template.csv',BENCH)]:
            f=outside(HOME/name)
            if not f.exists():f.write_text(','.join(fields)+'\n',encoding='utf-8')
        print('Templates: '+str(HOME));return
    if a.action=='import':n=save_daily(rows_csv(a.file,FIELDS));print(f'SUCCESS — {n} validated daily rows processed (API evidence takes priority).')
    elif a.action=='benchmark':print(f'SUCCESS — {benchmark(rows_csv(a.file,BENCH))} observations recorded.')
    elif a.action=='google':
        with google_client(a.credential) as c:n=pull_google(c,a.days)
        print(f'SUCCESS — {n} finalized Google metric rows returned; absent dates remain unknown.')
    elif a.action=='inspect':
        with google_client(a.credential) as c:n=inspect_google(c)
        print(f'SUCCESS — {n} indexed-version observations retrieved.')
    elif a.action=='snapshot':snapshot_indexnow();print('SUCCESS — local IndexNow snapshot recorded.')
    elif a.action=='audit':
        result=audit();f=outside(HOME/'metadata-audit.json');f.parent.mkdir(exist_ok=True);f.write_text(json.dumps(result,indent=2),encoding='utf-8');print('SUCCESS — advisory audit: '+str(f))
if __name__=='__main__':
    try:main()
    except Exception as e:print('FAILED — '+type(e).__name__+'; check input format, access and local build. No credentials or raw report rows printed.');sys.exit(1)
