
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
 const formatApiError=(res,data,duplicateFallback)=>{
  if(res.status===429){
   return (data&&typeof data.detail==='string'&&data.detail)||'Too many requests. Please wait a moment and try again.';
  }
  if(res.status===409){
   return (data&&typeof data.detail==='string'&&data.detail)||duplicateFallback;
  }
  if(res.status===422){
   if(data&&Array.isArray(data.detail)&&data.detail.length){
    return data.detail.map(item=>{
     const loc=Array.isArray(item?.loc)?item.loc.filter(p=>p!=='body').join('.'):'';
     const rawMsg=(item&&item.msg?String(item.msg):'Invalid input.').replace(/^Value error,\s*/i,'');
     return loc?`${loc}: ${rawMsg}`:rawMsg;
    }).join(' ');
   }
   if(data&&typeof data.detail==='string')return data.detail;
   return 'Invalid input. Please check your details and try again.';
  }
  if(res.status>=500){
   return 'Server error while submitting your request. Please try again later.';
  }
  if(data&&typeof data.detail==='string')return data.detail;
  return 'Unable to submit your request. Please check your details and try again.';
 };

 const form=document.querySelector('#member-form');
 if(form){
  form.addEventListener('submit',async e=>{
   e.preventDefault();
   const interestErr=document.querySelector('#interest-error');
   const successBox=document.querySelector('#form-success');
   const errorBox=document.querySelector('#form-error');
   if(interestErr)interestErr.textContent='';
   if(successBox)successBox.classList.remove('show');
   if(errorBox){errorBox.style.display='none';errorBox.textContent='';}
   if(!form.reportValidity())return;
   const interests=[...form.querySelectorAll('input[name="interests"]:checked')].map(el=>el.value);
   if(!interests.length){
    if(interestErr)interestErr.textContent='Please select at least one technical interest.';
    return;
   }
   const payload={
    fullname:(form.querySelector('[name="fullname"]')?.value||'').trim(),
    email:(form.querySelector('[name="email"]')?.value||'').trim(),
    phone:(form.querySelector('[name="phone"]')?.value||'').trim(),
    department:form.querySelector('[name="department"]')?.value||'',
    year:form.querySelector('[name="year"]')?.value||'',
    interests,
    reason:(form.querySelector('[name="reason"]')?.value||'').trim(),
    website:(form.querySelector('[name="website"]')?.value||'').trim()
   };
   const submitBtn=form.querySelector('button[type="submit"]');
   const originalLabel=submitBtn?submitBtn.textContent:'';
   if(submitBtn){submitBtn.disabled=true;submitBtn.textContent='Submitting...';}
   try{
    const res=await fetch('/api/register',{
     method:'POST',
     headers:{'Content-Type':'application/json'},
     body:JSON.stringify(payload)
    });
    const data=await res.json().catch(()=>null);
    if(res.status===201){
     if(successBox){
      successBox.classList.add('show');
      successBox.scrollIntoView({behavior:'smooth',block:'nearest'});
     }
     form.reset();
     return;
    }
    if(errorBox){
     errorBox.textContent=formatApiError(res,data,'This email is already registered.');
     errorBox.style.display='block';
     errorBox.scrollIntoView({behavior:'smooth',block:'nearest'});
    }
   }catch(_err){
    if(errorBox){
     errorBox.textContent='Network or server error while submitting registration. Please try again.';
     errorBox.style.display='block';
    }
   }finally{
    if(submitBtn){submitBtn.disabled=false;submitBtn.textContent=originalLabel;}
   }
  });
 }

 const joinForm=document.querySelector('#joinTeamForm');
 if(joinForm){
  joinForm.addEventListener('submit',async e=>{
   e.preventDefault();
   const feedback=document.querySelector('#join-team-feedback');
   const showFeedback=(text,isError)=>{
    if(!feedback)return;
    feedback.textContent=text;
    feedback.style.display='block';
    feedback.style.background=isError?'#fcebea':'#e8f5eb';
    feedback.style.border=isError?'1px solid #f5c2be':'1px solid #c8e6cf';
    feedback.style.color=isError?'#b3261e':'#176b32';
    feedback.scrollIntoView({behavior:'smooth',block:'nearest'});
   };
   if(feedback){feedback.style.display='none';feedback.textContent='';}
   if(!joinForm.reportValidity())return;
   const payload={
    name:(joinForm.querySelector('[name="name"]')?.value||'').trim(),
    email:(joinForm.querySelector('[name="email"]')?.value||'').trim(),
    year:joinForm.querySelector('[name="year"]')?.value||'',
    domain:joinForm.querySelector('[name="domain"]')?.value||'',
    reason:(joinForm.querySelector('[name="reason"]')?.value||'').trim(),
    website:(joinForm.querySelector('[name="website"]')?.value||'').trim()
   };
   const submitBtn=joinForm.querySelector('button[type="submit"]');
   const originalLabel=submitBtn?submitBtn.textContent:'';
   if(submitBtn){submitBtn.disabled=true;submitBtn.textContent='Submitting...';}
   try{
    const res=await fetch('/api/join-team',{
     method:'POST',
     headers:{'Content-Type':'application/json'},
     body:JSON.stringify(payload)
    });
    const data=await res.json().catch(()=>null);
    if(res.status===201){
     showFeedback('Application submitted successfully! Thank you for applying to the GDG on Campus GHRCEM team.',false);
     joinForm.reset();
     return;
    }
    showFeedback(formatApiError(res,data,'An application with this email already exists.'),true);
   }catch(_err){
    showFeedback('Network or server error while submitting application. Please try again.',true);
   }finally{
    if(submitBtn){submitBtn.disabled=false;submitBtn.textContent=originalLabel;}
   }
  });
 }
 const notify=document.querySelector('#notify-form');if(notify)notify.addEventListener('submit',e=>{e.preventDefault();if(!notify.reportValidity())return;const msg=document.querySelector('#notify-message');if(msg)msg.textContent='Thanks! You are subscribed for updates.';notify.reset();});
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
