import {validMeasurementId,readConsent,writeConsent,CONSENT_KEY} from './analytics-core.mjs';
import {publicPage,validClarityId,attachEngagement,safeSource} from './analytics-events.mjs';
export function mountAnalytics(root){
  if(!root||root.dataset.mounted)return;
  root.dataset.mounted='yes';
  const id=root.dataset.measurement||'', clarityId=root.dataset.clarity||'';
  const ga=validMeasurementId(id), clarity=validClarityId(clarityId);
  const panel=document.getElementById('bl-analytics-choice');
  const page=publicPage(location.pathname,location.search,location.hash);
  let choice='unset', started=false, clarityStarted=false, stop=()=>{};
  try{choice=readConsent(localStorage);}catch{}
  function allowed(){return choice==='allow';}
  function start(){
    if(started||!allowed()||!page||(!ga&&!clarity))return;
    started=true;
    const w=window;
    if(ga){
      w.dataLayer=w.dataLayer||[];w.gtag=function(){w.dataLayer.push(arguments);};
      w.gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
      w.gtag('consent','update',{analytics_storage:'granted'});
      w.gtag('js',new Date());
      const pageUrl=location.origin+page;
      w.gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:pageUrl,page_referrer:''});
      const emit=(event,params)=>{if(allowed())w.gtag('event',event,{...params,bl_page:page,page_location:pageUrl,page_referrer:''});};
      emit('page_view',{bl_source:safeSource(document.referrer,location.hostname,location.search)});
      const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(id);script.referrerPolicy='no-referrer';document.head.append(script);
      stop=attachEngagement({page,emit,allowed});
    }
    // Clarity records page URLs; exclude ALL query/fragment-bearing URLs and sensitive routes.
    if(clarity&&!location.search&&!location.hash){
      clarityStarted=true;
      w.clarity=w.clarity||function(){(w.clarity.q=w.clarity.q||[]).push(arguments);};
      w.clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'granted'});
      const s=document.createElement('script');s.async=true;s.src='https://www.clarity.ms/tag/'+encodeURIComponent(clarityId);s.referrerPolicy='no-referrer';document.head.append(s);
    }
  }
  function deny(reload){
    choice='deny';stop();
    if(ga&&started){window['ga-disable-'+id]=true;window.gtag?.('consent','update',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});}
    if(clarityStarted)window.clarity?.('consentv2',{ad_Storage:'denied',analytics_Storage:'denied'});
    if(reload&&(started||clarityStarted))location.reload();
  }
  if(panel)panel.hidden=choice!=='unset';
  if(allowed())start();
  document.getElementById('bl-analytics-settings')?.addEventListener('click',()=>{if(panel)panel.hidden=!panel.hidden;});
  document.getElementById('bl-analytics-allow')?.addEventListener('click',()=>{
    let saved=false;try{saved=writeConsent(localStorage,'allow');}catch{}
    if(!saved)return;choice='allow';if(panel)panel.hidden=true;start();
  });
  document.getElementById('bl-analytics-deny')?.addEventListener('click',()=>{
    let saved=false;try{saved=writeConsent(localStorage,'deny');}catch{}
    if(panel)panel.hidden=saved;deny(saved);
    if(!saved){if(panel)panel.hidden=false;window.alert('Your privacy choice could not be saved. Analytics events have been stopped on this page; check browser storage before continuing.');}
  });
  window.addEventListener('storage',e=>{if(e.key===CONSENT_KEY||e.key===null){let v='unset';try{v=readConsent(localStorage);}catch{}if(v!=='allow'&&allowed())deny(true);}});
}
