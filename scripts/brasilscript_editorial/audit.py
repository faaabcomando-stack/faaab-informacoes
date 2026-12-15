"""FAAAB editorial audit. Heuristics identify review candidates, not AI authorship."""
import argparse, collections, concurrent.futures, hashlib, html, json, re, time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit,urljoin
import xml.etree.ElementTree as ET

BASE="https://faaabcomando-stack.github.io/faaab-informacoes/"
PHRASES={
"placeholder":r"\b(?:em breve|a definir|a preencher|em preparação|a cadastrar|não cadastrada|não cadastrado|pendente de referência|referência pendente|imagem pendente|informação pendente|conteúdo em construção|aguardando definição)\b",
"process_note":r"\b(?:não foi inventad[oa]|não foram inventad[oa]s|sem inventar|não confundir|não inventa|dados ainda não|modelo de página|página piloto|referência visual provisória)\b",
"generic_intro":r"\b(?:conheça a organização|consulte a estrutura|portal institucional|organização e carreira|estrutura e funcionamento|informações e orientações)\b",
}
def normalize(s):
    return re.sub(r"\s+"," ",s).strip()
class Page(HTMLParser):
    VOID=set("area base br col embed hr img input link meta param source track wbr".split())
    def __init__(self, data):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.blocks=[];self.current=[];self.main=[];self.all=[];self.headings=[];self.title=[];self.classes=collections.Counter();self.links=[];self.images=[];self.styles=[];self.inline_styles=0
        self.feed(data)
    def excluded(self):
        return any(x[0] in {"script","style","noscript","nav","footer","header","template","svg","head"} or x[1] for x in self.stack)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);hidden=("hidden" in a or a.get("aria-hidden")=="true")
        self.classes.update(a.get("class","").split())
        if tag=="link" and "stylesheet" in a.get("rel","").split():self.styles.append(a.get("href",""))
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if tag=="img":self.images.append({"src":a.get("src",""),"alt":a.get("alt"),"decorative":a.get("alt")==""})
        if "style" in a:self.inline_styles+=1
        if tag not in self.VOID:self.stack.append((tag,hidden))
        if tag in {"p","h1","h2","h3","li","dt","dd"} and not self.excluded():self.current.append([tag,[]])
    def handle_endtag(self,tag):
        if self.current and self.current[-1][0]==tag:
            t,parts=self.current.pop();s=normalize(" ".join(parts))
            if s:
                self.blocks.append((t,s))
                if t.startswith("h"):self.headings.append((t,s))
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:self.stack=self.stack[:i];break
    def handle_data(self,data):
        t=normalize(data)
        if not t:return
        if any(x[0]=="title" for x in self.stack):self.title.append(t)
        if self.excluded():return
        self.all.append(t)
        if any(x[0]=="main" for x in self.stack):self.main.append(t)
        for item in self.current:item[1].append(t)
def fetch(url):
    if not url.startswith(BASE):raise ValueError("URL fora do escopo")
    with urlopen(Request(url,headers={"User-Agent":"FAAAB-Editorial-Audit/1.0"}),timeout=20) as r:
        if not r.geturl().startswith(BASE):raise ValueError("redirecionamento externo")
        return r.read(4_000_001).decode("utf-8","replace")
def inspect(url,loader=fetch):
    try:
        p=Page(loader(url));text=normalize(" ".join(p.main or p.all))
        phrases={}
        for key,pattern in PHRASES.items():
            hits=[]
            for block in dict.fromkeys(s for tag,s in p.blocks):
                if re.search(pattern,block,re.I):hits.append(block[:220])
            phrases[key]=hits
        cards=sum(n for k,n in p.classes.items() if k in {"fx-card","news-card","rank-panel","panel","school-entry","unit-group","publication-slot","small-news","department"})
        ornaments=sum(n for k,n in p.classes.items() if k in {"texture","visual-watermark","eyebrow","fx-eyebrow","v3-label","ed-kicker","publication-eyebrow","visual-kicker","fx-tag"})
        missing=sum(x["alt"] is None for x in p.images)
        words=len(re.findall(r"\b\w+\b",text))
        return {"url":url,"title":" ".join(p.title),"h1":[s for t,s in p.headings if t=="h1"],"words":words,"cards":cards,"ornaments":ornaments,"inline_styles":p.inline_styles,"missing_alt":missing,"clean_css":any("editorial-clean.css" in s for s in p.styles),"phrases":phrases,"paragraphs":[s for t,s in p.blocks if t=="p" and len(s)>=65],"fingerprint":hashlib.sha256(text.casefold().encode()).hexdigest(),"main_text":text}
    except Exception as e:return {"url":url,"error":str(e)}
