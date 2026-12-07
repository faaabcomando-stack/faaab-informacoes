(()=>{"use strict";const q=document.querySelector("#rank-search"),status=document.querySelector("#rank-search-status");if(q&&status){const normalize=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();const sections=[...document.querySelectorAll(".force-section")];const update=()=>{const term=normalize(q.value);let total=0;for(const section of sections){let count=0;for(const group of section.querySelectorAll(".rank-group")){let groupCount=0;for(const link of group.querySelectorAll(".rank-list a")){const match=normalize(link.textContent+" "+section.dataset.name+" "+group.dataset.group).includes(term);link.hidden=!match;if(match){count++;groupCount++}}group.hidden=!groupCount}section.hidden=!count;total+=count}status.textContent=total+" ficha"+(total===1?"":"s")+" encontrada"+(total===1?"":"s")};q.addEventListener("input",update);update()}for(const img of document.querySelectorAll(".figure img")){const fail=()=>{if(img.hidden)return;img.hidden=true;img.closest(".figure")?.classList.add("figure-pending");const note=document.createElement("small");note.textContent="Imagem externa indisponível. Consulte a fonte indicada abaixo.";img.after(note)};img.addEventListener("error",fail,{once:true});if(img.complete&&!img.naturalWidth)fail()}})();

(() => {
  "use strict";
  const nav = document.querySelector(".rank-tabs");
  if (!nav) return;
  const tabs = [...nav.querySelectorAll("a")];
  const panels = tabs.map(tab => document.getElementById(tab.hash.slice(1)));
  if (!tabs.length || panels.some(panel => !panel)) return;
  nav.setAttribute("role", "tablist");
  tabs.forEach((tab, i) => {
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", panels[i].id);
    panels[i].setAttribute("role", "tabpanel");
    panels[i].setAttribute("aria-labelledby", tab.id);
    panels[i].tabIndex = 0;
  });
  function activate(index, focus = false) {
    tabs.forEach((tab, i) => {
      tab.setAttribute("aria-selected", String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
      panels[i].hidden = i !== index;
    });
    if (focus) tabs[index].focus();
  }
  function fromURL() {
    const id = location.hash.slice(1);
    const target = document.getElementById(id);
    const index = panels.findIndex(panel => panel === target || (target && panel.contains(target)));
    activate(index < 0 ? 0 : index);
    if (index >= 0 && target !== panels[index]) target.scrollIntoView();
  }
  function select(index) {
    if (location.hash !== tabs[index].hash) history.pushState(null, "", tabs[index].hash);
    activate(index, true);
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      select(i);
    });
    tab.addEventListener("keydown", event => {
      const keys = {ArrowRight:(i+1)%tabs.length, ArrowLeft:(i+tabs.length-1)%tabs.length, Home:0, End:tabs.length-1};
      if (event.key === " ") {event.preventDefault(); select(i); return;}
      if (!Object.hasOwn(keys,event.key)) return;
      event.preventDefault();
      select(keys[event.key]);
    });
  });
  window.addEventListener("hashchange", fromURL);
  window.addEventListener("popstate", fromURL);
  fromURL();
})();
