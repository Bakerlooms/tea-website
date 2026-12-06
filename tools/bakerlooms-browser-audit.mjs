// Isolated loopback-only Chromium smoke test. Not Lighthouse, axe or field Web Vitals.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import {spawn} from 'node:child_process';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.avif':'image/avif','.woff2':'font/woff2','.json':'application/json','.mp4':'video/mp4'};
export function safeAsset(root,url){
 const p=new URL(url,'http://127.0.0.1').pathname;
 if(!/^\/[a-zA-Z0-9_./-]*$/.test(p)||p.split('/').some(x=>x.startsWith('.'))||/^\/(?:api|keystatic|cart)(?:\/|$)/.test(p))return null;
 const q=path.resolve(root,'.'+p+(p.endsWith('/')?'index.html':''));
 return q.startsWith(path.resolve(root)+path.sep)&&mime[path.extname(q)]?q:null;
}
export async function run(root,exe,routes){
 const profile=await fs.mkdtemp(path.join(os.tmpdir(),'bl-browser-'));let child,ws,server;
 try{
  server=http.createServer(async(req,res)=>{try{
   const pathname=new URL(req.url,'http://127.0.0.1').pathname;const f=safeAsset(root,req.url);if(!f||(!routes.includes(pathname)&&!/^\/(?:_astro|images|media|fonts)\//.test(pathname))||req.method!=='GET'||!(await fs.stat(f)).isFile()||!(await fs.realpath(f)).startsWith(await fs.realpath(root)+path.sep)){res.writeHead(404);res.end();return;}
   const stat=await fs.stat(f);if(stat.size>32_000_000){res.writeHead(413);res.end();return;}
   res.writeHead(200,{'Content-Type':mime[path.extname(f)],'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'none'; form-action 'none'; object-src 'none'; frame-src 'none'"});res.end(await fs.readFile(f));
  }catch{res.writeHead(404);res.end();}});
  await new Promise((r,j)=>{server.once('error',j);server.listen(0,'127.0.0.1',r)});
  const base=`http://127.0.0.1:${server.address().port}`;
  child=spawn(exe,['--headless=new','--disable-background-networking','--disable-extensions','--disable-sync','--no-first-run','--no-default-browser-check','--disable-component-update','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore',windowsHide:true});
  let launchError=false;child.on('error',()=>{launchError=true});let port;
  for(let i=0;i<100;i++){if(launchError||child.exitCode!==null)throw Error('Browser launch failed');try{port=Number((await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]);if(port)break;}catch{}await delay(100);}
  if(!port)throw Error('Browser debug port unavailable');
  const targets=await (await fetch(`http://127.0.0.1:${port}/json/list`,{signal:AbortSignal.timeout(5000)})).json();const target=targets.find(t=>t.type==='page');if(!target)throw Error('Browser target unavailable');
  const debug=new URL(target.webSocketDebuggerUrl);if(debug.hostname!=='127.0.0.1'&&debug.hostname!=='localhost')throw Error('Unexpected debug host');
  ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{const t=setTimeout(()=>j(Error('Debug socket timeout')),5000);ws.addEventListener('open',()=>{clearTimeout(t);r()},{once:true});ws.addEventListener('error',()=>{clearTimeout(t);j(Error('Debug socket failed'))},{once:true})});
  let id=0;const pending=new Map(),events=new Map();ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}else if(events.has(m.method)){events.get(m.method)();events.delete(m.method);}});
  function cmd(method,params={}){return new Promise((r,j)=>{const k=++id;const t=setTimeout(()=>{pending.delete(k);j(Error('Browser command timeout'));},10000);pending.set(k,m=>{clearTimeout(t);m.error?j(Error('Browser command rejected')):r(m.result)});ws.send(JSON.stringify({id:k,method,params}));});}
  await cmd('Page.enable');await cmd('Network.enable');await cmd('Network.setBlockedURLs',{urls:['https://*']});
  ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.method==='Fetch.requestPaused'){const p=m.params;const good=p.request.url.startsWith(base+'/')&&p.request.method==='GET';cmd(good?'Fetch.continueRequest':'Fetch.failRequest',good?{requestId:p.requestId}:{requestId:p.requestId,errorReason:'BlockedByClient'}).catch(()=>{});}});
  await cmd('Fetch.enable',{patterns:[{urlPattern:'*'}]});
  await cmd('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  const rows=[];
  for(const route of routes){
   if(!/^\/(?:[a-z0-9-]+\/)*$/.test(route))throw Error('Invalid audit route');
   let timer;const loaded=new Promise((r,j)=>{timer=setTimeout(()=>{events.delete('Page.loadEventFired');j(Error('Page load timeout'));},15000);events.set('Page.loadEventFired',()=>{clearTimeout(timer);r()});});
   loaded.catch(()=>{});const nav=await cmd('Page.navigate',{url:base+route});if(nav.errorText){clearTimeout(timer);events.delete('Page.loadEventFired');throw Error('Local page navigation failed: '+nav.errorText);}await loaded;await delay(250);
   const a=await cmd('Runtime.evaluate',{returnByValue:true,expression:`JSON.stringify((()=>{const n=performance.getEntriesByType('navigation')[0];return {dom_content_loaded_ms:Math.round(n?.domContentLoadedEventEnd||0),load_ms:Math.round(n?.loadEventEnd||0),missing_img_alt:document.querySelectorAll('img:not([alt])').length,empty_buttons:[...document.querySelectorAll('button')].filter(e=>!e.textContent.trim()&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&!e.title).length,h1:document.querySelectorAll('h1').length,horizontal_overflow:document.documentElement.scrollWidth>innerWidth+2,document_lang:document.documentElement.lang||''}})())`});
   const row=JSON.parse(a.result.value);if(!row.document_lang)throw Error('No HTML document language or page failed to load');rows.push({route,...row});
  }
  return rows;
 }finally{
  try{if(ws?.readyState===1){ws.send(JSON.stringify({id:999999,method:'Browser.close'}));await delay(500);}ws?.close()}catch{};if(child&&child.exitCode===null){child.kill();await Promise.race([new Promise(r=>child.once('exit',r)),delay(3000)]);}if(server){server.closeAllConnections?.();await new Promise(r=>server.close(r));}await fs.rm(profile,{recursive:true,force:true,maxRetries:8,retryDelay:250});
 }
}
if(process.argv[2]==='run'){
 try{const [root,exe,...routes]=process.argv.slice(3);console.log(JSON.stringify(await run(root,exe,routes)));}catch(e){console.error('Browser audit failed: '+String(e.message).slice(0,100));process.exitCode=1;}
}
