"""Local configuration-only launch readiness. A filled field is not legal or production approval."""
from pathlib import Path
import json, math, re
ROOT=Path(__file__).resolve().parent.parent

def config(root,path):return json.loads((root/'src/content'/path).read_text(encoding='utf-8-sig'))
def text(v):return isinstance(v,str) and bool(v.strip())
def money(v):return type(v) in (int,float) and math.isfinite(v) and 0<v<=10000000 and abs(v*100-round(v*100))<.00001

def checks(root=ROOT):
    product=config(root,'products/bakerlooms-ctc-250g.json');store=config(root,'settings/index.json');ship=config(root,'shipping/index.json');analytics=config(root,'analytics/config.json');security=config(root,'security/intelligence.json')
    out=[]
    def add(name,ok,action):out.append({'check':name,'status':'Configured — verify' if ok else 'Pending','next_action':action})
    add('Retail SKU and quantity limits',product.get('sku')=='BL-CTC-250' and product.get('weightGrams')==250 and product.get('minQty')==1 and product.get('maxQty')==10,'Keystatic catalogue: maintain 250 g only; max 10 packets')
    add('Selling price and MRP',money(product.get('price')) and money(product.get('mrp')) and product['price']<=product['mrp'],'Enter actual approved prices; test integer-paise quote')
    add('Product labelling fields',all(text(product.get(k)) for k in ('ingredients','shelfLife','manufacturerDetails','countryOfOrigin','netQuantityLabel')),'Confirm packet declarations and applicable food-labelling requirements')
    add('Business identity',all(text(store.get(k)) for k in ('legalName','addressLine1','city','state','postcode','email','phone')),'Enter approved legal entity and contact details; verify applicable registrations')
    add('Shipping configuration',bool(ship.get('rules')) or (ship.get('mode')=='flat' and type(ship.get('flatRate')) in (int,float) and ship['flatRate']>=0),'Enter actual serviceable pincodes and rates, test boundaries and weight slabs')
    for name in ('privacy','terms','shipping','refunds'):
        p=config(root,'legal/'+name+'.json');add(name.title()+' policy',bool(p.get('sections')) and text(p.get('lastUpdated')),'Owner review and approve accurate policy text and dates')
    add('GA4 account identifier',bool(re.fullmatch(r'G-[A-Z0-9]+',str(analytics.get('ga4MeasurementId','')))),'Confirm GA4 ID, consent/privacy and actual provider requests')
    add('Clarity account identifier',bool(re.fullmatch(r'[a-zA-Z0-9]+',str(analytics.get('clarityProjectId','')))),'Confirm project ID, Strict masking and consent configuration')
    add('Analytics collection',analytics.get('enabled') is True,'Do not enable until privacy and real browser acceptance pass')
    add('Security collection',security.get('enabled') is True,'Require approved policy, trusted edge validation, scheduled purge and D1 migration')
    add('Payment switch',store.get('paymentsEnabled') is True,'Cashfree deferred until final phase; do not activate manually')
    for name,action in [('Custom domain','Review all DNS records and two earlier resolver disagreements; preserve Zoho'),('Owner email','Configure free sender, deliver to verified Zoho inbox and confirm receipt'),('Animation','Supply approved video assets and test smooth scroll/reduced motion'),('Cashfree acceptance','Verified sandbox/live checkout, webhooks, refunds, inventory and fulfilment'),('Launch approval','Business owner reviews content, security, accessibility, provider and end-to-end tests')]:out.append({'check':name,'status':'External verification required','next_action':action})
    return out
