"""Compare 20 actual built pages, before and after targeted editorial edits."""
import functools, http.server, json, threading, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import montar_site as site
import refine_twenty as target

OUT=Path("review-twenty");OUT.mkdir(exist_ok=True)
original=target.refine_twenty
before={}
def snapshot(dest):
    for rel in target.RULES:before[rel]=(dest/rel).read_text(encoding="utf-8")
    return original(dest)
target.refine_twenty=snapshot
site.build()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(site.DEST)))
threading.Thread(target=server.serve_forever,daemon=True).start()
BASE=f"http://127.0.0.1:{server.server_port}/"
JS=r"""() => {
 const visible=e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0};
 const main=document.querySelector('main')||document.body;
 const els=[...main.querySelectorAll('*')].filter(visible);
 const counts={shadows:0,rounded:0,glass:0,gradients:0};
 for(const e of els){const s=getComputedStyle(e),r=e.getBoundingClientRect();if(r.width>=80&&r.height>=60){if(s.boxShadow!=='none')counts.shadows++;if(parseFloat(s.borderTopLeftRadius)>=12)counts.rounded++;if(s.backdropFilter&&s.backdropFilter!=='none')counts.glass++;if(s.backgroundImage.includes('gradient('))counts.gradients++;}}
 const get=(q,root=document)=>[...root.querySelectorAll(q)].filter(visible);
 const labels=get('.v3-label,.fx-eyebrow,.eyebrow,.publication-eyebrow,.portal-context',main).map(e=>e.innerText.trim()).filter(Boolean);
 const routes=get('.ed-route,.fx-breadcrumb,.crumb,.breadcrumb,.breadcrumbs');
 const fragments=get('nav.nav a[href^="#"],nav.fx-nav a[href^="#"],nav.v3-nav a[href^="#"]');
 const repeated=new Map();
 for(const e of get('a[href]',main)){const u=new URL(e.href);if(u.origin!==location.origin)continue;const key=u.pathname.replace(/index\.html$/,'')+u.search+u.hash;repeated.set(key,(repeated.get(key)||0)+1)}
 const cards=get('.fx-card,.school-entry,.news-card,.publication-slot,.r-grid a,.f-grid a',main);
 const sizes=new Map();for(const e of cards){const r=e.getBoundingClientRect(),k=Math.round(r.width/12)*12+'x'+Math.round(r.height/12)*12;sizes.set(k,(sizes.get(k)||0)+1);}
 const broken=[...document.images].filter(e=>visible(e)&&e.complete&&!e.naturalWidth).map(e=>e.getAttribute('src'));
 const placeholders=get('.publication-slot,.publication-carousel,.fx-uniform-view,.no-insignia',main).filter(e=>!e.innerText.trim()&&!e.querySelector('img,a,video')).length;
 const text=main.innerText.trim();
 return {...counts,labels,folder_paths:routes.length,menu_fragments:fragments.map(e=>e.innerText),repeated_links:[...repeated].filter(x=>x[1]>=3),cards:cards.length,repeated_card_groups:[...sizes].filter(x=>x[1]>=4),empty_placeholders:placeholders,words:text.split(/\s+/).filter(Boolean).length,h1:get('h1').map(e=>e.innerText.trim()),oversized_titles:get('h1',main).filter(e=>parseFloat(getComputedStyle(e).fontSize)>58).map(e=>e.innerText),overflow:document.documentElement.scrollWidth>innerWidth+2,broken_images:broken,main_excerpt:text.slice(0,450)};
}"""
rows=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
    for phase,width,height in [("before",1366,900),("after",1366,900),("mobile",390,844)]:
        ctx=browser.new_context(viewport={"width":width,"height":height},reduced_motion="reduce",device_scale_factor=1)
        for i,rel in enumerate(target.RULES):
            page=ctx.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)[:180]))
            url=BASE+rel
            if phase=="before":
                markup=before[rel]
                def respond(route):
                    route.fulfill(status=200,content_type="text/html; charset=utf-8",body=markup)
                page.route(url,respond)
            try:
                response=page.goto(url,wait_until="domcontentloaded",timeout=15000)
                page.wait_for_timeout(350)
                result=page.evaluate(JS);result.update(page=rel,phase=phase,status=response.status if response else None,js_errors=errors)
                page.screenshot(path=str(OUT/f"{phase}-{i+1:02d}.png"),animations="disabled",timeout=10000)
                if rel=="index.html" and phase in ("after","mobile"):
                    if phase=="mobile":page.locator("[data-menu-toggle]").click(timeout=5000)
                    page.locator('nav[data-menu] a[href="publicacoes.html"]').click(timeout=5000)
                    page.wait_for_url("**/publicacoes.html",timeout=5000)
                    expect(page.get_by_role("heading",name="Publicações",exact=True)).to_be_visible(timeout=5000)
                    result["publicacoes_click"]=page.url.endswith("/publicacoes.html")
                if rel=="publicacoes.html" and phase in ("after","mobile"):
                    expect(page.locator("#publication-status")).not_to_have_text("Consultando publicações.",timeout=5000)
                    assert page.evaluate("getComputedStyle(document.body).backgroundImage")== "none", "fundo fotográfico indevido"
                    result["publication_status"]=page.locator("#publication-status").inner_text()
            except Exception as e:result={"page":rel,"phase":phase,"error":str(e)[:300]}
            finally:page.close()
            rows.append(result)
            print("PAGE20 "+json.dumps(result,ensure_ascii=False),flush=True)
        ctx.close()
    # Exercise empty/error/populated states in an isolated browser, never publish mock news.
    ctx=browser.new_context(viewport={"width":1366,"height":900})
    page=ctx.new_page()
    pattern="**/assets/publicacoes-data.json"
    fixture={"id":"teste-local","status":"publicado","data":"2026-12-15","forca":"eb","tipo":"comunicado","titulo":"Teste local — não publicado"}
    def respond_fixture(route):
        route.fulfill(status=200,content_type="application/json",body=json.dumps([fixture]))
    page.route(pattern,respond_fixture)
    page.goto(BASE+"publicacoes.html")
    expect(page.locator("#publication-list a")).to_have_count(1,timeout=5000)
    expect(page.locator("#publication-status")).to_have_text("1 publicação")
    assert "id=teste-local" in page.locator("#publication-list a").get_attribute("href")
    page.unroute(pattern,respond_fixture)
    def respond_failure(route):
        route.fulfill(status=503,body="unavailable")
    page.route(pattern,respond_failure)
    page.reload()
    expect(page.locator("#publication-status")).to_have_text("Não foi possível carregar as publicações.",timeout=5000)
    print("PUBLICATION_STATES_OK empty/list/error (local fixture only)",flush=True)
    ctx.close()
    browser.close()
