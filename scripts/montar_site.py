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
WEB_ROOT = {"index.html", "hierarquia.html", "patente.html", "publicacoes.html", "creditos.html"}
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
    print(f"Enciclopédia: {len(expected)} páginas incluídas e padronizadas.")
    print(f"Site público montado: {copied} arquivos permitidos.")


if __name__ == "__main__":
    build()
