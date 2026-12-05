"""Private, authenticated Wrangler administration. Never upload output containing customer details."""
from pathlib import Path
import argparse, json, subprocess, sys, re, datetime
ROOT=Path(__file__).resolve().parent.parent

def wrangler(args,timeout=180):
    pkg=ROOT/'node_modules/wrangler/package.json'
    info=json.loads(pkg.read_text(encoding='utf-8')); entry=pkg.parent/(info['bin']['wrangler'] if isinstance(info['bin'],dict) else info['bin'])
    p=subprocess.run(['node',str(entry),*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    if p.returncode: raise RuntimeError('Wrangler operation failed. Check your Cloudflare authentication and database binding locally.')
    return p.stdout

def query(sql):
    rows=json.loads(wrangler(['d1','execute','DB','--remote','--command',sql,'--json']))
    if not rows or not rows[0].get('success'): raise RuntimeError('D1 did not confirm success.')
    return rows[0].get('results',[])

def literal(value): return "'"+value.replace("'","''")+"'"

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('summary'); sub.add_parser('orders'); sub.add_parser('contacts'); sub.add_parser('backup'); sub.add_parser('pending')
    q=sub.add_parser('find'); q.add_argument('term')
    q=sub.add_parser('advance-test'); q.add_argument('order'); q.add_argument('status',choices=['packed','shipped','delivered'])
    q=sub.add_parser('mark-contact'); q.add_argument('id',type=int); q.add_argument('status',choices=['new','read','replied','closed'])
    a=p.parse_args()
    if a.cmd=='summary': rows=query("SELECT (SELECT COUNT(*) FROM orders WHERE payment_provider='razorpay-test') AS sandbox_orders,(SELECT COUNT(*) FROM orders WHERE payment_provider IS NOT 'razorpay-test') AS other_orders,(SELECT COUNT(*) FROM contact_messages) AS contacts,(SELECT COUNT(*) FROM contact_messages WHERE emailed=0) AS unsent_contacts,(SELECT COUNT(*) FROM checkout_sessions WHERE state='ready') AS pending_sandbox_checkouts")
    elif a.cmd=='orders': rows=query("SELECT order_number,status,payment_provider,grand_total_paise,created_at FROM orders ORDER BY created_at DESC LIMIT 100")
    elif a.cmd=='contacts': rows=query('SELECT id,name,email,phone,subject,message,status,emailed,created_at FROM contact_messages ORDER BY id DESC LIMIT 100')
    elif a.cmd=='pending': rows=query("SELECT id,subject,created_at,emailed,status FROM contact_messages WHERE emailed=0 ORDER BY id DESC LIMIT 100")
    elif a.cmd=='find':
        if not 1<=len(a.term)<=120 or any(ord(c)<32 for c in a.term): raise ValueError('Invalid search term')
        term=literal(a.term.lower()); rows=query(f"SELECT v.*,o.payment_provider FROM order_lookup v JOIN orders o ON o.order_number=v.order_number WHERE instr(lower(v.order_number),{term})>0 OR instr(lower(v.customer_name),{term})>0 OR instr(lower(v.customer_email),{term})>0 OR instr(v.customer_phone,{term})>0 OR instr(v.ship_pincode,{term})>0 LIMIT 100")
    elif a.cmd=='advance-test':
        if not re.fullmatch(r'BL-[2-9A-HJ-NP-Z]{10}',a.order): raise ValueError('Invalid order number')
        old={'packed':'paid','shipped':'packed','delivered':'shipped'}[a.status]
        if input(f'Advance sandbox order {a.order} from {old} to {a.status}? Type YES: ')!='YES': return
        rows=query(f"UPDATE orders SET status={literal(a.status)},updated_at=datetime('now') WHERE order_number={literal(a.order)} AND payment_provider='razorpay-test' AND status={literal(old)} RETURNING order_number,status")
        if not rows: raise RuntimeError('No matching sandbox order in the required state.')
    elif a.cmd=='mark-contact':
        if a.id<1: raise ValueError('Invalid contact ID')
        if input(f'Mark contact {a.id} as {a.status}? Type YES: ')!='YES': return
        rows=query(f"UPDATE contact_messages SET status={literal(a.status)} WHERE id={a.id} RETURNING id,status")
        if not rows: raise RuntimeError('Contact not found.')
    else:
        folder=Path.home()/'Bakerlooms-private-backups'; folder.mkdir(exist_ok=True)
        out=folder/('bakerlooms-db-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sql')
        wrangler(['d1','export','DB','--remote','--output',str(out)],timeout=300)
        if not out.is_file() or not out.stat().st_size: raise RuntimeError('Backup file missing.')
        print('Private database backup:',out); print('Contains customer information. Keep it private, encrypted and outside Git.'); return
    print(json.dumps(rows,ensure_ascii=False,indent=2))
    if a.cmd in ('contacts','find'): print('PRIVATE CUSTOMER DATA: do not upload or share this output.')
if __name__=='__main__':
    try: main()
    except Exception as e: print('Administration stopped:',str(e),file=sys.stderr);sys.exit(1)
