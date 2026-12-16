"""Twenty-page editorial review. Exact, deliberately scoped changes."""
from pathlib import Path
import re,json

# Page-specific edits: no invented information, no new pages or fake categories.
RULES={
"index.html":[
('<p class="portal-context">FAAAB · Roblox</p>',''),
('<a href="hierarquia.html">Hierarquia geral</a>',''),
('<a href="publicacoes.html">Publicações e comunicados</a>',''),
('<h2 id="access-title">Acesso rápido</h2>','<h2 id="access-title">Consultas</h2>'),
],
"publicacoes.html":[
('<p class="publication-eyebrow">COMUNICAÇÃO FAAAB</p>',''),
],
"hierarquia.html":[
('Selecione uma força para consultar as etapas de formação, patentes e fichas. As regras da FAAAB prevalecem sobre as hierarquias reais.','Escolha uma força para consultar sua hierarquia e formação. As regras da FAAAB prevalecem sobre as hierarquias reais.'),
('<p>Consulte a formação, as graduações e os postos de cada instituição da FAAAB.</p>',''),
('<p><a href="ensino/">Escolas e centros de ensino</a> · <a href="patentes/">Fichas de patentes</a></p>','<p><a href="ensino/">Escolas e centros de ensino</a></p>'),
],
"patentes/index.html":[
('<div class="eyebrow">FAAAB · Referência institucional</div>',''),
('Consulte a carreira militar nas cinco instituições da FAAAB, da formação inicial aos postos superiores. As fichas reúnem as regras conhecidas de ingresso, progressão e lotação.','Fichas de ingresso, progressão e lotação nas cinco forças da FAAAB.'),
],
"exercito/index.html":[
('<span class="v3-label">Força Terrestre</span>',''),
('<span class="v3-label">Comunicação</span>',''),
('<h1>Organização e carreira no Exército</h1>','<h1>Exército Brasileiro</h1>'),
],
"marinha/index.html":[
('<span class="v3-label">Portal naval · FAAAB</span>',''),
('<span class="v3-label">Força anfíbia</span>',''),
('fotografia de referência fornecida pelo usuário','fotografia de referência'),
],
"aeronautica/index.html":[
('fotografia de referência fornecida pelo usuário','fotografia de referência'),
('<h2>Busca de instituições</h2>','<h2>Pesquisar instituições</h2>'),
],
"bombeiros/index.html":[
('Consulte as áreas de proteção e salvamento dos Bombeiros na FAAAB.','Grupamentos de proteção e salvamento da FAAAB.'),
('<h2 style="margin-top:30px">Área institucional</h2>','<h2>Outras consultas</h2>'),
],
"policia-militar/index.html":[
('<p>Diretório da Polícia Militar na FAAAB.</p>',''),
('<h2>Informações ao membro</h2>','<h2>Carreira e publicações</h2>'),
],
"governo/index.html":[
('<p>As futuras publicações civis terão registro próprio no Diário do Governo.</p>',''),
('<h2>Índice</h2>','<h2>Consultas</h2>'),
],
"ministerio-defesa/index.html":[
('<a class="v3-link" href="estrutura.html">Ver organograma completo</a>','<p><a class="v3-link" href="estrutura.html">Organograma completo</a></p>'),
],
"ensino/index.html":[
('<span class="fx-eyebrow">Ensino / Catálogo</span>',''),
('As escolas existentes na FAAAB podem ser procuradas por força, etapa de formação ou nome. Cada resultado abre o site da instituição.','Pesquise as escolas por força, etapa de formação, nome ou sigla.'),
],
"acervo/index.html":[
('Consulte o fardamento por força, unidade, patente ou atividade. As fichas em revisão ainda não representam uniformes homologados.','As fichas em revisão não representam uniformes homologados.'),
('<h2>Pesquisar fardas</h2>','<h2>Consulta ao acervo</h2>'),
],
"exercito/brigadas/selva/index.html":[
('<span class="fx-eyebrow">1ª DE · Selva e fronteiras</span>',''),
('Organização e unidades cadastradas no projeto FAAAB. Selecione diretamente a unidade que deseja abrir.','Unidades subordinadas à brigada.'),
('<p class="fx-visual-test">Cada unidade possui uma ficha inicial e caminhos de retorno à brigada e às unidades irmãs.</p>',''),
('Nenhuma prévia de fardamento específico foi cadastrada para esta brigada.','Não há fardas específicas cadastradas.'),
],
"exercito/brigadas/selva/unidades/bis/index.html":[
('<span class="fx-eyebrow">Infantaria de selva</span>',''),
('Unidade cadastrada na estrutura da Brigada de Infantaria de Selva da FAAAB. Os detalhes internos ainda não foram confirmados.','Unidade da Brigada de Infantaria de Selva.'),
('<strong>Cadastro em preparação</strong><p>A página não informa cursos, patentes ou titulares sem confirmação.</p>','<p>Cursos, patentes e titulares: sem informação confirmada.</p>'),
('Nenhuma miniatura de farda específica foi confirmada para esta unidade.','Não há farda específica confirmada.'),
],
"exercito/brigadas/montanha/index.html":[
('<p class="eyebrow">1ª Divisão de Exército</p>',''),
],
"exercito/divisoes/1de/index.html":[
('<span class="v3-label">Tropas leves</span>',''),
('Estrutura temática que reúne tropas de selva, Pantanal, montanha, paraquedismo, Caatinga e emprego aeromóvel.','Tropas leves de selva, Pantanal, montanha, paraquedismo, Caatinga e emprego aeromóvel.'),
],
"diretorias/decex/index.html":[
('Escolas, centros, cursos e notícias do ensino da Exército Brasileiro.','Escolas e centros de ensino do Exército Brasileiro.'),
('<small>Abrir site →</small>',''),
],
"escolas/decex-03/index.html":[
('<p class="eyebrow">ESA</p>',''),
('<p class="sub">Formação de sargentos</p>','<p class="sub">ESA — Formação de sargentos</p>'),
],
"escolas/direns-02/index.html":[
('<p class="eyebrow">AFA</p>',''),
('<p class="sub">Formação de oficiais</p>','<p class="sub">AFA — Formação de oficiais</p>'),
],
}
def refine_twenty(dest):
    report=[]
    for rel,rules in RULES.items():
        p=dest/rel
        s=p.read_text(encoding="utf-8");before=s;changes=[]
        for old,new in rules:
            count=s.count(old)
            if count:
                s=s.replace(old,new);changes.append(count)
        # Keep identity and context; only the exact optional decorative content is removed.
        if rel=="exercito/brigadas/selva/unidades/bis/index.html":
            s=s.replace('<div class="fx-grid fx-grid-two"><article class="fx-card fx-card-unit"><span class="fx-unit-code">BIS</span><strong>Batalhão de Infantaria de Selva</strong><span class="fx-unit-parent"><b>Vínculo superior:</b> Brigada de Infantaria de Selva</span></article><div class="fx-empty">','<div class="unit-reference"><p><b>Vínculo superior:</b> Brigada de Infantaria de Selva (BIS).</p><div>')
            # BIS names the battalion, not the brigade.
            s=s.replace('Brigada de Infantaria de Selva (BIS).','Brigada de Infantaria de Selva.')
        # Findings from the actual desktop/mobile screenshots, not just counters.
        if rel=="exercito/divisoes/1de/index.html":
            s=re.sub(r'<span><a href="\.\./\.\./\.\./">FAAAB</a> / <a href="\.\./\.\./">Exército</a> / <a href="\./">1ª DE</a></span>','',s,count=1)
            s=s.replace('Voltar à organização superior ↑','Exército Brasileiro')
        if rel=="diretorias/decex/index.html":
            s=s.replace('<p class="eyebrow">DECEx</p>','')
            s=s.replace('<div class="schools-grid">','<div class="schools-grid school-directory">')
            s=s.replace('<section class="section"><div class="wrap"><h2>Noticiário</h2><div class="empty"><p>Sem notícia.</p></div></div></section>','')
        if rel in {"escolas/decex-03/index.html","escolas/direns-02/index.html","diretorias/decex/index.html","exercito/brigadas/montanha/index.html"}:
            # The same crest is already in the institutional header.
            s=re.sub(r'(<section class="hero[^"]*"><div class="wrap hero-inner"><div>[\s\S]*?</div>)<img [^>]*alt=""[^>]*>(</div></section>)',r'\1\2',s,count=1)
            s=s.replace('class="hero-inner"','class="hero-inner"')
        if rel=="exercito/brigadas/selva/index.html":
            s=s.replace('<p>Unidades subordinadas à brigada.</p>','')
            s=s.replace('<span class="fx-unit-parent"><b>Vínculo:</b> Brigada de Infantaria de Selva</span>','')
            s=s.replace('<h2>Fardas e funções</h2>','<h2>Fardamento</h2>')
        if rel=="exercito/brigadas/selva/unidades/bis/index.html":
            s=s.replace('<p>Unidade da Brigada de Infantaria de Selva.</p>','')
        if rel=="governo/index.html":
            s=s.replace('<a href="noticias.html">Abrir arquivo de publicações</a>','<a href="noticias.html">Diário do Governo</a>')
        if s!=before:p.write_text(s,encoding="utf-8")
        report.append({"page":rel,"changes":sum(changes),"changed":s!=before})
    print("TWENTY_CLEAN "+json.dumps(report,ensure_ascii=False))
    return report
