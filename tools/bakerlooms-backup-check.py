"""Create/verify private D1 backups, never restore to production. No private data printed."""
from pathlib import Path
import argparse, hashlib, json, re, sqlite3, subprocess, sys
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent.parent
FOLDER=Path.home()/'Bakerlooms-private-backups'
REQUIRED={'contact_messages','orders','checkout_sessions','inventory_movements'}
PATTERN=re.compile(r'bakerlooms-db-\d{8}-\d{6}-\d{6}\.sql')

def files(folder=FOLDER):
    folder=folder.resolve()
    if not folder.is_dir():return []
    return sorted((p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and PATTERN.fullmatch(p.name)),reverse=True)

def verify(path,folder=FOLDER):
    p=Path(path); base=Path(folder).resolve()
    if p.is_symlink() or p.resolve().parent!=base or not PATTERN.fullmatch(p.name) or not p.is_file() or not 0<p.stat().st_size<=100*1024*1024:raise ValueError('Backup path or size not permitted')
    raw=p.read_bytes()
    try:
        with sqlite3.connect(':memory:') as db:
            db.enable_load_extension(False)
            def authorize(action,arg1,arg2,dbname,source):
                if action in (sqlite3.SQLITE_ATTACH,sqlite3.SQLITE_DETACH):return sqlite3.SQLITE_DENY
                if action==sqlite3.SQLITE_FUNCTION and str(arg2).lower() in ('load_extension','writefile','readfile'):return sqlite3.SQLITE_DENY
                if action==sqlite3.SQLITE_PRAGMA and str(arg1).lower() not in ('foreign_keys','defer_foreign_keys','integrity_check','user_version','application_id','table_info'):return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            db.set_authorizer(authorize)
            db.executescript(raw.decode('utf-8-sig'))
            if db.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise ValueError()
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not REQUIRED<=tables:raise ValueError()
    except Exception:raise RuntimeError('Isolated restore or required-table check failed') from None
    return {'file':p.name,'size_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'verified_at_utc':datetime.now(timezone.utc).isoformat(),'integrity':'ok','required_tables':len(REQUIRED)}

def create():
    proc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/bakerlooms-admin.py'),'backup'],cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=420)
    if proc.returncode:raise RuntimeError('Private D1 export failed; check authenticated Wrangler')
    found=re.findall(r'^Private database backup: (.+)$',proc.stdout,re.M)
    if len(found)!=1:raise RuntimeError('Export path not confirmed')
    return verify(Path(found[0].strip()))

def main():
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['create','verify-latest']); a=p.parse_args()
    if a.action=='create':r=create()
    else:
        existing=files()
        if not existing:raise RuntimeError('No private backups found')
        r=verify(existing[0])
    print('SUCCESS — private backup '+r['file']+' restored in isolated SQLite; SHA-256 '+r['sha256'])
if __name__=='__main__':
    try:main()
    except Exception as e:print('FAILED — '+type(e).__name__+': backup operation incomplete. No production restore attempted.');sys.exit(1)
