"""Guarded article publishing and read-only commercial readiness update. Run from repository root."""
from pathlib import Path
from datetime import datetime
import base64, contextlib, importlib.util, json, re, shutil, sys, uuid
ROOT=Path.cwd(); REPORT=Path.home()/'bakerlooms-publishing-operations-results.txt'
SELF='tools/bakerlooms-publishing-operations-update.py'
OWNER='tools/bakerlooms-owner.py'; LAYOUT='src/layouts/BaseLayout.astro'
CMS='src/keystatic/articles.ts'; SCHEMA='src/content.config.ts'; INDEX='src/pages/articles/index.astro'; DETAIL='src/pages/articles/[slug].astro'
CORE='src/lib/article-publishing.mjs'; TEST='tools/test-article-publishing.mjs'; GUIDE='docs/PUBLISHING_OPERATIONS.md'
DOCS=['AI_WEBSITE_CONTEXT.md','docs/INCIDENT_REGISTER.md','docs/WEBSITE_ENGINEERING_PLAYBOOK.md']
ORIGINAL_ARTICLES={'src/keystatic/articles.ts': "import { collection, fields } from '@keystatic/core';\nexport const articlesCollection = collection({\n  label: 'Articles', slugField: 'title', path: 'src/content/articles/*',\n  format: { contentField: 'body' },\n  schema: {\n    title: fields.slug({ name: { label: 'Article title', validation: { isRequired: true } } }),\n    subtitle: fields.text({ label: 'Subtitle' }),\n    summary: fields.text({ label: 'Summary', multiline: true }),\n    author: fields.text({ label: 'Author' }),\n    date: fields.date({ label: 'Publication date' }),\n    published: fields.checkbox({ label: 'Publish on website', defaultValue: false }),\n    seoTitle: fields.text({ label: 'SEO title' }),\n    seoDescription: fields.text({ label: 'SEO description', multiline: true }),\n    body: fields.markdoc({ label: 'Article body' }),\n  },\n});\n", 'src/content.config.ts': "import { defineCollection } from 'astro:content';\nimport { glob } from 'astro/loaders';\nimport { z } from 'astro/zod';\nconst articles = defineCollection({\n  loader: glob({ pattern: '**/*.mdoc', base: './src/content/articles' }),\n  schema: z.object({ title: z.string(), subtitle: z.string().nullable().optional(), summary: z.string().nullable().optional(), author: z.string().nullable().optional(), date: z.coerce.date().nullable().optional(), published: z.boolean().default(false), seoTitle: z.string().nullable().optional(), seoDescription: z.string().nullable().optional() }),\n});\nexport const collections = { articles };\n", 'src/pages/articles/index.astro': '---\nexport const prerender = true;\nimport BaseLayout from \'../../layouts/BaseLayout.astro\';\nimport { getCollection } from \'astro:content\';\nconst articles=(await getCollection(\'articles\',a=>a.data.published===true)).sort((a,b)=>(b.data.date?.getTime()||0)-(a.data.date?.getTime()||0));\n---\n<BaseLayout title="Articles" description="Explore the Bakerlooms tea journal.">\n<section class="mx-auto max-w-4xl px-5 py-14"><h1 class="text-4xl font-semibold">Articles</h1>\n{articles.length===0 ? <p class="mt-6">Articles are being prepared.</p> : <div class="mt-8 grid gap-6 sm:grid-cols-2">{articles.map(a=><article class="rounded-2xl border p-6"><h2 class="text-2xl font-semibold"><a href={`/articles/${a.id}/`}>{a.data.title}</a></h2><p class="mt-2">{a.data.subtitle || a.data.summary}</p><a class="mt-4 inline-block underline" href={`/articles/${a.id}/`}>Read article</a></article>)}</div>}\n</section></BaseLayout>\n', 'src/pages/articles/[slug].astro': '---\nexport const prerender = true;\nimport BaseLayout from \'../../layouts/BaseLayout.astro\';\nimport { getCollection, render } from \'astro:content\';\nexport async function getStaticPaths(){return (await getCollection(\'articles\',a=>a.data.published===true)).map(entry=>({params:{slug:entry.id},props:{entry}}));}\nconst {entry}=Astro.props;\nconst {Content}=await render(entry);\nconst data=entry.data;\n---\n<BaseLayout title={data.seoTitle||data.title} description={data.seoDescription||data.summary||data.subtitle||data.title}>\n<article class="mx-auto max-w-3xl px-5 py-14"><a href="/articles/" class="underline text-sm">All articles</a><h1 class="mt-5 text-4xl font-semibold">{data.title}</h1>{data.subtitle&&<p class="mt-4 text-xl">{data.subtitle}</p>}\n<p class="mt-3 text-sm text-stone-600">{[data.author,data.date?.toISOString().slice(0,10)].filter(Boolean).join(\' · \')}</p>\n<div class="article-content mt-8 leading-relaxed"><Content /></div>\n<div class="mt-10 border-t pt-6 flex flex-wrap gap-4"><a class="rounded-lg bg-emerald-950 px-5 py-3 text-white" href="/tea/">Buy Now</a><a class="underline self-center" href="/bulk-order/">Bulk Order</a></div></article>\n</BaseLayout>\n<style is:global>.article-content p,.article-content ul,.article-content ol,.article-content blockquote{margin:1em 0}.article-content h2,.article-content h3{font-weight:600;margin:1.4em 0 .5em}.article-content h2{font-size:1.65rem}.article-content h3{font-size:1.25rem}.article-content a{text-decoration:underline;color:#065f46;overflow-wrap:anywhere}.article-content ul{list-style:disc;padding-left:1.5em}.article-content ol{list-style:decimal;padding-left:1.5em}.article-content img{max-width:100%;height:auto}.article-content pre{overflow:auto}</style>\n'}
CORE_TEXT=r'''// Public article metadata helpers. No network, customer data or arbitrary HTML.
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
export function articleData(entry,canonical,image){
  const d=entry.data;
  const data={'@context':'https://schema.org','@type':'BlogPosting',headline:d.title,mainEntityOfPage:canonical,url:canonical};
  if(d.summary||d.subtitle)data.description=d.summary||d.subtitle;
  if(d.date instanceof Date&&Number.isFinite(d.date.getTime()))data.datePublished=d.date.toISOString().slice(0,10);
  if(typeof d.author==='string'&&d.author.trim())data.author={'@type':'Person',name:d.author.trim()};
  if(image)data.image=[image];
  if(category(d.category))data.articleSection=category(d.category);
  if(topics(d.tags).length)data.keywords=topics(d.tags).join(', ');
  return data;
}
'''
TEST_TEXT=r'''import test from 'node:test';import assert from 'node:assert/strict';
import {topics,category,coverPath,relatedArticles,jsonLd,articleData} from '../src/lib/article-publishing.mjs';
test('bounded editorial topics, duplicate and missing values',()=>{assert.deepEqual(topics('Tea, tea, CTC, ,  Milk   chai'),['Tea','CTC','Milk chai']);assert.equal(category(null),'');assert.equal(topics(Array(20).fill(0).map((_,i)=>'tag'+i).join(',')).length,10);});
test('cover images are local raster assets with meaningful alt',()=>{assert.equal(coverPath('/images/articles/chai.webp','Chai'),'/images/articles/chai.webp');for(const path of ['https://example.invalid/x.jpg','/images/articles/../private.jpg','/images/articles/x.svg','/images/articles/x.jpg?secret=1'])assert.equal(coverPath(path,'Alt'),null);assert.equal(coverPath('/images/articles/x.jpg',''),null);});
test('related excludes self and drafts, ranks topic match',()=>{const a={id:'a',data:{category:'Tea',tags:'CTC',published:true}},b={id:'b',data:{category:'Tea',published:true}},c={id:'c',data:{tags:'CTC',published:true}},d={id:'d',data:{category:'Tea',published:false}};assert.deepEqual(relatedArticles(a,[a,c,d,b]).map(x=>x.id),['b','c']);});
test('JSON-LD escaped, optional facts omitted',()=>{const a={data:{title:'</script><script>unsafe</script>',published:true}};const obj=articleData(a,'https://example.invalid/articles/a/',null);assert.equal(obj.author,undefined);assert.equal(obj.datePublished,undefined);assert.ok(!jsonLd(obj).includes('<'));assert.deepEqual(JSON.parse(jsonLd(obj)),obj);});
'''
INDEX_TEXT='''---
export const prerender = true;
import BaseLayout from '../../layouts/BaseLayout.astro';
import { getCollection } from 'astro:content';
import {category, topics, coverPath} from '../../lib/article-publishing.mjs';
const articles=(await getCollection('articles',a=>a.data.published===true)).sort((a,b)=>(b.data.date?.getTime()||0)-(a.data.date?.getTime()||0)||a.id.localeCompare(b.id));
const groups=new Map<string,typeof articles>();
for(const article of articles){const label=category(article.data.category)||'General';const key=label.toLowerCase();if(!groups.has(key))groups.set(key,[]);groups.get(key)!.push(article);}
---
<BaseLayout title="Articles" description="Explore the Bakerlooms tea journal.">
<section class="mx-auto max-w-5xl px-5 py-14"><h1 class="text-4xl font-semibold">Articles</h1>
{articles.length===0 ? <p class="mt-6">Articles are being prepared.</p> : <>
{groups.size>1&&<nav aria-label="Article topics" class="mt-6 flex flex-wrap gap-3">{[...groups.values()].map((entries,i)=><a class="underline" href={`#topic-${i+1}`}>{category(entries[0].data.category)||'General'}</a>)}</nav>}
{[...groups.values()].map((entries,i)=><section class="mt-10" id={`topic-${i+1}`}><h2 class="text-2xl font-semibold">{category(entries[0].data.category)||'General'}</h2><div class="mt-4 grid gap-6 sm:grid-cols-2">{entries.map(a=>{const cover=coverPath(a.data.coverImage,a.data.coverAlt);return <article class="overflow-hidden rounded-2xl border p-6">{cover&&<img src={cover} alt={a.data.coverAlt||''} loading="lazy" decoding="async" class="mb-4 aspect-video w-full rounded-xl object-cover"/>}<h3 class="text-2xl font-semibold"><a href={`/articles/${a.id}/`}>{a.data.title}</a></h3><p class="mt-2">{a.data.subtitle || a.data.summary}</p>{a.data.date&&<p class="mt-2 text-sm">{a.data.date.toISOString().slice(0,10)}</p>}{topics(a.data.tags).length>0&&<p class="mt-2 text-sm">{topics(a.data.tags).join(' · ')}</p>}<a class="mt-4 inline-block underline" href={`/articles/${a.id}/`}>Read article</a></article>})}</div></section>)}
</>}
</section></BaseLayout>
'''
DETAIL_TEXT='''---
export const prerender = true;
import BaseLayout from '../../layouts/BaseLayout.astro';
import { getCollection, render } from 'astro:content';
import {category, topics, coverPath, relatedArticles, articleData, jsonLd} from '../../lib/article-publishing.mjs';
export async function getStaticPaths(){return (await getCollection('articles',a=>a.data.published===true)).map(entry=>({params:{slug:entry.id},props:{entry}}));}
const {entry}=Astro.props;
const {Content}=await render(entry);
const data=entry.data;
const cover=coverPath(data.coverImage,data.coverAlt);
const canonical=new URL(Astro.url.pathname,Astro.site??Astro.url).href;
const image=cover?new URL(cover,canonical).href:null;
const related=relatedArticles(entry,await getCollection('articles',a=>a.data.published===true));
---
<BaseLayout title={data.seoTitle||data.title} description={data.seoDescription||data.summary||data.subtitle||data.title} ogType="article" ogImage={image||undefined}>
<script type="application/ld+json" is:inline set:html={jsonLd(articleData(entry,canonical,image))} />
<article class="mx-auto max-w-3xl px-5 py-14"><nav aria-label="Breadcrumb" class="text-sm"><a href="/" class="underline">Home</a> / <a href="/articles/" class="underline">Articles</a></nav>{category(data.category)&&<p class="mt-6 text-sm font-semibold">{category(data.category)}</p>}<h1 class="mt-5 text-4xl font-semibold">{data.title}</h1>{data.subtitle&&<p class="mt-4 text-xl">{data.subtitle}</p>}
<p class="mt-3 text-sm text-stone-600">{data.author}{data.author&&data.date?' · ':''}{data.date&&<time datetime={data.date.toISOString().slice(0,10)}>{data.date.toISOString().slice(0,10)}</time>}</p>
{cover&&<img src={cover} alt={data.coverAlt||''} decoding="async" class="mt-8 aspect-video w-full rounded-2xl object-cover"/>}
<div class="article-content mt-8 leading-relaxed"><Content /></div>
{topics(data.tags).length>0&&<p class="mt-8 text-sm">Topics: {topics(data.tags).join(' · ')}</p>}
<div class="mt-10 border-t pt-6 flex flex-wrap gap-4"><a class="rounded-lg bg-emerald-950 px-5 py-3 text-white" href="/tea/">Buy Now</a><a class="underline self-center" href="/bulk-order/">Bulk Order</a></div></article>
{related.length>0&&<section class="mx-auto max-w-3xl px-5 pb-14"><h2 class="text-2xl font-semibold">More from the tea journal</h2><div class="mt-4 grid gap-4 sm:grid-cols-2">{related.map(a=><article class="rounded-xl border p-5"><h3 class="font-semibold"><a class="underline" href={`/articles/${a.id}/`}>{a.data.title}</a></h3><p class="mt-2 text-sm">{a.data.summary||a.data.subtitle}</p></article>)}</div></section>}
</BaseLayout>
<style is:global>.article-content p,.article-content ul,.article-content ol,.article-content blockquote{margin:1em 0}.article-content h2,.article-content h3{font-weight:600;margin:1.4em 0 .5em}.article-content h2{font-size:1.65rem}.article-content h3{font-size:1.25rem}.article-content a{text-decoration:underline;color:#065f46;overflow-wrap:anywhere}.article-content ul{list-style:disc;padding-left:1.5em}.article-content ol{list-style:decimal;padding-left:1.5em}.article-content img{max-width:100%;height:auto}.article-content pre{overflow:auto}</style>
'''
OPERATIONS='''def operations_page():
    # CMS source can differ from the deployed site until published; never infer units in stock from a boolean.
    rows=[]
    for p in sorted((ROOT/'src/content/products').glob('*.json')):
        d=json.loads(p.read_text(encoding='utf-8-sig'))
        if p.stem=='bakerlooms-ctc-5kg-bulk' or d.get('sku')=='BL-CTC-5KG':continue
        rows.append({'sku':d.get('sku'),'product':d.get('name'),'visibility':'Hidden' if d.get('hidden') is True else 'Listed','stock_flag':'In stock' if d.get('inStock') is True else 'Unavailable','online_ordering':'On' if d.get('onlineOrderingEnabled') is True else 'Off','configured_price':d.get('price') if d.get('price') is not None else 'Not set','max_per_order':d.get('maxQty')})
    counts=query("SELECT status, COUNT(*) AS orders FROM orders WHERE payment_provider='cashfree' AND payment_signature_ok=1 AND paid_at IS NOT NULL GROUP BY status ORDER BY status")
    return '<p class="notice">Inventory flags below are from local Keystatic content, not a live unit-count inventory. Publish reviewed CMS changes separately. Cashfree is deferred and these order counts are not a payment reconciliation or a fulfilment authorization.</p><h3>Retail catalogue readiness</h3>'+table(rows)+'<p><a href="http://127.0.0.1:4321/keystatic">Open Keystatic to edit catalogue availability</a></p><h3>Cashfree-signed order records by status</h3>'+table(counts)+'<p>Historical test orders are excluded from this view. No dispatch, stock deduction, order mutation or refund controls are enabled. Bulk enquiries do not reserve inventory.</p>'

'''
GUIDE_TEXT='''# Publishing and operational readiness

Keystatic Articles supports title, slug, subtitle, summary, author, publication date, draft/publish toggle, SEO title/description, category, comma-separated tags, optional cover image plus descriptive alt, and Markdoc body with links. Use an actual author name and date only when known. Cover files must be raster images under public/images/articles; provide alt text or cover is omitted. Category and tags organize the public index and rank up to three published related articles; general recent entries can fill unused slots. Drafts stay out of routes, related cards and sitemap. BlogPosting JSON-LD is encoded against script injection; optional facts are omitted rather than invented. No claim of guaranteed ranking or rich results. Current canonical host remains the existing Worker URL until the custom domain is migrated. Use existing guarded publisher for editorial changes; never publish temporary test articles. Check title/description, mobile, links and keyboard navigation.

Business Console > Operations readiness shows local CMS visibility/stock flags/price/quantity limit and aggregate Cashfree-signed order records. It does not represent a counted stock ledger, stock reservation, payment reconciliation, or fulfilment controls. Local content may be newer than production. Cashfree remains deferred; no order writes, inventory adjustments or migrations. Actual inventory reservation and dispatch transitions need to be tied to verified final payment flow.

Analytics and security collection are intentionally still OFF. Account authorization, consent/withdrawal network verification, approved privacy and retention terms, actual runtime metadata, quota controls and independent deletion jobs are outstanding. No new network identifiers are collected. Owner prefers one-line status, detailed local report only if failure. Existing project/GitHub/handoff workflow remains mandatory.
'''

