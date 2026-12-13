# -*- coding: utf-8 -*-
r"""
importar_avaliacao_beta.py - CAMINHO DE VOLTA do pacote portatil (27/11/2026, pedido do doug).

O beta tester avalia as vozes no pacote (pacote_beta_vozes.py) e manda de volta:
  a) o arquivo AVALIACAO_HIPNOLAB_rodadaN_<nome>_<data>.txt (texto + bloco de DADOS em JSON), ou
  b) a mensagem colada do WhatsApp (salve como .txt): linhas "#012 Voz (ajuste): boa - comentario".
Este programa le um ou varios desses arquivos e poe as notas no registro do HIPNO-LAB (grafo GEP,
E:\NERAEL_GEP\hipnolab.gep.sqlite), com o NOME DO AVALIADOR:
  - no do avaliador  hipnolab:usuario.avaliador.<nome>  (tipo entidade);
  - para cada audio avaliado: episodio (voz + ajuste + avaliador) com a nota (melhor 1,0 / boa 0,75 /
    mais ou menos 0,4 / ruim 0,0) e o comentario, autor do episodio = "avaliador:<nome>";
  - origem 'uso_programa' (o contrato GEP V1 so tem 'douglas_feedback' para gente; o avaliador NAO e o doug,
    entao nao se mistura com as notas dele. O nome fica no autor, no texto do feedback e no no do avaliador).
Nada se apaga. Rodar de novo com o mesmo arquivo nao duplica (registro em
HIPNOLAB_PESQUISA\avaliacoes_beta\REGISTRO_AVALIACOES.json). O arquivo recebido e copiado para avaliacoes_beta\recebidas.

Uso:
  python importar_avaliacao_beta.py                       (procura AVALIACAO_HIPNOLAB_*.txt na pasta Downloads)
  python importar_avaliacao_beta.py arquivo.txt [...]     (arquivos que vieram pelo WhatsApp/e-mail)
  python importar_avaliacao_beta.py zap.txt --avaliador "Fulano" --rodada 3   (texto colado sem cabecalho)
  --teste  grava numa COPIA do grafo (nao mexe no de verdade)   --ver  so mostra o que leu, nao grava
"""
import argparse, glob, hashlib, json, os, re, shutil, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(AQUI), "app")
PESQ = r"E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\HIPNOLAB_PESQUISA"
PASTAS = {2: "vozes_100_rodada2", 3: "vozes_100_rodada3"}
DESTINO = os.path.join(PESQ, "avaliacoes_beta")
REGISTRO = os.path.join(DESTINO, "REGISTRO_AVALIACOES.json")
NOTAS = {"melhor": 1.0, "boa": 0.75, "mais ou menos": 0.4, "ruim": 0.0}
# aceita "#001 Tammy Grit (expressiva): boa — comentario" (da pagina) e "#12 boa, gostei" (escrito a mao)
LINHA = re.compile(r"^\s*#\s*0*(\d{1,3})\b(?:[^:\n]*:)?\s*(melhor|boa|mais ou menos|ruim|sem nota)\b\s*[—–,.:;-]?\s*(.*)$", re.I)


def ler(caminho, avaliador=None, rodada=None):
    """devolve dict no formato HIPNOLAB_AVALIACAO_V1 (do bloco JSON, ou das linhas de texto)."""
    s = open(caminho, encoding="utf-8-sig", errors="replace").read()
    m = re.search(r"-{3,} DADOS PARA O PROGRAMA[^\n]*\n(.*?)\n-{3,} FIM DOS DADOS", s, re.S)
    if m:
        d = json.loads(m.group(1))
    elif s.lstrip().startswith("{"):
        d = json.loads(s)
    else:                                         # texto do WhatsApp
        d = dict(formato="HIPNOLAB_AVALIACAO_V1", itens=[], origem_texto=True)
        a = re.search(r"Avaliador:\s*(.+)", s)
        r = re.search(r"rodada\s*(\d)", s, re.I)
        g = re.search(r"Coment[aá]rio geral:\s*(.+)", s)
        d["avaliador"] = a.group(1).strip() if a else ""
        d["rodada"] = int(r.group(1)) if r else None
        d["geral"] = g.group(1).strip() if g else ""
        for ln in s.splitlines():
            x = LINHA.match(ln)
            if x:
                marca = x.group(2).lower()
                d["itens"].append(dict(n=int(x.group(1)), marca=marca, nota=NOTAS.get(marca), comentario=(x.group(3) or "").strip()))
    if avaliador:
        d["avaliador"] = avaliador
    if rodada:
        d["rodada"] = int(rodada)
    if not d.get("avaliador"):
        sys.exit(f"{caminho}: sem nome do avaliador. Use --avaliador \"Nome\".")
    if d.get("rodada") not in PASTAS:
        sys.exit(f"{caminho}: rodada desconhecida ({d.get('rodada')}). Use --rodada 2 ou 3.")
    return d


