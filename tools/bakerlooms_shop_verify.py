"""Non-mutating HTTP smoke checks. No payment orders or customer data are submitted."""
import json

def verify_shop(base, request, check):
    status,html=request(base,'/cart/')
    check(status==200 and 'cart-items' in html and 'quote-form' in html,'Persistent cart page')
    headers={'Content-Type':'application/json','Origin':base,'Accept':'application/json'}
    def post(route,data,h=headers):
        status,body=request(base,route,'POST',json.dumps(data).encode(),h)
        return status,json.loads(body)
    status,body=post('/api/shop/quote',{'items':[],'pincode':'695101'})
    check(status in (409,422) and body.get('ok') is False,'Empty quote rejected')
    status,body=post('/api/shop/quote',{'items':[{'slug':'invalid-product','qty':1}],'pincode':'695101'})
    check(status in (409,422) and body.get('ok') is False,'Unknown product rejected')
    status,body=post('/api/shop/quote',{'items':[{'slug':'bakerlooms-ctc-5kg-bulk','qty':1,'bulkPackagingAcknowledged':True}],'pincode':'695101'})
    check(status in (409,422) and body.get('ok') is False,'Retired SKU cannot be quoted')
    status,body=post('/api/shop/quote',{},dict(headers,Origin='https://example.invalid'))
    check(status==403 and body.get('ok') is False,'Cross-origin quote rejected')
    status,body=post('/api/shop/quote',None)
    check(status==400 and body.get('ok') is False,'Non-object quote rejected')
    status,body=post('/api/shop/checkout',{})
    check(status in (422,503) and body.get('ok') is False,'Unapproved payment creation rejected')
    status,body=post('/api/shop/status',{'token':'not-a-valid-token'})
    check(status==422 and body.get('ok') is False,'Invalid status token rejected')
    status,body=post('/api/payments/razorpay',{'event':'payment.captured'})
    check(status in (401,503) and body.get('ok') is False,'Unsigned payment webhook rejected')