def run():
    xml=ET.fromstring(fetch(BASE+"sitemap.xml"))
    urls=sorted(set(n.text for n in xml.findall("{*}url/{*}loc") if n.text))
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:rows=list(pool.map(inspect,urls))
    good=[r for r in rows if "error" not in r];err=[r for r in rows if "error" in r]
    duplicate=collections.defaultdict(list);paragraphs=collections.defaultdict(set)
    for r in good:
        if r["words"]>20:duplicate[r["fingerprint"]].append(r["url"])
        for p in r["paragraphs"]:paragraphs[p].add(r["url"])
    duplicates=[v for v in duplicate.values() if len(v)>1]
    repeated=sorted([(p,sorted(u)) for p,u in paragraphs.items() if len(u)>=3],key=lambda x:-len(x[1]))
    def short(u):return u.removeprefix(BASE) or "/"
    # High-priority findings are factual diagnostics; do not infer AI authorship.
    findings=[]
    for r in good:
        signals=[]
        for key in ("placeholder","process_note"):
            if r["phrases"][key]:signals.append(key+":"+str(len(r["phrases"][key])))
        if r["words"]<90:signals.append("short_content")
        if len(r["h1"])!=1:signals.append("h1_count:"+str(len(r["h1"])))
        if r["missing_alt"]:signals.append("missing_alt:"+str(r["missing_alt"]))
        if r["cards"]>=9:signals.append("many_cards:"+str(r["cards"]))
        if r["ornaments"]>=5:signals.append("ornaments:"+str(r["ornaments"]))
        if signals:findings.append({"page":short(r["url"]),"signals":signals,"words":r["words"],"examples":(r["phrases"]["placeholder"]+r["phrases"]["process_note"])[:3]})
    report={"scope":"all canonical sitemap pages; static HTML, not rendered browser or AI detector","urls":len(urls),"checked":len(good),"errors":err,"summary":{"clean_css":sum(r["clean_css"] for r in good),"placeholder_pages":sum(bool(r["phrases"]["placeholder"]) for r in good),"process_note_pages":sum(bool(r["phrases"]["process_note"]) for r in good),"generic_intro_pages":sum(bool(r["phrases"]["generic_intro"]) for r in good),"short_pages":sum(r["words"]<90 for r in good),"many_cards_pages":sum(r["cards"]>=9 for r in good),"ornament_pages":sum(r["ornaments"]>=5 for r in good),"missing_alt_pages":sum(bool(r["missing_alt"]) for r in good),"h1_review_pages":sum(len(r["h1"])!=1 for r in good),"exact_duplicate_groups":len(duplicates),"repeated_paragraphs":len(repeated)},"duplicate_groups":[[short(u) for u in v] for v in duplicates],"repeated_paragraphs":[{"text":p,"count":len(u),"pages":[short(x) for x in u]} for p,u in repeated],"findings":findings,"pages":[{k:v for k,v in r.items() if k!="main_text"} for r in rows]}
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,default=Path("editorial-audit.json"));o=a.parse_args()
    report=run();o.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("EDITORIAL_SUMMARY "+json.dumps({k:report[k] for k in ("scope","urls","checked","errors","summary")},ensure_ascii=False))
    for d in report["duplicate_groups"]:print("EXACT_DUPLICATE "+json.dumps(d,ensure_ascii=False))
    for p in report["repeated_paragraphs"][:15]:print("REPEATED "+json.dumps({"text":p["text"],"count":p["count"],"examples":p["pages"][:4]},ensure_ascii=False))
    ranked=sorted(report["findings"],key=lambda x:(bool(x["examples"]),len(x["signals"])),reverse=True)
    for f in ranked[:35]:print("REVIEW "+json.dumps(f,ensure_ascii=False))
    if report["errors"]:raise SystemExit(1)
