"""Recover one failed local module; retain successful commits and verify independent launch gates."""
from pathlib import Path
from datetime import datetime, timezone
import contextlib, importlib.util, json, sys
ROOT=Path.cwd()
REPORT=Path.home()/'bakerlooms-consolidated-closeout-results.txt'
SELF='tools/bakerlooms-consolidated-closeout.py'
BASE='49a3d69637c712e462797b4fb30e321bd81459b4'
OWNER='tools/bakerlooms-owner.py'
HTTP_TEST='tools/test-console-rejected-post.py'
STOCK_TEST='tools/test-stock-reconciliation-http.py'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
OLD="        if not self.allowed() or self.headers.get('Origin')!=origin:return self.send('Not found',404)"
NEW="        if not self.allowed() or self.headers.get('Origin')!=origin:return self.reject_post()"
METHOD='''    def reject_post(self):
        # Do not parse or act on rejected requests. Consume only a small, fully
        # framed body before closing; unread bytes can cause a TCP reset on Windows.
        self.close_connection=True
        lengths=self.headers.get_all('Content-Length') or []
        if len(lengths)==1 and not self.headers.get('Transfer-Encoding') and re.fullmatch(r'[0-9]{1,4}',lengths[0]):
            size=int(lengths[0])
            if 0<size<=4096:
                previous=self.connection.gettimeout()
                try:
                    self.connection.settimeout(1.0)
                    self.rfile.read(size)
                except (OSError,ValueError):
                    pass
                finally:
                    self.connection.settimeout(previous)
        try:
            self.send('Not found',404)
        except OSError:
            # The peer may already have closed; never invoke a state-changing handler.
            pass

'''
HTTP_SOURCE=r'''"""Local synthetic tests only; no live customer data or API calls."""
import importlib.util, http.client, threading, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_repeated_rejected_posts(self):
        original=m.query
        def forbidden(*args):raise AssertionError('Rejected request must not query D1')
        m.query=forbidden
        try:
            with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
                th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
                try:
                    port=server.server_port
                    for i in range(24):
                        headers={'Origin':'https://example.invalid','Content-Type':'application/x-www-form-urlencoded'}
                        if i%3==1:headers['Host']='example.invalid';headers['Origin']=f'http://127.0.0.1:{port}'
                        elif i%3==2:headers.pop('Origin')
                        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                        try:
                            c.request('POST',m.PREFIX+'status','id=1&old=new&new=closed&confirm=yes',headers)
                            r=c.getresponse();self.assertEqual(r.status,404);self.assertEqual(r.read(),b'Not found')
                        finally:c.close()
                finally:server.shutdown();th.join()
        finally:m.query=original
    def test_rejection_never_invokes_query(self):
        # Direct handler method with a fake connection: malformed or excessive
        # length/transfer framing must not read any bytes.
        from email.message import Message
        from types import SimpleNamespace
        class Fake:
            def read(self,n):raise AssertionError('Must not read invalid or excessive body')
        for pairs in [[('Content-Length','99999')],[('Content-Length','5'),('Content-Length','5')],[('Content-Length','3'),('Transfer-Encoding','chunked')],[]]:
            headers=Message()
            for k,v in pairs:headers[k]=v
            observed=[];f=SimpleNamespace(headers=headers,rfile=Fake(),send=lambda body,status:observed.append((body,status)))
            m.Handler.reject_post(f);self.assertTrue(f.close_connection);self.assertEqual(observed,[('Not found',404)])
if __name__=='__main__':unittest.main(verbosity=2)
'''
STOCK_SOURCE=r'''"""End-to-end private stock CSV tests with synthetic isolated SQLite only."""
import importlib.util, http.client, threading, sqlite3, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
s=importlib.util.spec_from_file_location('owner',ROOT/'tools/bakerlooms-owner.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_private_stock_export(self):
        db=sqlite3.connect(':memory:',check_same_thread=False);db.row_factory=sqlite3.Row
        db.executescript((ROOT/'database/schema/006_inventory_movements.sql').read_text(encoding='utf-8-sig'))
        db.execute("INSERT INTO inventory_movements(operation_id,sku,previous_sequence,reason,quantity,before_units,after_units,created_at) VALUES(?, 'BL-CTC-250',0,'count',11,0,11,'2026-12-04 18:30:00')",('1'*32,));db.commit()
        original=m.query
        def query(sql):
            if not sql.lstrip().upper().startswith(('SELECT','WITH')):raise AssertionError('Read-only stock view')
            return [dict(r) for r in db.execute(sql)]
        m.query=query
        try:
            with m.HTTPServer(('127.0.0.1',0),m.Handler) as server:
                th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
                try:
                    port=server.server_port; origin=f'http://127.0.0.1:{port}'
                    def req(method,path,body=None,request_origin=None):
                        h={'Content-Type':'application/x-www-form-urlencoded'}
                        if request_origin:h['Origin']=request_origin
                        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                        try:
                            c.request(method,path,body,h);r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
                        finally:c.close()
                    st,h,b=req('GET',m.PREFIX+'reconciliation');self.assertEqual(st,200);self.assertIn(b'Stock reconciliation',b);self.assertIn(b'consistent',b)
                    self.assertEqual(req('POST',m.PREFIX+'reconciliation/export','confirm=yes','https://example.invalid')[0],404)
                    self.assertEqual(req('POST',m.PREFIX+'reconciliation/export','confirm=no',origin)[0],400)
                    st,h,b=req('POST',m.PREFIX+'reconciliation/export','confirm=yes',origin);self.assertEqual(st,200);self.assertIn('attachment',h['Content-Disposition']);self.assertEqual(h['Cache-Control'],'no-store');self.assertIn(b'05 Dec 2026, 12:00:00 AM IST',b);self.assertIn(b',count,11,0,11',b)
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0],1)
                finally:server.shutdown();th.join()
        finally:m.query=original;db.close()
if __name__=='__main__':unittest.main(verbosity=2)
'''