server.shutdown()
def summarize(phase):
    rr=[r for r in rows if r["phase"]==phase];ok=[r for r in rr if "error" not in r]
    return {"checked":len(ok),"errors":len(rr)-len(ok),"folder_paths":sum(r["folder_paths"] for r in ok),"menu_fragments":sum(len(r["menu_fragments"]) for r in ok),"decorative_labels":sum(len(r["labels"]) for r in ok),"repeated_link_groups":sum(len(r["repeated_links"]) for r in ok),"empty_placeholders":sum(r["empty_placeholders"] for r in ok),"repeated_card_groups":sum(len(r["repeated_card_groups"]) for r in ok),"oversized_titles":sum(len(r["oversized_titles"]) for r in ok),"overflow_pages":sum(r["overflow"] for r in ok),"broken_images":sum(len(r["broken_images"]) for r in ok),"js_error_pages":sum(bool(r["js_errors"]) for r in ok)}
summary={x:summarize(x) for x in ("before","after","mobile")}
(OUT/"report.json").write_text(json.dumps({"summary":summary,"pages":rows},ensure_ascii=False,indent=2),encoding="utf-8")
print("TWENTY_RESULT "+json.dumps(summary,ensure_ascii=False))
if any(summary[x]["errors"] or summary[x]["overflow_pages"] or summary[x]["js_error_pages"] for x in ("after","mobile")):raise SystemExit(1)
