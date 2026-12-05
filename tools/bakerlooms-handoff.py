"""Export a committed Bakerlooms release and its handoff journal. No live data or credentials exported intentionally."""
from pathlib import Path, PurePosixPath
import base64, hashlib, json, re, subprocess, sys, zipfile, os, tempfile

def git(*args):
    return subprocess.check_output(['git',*args])

# Explicit, content-pinned schema-only exception; never grant a directory-wide SQL exception.
REVIEWED_SQL = {'database/security/005_security_events.proposed.sql': 'ed2d55fa066a9241257620fd764590411c0b2a4c9a4b5be00ca2da1501251a1a'}

def reviewed_content(name, data):
    expected = REVIEWED_SQL.get(name)
    if expected is None: return True
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest() == expected

def safe_path(name):
    p=PurePosixPath(name); low=name.lower(); b=p.name.lower()
    if any(x.lower() in {'.git','.backups','.wrangler','node_modules','dist','__pycache__'} for x in p.parts): return False
    if (b.startswith('.env') or b.startswith('.dev.vars')) and not b.endswith('.example'): return False
    if b.endswith(('.pem','.key','.pfx','.p12','.sqlite','.sqlite3','.db','.dump')): return False
    if 'private-backups' in low or 'credentials.json' in low or 'service-account' in low: return False
    if b.endswith('.sql') and not low.startswith('database/schema/') and name not in REVIEWED_SQL: return False
    return True

def validate_tree(revision):
    paths=git('ls-tree','-r','--name-only','-z',revision).decode('utf-8').strip('\0').split('\0')
    if not paths or any(not p or not safe_path(p) for p in paths):
        raise RuntimeError('Tracked path requires private-file review; no archive exported.')
    for name in paths:
        if name in REVIEWED_SQL and not reviewed_content(name,git('show',revision+':'+name)):
            raise RuntimeError('Reviewed SQL content changed; explicit re-review required before export.')
    return paths

def main():
    if git('status','--porcelain','--untracked-files=all').strip(): raise RuntimeError('Commit reviewed source before exporting.')
    revision=git('rev-parse','HEAD').decode().strip()
    paths=validate_tree(revision)
    journal=git('show',revision+':AI_WEBSITE_CONTEXT.md').decode('utf-8-sig')
    out=Path.home()/'Bakerlooms-AI-Handoff'/revision[:12];out.mkdir(parents=True,exist_ok=True)
    archive=git('archive','--format=zip',revision)
    digest=hashlib.sha256(archive).hexdigest()
    zip_path=out/'bakerlooms-source.zip';zip_path.write_bytes(archive)
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None: raise RuntimeError('Archive integrity check failed.')
        if any(not safe_path(n.rstrip('/')) for n in z.namelist() if not n.endswith('/')): raise RuntimeError('Unexpected private archive path.')
        for name in z.namelist():
            if name in REVIEWED_SQL and not reviewed_content(name,z.read(name)):
                raise RuntimeError('Reviewed SQL archive content mismatch.')
    (out/'AI_WEBSITE_CONTEXT.md').write_text(journal,encoding='utf-8')
    manifest={'commit':revision,'sha256':digest,'archive':'bakerlooms-source.zip','tracked_paths':paths}
    (out/'source-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # Export maintained engineering knowledge from the same committed revision.
    docs = {}
    for name in ('START_HERE.md','WEBSITE_ENGINEERING_PLAYBOOK.md','INCIDENT_REGISTER.md'):
        docs[name] = git('show',revision+':docs/'+name).decode('utf-8-sig')
        (out/name).write_text(docs[name],encoding='utf-8')
    manifest['knowledge_files'] = {name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in docs}
    (out/'source-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # A single-file option, outside Git to avoid recursively embedding snapshots.
    encoded=base64.b64encode(archive).decode('ascii')
    portable=journal+'\n\n## Reusable engineering knowledge\n\n'+'\n\n'.join(docs.values())+'\n\n## Portable source archive (generated export, not the Git journal)\n\nCommit: '+revision+'\nSHA-256: '+digest+'\n\nThe following base64 encodes the complete Git archive at this revision. Decode it to a ZIP, verify its SHA-256, inspect paths and extract to an empty project directory. It contains tracked source and assets, not Git history, external account credentials, databases or untracked future media. Use the separate ZIP when possible; large embedded blocks may exceed an AI upload or context limit. Review tracked contents for accidentally committed secrets or private material before sharing; path checks are not a secret scanner.\n\n<!-- BAKERLOOMS_SOURCE_ZIP_BASE64_BEGIN -->\n'+ '\n'.join(encoded[i:i+120] for i in range(0,len(encoded),120))+'\n<!-- BAKERLOOMS_SOURCE_ZIP_BASE64_END -->\n'
    (out/'AI_WEBSITE_CONTEXT_PORTABLE.md').write_text(portable,encoding='utf-8')
    # Publish latest pointer only after archive, journal, portable and knowledge files are written and verified.
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest()==digest
    base=out.parent
    def atomic_write(path, data):
        fd,temp=tempfile.mkstemp(prefix='handoff-',dir=path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f: f.write(data)
            os.replace(temp,path)
        finally:
            if os.path.exists(temp): os.unlink(temp)
    atomic_write(base/'START_HERE.md',docs['START_HERE.md'])
    atomic_write(base/'LATEST.json',json.dumps({'commit':revision,'snapshot':out.name,'source_zip_sha256':digest,'read_first':out.name+'/START_HERE.md'},indent=2)+'\n')
    print('Latest pointer: '+str(base/'LATEST.json'))
    print('Handoff folder: '+str(out));print('Source commit: '+revision);print('Source ZIP SHA-256: '+digest);print('Review before sharing; no private D1 export included.')

if __name__=='__main__':
    try: main()
    except Exception as e: print('Handoff export stopped: '+str(e),file=sys.stderr);sys.exit(1)
