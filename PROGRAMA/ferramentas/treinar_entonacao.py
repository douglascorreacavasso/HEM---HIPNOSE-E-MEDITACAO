# -*- coding: utf-8 -*-
"""
treinar_entonacao.py - aprende os PADROES DE ENTONACAO de todas as vozes e grava no grafo (16/11).
Fontes: vozes_100 (com a nota do doug), rodada 2, audicao de vozes e a voz do doug (se gravada).
Teste: o reconhecedor so do grafo (recarregado dos nos) precisa achar o mesmo padrao das frases.
Um audio por vez (leitura paginada).
"""
import os, sys, json, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
import numpy as np                     # noqa: E402
import fonemas_grafo as V1             # noqa: E402
import entonacao_grafo as EG           # noqa: E402
from treinar_fonemas import coletar, P  # noqa: E402

# frases de "Ensinar a minha voz" com o tipo de entonacao conhecido (servidor.FRASES_MINHA_VOZ)
TIPO_FRASE_DOUG = {6: "pergunta", 7: "exclamacao"}


def main():
    voz = coletar()
    fb = json.load(open(os.path.join(P, "vozes_100", "FEEDBACK_DOUG_15NOV.json"), encoding="utf-8"))
    nota = {os.path.normcase(it["arquivo"]): (it.get("nota_ajustada"), it.get("marcas") or []) for it in fb["itens"]
            if it.get("nota_ajustada") is not None}
    r2 = os.path.join(P, "vozes_100_rodada2", "FEEDBACK_DOUG_RODADA2.json")       # 16/11: notas da rodada 2
    if os.path.exists(r2):
        for it in json.load(open(r2, encoding="utf-8"))["itens"]:
            if it.get("nota") is not None:
                nota[os.path.normcase(it["arquivo"])] = (it["nota"], ["rodada2_" + it["categoria"]])
    todas = []                                          # (arquivo, voz, frase)
    for a in sorted(voz):
        fr, _ = EG.curvas(V1.ler_audio(a))
        for f in fr:
            todas.append((a, voz[a], f))
    print(len(todas), "frases de", len(voz), "audios", flush=True)
    X = np.array([EG.vetor(f) for _, _, f in todas])
    cent, rot = EG.agrupar(X, k=8)
    padroes = []
    for j in range(len(cent)):
        sel = [todas[i][2] for i in np.where(rot == j)[0]]
        if not sel:
            continue
        c = np.mean([s["curva"] for s in sel], 0)
        padroes.append(dict(n=j, centro=cent[j].round(3).tolist(), curva=c.round(2).tolist(), frases=len(sel),
                            inclinacao_fim=round(float(np.mean([s["inclinacao_fim"] for s in sel])), 2),
                            faixa=round(float(np.mean([s["faixa"] for s in sel])), 2), descricao=EG.descrever(c)))
    por_voz, efeito, signif = {}, {}, {}
    for (a, v, f), j in zip(todas, rot):
        por_voz.setdefault(v, {}).setdefault(int(j), 0)
        por_voz[v][int(j)] += 1
        k = os.path.normcase(a)
        if k in nota:
            e = efeito.setdefault(int(j), [[], {}])
            e[0].append(nota[k][0])
            for m in nota[k][1]:
                e[1][m] = e[1].get(m, 0) + 1
        b = os.path.basename(a)
        if v == "doug" and b.startswith("frase_"):
            n = int(b.split("_")[1])
            s = TIPO_FRASE_DOUG.get(n, "afirmacao")
            signif.setdefault(s, {}).setdefault(int(j), 0)
            signif[s][int(j)] += 1
    efeito = {j: (float(np.mean(ns)), len(ns), dict(sorted(m.items(), key=lambda z: -z[1])[:6])) for j, (ns, m) in efeito.items()}
    import grafo_aprendizado as GA
    g = GA._g()
    try:
        EG.gravar_no_grafo(g, padroes, por_voz, efeito, signif)
        dg = EG.carregar_do_grafo(g)
        acerto = np.mean([EG.reconhecer(f, dg)[0]["n"] == int(j) for (_, _, f), j in zip(todas, rot)])
        g.episodio(entrada=f"aprendiz de entonacao: {len(todas)} frases, {len(padroes)} padroes; reconhecimento so do grafo {acerto:.3f}",
                   nos=[g._id(f"entonacao.padrao_{p['n']}") for p in padroes], origem="simulacao_propria")
    finally:
        g.fechar()
    r = dict(frases=len(todas), audios=len(voz), padroes=[dict(n=p["n"], frases=p["frases"], descricao=p["descricao"],
             nota_doug=round(efeito[p["n"]][0], 3) if p["n"] in efeito else None,
             avaliadas=efeito[p["n"]][1] if p["n"] in efeito else 0,
             marcas=efeito[p["n"]][2] if p["n"] in efeito else {}) for p in padroes],
             reconhecimento_so_do_grafo=round(float(acerto), 3), voz_do_doug=bool(signif))
    print(json.dumps(r, ensure_ascii=False, indent=1), flush=True)
    json.dump(r, open(os.path.join(P, "entonacao_resultado_v1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
