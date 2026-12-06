"""Private evidence imports, page opportunities and actionable discovery warnings."""
import argparse, csv, importlib.util, json, math, re, sqlite3, sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    s=importlib.util.spec_from_file_location(name,ROOT/'tools'/name);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
D=load('bakerlooms-discovery-intelligence.py')
DB=D.HOME/'insights.sqlite3'
CRAWLERS=('googlebot','bingbot','oai-searchbot','chatgpt-user','claude-searchbot','claude-user','perplexitybot','perplexity-user','duckduckbot','other-verified')
BUCKETS=('2xx','3xx','403','429','other-4xx','5xx')
CRAWL_FIELDS=['date','crawler','http_bucket','requests']
CITE_FIELDS=['start','end','url','citations']
LOCALE_FIELDS=['source_url','language','proposed_path','review_status']
def require(ok):
    if not ok:raise ValueError('Invalid or inconsistent discovery evidence')
def number(x):
    require(not isinstance(x,bool) and isinstance(x,(str,int,float)))
    v=float(x);require(math.isfinite(v) and 0<=v<=1e12 and v.is_integer());return int(v)
def eligible():return set(D.load_helper('bakerlooms-discovery-build.py').scan(ROOT/'dist/client'))
@contextmanager
def db(path=DB,write=False):
    p=D.outside(path)
    if write:p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p if write else p.as_uri()+'?mode=ro',uri=not write,timeout=10)
    try:
        c.row_factory=sqlite3.Row
        if write:c.executescript('''CREATE TABLE IF NOT EXISTS crawler(date TEXT,crawler TEXT,bucket TEXT,requests INTEGER,received_at TEXT,PRIMARY KEY(date,crawler,bucket));
CREATE TABLE IF NOT EXISTS citation(start TEXT,end TEXT,url TEXT,citations INTEGER,received_at TEXT,PRIMARY KEY(start,end,url));
CREATE TABLE IF NOT EXISTS page_window(start TEXT,end TEXT,url TEXT,clicks INTEGER,impressions INTEGER,position REAL,received_at TEXT,PRIMARY KEY(start,end,url));
CREATE TABLE IF NOT EXISTS page_runs(start TEXT,end TEXT,rows INTEGER,received_at TEXT,PRIMARY KEY(start,end));''')
        with c:yield c
    finally:c.close()
def save(kind,rows,path=DB,urls=None):
    require(kind in ('crawler','citation') and 0<len(rows)<=10000)
    vals=[];stamp=D.utc()
    if kind=='crawler':
        for r in rows:
            d=D.day(r['date']);require(r['crawler'] in CRAWLERS and r['http_bucket'] in BUCKETS);vals.append((d,r['crawler'],r['http_bucket'],number(r['requests']),stamp))
        sql='INSERT INTO crawler VALUES(?,?,?,?,?) ON CONFLICT(date,crawler,bucket) DO UPDATE SET requests=excluded.requests,received_at=excluded.received_at'
    else:
        urls=eligible() if urls is None else urls
        for r in rows:
            a,b=D.day(r['start']),D.day(r['end']);require(a<=b and (datetime.fromisoformat(b)-datetime.fromisoformat(a)).days<=366 and r['url'] in urls);vals.append((a,b,r['url'],number(r['citations']),stamp))
        sql='INSERT INTO citation VALUES(?,?,?,?,?) ON CONFLICT(start,end,url) DO UPDATE SET citations=excluded.citations,received_at=excluded.received_at'
    require(len({r[:3] for r in vals})==len(vals))
    with db(path,True) as c:c.executemany(sql,vals)
    return len(vals)
