# -*- coding: utf-8 -*-
r"""(27/11/2026, Claude, pedido do doug) Regra geral "ENTREGA PARA OUTRA PESSOA": tudo o que vai para outra pessoa roda em
qualquer computador e no celular; quando precisa de programa, vem com instalador automatico.
Acrescenta (sem mexer no que existe; rodar de novo nao duplica; backup .antes_entrega_27nov antes):
  1. OFICINA_FORJA\receitas_gerais.py: REGRAS['entrega_nao_portatil'], RECEITA_ENTREGA (quando, reconhecer, lista, passos,
     prova) e a funcao conferir_entrega(pasta_ou_zip) que faz a lista de conferencia sozinha.
  2. OFICINA_FORJA\receitas_desenvolvimento.py: ENTREGA_OUTRA_PESSOA + secao no indice; regenera RECEITAS_DESENVOLVIMENTO.md
     (so se o .md atual for igual ao que o .py gera, para nao perder edicao feita a mao).
  3. TRIANGULO_V1\REGRAS_GERAIS.md: secao nova no fim.
"""
import glob, os, py_compile, shutil, sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
OF = glob.glob(r"E:\PROJETOS\RIP*\OFICINA_FORJA")[0]
RG = os.path.join(OF, "receitas_gerais.py")
RD = os.path.join(OF, "receitas_desenvolvimento.py")
MD = os.path.join(OF, "RECEITAS_DESENVOLVIMENTO.md")
REGMD = r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\TRIANGULO_V1\REGRAS_GERAIS.md"
SUF = ".antes_entrega_27nov"


def backup(p):
    if not os.path.exists(p + SUF):
        shutil.copy2(p, p + SUF)


def carregar(p, nome):
    sp = importlib.util.spec_from_file_location(nome, p)
    m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, os.path.dirname(p))
    sp.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------ 1. receitas_gerais.py
REGRA = """    # (27/11/2026, Claude, pedido do doug) ENTREGA PARA OUTRA PESSOA (beta tester, amigo, cliente)
    'entrega_nao_portatil': ('a pessoa abre o que o doug mandou e aparece "tipo de arquivo nao suportado", pagina sem audio/'
                             'imagem, "nao encontrado", ou so funciona no PC do doug (atalho .lnk, caminho E:\\\\ ou file:///E:/, '
                             '.bat sem versao Mac/Linux, programa Python sem instalador)',
                             'montar um PACOTE: pasta com tudo dentro, caminhos relativos (ou midia embutida na pagina), formatos '
                             'universais (MP3, MP4 H.264, JPG/PNG, PDF, HTML), ABRIR_AQUI + LEIA-ME, instalador automatico ou '
                             'executavel portatil quando precisar de programa, e caminho de volta do feedback (arquivo + copiar '
                             'para o WhatsApp + importador do lado do doug); conferir com conferir_entrega()',
                             'descompactar o .zip em OUTRA pasta de OUTRO disco (com espaco e acento no nome) e abrir no Chrome, '
                             'Edge e Firefox, no tamanho de PC e de celular: midia toca, botoes funcionam, o envio gera o arquivo, '
                             'e o importador le esse arquivo'),
}
"""

