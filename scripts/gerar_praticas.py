"""Gera as páginas da aba Práticas a partir de _fontes/praticas.html.

- praticas/index.html: lista das metodologias, cada uma com link para a sua página
- praticas/<endereco>/index.html: a metodologia aberta, com prompts e botão do Word

Para mudar o texto de uma metodologia, edite _fontes/praticas.html e rode:
    python scripts/gerar_praticas.py
(Pastas que começam com _ não são publicadas pelo GitHub Pages.)
"""
import html, json, re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = 'https://isaacbrasil.com.br'

# id do bloco na fonte -> endereço da página
ENDERECOS = {
    'pbl': 'pbl',
    'sala-invertida': 'sala-de-aula-invertida',
    'peer-instruction': 'peer-instruction',
    'estudo-de-caso': 'estudo-de-caso',
    'juri-simulado': 'juri-simulado',
}

fonte = (RAIZ / '_fontes/praticas.html').read_text(encoding='utf-8')
fonte = re.sub(r'<!-- FONTE DAS PÁGINAS.*?-->\n\n', '', fonte, flags=re.S)


def um(padrao, texto, flags=re.S):
    achados = re.findall(padrao, texto, flags)
    assert len(achados) == 1, (padrao, len(achados))
    return achados[0]


def trocar(texto, velho, novo):
    assert texto.count(velho) == 1, velho
    return texto.replace(velho, novo)


cabeca = um(r'^(.*?</head>)', fonte)
i_main = fonte.index('<main id="conteudo">')
i_lista = fonte.index('<div class="pt-lista">')
fim_lista = fonte.index('\n      </div>\n\n      <div class="pt-intro">')
corpo_ini = fonte[len(cabeca):i_main]               # <body> + cabeçalho
intro = um(r'(      <div class="pt-intro">.*?</div>\n)', fonte)
i_rodape = fonte.index('<!-- ============ RODAPÉ ============')
i_script = fonte.index("<script>\ndocument.getElementById('ano')")
rodape = fonte[i_rodape:i_script]
script = fonte[i_script:fonte.rindex('</body>')]

blocos = re.findall(r'( *<!-- =+ [^>]*? =+ -->\n)?( *<details class="pt-item" id="([^"]+)" data-titulo="([^"]+)">.*?</details>)',
                    fonte[i_lista:fim_lista], re.S)
assert [b[2] for b in blocos] == list(ENDERECOS), [b[2] for b in blocos]

itens = []
for _, bloco, ident, titulo in blocos:
    itens.append({
        'id': ident, 'end': ENDERECOS[ident], 'titulo': html.unescape(titulo), 'bloco': bloco,
        'n': um(r'<span class="pt-n">([^<]+)</span>', bloco),
        'nome': html.unescape(um(r'<span class="pt-t">([^<]+)</span>', bloco)),
        'resumo': html.unescape(um(r'<span class="pt-r">([^<]+)</span>', bloco)),
        'cab': um(r'<summary>\n(.*?)\n *</summary>', bloco),
    })


def ld(dados):
    return ('  <script type="application/ld+json">\n'
            + json.dumps({'@context': 'https://schema.org', '@graph': dados}, ensure_ascii=False, indent=2)
            + '\n  </script>\n')


PESSOA = {'@type': 'Person', '@id': SITE + '/#isaac', 'name': 'Isaac Brasil', 'url': SITE + '/'}


def cabeca_para(titulo, desc, url, dados, nivel):
    c = cabeca
    attr = lambda t: html.escape(t, quote=True)
    c = re.sub(r'<title>.*?</title>', f'<title>{html.escape(titulo, quote=False)}</title>', c)
    c = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + attr(desc), c)
    c = re.sub(r'(<meta (?:property="og|name="twitter):title" content=")[^"]*', lambda m: m.group(1) + attr(titulo), c)
    c = re.sub(r'(<meta (?:property="og|name="twitter):description" content=")[^"]*', lambda m: m.group(1) + attr(desc), c)
    c = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, c)
    c = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, c)
    c = re.sub(r'  <script type="application/ld\+json">.*?</script>\n', lambda m: ld(dados), c, flags=re.S)
    if nivel == 2:
        c = c.replace('href="../', 'href="../../')
    return c


def subir(t):  # caminhos relativos um nível acima
    return t.replace('href="../', 'href="../../').replace('src="../', 'src="../../')


aviso = '<!-- Gerado por scripts/gerar_praticas.py a partir de _fontes/praticas.html. Não edite aqui. -->\n'

# ---------- Lista: praticas/index.html ----------
linhas = []
for it in itens:
    cab = it['cab'].replace('<span class="pt-x" aria-hidden="true"></span>',
                            '<span class="pt-x pt-seta" aria-hidden="true"></span>')
    linhas.append(f'        <a class="pt-item pt-link" href="{it["end"]}/">\n{cab}\n        </a>')

