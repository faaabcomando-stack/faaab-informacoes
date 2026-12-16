'use strict';
(()=>{
 const key='faaab.profile.display.v1',el=document.querySelector('[data-account-header]');
 if(!el)return;
 // Display only. Never store a session token, Discord credential, financial data or authority here.
 const valid=p=>p&&typeof p.name==='string'&&p.name.length<=80&&Number.isSafeInteger(p.until)&&p.until>Date.now()&&p.until<=Date.now()+31*86400000&&typeof p.avatar==='string'&&(!p.avatar||/^https:\/\/cdn\.discordapp\.com\/(?:avatars\/\d{17,20}\/(?:a_)?[a-f0-9]{32}\.png|embed\/avatars\/[0-5]\.png)(?:\?size=\d+)?$/i.test(p.avatar));
 let p=null;
 try{
  const h=location.hash;
  if(h==='#sair-conta'){localStorage.removeItem(key);history.replaceState(null,'',location.pathname+location.search);}
  else if(h.startsWith('#conta=')){try{const d=JSON.parse(decodeURIComponent(h.slice(7)));if(valid(d))localStorage.setItem(key,JSON.stringify(d));else localStorage.removeItem(key)}finally{history.replaceState(null,'',location.pathname+location.search)}}
  p=JSON.parse(localStorage.getItem(key)||'null');if(!valid(p)){localStorage.removeItem(key);p=null}
 }catch{}
 if(!p)return;
 el.dataset.profile='yes';el.title='Minha conta Discord — '+p.name;el.setAttribute('aria-label','Abrir minha conta Discord: '+p.name);
 const image=el.querySelector('img'),placeholder=el.querySelector('svg');
 if(p.avatar){image.addEventListener('load',()=>{image.hidden=false;placeholder.hidden=true},{once:true});image.addEventListener('error',()=>{image.hidden=true;placeholder.hidden=false},{once:true});image.src=p.avatar;}
})();