EXTRA = r'''

# (27/11/2026, Claude, pedido do doug) RECEITA "ENTREGA PARA OUTRA PESSOA". Caso real: HIPNO-LAB, 27/11: a pasta de feedback
# mandada ao beta tester so tinha atalhos .lnk para E:\...; no outro sistema: "tipo de arquivo nao suportado".
RECEITA_ENTREGA = dict(
    quando='qualquer coisa que sai do PC do doug para outra pessoa: paginas de avaliacao, galerias de audio/imagem/video, '
           'programas, jogos, relatorios',
    reconhecer=['tem .lnk ou .url (atalho do Windows: so abre no Windows e so no PC que tem o destino)',
                'tem caminho absoluto: E:\\..., C:\\Users\\..., file:///E:/..., /Users/..., /home/...',
                'formato que nem todo aparelho toca: WAV pesado, WMA, OGG/WEBM no iPhone antigo, AVI/MKV/WMV, HEIC/TIFF/BMP',
                'so tem .bat/.exe/.ps1 (nada para Mac e Linux) ou tem .py sem instalador',
                'a pagina pede nota/comentario mas nao tem jeito de mandar de volta (so localStorage do navegador da pessoa)'],
    lista=['1 nada de atalho .lnk/.url: copiar o arquivo de verdade para dentro do pacote',
           '2 nada de caminho absoluto: tudo relativo a pasta do pacote; melhor ainda, midia EMBUTIDA na pagina (data:, base64): '
           'assim abre ate de dentro do .zip e no celular (Android abre por content://, que nao acha arquivo vizinho)',
           '3 formatos universais: audio MP3 (toca em Chrome, Edge, Firefox, Safari, Android e iPhone; AAC/M4A e menor mas o '
           'Firefox no Linux depende do sistema), video MP4 H.264 + AAC, imagem JPG/PNG, documento PDF/HTML/TXT',
           '4 nomes de arquivo sem acento e sem espaco dentro do pacote; ABRIR_AQUI.html + LEIA-ME.txt na raiz',
           '5 tamanho: medir o .zip; se passar de ~16 MB fazer tambem a versao LEVE (MP3 32 kbps mono, imagens menores)',
           '6 quando precisar de programa: instalador automatico (INSTALAR.bat que baixa/instala Python portatil e as '
           'dependencias numa .venv da propria pasta) ou executavel portatil (PyInstaller); para Mac e Linux: instalar.sh/'
           '.command com o mesmo passo a passo e instrucoes no LEIA-ME',
           '7 caminho de volta do feedback: notas guardadas sozinhas + botao "Enviar avaliacao" que gera UM arquivo (texto '
           'legivel + bloco de dados JSON) + "Copiar para o WhatsApp"; importador do lado do doug que le o arquivo OU o texto '
           'colado e grava no grafo GEP do programa com o nome do avaliador (sem misturar com douglas_feedback)',
           '8 teste de verdade: descompactar em outra pasta de outro disco, abrir no Chrome, Edge e Firefox, no tamanho de PC '
           'e de celular (390 px), tocar a midia, enviar a avaliacao e importar o arquivo gerado',
           '9 sem lixo: copias de teste apagadas; no C so fica o pacote'],
    passos=['rodar conferir_entrega(pasta_ou_zip) no que ia ser mandado (mostra o que esta errado)',
            'gerar o pacote com um script (nunca a mao): le os dados de origem, converte a midia, monta as paginas e o .zip',
            'rodar conferir_entrega no pacote ate dar ok', 'rodar o teste de verdade (item 8 da lista)',
            'mandar o .zip (ou a versao LEVE pelo WhatsApp) e guardar o importador junto do programa'],
    prova='HIPNO-LAB 27/11: pacote_beta_vozes.py (E:\\PROJETOS\\HEM - HIPNOSE E MEDITACAO\\PROGRAMA\\ferramentas) gerou 2 .zip '
          '(COMPLETO 33 MB e LEVE 8,5 MB); descompactados em D:\\ numa pasta com espaco e acento: Chromium, Edge e Firefox, '
          'PC e celular, 124 audios, tocou/enviou/copiou/reabriu ok; importar_avaliacao_beta.py leu o arquivo e o texto do '
          'WhatsApp e gravou no hipnolab.gep.sqlite (validador PASSOU).')


def conferir_entrega(alvo, limite_mb=16):
    """Lista de conferencia da ENTREGA PARA OUTRA PESSOA, sozinha. alvo = pasta ou .zip.
    Devolve dict(ok, erros=[...], avisos=[...], tamanho_mb). ok = nenhum erro (avisos nao bloqueiam)."""
    import zipfile
    TEXTO = ('.html', '.htm', '.js', '.css', '.json', '.md', '.txt', '.py', '.bat', '.cmd', '.sh', '.command', '.ps1', '.svg', '.csv')
    RUINS = {'.wma': 'WMA so toca no Windows', '.avi': 'AVI nao toca no navegador', '.mkv': 'MKV nao toca no Safari/iPhone',
             '.wmv': 'WMV so no Windows', '.heic': 'HEIC nao abre fora do Apple', '.tif': 'TIFF nao abre no navegador',
             '.tiff': 'TIFF nao abre no navegador', '.ogg': 'OGG nao toca em iPhone antigo', '.webm': 'WEBM nao toca em iPhone antigo',
             '.flac': 'FLAC e pesado e nao toca em todo lugar', '.wav': 'WAV toca mas e pesado (use MP3)', '.bmp': 'BMP e pesado (use PNG/JPG)',
             '.mov': 'MOV pode nao tocar no Chrome/Android (use MP4 H.264)'}
    ABS = re.compile(r'(?i)(?<![A-Za-z0-9])[a-z]:[\\/](?=[A-Za-z0-9_ .\-%]{2})|file:///|/Users/[A-Za-z]|/home/[a-z]')
    arqs = []                                     # (nome relativo, bytes, leitor)
    if os.path.isfile(alvo) and alvo.lower().endswith('.zip'):
        z = zipfile.ZipFile(alvo)
        for i in z.infolist():
            if not i.is_dir():
                arqs.append((i.filename, i.file_size, (lambda n=i.filename: z.read(n))))
        tam = os.path.getsize(alvo)
    else:
        for raiz, _, nomes in os.walk(alvo):
            for n in nomes:
                c = os.path.join(raiz, n)
                arqs.append((os.path.relpath(c, alvo).replace('\\', '/'), os.path.getsize(c), (lambda c=c: open(c, 'rb').read())))
        tam = sum(a[1] for a in arqs)
    erros, avisos = [], []
    ext = lambda n: os.path.splitext(n)[1].lower()
    nomes = [a[0] for a in arqs]
    for n, b, ler in arqs:
        e = ext(n)
        if e in ('.lnk', '.url'):
            erros.append(f'{n}: atalho do Windows (so abre no PC do doug)')
        if e in RUINS:
            (avisos if e in ('.wav', '.bmp', '.mov', '.flac', '.ogg', '.webm') else erros).append(f'{n}: {RUINS[e]}')
        if any(ord(ch) > 127 for ch in n) or ' ' in os.path.basename(n):
            avisos.append(f'{n}: nome com acento ou espaco (pode virar letra estranha em outro sistema)')
        if e in TEXTO and b < 64 * 2 ** 20:
            t = ler().decode('utf-8', 'replace')
            for m in list(ABS.finditer(t))[:3]:
                trecho = t[max(0, m.start() - 20):m.end() + 40].replace('\n', ' ')
                erros.append(f'{n}: caminho absoluto "...{trecho}..."')
            if e in ('.html', '.htm') and re.search(r'<(textarea|input)\b', t, re.I) and not re.search(
                    r'download|navigator\.share|clipboard|execCommand\(.copy', t):
                avisos.append(f'{n}: pede notas/comentarios mas nao tem caminho de volta (arquivo para baixar ou copiar)')
    so_win = [n for n in nomes if ext(n) in ('.bat', '.cmd', '.exe', '.ps1')]
    tem_unix = any(ext(n) in ('.sh', '.command') for n in nomes)
    if so_win and not tem_unix:
        avisos.append('so tem ' + ', '.join(sorted({ext(n) for n in so_win})) + ': falta instalar.sh/.command ou instrucoes '
                      'para Mac e Linux no LEIA-ME')
    if any(ext(n) == '.py' for n in nomes) and not any(os.path.basename(n).lower().startswith(('instalar', 'install', 'requirements'))
                                                      for n in nomes):
        avisos.append('tem .py sem instalador (INSTALAR.bat/instalar.sh/requirements.txt) nem executavel portatil')
    if not any(os.path.basename(n).lower().startswith(('abrir_aqui', 'leia-me', 'leiame', 'readme', 'index.html')) for n in nomes):
        avisos.append('falta ABRIR_AQUI.html ou LEIA-ME.txt na raiz')
    mb = round(tam / 2 ** 20, 1)
    if mb > limite_mb:
        avisos.append(f'{mb} MB: grande para mandar como midia no WhatsApp (faca tambem uma versao LEVE)')
    return dict(ok=not erros, erros=erros, avisos=avisos, tamanho_mb=mb, arquivos=len(arqs))
'''

