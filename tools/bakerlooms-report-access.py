"""Verify/configure least-privilege GA4 Data API profile outside source control."""
from pathlib import Path
import argparse, importlib.util, json, os, re, sys, tempfile
ROOT=Path(__file__).resolve().parent.parent

def reporter():
    spec=importlib.util.spec_from_file_location('reporter',ROOT/'tools/bakerlooms-analytics-reporting.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def validate(property_id,credential,m):
    if not re.fullmatch(r'[1-9]\d{3,15}',str(property_id)):raise ValueError('Invalid numeric property ID')
    p=m.outside_repo(credential)
    if not p.is_file():raise ValueError('Credential file missing')
    c=m.open_client(p)
    try:
        data,error=m.fetch_report(c,str(property_id),m.payload(7,(),('sessions',),None))
        if error or not isinstance(data,dict):raise RuntimeError('Read-only provider access not confirmed')
    finally:c.close()
    return p

def configure(property_id,credential,m):
    p=validate(property_id,credential,m)
    target=m.outside_repo(m.PROFILE);target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():raise ValueError('Existing profile not overwritten; review it privately')
    # Exclusive create; contains a credential path, never the private key itself.
    with target.open('x',encoding='utf-8') as f:json.dump({'property_id':str(property_id),'credential_path':str(p)},f,indent=2)

def main():
    a=argparse.ArgumentParser();a.add_argument('--property-id');a.add_argument('--credential');args=a.parse_args();m=reporter()
    if args.property_id or args.credential:
        if not (args.property_id and args.credential):raise ValueError('Both property ID and credential file required')
        configure(args.property_id,args.credential,m)
    else:
        existing=m.load_profile()
        if not existing:print('PENDING — GA4 read-only profile not configured.');return
        validate(*existing,m)
    print('SUCCESS — GA4 read-only provider access confirmed. No report data printed.')
if __name__=='__main__':
    try:main()
    except Exception as e:print('FAILED — GA4 access not confirmed ('+type(e).__name__+'). Check private setup.');sys.exit(1)
