"""Lote 2: revisão editorial específica de 20 páginas de organização."""
import re,json
RULES={
"exercito/batalhoes/guarda-presidencial/index.html":[
('Unidade de guarda e cerimonial militar, apresentada na FAAAB como organização vinculada ao Comando Militar do Planalto, fora das divisões de Exército.','BGP — Batalhão Duque de Caxias. Unidade de guarda e cerimonial vinculada ao Comando Militar do Planalto na FAAAB.'),
('Esta é uma representação institucional no projeto FAAAB; regras, cargos e treinamentos próprios do jogo serão definidos pela administração.','Regras, cargos e treinamentos próprios da FAAAB: ainda não definidos.'),
],
"exercito/batalhoes/policia-exercito/index.html":[
('<span class="v3-label">Ficha institucional · 1ª DE</span>',''),
('<p>Polícia do Exército na FAAAB.</p>',''),
('A sigla é identificação textual; não há brasão específico cadastrado no portal.','Insígnia: não cadastrada.'),
('O BPE representa a Polícia do Exército dentro da simulação. Cursos, seleções e demais normas específicas serão apresentados quando houver documentação aprovada.','Cursos, seleções e normas específicas: sem documentação aprovada.'),
('href="../../divisoes/1de/#apoio-direto"','href="../../divisoes/1de/"'),
],
"exercito/brigadas/aeromovel/index.html":[
('O <b>CAvEx</b> (Comando de Aviação do Exército) pode ser apresentado como organização de apoio aeromóvel, sem ser listado como batalhão subordinado à brigada.','O <b>CAvEx</b> (Comando de Aviação do Exército) é uma referência de apoio aeromóvel, não um batalhão subordinado.'),
],
"exercito/brigadas/cav-bld/index.html":[],
"exercito/brigadas/cav-mec/index.html":[('<h2>Unidades subordinadas</h2>','<h2>Unidade proposta</h2>')],
"exercito/brigadas/inf-bld/index.html":[],
"exercito/brigadas/inf-mec/index.html":[('<h2>Unidades subordinadas</h2>','<h2>Unidade proposta</h2>')],
"exercito/brigadas/motorizada/index.html":[],
"exercito/brigadas/pantanal/index.html":[
('Brigada temática da FAAAB; a 18ª Brigada de Infantaria de Pantanal real é subordinada ao Comando Militar do Oeste, e não à 1ª DE.','Na FAAAB, integra a 1ª DE. A 18ª Brigada de Infantaria de Pantanal real pertence ao Comando Militar do Oeste.'),
('<span class="fx-unit-parent"><b>Vínculo na FAAAB:</b> Brigada de Infantaria de Pantanal</span>',''),
('<strong>Cadastro em preparação</strong><p>Outras unidades e brasões dependem de confirmação.</p>','<p>Outras unidades e brasões: sem confirmação.</p>'),
],
"exercito/brigadas/pantanal/unidades/17-b-fron/index.html":[
('Na FAAAB, o batalhão integra a Brigada temática de Pantanal. Na organização real, o 17º B Fron integra a 18ª Brigada de Infantaria de Pantanal.','Vinculado à Brigada de Pantanal da FAAAB. Na estrutura real, integra a 18ª Brigada de Infantaria de Pantanal.'),
('<strong>Dados em preparação</strong>',''),
],
"exercito/brigadas/paraquedista/index.html":[],
"exercito/brigadas/selva/unidades/b-log-sl/index.html":[
('Unidade cadastrada na estrutura da Brigada de Infantaria de Selva da FAAAB. Os detalhes internos ainda não foram confirmados.','Apoio logístico da Brigada de Infantaria de Selva.'),
('<strong>Cadastro em preparação</strong><p>A página não informa cursos, patentes ou titulares sem confirmação.</p>','<p>Cursos, patentes e titulares: sem informação confirmada.</p>'),
('Nenhuma miniatura de farda específica foi confirmada para esta unidade.','Farda específica: não confirmada.'),
],
"exercito/comandos/operacoes-especiais/index.html":[
('<h1>C Op Esp</h1>','<h1>Comando de Operações Especiais</h1>'),
('<p class="sub">Comando de Operações Especiais — não é brigada.</p>','<p class="sub">C Op Esp — subordinação direta ao Exército.</p>'),
],
"exercito/comandos/planalto/index.html":[
('O CMP reúne duas organizações do Exército da FAAAB e está ligado diretamente à estrutura da força, fora das 1ª, 3ª e 5ª Divisões de Exército.','Comando diretamente subordinado ao Exército da FAAAB, fora das divisões.'),
('<p>Selecione uma organização para abrir seu próprio site. Ambas retornam ao CMP pelo rodapé.</p>',''),
('<small>Vínculo superior: Comando Militar do Planalto</small>',''),
('Nenhuma logo específica do CMP ou do 1º RCG foi cadastrada. As siglas são identificação textual, não brasões inventados.','Insígnias do CMP e do 1º RCG: não cadastradas.'),
],
"exercito/divisoes/3de/index.html":[
('Estrutura temática de infantaria e cavalaria mecanizadas, com tropas motorizadas.','Infantaria e cavalaria mecanizadas, com tropas motorizadas.'),
('<h2>Informações da divisão</h2><p>Consulte as brigadas para conhecer a organização subordinada.</p><p class="ed-note">A organização da FAAAB é temática e não reproduz integralmente o organograma territorial real.</p>','<h2>Pesquisar unidades</h2>'),
],
"exercito/divisoes/5de/index.html":[
('Estrutura temática de tropas blindadas com brigadas de infantaria e cavalaria.','Tropas blindadas de infantaria e cavalaria.'),
('<h2>Organização blindada</h2><p>Infantaria e cavalaria blindadas constituem as duas áreas de especialização cadastradas.</p><p class="ed-note">Vínculos temáticos próprios da FAAAB.</p>','<h2>Pesquisar unidades</h2>'),
],
"exercito/regimentos/carros-de-combate/index.html":[
('<p>Regimento cadastrado na Brigada de Cavalaria Blindada da FAAAB.</p>',''),
('Na organização atual do jogo, o RCC integra a Brigada de Cavalaria Blindada, que pertence à 5ª Divisão de Exército. Esta é a relação exibida nos sites da FAAAB.','O RCC integra a Brigada de Cavalaria Blindada, subordinada à 5ª Divisão de Exército da FAAAB.'),
('As subunidades, patentes e requisitos específicos do regimento serão informados quando forem definidos pela administração. Nenhum equipamento ou quantitativo foi presumido.','Subunidades, patentes, requisitos, equipamentos e efetivo: sem informação cadastrada.'),
('A insígnia específica desta unidade ainda não foi cadastrada; não foi usada nenhuma logo de outra organização.','Insígnia: não cadastrada.'),
],
"exercito/regimentos/cavalaria-de-guardas/index.html":[
('<p>Unidade do Comando Militar do Planalto na estrutura da FAAAB. Esta página é própria do regimento, não um índice de unidades.</p>',''),
('O 1º Regimento de Cavalaria de Guardas (1º RCG) integra o Comando Militar do Planalto (CMP), junto ao BPE e ao BGP. Não pertence a uma Divisão de Exército na organização da FAAAB.','O 1º RCG integra o Comando Militar do Planalto (CMP), ao lado do BGP. Não pertence a uma Divisão de Exército na FAAAB.'),
('Os setores internos, cursos, requisitos e a insígnia do regimento ainda não foram cadastrados. Nenhum dado foi inventado para preencher essas informações.','Setores internos, cursos, requisitos e insígnia: não cadastrados.'),
],
"exercito/tropas/caatinga/index.html":[
('Agrupamento temático da FAAAB, não uma brigada real. Reúne as unidades de Caatinga cadastradas no jogo.','Agrupamento de tropas de Caatinga da 1ª DE na FAAAB, sem status de brigada.'),
('<strong>Em preparação</strong>',''),
],
"marinha/cfn/index.html":[
('Site dedicado à estrutura, às formações e às unidades de Fuzileiros Navais na FAAAB, separado das informações da esquadra e dos distritos navais.','Comandos e unidades do componente anfíbio da Marinha na FAAAB.'),
('Comandos e unidades apresentados conforme o cadastro do projeto. O ComFFE integra o Comando de Operações Navais na organização real; o portal do CFN reúne essas unidades por identidade de força. As divisões internas poderão receber seus próprios sites quando forem definidas.','Na organização real, o ComFFE integra o Comando de Operações Navais. O cadastro da FAAAB reúne aqui as unidades de Fuzileiros Navais.'),
('<div><small>Comando</small><h3>','<div><h3>'),
('<div><small>Força de Fuzileiros</small><h3>','<div><h3>'),
],
}
def refine_batch2(dest):
    rows=[]
    for rel,rules in RULES.items():
        p=dest/rel
        old=p.read_text(encoding="utf-8");s=old
        for a,b in rules:
            s=s.replace(a,b)
        # Retire rótulos ornamentais apenas nas páginas selecionadas.
        s=re.sub(r'<(?:p|span) class="(?:eyebrow|fx-eyebrow|v3-label|bgp-kicker|eb-home-eyebrow|cfn-kicker)">[^<]*</(?:p|span)>','',s)
        # A barra de pastas não é um organograma. O link superior permanece.
        s=re.sub(r'(<div class="u-top"><div class="ed-wrap">)<span>.*?</span>',r'\1',s,count=1,flags=re.S)
        s=s.replace('Voltar à organização superior ↑','Organização superior')
        # Preserve o brasão do cabeçalho, retire sua cópia decorativa.
        if 'class="brigade' in s or ' brigade ' in s:
            s=re.sub(r'(<section class="hero[^"]*"><div class="wrap hero-inner"><div>[\s\S]*?</div>)<img [^>]*>(</div></section>)',r'\1\2',s,count=1)
        if rel.endswith('guarda-presidencial/index.html'):
            s=re.sub(r'<img class="bgp-hero-logo"[^>]*>','',s,count=1)
        if rel.startswith("marinha/cfn/"):
            s=re.sub(r'<img class="cfn-lead-logo"[^>]*>','',s,count=1)
            s=s.replace('<a href="#organizacao">Organização</a><a href="#unidades">Unidades</a>','<a href="../">Marinha</a>')
        # Proposta é estado real, não etiqueta decorativa nem unidade aprovada.
        s=s.replace('<span class="fx-tag">Proposta</span>','<span class="proposal-note"> (proposta)</span>')
        if rel.endswith('b-log-sl/index.html') or rel.endswith('17-b-fron/index.html'):
            s=re.sub(r'<article class="fx-card fx-card-unit">.*?<span class="fx-unit-parent">(.*?)</span></article>',r'<p class="unit-affiliation">\1</p>',s,count=1,flags=re.S)
        if rel.endswith('3de/index.html') or rel.endswith('5de/index.html'):
            s=re.sub(r'<div class="u-root">[^<]*</div>','',s,count=1)
        # A lone "Início" link on the current page is not a navigation menu.
        parents={
            "exercito/batalhoes/guarda-presidencial/index.html":("../../comandos/planalto/","CMP"),
            "exercito/brigadas/pantanal/index.html":("../../divisoes/1de/","1ª DE"),
            "exercito/brigadas/pantanal/unidades/17-b-fron/index.html":("../../","Brigada de Pantanal"),
            "exercito/brigadas/selva/unidades/b-log-sl/index.html":("../../","Brigada de Selva"),
            "exercito/comandos/planalto/index.html":("../../","Exército"),
            "exercito/regimentos/carros-de-combate/index.html":("../../brigadas/cav-bld/","Brigada de Cavalaria Blindada"),
            "exercito/regimentos/cavalaria-de-guardas/index.html":("../../comandos/planalto/","CMP"),
            "exercito/tropas/caatinga/index.html":("../../divisoes/1de/","1ª DE"),
        }
        if rel in parents:
            href,label=parents[rel]
            s=re.sub(r'(<nav\b[^>]*>)\s*<a href="index\.html"(?: aria-current="page")?>Início</a>\s*(</nav>)',lambda m:m.group(1)+'<a href="'+href+'">'+label+'</a>'+m.group(2),s,count=1)
        if rel.endswith("batalhoes/policia-exercito/index.html"):
            s=s.replace('>Organização superior</a>','>1ª Divisão de Exército</a>',1)
        elif rel.endswith("divisoes/3de/index.html") or rel.endswith("divisoes/5de/index.html"):
            s=s.replace('>Organização superior</a>','>Exército Brasileiro</a>',1)
        if rel.endswith("brigadas/cav-mec/index.html"):
            s=s.replace('<p class="sub">Cavalaria mecanizada</p>','')
        if rel.endswith("brigadas/inf-mec/index.html"):
            s=s.replace('<p class="sub">Infantaria mecanizada</p>','')
        s=re.sub(r'<body class="([^"]+)"',r'<body class="\1 editorial-batch2"',s,count=1)
        if s==old:raise RuntimeError("Página sem revisão: "+rel)
        p.write_text(s,encoding="utf-8")
        rows.append({"page":rel,"changed":True})
    print("BATCH2_CLEAN "+json.dumps(rows,ensure_ascii=False))
    return rows