t = open(RG, encoding="utf-8").read()
if "entrega_nao_portatil" in t:
    print("receitas_gerais.py: ja tem")
else:
    backup(RG)
    i = t.index("\n}\n", t.index("REGRAS = {"))
    t = t[:i + 1] + REGRA.rstrip("}\n").rstrip() + "\n}\n" + t[i + 3:]
    j = t.index("\nLIM = {")
    t = t[:j] + EXTRA + t[j:]
    tmp = RG + ".tmp_27nov"
    open(tmp, "w", encoding="utf-8").write(t)
    py_compile.compile(tmp, doraise=True)
    os.replace(tmp, RG)
    print("receitas_gerais.py: regra + RECEITA_ENTREGA + conferir_entrega")
m = carregar(RG, "rg_teste")
print("  ", len(m.REGRAS), "regras; conferir_entrega:", callable(m.conferir_entrega))

# ------------------------------------------------------------------------------------------------ 2. receitas_desenvolvimento.py
ENT = r'''

# ============================================================================== ENTREGA PARA OUTRA PESSOA (27/11/2026)
# (Claude, pedido do doug: "tudo o que for para outras pessoas tem de rodar em qualquer computador, e quando precisar de algum
# programa, vem com instalador automatico".) Vale DEPOIS da etapa 8 (pronto com prova), sempre que o resultado sai do PC do
# doug. A conferencia automatica e receitas_gerais.conferir_entrega(pasta_ou_zip); o passo a passo e receitas_gerais.RECEITA_ENTREGA.
ENTREGA_OUTRA_PESSOA = dict(
    titulo='Entrega para outra pessoa (beta tester, amigo, cliente)',
    quando='o pedido fala em mandar, enviar, compartilhar, beta tester, amigo, cliente, celular, WhatsApp, outro computador',
    palavras=['mandar', 'enviar', 'compartilhar', 'beta tester', 'tester', 'amigo', 'cliente', 'whatsapp', 'celular',
              'outro computador', 'outro pc', 'portatil', 'pacote'],
    lista=['nada de atalho .lnk/.url', 'nada de caminho absoluto (E:\\, C:\\Users, file:///)',
           'formatos universais: MP3, MP4 H.264, JPG/PNG, PDF, HTML, TXT',
           'midia embutida na pagina ou caminho relativo dentro da pasta do pacote', 'ABRIR_AQUI.html + LEIA-ME.txt na raiz',
           'versao LEVE se o .zip passar de ~16 MB',
           'precisa de Python ou outro programa: INSTALAR.bat automatico (Python portatil + .venv na pasta) ou executavel '
           'portatil; instalar.sh/.command e instrucoes para Mac e Linux',
           'caminho de volta do feedback: botao Enviar (um arquivo: texto + dados JSON) + Copiar para o WhatsApp + importador '
           'do lado do doug, com o nome do avaliador',
           'testar copiado em OUTRA pasta de OUTRO disco, no Chrome, Edge e Firefox, PC e celular',
           'sem lixo no C: so o pacote'],
    estrutura=['<PACOTE>/ABRIR_AQUI.html', '<PACOTE>/LEIA-ME.txt', '<PACOTE>/<pagina>.html (midia embutida)',
               '<PACOTE>/audios|imagens|videos/ (copia solta, caminho relativo, opcional)',
               '<PACOTE>/INSTALAR.bat + instalar.sh + instalar.command (so se precisar de programa)',
               'no programa do doug: ferramentas/pacote_<nome>.py (gera) e ferramentas/importar_<nome>.py (volta)'],
    testes=['receitas_gerais.conferir_entrega(zip)["ok"] == True', 'abrir descompactado em outro disco: midia toca, envio gera arquivo',
            'importador le o arquivo gerado e o texto colado do WhatsApp; rodar 2 vezes nao duplica'],
    prova='HIPNO-LAB 27/11 (pacote_beta_vozes.py + importar_avaliacao_beta.py): 2 zips, testes em Chromium/Edge/Firefox, PC e '
          'celular, todos ok; relatorio em RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\27NOV_hipnolab_portatil')
'''

