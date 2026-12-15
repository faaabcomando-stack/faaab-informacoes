"""Rendered-browser sample for editorial review, not authorship detection."""
import json,re
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE="https://faaabcomando-stack.github.io/faaab-informacoes/"
PAGES=["","hierarquia.html","patentes/","exercito/","marinha/","aeronautica/","bombeiros/","policia-militar/","ensino/","acervo/","governo/","ministerio-defesa/","publicacoes.html"]
OUT=Path("editorial-visual");OUT.mkdir(exist_ok=True)
JS=r"""() => {
 const visible=e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0};
 const main=document.querySelector('main')||document.body;
 const els=[...main.querySelectorAll('*')].filter(visible);
 const cardSizes=new Map();
 let shadows=0,rounded=0,glass=0,gradients=0;
 for(const e of els){
  const s=getComputedStyle(e),r=e.getBoundingClientRect();
  if(r.width>=80&&r.height>=60){
   if(s.boxShadow!=='none')shadows++;
   if(parseFloat(s.borderTopLeftRadius)>=12)rounded++;
   if(s.backdropFilter&&s.backdropFilter!=='none')glass++;
   if(s.backgroundImage.includes('gradient('))gradients++;
   if(e.matches('.fx-card,.news-card,.rank-panel,.panel,.school-entry,.unit-group,.publication-slot,.small-news,.department')){
    const key=Math.round(r.width/12)*12+'x'+Math.round(r.height/12)*12;
    cardSizes.set(key,(cardSizes.get(key)||0)+1);
   }
  }
 }
 const broken=[...document.images].filter(e=>visible(e)&&e.complete&&!e.naturalWidth).map(e=>e.getAttribute('src'));
 return {viewport:innerWidth,document_width:document.documentElement.scrollWidth,horizontal_overflow:document.documentElement.scrollWidth>innerWidth+2,h1:[...main.querySelectorAll('h1')].filter(visible).map(e=>({text:e.innerText,font:getComputedStyle(e).fontSize})),visible_words:main.innerText.split(/\s+/).filter(Boolean).length,shadows,rounded,glass,gradients,repeated_card_sizes:[...cardSizes.entries()].filter(x=>x[1]>=4),broken_images:broken.slice(0,20)};
}"""
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
 for width,height,label in [(1366,900,"desktop"),(390,844,"mobile")]:
  context=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,reduced_motion="reduce")
  for i,path in enumerate(PAGES):
   page=context.new_page();errors=[]
   page.on("pageerror",lambda e:errors.append(str(e)[:300]))
   try:
    response=page.goto(BASE+path,wait_until="domcontentloaded",timeout=25000)
    page.wait_for_timeout(900)
    r=page.evaluate(JS);r.update(page=path or "/",device=label,status=response.status if response else None,js_errors=errors[:10])
    page.screenshot(path=str(OUT/f"{label}-{i:02d}.png"),full_page=False,animations="disabled",timeout=15000)
   except Exception as e:r={"page":path or "/","device":label,"error":str(e)[:500]}
   finally:page.close()
   results.append(r);print("VISUAL_REVIEW "+json.dumps(r,ensure_ascii=False),flush=True)
  context.close()
 browser.close()
(OUT/"report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
print("VISUAL_SUMMARY "+json.dumps({"checks":len(results),"errors":sum("error" in r for r in results),"overflow":sum(bool(r.get("horizontal_overflow")) for r in results),"broken_images":sum(len(r.get("broken_images",[])) for r in results),"js_error_pages":sum(bool(r.get("js_errors")) for r in results)}))
