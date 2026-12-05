"""Local-only aggregate GA4 reports. No credentials or report rows enter Git or logs."""
from pathlib import Path
import json, re, html
from datetime import datetime, timedelta, timezone

ROOT=Path(__file__).resolve().parent.parent
PROFILE=Path.home()/'Bakerlooms-private-config'/'analytics-reporting.json'
IST=timezone(timedelta(hours=5,minutes=30))
SCOPE='https://www.googleapis.com/auth/analytics.readonly'

def outside_repo(p):
    p=Path(p).expanduser().resolve()
    if p==ROOT or ROOT in p.parents: raise ValueError('Keep analytics credentials outside the repository.')
    return p

def load_profile():
    if not PROFILE.is_file(): return None
    p=json.loads(PROFILE.read_text(encoding='utf-8-sig'))
    if not re.fullmatch(r'[1-9]\d{3,15}',str(p.get('property_id',''))):raise ValueError('Invalid GA4 property ID.')
    credential=outside_repo(p['credential_path'])
    if not credential.is_file():raise ValueError('Credential file unavailable.')
    return str(p['property_id']),credential

def open_client(path):
    # Only service-account JSON is accepted, never executable/external-account credentials.
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if data.get('type')!='service_account' or data.get('token_uri')!='https://oauth2.googleapis.com/token':raise ValueError('Expected standard Google service-account credentials.')
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    credentials=service_account.Credentials.from_service_account_info(data,scopes=[SCOPE])
    return AuthorizedSession(credentials,refresh_timeout=15)

# Each report is fixed; never accept arbitrary API fields or URLs from browser input.
REPORTS=(
 ('Audience overview',(),('activeUsers','sessions','screenPageViews','averageSessionDuration','userEngagementDuration'),None),

 ('Daily audience (IST)',('date',),('activeUsers','newUsers','sessions','screenPageViews'),None),
 ('New and returning',('newVsReturning',),('activeUsers','sessions'),None),
 ('Engagement and bounce',(),('engagedSessions','engagementRate','bounceRate','screenPageViewsPerSession'),None),
 ('Landing pages',('landingPage',),('sessions','engagedSessions'),None),
 ('Operating system and version',('operatingSystem','operatingSystemVersion'),('sessions',),None),
 ('Browser and version',('browser',),('sessions',),None),
 ('Device model (where available)',('mobileDeviceModel',),('sessions',),None),
 ('Language',('language',),('sessions',),None),
 ('Country and region',('country','region'),('sessions','activeUsers'),None),
 ('Hour of day (property IST)',('hour',),('sessions',),None),
 ('Devices',('deviceCategory',),('activeUsers','sessions'),None),
 ('Browsers',('browser',),('sessions',),None),
 ('Operating systems',('operatingSystem',),('sessions',),None),
 ('Screen resolution',('screenResolution',),('sessions',),None),
 ('Approximate geography',('country','region','city'),('sessions',),None),
 ('Acquisition (categorized page views)',('customEvent:bl_source',),('eventCount',),'page_view'),
 ('Page engagement (sampled milliseconds)',('customEvent:bl_page',),('customEvent:bl_duration_ms','eventCount'),'bl_page_engagement'),
 ('Section engagement (sampled milliseconds)',('customEvent:bl_page','customEvent:bl_section'),('customEvent:bl_duration_ms','eventCount'),'bl_section_engagement'),
 ('Estimated article reads',('customEvent:bl_page',),('eventCount',),'bl_article_read'),
 ('Link clicks by category',('customEvent:bl_link_category','customEvent:bl_article'),('eventCount',),'bl_link_click'),
 ('Scroll-depth events',('customEvent:bl_page','customEvent:bl_depth'),('eventCount',),'bl_scroll_depth'),
)

def payload(days,dims,metrics,event,now=None):
    if days not in (7,30,90):raise ValueError('Invalid date range')
    today=(now or datetime.now(IST)).astimezone(IST).date()
    p={'dateRanges':[{'startDate':(today-timedelta(days=days-1)).isoformat(),'endDate':today.isoformat()}], 'dimensions':[{'name':x} for x in dims], 'metrics':[{'name':x} for x in metrics], 'limit':'100','returnPropertyQuota':False}
    if event:p['dimensionFilter']={'filter':{'fieldName':'eventName','stringFilter':{'matchType':'EXACT','value':event,'caseSensitive':True}}}
    if dims:p['orderBys']=[{'metric':{'metricName':metrics[0]},'desc':True}]
    return p

