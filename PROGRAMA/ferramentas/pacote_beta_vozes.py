# -*- coding: utf-8 -*-
r"""
pacote_beta_vozes.py - monta o PACOTE PORTATIL das vozes do HIPNO-LAB para um beta tester (27/11/2026, pedido do doug).

Por que existe: o doug mandou a pasta de Feedbacks com atalhos .lnk (so funcionam no Windows dele, apontam para E:\).
Este pacote abre em QUALQUER computador (Windows, Mac, Linux) e no celular (Android, iPhone), sem instalar nada:
  - cada pagina e UM arquivo HTML so, com os audios DENTRO (MP3, que todo navegador toca);
    assim funciona ate se a pessoa abrir direto de dentro do .zip ou pelo celular (onde caminho relativo falha);
  - tambem vai a pasta audios/ com os MP3 soltos (caminho relativo), para ouvir em qualquer player;
  - nada de .lnk, nada de caminho absoluto, nada de servidor, nada de internet;
  - cada pagina guarda as notas sozinha e tem "Enviar avaliacao" (baixa um .txt com texto + dados) e
    "Copiar para o WhatsApp". O doug importa com importar_avaliacao_beta.py.

Uso:  python pacote_beta_vozes.py SAIDA [--kbps 64] [--sem-soltos] [--nome NOME_DA_PASTA]
"""
import argparse, ast, base64, datetime, html, json, os, shutil, subprocess, sys, zipfile

PESQ = r"E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\HIPNOLAB_PESQUISA"
RODADAS = {
    2: dict(pasta="vozes_100_rodada2", titulo="Vozes - rodada 2 (100 áudios)",
            sobre="100 vozes e ajustes diferentes lendo a mesma frase. São femininas e masculinas, com ajustes "
                  "natural, quente, expressiva, calma e outros."),
    3: dict(pasta="vozes_100_rodada3", titulo="Vozes - rodada 3 (24 áudios)",
            sobre="As 8 vozes que foram melhor na rodada 2, cada uma em 3 jeitos: expressiva, expressiva com pausa de gente "
                  "entre as frases (1,3 s) e natural com pausa."),
}
MARCAS = [("melhor", 1.0), ("boa", 0.75), ("mais ou menos", 0.4), ("ruim", 0.0)]


def achar_ffmpeg():
    f = shutil.which("ffmpeg")
    if f:
        return f
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages")
    for raiz, _, arqs in os.walk(base):
        if "ffmpeg.exe" in arqs:
            return os.path.join(raiz, "ffmpeg.exe")
    for c in (r"E:\PROJETOS\_COMUM\ffmpeg\bin\ffmpeg.exe",):
        if os.path.exists(c):
            return c
    sys.exit("ffmpeg não encontrado")


def frase():
    src = open(os.path.join(PESQ, "vozes_100_rodada3", "gerar_rodada3.py"), encoding="utf-8").read()
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FRASE":
            return ast.literal_eval(n.value)
    return ""


def para_mp3(ff, wav, mp3, kbps):
    subprocess.run([ff, "-y", "-v", "error", "-i", wav, "-ac", "1", "-ar", "22050", "-c:a", "libmp3lame",
                    "-b:a", f"{kbps}k", "-map_metadata", "-1", mp3], check=True)


PAGINA = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pacote_beta_vozes_pagina.html"), encoding="utf-8").read()
INDICE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pacote_beta_vozes_indice.html"), encoding="utf-8").read()


