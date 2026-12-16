#!/usr/bin/env python3
"""Publica só arquivos de site. Nenhum .secret, token ou código de servidor.

A pasta _site é o único diretório enviado ao GitHub Pages.
"""
from pathlib import Path
import shutil
import re

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "_site"
WEB_DIRS = {
    "acervo", "aeronautica", "assets", "bombeiros", "chec",
    "diretorias", "ensino", "escolas", "esg", "exercito",
    "governo", "hierarquia-piloto", "marinha", "ministerio-defesa",
    "policia-militar", "portais", "publicacoes", "patentes",
    "verificacao-png", "verificacao-visual",
}
WEB_ROOT = {"index.html", "hierarquia.html", "patente.html", "publicacoes.html", "creditos.html", "privacidade.html", "termos.html", "roblox-connect.html", "apoie.html"}
SUFFIXES = {".html", ".css", ".js", ".json", ".png", ".webp", ".jpg", ".jpeg",
            ".gif", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".txt", ".mp4", ".webm", ".pdf", ".glb"}
BAD_NAMES = {".secret", ".env", ".roblosecurity", "secret", "secret.json",
             "credentials.json", "credentials", "token.txt", "private.json"}


def may_publish(path: Path):
    rel = path.relative_to(ROOT)
    if path.is_symlink() or len(rel.parts) < 2:
        return False
    if rel.parts[0] not in WEB_DIRS:
        return False
    if rel.parts[:3] == ("assets", "comando", "r6"):
        return False
    if path.suffix.lower() == ".glb" and rel.parts[:3] != ("assets", "comando", "titulares"):
        return False
    if any(part.startswith(".") for part in rel.parts):
        return False
    name = path.name.lower()
    if name in BAD_NAMES or name.endswith((".secret", ".env", ".pem", ".key", ".p12")):
        return False
    if path.suffix.lower() not in SUFFIXES:
        return False
    return True



def format_rank_page(page, rel, prefix):
    """A composição da ficha usa os dados publicados, sem criar patentes ou autorizações."""
    if len(rel.parts) != 3:
        return page.replace('<body', '<body class="rank-index"', 1)
    force = rel.parts[1]
    photos = {"eb": "fundo-hierarquia-faaab.webp", "fab": "fundo-fab-hierarquia.webp",
              "mb": "fundo-mb-hierarquia.webp", "cbm": "fundo-cbm-hierarquia.webp",
              "pm": "fundo-pm-hierarquia.webp"}
    if force not in photos:
        raise RuntimeError(f"Força desconhecida: {rel}")
    page = page.replace('<body', f'<body class="rank-article" data-force="{force}"', 1)
    page = page.replace('<div class="hero">', '<div class="hero rank-masthead">', 1)
    page = page.replace('<div class="eyebrow">', f'<div class="eyebrow"><img class="force-crest" src="{prefix}assets/forcas/{force}.png" alt="" width="32" height="32">', 1)
    page = page.replace('<aside class="figure">', '<aside class="figure" aria-label="Insígnia da patente">', 1)
    # Não exibir um grande cartão vazio nem confundir brasão institucional e insígnia.
    if 'class="no-insignia"' in page:
        page = re.sub(r'<span class="no-insignia"[^>]*>.*?</span>', '', page, count=1, flags=re.S)
        page = page.replace('<aside class="figure" aria-label="Insígnia da patente">', '<aside class="figure figure-pending" aria-label="Situação da insígnia">', 1)
    # A leitura é editorial: caminho de ingresso e carreira antes da documentação histórica.
    order = ("ingresso", "cdp", "atribuicoes", "permissoes", "progressao", "origem", "decisao", "fontes")
    pattern = r'<section class="panel" id="([^"]+)">.*?</section>'
    matches = list(re.finditer(pattern, page, re.S))
    sections = {m.group(1): m.group() for m in matches}
    if set(sections) != set(order) or len(matches) != len(order):
        raise RuntimeError(f"Seções inesperadas: {rel}")
    groups = (
        ("visao-geral", "Visão geral", ("origem", "progressao")),
        ("formacao", "Ingresso e formação", ("ingresso", "cdp")),
        ("atribuicoes-permissoes", "Atribuições e permissões", ("atribuicoes", "permissoes")),
        ("historico", "Histórico e fontes", ("decisao", "fontes")),
    )
    tabs = '<nav class="rank-tabs" aria-label="Áreas da ficha">' + ''.join(
        f'<a id="tab-{key}" href="#{key}">{label}</a>' for key, label, _ in groups) + '</nav>'
    panels = ''.join(
        f'<div class="rank-tab-panel" id="{key}" data-rank-panel="{key}">'
        + ''.join(sections[section] for section in keys) + '</div>'
        for key, _, keys in groups)
    first, last = matches[0].start(), matches[-1].end()
    page = page[:first] + panels + page[last:]
    page, count = re.subn(r'<nav class="toc"[^>]*>.*?</nav>', lambda m: tabs, page, count=1, flags=re.S)
    if count != 1:
        raise RuntimeError(f"Navegação ausente: {rel}")
    page = page.replace('<div class="layout">', '<div class="layout rank-tab-layout">', 1)
    # Identidade editorial, não uma classificação normativa.
    page = page.replace('<div class="stats">', '<div class="stats" aria-label="Resumo da ficha">', 1)
    return page



