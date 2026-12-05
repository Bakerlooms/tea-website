// Bounded first-party measurement. No fingerprints, raw IP, exact GPS, referrer URL or form values.
import {publicPage} from './analytics-events.mjs';
export const UUID=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
export const SOURCES=['direct_or_unknown','internal','google','bing','yahoo','duckduckgo','chatgpt','other_ai','gemini','claude','perplexity','copilot','social_referral','social_campaign','facebook','instagram','whatsapp','youtube','linkedin','pinterest','reddit','qr','other_referral'];
const LINKS=['external','contact','bulk_order','cart','catalogue','product','articles','article','other_internal'];
const PERFORMANCE=['ttfb','fcp','lcp_sample','layout_shift_sample','interaction_latency_sample','navigation_load','resource_error'];
const ANIMATION=['start','intro_complete','scroll_start','25','50','75','100','reveal','skip','reduced_motion','error','stall'];
const one=(v,a)=>a.includes(v)?v:'unknown';
const integer=(v,max)=>Number.isFinite(v)&&v>=0&&v<=max?Math.round(v):null;
export function deviceSnapshot(n={},w={}){
 const ua=String(n.userAgent||'');const p=String(n.userAgentData?.platform||'')+' '+ua;
 const os=/Android/i.test(p)?'Android':/iPhone|iPad|iPod/i.test(p)?'iOS':/Windows/i.test(p)?'Windows':/CrOS/i.test(p)?'ChromeOS':/Mac/i.test(p)?'macOS':/Linux/i.test(p)?'Linux':'unknown';
 const browser=/Edg\//i.test(ua)?'Edge':/Firefox|FxiOS/i.test(ua)?'Firefox':/OPR\/|Opera/i.test(ua)?'Opera':/Chrome|CriOS/i.test(ua)?'Chrome':/Safari/i.test(ua)?'Safari':'unknown';
 const device=/iPad|Tablet/i.test(ua)||(/Android/i.test(ua)&&!/Mobile/i.test(ua))?'tablet':n.userAgentData?.mobile===true||/Mobile|iPhone|iPod/i.test(ua)?'mobile':ua?'desktop':'unknown';
 const c=n.connection||n.mozConnection||n.webkitConnection||{};
 const sw=integer(w.screen?.width,10000),sh=integer(w.screen?.height,10000);
 return {device,os,browser,screen:sw&&sh?`${sw}x${sh}`:'unknown',orientation:sw&&sh?(sw>sh?'landscape':'portrait'):'unknown',connection:one(c.type,['cellular','wifi','ethernet','bluetooth','wimax','other','none']),quality:one(c.effectiveType,['slow-2g','2g','3g','4g']),rtt:integer(c.rtt,60000),downlink:integer(Number.isFinite(c.downlink)?c.downlink*1000:NaN,1000000),saveData:typeof c.saveData==='boolean'?(c.saveData?'yes':'no'):'unknown'};
}
export function normalizeDevice(d={}){
 if(!d||typeof d!=='object'||Array.isArray(d))d={};
 return {device:one(d.device,['mobile','tablet','desktop']),os:one(d.os,['Android','iOS','Windows','ChromeOS','macOS','Linux']),browser:one(d.browser,['Edge','Firefox','Opera','Chrome','Safari']),screen:typeof d.screen==='string'&&/^[1-9]\d{0,3}x[1-9]\d{0,3}$/.test(d.screen)?d.screen:'unknown',orientation:one(d.orientation,['portrait','landscape']),connection:one(d.connection,['cellular','wifi','ethernet','bluetooth','wimax','other','none']),quality:one(d.quality,['slow-2g','2g','3g','4g']),rtt:integer(d.rtt,60000),downlink:integer(d.downlink,1000000),saveData:one(d.saveData,['yes','no'])};
}
export function normalizeEvent(e){
 if(!e||typeof e!=='object'||Array.isArray(e))return null;
 const p=e.params||{};let label='',value=1;
 switch(e.name){
  case 'page_view':label=one(p.bl_source,SOURCES);break;
  case 'bl_page_engagement':value=integer(p.bl_duration_ms,60000);break;
  case 'bl_section_engagement':if(!/^section_(?:[1-9]|1\d|20)$/.test(p.bl_section||''))return null;label=p.bl_section;value=integer(p.bl_duration_ms,60000);break;
  case 'bl_scroll_depth':if(![25,50,75,90,100].includes(p.bl_depth))return null;value=p.bl_depth;break;
  case 'bl_article_read':break;
  case 'bl_link_click':if(!LINKS.includes(p.bl_link_category))return null;label=p.bl_link_category;break;
  case 'bl_network_change':label=one(p.bl_connection,['cellular','wifi','ethernet','bluetooth','wimax','other','none']);break;
  case 'bl_performance':if(!PERFORMANCE.includes(p.bl_metric))return null;label=p.bl_metric;value=integer(p.bl_value,600000);break;
  case 'bl_animation':if(!ANIMATION.includes(p.bl_stage))return null;label=p.bl_stage;break;
  default:return null;
 }
 if(value===null)return null;return {name:e.name,label,value};
}
export function normalizeBatch(b,allowedPages){
 if(!b||typeof b!=='object'||Array.isArray(b)||b.consent!==true||typeof b.id!=='string'||!UUID.test(b.id)||typeof b.session!=='string'||!UUID.test(b.session)||!publicPage(b.page)||!allowedPages.has(b.page)||!Array.isArray(b.events)||b.events.length<1||b.events.length>16)return null;
 const events=b.events.map(normalizeEvent);if(events.some(x=>!x))return null;
 return {id:b.id,session:b.session,page:b.page,device:normalizeDevice(b.device),events};
}

// Recognize only fixed known host categories; no referring URL is retained.
export function detailedSource(ref,fallback){
 if(!['other_ai','social_referral','other_referral'].includes(fallback))return fallback;
 try{const host=new URL(ref).hostname.toLowerCase(),match=d=>host===d||host.endsWith('.'+d);
 for(const [d,label] of [['gemini.google.com','gemini'],['claude.ai','claude'],['perplexity.ai','perplexity'],['copilot.microsoft.com','copilot'],['duckduckgo.com','duckduckgo'],['facebook.com','facebook'],['instagram.com','instagram'],['whatsapp.com','whatsapp'],['youtube.com','youtube'],['linkedin.com','linkedin'],['pinterest.com','pinterest'],['reddit.com','reddit']])if(match(d))return label;
 }catch{}return fallback;
}
