"""Remove only documented, disposable Cloudflare local-preview credential artifacts.
Run AFTER local preview stops, BEFORE the unchanged post-build gate. Never print values.
"""
from pathlib import Path
import os, stat, subprocess, sys
ROOT=Path(__file__).resolve().parent.parent
TARGETS=('dist/server/.dev.vars','dist/server/.prerender/.dev.vars')
def regular_path(root,rel):
    p=root
    for part in Path(rel).parts:
        p=p/part
        try:s=p.lstat()
        except FileNotFoundError:return None
        if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&0x400:
            raise RuntimeError('Linked or reparse path refused: '+rel)
        if p!=root/rel and not stat.S_ISDIR(s.st_mode):raise RuntimeError('Unexpected parent: '+rel)
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise RuntimeError('Nonregular or multiply linked file refused: '+rel)
    return p

def disposable(root,rel):
    a=subprocess.run(['git','ls-files','--',rel],cwd=root,capture_output=True)
    b=subprocess.run(['git','check-ignore','-q','--',rel],cwd=root,capture_output=True)
    return a.returncode==0 and not a.stdout and b.returncode==0

def clean(root=ROOT):
    root=root.resolve();targets=[]
    for rel in TARGETS:
        p=regular_path(root,rel)
        if p is not None:
            if not disposable(root,rel):raise RuntimeError('Generated path not confirmed ignored and untracked: '+rel)
            targets.append((rel,p))
    if targets and regular_path(root,'.dev.vars') is None:raise RuntimeError('Original local credential source not found; inspect locally')
    for rel,p in targets:
        if regular_path(root,rel)!=p or not disposable(root,rel):raise RuntimeError('Generated path changed before removal: '+rel)
        p.unlink();print('Removed generated local-preview artifact: '+rel)
    for rel in TARGETS:
        if regular_path(root,rel) is not None:raise RuntimeError('Generated artifact remains: '+rel)
    print('Preview cleanup complete; original credential source untouched. Full post-build scan still required.')
    return len(targets)
if __name__=='__main__':
    try:clean()
    except Exception as e:print('PREVIEW CLEANUP STOP: '+str(e)[:200],file=sys.stderr);sys.exit(1)