def audit_rank_output():
    """Validate the actual publication, not only the source templates."""
    from html.parser import HTMLParser
    from urllib.parse import urlsplit, unquote
    import json

    class Page(HTMLParser):
        def __init__(self, path):
            super().__init__()
            self.ids = []
            self.links = []
            self.tabs = []
            self.panels = []
            self.feed(path.read_text(encoding="utf-8"))
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if "id" in a:
                self.ids.append(a["id"])
            if tag == "a" and a.get("id", "").startswith("tab-"):
                self.tabs.append(a.get("href", ""))
            if "data-rank-panel" in a:
                self.panels.append("#" + a.get("id", ""))
            for attr in ("href", "src"):
                if a.get(attr):
                    self.links.append(a[attr])

    pages = sorted((DEST / "patentes").rglob("*.html"))
    parsed = {p: Page(p) for p in pages}
    issues = []
    for path, page in parsed.items():
        if len(page.ids) != len(set(page.ids)):
            raise RuntimeError(f"IDs duplicados: {path}")
        if path.parent != DEST / "patentes":
            if len(page.tabs) != 4 or page.tabs != page.panels:
                raise RuntimeError(f"Abas inválidas: {path}")
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            raw = unquote(url.path)
            if raw.startswith("/"):
                continue
            target = (path.parent / raw).resolve() if raw else path
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                issues.append({"page": str(path.relative_to(DEST)), "link": link, "problem": "missing"})
            elif url.fragment and target in parsed and unquote(url.fragment) not in parsed[target].ids:
                issues.append({"page": str(path.relative_to(DEST)), "link": link, "problem": "missing fragment"})
    report = {"pages": len(pages), "issues": issues}
    (ROOT / "rank-link-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Auditoria das fichas publicadas: {len(pages)} páginas; {len(issues)} ocorrências.")
    for issue in issues:
        print("AVISO:", issue["page"], issue["link"], issue["problem"])
    # Existing broken links are reported without preventing unrelated fixes.
    # Broken tab structure, however, blocks deployment above.



# SEO is generated only for the final public artifact, never from private files.
SITE_URL = "https://faaabcomando-stack.github.io/faaab-informacoes/"
INDEX_ROOT = {"index.html", "hierarquia.html", "patente.html", "publicacoes.html",
              "creditos.html", "privacidade.html", "termos.html"}
INDEX_DIRS = {"acervo", "aeronautica", "bombeiros", "chec", "diretorias", "ensino",
              "escolas", "esg", "exercito", "governo", "marinha", "ministerio-defesa",
              "policia-militar", "patentes"}