def pull_pages(client,path=DB,urls=None,end=None):
    # Only top page rows, no raw queries, country or device identifiers.
    urls=eligible() if urls is None else urls
    end=end or (datetime.now(timezone.utc).date()-timedelta(days=4));start=end-timedelta(days=27);a,b=str(start),str(end)
    data=D.post(client,'https://www.googleapis.com/webmasters/v3/sites/'+quote('sc-domain:bakerlooms.com',safe='')+'/searchAnalytics/query',{'startDate':a,'endDate':b,'dimensions':['page'],'type':'web','dataState':'final','rowLimit':1000,'aggregationType':'byPage'})
    rows=data.get('rows',[]);require(isinstance(rows,list) and len(rows)<=1000)
    vals=[];stamp=D.utc()
    for r in rows:
        keys=r['keys'];require(isinstance(keys,list) and len(keys)==1 and isinstance(keys[0],str));u=keys[0]
        if u not in urls:continue
        clicks,imps=number(r['clicks']),number(r['impressions']);pos=float(r['position']);require(math.isfinite(pos) and 0<=pos<=100000 and clicks<=imps)
        vals.append((a,b,u,clicks,imps,pos,stamp))
    require(len({r[2] for r in vals})==len(vals))
    with db(path,True) as c:
        c.execute('DELETE FROM page_window WHERE start=? AND end=?',(a,b));c.executemany('INSERT INTO page_window VALUES(?,?,?,?,?,?,?)',vals);c.execute('INSERT OR REPLACE INTO page_runs VALUES(?,?,?,?)',(a,b,len(vals),stamp))
    return len(vals)
def opportunities(rows):
    out=[]
    for r in rows:
        n=r['impressions'];ctr=100*r['clicks']/n if n else None;pos=r['position']
        if n>=100 and 4<=pos<=20 and ctr is not None and ctr<2:action='Review title, snippet and search intent (heuristic)'
        elif n>=100 and pos>20:action='Review content depth and internal links (heuristic)'
        else:action='Observe; insufficient evidence for priority'
        out.append(dict(r,ctr_percent=round(ctr,2) if ctr is not None else None,action=action))
    return sorted(out,key=lambda x:x['impressions'],reverse=True)
def warnings(evidence=D.DB,state=D.HOME/'scheduled-status.json',path=DB,now=None):
    now=now or datetime.now(timezone.utc);out=[]
    def add(issue,detail):out.append({'issue':issue,'detail':detail})
    try:
        status=json.loads(D.outside(state).read_text(encoding='utf-8'));last=datetime.fromisoformat(status['checked_at']);require(last.tzinfo is not None)
        if now-last>timedelta(days=2):add('Reporting stale','No scheduled run in over 48 hours; check Task Scheduler')
        allowed={'Google Search Analytics','Google URL Inspection','Bing traffic','Bing crawl and index','Bing page performance','Bing query coverage','IndexNow snapshot','Technical SEO audit','Google page opportunities','Live public discovery audit'}
        for name,v in status['checks'].items():
            if name in allowed and v.get('status')=='FAIL':add('Retrieval failed',name+'; inspect private scheduled status')
    except Exception:add('Reporting evidence unavailable','No valid local scheduled status')
    if Path(evidence).exists():
        try:
            with D.connect(evidence) as c:
                for u,verdict in c.execute("SELECT url,verdict FROM inspection i WHERE observed_at=(SELECT MAX(observed_at) FROM inspection WHERE url=i.url) AND verdict IN ('FAIL','PARTIAL','NEUTRAL') ORDER BY url LIMIT 100"):
                    add('Google indexing review',u+' — '+verdict+'; inspect indexed version')
                r=c.execute('SELECT status,pending FROM indexnow ORDER BY observed_at DESC LIMIT 1').fetchone()
                if r and ('fail' in r[0].lower() or 'error' in r[0].lower()):add('IndexNow review','Latest local notification snapshot reports failure')
                # Compare complete 7-day windows only; never turn missing data into zero.
                for provider in ('google_search','bing_search'):
                    rows=dict(c.execute('SELECT date,value FROM daily WHERE provider=? AND metric=? ORDER BY date DESC LIMIT 30',(provider,'impressions')))
                    if not rows:continue
                    end=datetime.fromisoformat(max(rows)).date();days=[str(end-timedelta(days=i)) for i in range(14)]
                    if all(d in rows for d in days):
                        new=sum(rows[d] for d in days[:7]);old=sum(rows[d] for d in days[7:]);
                        if old>=100 and new<=old*.5:add('Impression decline',provider+' — at least 50% lower than prior complete 7-day window; investigate, not a ranking diagnosis')
        except (sqlite3.Error,ValueError):add('Indexing evidence unavailable','Private evidence store could not be read')
    if Path(path).exists():
        try:
            cutoff=str(now.date()-timedelta(days=7))
            with db(path) as c:
                for r in c.execute("SELECT crawler,bucket,SUM(requests) n FROM crawler WHERE date>=? AND bucket IN ('403','429','5xx') GROUP BY crawler,bucket HAVING n>0",(cutoff,)):
                    add('Crawler response review',f"{r['crawler']}: {r['n']} reported {r['bucket']} requests in imported recent evidence; investigate without bypassing security")
        except sqlite3.Error:add('Crawler evidence unavailable','Private insights database could not be read')
    return out

