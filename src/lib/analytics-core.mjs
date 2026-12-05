// Pure helpers: no network, no browser identifiers, no raw query or referrer storage.
export const CONSENT_KEY = 'bakerlooms_analytics_consent_v3';
export function validMeasurementId(value) { return typeof value === 'string' && /^G-[A-Z0-9]{5,20}$/.test(value); }
export function readConsent(storage) { try { const v=storage.getItem(CONSENT_KEY); return v==='allow'||v==='deny'?v:'unset'; } catch { return 'unset'; } }
export function writeConsent(storage, value) { if(value!=='allow'&&value!=='deny')return false; try { storage.setItem(CONSENT_KEY,value);return true; }catch{return false;} }
export function pageKey(path) {
  if (typeof path!=='string') return null;
  const fixed=['/','/tea/','/about/','/contact/','/bulk-order/','/articles/','/cart/','/contact/sent/','/policies/','/policies/privacy/','/policies/refunds/','/policies/shipping/','/policies/terms/'];
  if(fixed.includes(path))return path;
  if(/^\/(tea|articles)\/[a-z0-9][a-z0-9-]{0,100}\/$/.test(path))return path;
  return null;
}
export function sourceCategory(referrer, ownHost, search='') {
  // Only explicitly approved source labels are forwarded; never arbitrary UTM strings.
  const q=new URLSearchParams(search); const medium=(q.get('utm_medium')||'').toLowerCase();
  if(medium==='qr')return 'qr';
  if(['social','social-media'].includes(medium))return 'social_campaign';
  if(!referrer)return 'direct_or_unknown';
  let host;try{host=new URL(referrer).hostname.toLowerCase();}catch{return 'other_referral';}
  const match=(d)=>host===d||host.endsWith('.'+d);
  if(host===ownHost||match('bakerlooms.com')||match('tea-website.bakerlooms.workers.dev'))return 'internal';
  if(/^((www|search)\.)?google\.(com|co\.in|co\.uk|de|fr|ca|com\.au)$/.test(host))return 'google';
  if(match('bing.com'))return 'bing'; if(match('yahoo.com'))return 'yahoo'; if(match('duckduckgo.com'))return 'duckduckgo';
  if(match('chatgpt.com')||match('chat.openai.com'))return 'chatgpt';
  if(match('perplexity.ai')||match('claude.ai')||match('gemini.google.com')||match('copilot.microsoft.com'))return 'other_ai';
  if(['facebook.com','instagram.com','linkedin.com','youtube.com','x.com','twitter.com','t.co','reddit.com','pinterest.com'].some(match))return 'social_referral';
  return 'other_referral';
}
