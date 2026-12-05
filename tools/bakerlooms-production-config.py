"""Guard actual generated Worker routing and optional restricted mail binding before deployment."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parent.parent
APEX='bakerlooms.com'
MAIL={'name':'BAKERLOOMS_MAIL','destination_address':'quality@bakerlooms.com'}
def require(ok, label):
    if not ok:raise ValueError(label)
def validate(root, generated):
    require(root.get('name')==generated.get('name')=='tea-website','Worker name changed')
    require(root.get('routes')==[{'pattern':APEX,'custom_domain':True}],'Unexpected root routes')
    routes=generated.get('routes')
    require(isinstance(routes,list) and len(routes)==1 and routes[0].get('pattern')==APEX and routes[0].get('custom_domain') is True,'Generated apex route missing or unexpected routes')
    for key in ('workers_dev','preview_urls'):
        require(type(root.get(key)) is bool and generated.get(key) is root[key],'Generated '+key+' differs from reviewed root')
    require(not root.get('main') and not root.get('assets'),'Root config must leave entry and assets to adapter')
    require(generated.get('main') in ('entry.mjs','./entry.mjs'),'Generated Worker entry unexpected')
    require(isinstance(generated.get('assets'),dict) and generated['assets'].get('directory') in ('../client','../client/','..\\\\client'),'Generated client asset directory unexpected')
    db=root.get('d1_databases',[]); built=generated.get('d1_databases',[])
    require(any(x.get('binding')=='DB' and x.get('database_id') and any(y.get('binding')=='DB' and y.get('database_id')==x['database_id'] for y in built) for x in db),'Production DB binding changed or missing')
    rv=root.get('vars',{});gv=generated.get('vars',{})
    if rv.get('EMAIL_PROVIDER')=='cloudflare':
        require(rv.get('CONTACT_FROM')=='notifications@send.bakerlooms.com','Unexpected sender')
        require(gv.get('EMAIL_PROVIDER')=='cloudflare' and gv.get('CONTACT_FROM')==rv['CONTACT_FROM'],'Generated mail settings missing')
        require(root.get('send_email')==[MAIL] and generated.get('send_email')==[MAIL],'Restricted mail binding missing or changed')
    else:
        require(not root.get('send_email') and not generated.get('send_email'),'Unexpected mail binding')
        require(gv.get('EMAIL_PROVIDER') in (None,'none',''),'Unexpected generated mail provider')
    return True
if __name__=='__main__':
    try:
        validate(json.loads((ROOT/'wrangler.jsonc').read_text(encoding='utf-8-sig')),json.loads((ROOT/'dist/server/wrangler.json').read_text(encoding='utf-8-sig')))
        print('Production config verified: exact apex route, alternate URL settings, DB and restricted mail configuration.')
    except Exception as e:print('PRODUCTION CONFIG STOP: '+str(e)[:200],file=sys.stderr);sys.exit(1)
