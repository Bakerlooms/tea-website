"""Export a committed Bakerlooms release and its handoff journal. No live data or credentials exported intentionally."""
from pathlib import Path, PurePosixPath
import base64, hashlib, json, re, subprocess, sys, zipfile

def git(*args):
    return subprocess.check_output(['git',*args])

def safe_path(name):
    p=PurePosixPath(name); low=name.lower(); b=p.name.lower()
    if any(x.lower() in {'.git','.backups','.wrangler','node_modules','dist','__pycache__'} for x in p.parts): return False
    if (b.startswith('.env') or b.startswith('.dev.vars')) and not b.endswith('.example'): return False
    if b.endswith(('.pem','.key','.pfx','.p12','.sqlite','.sqlite3','.db','.dump')): return False
    if 'private-backups' in low or 'credentials.json' in low or 'service-account' in low: return False
    if b.endswith('.sql') and not low.startswith('database/schema/'): return False
    return True

def main():
    if git('status','--porcelain','--untracked-files=all').strip(): raise RuntimeError('Commit reviewed source before exporting.')
    revision=git('rev-parse','HEAD').decode().strip()
    paths=git('ls-tree','-r','--name-only','-z',revision).decode('utf-8').strip('\0').split('\0')
    if not paths or any(not safe_path(p) for p in paths): raise RuntimeError('Tracked path requires private-file review; no archive exported.')
    journal=git('show',revision+':AI_WEBSITE_CONTEXT.md').decode('utf-8-sig')
    out=Path.home()/'Bakerlooms-AI-Handoff'/revision[:12];out.mkdir(parents=True,exist_ok=True)
    archive=git('archive','--format=zip',revision)
    digest=hashlib.sha256(archive).hexdigest()
    zip_path=out/'bakerlooms-source.zip';zip_path.write_bytes(archive)
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None: raise RuntimeError('Archive integrity check failed.')
        if any(not safe_path(n.rstrip('/')) for n in z.namelist() if not n.endswith('/')): raise RuntimeError('Unexpected private archive path.')
    (out/'AI_WEBSITE_CONTEXT.md').write_text(journal,encoding='utf-8')
    manifest={'commit':revision,'sha256':digest,'archive':'bakerlooms-source.zip','tracked_paths':paths}
    (out/'source-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # A single-file option, outside Git to avoid recursively embedding snapshots.
    encoded=base64.b64encode(archive).decode('ascii')
    portable=journal+'\n\n## Portable source archive (generated export, not the Git journal)\n\nCommit: '+revision+'\nSHA-256: '+digest+'\n\nThe following base64 encodes the complete Git archive at this revision. Decode it to a ZIP, verify its SHA-256, inspect paths and extract to an empty project directory. It contains tracked source and assets, not Git history, external account credentials, databases or untracked future media. Use the separate ZIP when possible; large embedded blocks may exceed an AI upload or context limit. Review tracked contents for accidentally committed secrets or private material before sharing; path checks are not a secret scanner.\n\n<!-- BAKERLOOMS_SOURCE_ZIP_BASE64_BEGIN -->\n'+ '\n'.join(encoded[i:i+120] for i in range(0,len(encoded),120))+'\n<!-- BAKERLOOMS_SOURCE_ZIP_BASE64_END -->\n'
    (out/'AI_WEBSITE_CONTEXT_PORTABLE.md').write_text(portable,encoding='utf-8')
    print('Handoff folder: '+str(out));print('Source commit: '+revision);print('Source ZIP SHA-256: '+digest);print('Review before sharing; no private D1 export included.')

if __name__=='__main__':
    try: main()
    except Exception as e: print('Handoff export stopped: '+str(e),file=sys.stderr);sys.exit(1)