def gravar(d, arquivo_origem, teste=False):
    if teste:
        os.makedirs(os.path.join(DESTINO, "_teste"), exist_ok=True)       # copia no E:, nunca no C:
        copia = os.path.join(DESTINO, "_teste", "hipnolab_TESTE_importar.gep.sqlite")
        os.environ["AUTOHIPNOSE_GEP"] = copia
    sys.path.insert(0, APP)
    import grafo_aprendizado as GA
    from gep import GEP
    if teste and not os.path.exists(os.environ["AUTOHIPNOSE_GEP"]):
        real = r"E:\NERAEL_GEP\hipnolab.gep.sqlite"
        if os.path.exists(real):
            shutil.copy2(real, os.environ["AUTOHIPNOSE_GEP"])
    r = d["rodada"]
    pasta = os.path.join(PESQ, PASTAS[r])
    itens = {it["n"]: it for it in json.load(open(os.path.join(pasta, "itens.json"), encoding="utf-8"))}
    arq_reg = os.path.join(DESTINO, "_teste", "REGISTRO_TESTE.json") if teste else REGISTRO
    reg = json.load(open(arq_reg, encoding="utf-8")) if os.path.exists(arq_reg) else {}
    if not teste and os.path.exists(GA.ARQ):          # backup do grafo de verdade antes de mexer (um por dia)
        bk = os.path.join(DESTINO, "backup_grafo", "hipnolab.gep.sqlite.antes_" + time.strftime("%Y%m%d"))
        if not os.path.exists(bk):
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            shutil.copy2(GA.ARQ, bk)
    quem = d["avaliador"].strip()
    slug_q = GA._nome(quem)
    chave_base = f"r{r}|{slug_q}"
    feitos = reg.setdefault(chave_base, {})
    g = GEP(GA.PROGRAMA, GA.ARQ, versao_programa=GA.VERSAO, autor=("avaliador:" + slug_q)[:60])
    novos, iguais, ignorados = 0, 0, []
    try:
        no_q = GA._no(g, GA._nome("usuario", "avaliador", quem), f"avaliador beta tester {quem}", "usuario",
                      origem="uso_programa", papel="beta_tester", nome_avaliador=quem)
        for x in d.get("itens", []):
            n = int(x["n"])
            it = itens.get(n)
            if not it:
                ignorados.append(n)
                continue
            marca = (x.get("marca") or "sem nota").lower()
            nota = NOTAS.get(marca)
            com = (x.get("comentario") or "").strip()
            if nota is None and not com:
                continue
            assin = hashlib.sha1(f"{marca}|{com}".encode()).hexdigest()[:12]
            if feitos.get(str(n)) == assin:
                iguais += 1
                continue
            voz = g.no(GA._nome("voz_xtts", it["voz"]), "voz XTTS " + it["voz"], tipo="entidade", camada="voz",
                       fatos={"genero": it.get("genero")}, origem="uso_programa")
            aj = g.no(GA._nome("ajuste_voz", it["ajuste"]),
                      f"ajuste {it['ajuste']} (velocidade {it.get('velocidade')}, temperatura {it.get('temperatura')})",
                      tipo="receita", camada="voz", fatos={"velocidade": it.get("velocidade"), "temperatura": it.get("temperatura")},
                      origem="uso_programa")
            wav = os.path.join(pasta, it["arquivo"])
            nos = [voz, aj, no_q]
            if os.path.exists(wav):
                nos.append(g.no_arquivo(wav, f"rodada {r} #{n} {it['voz']} {it['ajuste']}", origem="modelo_externo_alvo"))
            ep = g.episodio(entrada=f"rodada {r} #{n}: {it['voz']} / {it['ajuste']} · avaliado por {quem}",
                            saida_arquivo=wav if os.path.exists(wav) else None, nos=nos, origem="uso_programa")
            texto = f"[avaliador {quem}] {marca}" + (f": {com}" if com else "")
            if nota is not None:
                g.feedback(ep, nota, texto[:600], origem="uso_programa")
            else:
                g.con.execute("UPDATE gep_episodios SET feedback=? WHERE id=?", (texto[:600], ep))
                g.con.commit()
            feitos[str(n)] = assin
            novos += 1
        if d.get("geral"):
            g.con.execute("UPDATE gep_nos SET fatos=json_set(fatos,'$.comentario_geral_r" + str(r) + "',?) WHERE id=?",
                          (d["geral"][:600], no_q))
            g.con.commit()
    finally:
        g.fechar()
    if not teste:
        os.makedirs(os.path.join(DESTINO, "recebidas"), exist_ok=True)
        alvo = os.path.join(DESTINO, "recebidas", os.path.basename(arquivo_origem))
        if os.path.abspath(alvo) != os.path.abspath(arquivo_origem):
            shutil.copy2(arquivo_origem, alvo)
    reg.setdefault("_historico", []).append(dict(quando=time.strftime("%Y-%m-%d %H:%M"), avaliador=quem, rodada=r,
                                                   arquivo=os.path.basename(arquivo_origem), novos=novos))
    json.dump(reg, open(arq_reg, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return dict(avaliador=quem, rodada=r, novos=novos, sem_mudanca=iguais, ignorados=ignorados, grafo=GA.ARQ)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivos", nargs="*")
    ap.add_argument("--avaliador")
    ap.add_argument("--rodada", type=int)
    ap.add_argument("--teste", action="store_true")
    ap.add_argument("--ver", action="store_true")
    a = ap.parse_args()
    arqs = a.arquivos or sorted(glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "AVALIACAO_HIPNOLAB_*.txt")),
                                key=os.path.getmtime)
    if not arqs:
        print("Nenhum arquivo AVALIACAO_HIPNOLAB_*.txt em Downloads. Passe o caminho do arquivo.")
        return
    for arq in arqs:
        d = ler(arq, a.avaliador, a.rodada)
        aval = [x for x in d["itens"] if x.get("nota") is not None]
        print(f"{os.path.basename(arq)}: avaliador {d['avaliador']} · rodada {d['rodada']} · {len(aval)} notas, "
              f"{sum(1 for x in d['itens'] if x.get('comentario'))} comentários")
        if a.ver:
            for x in d["itens"]:
                print(f"   #{x['n']:03d} {x.get('marca')}  {x.get('comentario', '')}")
            continue
        r = gravar(d, arq, a.teste)
        print(f"   -> grafo {r['grafo']}: {r['novos']} novos, {r['sem_mudanca']} já estavam, ignorados {r['ignorados'] or 'nenhum'}")


if __name__ == "__main__":
    main()
