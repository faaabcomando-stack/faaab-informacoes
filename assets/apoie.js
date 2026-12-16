'use strict';
(async()=>{const el=id=>document.getElementById(id),money=n=>(n/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});try{const r=await fetch('https://faaab-bot.go.altare.global/portal/public-finance',{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(8000)});if(!r.ok)throw Error();const d=await r.json();if(![d.goal,d.received,d.spent,d.balance].every(Number.isSafeInteger)||d.goal<=0||d.received<0||d.spent<0||d.balance!==d.received-d.spent)throw Error();el('fund-status').textContent=d.updated?'Atualizado em '+new Date(d.updated).toLocaleDateString('pt-BR'):'Nenhuma movimentação registrada ainda.';el('fund-balance').textContent=money(d.balance);el('fund-goal').textContent=money(d.goal);el('fund-progress').value=Math.max(0,Math.min(100,100*d.balance/d.goal));el('fund-details').textContent='Receitas '+money(d.received)+' · Despesas '+money(d.spent);el('fund-data').hidden=false;const rank=Array.isArray(d.ranking)?d.ranking.slice(0,100):[];const list=el('ranking-rows');for(const r of rank){if(!Number.isInteger(r.position)||r.position<1||r.position>100||!Number.isInteger(r.level)||r.level<1||r.level>100||typeof r.alias!=='string'||r.alias.length>32)continue;const tr=document.createElement('tr');for(const v of [r.position,r.alias,'Nível '+r.level]){const td=document.createElement('td');td.textContent=v;tr.append(td)}list.append(tr)}el('ranking-status').textContent=list.children.length?list.children.length+' apoiadores optaram por participar.':'Ainda não há apoiadores públicos no ranking.';const s=d.sponsor;if(s&&typeof s.name==='string'&&s.name.length<=80&&typeof s.description==='string'&&s.description.length<=160){try{const u=new URL(s.url);if(u.protocol==='https:'&&!u.username&&!u.password){el('sponsor-name').textContent=s.name;el('sponsor-description').textContent=s.description;el('sponsor-link').href=u.href;el('sponsor-section').hidden=false}}catch{}}if(/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(d.pix||'')&&typeof d.beneficiary==='string'&&d.beneficiary){el('pix-beneficiary').textContent=d.beneficiary;el('pix-key').value=d.pix;el('pix-data').hidden=false;el('pix-status').textContent='Pix disponível.';el('copy-pix').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(d.pix);el('pix-status').textContent='Chave copiada.'}catch{el('pix-key').select();el('pix-status').textContent='Selecione e copie a chave.'}})}else el('pix-status').textContent='O Pix ainda não foi habilitado.'}catch{el('ranking-status').textContent='Ranking temporariamente indisponível.';el('fund-status').textContent='Prestação de contas temporariamente indisponível.';el('pix-status').textContent='Não realize transferências enquanto a chave oficial estiver indisponível.'}})();
(()=>{
 const el=id=>document.getElementById(id);
 const symbols=['◆','▲','●','■','✦','✚','⬟','✺'];
 let cards=[],opened=[],matches=0,locked=false,round=0,moves=0;
 function shuffle(a){for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
 function memory(){
  const current=++round;cards=shuffle([...symbols,...symbols]);opened=[];matches=0;locked=false;moves=0;
  const board=el('memory-board');board.replaceChildren();el('memory-status').textContent='Encontre os oito pares.';
  cards.forEach((symbol,index)=>{const button=document.createElement('button');button.type='button';button.className='game-tile';button.textContent='?';button.setAttribute('aria-label','Carta '+(index+1));board.append(button);
   button.addEventListener('click',()=>{
    if(locked||button.disabled||opened.some(x=>x.index===index))return;
    button.textContent=symbol;button.setAttribute('aria-label','Carta '+(index+1)+': '+symbol);opened.push({index,button});
    if(opened.length!==2)return;moves++;const [a,b]=opened;
    if(cards[a.index]===cards[b.index]){for(const x of opened){x.button.disabled=true;x.button.classList.add('matched')}opened=[];matches++;el('memory-status').textContent=matches===8?'Desafio concluído em '+moves+' tentativas!':matches+' de 8 pares encontrados.'}
    else{locked=true;setTimeout(()=>{if(current!==round)return;for(const x of [a,b]){x.button.textContent='?';x.button.setAttribute('aria-label','Carta '+(x.index+1))}opened=[];locked=false},700)}
   })
  })
 }
 let tiles=[],steps=0;
 const goal=[1,2,3,4,5,6,7,8,0];
 function adjacent(a,b){return Math.abs(Math.floor(a/3)-Math.floor(b/3))+Math.abs(a%3-b%3)===1}
 function routeDraw(){
  const board=el('route-board');board.replaceChildren();const solved=tiles.every((v,i)=>v===goal[i]);
  el('route-status').textContent=solved?'Rota organizada em '+steps+' movimentos!':steps+' movimentos.';
  tiles.forEach((v,i)=>{const button=document.createElement('button');button.type='button';button.className='game-tile'+(v?'':' blank');button.textContent=v||'';button.setAttribute('aria-label',v?'Mover peça '+v:'Espaço vazio');button.disabled=!v||!adjacent(i,tiles.indexOf(0))||solved;button.addEventListener('click',()=>{const j=tiles.indexOf(0);if(!adjacent(i,j))return;[tiles[i],tiles[j]]=[tiles[j],tiles[i]];steps++;routeDraw()});board.append(button)})
 }
 function route(){tiles=[...goal];steps=0;let previous=-1;for(let k=0;k<36;k++){const empty=tiles.indexOf(0),choices=tiles.map((v,i)=>i).filter(i=>adjacent(i,empty)&&i!==previous);const next=choices[Math.floor(Math.random()*choices.length)];[tiles[empty],tiles[next]]=[tiles[next],tiles[empty]];previous=empty}if(tiles.every((v,i)=>v===goal[i]))[tiles[7],tiles[8]]=[tiles[8],tiles[7]];routeDraw()}
 el('memory-reset').addEventListener('click',memory);el('route-reset').addEventListener('click',route);memory();route();
})();