def prepare_search_index(dest=DEST):
    from html.parser import HTMLParser
    from urllib.parse import quote
    from html import escape
    import xml.etree.ElementTree as ET
    class Head(HTMLParser):
        def __init__(self):
            super().__init__()
            self.noindex = False
            self.canonical = []
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "meta" and a.get("name", "").lower() in {"robots", "googlebot", "bingbot"}:
                if any(x.strip().lower() in {"noindex", "none"} for x in a.get("content", "").split(",")):
                    self.noindex = True
            if tag == "link" and "canonical" in a.get("rel", "").lower().split():
                self.canonical.append(a.get("href", ""))
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    urlset = ET.Element("{" + ns + "}urlset")
    locations = set()
    for path in sorted(dest.rglob("*.html")):
        rel = path.relative_to(dest)
        page = path.read_text(encoding="utf-8")
        head = Head()
        head.feed(page)
        allowed = (len(rel.parts) == 1 and rel.name in INDEX_ROOT) or (len(rel.parts) > 1 and rel.parts[0] in INDEX_DIRS)
        if not allowed or head.noindex:
            if not head.noindex:
                page, count = re.subn(r"</head\s*>", '<meta name="robots" content="noindex, follow"></head>', page, count=1, flags=re.I)
                if count != 1:
                    raise RuntimeError(f"Cabeçalho ausente: {rel}")
                path.write_text(page, encoding="utf-8")
            continue
        urlpath = rel.as_posix()
        if rel.name == "index.html":
            urlpath = urlpath[:-len("index.html")]
        url = SITE_URL + quote(urlpath, safe="/-._~")
        # Keep explicitly declared canonicals; exclude aliases instead of listing duplicates.
        if head.canonical:
            if len(head.canonical) != 1 or head.canonical[0] != url:
                if head.canonical == [SITE_URL + quote(rel.as_posix(), safe="/-._~")] and rel.name == "index.html":
                    url = head.canonical[0]
                else:
                    print(f"SEO: canonical alternativo excluído do sitemap: {rel}")
                    continue
        else:
            page, count = re.subn(r"</head\s*>", lambda _: '<link rel="canonical" href="' + escape(url, quote=True) + '"></head>', page, count=1, flags=re.I)
            if count != 1:
                raise RuntimeError(f"Cabeçalho ausente: {rel}")
            path.write_text(page, encoding="utf-8")
        if url in locations:
            raise RuntimeError("URL SEO duplicada: " + url)
        locations.add(url)
        ET.SubElement(ET.SubElement(urlset, "{" + ns + "}url"), "{" + ns + "}loc").text = url
    if SITE_URL not in locations and SITE_URL + "index.html" not in locations:
        raise RuntimeError("Página inicial ausente do sitemap")
    ET.indent(urlset, space="  ")
    ET.ElementTree(urlset).write(dest / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    # Google also supports UTF-8 plain text sitemaps (one absolute URL per line).
    (dest / "sitemap.txt").write_text("\n".join(sorted(locations)) + "\n", encoding="utf-8")
    assert set((dest / "sitemap.txt").read_text(encoding="utf-8").splitlines()) == locations

    # Public reference index: plain Markdown with human-readable links; no private data.
    # This supplements HTML and the XML sitemap; it is not an indexing requirement.
    lines = [
        "# FAAAB — Forças Armadas e Auxiliares Aliadas do Brasil",
        "",
        "> Comunidade FAAAB no Roblox. Identidade e contexto do projeto: consulte a página inicial.",
        "",
        "## Referências principais",
        "",
        f"- [Portal institucional]({SITE_URL})",
        f"- [Hierarquia geral]({SITE_URL}hierarquia.html)",
        f"- [Enciclopédia de patentes]({SITE_URL}patentes/)",
        f"- [Escolas e centros de ensino]({SITE_URL}ensino/)",
        f"- [Ministério da Defesa]({SITE_URL}ministerio-defesa/)",
        f"- [Governo FAAAB]({SITE_URL}governo/)",
        f"- [Publicações]({SITE_URL}publicacoes.html)",
        "",
        "## Instituições",
        "",
        f"- [Exército Brasileiro]({SITE_URL}exercito/)",
        f"- [Marinha do Brasil]({SITE_URL}marinha/)",
        f"- [Força Aérea Brasileira]({SITE_URL}aeronautica/)",
        f"- [Polícia Militar]({SITE_URL}policia-militar/)",
        f"- [Corpo de Bombeiros Militar]({SITE_URL}bombeiros/)",
        "",
        f"Mapa de páginas públicas: {SITE_URL}sitemap.xml",
        "",
        "Consulte as páginas originais para regras, fontes e informações atualizadas.",
    ]
    (dest / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SEO: {len(locations)} URLs públicas no sitemap.")
    return len(locations)



def clean_repeated_identity(dest=DEST):
    """Remove duplicated branding/disclaimers from public pages; preserve legal texts."""
    for path in sorted(dest.rglob("*.html")):
        rel = path.relative_to(dest)
        if rel.as_posix() in {"privacidade.html", "termos.html", "roblox-connect.html"}:
            continue
        page = path.read_text(encoding="utf-8")
        original = page
        page = re.sub(r'<div class="wrap footer-legal">\s*Simulação independente no Roblox\. Sem vínculo com instituições militares ou governamentais oficiais\.\s*</div>', '', page, flags=re.I)
        page = re.sub(r'\s*·\s*Simulação independente no Roblox[,\.]\s*[Ss]em vínculo com instituições(?: militares ou governamentais)? oficiais\.', '', page)
        page = page.replace("portal da simulação FAAAB", "portal da FAAAB")
        page = page.replace("componente anfíbio da simulação.", "componente anfíbio da FAAAB.")
        if page != original:
            path.write_text(page, encoding="utf-8")


def editorial_cleanup(dest=DEST):
    """Apply a conservative editorial pass to published pages, preserving structure."""
    import json
    from html.parser import HTMLParser
    from collections import Counter
    excluded = {"index.html", "privacidade.html", "termos.html", "roblox-connect.html"}
    replacements = {
        "FAAAB · Portal de serviços": "Portal de serviços",
        "Nenhuma miniatura de farda foi inventada.": "",
        "Espaço para notícias futuras": "Arquivo de notícias",
        "Nenhum ato publicado até o momento.": "Nenhum ato publicado.",
        "Portal civil · Organização e publicações": "Organização e publicações",
        "Comunicação institucional": "Comunicação",
        "Conheça a Força Terrestre": "Força Terrestre",
        "Portal da simulação FAAAB": "Portal da FAAAB",
        "portal da simulação FAAAB": "portal da FAAAB",
        "Miniatura em preparação": "Imagem pendente",
        "Referência ainda não cadastrada": "Referência pendente",
    }
    # Text-only replacements outside markup, scripts, styles and preformatted blocks.
    token_pattern = re.compile(r'<!--.*?-->|<(script|style|pre|code|textarea)\b[^>]*>.*?</\1\s*>|<[^>]+>|[^<]+', re.I | re.S)
    class Links(HTMLParser):
        def __init__(self, source):
            super().__init__()
            self.refs=Counter()
            self.feed(source)
        def handle_starttag(self, tag, attrs):
            for key,value in attrs:
                if key in {"href","src","id"} and value:
                    self.refs[(tag,key,value)]+=1
    report={"pages":0,"text_changes":0,"excluded":[],"by_area":{}}
    for p in sorted(dest.rglob("*.html")):
        rel=p.relative_to(dest)
        if rel.as_posix() in excluded:
            report["excluded"].append(rel.as_posix())
            continue
        old=p.read_text(encoding="utf-8")
        changes=[0]
        def edit(match):
            t=match.group()
            if t.startswith("<"): return t
            for before,after in replacements.items():
                n=t.count(before)
                if n:
                    t=t.replace(before,after)
                    changes[0]+=n
            return t
        page=token_pattern.sub(edit,old)
        # Ensure the text pass did not alter any existing links, images or IDs.
        if Links(old).refs != Links(page).refs:
            raise RuntimeError(f"Limpeza modificou referências: {rel}")
        prefix="../"*(len(rel.parts)-1)
        sheet=prefix+"assets/editorial-clean.css?v=8"
        if "editorial-clean.css" not in page:
            page,n=re.subn(r"</head\s*>",lambda _: '<link rel="stylesheet" href="'+sheet+'">\n</head>',page,count=1,flags=re.I)
            if n!=1: raise RuntimeError(f"Sem head: {rel}")
        p.write_text(page,encoding="utf-8")
        area=rel.parts[0] if len(rel.parts)>1 else "raiz"
        report["by_area"][area]=report["by_area"].get(area,0)+1
        report["pages"]+=1
        report["text_changes"]+=changes[0]
    (ROOT/"editorial-clean-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("EDITORIAL_CLEAN "+json.dumps(report,ensure_ascii=False))



def refine_rank_text(dest=DEST):
    """Consolidate common rules without inventing rank-specific requirements."""
    common = [
        'CDP concluída autoriza o próximo curso/treinamento ou exame; não gera promoção automática. Cargo de comando, lotação e qualificação são independentes da patente. A sequência não substitui requisitos de seleção, avaliação e autorização.',
        'CDP concluída autoriza o próximo curso/treinamento ou exame; não gera promoção automática. Cargo de comando, lotação e qualificação são independentes da patente.',
        'Posição na sequência não significa direito automático à promoção ou ingresso.',
    ]
    index=dest/"patentes/index.html"
    page=index.read_text(encoding="utf-8")
    rules=('<section class="panel" id="regras-comuns"><h2>Regras comuns de carreira</h2>'
           '<p>'+common[0]+'</p><p>'+common[2]+'</p></section>')
    if 'id="regras-comuns"' not in page:
        page=page.replace('</main>',rules+'</main>',1)
        index.write_text(page,encoding="utf-8")
    changes=0; pages=0
    for path in sorted((dest/"patentes").glob("*/*.html")):
        old=path.read_text(encoding="utf-8"); new=old
        for i,s in enumerate(common):
            # Replace exact general statements, leaving rank-specific text and sources intact.
            replacement='<p>Consulte as <a href="../index.html#regras-comuns">regras comuns de carreira</a>.</p>' if i==1 else ''
            new,n=re.subn(r'<p(?: class="notice")?>'+re.escape(s)+r'</p>',lambda _:replacement,new)
            changes+=n
        new,n=re.subn(r'(<p>)(Não foi localizado nesta fonte ato numerado, data de criação individual ou autoridade signatária\. Nenhum número de decisão é atribuído sem documento correspondente\.)(</p>)',r'\1Ato numerado, data de criação e autoridade signatária: não localizados na fonte consultada.\3',new)
        changes+=n
        new,n=re.subn(r'Não há matriz individual de permissões aprovada no catálogo lido\. O cargo não autoriza automaticamente promoção de terceiros, instrução, acesso a canais privados ou administração de grupos\.', 'Permissões individuais: sem matriz aprovada no catálogo consultado. Promoções, instrução, acesso privado e administração de grupos não são automáticos.',new)
        changes+=n
        new,n=re.subn(r'(\d+) dia\(s\)',lambda m:m.group(1)+(' dia' if m.group(1)=='1' else ' dias'),new)
        changes+=n
        # Remove only verbatim, link-free paragraphs repeated within the same article.
        seen=set()
        def dedup(m):
            nonlocal changes
            t=m.group()
            if '<' in m.group(1) or len(m.group(1))<65:return t
            if t in seen:
                changes+=1
                return ''
            seen.add(t);return t
        new=re.sub(r'<p>([^<]+)</p>',dedup,new)
        if new!=old:
            path.write_text(new,encoding="utf-8");pages+=1
    print(f"RANK_EDITORIAL pages={pages} changes={changes}")


def refine_school_and_unit_pages(dest=DEST):
    """Compact catalogue-derived pages; never infer unrecorded courses or duties."""
    from html import escape, unescape
    from html.parser import HTMLParser
    from collections import Counter

    class Refs(HTMLParser):
        def __init__(self, markup):
            super().__init__()
            self.refs=Counter()
            self.feed(markup)
        def handle_starttag(self, tag, attrs):
            for k,v in attrs:
                if k in ("href","src","id") and v:
                    self.refs[(tag,k,v)]+=1
    schools=0; units=0
    school_pattern=re.compile(
        r'<section class="section"><div class="wrap"><h2>Atuação e formação</h2><div class="unit-group"><p>([^<]+)\. As seleções e os cursos são divulgados pelos órgãos responsáveis\.</p></div></div></section>'
        r'<section class="section"><div class="wrap"><h2>Notícias</h2><div class="empty"><p>Não há publicação cadastrada para esta escola\.</p><p>(.*?)</p></div></div></section>',re.S)
    for path in sorted((dest/"escolas").glob("*/index.html")):
        old=path.read_text(encoding="utf-8")
        if 'fx-school' not in old:continue
        match=school_pattern.search(old)
        if not match:continue
        # The existing subtitle carries the school's specific documented purpose.
        purpose=re.search(r'<p class="sub">([^<]+)</p>',old)
        if not purpose or unescape(purpose.group(1)).strip()!=unescape(match.group(1)).strip():continue
        new=old[:match.start()]+(
            '<section class="section school-reference"><div class="wrap">'
            '<h2>Seleções, cursos e comunicados</h2>'
            '<p>Não há publicações cadastradas para esta escola. Consulte o órgão de ensino responsável.</p>'
            '<nav class="school-reference-links" aria-label="Consultas relacionadas">'+match.group(2)+'</nav>'
            '</div></section>')+old[match.end():]
        # Keep every pre-existing link, image and anchor.
        if Refs(old).refs != Refs(new).refs:raise RuntimeError(f"Referências alteradas: {path}")
        path.write_text(new,encoding="utf-8");schools+=1
    for path in sorted((dest/"bombeiros/grupamentos").glob("*/index.html")):
        old=path.read_text(encoding="utf-8")
        new,n=re.subn(r'<p>Este é o portal do [A-Za-z0-9-]+\. As informações de seleção e cursos serão publicadas pelo próprio grupamento\.</p>',
            '<p>Seleções e cursos: consulte os comunicados do grupamento.</p>',old)
        if n:
            if Refs(old).refs != Refs(new).refs:raise RuntimeError(f"Referências alteradas: {path}")
            path.write_text(new,encoding="utf-8");units+=1
    print(f"SCHOOL_UNIT_EDITORIAL schools={schools} units={units}")




def remove_folder_navigation(dest=DEST):
    """Remove breadcrumb bars and local jumps from institutional menus, not contents."""
    from html.parser import HTMLParser
    import json
    classes={"ed-route","fx-breadcrumb","crumb","breadcrumb","breadcrumbs"}
    menu_classes={"nav","fx-nav","v3-nav"}
    void=set("area base br col embed hr img input link meta param source track wbr".split())
    excluded={"privacidade.html","termos.html","roblox-connect.html"}
    class Cleaner(HTMLParser):
        def __init__(self,source):
            super().__init__(convert_charrefs=False)
            self.source=source
            self.lines=[0]
            for m in re.finditer("\n",source):self.lines.append(m.end())
            self.stack=[];self.ranges=[];self.feed(source);self.close()
        def source_position(self):
            line,col=self.getpos();return self.lines[line-1]+col
        def handle_starttag(self,tag,attrs):
            if tag in void:return
            a=dict(attrs);cs=set(a.get("class","").split())
            menu=tag=="nav" and bool(cs & menu_classes)
            # Only main navigation. Tabs, document contents, skip links and search stay.
            mark=bool(cs & classes) and tag in {"nav","div","p","ol","ul"}
            if tag=="a" and a.get("href","").startswith("#") and any(x[2] for x in self.stack):
                mark=True
            self.stack.append((tag,self.source_position(),menu,mark))
        def handle_endtag(self,tag):
            for i in range(len(self.stack)-1,-1,-1):
                if self.stack[i][0]!=tag:continue
                _,start,_,mark=self.stack[i]
                if mark:
                    end=self.source.find(">",self.source_position())
                    if end>=0:self.ranges.append((start,end+1))
                self.stack=self.stack[:i]
                break
        def cleaned(self):
            spans=[]
            for a,b in sorted(self.ranges):
                if spans and a<=spans[-1][1]:
                    spans[-1]=(spans[-1][0],max(b,spans[-1][1]))
                else:spans.append((a,b))
            result=self.source
            for a,b in reversed(spans):result=result[:a]+result[b:]
            return result,len(spans)
    count=0;removed=0;examples=[]
    for path in sorted(dest.rglob("*.html")):
        rel=path.relative_to(dest).as_posix()
        if rel in excluded:continue
        old=path.read_text(encoding="utf-8")
        new,n=Cleaner(old).cleaned()
        if n:
            path.write_text(new,encoding="utf-8");count+=1;removed+=n
            if len(examples)<12:examples.append(rel)
    print("NAVIGATION_CLEAN "+json.dumps({"pages":count,"removed":removed,"examples":examples},ensure_ascii=False))


def build():
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir()
    copied = 0
    for name in WEB_ROOT:
        src = ROOT / name
        if src.is_file() and not src.is_symlink():
            shutil.copy2(src, DEST / name)
            copied += 1
    for name in ("privacidade.html", "termos.html", "roblox-connect.html"):
        if not (DEST / name).is_file():
            raise RuntimeError(f"Página da integração Roblox ausente da publicação: {name}")
    for directory in WEB_DIRS:
        source = ROOT / directory
        if not source.is_dir() or source.is_symlink():
            continue
        for src in source.rglob("*"):
            if not src.is_file() or not may_publish(src):
                continue
            rel = src.relative_to(ROOT)
            out = DEST / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            copied += 1
    if not (DEST / "assets/comando/titulares.json").is_file():
        raise RuntimeError("JSON de status do comando ausente da publicação")
    # Impede uma publicação verde com fichas da enciclopédia ausentes.
    expected = {p.relative_to(ROOT) for p in (ROOT / "patentes").rglob("*.html") if p.is_file()}
    if not expected or Path("patentes/index.html") not in expected:
        raise RuntimeError("Enciclopédia de patentes ausente do repositório")
    missing = [str(p) for p in sorted(expected) if not (DEST / p).is_file()]
    if missing:
        raise RuntimeError("Fichas não publicadas: " + ", ".join(missing))
    # Todas as fichas usam o cabeçalho e rodapé do portal, com o tema preto editorial.
    central = (ROOT / "hierarquia.html").read_text(encoding="utf-8")
    header = re.search(r'<header class="header">.*?</header>', central, re.S).group()
    footer = re.search(r'<footer class="footer">.*?</footer>', central, re.S).group()
    for rel in sorted(expected):
        path = DEST / rel
        page = path.read_text(encoding="utf-8")
        prefix = "../" * (len(rel.parts) - 1)
        def localize(markup):
            return re.sub(r'(href|src)="(?![#/]|https?:|mailto:)([^"]+)"',
                          lambda m: m.group(1) + '="' + prefix + m.group(2) + '"', markup)
        page, count = re.subn(r'<header(?:\s[^>]*)?>.*?</header>', lambda m: localize(header), page, count=1, flags=re.S)
        if count != 1:
            raise RuntimeError(f"Cabeçalho ausente: {rel}")
        page, count = re.subn(r'<footer(?:\s[^>]*)?>.*?</footer>', lambda m: localize(footer), page, count=1, flags=re.S)
        if count != 1:
            raise RuntimeError(f"Rodapé ausente: {rel}")
        page = re.sub(r'fichas-patentes\.css\?v=\d+', 'fichas-patentes.css?v=4', page)
        page = re.sub(r'(<meta name="theme-color" content=")[^"]+', r'\g<1>#080809', page)
        page = page.replace('</head>', f'<script defer src="{prefix}assets/site.js?v=8"></script><script defer src="{prefix}assets/fichas-patentes.js?v=4"></script></head>', 1)
        page = re.sub(r'(<body[^>]*>)', r'\1<a class="skip" href="#conteudo">Ir para o conteúdo</a>', page, count=1)
        page = format_rank_page(page, rel, prefix)
        path.write_text(page, encoding="utf-8")
    refine_rank_text()
    refine_school_and_unit_pages()
    audit_rank_output()
    clean_repeated_identity()
    editorial_cleanup()
    remove_folder_navigation()
    from refine_twenty import refine_twenty
    refine_twenty(DEST)
    from refine_batch2 import refine_batch2
    refine_batch2(DEST)
    prepare_search_index()
    for name in ('apoie.html', 'assets/apoie.js', 'assets/apoie.css'):
        if not (DEST / name).is_file():
            raise RuntimeError('Apoio não publicado: ' + name)
    print(f"Enciclopédia: {len(expected)} páginas incluídas e padronizadas.")
    print(f"Site público montado: {copied} arquivos permitidos.")


if __name__ == "__main__":
    import unittest
    import test_rank_tabs
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_rank_tabs)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    build()