def locale_plan(rows,urls):
    # Readiness checker only; no routes, markup or translated facts are published.
    seen=set();out=[]
    for r in rows:
        u,lang,p,review=(r[k] for k in LOCALE_FIELDS);require(u in urls and lang in ('hi-IN','ml-IN') and review in ('draft','reviewed'))
        prefix={'hi-IN':'hi','ml-IN':'ml'}[lang];require(re.fullmatch('/'+prefix+r'/(?:[a-z0-9-]+/)*',p) is not None and (u,lang) not in seen and p not in seen);seen.update(((u,lang),p));out.append({'source_url':u,'language':lang,'proposed_path':p,'review_status':review})
    return out

def report(table,path=DB):
    out='<h2>Discovery opportunities and evidence</h2><p>Private observations only. Imports are owner-normalized, not independently authenticated. Absence is unknown; citation windows must not be summed across overlaps.</p>'
    alerts=warnings(path=path);out+='<h3>Actionable warnings</h3>'+ (table(alerts) if alerts else '<p>No warnings under the limited checks; not proof of full health.</p>')
    if not Path(path).exists():return out+'<p>No detailed discovery evidence yet.</p>'
    try:
        with db(path) as c:
            r=c.execute('SELECT * FROM page_runs ORDER BY end DESC LIMIT 1').fetchone()
            if r:
                out+='<h3>Google page opportunities — latest 28-day finalized top rows</h3>'+table([dict(r)])+table(opportunities([dict(x) for x in c.execute('SELECT url,clicks,impressions,position FROM page_window WHERE start=? AND end=? ORDER BY impressions DESC LIMIT 200',(r['start'],r['end']))]))
            out+='<h3>Bing AI cited pages — imported report windows</h3>'+table([dict(r) for r in c.execute('SELECT * FROM citation ORDER BY end DESC,citations DESC LIMIT 200')])
            out+='<h3>Cloudflare verified crawler response buckets — imported daily data</h3>'+table([dict(r) for r in c.execute('SELECT * FROM crawler ORDER BY date DESC,crawler,bucket LIMIT 200')])
            out+='<p>Response counts may be sampled estimates; no IP addresses or raw request logs retained.</p>'
    except (sqlite3.Error,ValueError):out+='<p>Detailed evidence unavailable.</p>'
    return out

def templates():
    D.HOME.mkdir(parents=True,exist_ok=True)
    for name,fields,rows in [('crawler-template.csv',CRAWL_FIELDS,[]),('bing-ai-pages-template.csv',CITE_FIELDS,[]),('locale-plan-template.csv',LOCALE_FIELDS,[]),('benchmark-worklist.csv',D.BENCH,[{'date':'','platform':p,'question_id':i,'trial':1} for p in D.PLATFORMS for i,q in enumerate(D.QUESTIONS,1)]),('benchmark-questions.csv',['question_id','question'],[{'question_id':i,'question':q} for i,q in enumerate(D.QUESTIONS,1)])]:
        f=D.outside(D.HOME/name)
        if not f.exists():
            with f.open('x',encoding='utf-8-sig',newline='') as h:w=csv.DictWriter(h,fieldnames=fields);w.writeheader();w.writerows(rows)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    for kind in ('crawler','citation','locale-plan'):
        x=s.add_parser(kind);x.add_argument('file')
    s.add_parser('templates');s.add_parser('warnings');a=p.parse_args()
    if a.action=='templates':templates();print('SUCCESS — private import templates and 40-question worklist prepared.')
    elif a.action=='warnings':print('SUCCESS — '+str(len(warnings()))+' advisory warnings; see Business Console.')
    elif a.action=='locale-plan':print('SUCCESS — '+str(len(locale_plan(D.rows_csv(a.file,LOCALE_FIELDS),eligible())))+' proposed routes validated; no publication.')
    else:print('SUCCESS — '+str(save(a.action,D.rows_csv(a.file,CRAWL_FIELDS if a.action=='crawler' else CITE_FIELDS)))+' normalized evidence rows saved.')
if __name__=='__main__':
    try:main()
    except Exception as e:print('FAILED — '+type(e).__name__+'; validate template and local build; no raw report data logged.');sys.exit(1)