def load(name,path):
    s=importlib.util.spec_from_file_location(name,ROOT/path); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    a=load('foundation','tools/bakerlooms-analytics-foundation-update.py');a.REPORT=REPORT
    h=load('handoff','tools/bakerlooms-handoff-update.py');h.REPORT=REPORT;h.log=lambda msg:print(msg,flush=True)
    a.log=h.log; check=h.check;git=h.git;run=h.run
    check(h.clean() and git('branch','--show-current',show=False)=='main','Clean main branch');h.sync();h.verify_export()
    run(['git','merge-base','--is-ancestor','9ea9edd','HEAD']);check((ROOT/'tools/bakerlooms-handoff-recovery.py').exists(),'Handoff recovery installed')
    e=load('exporter','tools/bakerlooms-handoff.py');e.validate_tree(git('rev-parse','HEAD',show=False))
    check(json.loads(h.text('src/content/analytics/config.json')).get('enabled') is False,'Analytics disabled');check(json.loads(h.text('src/content/security/intelligence.json')).get('enabled') is False,'Expanded security disabled')
    for p in (CMS,SCHEMA,INDEX,DETAIL):check(h.text(p).rstrip()==ORIGINAL_ARTICLES[p].rstrip(),'Exact existing article source: '+p)
    for p in (CORE,TEST,GUIDE,SELF):check(not (ROOT/p).exists(),'New path unused: '+p)
    def patch(s,old,new):
        check(s.count(old)==1,'Unique source anchor');return s.replace(old,new,1)
    cms=patch(h.text(CMS),"    body: fields.markdoc({ label: 'Article body' }),","    category: fields.text({ label: 'Category' }),\n    tags: fields.text({ label: 'Topics (comma-separated)' }),\n    coverImage: fields.image({ label: 'Cover image', directory: 'public/images/articles', publicPath: '/images/articles/', validation: { isRequired: false } }),\n    coverAlt: fields.text({ label: 'Cover image description (required to show image)' }),\n    body: fields.markdoc({ label: 'Article body' }),")
    schema=patch(h.text(SCHEMA),'seoDescription: z.string().nullable().optional()','seoDescription: z.string().nullable().optional(), category: z.string().nullable().optional(), tags: z.string().nullable().optional(), coverImage: z.string().nullable().optional(), coverAlt: z.string().nullable().optional()')
    layout=patch(h.text(LAYOUT),'  description?: string;','  description?: string;\n  ogType?: "website" | "article";\n  ogImage?: string;')
    layout=patch(layout,'const { title, description, noindex = false } = Astro.props;','const { title, description, noindex = false, ogType = "website", ogImage } = Astro.props;')
    layout=patch(layout,'<meta property="og:type" content="website" />','<meta property="og:type" content={ogType} />\n    {ogImage && <meta property="og:image" content={ogImage} />}')
    owner=patch(h.text(OWNER),'def shell(title,body):',OPERATIONS+'def shell(title,body):')
    owner=patch(owner,"'security':'Security intelligence'","'security':'Security intelligence','operations':'Operations readiness'")
    owner=patch(owner,"elif path=='security':self.send(shell('Security intelligence',security_page()))","elif path=='operations':self.send(shell('Operations readiness',operations_page()))\n            elif path=='security':self.send(shell('Security intelligence',security_page()))")
    paths=[CMS,SCHEMA,INDEX,DETAIL,LAYOUT,OWNER,CORE,TEST,GUIDE,SELF,*DOCS]
    backup=ROOT/'.backups'/('publishing-operations-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for p in [CMS,SCHEMA,INDEX,DETAIL,LAYOUT,OWNER,*DOCS]:
        dest=backup/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/p,dest)
    for p,s in [(CMS,cms),(SCHEMA,schema),(INDEX,INDEX_TEXT),(DETAIL,DETAIL_TEXT),(LAYOUT,layout),(OWNER,owner),(CORE,CORE_TEXT),(TEST,TEST_TEXT),(GUIDE,GUIDE_TEXT)]:h.write(p,s)
    run(['node','--test',TEST,'tools/test-analytics.mjs','tools/test-analytics-engagement.mjs','tools/test-security-intelligence.mjs'])
    run([sys.executable,'-X','utf8','tools/test-owner-console.py']);run([sys.executable,'-X','utf8','tools/test-analytics-reporting.py']);run([sys.executable,'-X','utf8','tools/test-handoff-export.py'])
    o=load('owner',OWNER); body=o.operations_page();check('Retail catalogue readiness' in body and 'Operations readiness' in o.shell('test',body),'Live read-only readiness queries and private navigation work; no rows logged')
    # Temporary content fixtures are never staged and are removed even on build failure.
    prefix='bl-editorial-check-'+uuid.uuid4().hex[:10]; fixtures=[]
    cover_dir=ROOT/'public/images/articles'; cover_dir_existed=cover_dir.exists()
    try:
        cover_dir.mkdir(parents=True,exist_ok=True)
        cover_file=cover_dir/(prefix+'.png');check(not cover_file.exists(),'Temporary cover path unused')
        cover_file.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jY1sAAAAASUVORK5CYII='));fixtures.append(cover_file)
        for suffix,published in [('one',True),('two',True),('draft',False)]:
            p=ROOT/'src/content/articles'/(prefix+'-'+suffix+'.mdoc');check(not p.exists(),'Temporary fixture path unused')
            p.write_text('---\ntitle: "Synthetic editorial '+suffix+'"\nsummary: "Internal local test only"\ncategory: Tea verification\ntags: CTC, test\npublished: '+str(published).lower()+'\n'+('coverImage: /images/articles/'+prefix+'.png\ncoverAlt: Synthetic cover\n' if suffix=='one' else '')+'---\n\n[Tea](/tea/) and [external](https://example.invalid/).\n',encoding='utf-8');fixtures.append(p)
        a.npm('run','build')
        target=ROOT/'dist/client/articles'; page=(target/(prefix+'-one')/'index.html').read_text(encoding='utf-8')
        check('BlogPosting' in page and 'property="og:type" content="article"' in page and 'href="/tea/"' in page and 'href="https://example.invalid/"' in page,'Published fixture contains structured metadata and both links')
        check('/images/articles/'+prefix+'.png' in page and 'alt="Synthetic cover"' in page and 'property="og:image"' in page,'Cover and share image rendered')
        check(prefix+'-two' in page and prefix+'-draft' not in page,'Related articles exclude drafts')
        check(not (target/(prefix+'-draft')/'index.html').exists(),'Draft route absent')
        index=(target/'index.html').read_text(encoding='utf-8');check(prefix+'-one' in index and prefix+'-draft' not in index,'Published index includes article and excludes draft')
        for p in (ROOT/'dist/client').glob('sitemap*.xml'):check(prefix+'-draft' not in p.read_text(encoding='utf-8'),'Draft absent from sitemap')
    finally:
        for p in fixtures:p.unlink(missing_ok=True)
        if not cover_dir_existed and cover_dir.exists() and not any(cover_dir.iterdir()):cover_dir.rmdir()
        a.npm('run','build')
    check(not any(prefix in p.name for p in (ROOT/'dist/client').rglob('*')),'Temporary build artifacts absent')
    a.regress();audit=a.audit(ROOT)
    stamp=datetime.now().isoformat(timespec='seconds')
    h.append(DOCS[0],f'## {stamp} - Article publishing and commercial readiness\n\n- Owner confirmed handoff recovery SUCCESS. Added category, tags, optional local cover/alt, grouped article index, related published entries, safe BlogPosting JSON-LD and article sharing metadata; current canonical host retained until DNS migration. Temporary synthetic published/draft fixtures tested locally and removed before publication. Existing Markdoc body, links, draft rules and SEO overrides retained. No fabricated content published.\n- Private Operations readiness shows local catalogue flags and Cashfree-signed order counts only. No actual stock counts, reservations, stock deduction, dispatch/refunds or payment integration. Cashfree last, as required. No DB writes.\n- Analytics and expanded security logging remain OFF pending owner/provider privacy review, retention and genuine browser/edge verification. No additional visitor collection. IST unchanged. Local regression checks passed; npm production audit {json.dumps(audit)}. Actual publication outcome follows. Failure-only report workflow retained.')
    h.append(DOCS[1],f'## {stamp} - Editorial release safeguards\n\nLocal synthetic published/draft fixtures checked generated routes, sitemap exclusion, internal/external links, related content and metadata; removed in finally block and rebuilt before staging. Source-only operational flags are not unit inventory. Do not publish test content or infer fulfilment authorization from a status aggregate.')
    h.append(DOCS[2],'## Editorial SEO and commerce boundaries\n\nExtend CMS schema with backward-compatible optional fields; test generated HTML and draft exclusion with synthetic fixtures, remove them and rebuild before deployment. Use safe JSON serialization in script elements; never interpolate raw HTML or invent dates/authors/ratings. Keep canonical URLs consistent with the real domain. Separate local catalogue flags from deployed configuration, unit inventory, verified payment and fulfilment state; test each business transition separately.')
    shutil.copy2(Path(__file__).resolve(),ROOT/SELF)
    git('diff','--check');git('add','--',*paths);git('diff','--cached','--check');check(set(git('diff','--cached','--name-only',show=False).splitlines())==set(paths),'Only reviewed paths staged');e.validate_tree(git('write-tree',show=False))
    run(['powershell.exe','-NoProfile','-File',ROOT/'Publish-Bakerlooms.ps1','-Summary','Advanced article publishing and private operations readiness'],timeout=1200)
    h.sync();check(h.clean(),'Published tree clean')
    m=load('fetchcheck','tools/bakerlooms-worker-fetch-recovery.py');m.REPORT=REPORT;m.log=h.log;v=m.mod('verify','tools/bakerlooms-verify.py');m.health(v);check(m.negative(v)==['TS-01','TS-03','TS-01','TS-03'],'Live CAPTCHA negative checks pass')
    status,_=v.request('https://tea-website.bakerlooms.workers.dev','/articles/'+prefix+'-one/');check(status==404,'Synthetic article not public')
    app=git('rev-parse','HEAD',show=False);h.append(DOCS[0],f'### Actual publication outcome\n\n- Application commit {app}; guarded build, local/live smoke tests, production CAPTCHA negative checks and synthetic route absence passed. No public article fixture, new security collection, payment or database write. Final audit before deployment {json.dumps(audit)}.')
    git('add','--',DOCS[0]);e.validate_tree(git('write-tree',show=False));h.commit([DOCS[0]],'Record editorial and operations publication outcome')
    return audit['total'],git('rev-parse','--short','HEAD',show=False)

if __name__=='__main__':
    REPORT.write_text('Bakerlooms publishing and operations '+datetime.now().isoformat()+'\n',encoding='utf-8')
    try:
        with REPORT.open('a',encoding='utf-8') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f): remaining,rev=main()
        if remaining:print(f'PARTIAL — publishing installed; {remaining} audit findings. Revision {rev}. Report: {REPORT}');sys.exit(2)
        print(f'SUCCESS — article publishing and operations readiness installed; audit clean; GitHub/handoff synced. Revision {rev}.')
    except (Exception,KeyboardInterrupt) as exc:
        with REPORT.open('a',encoding='utf-8') as f:f.write('STOP: '+type(exc).__name__+': '+str(exc)[:350]+'\n')
        print(f'FAILED — publishing update stopped. Report: {REPORT}');sys.exit(1)