url_lista = SITE + '/praticas/'
dados_lista = [
    {'@type': 'CollectionPage', '@id': url_lista + '#pagina', 'name': 'Práticas: metodologias ativas com IA',
     'url': url_lista, 'author': {'@id': SITE + '/#isaac'}, 'inLanguage': 'pt-BR',
     'mainEntity': {'@type': 'ItemList', 'itemListElement': [
         {'@type': 'ListItem', 'position': k + 1, 'name': it['titulo'], 'url': f'{url_lista}{it["end"]}/'}
         for k, it in enumerate(itens)]}},
    PESSOA,
    {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Isaac Brasil', 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Práticas', 'item': url_lista}]},
]
c_lista = re.sub(r'  <script type="application/ld\+json">.*?</script>\n', lambda m: ld(dados_lista), cabeca, flags=re.S)
redir = json.dumps(ENDERECOS)
lista = (c_lista.replace('<!DOCTYPE html>', '<!DOCTYPE html>\n' + aviso, 1) + corpo_ini
         + fonte[i_main:i_lista] + '<div class="pt-lista">\n\n' + '\n\n'.join(linhas) + '\n\n      </div>\n\n'
         + intro + '\n    </div>\n  </div>\n</main>\n\n' + rodape
         + "<script>\ndocument.getElementById('ano').textContent = new Date().getFullYear();\n"
         + f"/* Links antigos (praticas/#pbl) levam à página da metodologia */\n(function(){{var m={redir},h=location.hash.slice(1);if(m[h])location.replace(m[h]+'/');}})();\n"
         + '</script>\n\n</body>\n</html>\n')
(RAIZ / 'praticas/index.html').write_text(lista, encoding='utf-8')

# ---------- Uma página por metodologia ----------
for it in itens:
    url = f'{url_lista}{it["end"]}/'
    titulo = f'{it["titulo"]}: roteiro e prompts | Isaac Brasil'
    desc = (f'{it["nome"]} com IA, passo a passo. {it["resumo"]} '
            'Prompts prontos com o seu tema e a metodologia em Word.')
    dados = [
        {'@type': 'LearningResource', '@id': url + '#pagina', 'name': it['titulo'], 'description': desc,
         'url': url, 'learningResourceType': 'Roteiro de aula', 'inLanguage': 'pt-BR',
         'audience': {'@type': 'EducationalAudience', 'educationalRole': 'teacher'},
         'author': {'@id': SITE + '/#isaac'}, 'isPartOf': {'@id': url_lista + '#pagina'}},
        PESSOA,
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Isaac Brasil', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Práticas', 'item': url_lista},
            {'@type': 'ListItem', 'position': 3, 'name': it['nome'], 'item': url}]},
    ]
    outras = '\n'.join(
        f'          <li><a href="../{o["end"]}/"><span class="pt-n">{o["n"]}</span>'
        f'<span><b>{html.escape(o["nome"])}</b><small>{html.escape(o["resumo"])}</small></span></a></li>'
        for o in itens if o is not it)
    bloco = trocar(it['bloco'], f'<details class="pt-item" id="{it["id"]}"',
                   f'<details class="pt-item pt-unica" id="{it["id"]}" open')
    meio = (f'<main id="conteudo">\n  <div class="tab-panel active" id="praticas">\n    <div class="pt-wrap">\n\n'
            f'      <section class="pt-hero">\n        <a class="pt-voltar" href="../">Todas as práticas</a>\n'
            f'        <h1 class="pt-oculto">{html.escape(it["titulo"])}</h1>\n      </section>\n\n'
            f'      <div class="pt-lista">\n{bloco}\n      </div>\n\n'
            f'      <nav class="pt-outras" aria-label="Outras práticas">\n        <h2>Outras práticas</h2>\n'
            f'        <ul>\n{outras}\n        </ul>\n      </nav>\n\n'
            f'    </div>\n  </div>\n</main>\n\n')
    corpo = subir(corpo_ini).replace(' aria-current="page"', '')
    pagina = (cabeca_para(titulo, desc, url, dados, 2).replace('<!DOCTYPE html>', '<!DOCTYPE html>\n' + aviso, 1)
              + corpo + meio + subir(rodape) + script + '</body>\n</html>\n')
    pasta = RAIZ / 'praticas' / it['end']
    pasta.mkdir(exist_ok=True)
    (pasta / 'index.html').write_text(pagina, encoding='utf-8')
    print('ok', url, '|', len(desc), 'caracteres na descrição')
print('ok', url_lista)
