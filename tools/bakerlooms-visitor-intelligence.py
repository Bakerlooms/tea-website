"""Private read-only first-party session and security intelligence. No third-party IDs joined."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json,re,html
ROOT=Path(__file__).resolve().parents[1]
IST=timezone(timedelta(hours=5,minutes=30))
UUID=re.compile(r'[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}')
BASE="visitor_intelligence_batches b, json_each(b.events_json) e"
EVENT="json_extract(e.value,'$.name')"
LABEL="json_extract(e.value,'$.label')"
VALUE="CAST(json_extract(e.value,'$.value') AS INTEGER)"
def interval(days,now=None):
    if days not in (1,7,30):raise ValueError('Invalid range')
    now=(now or datetime.now(timezone.utc)).astimezone(IST)
    d=now.replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=days-1)
    return d.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def condition(days):return "b.created_at>='"+interval(days)+"' AND b.expires_at>strftime('%Y-%m-%dT%H:%M:%fZ','now')"
def configs():return (json.loads((ROOT/'src/content/analytics/config.json').read_text(encoding='utf-8-sig')),json.loads((ROOT/'src/content/security/intelligence.json').read_text(encoding='utf-8-sig')))
def schema(query):return {r['name'] for r in query("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('visitor_intelligence_batches','security_events','intelligence_maintenance')")}
def e(s):return html.escape(str(s),quote=True)
def report(query,table,prefix,days=7):
    a,s=configs();out='<p>First-party consented measurement: '+('configured ON' if a.get('firstPartyEnabled') and a.get('enabled') else 'OFF')+'. Data is sampled, tab-based and client-reported; it does not identify people. No ordinary visitor IPs, GPS, raw URLs or account identifiers. District and public/private Wi-Fi are unknown. Missing network metadata is not evidence of abuse.</p>'
    out+=f'<form method="post" action="{prefix}visitor-intelligence"><label>Range (IST) <select name="days">'+''.join(f'<option value="{d}"'+(' selected' if d==days else '')+f'>{d} days</option>' for d in (1,7,30))+'</select></label><button>Apply</button></form>'
    if 'visitor_intelligence_batches' not in schema(query):return out+'<p>Database migration not installed.</p>'
    w=condition(days);v=f"{w} AND {EVENT}='page_view'"
    def block(title,sql):return '<h3>'+e(title)+'</h3>'+table(query(sql))
    out+=block('Session activity',f"SELECT COUNT(DISTINCT b.session_id) AS observed_tab_sessions,COUNT(*) AS recorded_batches,MIN(b.created_at) AS first_at,MAX(b.created_at) AS latest_at FROM visitor_intelligence_batches b WHERE {w}")
    out+=block('Engagement totals',f"SELECT COUNT(CASE WHEN {EVENT}='page_view' THEN 1 END) AS observed_page_views,ROUND(COALESCE(SUM(CASE WHEN {EVENT}='bl_page_engagement' THEN {VALUE} ELSE 0 END),0)/1000.0,1) AS foreground_seconds,COUNT(CASE WHEN {EVENT}='bl_article_read' THEN 1 END) AS estimated_article_reads FROM {BASE} WHERE {w}")
    out+=block('Average per observed tab session',f"SELECT ROUND(AVG(active_seconds),1) AS mean_foreground_seconds,ROUND(AVG(elapsed_seconds),1) AS mean_observed_elapsed_seconds FROM (SELECT b.session_id,SUM(CASE WHEN {EVENT}='bl_page_engagement' THEN {VALUE} ELSE 0 END)/1000.0 active_seconds,(julianday(MAX(b.created_at))-julianday(MIN(b.created_at)))*86400 elapsed_seconds FROM {BASE} WHERE {w} GROUP BY b.session_id)")
    # Use only page-view events for acquisition and device/network distributions, not repeated batches.
    for label,col,key in [('Country','edge_json','country'),('Region / state','edge_json','region'),('Approximate city','edge_json','city'),('Network organisation (ASN owner)','edge_json','network'),('ASN','edge_json','asn'),('Country and city postal estimate','edge_json','postal'),('HTTP protocol','edge_json','protocol'),('TLS version','edge_json','tls'),('Cloudflare data centre','edge_json','colo'),('Device','device_json','device'),('Operating system','device_json','os'),('Browser','device_json','browser'),('Screen','device_json','screen'),('Orientation','device_json','orientation'),('Connection type (when exposed)','device_json','connection'),('Effective network quality','device_json','quality'),('Data saver','device_json','saveData')]:
        field=f"COALESCE(NULLIF(CAST(json_extract(b.{col},'$.{key}') AS TEXT),''),'Unknown')"
        out+=block(label,f"SELECT {field} AS category,COUNT(*) AS page_views,COUNT(DISTINCT b.session_id) AS sessions FROM {BASE} WHERE {v} GROUP BY 1 ORDER BY 2 DESC LIMIT 20")
    out+=block('Network quality samples',f"SELECT ROUND(AVG(json_extract(b.device_json,'$.rtt')),1) AS browser_rtt_ms,ROUND(AVG(json_extract(b.device_json,'$.downlink')),1) AS browser_estimated_kbps,ROUND(AVG(json_extract(b.edge_json,'$.tcpRtt')),1) AS edge_tcp_rtt_ms,ROUND(AVG(json_extract(b.edge_json,'$.quicRtt')),1) AS edge_quic_rtt_ms FROM {BASE} WHERE {v}")
    out+=block('Acquisition',f"SELECT {LABEL} AS source,COUNT(*) AS page_views,COUNT(DISTINCT b.session_id) AS sessions FROM {BASE} WHERE {v} GROUP BY 1 ORDER BY 2 DESC LIMIT 30")
    out+=block('Page views and foreground engagement',f"SELECT b.page,COUNT(CASE WHEN {EVENT}='page_view' THEN 1 END) AS page_views,ROUND(SUM(CASE WHEN {EVENT}='bl_page_engagement' THEN {VALUE} ELSE 0 END)/1000.0,1) AS foreground_seconds FROM {BASE} WHERE {w} GROUP BY 1 ORDER BY 2 DESC LIMIT 100")
    for title,ev in [('Section foreground seconds','bl_section_engagement'),('Link categories','bl_link_click'),('Estimated article reads','bl_article_read'),('Animation stages (requires animation hooks)','bl_animation'),('Network changes','bl_network_change'),('Scroll milestones','bl_scroll_depth'),('Performance samples (not full Core Web Vitals)','bl_performance')]:
        dim=VALUE if ev=='bl_scroll_depth' else LABEL
        measure=f'ROUND(AVG({VALUE}),1) AS mean_sample' if ev=='bl_performance' else f'ROUND(SUM({VALUE})/1000.0,1) AS foreground_seconds' if ev=='bl_section_engagement' else 'COUNT(*) AS events'
        out+=block(title,f"SELECT b.page,{dim} AS category,{measure} FROM {BASE} WHERE {w} AND {EVENT}='{ev}' GROUP BY 1,2 ORDER BY 3 DESC LIMIT 100")
    out+='<p>Performance: navigation timings in ms; layout shift sample scaled by 1000; LCP and interaction latency are sampled approximations, not official Core Web Vitals. Network connection type may be unknown.</p>'
    rows=query(f"SELECT b.session_id,MIN(b.created_at) AS first_at,MAX(b.created_at) AS latest_at,COUNT(CASE WHEN {EVENT}='page_view' THEN 1 END) AS page_views,ROUND(SUM(CASE WHEN {EVENT}='bl_page_engagement' THEN {VALUE} ELSE 0 END)/1000.0,1) AS foreground_seconds FROM {BASE} WHERE {w} GROUP BY 1 ORDER BY 3 DESC LIMIT 100")
    out+='<h3>Recent observed sessions (up to 100)</h3>'+table(rows)
    out+=f'<form method="post" action="{prefix}visitor-intelligence/session"><label>Session reference <input name="session" maxlength="36" required></label><button>Open session timeline</button></form>'
    return out

def timeline(query,table,session):
    if not UUID.fullmatch(session):raise ValueError('Invalid session reference')
    w=f"b.session_id='{session}' AND b.expires_at>strftime('%Y-%m-%dT%H:%M:%fZ','now')"
    rows=query(f"SELECT b.created_at AS observed_at,b.page,{EVENT} AS event,{LABEL} AS category,{VALUE} AS value FROM {BASE} WHERE {w} ORDER BY b.created_at LIMIT 1000")
    return '<p>Observed event order; timestamps are server receipt times (IST). Delivery may be incomplete. No IPs or personal customer information.</p>'+table(rows)

def security(query,table):
    a,s=configs();out='<h3>Security event records</h3><p>Configured: '+('ON' if s.get('enabled') else 'OFF')+'; restricted raw IP retention: '+('enabled' if s.get('retainRawIp') else 'disabled')+'. Only selected rejected API requests; not a complete visitor log, not proof of malicious intent. Full IP is displayed only while its approved window is current.</p>'
    tables=schema(query)
    if 'security_events' not in tables:return out+'<p>Schema not installed.</p>'
    if 'intelligence_maintenance' in tables:out+='<h3>Scheduled expiry heartbeat</h3>'+table(query("SELECT job,last_success AS last_success_at FROM intelligence_maintenance"))
    where="expires_at>strftime('%Y-%m-%dT%H:%M:%fZ','now')"
    out+='<h3>Events by reason</h3>'+table(query('SELECT kind,COUNT(*) AS events FROM security_events WHERE '+where+' GROUP BY kind ORDER BY events DESC'))
    out+='<h3>Latest 100 restricted records</h3>'+table(query("SELECT event_id,created_at,route,kind,http_status,CASE WHEN created_at>strftime('%Y-%m-%dT%H:%M:%fZ','now','-30 days') THEN raw_ip ELSE NULL END AS raw_ip,substr(network_key,1,16) AS network_reference,city,region,country,asn,network,ray FROM security_events WHERE "+where+' ORDER BY created_at DESC LIMIT 100'))
    return out