def load(name,path):
    s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def patch_owner(s):
    if s.count(OLD)!=1 or s.count('    def do_POST(self):')!=1 or '    def reject_post(self):' in s:raise RuntimeError('Expected exact HTTP handler anchors unavailable')
    return s.replace(OLD,NEW,1).replace('    def do_POST(self):',METHOD+'    def do_POST(self):',1)

def main():
    b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py')
    check=b.check;git=b.git
    check(git('rev-parse','HEAD')==BASE,'Expected partial-batch revision');check(b.clean() and git('branch','--show-current')=='main','Clean main branch');h.sync();h.verify_export();e.validate_tree(BASE)
    for p in (SELF,HTTP_TEST,STOCK_TEST,'tools/bakerlooms-stock-reconciliation.py','tools/test-stock-reconciliation.py'):check(not (ROOT/p).exists(),'Expected unused recovery path: '+p)
    check((ROOT/'tools/bakerlooms-launch-readiness.py').is_file(),'Previously successful readiness module retained')
    results={}
    def module(name,gen,test,deps=()):
        if not b.clean() or any(results.get(d,('FAILED',''))[0]!='PASS' for d in deps):results[name]=('SKIPPED','shared state or prerequisite');return
        try:
            print('\n===== '+name+' =====');b.transaction(name,gen(),test,e);results[name]=('PASS','installed and verified')
        except Exception as ex:
            print(type(ex).__name__+': '+str(ex)[:300]);results[name]=('FAILED',type(ex).__name__)
    def verify(name,fn):
        if not b.clean():results[name]=('SKIPPED','unsafe shared state');return
        try:
            print('\n===== '+name+' =====');v=fn();results[name]=('PENDING' if isinstance(v,str) and v.startswith('PENDING') else 'PASS',v or 'verified')
        except Exception as ex:
            print(type(ex).__name__+': '+str(ex)[:300]);results[name]=('FAILED',type(ex).__name__)
    def http_test():
        for p in (HTTP_TEST,'tools/test-owner-console.py','tools/test-inventory-ledger.py'):b.pytest(p)
    module('Bounded rejected POST handling',lambda:{OWNER:patch_owner(b.text(OWNER)),HTTP_TEST:HTTP_SOURCE},http_test)
    def stock_changes():
        c=b.stock_changes();c[STOCK_TEST]=STOCK_SOURCE;return c
    def stock_test():
        b.pytest(STOCK_TEST);b.stock_test()
    module('Stock reconciliation and IST CSV',stock_changes,stock_test,('Bounded rejected POST handling',))
    # Independent checks run even when the recovery module fails. No production writes.
    def verify_backup():
        m=load('backup','tools/bakerlooms-backup-check.py');paths=m.files();check(bool(paths),'Existing private backup available');check(m.verify(paths[0])['integrity']=='ok','Existing backup integrity reverified')
    verify('Private backup integrity',verify_backup)
    verify('Read-only GA4 reporting authorization',b.report_access)
    def dns_review():
        # Fresh observations, private output only. A pending cutover is not a test failure.
        d=load('dns','tools/bakerlooms-dns-preflight.py')
        rows=d.collect(d.from_snapshot(ROOT/'backups/dns-before-cloudflare-2026-12-01.txt'));s=d.summarize(rows)
        p=Path.home()/('bakerlooms-dns-observation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
        p.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'summary':s,'observations':rows},indent=2),encoding='utf-8')
        print(json.dumps(s));print('Private DNS observation: '+str(p))
        return 'PENDING — full zone and mailbox acceptance before DNS cutover'
    verify('DNS cutover readiness',dns_review)
    verify('Full regression and dependency audit',b.all_regressions)
    check(b.clean(),'Safe shared state before journal')
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    status='\n'.join('- '+name+': '+value[0] for name,value in results.items())
    journal=f'''## {stamp} — Consolidated partial-batch recovery

At revision 49a3d69, 10 checks/modules passed; stock reconciliation rolled back after WinError 10053 in an existing cross-origin local HTTP test. Its two new tests passed, and the same existing HTTP test later passed twice. Exact OS-level cause not established. An unread rejected request body is a plausible TCP reset mechanism. Recovery attempts bounded draining of valid small bodies before responding, without parsing or acting on rejected requests; unknown/oversized framing is not read. No retries of production mutations. Recover stock CSV and verify in isolated SQLite plus read-only live chain check; no stock writes. Other successful modules preserved. Actual outcomes:\n{status}\n\nNo public deployment, DNS, email, credentials, payment, analytics or expanded security activation. External launch inputs remain pending; see docs/CONSOLIDATED_OPERATIONS.md. Detailed report retained privately. Owner requests consolidated batches and failure-only uploads.'''
    incident=f'''## {stamp} — Windows local HTTP rejection interruption

WinError 10053 while reading a 404 to a rejected POST; later unchanged tests passed. Do not classify as an inventory computation defect or proven antivirus/firewall issue. Test repeated synthetic rejection with no database access, preserve exact Origin/Host/token checks, bound reads by length and timeout, keep stock changes read-only. No retry of live mutations. Recovery outcomes:\n{status}'''
    play='''## Rejected local HTTP request handling

A server that closes while unread request body bytes remain may cause a TCP reset instead of a readable error on some stacks. Keep authorization checks first; only discard small, valid-length rejected bodies with a short timeout and never parse or execute them. Reject ambiguous framing and do not drain oversized bodies. Do not weaken CSRF controls or suppress test assertions. Distinguish a transport interruption from a failed business invariant, exercise repeated synthetic requests, and never retry an uncertain production mutation without verifying its result. Preserve independent successful modules and journal exact outcomes.'''
    b.transaction('Partial-batch recovery journal',{SELF:Path(__file__).resolve().read_text(encoding='utf-8'),DOCS[0]:b.text(DOCS[0]).rstrip()+'\n\n'+journal,DOCS[1]:b.text(DOCS[1]).rstrip()+'\n\n'+incident,DOCS[2]:b.text(DOCS[2]).rstrip()+'\n\n'+play},lambda:compile(b.text(SELF),SELF,'exec'),e)
    git('push','origin','main',show=True);h.sync();check(b.clean(),'Final tree clean');b.cmd([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export()
    return results,git('rev-parse','--short','HEAD')

if __name__=='__main__':
    REPORT.write_text('Bakerlooms consolidated closeout '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[k for k,v in results.items() if v[0] in ('FAILED','SKIPPED')];pending=[k for k,v in results.items() if v[0]=='PENDING'];passed=sum(v[0]=='PASS' for v in results.values())
        if failed:
            print(f'PARTIAL — {passed} passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.');print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT));sys.exit(1)
        print(f'SUCCESS — {passed} modules/checks passed; GitHub/handoff synced. Revision {rev}.')
        print('Pending owner setup: '+('; '.join(pending) if pending else 'see Launch readiness')+'. No DNS or tracking changes.')
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('SHARED STOP: '+type(ex).__name__+': '+str(ex)[:300]+'\n')
        print('FAILED — shared safety/synchronization stopped. Do not rerun. Report: '+str(REPORT));sys.exit(1)