IDX = r'''    # (27/11/2026) receita de ENTREGA PARA OUTRA PESSOA
    e = ENTREGA_OUTRA_PESSOA
    L += ['', f"## {e['titulo']}", '', '*Regra geral do doug (27/11/2026): tudo o que for para outras pessoas tem de rodar em '
          'qualquer computador (Windows, Mac, Linux) e no celular, sem instalar nada; quando precisar de algum programa, vem com '
          'instalador automatico. Conferencia automatica: `receitas_gerais.conferir_entrega(pasta_ou_zip)`; passo a passo: '
          '`receitas_gerais.RECEITA_ENTREGA`.*', '', f"**Quando usar:** {e['quando']}. **Palavras que denunciam no pedido:** "
          f"{', '.join(e['palavras'])}.", '', '**Lista de conferencia (tudo tem de ser sim):**', '']
    L += [f'{i + 1}. {x}' for i, x in enumerate(e['lista'])]
    L += ['', '**Estrutura do pacote:**', ''] + [f'- {x}' for x in e['estrutura']]
    L += ['', '**Testes:** ' + '; '.join(e['testes']) + '.', '', f"**Como provar que funciona:** {e['prova']}."]
'''

t = open(RD, encoding="utf-8").read()
if "ENTREGA_OUTRA_PESSOA" in t:
    print("receitas_desenvolvimento.py: ja tem")
