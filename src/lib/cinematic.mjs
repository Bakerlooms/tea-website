export const INTRO_SECONDS=1.25;
export function scrollProgress(top,travel){return !Number.isFinite(top)||!Number.isFinite(travel)||travel<=0?0:Math.min(1,Math.max(0,-top/travel));}
export function filmTime(duration,progress,intro=INTRO_SECONDS){if(!Number.isFinite(duration)||duration<=intro)return 0;return Math.min(duration-0.04,intro+Math.max(0,Math.min(1,progress))*(duration-intro-0.04));}
export function mountCinematic(root){
 if(!root||root.dataset.mounted==='yes')return;root.dataset.mounted='yes';
 const video=root.querySelector('video'),skip=root.querySelector('[data-film-skip]'),hint=root.querySelector('[data-film-hint]'),status=root.querySelector('[data-film-status]'),next=document.querySelector('#bakerlooms-static-hero');
 if(!video||!skip||!hint||!status||!next)return;
 const stages=new Set();const emit=stage=>{if(stages.has(stage))return;stages.add(stage);window.dispatchEvent(new CustomEvent('bakerlooms:animation',{detail:{stage}}));};
 const motion=window.matchMedia('(prefers-reduced-motion: reduce)');let stopped=false,introDone=false,started=false,raf=0,timeout=0,goal=0;
 const dismiss=(stage,focus=false)=>{if(stopped)return;stopped=true;emit(stage);clearTimeout(timeout);cancelAnimationFrame(raf);video.pause();video.removeAttribute('src');video.load();root.hidden=true;window.removeEventListener('scroll',queue);window.removeEventListener('resize',queue);motion.removeEventListener?.('change',reduce);if(focus){next.scrollIntoView({block:'start',behavior:'auto'});next.focus({preventScroll:true});}};
 const reduce=()=>{if(motion.matches)dismiss('reduced_motion');};
 if(motion.matches){emit('reduced_motion');return;}
 if(document.visibilityState!=='visible'||window.scrollY>40)return;
 function seek(){if(stopped||!introDone||video.seeking||!Number.isFinite(video.duration))return;if(Math.abs(video.currentTime-goal)>0.035){try{video.currentTime=goal;}catch{dismiss('error');}}}
 function update(){raf=0;if(stopped||!introDone)return;const r=root.getBoundingClientRect();const travel=root.offsetHeight-root.querySelector('[data-film-stage]').offsetHeight;const p=scrollProgress(r.top,travel);goal=filmTime(video.duration,p);if(p>0.015)emit('scroll_start');for(const m of [25,50,75,100])if(p>=m/100)emit(String(m));if(p>=0.999)emit('reveal');seek();}
 function queue(){if(!raf)raf=requestAnimationFrame(update);}
 function finishIntro(){if(stopped||introDone)return;introDone=true;clearTimeout(timeout);video.pause();hint.hidden=false;status.hidden=true;emit('intro_complete');queue();}
 video.addEventListener('loadedmetadata',()=>{if(stopped)return;if(!Number.isFinite(video.duration)||video.duration<3){dismiss('error');return;}video.muted=true;video.play().then(()=>{if(stopped){video.pause();return;}started=true;emit('start');}).catch(()=>dismiss('error'));},{once:true});
 video.addEventListener('timeupdate',()=>{if(started&&!introDone&&video.currentTime>=INTRO_SECONDS)finishIntro();});
 video.addEventListener('seeked',seek);video.addEventListener('error',()=>dismiss('error'),{once:true});video.addEventListener('waiting',()=>{if(started)emit('stall');});
 skip.addEventListener('click',()=>dismiss('skip',true));motion.addEventListener?.('change',reduce);window.addEventListener('scroll',queue,{passive:true});window.addEventListener('resize',queue,{passive:true});
 root.hidden=false;video.src=root.dataset.video;video.load();timeout=window.setTimeout(()=>{if(!introDone)dismiss('error');},12000);
}
