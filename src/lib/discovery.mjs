// Public entity graph only. Never import commerce storage or owner data here.
export const origin='https://bakerlooms.com';
export function canonical(path){const u=new URL(path,origin);if(u.origin!==origin||u.search||u.hash)throw Error('Invalid public canonical');return u.href;}
export function imageURL(path){if(typeof path!=='string'||!/^\/(?:images|_astro)\/[A-Za-z0-9_./-]+\.(?:png|jpe?g|webp|avif|svg)$/i.test(path)||path.includes('..')||path.includes('//'))return undefined;return canonical(path);}
export function entityGraph(s){
 const id=origin+'/#organization', brand=origin+'/#brand', website=origin+'/#website';
 const org={'@type':'Organization','@id':id,name:s.tradeName,legalName:s.legalName||undefined,url:origin+'/',brand:{'@id':brand}};
 if(s.email)org.contactPoint={'@type':'ContactPoint',contactType:'customer support',email:s.email,...(s.phone?{telephone:s.phone}:{})};
 if(s.addressLine1&&s.city&&s.country)org.address={'@type':'PostalAddress',streetAddress:[s.addressLine1,s.addressLine2].filter(Boolean).join(', '),addressLocality:s.city,addressRegion:s.state,postalCode:s.postcode,addressCountry:s.country==='India'?'IN':s.country};
 const social=(s.socialLinks||[]).map(x=>x.url).filter(x=>{try{return new URL(x).protocol==='https:';}catch{return false;}});if(social.length)org.sameAs=[...new Set(social)];
 return {'@context':'https://schema.org','@graph':[org,{'@type':'Brand','@id':brand,name:s.tradeName},{'@type':'WebSite','@id':website,url:origin+'/',name:s.siteName,publisher:{'@id':id},inLanguage:'en'}]};
}
export function pageGraph(url,title,description){return {'@context':'https://schema.org','@type':'WebPage','@id':url+'#webpage',url,name:title,description,isPartOf:{'@id':origin+'/#website'},inLanguage:'en'};}
export function breadcrumbs(items){return {'@context':'https://schema.org','@type':'BreadcrumbList',itemListElement:items.map(([name,path],i)=>({'@type':'ListItem',position:i+1,name,item:canonical(path)}))};}
export function productData(p){
 const url=canonical(`/tea/${p.slug}/`);const images=[p.image,...(p.gallery||[]).map(x=>x.asset)].map(imageURL).filter(Boolean);
 const data={'@context':'https://schema.org','@type':'Product','@id':url+'#product',url,name:p.name,sku:p.sku,description:p.shortDescription,brand:{'@type':'Brand','@id':origin+'/#brand',name:p.brand},...(images.length?{image:[...new Set(images)]}:{})};
 if(p.weightGrams>0)data.weight={'@type':'QuantitativeValue',value:p.weightGrams,unitCode:'GRM'};
 if(p.countryOfOrigin)data.countryOfOrigin={'@type':'Country',name:p.countryOfOrigin};
 const facts=[...(p.specifications||[]).map(x=>[x.label,x.value]),['Ingredients',p.ingredients],['Storage',p.storageInstructions],['Shelf life',p.shelfLife],['Tasting notes',p.tastingNotes],['Best for',p.bestFor],['Brewing instructions',p.brewingInstructions]];
 data.additionalProperty=facts.filter(([k,v])=>k&&typeof v==='string'&&v.trim()).map(([name,value])=>({'@type':'PropertyValue',name,value}));
 // No Offer until live inventory, checkout, price and merchant publication are separately accepted.
 return data;
}
export function jsonLd(data){return JSON.stringify(data).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029');}