def fetch_report(client,property_id,body):
    if not re.fullmatch(r'[1-9]\d{3,15}',property_id):raise ValueError('Invalid property ID')
    r=client.post('https://analyticsdata.googleapis.com/v1beta/properties/'+property_id+':runReport',json=body,timeout=20,allow_redirects=False)
    if r.status_code!=200:return None,'Google Data API HTTP '+str(r.status_code)
    data=r.json()
    if not isinstance(data,dict):return None,'Unexpected provider response'
    return data,None

def render_report(title,dims,metrics,data,error):
    e=lambda s:html.escape(str(s),quote=True)
    out='<h3>'+e(title)+'</h3>'
    if error:return out+'<p>'+e(error)+'. Check access or register the required custom definitions.</p>'
    rows=data.get('rows',[])
    if not rows:return out+'<p>No rows returned for this range. This is not proof of zero traffic.</p>'
    names=[x.replace('customEvent:','') for x in (*dims,*metrics)]
    out+='<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in names)+'</tr></thead><tbody>'
    for row in rows[:100]:
        vals=[x.get('value','') for x in row.get('dimensionValues',[])+row.get('metricValues',[])]
        if len(vals)!=len(names):continue
        out+='<tr>'+''.join('<td>'+e(v)+'</td>' for v in vals)+'</tr>'
    out+='</tbody></table></div>'
    meta=data.get('metadata',{})
    if meta.get('subjectToThresholding') or meta.get('dataLossFromOtherRow'):out+='<p>Provider reports thresholding or aggregated data loss.</p>'
    if int(data.get('rowCount',len(rows)))>100:out+='<p>Top 100 rows shown; not all categories are included.</p>'
    return out

LINKS='<p><a href="https://analytics.google.com/">Google Analytics</a> · <a href="https://clarity.microsoft.com/">Clarity heatmaps and recordings</a> · <a href="https://search.google.com/search-console/">Search Console</a> · <a href="https://www.bing.com/webmasters/">Bing Webmaster Tools</a></p>'

def page(prefix,days=None):
    config=json.loads((ROOT/'src/content/analytics/config.json').read_text(encoding='utf-8-sig'))
    intro='<p>GA4 collection: '+('enabled' if config.get('enabled') and config.get('ga4Enabled') and config.get('ga4MeasurementId') else 'disabled')+'; Clarity collection: '+('enabled' if config.get('enabled') and config.get('clarityEnabled') and config.get('clarityProjectId') else 'disabled')+'.</p>'+LINKS+'<p>Reports use consent-limited provider data; duration is estimated, click intent is not a verified enquiry or payment. Individual session replay remains in Clarity. Set GA4 property timezone to India (IST).</p>'
    try:profile=load_profile()
    except Exception:return intro+'<p>Reporting profile invalid or unavailable. See docs/ANALYTICS_SETUP.md.</p>'
    if not profile:return intro+'<p>Read-only reporting not configured. See docs/ANALYTICS_SETUP.md. No traffic values are fabricated.</p>'
    intro+='<form method="post" action="'+prefix+'analytics"><label>Range <select name="days">'+''.join(f'<option value="{n}"'+(' selected' if n==days else '')+f'>{n} days</option>' for n in (7,30,90))+'</select></label><button>Load reports</button></form>'
    if days is None:return intro
    if days not in (7,30,90):raise ValueError('Invalid date range')
    try:client=open_client(profile[1])
    except Exception:return intro+'<p>Read-only Google authentication unavailable. Check private configuration and optional Google Auth installation.</p>'
    result=intro
    try:
        for title,dims,metrics,event in REPORTS:
            try:
                data,error=fetch_report(client,profile[0],payload(days,dims,metrics,event))
                result+=render_report(title,dims,metrics,data,error)
                if error and any(x in error for x in ('HTTP 401','HTTP 403','HTTP 429')):break
            except Exception:result+='<p>Provider report unavailable. Retry later or use Google Analytics directly.</p>';break
    finally:client.close()
    return result
