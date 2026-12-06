"""Optional owner-only alert delivery via scoped Cloudflare Email Sending token. Off by default."""
import getpass, hashlib, importlib.util, json, re, sys, warnings
from pathlib import Path
from datetime import datetime
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
def load(n):
 s=importlib.util.spec_from_file_location(n,ROOT/'tools'/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=load('bakerlooms-discovery-scheduled.py');D=S.D;R=load('bakerlooms-discovery-readiness.py')
CONFIG=D.HOME/'discovery-email-config.json';STATE=D.HOME/'discovery-email-state.json';RECIPIENT='quality@bakerlooms.com';SENDER='notifications@send.bakerlooms.com'
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None

def send(account,token,subject,text,opener=None):
 if not re.fullmatch('[a-fA-F0-9]{32}',account) or not re.fullmatch(r'[A-Za-z0-9_-]{20,256}',token):raise ValueError('Invalid account or token format')
 req=Request('https://api.cloudflare.com/client/v4/accounts/'+account+'/email/sending/send',data=json.dumps({'to':RECIPIENT,'from':SENDER,'subject':subject,'text':text}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
 try:
  with (opener or build_opener(NoRedirect())).open(req,timeout=30) as r:raw=r.read(65537)
 except HTTPError as e:raise RuntimeError('Email HTTP '+str(e.code)) from None
 except Exception:raise RuntimeError('Email delivery outcome uncertain; no automatic retry') from None
 if len(raw)>65536:raise RuntimeError('Email response exceeds bound')
 obj=json.loads(raw);res=obj.get('result') or {};recipient=lambda k:RECIPIENT in res.get(k,[])
 if obj.get('success') is not True or recipient('permanent_bounces') or recipient('suppressed_recipients') or not (recipient('delivered') or recipient('queued')):raise RuntimeError('Email acceptance not verified')
 return 'DELIVERED' if recipient('delivered') else 'QUEUED'

def activate():
 if CONFIG.exists():raise RuntimeError('Already configured; deactivate before replacing credential')
 if not sys.stdin.isatty():raise RuntimeError('Interactive PowerShell required')
 print('Activation sends one test email to '+RECIPIENT+'. Create an account-scoped Email Sending: Edit token; do not use a global key.')
 account=input('Cloudflare account ID: ').strip()
 with warnings.catch_warnings():
  warnings.simplefilter('error',getpass.GetPassWarning);token=getpass.getpass('Scoped API token (hidden): ').strip()
 encrypted=S.dpapi(token);result=send(account,token,'Bakerlooms discovery alert activation','This is an owner-only test of the private discovery alert system. No customer data is included.')
 R.atomic(CONFIG,json.dumps({'account':account,'token_dpapi':encrypted}));R.atomic(STATE,json.dumps({'checked_at':D.utc(),'status':'ACTIVATED — test '+result}));return result

def signature(rows):
 ids=sorted((r['id'],r['first_seen']) for r in rows if r.get('status')=='OPEN');return hashlib.sha256(json.dumps(ids).encode()).hexdigest(),len(ids)
def dispatch():
 if not CONFIG.exists():return 0
 c=R.read_json(CONFIG);previous=R.read_json(STATE);history=R.read_json(D.HOME/'discovery-alert-history.json');now=D.utc();day=datetime.now(D.IST).date().isoformat()
 if not history:return 0
 sig,n=signature(history['rows'])
 if not n:
  R.atomic(STATE,json.dumps({**previous,'signature':sig,'checked_at':now,'status':'No open incidents'}));return 0
 if previous.get('signature')==sig or previous.get('attempt_day')==day:return 0
 # Persist attempt before delivery; ambiguous outcomes never trigger repeated sends.
 state={'signature':sig,'attempt_day':day,'checked_at':now,'status':'ATTEMPTED — outcome unknown'};R.atomic(STATE,json.dumps(state))
 try:
  result=send(c['account'],S.dpapi(c['token_dpapi'],True),'Bakerlooms discovery alert',f'{n} open discovery monitoring incidents. Review Search & AI Discovery in the private Business Console. No customer or search-query data is included.')
  state['status']=result;R.atomic(STATE,json.dumps(state));return 1
 except Exception:
  state['status']='FAILED OR UNCERTAIN — inspect provider before retry';R.atomic(STATE,json.dumps(state));raise RuntimeError('Owner alert email acceptance failed or uncertain') from None

def report(table):
 state=R.read_json(STATE);return '<h3>Owner email alerts</h3><p>Fixed recipient; one attempted changed-incident digest per IST day. No email transport until explicit activation.</p>'+(table([{'configured':CONFIG.exists(),'status':state.get('status','Not activated'),'checked_at':state.get('checked_at','')}]))
if __name__=='__main__':
 try:
  a=sys.argv[1]
  if a=='activate':print('SUCCESS — test email '+activate())
  elif a=='deactivate':D.outside(CONFIG).unlink(missing_ok=True);print('SUCCESS — owner alerts disabled locally; revoke token in Cloudflare separately.')
  elif a=='run':print('SUCCESS — '+str(dispatch())+' alert digests accepted.')
  else:raise ValueError('Unknown action')
 except Exception as e:print('FAILED — '+type(e).__name__+'; no token or provider response printed.');sys.exit(1)
