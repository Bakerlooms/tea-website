"""Portable age-encrypted D1 backups. No live database restore. No private key retained by scheduler."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parent.parent
PRIVATE=Path.home()/'Bakerlooms-private-backups'
DEST=PRIVATE/'encrypted'
CONFIG=PRIVATE/'encrypted-backup-settings.json'
STATUS=PRIVATE/'encrypted-backup-status.json'
TASK='Bakerlooms encrypted D1 backup'
NAME=re.compile(r'bakerlooms-db-\d{8}-\d{6}-\d{6}\.sql\.age')

def need(v,msg):
    if not v:raise RuntimeError(msg)

def external(path):
    p=Path(path).resolve();need(p!=ROOT and ROOT not in p.parents,'Private path must be outside repository');return p

def execute(args,timeout=420):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,timeout=timeout)
    need(p.returncode==0,'External command failed: '+Path(str(args[0])).name)
    return p.stdout

def helper():
    s=importlib.util.spec_from_file_location('verified_backup',ROOT/'tools/bakerlooms-backup-check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def valid_recipient(s):
    # Native age recipients only, including current hybrid keys; no plugin execution.
    return isinstance(s,str) and bool(re.fullmatch(r'(?:age1[023456789acdefghjklmnpqrstuvwxyz]{58}|age1pq1[023456789acdefghjklmnpqrstuvwxyz]{1900,2200})',s))

def atomic_json(p,data):
    external(p);need(not p.is_symlink(),'Unexpected symbolic link');p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.settings-',dir=p.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:Path(tmp).unlink(missing_ok=True)

def age_tools():
    age=shutil.which('age');keygen=shutil.which('age-keygen');need(age and keygen,'Install official age package and reopen PowerShell');return str(Path(age).resolve()),str(Path(keygen).resolve())

def derive(key,keygen):
    key=external(key);need(key.is_file(),'Recovery key file unavailable')
    recipient=execute([keygen,'-y',key],30).decode('ascii').strip();need(valid_recipient(recipient),'Only native age recipient supported');return recipient

def new_name():return 'bakerlooms-db-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'.sql'

def wrangler():
    p=ROOT/'node_modules/wrangler/package.json';b=json.loads(p.read_text(encoding='utf-8'))['bin'];return p.parent/(b['wrangler'] if isinstance(b,dict) else b)

def decrypt_verify(age,key,cipher,tmp):
    plain=tmp/cipher.name.removesuffix('.age');need(not plain.exists(),'Unexpected recovery output')
    execute([age,'-d','-i',external(key),'-o',plain,cipher]);return helper().verify(plain,folder=tmp)

def latest():
    candidates=sorted(p for p in external(DEST).glob('*.age') if p.is_file() and not p.is_symlink() and NAME.fullmatch(p.name));need(candidates,'No encrypted backups found');return candidates[-1]

def create(age,recipient,key=None):
    need(valid_recipient(recipient),'Invalid native recipient');need(Path(age).is_absolute() and Path(age).is_file(),'age executable unavailable')
    external(DEST).mkdir(parents=True,exist_ok=True);external(PRIVATE).mkdir(parents=True,exist_ok=True)
    # Private transient directory, never in Git; normal completion removes plaintext.
    # Abrupt termination can leave it behind: disk encryption is separately required.
    with tempfile.TemporaryDirectory(prefix='transient-d1-',dir=PRIVATE) as t:
        tmp=Path(t);plain=tmp/new_name();cipher=tmp/(plain.name+'.age')
        execute(['node',wrangler(),'d1','export','DB','--remote','--output',plain]);r=helper().verify(plain,folder=tmp)
        execute([age,'-r',recipient,'-o',cipher,plain]);need(cipher.is_file() and cipher.stat().st_size>0,'Encrypted file missing')
        if key is not None:
            recover=tmp/'recovery';recover.mkdir();restored=decrypt_verify(age,key,cipher,recover);need(restored['sha256']==r['sha256'],'Decrypted backup checksum mismatch')
        final=DEST/cipher.name;need(not final.exists(),'Unexpected output collision');os.replace(cipher,final)
        atomic_json(STATUS,{'state':'success','utc':datetime.now(timezone.utc).isoformat(),'file':final.name,'cipher_sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'isolated_sql_restore':True,'actual_decryption_test':key is not None})
        return final

def settings():
    need(CONFIG.is_file() and not CONFIG.is_symlink(),'Setup with offline recovery key first');d=json.loads(CONFIG.read_text(encoding='utf-8'));need(set(d)=={'age','recipient'} and valid_recipient(d['recipient']),'Invalid backup settings');return d

def schedule():
    need(os.name=='nt','Windows Task Scheduler required');settings();need(latest().is_file(),'Initial backup required')
    # Never replace an existing task. Interactive logon; no Windows password stored.
    q=subprocess.run(['schtasks.exe','/Query','/TN',TASK],capture_output=True)
    need(q.returncode!=0,'Task already exists; review rather than replace')
    action=subprocess.list2cmdline([sys.executable,'-X','utf8',str(Path(__file__).resolve()),'run']);need(len(action)<=261,'Task action too long')
    execute(['schtasks.exe','/Create','/TN',TASK,'/SC','DAILY','/ST','11:00','/TR',action,'/IT','/RL','LIMITED'],60)
    execute(['schtasks.exe','/Query','/TN',TASK],30)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['setup','run','verify-latest','schedule','status']);p.add_argument('--identity');a=p.parse_args()
    if a.action=='setup':
        need(a.identity,'Provide offline identity path');need(not CONFIG.exists(),'Existing recovery configuration; do not silently rotate key');age,keygen=age_tools();recipient=derive(a.identity,keygen);create(age,recipient,a.identity);atomic_json(CONFIG,{'age':age,'recipient':recipient});print('SUCCESS — encrypted live backup decrypted and restored in isolated SQLite; recovery key not retained by scheduler.')
    elif a.action=='run':
        d=settings();create(**d);print('SUCCESS — encrypted backup created; source restored in isolated SQLite before encryption.')
    elif a.action=='verify-latest':
        need(a.identity,'Provide offline identity path');d=settings()
        with tempfile.TemporaryDirectory(prefix='transient-recovery-',dir=PRIVATE) as t:decrypt_verify(d['age'],a.identity,latest(),Path(t))
        print('SUCCESS — latest encrypted backup decrypted and restored in isolated SQLite.')
    elif a.action=='schedule':schedule();print('SUCCESS — daily 11:00 local-time task registered for logged-in user; actual scheduled execution not yet confirmed.')
    else:
        need(STATUS.is_file(),'No backup status available');d=json.loads(STATUS.read_text(encoding='utf-8'));print('Last backup status:',d.get('state'),d.get('utc'));need(d.get('state')=='success','Latest backup attempt failed');age_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(d['utc'])).total_seconds();need(0<=age_seconds<=36*3600,'Backup status is stale or future-dated')

if __name__=='__main__':
    try:main()
    except Exception as ex:
        # No command arguments, keys, SQL, or provider responses in status/log.
        if len(sys.argv)>1 and sys.argv[1] in ('run','setup'):
            try:atomic_json(STATUS,{'state':'failed','utc':datetime.now(timezone.utc).isoformat(),'error_type':type(ex).__name__})
            except Exception:pass
        print('FAILED — '+(str(ex) if type(ex) is RuntimeError else type(ex).__name__)+'. No production restore attempted.');sys.exit(1)
