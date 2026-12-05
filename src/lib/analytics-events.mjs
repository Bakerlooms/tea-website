import {pageKey, sourceCategory} from './analytics-core.mjs';
export function publicPage(path, search='', hash='') {
  const page=pageKey(path);
  if (!page || hash || ['/contact/','/bulk-order/','/cart/','/contact/sent/'].includes(page)) return null;
  if (search && !/^\?utm_medium=(qr|social|social-media)$/.test(search)) return null;
  return page;
}
export function validClarityId(id) { return typeof id==='string' && /^[a-z0-9]{6,20}$/i.test(id); }
export function linkCategory(href, origin) {
  try {
    const u=new URL(href,origin);
    if (!['http:','https:'].includes(u.protocol) || u.username || u.password) return null;
    if (u.origin!==origin) return 'external';
    const p=pageKey(u.pathname);
    if (!p) return null;
    if (p==='/contact/') return 'contact';
    if (p==='/bulk-order/') return 'bulk_order';
    if (p==='/cart/') return 'cart';
    if (p==='/tea/') return 'catalogue';
    if (p.startsWith('/tea/')) return 'product';
    if (p==='/articles/') return 'articles';
    if (p.startsWith('/articles/')) return 'article';
    return 'other_internal';
  } catch { return null; }
}
export function dominantSection(rects, height) {
  if (!(height>0)) return null;
  let best=null, score=0;
  for (const r of rects.slice(0,20)) {
    const visible=Math.max(0,Math.min(r.bottom,height)-Math.max(r.top,0));
    if (visible>=Math.min(height,Math.max(0,r.bottom-r.top))*0.5 && visible>score) {best=r.id;score=visible;}
  }
  return best;
}
export function boundedDelta(now, previous, visible) {
  const elapsed=now-previous;
  return visible && Number.isFinite(elapsed) && elapsed>0 ? Math.min(2000,elapsed) : 0;
}
export function depthPercent(scroll, height, total) {
  return total>0 ? Math.max(0,Math.min(100,Math.round((scroll+height)/total*100))) : 0;
}
// No custom identifiers, raw URLs, form values, link text or referrer strings are emitted.
export function attachEngagement({win=window, doc=document, page, emit, allowed}) {
  const sections=[...doc.querySelectorAll('main section')].slice(0,20);
  let last=win.performance.now(), total=0, pending=0, sectionMs=new Map(), maxDepth=0, sentDepth=0, read=false;
  const article=page.startsWith('/articles/')&&page!=='/articles/';
  function sample() {
    const now=win.performance.now(), active=allowed()&&doc.visibilityState==='visible'&&doc.hasFocus();
    const dt=boundedDelta(now,last,active);last=now;
    if (!dt) return;
    total+=dt;pending+=dt;
    const section=dominantSection(sections.map((el,i)=>{const r=el.getBoundingClientRect();return {id:'section_'+(i+1),top:r.top,bottom:r.bottom};}),win.innerHeight);
    if(section) sectionMs.set(section,(sectionMs.get(section)||0)+dt);
    maxDepth=Math.max(maxDepth,depthPercent(win.scrollY,win.innerHeight,doc.documentElement.scrollHeight));
    for(const threshold of [25,50,75,90]) if(maxDepth>=threshold&&sentDepth<threshold){emit('bl_scroll_depth',{bl_depth:threshold});sentDepth=threshold;}
    if(article&&!read&&total>=30000&&maxDepth>=50){emit('bl_article_read',{});read=true;}
    if(pending>=15000)flush();
  }
  function flush(){
    if(!allowed()){pending=0;sectionMs.clear();return;}
    if(pending>=1){emit('bl_page_engagement',{bl_duration_ms:Math.round(pending)});pending=0;}
    for(const [section,ms] of sectionMs) if(ms>=1)emit('bl_section_engagement',{bl_section:section,bl_duration_ms:Math.round(ms)});
    sectionMs.clear();
  }
  const timer=win.setInterval(sample,1000);
  const transition=()=>{last=win.performance.now();if(doc.visibilityState!=='visible'||!doc.hasFocus())flush();};
  doc.addEventListener('visibilitychange',transition);win.addEventListener('blur',transition);win.addEventListener('focus',transition);
  win.addEventListener('pagehide',flush);
  function click(e){
    if(!allowed()||!e.isTrusted)return;
    const a=e.target?.closest?.('a[href]'); if(!a)return;
    const category=linkCategory(a.getAttribute('href'),win.location.origin);
    if(category)emit('bl_link_click',{bl_link_category:category,bl_article:article?'yes':'no'});
  }
  doc.addEventListener('click',click,true);
  return ()=>{win.clearInterval(timer);doc.removeEventListener('visibilitychange',transition);win.removeEventListener('blur',transition);win.removeEventListener('focus',transition);win.removeEventListener('pagehide',flush);doc.removeEventListener('click',click,true);pending=0;sectionMs.clear();};
}
export function safeSource(ref, host, search) { return sourceCategory(ref,host,search); }

// A provider may collect automatic metadata in addition to our custom parameters.
// Permit empty referrers, origin-only external referrers, and approved internal public pages.
export function tagSafeReferrer(ref,origin){
  if(!ref)return true;
  try{
    const u=new URL(ref);
    if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.search||u.hash)return false;
    return u.origin===origin ? Boolean(publicPage(u.pathname)) : u.pathname==='/';
  }catch{return false;}
}