def montar(saida, kbps=64, soltos=True, nome="HIPNO-LAB_vozes_para_avaliar"):
    ff = achar_ffmpeg()
    raiz = os.path.join(saida, nome)
    if os.path.exists(raiz):
        shutil.rmtree(raiz)
    os.makedirs(raiz)
    tmp = os.path.join(saida, "_tmp_mp3")
    os.makedirs(tmp, exist_ok=True)
    texto_frase = frase()
    paginas = []
    for r, cfg in RODADAS.items():
        itens = json.load(open(os.path.join(PESQ, cfg["pasta"], "itens.json"), encoding="utf-8"))
        cards = []
        if soltos:
            os.makedirs(os.path.join(raiz, "audios", f"rodada{r}"), exist_ok=True)
        for it in itens:
            wav = os.path.join(PESQ, cfg["pasta"], it["arquivo"])
            mp3_nome = os.path.splitext(it["arquivo"])[0] + ".mp3"
            mp3 = os.path.join(tmp, mp3_nome)
            para_mp3(ff, wav, mp3, kbps)
            b64 = base64.b64encode(open(mp3, "rb").read()).decode()
            if soltos:
                shutil.copy2(mp3, os.path.join(raiz, "audios", f"rodada{r}", mp3_nome))
            os.remove(mp3)
            ajuste = it.get("ajuste", "").replace("_", " ")
            extra = f" · pausa {it['pausa_s']} s" if "pausa_s" in it else ""
            cards.append(dict(n=it["n"], voz=it["voz"], genero=it.get("genero", ""), ajuste=ajuste,
                              arquivo=it["arquivo"], extra=extra, b64=b64))
        dados = [dict(n=c["n"], voz=c["voz"], genero=c["genero"], ajuste=c["ajuste"], arquivo=c["arquivo"]) for c in cards]
        corpo = []
        for c in cards:
            radios = "".join(f'<label><input type="radio" name="m{c["n"]}" value="{m}"> {m}</label>' for m, _ in MARCAS)
            corpo.append(
                f'<div class="card {html.escape(c["genero"])}" data-n="{c["n"]}"><h3>#{c["n"]:03d} · {html.escape(c["voz"])} '
                f'<span>({html.escape(c["genero"])}, {html.escape(c["ajuste"])}{c["extra"]})</span></h3>'
                f'<audio controls preload="metadata" src="data:audio/mpeg;base64,{c["b64"]}"></audio>'
                f'<div class="marcas">{radios}</div>'
                f'<textarea data-c="{c["n"]}" placeholder="comentário (opcional): o que gostou, o que errou"></textarea></div>')
        arq = f"rodada{r}.html"
        s = (PAGINA.replace("__TITULO__", html.escape(cfg["titulo"]))
             .replace("__SOBRE__", html.escape(cfg["sobre"]))
             .replace("__FRASE__", html.escape(texto_frase))
             .replace("__RODADA__", str(r))
             .replace("__TOTAL__", str(len(cards)))
             .replace("__MARCAS__", json.dumps(dict(MARCAS), ensure_ascii=False))
             .replace("__ITENS__", json.dumps(dados, ensure_ascii=False).replace("</", "<\\/"))
             .replace("__GERADO__", datetime.date.today().isoformat())
             .replace("__CARDS__", "\n".join(corpo)))
        open(os.path.join(raiz, arq), "w", encoding="utf-8", newline="\n").write(s)
        paginas.append((arq, cfg["titulo"], len(cards), os.path.getsize(os.path.join(raiz, arq))))
    os.rmdir(tmp)
    lista = "\n".join(f'<li><a href="{a}">{html.escape(t)}</a> <small>({round(sz / 2**20, 1)} MB)</small></li>'
                      for a, t, _, sz in paginas)
    open(os.path.join(raiz, "ABRIR_AQUI.html"), "w", encoding="utf-8", newline="\n").write(
        INDICE.replace("__LISTA__", lista).replace("__GERADO__", datetime.date.today().isoformat())
        .replace("__AUDIOS__", "Os mesmos áudios também estão em MP3 na pasta <code>audios</code>, para ouvir em qualquer tocador. "
                 if soltos else "Os áudios estão dentro das próprias páginas (versão leve). "))
    leia = (LEIA_ME.replace("__PAGINAS__", "\n".join(f"  - {a}  ({t})" for a, t, _, _ in paginas))
            .replace("__AUDIOS__", "\nA pasta audios/ tem os mesmos audios em MP3, para ouvir em qualquer tocador.\n" if soltos
                     else "\nOs audios estao dentro das proprias paginas (versao leve).\n"))
    open(os.path.join(raiz, "LEIA-ME.txt"), "w", encoding="utf-8", newline="\r\n").write(leia)
    # zip: caminhos relativos, nomes sem acento (abre em qualquer sistema)
    z = os.path.join(saida, nome + ".zip")
    if os.path.exists(z):
        os.remove(z)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for pasta, _, arqs in os.walk(raiz):
            for a in sorted(arqs):
                cam = os.path.join(pasta, a)
                zf.write(cam, os.path.relpath(cam, saida).replace("\\", "/"))
    tam = sum(os.path.getsize(os.path.join(p, a)) for p, _, aa in os.walk(raiz) for a in aa)
    print(f"pasta {raiz}  {round(tam / 2**20, 1)} MB")
    print(f"zip   {z}  {round(os.path.getsize(z) / 2**20, 1)} MB")
    for a, t, n, sz in paginas:
        print(f"  {a}: {n} áudios, {round(sz / 2**20, 1)} MB")
    return z


LEIA_ME = """HIPNO-LAB - VOZES PARA AVALIAR
==============================

Nao precisa instalar nada e nao precisa de internet.

NO COMPUTADOR (Windows, Mac ou Linux)
  1. Descompacte o .zip (clique com o botao direito > Extrair tudo / no Mac: dois cliques).
  2. Abra o arquivo ABRIR_AQUI.html (dois cliques). Ele abre no navegador.
     Funciona no Chrome, Edge, Firefox e Safari.
  3. Escolha a rodada, ouca cada audio, marque melhor / boa / mais ou menos / ruim e,
     se quiser, escreva um comentario.
  4. No fim, escreva o seu nome no alto da pagina e clique em "Enviar avaliacao".
     Ele baixa UM arquivo .txt (vai para a pasta Downloads). Mande esse arquivo para o Douglas
     (WhatsApp, e-mail, o que for).
     Ou clique em "Copiar para o WhatsApp" e cole a mensagem na conversa com o Douglas.

NO CELULAR
  Android: abra o .zip no app "Arquivos" (Files by Google), toque em "Extrair",
           depois toque em rodada2.html ou rodada3.html e escolha abrir com o Chrome.
  iPhone:  no app "Arquivos", toque no .zip (ele descompacta sozinho), depois toque
           em rodada2.html ou rodada3.html. Os audios tocam. Se os botoes nao responderem
           nessa tela, use "Copiar para o WhatsApp"; se nem isso funcionar, mande pelo WhatsApp
           o numero de cada audio com a sua nota (ex.: "#12 boa - gostei da calma").

As notas ficam guardadas no proprio navegador enquanto voce avalia; pode fechar e voltar depois.

Paginas:
__PAGINAS__
__AUDIOS__
Se algo nao abrir, avise o Douglas: ele manda outro jeito.
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("saida")
    ap.add_argument("--kbps", type=int, default=64)
    ap.add_argument("--sem-soltos", action="store_true")
    ap.add_argument("--nome", default="HIPNO-LAB_vozes_para_avaliar")
    a = ap.parse_args()
    montar(a.saida, a.kbps, not a.sem_soltos, a.nome)
