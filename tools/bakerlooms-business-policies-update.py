"""Bakerlooms business identity, editable policy and availability update. Run at repository root."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import contextlib, importlib.util, json, re, subprocess, sys, html
ROOT=Path.cwd()
SELF='tools/bakerlooms-business-policies-update.py'
REPORT=Path.home()/'bakerlooms-business-policies-results.txt'
SETTINGS='src/content/settings/index.json'
PRODUCT='src/content/products/bakerlooms-ctc-250g.json'
JOURNALS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
GUIDE='docs/BUSINESS_POLICIES.md'
BASE='d7ba8b0'
IDENTITY={'legalName':'Parardha Provisions and Brews','tradeName':'Bakerlooms','siteName':'Bakerlooms','addressLine1':'Chackai','city':'Trivandrum','state':'Kerala','postcode':'695024','country':'India','fssaiNumber':'21326133002021','gstin':'32AAFPX6782K1Z2','email':'quality@bakerlooms.com'}
OFFICER_FIELDS={'grievanceOfficerName':'Grievance officer full name','grievanceOfficerDesignation':'Grievance officer designation','grievanceOfficerEmail':'Grievance officer email','grievanceOfficerPhone':'Grievance officer contact number'}
POLICIES = {'terms': {'title': 'Terms and Conditions', 'order': 1, 'showInFooter': True, 'lastUpdated': '2026-12-05', 'summary': 'The terms governing use of this website and purchases of Bakerlooms products.', 'intro': 'Bakerlooms is a brand operated by the business identified in the contact details below (referred to as “we”, “us” or “the business”). These terms apply to this website, its enquiries and purchases made directly through it. Please read them together with our privacy, shipping and cancellation and refund policies before placing an order.', 'sections': [{'heading': '1. Eligibility and use', 'body': 'You must be legally competent to enter into a contract under Indian law to place an order. A minor may browse the website under appropriate supervision, but purchases must be made by a parent or lawful guardian. You must provide accurate contact, payment and delivery information and use the website lawfully.', 'bullets': []}, {'heading': '2. Product information', 'body': 'Product descriptions, net quantity, pricing and applicable label declarations are provided to support an informed purchase. Tea is an agricultural product and natural variations in colour, aroma and flavour may occur between batches; this does not excuse a defect, adulteration or material departure from the advertised product. Follow the storage, preparation and date markings on the delivered pack. Do not consume food that appears contaminated or unsafe.', 'bullets': []}, {'heading': '3. Price, availability and order acceptance', 'body': 'Prices are in Indian rupees. MRP includes applicable taxes; the payable price, taxes as applicable, delivery and any other compulsory or selected charges will be disclosed before confirmation. No optional purchase or charge will be preselected without your affirmative choice. Orders are subject to serviceability, availability and payment verification. Adding a product to a cart or receiving a payment reference is not a confirmation of acceptance. An accepted order will carry an order reference. If we cannot fulfil a paid order, we will notify you and refund the amount due. Confirmed orders will not be subjected to unilateral price increases.', 'bullets': []}, {'heading': '4. Payment and delivery', 'body': 'When online checkout is available, payment must be made only through the authorised payment methods displayed at checkout. Payment credentials must never be sent by email or through the enquiry form. We verify payment independently before processing an order. Shipping coverage and charges depend on the delivery PIN code and the order. Please see the Shipping and Delivery Policy. Cancellation, returns and refunds are governed by the separate policy and applicable law.', 'bullets': []}, {'heading': '5. Accurate records and fair dealing', 'body': 'Orders, enquiries and claims must be made in good faith. Fabricated evidence, altered invoices, duplicate claims for the same loss, unauthorised payment use, interference with website security and other unlawful conduct are not permitted. We may verify relevant order, payment, dispatch and delivery records and ask for proportionate supporting information. We assess discrepancies on their merits, communicate the reason for a decision and permit relevant clarification. We may restrict abusive access or reject substantiated fraudulent claims, subject to applicable law. This does not restrict genuine complaints, lawful reviews or access to consumer remedies.', 'bullets': []}, {'heading': '6. Intellectual property and external services', 'body': 'Our original branding, packaging artwork, website content and other protected materials may not be reproduced or used commercially without permission, except as permitted by law. Third-party names and marks belong to their respective owners. Purchases made through independent marketplaces are subject to the relevant seller and platform terms and applicable law; this does not exclude any responsibility that the law places on us.', 'bullets': []}, {'heading': '7. Responsibility and unforeseen events', 'body': 'We take reasonable care in operating the website and fulfilling accepted orders. Temporary interruptions and circumstances beyond reasonable control may affect availability or delivery. We will communicate material issues and provide remedies required by law. Nothing in these terms excludes liability for unsafe or defective products, negligence where exclusion is prohibited, fraud, unfair trade practices or any non-waivable consumer right.', 'bullets': []}, {'heading': '8. Complaints and governing law', 'body': 'Indian law governs these terms, including applicable consumer protection, food safety and legal metrology requirements. Please submit complaints through the contact details below with the order reference, if available. We will acknowledge consumer complaints within 48 hours and work to redress them within one month of receipt, or earlier where required. You may also approach the National Consumer Helpline (1915) or a competent consumer commission, regulator or court. No provision requires you to waive statutory jurisdiction or remedies.', 'bullets': []}, {'heading': '9. Changes to terms', 'body': 'We may revise these terms prospectively to reflect legal or operational changes. The terms applicable when an order was accepted continue to govern that order, subject to mandatory law. The date shown on this page identifies the latest revision.', 'bullets': []}], 'closingText': 'Nothing in these terms limits rights that cannot lawfully be excluded or restricted.', 'showContactBlock': True, 'showPincodeChecker': False, 'seoTitle': 'Terms and Conditions', 'seoDescription': 'The terms governing use of this website and purchases of Bakerlooms products.', 'noindex': False}, 'privacy': {'title': 'Privacy Policy', 'order': 2, 'showInFooter': True, 'lastUpdated': '2026-12-05', 'summary': 'How Bakerlooms handles enquiry, order, technical and optional analytics information.', 'intro': 'The business identified below operates Bakerlooms and is responsible for its handling of personal information. This notice describes information collected through this website, why it is used, the parties who may receive it and the choices available to you. Features that are not yet enabled do not collect information through our optional integrations.', 'sections': [{'heading': '1. Information we receive', 'body': 'When you contact us, we receive the details you submit, which may include your name, email address, telephone or WhatsApp number, company, quantity requested and message. When purchasing is available, we also process order details, billing and shipping addresses, PIN code, transaction references and delivery or refund history. We collect information necessary to respond to your request, fulfil orders and administer the business. Please do not provide unnecessary identity documents or payment credentials.', 'bullets': []}, {'heading': '2. Essential technical and security information', 'body': 'Our hosting, security and website systems may process public IP addresses, request times, browser and device information, request references, approximate IP-derived geography and network operator information. Anti-abuse checks may use pseudonymous network identifiers, CAPTCHA results, and rate-limit or request-failure records to protect the website, visitors and transactions. Where expanded security logging is enabled, selected suspicious requests may be retained for investigation with restricted access. IP-derived location and network information are approximate and do not establish an individual’s identity. We do not seek precise GPS location, Wi-Fi passwords or persistent device fingerprints.', 'bullets': []}, {'heading': '3. Optional analytics and local storage', 'body': 'Necessary technologies support security, cart functions and remembering privacy preferences. Optional measurement, when enabled, requires your affirmative permission. It may include Google Analytics for aggregate traffic and engagement, Microsoft Clarity for masked recordings and heatmaps on eligible pages, and first-party measurement of random session references, pages, interactions, approximate geography, device/network characteristics and performance. Information submitted in contact or payment forms is excluded from our custom analytics events. We do not intentionally send raw IP addresses, contact details or payment credentials as custom analytics parameters. Providers may independently process technical network data as part of their services. See the Analytics and security notice for current feature status where available. You may reject or withdraw optional analytics through Privacy choices when displayed; this does not prevent essential security checks or ordinary enquiries and purchases.', 'bullets': []}, {'heading': '4. Purposes and lawful processing', 'body': 'We use relevant information to respond to enquiries, confirm and fulfil orders, communicate dispatch and delivery, verify transactions, manage cancellations and claims, keep accounting and statutory records, protect against fraud, maintain website reliability and comply with lawful requirements. Optional analytics is used to understand and improve the website with consent. We process information on the lawful grounds applicable to each purpose; we do not treat visiting the site as blanket consent for optional tracking or marketing.', 'bullets': []}, {'heading': '5. Service providers and disclosure', 'body': 'Information may be shared only as reasonably necessary with hosting and security providers (including Cloudflare), email providers, authorised payment processors (including Cashfree once enabled), delivery partners, professional advisers and applicable analytics providers where consent is given. We may disclose relevant information where required by law, to competent authorities, or to establish or defend lawful claims. We do not sell personal information or provide customer details for unrelated third-party advertising. Providers may process data in other jurisdictions, subject to applicable restrictions and safeguards. We do not represent that all systems are hosted exclusively in India.', 'bullets': []}, {'heading': '6. Retention and safeguards', 'body': 'We retain information for the relevant purpose, statutory record-keeping, dispute resolution and security obligations, rather than indefinitely by default. Optional first-party session records, where enabled, are intended for short-term retention; the Analytics and security notice describes configured periods. Applicable mandatory security-log, accounting and legal preservation obligations take precedence over routine deletion. Access restrictions, protected credentials, encrypted transport, backups and reasonable security measures are used to reduce risk. No internet service can guarantee absolute security. We will take appropriate action on a personal data breach, including notifications required by applicable law.', 'bullets': []}, {'heading': '7. Your choices and rights', 'body': 'You may contact us to request information about relevant processing, access, correction, updating or deletion of your personal information, withdrawal of consent, or grievance resolution, as applicable under Indian law. We may reasonably verify your identity and retain information required for legal obligations or valid unresolved disputes. Withdrawal is prospective and does not invalidate earlier lawful processing. You may exercise applicable nomination and other statutory rights when available under the law. We will respond to requests within applicable time limits. Optional analytics is not intended for children; if you are under 18, please do not enable it and ask a parent or guardian to make any purchase or enquiry on your behalf. If we learn that information has been collected from a child contrary to applicable requirements, we will take appropriate corrective action.', 'bullets': []}, {'heading': '8. Contact and updates', 'body': 'For privacy concerns or grievances, use the contact details below and identify the nature of your request without sending passwords, financial credentials or unnecessary documents. We may update this notice when our processing or the applicable law changes. Material changes to optional processing will be communicated and renewed consent requested when required.', 'bullets': []}], 'closingText': 'This policy is intended to be applied consistently with the Information Technology Act, 2000 and applicable rules, and the Digital Personal Data Protection Act, 2023 and its rules as their provisions take effect. Statutory rights and obligations prevail.', 'showContactBlock': True, 'showPincodeChecker': False, 'seoTitle': 'Privacy Policy', 'seoDescription': 'How Bakerlooms handles enquiry, order, technical and optional analytics information.', 'noindex': False}, 'refunds': {'title': 'Cancellation and Refund Policy', 'order': 3, 'showInFooter': True, 'lastUpdated': '2026-12-05', 'summary': 'Our pre-dispatch cancellation, food-product return and evidence-based refund procedure.', 'intro': 'This policy applies to purchases placed directly through the Bakerlooms website when online ordering is available. It distinguishes voluntary cancellation and change-of-mind returns from claims concerning defective, damaged or otherwise non-conforming goods.', 'sections': [{'heading': '1. Cancellation before dispatch', 'body': 'You may request cancellation by contacting customer support with your order reference and registered contact details. A request received before the parcel is handed to the delivery carrier qualifies for cancellation and a refund of the amount paid for the cancelled order, including associated delivery charges for a wholly cancelled order. No cancellation fee is charged under this policy. We will confirm the outcome using the order records.', 'bullets': []}, {'heading': '2. Cancellation after dispatch', 'body': 'Ordinary change-of-mind cancellation is not available once the parcel has been dispatched and dispatch notification has been sent by email. If a request is received after handover but notification is missing or disputed, we will review the circumstances and communicate the outcome. This restriction does not remove remedies for non-delivery, defects, incorrect supply or other breaches of applicable law.', 'bullets': []}, {'heading': '3. Returns and food safety', 'body': 'Tea is a packaged food product. We do not accept discretionary returns or exchanges of correctly supplied, sound products on grounds such as a change of preference, ordering error or taste preference. We will consider claims for transit damage, broken seals, contamination, wrong or missing goods, material defects, misdescription, or delivery outside the agreed schedule where a remedy is required by law. A genuine food safety complaint remains eligible for review even if the pack has been opened to discover the defect. Do not consume suspect food.', 'bullets': []}, {'heading': '4. Evidence and notification', 'body': 'Please report visible transit damage as soon as reasonably possible, preferably within 48 hours of receipt, so that packaging and carrier evidence can be preserved. Provide the order reference, a description of the issue, and where available clear photographs of the outer parcel, shipping label, affected pack, seal and batch/date markings. Retain the packaging and affected goods where safe to do so, pending instructions. An unboxing video is helpful but is not a mandatory condition. If photographs or other requested material cannot reasonably be supplied, explain why; we will assess other credible evidence. This reporting preference does not shorten statutory claim periods or bar latent defects.', 'bullets': []}, {'heading': '5. Claims assessment and collection', 'body': 'We review the material provided against relevant dispatch, transaction and delivery records and may request reasonable clarification or arrange inspection. The assessment is based on the evidence, not solely on a courier delivery scan or the absence of an unboxing video. Do not return food without contacting us for safe collection or disposal instructions. For an accepted claim requiring return, we will arrange or bear reasonable return shipping costs as applicable. No customer is required to consume unsafe food or preserve it in an unsafe manner.', 'bullets': []}, {'heading': '6. Refund decisions and processing', 'body': 'A properly cancelled pre-dispatch order and a substantiated transit-damage claim qualify for a refund of the relevant amount paid. Other legally eligible claims will receive the appropriate remedy. If only part of an order is affected, we will assess the affected goods and associated charges fairly; this does not limit a full refund where warranted. Approved refunds will be initiated promptly within applicable prescribed or reasonable periods, normally through the original payment method. We will communicate the refund reference when available; settlement time may depend on the payment provider or bank. We do not require an OTP, UPI PIN or fee to release a refund.', 'bullets': []}, {'heading': '7. Integrity of claims and grievances', 'body': 'We expect accurate information and authentic supporting material. We may decline a claim that is demonstrably fabricated, duplicated or otherwise unsupported after a reasonable review, explain the basis and consider new relevant evidence. A good-faith complaint or incomplete evidence alone is not fraud. Complaints will be acknowledged within 48 hours and addressed within one month, subject to any shorter mandatory period. Contact customer support below. The National Consumer Helpline (1915) and competent consumer authorities remain available.', 'bullets': []}], 'closingText': 'This policy does not restrict statutory rights under the Consumer Protection Act, 2019 or applicable E-Commerce Rules, including mandatory remedies for defective, deficient, spurious, misdescribed or qualifying late-delivered goods.', 'showContactBlock': True, 'showPincodeChecker': False, 'seoTitle': 'Cancellation and Refund Policy', 'seoDescription': 'Our pre-dispatch cancellation, food-product return and evidence-based refund procedure.', 'noindex': False}, 'shipping': {'title': 'Shipping and Delivery Policy', 'order': 4, 'showInFooter': True, 'lastUpdated': '2026-12-05', 'summary': 'Delivery coverage, PIN-code-based charges, dispatch, tracking and delivery exceptions.', 'intro': 'This policy governs direct retail deliveries from Bakerlooms when online ordering is available. Bulk enquiries are considered separately and do not constitute accepted retail orders.', 'sections': [{'heading': '1. Delivery coverage and charges', 'body': 'Delivery eligibility and charges depend on the destination PIN code, parcel weight and available carrier services. We do not promise nationwide serviceability or a flat shipping rate. Applicable charges and delivery estimates will be shown before you confirm a purchase, together with the payable total. If a PIN code is not serviceable or a charge cannot be determined, checkout will not be available until confirmed. No undisclosed compulsory charge will be added after order acceptance.', 'bullets': []}, {'heading': '2. Processing and dispatch', 'body': 'Orders are processed after confirmed payment, availability and delivery information are validated. We will use reasonable care to pack products securely and meet applicable food safety and remaining shelf-life requirements at delivery. The dispatch and delivery estimates applicable to your order will be provided before acceptance when checkout is available. Dispatch notification and available carrier tracking details will be communicated using the contact details supplied with the order.', 'bullets': []}, {'heading': '3. Delivery details and attempts', 'body': 'Provide a complete, accurate serviceable address, PIN code and reachable contact number. If you identify an error, contact us promptly; a change after dispatch cannot be guaranteed. A carrier may attempt delivery again or return an undeliverable parcel. We will review the circumstances before any redelivery arrangement, disclose any lawful additional charge in advance and handle refunds in accordance with applicable law. We will not impose an undisclosed penalty.', 'bullets': []}, {'heading': '4. Delays, loss and non-delivery', 'body': 'Weather, transport disruption, local restrictions and other circumstances beyond reasonable control can affect delivery. Where a material delay or loss occurs, we will investigate and communicate the available options, including refund or other remedies where applicable. A courier tracking status alone is not conclusive evidence of receipt in a disputed delivery. We remain responsible for the obligations imposed on us by applicable consumer law; the force majeure exception for late delivery applies only to the extent permitted by law.', 'bullets': []}, {'heading': '5. Damaged or incorrect deliveries', 'body': 'Inspect the parcel when reasonably possible. If the packaging is visibly damaged, a seal is broken, goods are missing or the product is incorrect, contact us promptly with the order reference and available evidence. Do not consume suspect food. Our Cancellation and Refund Policy sets out the claim review, return collection and refund procedure. We do not require an unboxing video as the sole proof of a legitimate claim.', 'bullets': []}, {'heading': '6. Support', 'body': 'Contact customer support below for dispatch, tracking, delivery exceptions or any concern about product condition. Include the order reference if available. We will acknowledge consumer complaints within 48 hours and address them within one month, or earlier where required by law.', 'bullets': []}], 'closingText': 'Nothing in this policy excludes a remedy required by Indian consumer protection or food safety law.', 'showContactBlock': True, 'showPincodeChecker': True, 'seoTitle': 'Shipping and Delivery Policy', 'seoDescription': 'Delivery coverage, PIN-code-based charges, dispatch, tracking and delivery exceptions.', 'noindex': False}}

def load(name,p):
    spec=importlib.util.spec_from_file_location(name,ROOT/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def text(p):return (ROOT/p).read_text(encoding='utf-8-sig')
def cfg(p):return json.loads(text(p))
def dump(d):return json.dumps(d,indent=2,ensure_ascii=False)+'\n'
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
    print('PASS: '+msg)
def run(args,timeout=300,show=True):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if show:
        if p.stdout:print(p.stdout.rstrip())
        if p.stderr:print(p.stderr.rstrip())
    if p.returncode:raise RuntimeError(str(args[0])+' exited '+str(p.returncode))
    return p.stdout.strip()
def git(*a,show=False):return run(['git',*a],show=show)
def clean():return not git('status','--porcelain','--untracked-files=all')
def patch(s,a,b):
    if a==b:return s
    if s.count(a)!=1:raise RuntimeError('Exact source anchor mismatch: '+a[:110])
    return s.replace(a,b,1)
def gst_checksum(s):
    alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    if not re.fullmatch(r'[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9A-Z]Z[0-9A-Z]',s):return False
    total=0
    for i,c in enumerate(reversed(s[:-1])):
        q,r=divmod(alphabet.index(c)*(2 if i%2==0 else 1),36);total+=q+r
    return alphabet[(-total)%36]==s[-1]

def business_changes():
    files={};d=cfg(SETTINGS)
    check(d.get('paymentsEnabled') is not True,'Payments remain disabled')
    d.update(IDENTITY)
    for k in OFFICER_FIELDS:d.setdefault(k,'')
    d.update(soldOutBadgeText='Sold Out',orderingDisabledMessage='Online ordering is temporarily unavailable.',shippingSummary='Delivery eligibility and charges depend on the destination PIN code and order.',returnsSummary='Pre-dispatch cancellation and substantiated transit damage qualify for refund. Statutory consumer remedies remain available.')
    files[SETTINGS]=dump(d)
    p='src/content/footer/index.json';f=cfg(p);f.update(showBusinessDetails=True,showFssai=True,showGstin=True,showContact=True,autoListLegalPages=True);files[p]=dump(f)
    p='src/keystatic/settings.ts';s=text(p)
    fields=''.join(f"    {k}: fields.text({{ label: '{v}' }}),\n" for k,v in OFFICER_FIELDS.items())
    if not all(k+':' in s for k in OFFICER_FIELDS):s=patch(s,"    supportHours: fields.text({ label: 'Support hours' }),", "    supportHours: fields.text({ label: 'Support hours' }),\n"+fields.rstrip())
    s=s.replace('Turn off to put the whole shop into sold out mode and show marketplace links instead.','Turn off to pause online ordering. Use each product’s In stock checkbox for the Sold Out badge.')
    s=s.replace("defaultValue: 'Sold out'","defaultValue: 'Sold Out'")
    files[p]=s
    p='src/lib/settings.ts';s=text(p)
    if not all(k+':' in s for k in OFFICER_FIELDS):s=patch(s,'  supportHours: str(raw.supportHours),','  supportHours: str(raw.supportHours),\n'+''.join(f'  {k}: str(raw.{k}),\n' for k in OFFICER_FIELDS).rstrip())
    files[p]=s
    # Keep one source of truth for identity, not a second editable legacy copy.
    p='src/lib/site.ts';s=text(p)
    if 'import { settings, businessAddress }' not in s:
        s=patch(s,'import keystaticConfig from "../../keystatic.config";','import keystaticConfig from "../../keystatic.config";\nimport { settings, businessAddress } from "./settings";')
        for a,b in [('brandName: saved?.brandName || "Bakerlooms",','brandName: settings.tradeName || settings.siteName,'),('email: saved?.email || "",','email: settings.email,'),('phone: saved?.phone || "",','phone: settings.phone,'),('whatsapp: saved?.whatsapp || "",','whatsapp: settings.whatsapp,'),('addressLines: saved?.addressLines || "",','addressLines: businessAddress(),'),('fssaiNumber: saved?.fssaiNumber || "",','fssaiNumber: settings.fssaiNumber,')]:s=patch(s,a,b)
    files[p]=s
    # Explicitly identify the legacy panel, without removing old editorial/social fields.
    p='keystatic.config.ts';s=text(p);s=s.replace('label: "Site settings",','label: "Legacy site settings (description and social links; identity in Store settings)",',1);files[p]=s
    p='src/content/contact.yaml';s=text(p)
    # Existing draft has obsolete language about verified details/email being added later.
    # Preserve other fields, if any, and only replace two known single-line keys.
    for key,val in [('intro','For product information, order assistance, bulk enquiries or consumer grievances, please contact us using the details below.'),('note','Include your order reference where applicable. Do not send payment credentials or unnecessary personal information. Consumer complaints are acknowledged within 48 hours and addressed within one month, subject to applicable law.')]:
        rx=r'^'+key+r':[^\n]*$'
        check(len(re.findall(rx,s,re.M))==1,'Known contact '+key+' field')
        s=re.sub(rx,key+': '+json.dumps(val,ensure_ascii=False),s,count=1,flags=re.M)
    files[p]=s
    p='src/components/GrievanceContact.astro';component='''---
import { settings } from '../lib/settings';
const hasOfficer=Boolean(settings.grievanceOfficerName || settings.grievanceOfficerDesignation || settings.grievanceOfficerEmail || settings.grievanceOfficerPhone);
---
<div class="mt-5 space-y-1 text-sm leading-relaxed">
  <h2 class="font-semibold">Consumer grievances</h2>
  {hasOfficer && <p>{[settings.grievanceOfficerName,settings.grievanceOfficerDesignation].filter(Boolean).join(' — ')}</p>}
  <p><a class="underline" href={`mailto:${settings.grievanceOfficerEmail || settings.email}`}>{settings.grievanceOfficerEmail || settings.email}</a></p>
  {settings.grievanceOfficerPhone && <p><a class="underline" href={`tel:${settings.grievanceOfficerPhone.replace(/[^+0-9]/g,'')}`}>{settings.grievanceOfficerPhone}</a></p>}
  <p>Consumer complaints are acknowledged within 48 hours and addressed within one month, or earlier where required.</p>
  <p>National Consumer Helpline: <a class="underline" href="https://consumerhelpline.gov.in/">1915</a>.</p>
</div>
'''
    if (ROOT/p).exists():check(text(p)==component,'Existing grievance component exact match')
    files[p]=component
    p='src/pages/contact.astro';s=text(p)
    if 'import GrievanceContact' not in s:
        s=patch(s,"import ContactForm from '../components/ContactForm.astro';","import ContactForm from '../components/ContactForm.astro';\nimport GrievanceContact from '../components/GrievanceContact.astro';")
        s=patch(s,'  </section>\n  <section class="mx-auto max-w-4xl px-5 pb-16">','    <GrievanceContact />\n  </section>\n  <section class="mx-auto max-w-4xl px-5 pb-16">')
    files[p]=s
    return files

def product_changes():
    d=cfg(PRODUCT);check(d.get('sku')=='BL-CTC-250' and d.get('weightGrams')==250,'Retail product identity intact')
    d.update(name='Bakerlooms Blended CTC Tea - 250 g',netQuantityLabel='250 g',shelfLife='12 months from the date of packaging')
    # These blank overrides deliberately inherit the central manufacturer/registration details.
    d['manufacturerDetails']='';d['fssaiNumber']=''
    for row in d.get('specifications',[]):
        if row.get('label')=='Tea type':row['value']='Blended CTC tea'
    files={PRODUCT:dump(d)}
    p='src/keystatic/products.ts';s=text(p).replace("inStock: fields.checkbox({ label: 'In stock', defaultValue: true })","inStock: fields.checkbox({ label: 'In stock (untick to show Sold Out)', defaultValue: true })").replace('Turn off to show the sold out badge and marketplace links for this product only.','Turn off to pause online ordering for this product; the Sold Out badge is controlled by In stock.')
    files[p]=s
    p='src/lib/products.ts';s=text(p)
    a="""  if (!settings.onlineOrdersEnabled) {
    return { canOrderOnline: false, soldOut: true, reason: 'store-off', message: settings.orderingDisabledMessage };
  }
  if (!product.onlineOrderingEnabled) {
    return { canOrderOnline: false, soldOut: true, reason: 'product-off', message: 'This pack is not available to order online right now.' };
  }
  if (!product.inStock) {
    return { canOrderOnline: false, soldOut: true, reason: 'out-of-stock', message: 'This pack is out of stock.' };
  }"""
    b="""  if (!product.inStock) {
    return { canOrderOnline: false, soldOut: true, reason: 'out-of-stock', message: 'Sold Out' };
  }
  if (!settings.onlineOrdersEnabled) {
    return { canOrderOnline: false, soldOut: false, reason: 'store-off', message: settings.orderingDisabledMessage };
  }
  if (!product.onlineOrderingEnabled) {
    return { canOrderOnline: false, soldOut: false, reason: 'product-off', message: 'Online ordering is temporarily unavailable for this product.' };
  }"""
    if b not in s:s=patch(s,a,b)
    files[p]=s
    p='src/pages/tea/[slug].astro';s=text(p)
    a='{stock.soldOut ? <p class="mt-5 font-medium">{settings.soldOutBadgeText}: {stock.message}</p> : (priced ? <AddToCart product={product} /> : <p class="mt-5 text-sm">Pricing is being prepared. <a class="underline" href="/contact/">Contact us</a> for enquiries.</p>)}'
    b='{stock.soldOut ? <p class="mt-5 font-medium">Sold Out</p> : !stock.canOrderOnline ? <p class="mt-5 text-sm">{stock.message}</p> : (priced ? <AddToCart product={product} /> : <p class="mt-5 text-sm">Pricing is being prepared. <a class="underline" href="/contact/">Contact us</a> for enquiries.</p>)}'
    if b not in s:s=patch(s,a,b)
    # Explicit MRP even when equal to selling price; actual price remains untouched.
    a='{priced && product.mrp !== null && product.mrp > product.price! && <del>{formatPrice(product.mrp)}</del>}'
    b='{product.mrp !== null && Number.isFinite(product.mrp) && <span class="text-sm text-stone-600">MRP: {formatPrice(product.mrp)} (inclusive of all taxes)</span>}'
    if b not in s:s=patch(s,a,b)
    # Prefer the settings manufacturer fallback, rather than duplicate the address.
    files[p]=s
    p='src/pages/tea/index.astro';s=text(p)
    s=s.replace('{settings.soldOutBadgeText}','Sold Out')
    files[p]=s
    return files

def policy_changes():
    files={}
    date=datetime.now(timezone(timedelta(hours=5,minutes=30))).date().isoformat()
    for slug,value in POLICIES.items():
        path=f'src/content/legal/{slug}.json';d=cfg(path)
        # Preserve schema and any unfamiliar fields, overwrite only reviewed policy content.
        d.update(value,lastUpdated=date);files[path]=dump(d)
    p='src/pages/policies/[slug].astro';s=text(p)
    if 'import GrievanceContact' not in s:
        s=patch(s,"import Prose from '../../components/Prose.astro';","import Prose from '../../components/Prose.astro';\nimport GrievanceContact from '../../components/GrievanceContact.astro';")
        s=patch(s,'<a class="mt-2 block underline" href="/contact/">Contact page</a></div>','<a class="mt-2 block underline" href="/contact/">Contact page</a><GrievanceContact /></div>')
        # Cross-links are normal Astro markup (no raw HTML from policy fields).
        extra='''      <nav aria-label="Related policies" class="flex flex-wrap gap-x-5 gap-y-2 text-sm">
        {getLegalPages().filter(p=>p.slug!==page.slug).map(p=><a class="underline" href={`/policies/${p.slug}/`}>{p.title}</a>)}
      </nav>
'''
        if (ROOT/'src/pages/policies/analytics-notice.astro').exists():extra+='      {page.slug===\'privacy\' && <p class="text-sm"><a class="underline" href="/policies/analytics-notice/">Analytics and security notice</a></p>}\n'
        s=patch(s,'      {page.showPincodeChecker && <PincodeChecker/>}',extra+'      {page.showPincodeChecker && <PincodeChecker/>}')
    files[p]=s
    # The optional analytics notice has dynamic switches. Only make its support address canonical.
    p='src/pages/policies/analytics-notice.astro'
    if (ROOT/p).exists():
        s=text(p)
        if 'import { settings }' not in s:
            s=patch(s,"import BaseLayout from '../../layouts/BaseLayout.astro';","import BaseLayout from '../../layouts/BaseLayout.astro';\nimport { settings } from '../../lib/settings';")
            s=patch(s,'href="mailto:quality@bakerlooms.com">quality@bakerlooms.com</a>','href={`mailto:${settings.email}`}>{settings.email}</a>')
        files[p]=s
    return files

GUIDE_TEXT='''# Business identity, editable legal policies and launch conditions

Owner supplied 5 December 2026: Bakerlooms is the brand; Parardha Provisions and Brews is the legal business name; Chackai, Trivandrum, Kerala, PIN 695024, India; support quality@bakerlooms.com; FSSAI 21326133002021, GSTIN 32AAFPX6782K1Z2; Blended CTC Tea, 250 g; manufactured and packed by the same business at the same address; shelf life 12 months from packaging. Identifiers transcribed, not independently registry-verified. GSTIN structural/check-digit check only. Full street/building address, consumer-care phone, grievance officer name/designation/contact, legal form, applicable e-commerce food licence scope, label declarations, tax/HSN, MRP/selling price, dispatch estimate and PIN-code charges still require actual owner confirmation. Prices/rates not invented. Cashfree remains disabled. Inventory counts are private; In stock off in Keystatic shows Sold Out, separate from paused checkout. Do not expose the inventory ledger to public HTML, endpoints or analytics.

## Editing
Open local Keystatic using the existing editor launcher. Use Store settings (canonical identity and grievance fields), Products > bakerlooms-ctc-250g (product details, price, MRP, shelf life, manufacturer/packer override, licence override, In stock checkbox), Footer, Shipping and Legal pages (privacy, terms, refunds, shipping). Product-specific manufacturer and FSSAI overrides left blank to inherit Store settings. Legacy Site settings identity fields are superseded; keep editorial description and social links there. Legacy YAML policy records remain historical fallback only; edit Legal pages JSON, not legacy policy drafts. Review and publish via the existing guarded publisher. Keep the date of policy revision current and retain Git history; final checkout must capture accepted policy revision and affirmative order consent. Do not enable live payments until the launch gate passes.

## Legal research and decisions (5 December 2026)
- Consumer Protection Act 2019 and Consumer Protection (E-Commerce) Rules 2020, especially rules 4 and 7: clear identity/contact and grievance disclosures; acknowledgement within 48 hours and redress within one month; affirmative purchase consent, transparent total and charge breakdown, fair cancellation and refund treatment; preserve mandatory remedies beyond damage, including nonconformity and qualifying late delivery. Source: https://thc.nic.in/Central%20Governmental%20Rules/Consumer%20Protection%20%28E-Commerce%29%20Rules%2C%202020.pdf . Do not require an unboxing video, impose a forfeiture deadline or exclusive consumer jurisdiction. 48-hour reporting is a preference, not bar; reasonable alternative evidence; no threats. Owner policy: cancel before handover; after dispatch and email notice ordinary cancellation unavailable; verified transit damage refunded; lawful remedies prevail. No fee for pre-dispatch cancellation. New proposed operational commitments (owner review): bear reasonable return shipping for accepted claims, no hidden penalty, communicate reason and allow relevant clarification; promptly initiate accepted refunds. Actual bank/processor timing not invented. Build complaint tracking, refund status, shipment evidence and email delivery in final phase. Do not conflate company policy with statutory requirement.
- 2026 E-Commerce Amendment Rules notified, effective 1 January 2027: NCH convergence participation, recorded complaint copy, prior/reduced price disclosure and other transparency requirements. Before launch verify and implement applicable obligations; do not claim membership until confirmed. https://www.pib.gov.in/newsite/erelcontent.aspx?lang=2&reg=48&relid=294532 . National Consumer Helpline https://consumerhelpline.gov.in/public/ .
- Food Safety and Standards (Labelling and Display) Regulations 2020 and Legal Metrology (Packaged Commodities) Rules 2011: online pre-sale mandatory declarations as applicable; verify actual label and licence, price/MRP including taxes, country of origin, quantity, contact, ingredient/allergen/nutrition declarations or lawful exemptions and applicable unit pricing. Actual batch/date information on pack. Verify remaining shelf-life and e-commerce FBO licence/registration conditions; do not claim certification or legal compliance from licence digits alone. https://stg-old.fssai.gov.in/upload/uploadfiles/files/Comp_Labelling%20Display_Version%20VIII_09_09_2025.pdf ; https://www.pib.gov.in/PressReleasePage.aspx?PRID=1843147&lang=2&reg=3 ; https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2072832&lang=2&reg=48 . Check transition/amendment dates and current official text before launch. Tea Trunk and VAHDAM policy patterns consulted for proof, cancellation and shipping only: https://teatrunk.in/policies/refund-policy ; https://www.vahdam.in/pages/shipping-delivery . No text copied and no assumption that competitor clauses are lawful.
- Privacy: IT Act 2000 and applicable rules; DPDP Act 2023 and DPDP Rules 2025 notified 13 November 2025 with phased commencement (core processing provisions generally 18 months after publication, May 2027). https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf . Policy is forward-looking and does not certify compliance. Review current privacy processing, data processors, consent withdrawal, child-data obligations (no tracking of children where prohibited; appropriate age/parental safeguards needed before enabling), rights requests, breach response, actual retention and international transfers. Keep optional analytics disabled for children and until applicable safeguards verified. Existing dynamic analytics/security notice describes enabled features. Main policy avoids claiming collection enabled or guaranteeing location of hosting. CERT-In directions 28 April 2022 require covered entities to retain relevant ICT logs for 180 days and address reporting and location obligations; see applicable FAQ and legal advice before raw-IP activation. https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf . Future DPDP Rule 6 has separate security log requirements; review before commencement. No new tracking or collection enabled by this updater.

## Launch gate
Obtain full postal address and consumer-care number, appoint and publish grievance officer (name, designation, phone/email), confirm support staffing, statutory and FSSAI/Legal Metrology/DPDP/CERT-In obligations, NCH participation when applicable, actual registered information, product label and stock, taxes, prices, pincode serviceability, delivery estimate, verified email delivery and claims workflow, final payment integration and actual complaint/refund testing. Review these policies with qualified Indian legal counsel; templates cannot guarantee immunity from claims or compliance. Actual online checkout remains disabled. Keep current policy archive and do not apply new terms retroactively to accepted orders. No DNS, gateway, data retention or credentials modified in this batch.
'''

def validate_business():
    d=cfg(SETTINGS)
    check(all(d.get(k)==v for k,v in IDENTITY.items()),'Exact supplied identity')
    check(gst_checksum(d['gstin']) and bool(re.fullmatch(r'\d{14}',d['fssaiNumber'])),'GST check digit and FSSAI format only')
    check(d.get('paymentsEnabled') is not True,'Payment switch still off')
    for k in OFFICER_FIELDS:check(k+':' in text('src/keystatic/settings.ts') and k+':' in text('src/lib/settings.ts'),'Editable grievance field '+k)
    check('addressLines: businessAddress()' in text('src/lib/site.ts'),'Contact and legacy site reader use canonical store details')

def validate_product():
    d=cfg(PRODUCT);check(d.get('sku')=='BL-CTC-250' and d.get('weightGrams')==250 and d.get('shelfLife')=='12 months from the date of packaging','Retail facts')
    check('soldOut: false, reason: \'store-off\'' in text('src/lib/products.ts') and "soldOut: true, reason: 'out-of-stock'" in text('src/lib/products.ts'),'Pause and stock state distinct')
    check('!stock.canOrderOnline' in text('src/pages/tea/[slug].astro'),'Paused product cannot add to cart')
    run(['node','--test','tools/test-commerce.mjs','tools/test-order-storage.mjs'])

def validate_policies():
    for slug,expected in POLICIES.items():
        d=cfg(f'src/content/legal/{slug}.json');check(all(d[k]==v for k,v in expected.items() if k!='lastUpdated'),'Complete reviewed '+slug+' content')
        check(bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',d['lastUpdated'])),'Policy revision date')
    check('sections: fields.array' in text('src/keystatic/legal.ts'),'Existing editable policy sections')
    check('GrievanceContact' in text('src/pages/policies/[slug].astro'),'Shared contact/grievance details on policy pages')

def verify_html():
    dist=ROOT/'dist/client'
    for p in ['index.html','contact/index.html','tea/index.html','tea/bakerlooms-ctc-250g/index.html',*[f'policies/{s}/index.html' for s in POLICIES]]:
        s=html.unescape((dist/p).read_text(encoding='utf-8'))
        check(IDENTITY['legalName'] in s and IDENTITY['email'] in s and IDENTITY['postcode'] in s,'Business identity rendered on '+p)
        check(IDENTITY['fssaiNumber'] in s and IDENTITY['gstin'] in s,'Registration declarations rendered on '+p)
        # Stock ledger is private; no actual inventory count used to build public HTML.
        check('inventory_movements' not in s and 'commerce_stock_reservations' not in s,'No inventory ledger references in '+p)
    for slug,d in POLICIES.items():
        s=html.unescape((dist/f'policies/{slug}/index.html').read_text(encoding='utf-8'))
        check(all(x['heading'] in s for x in d['sections']),'All policy headings rendered '+slug)
        check('This policy is being prepared' not in s,'Legacy draft no longer displayed '+slug)
    p=html.unescape((dist/'tea/bakerlooms-ctc-250g/index.html').read_text(encoding='utf-8'))
    check('12 months from the date of packaging' in p,'Product shelf life rendered')
    # At baseline physical counts do not control public display; manual flag only.
    if cfg(PRODUCT).get('inStock') is False:check('Sold Out' in p,'Manual sold out indicator visible')
    else:check('>Sold Out<' not in p,'No false sold-out indication')

def build_check():
    run(['npm.cmd','run','build'],timeout=300);verify_html();run([sys.executable,'-X','utf8','tools/bakerlooms-verify.py','local'],timeout=240)

def main():
    c=load('completion','tools/bakerlooms-completion-readiness-update.py');c.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda s:print(s,flush=True)
    e=load('exporter','tools/bakerlooms-handoff.py');b=load('batch','tools/bakerlooms-consolidated-operations-update.py');b.REPORT=REPORT
    check(clean() and git('branch','--show-current')=='main','Clean main branch');h.sync();h.verify_export();git('merge-base','--is-ancestor',BASE,'HEAD');e.validate_tree(git('rev-parse','HEAD'))
    check(cfg(SETTINGS).get('paymentsEnabled') is not True,'Existing payment gate off')
    check(not (ROOT/SELF).exists(),'New updater path unused; do not rerun after success')
    original={p:cfg(p) for p in (SETTINGS,PRODUCT,'src/content/shipping/index.json')}
    unchanged={p:(ROOT/p).read_bytes() for p in ['src/content/analytics/config.json','src/content/security/intelligence.json'] if (ROOT/p).exists()}
    results={}
    def module(name,func,deps=()):
        if not clean() or any(results.get(d,('FAIL',''))[0]!='PASS' for d in deps):results[name]=('SKIP','dependency or shared state');return False
        try:
            print('\n===== '+name+' =====');v=func();results[name]=('PASS',str(v or 'verified'));return True
        except Exception as ex:
            print('MODULE FAILED: '+name+' | '+type(ex).__name__+': '+str(ex)[:300]);results[name]=('FAIL',type(ex).__name__);return False
    def install(name,gen,test):return c.transact(name,gen(),test,e)
    module('Canonical business identity and editable grievance details',lambda:install('canonical business identity and editable grievance details',business_changes,validate_business))
    module('Retail declarations and private stock presentation',lambda:install('retail declarations and private stock presentation',product_changes,validate_product))
    module('Four editable legal policies and cross-links',lambda:install('four editable legal policies and cross-links',policy_changes,validate_policies),('Canonical business identity and editable grievance details',))
    def unchanged_check():
        p=cfg(PRODUCT);s=cfg(SETTINGS)
        check(all(p.get(k)==original[PRODUCT].get(k) for k in ('price','mrp','inStock','onlineOrderingEnabled','minQty','maxQty')),'Prices, stock flag and retail limits unchanged')
        check(cfg('src/content/shipping/index.json')==original['src/content/shipping/index.json'],'Shipping rules unchanged')
        check(s.get('paymentsEnabled') is not True and s.get('onlineOrdersEnabled')==original[SETTINGS].get('onlineOrdersEnabled'),'Payment and store switches unchanged')
        check(all((ROOT/p).read_bytes()==v for p,v in unchanged.items()),'Tracking/security switches unchanged')
    module('Safety invariants',unchanged_check)
    module('Full regressions and dependency audit',b.all_regressions)
    deps=('Canonical business identity and editable grievance details','Retail declarations and private stock presentation','Four editable legal policies and cross-links','Safety invariants','Full regressions and dependency audit')
    module('Public build and render verification',build_check,deps)
    # Do not deploy incomplete legal/business declarations; preserve successful source modules locally and in Git.
    module('Public website publication',lambda:(run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Business identity and editable consumer policies'],timeout=1200), 'public deployment and smoke tests completed')[1],('Public build and render verification',))
    module('Live smoke and CAPTCHA verification',b.live_verify,('Public website publication',))
    def live_content():
        # curl only public HTML; no PII or credentials. Check actual content, not just HTTP status.
        for path,markers in [('/',[IDENTITY['legalName'],IDENTITY['gstin']]),('/contact/',[IDENTITY['legalName'],IDENTITY['email']]),('/tea/bakerlooms-ctc-250g/',['12 months from the date of packaging',IDENTITY['fssaiNumber']]),*[(f'/policies/{slug}/',[d['sections'][0]['heading'],d['sections'][-1]['heading']]) for slug,d in POLICIES.items()]]:
            body=html.unescape(run(['curl.exe','--disable','--fail','--silent','--show-error','--max-time','25','https://tea-website.bakerlooms.workers.dev'+path],show=False))
            check(all(m in body for m in markers),'Live content '+path)
    module('Live business and policy content',live_content,('Public website publication',))
    check(clean(),'Safe final boundary')
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds');summary='\n'.join(f'- {n}: {st} — {detail}' for n,(st,detail) in results.items())
    notes='\n\n## '+stamp+' - Business details and consumer policies\n\n'+GUIDE_TEXT+'\nActual batch outcomes:\n'+summary
    files={GUIDE:GUIDE_TEXT,JOURNALS[0]:text(JOURNALS[0]).rstrip()+notes,JOURNALS[1]:text(JOURNALS[1]).rstrip()+'\n\n## '+stamp+' - Business policy batch\n\n'+summary+'\n\nPrevent unlawful blanket exclusions: preserve mandatory remedies, allow reasonable alternative evidence and distinguish policy preference from statutory deadline. Missing named grievance officer/phone and legal review remain launch blockers.',JOURNALS[2]:text(JOURNALS[2]).rstrip()+'\n\n## Consumer policy and identity engineering\n\nUse one canonical editable identity source, dynamic contact details, product overrides only when necessary, separate public availability flag from private inventory quantity and store/payment gates. Review current statutory effective dates, legal consumer remedies, actual data-processing scope and retention; distinguish industry practice from law. Do not invent IDs, pricing, addresses, complaint officers, processing timelines or certifications. Retain accepted policy version and affirmative consent at checkout; review with local counsel. Publish related legal disclosures as one coherent public release; independently successful source modules remain available after isolated failure.'}
    files[SELF]=Path(__file__).read_text(encoding='utf-8-sig')
    c.transact('business policy documentation and actual outcomes',files,lambda:None,e);git('push',show=True);h.sync();check(clean(),'Final source clean');run([sys.executable,'-X','utf8','tools/bakerlooms-handoff.py']);h.verify_export()
    return results,git('rev-parse','--short','HEAD')

if __name__=='__main__':
    REPORT.write_text('Bakerlooms business and policy update '+datetime.now(timezone.utc).isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):results,rev=main()
        failed=[n for n,(s,_) in results.items() if s in ('FAIL','SKIP')];passed=sum(s=='PASS' for s,_ in results.values())
        print(('PARTIAL' if failed else 'SUCCESS')+f' — {passed} modules/checks passed; {len(failed)} failed/skipped; GitHub/handoff synced. Revision {rev}.')
        if failed:print('Needs attention: '+'; '.join(failed)+'. Report: '+str(REPORT))
        print('Pending launch: full address/phone, named grievance officer, regulatory and label review, approved price/HSN/shipping, media, privacy/retention checks, DNS/email, Cashfree and acceptance. Payments remain off.')
        sys.exit(2 if failed else 0)
    except (Exception,KeyboardInterrupt) as ex:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(ex).__name__+': '+str(ex)[:350]+'\n')
        print('FAILED — shared safety or synchronization error. Report: '+str(REPORT));sys.exit(1)
