// Public article metadata helpers. No network, customer data or arbitrary HTML.
export function topics(value){
  if(typeof value!=='string')return [];
  const seen=new Set(), result=[];
  for(const v of value.split(',').slice(0,30)){
    const name=v.trim().replace(/\s+/g,' ');
    if(!name||name.length>50||/[\u0000-\u001f\u007f]/.test(name))continue;
    const key=name.toLowerCase(); if(seen.has(key))continue;
    seen.add(key);result.push(name);if(result.length===10)break;
  }
  return result;
}
export function category(value){return topics(value)[0]||'';}
export function coverPath(value,alt){
  if(typeof value!=='string'||typeof alt!=='string'||!alt.trim())return null;
  return /^\/images\/articles\/[a-zA-Z0-9][a-zA-Z0-9_.-]{0,159}\.(?:avif|webp|png|jpe?g)$/i.test(value)&&!value.includes('..')?value:null;
}
export function relatedArticles(entry,all){
  const own=new Set(topics(entry.data.tags).map(x=>x.toLowerCase()));
  const cat=category(entry.data.category).toLowerCase();
  return all.filter(x=>x.id!==entry.id&&x.data.published===true).map(x=>({entry:x,score:(cat&&category(x.data.category).toLowerCase()===cat?3:0)+topics(x.data.tags).filter(t=>own.has(t.toLowerCase())).length})).sort((a,b)=>b.score-a.score||(b.entry.data.date?.getTime()||0)-(a.entry.data.date?.getTime()||0)||a.entry.id.localeCompare(b.entry.id)).slice(0,3).map(x=>x.entry);
}
export function jsonLd(value){return JSON.stringify(value).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029');}
// Accept only safe public HTTPS citations; omit empty or malformed CMS rows.
export function articleSources(value){
  if(!Array.isArray(value))return [];
  const out=[],seen=new Set();
  for(const row of value.slice(0,50)){
    if(typeof row?.label!=='string'||typeof row?.url!=='string')continue;
    const label=row.label.trim(),raw=row.url.trim();
    if(!label||label.length>200||raw.length>2048||/[\u0000-\u001f\u007f]/.test(label+raw))continue;
    try{const u=new URL(raw);if(u.protocol!=='https:'||u.username||u.password||!u.hostname.includes('.')||seen.has(u.href))continue;seen.add(u.href);out.push({label,url:u.href});}catch{}
  }
  return out;
}
export function articleData(entry,canonical,image){
  const d=entry.data;
  const data={'@context':'https://schema.org','@type':'BlogPosting',headline:d.title,mainEntityOfPage:canonical,url:canonical};
  if(d.summary||d.subtitle)data.description=d.summary||d.subtitle;
  if(d.date instanceof Date&&Number.isFinite(d.date.getTime()))data.datePublished=d.date.toISOString().slice(0,10);
  if(typeof d.author==='string'&&d.author.trim())data.author={'@type':'Person',name:d.author.trim()};
  if(image)data.image=[image];
  const sources=articleSources(d.sources);if(sources.length)data.citation=sources.map(s=>s.url);
  if(category(d.category))data.articleSection=category(d.category);
  if(topics(d.tags).length)data.keywords=topics(d.tags).join(', ');
  return data;
}
