// Isolated loopback-only Chromium smoke test. Not Lighthouse, axe or field Web Vitals.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.avif':'image/avif','.woff2':'font/woff2','.json':'application/json','.mp4':'video/mp4','.txt':'text/plain; charset=utf-8','.xml':'application/xml'};
export function safeAsset(root,url){
 const p=new URL(url,'http://127.0.0.1').pathname;
 if(!/^\/[a-zA-Z0-9_./-]*$/.test(p)||p.split('/').some(x=>x.startsWith('.'))||/^\/(?:api|keystatic|cart)(?:\/|$)/.test(p))return null;
 const q=path.resolve(root,'.'+p+(p.endsWith('/')?'index.html':''));
 return q.startsWith(path.resolve(root)+path.sep)&&mime[path.extname(q)]?q:null;
}
export function browserFailure(stage){return 'BL-BROWSER-'+stage;}
export const resolverRules='MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1';
export async function run(root,exe,routes,options=null){
 let stage='PROFILE';
 let profile,child,ws,server;
 try{
  profile=await fs.mkdtemp(path.join(os.tmpdir(),'bl-browser-'));stage='SERVER';
  server=http.createServer(async(req,res)=>{try{
   const pathname=new URL(req.url,'http://127.0.0.1').pathname;const f=safeAsset(root,req.url);if(!f||(!routes.includes(pathname)&&!(options&&['/robots.txt','/sitemap-index.xml'].includes(pathname))&&!/^\/(?:_astro|images|media|fonts)\//.test(pathname))||req.method!=='GET'||!(await fs.stat(f)).isFile()||!(await fs.realpath(f)).startsWith(await fs.realpath(root)+path.sep)){res.writeHead(404);res.end();return;}
   const stat=await fs.stat(f);if(stat.size>32_000_000){res.writeHead(413);res.end();return;}
   res.writeHead(200,{'Content-Type':mime[path.extname(f)],'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'none'; form-action 'none'; object-src 'none'; frame-src 'none'"});res.end(await fs.readFile(f));
  }catch{res.writeHead(404);res.end();}});
  await new Promise((r,j)=>{server.once('error',j);server.listen(0,'127.0.0.1',r)});
  const base=`http://127.0.0.1:${server.address().port}`;
  stage='LAUNCH';
  child=spawn(exe,['--headless=new','--disable-background-networking','--disable-extensions','--disable-sync','--no-first-run','--no-default-browser-check','--disable-component-update','--no-proxy-server','--host-resolver-rules='+resolverRules,'--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore',windowsHide:true});
  let launchError=false;child.on('error',()=>{launchError=true});let port;
  for(let i=0;i<100;i++){if(launchError||child.exitCode!==null)throw Error('Browser launch failed');try{port=Number((await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]);if(port)break;}catch{}await delay(100);}
  stage='DEBUG_PORT';if(!Number.isInteger(port)||port<1||port>65535)throw Error('Browser debug port unavailable');
  stage='TARGET';let target;
  for(let i=0;i<12;i++){try{const resp=await fetch(`http://127.0.0.1:${port}/json/list`,{signal:AbortSignal.timeout(1000)});if(resp.ok){const targets=await resp.json();target=targets.find(t=>t.type==='page'&&typeof t.webSocketDebuggerUrl==='string');if(target)break;}}catch{}await delay(200);}
  if(!target)throw Error('Browser target unavailable');
  stage='SOCKET';const debug=new URL(target.webSocketDebuggerUrl);if(debug.protocol!=='ws:'||!['127.0.0.1','localhost'].includes(debug.hostname)||Number(debug.port)!==port||debug.username||debug.password||!debug.pathname.startsWith('/devtools/page/'))throw Error('Unexpected debug host');
  if(typeof WebSocket!=='function'){stage='NODE_WEBSOCKET';throw Error('Native WebSocket unavailable');}
  ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{const t=setTimeout(()=>j(Error('Debug socket timeout')),5000);ws.addEventListener('open',()=>{clearTimeout(t);r()},{once:true});ws.addEventListener('error',()=>{clearTimeout(t);j(Error('Debug socket failed'))},{once:true})});
  let id=0;const pending=new Map(),events=new Map();ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}else if(events.has(m.method)){events.get(m.method)();events.delete(m.method);}});
  function cmd(method,params={}){return new Promise((r,j)=>{const k=++id;const t=setTimeout(()=>{pending.delete(k);j(Error('Browser command timeout'));},10000);pending.set(k,m=>{clearTimeout(t);m.error?j(Error('Browser command rejected')):r(m.result)});ws.send(JSON.stringify({id:k,method,params}));});}
  stage='CDP_SETUP';await cmd('Page.enable');await cmd('Network.enable');await cmd('Network.setBlockedURLs',{urls:['https://*']});
  ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.method==='Fetch.requestPaused'){const p=m.params;const good=p.request.url.startsWith(base+'/')&&p.request.method==='GET';cmd(good?'Fetch.continueRequest':'Fetch.failRequest',good?{requestId:p.requestId}:{requestId:p.requestId,errorReason:'BlockedByClient'}).catch(()=>{});}});
  await cmd('Fetch.enable',{patterns:[{urlPattern:'*'}]});
  await cmd('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  const rows=[];
  const browserVersion=options?(await cmd('Browser.getVersion')).product:'';
  if(options){
   await cmd('Network.setCacheDisabled',{cacheDisabled:true});
   await cmd('Page.addScriptToEvaluateOnNewDocument',{source:`(()=>{globalThis.__blMetrics={lcp:null,shift:null};try{new PerformanceObserver(list=>{for(const x of list.getEntries())globalThis.__blMetrics.lcp=x.startTime}).observe({type:'largest-contentful-paint',buffered:true});if(PerformanceObserver.supportedEntryTypes.includes('layout-shift')){globalThis.__blMetrics.shift=0;new PerformanceObserver(list=>{for(const x of list.getEntries())if(!x.hadRecentInput)globalThis.__blMetrics.shift+=x.value}).observe({type:'layout-shift',buffered:true})}}catch{}})()`});
  }
  for(const route of routes){
   stage='ROUTE';
   if(!/^\/(?:[a-z0-9-]+\/)*$/.test(route))throw Error('Invalid audit route');
   let timer;const loaded=new Promise((r,j)=>{timer=setTimeout(()=>{events.delete('Page.loadEventFired');j(Error('Page load timeout'));},15000);events.set('Page.loadEventFired',()=>{clearTimeout(timer);r()});});
   stage='NAVIGATION';loaded.catch(()=>{});const nav=await cmd('Page.navigate',{url:base+route});if(nav.errorText){clearTimeout(timer);events.delete('Page.loadEventFired');throw Error('Local page navigation failed: '+nav.errorText);}stage='LOAD';await loaded;await delay(250);stage='MEASUREMENT';
   const a=await cmd('Runtime.evaluate',{returnByValue:true,expression:`JSON.stringify((()=>{const n=performance.getEntriesByType('navigation')[0];return {dom_content_loaded_ms:Math.round(n?.domContentLoadedEventEnd||0),load_ms:Math.round(n?.loadEventEnd||0),missing_img_alt:document.querySelectorAll('img:not([alt])').length,empty_buttons:[...document.querySelectorAll('button')].filter(e=>!e.textContent.trim()&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&!e.title).length,h1:document.querySelectorAll('h1').length,horizontal_overflow:document.documentElement.scrollWidth>innerWidth+2,document_lang:document.documentElement.lang||''}})())`});
   const row=JSON.parse(a.result.value);if(!row.document_lang)throw Error('No HTML document language or page failed to load');if(options){
    const extra=await cmd('Runtime.evaluate',{returnByValue:true,expression:`JSON.stringify((()=>{const f=performance.getEntriesByName('first-contentful-paint')[0];const metrics=globalThis.__blMetrics||{};return {first_contentful_paint_ms:f?Math.round(f.startTime):null,observed_lcp_ms:Number.isFinite(metrics.lcp)?Math.round(metrics.lcp):null,observed_layout_shift_sum_milli:Number.isFinite(metrics.shift)?Math.round(metrics.shift*1000):null,unlabelled_controls:[...document.querySelectorAll('input,select,textarea')].filter(e=>!['hidden','button','submit','reset','image'].includes(e.type)&&!e.labels?.length&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')).length,broken_images:[...document.images].filter(e=>e.complete&&!e.naturalWidth&&e.currentSrc).length}})())`});
    Object.assign(row,JSON.parse(extra.result.value));
    const shot=await cmd('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,fromSurface:true});if(!shot.data||shot.data.length>8_000_000)throw Error('Screenshot invalid');row.screenshot_sha256=createHash('sha256').update(Buffer.from(shot.data,'base64')).digest('hex');row.screenshot_png=shot.data;row.browser_version=browserVersion;
    if(options.axe){
     const source=await fs.readFile(options.axe,'utf8');if(source.length>3_000_000)throw Error('axe source limit');const inj=await cmd('Runtime.evaluate',{expression:source});if(inj.exceptionDetails)throw Error('axe injection failed');const ax=await cmd('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:`axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}).then(r=>JSON.stringify({violations:r.violations.map(x=>({id:x.id,impact:x.impact,count:x.nodes.length})),incomplete:r.incomplete.length}))`});if(ax.exceptionDetails)throw Error('axe audit failed');row.axe=JSON.parse(ax.result.value);
    }
    await cmd('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:200000,uploadThroughput:90000,connectionType:'cellular3g'});
    try{
     const slowLoaded=new Promise((resolve,reject)=>{const t=setTimeout(()=>{events.delete('Page.loadEventFired');reject(Error('Slow page timeout'));},45000);events.set('Page.loadEventFired',()=>{clearTimeout(t);resolve()});});slowLoaded.catch(()=>{});
     const slow=await cmd('Page.navigate',{url:base+route});if(slow.errorText)throw Error('Slow navigation failed');await slowLoaded;
     const slowMetric=await cmd('Runtime.evaluate',{returnByValue:true,expression:`Math.round(performance.getEntriesByType('navigation')[0]?.loadEventEnd||0)`});row.slow_load_ms=slowMetric.result.value;
    }finally{await cmd('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});}
   }
   rows.push({route,...row});
  }
  if(options?.lighthouse){
   // Release interception before handing the local browser to Lighthouse; server CSP and DNS isolation remain active.
   stage='MEASUREMENT';await cmd('Fetch.disable');ws.close();ws=null;
   const lighthouse=(await import(pathToFileURL(options.lighthouse).href)).default;
   const result=await lighthouse(base+routes[0],{port,output:'json',logLevel:'error',onlyCategories:['performance','accessibility','best-practices','seo'],maxWaitForLoad:45000});
   const lhr=result?.lhr;if(!lhr||lhr.runtimeError)throw Error('Lighthouse observation unavailable');
   rows[0].lighthouse=Object.fromEntries(Object.entries(lhr.categories).map(([k,v])=>[k,v.score===null?null:Math.round(v.score*100)]));
  }
  return rows;
 }catch{throw Error(browserFailure(stage));}finally{
  try{if(ws?.readyState===1){ws.send(JSON.stringify({id:999999,method:'Browser.close'}));await delay(500);}ws?.close()}catch{};if(child&&child.exitCode===null){child.kill();await Promise.race([new Promise(r=>child.once('exit',r)),delay(3000)]);}if(server){server.closeAllConnections?.();await new Promise(r=>server.close(r));}if(profile){try{await fs.rm(profile,{recursive:true,force:true,maxRetries:8,retryDelay:250});}catch{throw Error(browserFailure('CLEANUP'));}}
 }
}
if(process.argv[2]==='run'){
 try{const [root,exe,...routes]=process.argv.slice(3);console.log(JSON.stringify(await run(root,exe,routes)));}catch(e){console.error(/^BL-BROWSER-[A-Z_]+$/.test(e.message)?e.message:'BL-BROWSER-UNEXPECTED');process.exitCode=1;}
}

if(process.argv[2]==='advanced'){
 try{const [root,exe,axe,lighthouse,...routes]=process.argv.slice(3);console.log(JSON.stringify(await run(root,exe,routes,{axe:axe==='-'?null:axe,lighthouse:lighthouse==='-'?null:lighthouse})));}catch(e){console.error(/^BL-BROWSER-[A-Z_]+$/.test(e.message)?e.message:'BL-BROWSER-UNEXPECTED');process.exitCode=1;}
}