else:
    # o .md atual e igual ao que o .py gera? (se alguem editou o .md a mao, nao regenera)
    rd_velho = carregar(RD, "rd_velho")
    tmp_md = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_md_gerado_antes.md")
    rd_velho.gerar_indice(tmp_md)
    igual = open(tmp_md, encoding="utf-8").read() == open(MD, encoding="utf-8").read()
    os.remove(tmp_md)
    print("  RECEITAS_DESENVOLVIMENTO.md atual = gerado pelo .py?", igual)
    backup(RD)
    backup(MD)
    j = t.index("# ======", t.index("CATEGORIAS = {"))           # cabecalho "uso", logo depois das CATEGORIAS
    t = t[:j] + ENT.lstrip("\n") + "\n\n" + t[j:]
    k = t.index("    with open(caminho, 'w', encoding='utf-8') as f:\n        f.write('\\n'.join(L) + '\\n')")
    t = t[:k] + IDX + t[k:]
    tmp = RD + ".tmp_27nov"
    open(tmp, "w", encoding="utf-8").write(t)
    py_compile.compile(tmp, doraise=True)
    os.replace(tmp, RD)
    rd = carregar(RD, "rd_novo")
    if igual:
        rd.gerar_indice()
        print("receitas_desenvolvimento.py + RECEITAS_DESENVOLVIMENTO.md regenerado")
    else:
        sec = os.path.join(OF, "RECEITAS_DESENVOLVIMENTO.md.tmp_secao")
        rd.gerar_indice(sec)
        s = open(sec, encoding="utf-8").read()
        s = s[s.index("\n## " + rd.ENTREGA_OUTRA_PESSOA["titulo"]):]
        open(MD, "a", encoding="utf-8").write(s)
        os.remove(sec)
        print("receitas_desenvolvimento.py + secao acrescentada no fim do .md (o .md tinha edicao a mao)")

# ------------------------------------------------------------------------------------------------ 3. REGRAS_GERAIS.md
SECAO = r"""

## Entrega para outra pessoa (27/11/2026, Claude, pedido do doug: HIPNO-LAB para o beta tester)

**Regra geral do doug:** tudo o que for para outras pessoas tem de rodar em **qualquer computador** (Windows, Mac, Linux) e
**no celular** (Android e iPhone), sem instalar nada; quando precisar de algum programa, vem com **instalador automático**.

Caso real: a pasta `Feedbacks\03 - HIPNO-LAB` foi copiada para o beta tester, mas só tinha atalhos `.lnk` apontando para
`E:\PROJETOS\...`; no outro sistema apareceu "tipo de arquivo não suportado". Conserto: `pacote_beta_vozes.py` (gera o pacote)
e `importar_avaliacao_beta.py` (traz a avaliação de volta para o grafo), em `E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\PROGRAMA\ferramentas`.

Em código: `receitas_gerais.REGRAS['entrega_nao_portatil']`, o passo a passo em `receitas_gerais.RECEITA_ENTREGA` e a
conferência automática `receitas_gerais.conferir_entrega(pasta_ou_zip)` (devolve erros e avisos). Receita de desenvolvimento:
`OFICINA_FORJA\RECEITAS_DESENVOLVIMENTO.md`, seção "Entrega para outra pessoa".

**Lista de conferência (tudo tem de ser sim):**

1. Nada de atalho `.lnk`/`.url`: o arquivo de verdade vai dentro do pacote.
2. Nada de caminho absoluto (`E:\`, `C:\Users\`, `file:///E:/`). Tudo relativo à pasta do pacote, ou a mídia **embutida**
   na página (abre até de dentro do .zip e no celular, onde arquivo vizinho não é achado).
3. Formatos universais: áudio **MP3**, vídeo **MP4 H.264**, imagem JPG/PNG, documento PDF/HTML/TXT.
4. `ABRIR_AQUI.html` + `LEIA-ME.txt` na raiz; nomes de arquivo sem acento e sem espaço.
5. Medir o .zip; passou de ~16 MB, fazer também a versão **LEVE**.
6. Precisa de Python ou de outro programa: `INSTALAR.bat` automático (Python portátil + `.venv` na própria pasta) ou
   executável portátil, com versão para Windows e `instalar.sh`/`.command` + instruções para Mac e Linux.
7. **Caminho de volta do feedback:** notas guardadas sozinhas, botão "Enviar avaliação" (um arquivo com texto + dados JSON),
   "Copiar para o WhatsApp" e um importador do lado do doug que grava no grafo GEP com o nome do avaliador.
8. **Teste de verdade:** descompactar em outra pasta de outro disco (com espaço e acento no nome), abrir no Chrome, Edge e
   Firefox, no tamanho de PC e de celular; a mídia toca, o envio gera o arquivo e o importador lê esse arquivo.
9. Sem lixo no C: as cópias de teste são apagadas; no C só fica o pacote.
"""
t = open(REGMD, encoding="utf-8").read()
if "## Entrega para outra pessoa" in t:
    print("REGRAS_GERAIS.md: ja tem")
else:
    backup(REGMD)
    open(REGMD, "a", encoding="utf-8").write(SECAO)
    print("REGRAS_GERAIS.md: secao acrescentada")
