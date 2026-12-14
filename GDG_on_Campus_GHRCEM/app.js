
document.addEventListener('DOMContentLoaded',()=>{
 const progress=document.querySelector('.scroll-progress span');
 const updateProgress=()=>{if(!progress)return;const max=document.documentElement.scrollHeight-window.innerHeight;progress.style.width=(max>0?(window.scrollY/max)*100:0)+'%';};
 window.addEventListener('scroll',updateProgress,{passive:true});updateProgress();
 const art=document.querySelector('.hero-art');
 if(art && window.matchMedia('(pointer:fine)').matches && !window.matchMedia('(prefers-reduced-motion: reduce)').matches){
  const move=e=>{const r=art.getBoundingClientRect();const x=(e.clientX-r.left)/r.width-.5;const y=(e.clientY-r.top)/r.height-.5;art.style.setProperty('--mx',(x*12)+'px');art.style.setProperty('--my',(y*12)+'px');};
  art.addEventListener('mousemove',move);art.addEventListener('mouseleave',()=>{art.style.setProperty('--mx','0px');art.style.setProperty('--my','0px')});
 }

 const toggle=document.querySelector('.menu-toggle'),links=document.querySelector('.navlinks');
 if(toggle&&links){toggle.addEventListener('click',()=>{const open=links.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));toggle.textContent=open?'×':'☰'});links.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{links.classList.remove('open');toggle.setAttribute('aria-expanded','false');toggle.textContent='☰'}))}
 const observer=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('visible');observer.unobserve(e.target)}}),{threshold:.12});
 document.querySelectorAll('.reveal').forEach(el=>observer.observe(el));
 document.querySelectorAll('[data-track]').forEach(btn=>btn.addEventListener('click',()=>{
  document.querySelectorAll('[data-track]').forEach(b=>b.classList.remove('selected'));btn.classList.add('selected');
  const detail=document.querySelector('#track-detail');
  if(detail){const label=detail.querySelector('.live-label');detail.innerHTML='';if(label)detail.appendChild(label);const title=document.createElement('strong');title.textContent=btn.dataset.title;const p=document.createElement('p');p.textContent=btn.dataset.description;detail.append(title,p);}
 }));
 document.querySelectorAll('[data-filter]').forEach(btn=>btn.addEventListener('click',()=>{document.querySelectorAll('[data-filter]').forEach(b=>b.classList.remove('active'));btn.classList.add('active');const label=document.querySelector('#event-filter-label');if(label)label.textContent=btn.dataset.filter==='all'?'All categories':btn.dataset.filter+' events';}));
 const form=document.querySelector('#member-form');if(form){form.addEventListener('submit',e=>{e.preventDefault();if(!form.reportValidity())return;const interests=[...form.querySelectorAll('input[name="interests"]:checked')];if(!interests.length){document.querySelector('#interest-error').textContent='Please select at least one technical interest.';return;}document.querySelector('#interest-error').textContent='';document.querySelector('#form-success').classList.add('show');document.querySelector('#form-success').scrollIntoView({behavior:'smooth',block:'nearest'});form.reset();});}
 const notify=document.querySelector('#notify-form');if(notify)notify.addEventListener('submit',e=>{e.preventDefault();if(!notify.reportValidity())return;const msg=document.querySelector('#notify-message');if(msg)msg.textContent='Thanks! This is a frontend preview; connect an email service to collect subscriptions.';notify.reset();});
 const toast=document.querySelector('.toast');document.querySelectorAll('[data-toast]').forEach(b=>b.addEventListener('click',()=>{if(toast){toast.textContent=b.dataset.toast;toast.classList.add('show');setTimeout(()=>toast.classList.remove('show'),2600)}}));
  // GDG intro transition
 const intro = document.getElementById('gdgIntro');

 if (intro) {
     setTimeout(() => {
         intro.remove();
         document.body.classList.remove('intro-active');
     }, 3000);
 }
});
