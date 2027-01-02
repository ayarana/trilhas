from pathlib import Path
import re, html, json

def render(root, data):
    source = (root.parent/'Estudos Pré-Mestrado'/'roteiro-leitura-pre-mestrado.html').read_text(encoding='utf-8')
    head = source[:source.index('<body>')]
    head = re.sub(r'<title>.*?</title>', '<title>Bacharelado em Física · UFPR · Estudos</title>', head)
    top = source[source.index('<div class="top">'):source.index('<div class="eyebrow">')]
    star = re.search(r'<span class=star>(.*?)</span>', source).group(1)
    arrow = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17L17 7M8 7h9v9"/></svg>'
    script = source[source.rindex('<script>'):]
    script = script.replace('estudos-lidos-mestrado', 'estudos-lidos-ufpr-fisica').replace('estudos-notas-mestrado','estudos-notas-ufpr-fisica').replace("+' lidos'", "+' concluídos'")
    e = html.escape
    def link(k):
        r=data['refs'][k]
        return f'<a class="lk" href="{e(r["url"])}" target="_blank" rel="noopener">{e(r["title"])} {arrow}</a>'
    def item(id,title,text,links,core=True):
        return f'<li class="item{" core" if core else ""}"><label class="chk"><input type="checkbox" data-id="{id}" aria-label="Marcar como concluído"></label><div><div class="title">{("<span class=star>"+star+"</span>") if core else ""}{e(title)}</div>{text}<div class="links">{links}<button type="button" class="nb" data-id="{id}">✎ Anotações</button></div><textarea class="nt" data-id="{id}" rows="3" placeholder="Suas anotações sobre este item…" aria-label="Anotações"></textarea></div></li>'
    groups=[(0,'Preparação opcional')]+[(n,f'{n}º período') for n in range(1,9)]+[(9,'Optativas escolhidas · 180 h')]
    optional_courses = {'CF2423', 'CF2424'}
    essential_count = 0
    sections=[]
    for s,title in groups:
        cards=[]
        for c in [c for c in data['courses'] if c['s']==s]:
            essential = 1 <= s <= 9 and c['c'] not in optional_courses
            essential_count += essential
            text=f'<p class="why"><b>{c["h"]} h de referência · {e(c["pre"])}</b></p><p class="why">{e(c["topics"])}</p><p class="why"><b>Leitura dirigida.</b> {e(c["book"])}</p><p class="why"><b>Para concluir.</b> {e(c["task"])}</p>'
            if not essential: text='<p class="why"><b>Opcional no autoestudo.</b></p>'+text
            if c['extra']: text+=f'<p class="why">{e(c["extra"])}</p>'
            text+='<p class="why">A primeira fonte abaixo é o eixo de estudo. Use o livro e as demais fontes para cobrir os tópicos e realizar a entrega. Marque o item após concluir essa combinação de estudo e exercícios.</p>'
            cards.append(item('ufpr-'+c['c'],c['c']+' · '+c['n'],text,''.join(link(k) for k in c['refs']),essential))
        sections.append(f'<section class="ph" id="p{s}"><div class="phh"><span class="num">{s if s else "0"}</span><h2>{e(title)}</h2></div><ul class="items">'+''.join(cards)+'</ul></section>')
    # Artigos são apresentados como aprofundamento, no mesmo formato das demais trilhas.
    papers=[('lorenz','Depois de cálculo e métodos computacionais. Reproduzir uma trajetória, variar o passo e distinguir erro numérico de sensibilidade às condições iniciais.'),('ruth','Depois de Física Moderna. Reconstruir a evidência de espalhamento que motivou a mudança de modelo atômico.'),('bohr','Depois de Estrutura da Matéria. Identificar postulados, previsões espectrais e limites do modelo.'),('einstein','Depois de Mecânica Estatística. Relacionar difusão, flutuações e a interpretação microscópica da matéria.'),('epr','Depois de Mecânica Quântica 2. Reconstruir o argumento com estados compostos.'),('bell','Depois de EPR. Identificar as hipóteses e derivar uma desigualdade em um exemplo simples.')]
    sections.append('<section class="ph" id="papers"><div class="phh"><span class="num">+</span><h2>Artigos para aprofundar</h2></div><ul class="items">'+''.join(item('paper-'+k,data['refs'][k]['title'],f'<p class="why">{e(t)}</p>',link(k),False) for k,t in papers)+'</ul></section>')
    intro='Trilha de autoestudo baseada na matriz UFPR 2025, com oito períodos e três optativas escolhidas. O filtro de estrelas mostra o percurso essencial. Nos laboratórios, vídeos e análise de dados orientam o estudo.'
    bar=source[source.index('<div class="bar">'):source.index('<section class="ph"')]
    nav=''.join(f'<a class="chip" href="#p{s}">{e(title)}</a>' for s,title in groups)+'<a class="chip" href="#papers">Artigos</a><a class="chip" href="#fontes">Fontes</a>'
    bar=re.sub(r'<nav class="chips".*?</nav>',f'<nav class="chips" aria-label="Períodos">{nav}</nav>',bar,flags=re.S)
    bar=bar.replace('0 de 25 lidos', f'0 de {len(data["courses"]) + len(papers)} concluídos')
    notes='''<div class="note"><b>Como seguir.</b> Os itens com estrela são necessários para concluir o percurso escolhido. Os dois TCCs ficam disponíveis para quem quiser desenvolver um projeto de pesquisa. Em cada disciplina escolhida, estudar os tópicos, resolver os problemas e fazer a atividade descrita. A barra acompanha todos os itens, como nas demais trilhas. Use o filtro de estrelas para ver o percurso essencial.</div>
<div class="note"><b>Base e adaptações.</b> Consulta em 02/01/2027. A matriz mais recente localizada foi a versão 2025. Códigos, períodos e cargas vêm da matriz. Ementas foram conferidas no documento oficial. A seleção de recursos, tarefas e critérios é autoral. Python foi escolhido para a programação. Os cursos MIT atravessam disciplinas e devem ser usados por tópico. Para complexas, EDPs, Green e métodos variacionais, os livros indicados completam as aulas abertas.</div>
<div class="note"><b>Ritmo de estudo.</b> Distribuir o tempo entre leitura, exercícios e revisão de erros. Tentar os problemas antes de ver soluções. Como diagnóstico autoral, buscar 70% de acerto sem ajuda, corrigindo e explicando os demais. As 2.400 h oficiais não incluem toda a dedicação pessoal. Em ritmo parcial, o percurso pode levar mais de quatro anos. Muitos cursos avançados estão em inglês. Nussenzveig, Guidorizzi, Butkov e Lemos oferecem apoio em português.</div>
<div class="note"><b>Experimentos em casa.</b> Assistir aos exemplos de MIT e Harvard, desenhar as montagens e comparar modelos com dados públicos ou simulações identificadas. O catálogo Harvard descreve as montagens e seu canal reúne demonstrações. O Junior Lab possui roteiros e apresentações de resultados, sem vídeo completo de cada experimento. Essa adaptação deixa uma lacuna em montagem, calibração e manuseio. Não confere diploma ou créditos oficiais.</div>
<div class="note"><b>Cargas e escolhas.</b> O PDF informa 2.100 h obrigatórias, 180 h optativas e 120 h formativas. A página de apresentação informa 1.950 h obrigatórias. Foi adotada a periodização do PDF. As 240 h de extensão são parcialmente contidas em componentes e não devem ser somadas novamente ao total de 2.400 h. As optativas escolhidas são Métodos de Física Computacional 1, História da Física A e Física do Estado Sólido. A lista oficial permite outros percursos.</div>'''
    docs='<section class="ph" id="fontes"><div class="phh"><span class="num">↗</span><h2>Documentos oficiais</h2></div><div class="links">'+''.join(link(k) for k in ['matriz','ppc','res','ementas','fichas'])+'</div><p class="intro">Livros e cursos foram selecionados para estudo de graduação. Alguns livros e artigos exigem compra ou acesso por biblioteca. Anotações e marcações ficam no navegador, conforme o funcionamento das demais trilhas.</p></section>'
    content=head+'<body><div class="wrap">'+top+'<div class="eyebrow">Roteiro de estudo</div><h1><span class="grad">Bacharelado em Física · UFPR</span></h1><p class="intro">'+intro+'</p><div class="pills"><span class="pill">8 períodos</span><span class="pill">'+str(essential_count)+' '+star+' essenciais</span><span class="pill">'+str(len(data["refs"]))+' fontes</span></div>'+bar+notes+''.join(sections)+docs+'</div>'+script
    (root/'index.html').write_text(content,encoding='utf-8')
