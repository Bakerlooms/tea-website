"""Local read-only discovery status. No remote credentials, personal data, or crawler IPs."""
from pathlib import Path
import json, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).resolve().parent.parent
STATE=Path.home()/'Bakerlooms-Discovery'/'indexnow-state.json'
S='{http://www.sitemaps.org/schemas/sitemap/0.9}'
def checks(root=ROOT,state=STATE):
    out=[]
    def add(item,status,detail):out.append({'check':item,'status':status,'detail':detail})
    for group in ('pages','products','articles','images'):
        file=root/'dist/client'/f'sitemap-{group}.xml'
        try:add('Built '+group+' sitemap','LOCAL',str(len(ET.parse(file).findall(S+'url')))+' URL entries; not indexed count')
        except (OSError,ET.ParseError):add('Built '+group+' sitemap','UNKNOWN','Build or validate locally')
    try:
        d=json.loads(state.read_text(encoding='utf-8'));status=d.get('status','Unknown');accepted=d.get('lastAcceptedUTC');stamp=datetime.fromisoformat(accepted).astimezone(timezone(timedelta(hours=5,minutes=30))).strftime('%Y-%m-%d %H:%M:%S IST') if accepted else 'not recorded';add('IndexNow','LOCAL',status+'; pending '+str(d.get('pending','unknown'))+'; last accepted '+stamp+'; notification is not indexing')
    except (OSError,ValueError,TypeError):add('IndexNow','UNKNOWN','No local notification state')
    try:
        d=json.loads((root/'src/content/settings/index.json').read_text(encoding='utf-8'));products=[json.loads(x.read_text(encoding='utf-8')) for x in (root/'src/content/products').rglob('*.json')];products=[p for p in products if p.get('sku') and p.get('sku')!='BL-CTC-5KG' and not p.get('hidden') and not p.get('noindex')];ready=sum(1 for p in products if type(p.get('price')) in (int,float) and p['price']>0 and p.get('image'));add('Retail data readiness','GATED',str(ready)+' of '+str(len(products))+' have price and image; checkout enabled: '+str(d.get('paymentsEnabled') is True)+'; live stock and merchant acceptance still required')
    except (OSError,ValueError,TypeError):add('Retail data readiness','UNKNOWN','Configuration review required')
    for item,detail in [('Google Search Console','Owner verification and actual reports required'),('Bing Webmaster Tools','Owner verification and actual reports required'),('Google Merchant Center','Indian shipping, return policy, checkout and merchant approval required'),('ChatGPT merchant discovery','Account eligibility and feed country support must be verified'),('Verified crawler traffic','Cloudflare verified bot evidence required; no UA-based trust'),('AI citation and referral performance','No verified provider reports imported yet')]:add(item,'PENDING',detail)
    return out
if __name__=='__main__':print(json.dumps(checks(),indent=2))
