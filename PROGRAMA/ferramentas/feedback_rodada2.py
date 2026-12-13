# -*- coding: utf-8 -*-
"""
feedback_rodada2.py - leva as marcas e as ANOTACOES do doug na rodada 2 das vozes para o aprendizado (16/11).

Marcas: vieram do resumo da pagina que o doug colou (16/11 22:01 UTC).
Anotacoes: do arquivo que a pagina nova salva em Downloads (HIPNOLAB_vozes2_anotacoes*.json).
Pode rodar de novo quando as anotacoes chegarem: so manda ao grafo o que e novo ou mudou
(registro em FEEDBACK_DOUG_RODADA2.json -> "no_grafo").
Saida: E:\\HIPNOLAB_PESQUISA\\vozes_100_rodada2\\FEEDBACK_DOUG_RODADA2.json (+ episodios e notas no GEP).
"""
import os, sys, json, glob, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))

PASTA = r"E:\HIPNOLAB_PESQUISA\vozes_100_rodada2"
SAIDA = os.path.join(PASTA, "FEEDBACK_DOUG_RODADA2.json")
DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")
MELHOR = [1, 2, 3, 8, 9, 11, 12, 13, 15, 19, 21, 22, 23, 24, 25, 28, 33, 36, 37, 38, 41, 42, 43, 45, 46, 48, 50, 56, 60, 63, 66, 70,
          75, 81, 82, 83, 84, 96, 97, 98, 100]
BOAS = [4, 5, 7, 10, 14, 16, 17, 18, 20, 26, 27, 29, 30, 31, 32, 34, 35, 40, 44, 47, 49, 52, 53, 57, 58, 61, 67, 68, 69, 71, 72, 73,
        76, 77, 78, 79, 80, 99]
RUINS = [6, 39, 51, 54, 55, 59, 62, 64, 65, 74, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95]
NOTA = {"melhor": 1.0, "boa": 0.75, "ruim": 0.0}


def anotacoes():
    """o arquivo mais novo que a pagina salvou (Downloads), se existir."""
    arqs = sorted(glob.glob(os.path.join(DOWNLOADS, "HIPNOLAB_vozes2_anotacoes*.json")), key=os.path.getmtime)
    if not arqs:
        return {}, None
    d = json.load(open(arqs[-1], encoding="utf-8"))
    return {int(x["n"]): x for x in d.get("itens", [])}, arqs[-1]


def main():
    import grafo_aprendizado as GA
    itens = {it["n"]: it for it in json.load(open(os.path.join(PASTA, "itens.json"), encoding="utf-8"))}
    notas, arq_notas = anotacoes()
    antes = json.load(open(SAIDA, encoding="utf-8")) if os.path.exists(SAIDA) else {}
    no_grafo = antes.get("no_grafo", {})
    res = []
    for n, it in sorted(itens.items()):
        cat = "melhor" if n in MELHOR else "boa" if n in BOAS else "ruim" if n in RUINS else None
        x = notas.get(n, {})
        if x.get("marca") and x["marca"] != cat:          # o arquivo da pagina e o mais novo: vale a marca dele
            cat = x["marca"]
        res.append(dict(n=n, voz=it["voz"], genero=it["genero"], ajuste=it["ajuste"], velocidade=it["velocidade"],
                        temperatura=it["temperatura"], arquivo=os.path.join(PASTA, it["arquivo"]), categoria=cat,
                        nota=NOTA.get(cat), anotacao_doug=(x.get("anotacao") or "").strip(),
                        escuta=dict(nao_ouvidas=it.get("palavras_nao_ouvidas") or [], falou_ponto=bool(it.get("falou_ponto")),
                                    fonemas_erro_pct=it.get("fonemas_erro_pct"))))

    def media(campo):
        g = {}
        for r in res:
            g.setdefault(r[campo], [0, []])
            g[r[campo]][0] += 1
            if r["nota"] is not None:
                g[r[campo]][1].append(r["nota"])
        return sorted([dict(nome=k, media=round(sum(v) / len(v), 3) if v else None, avaliados=len(v), de=t) for k, (t, v) in g.items()],
                      key=lambda z: -(z["media"] or 0))
    saida = dict(fonte="marcas do doug na rodada 2 (resumo colado 16/11 22:01 UTC)" +
                 (f" + anotações do arquivo {arq_notas}" if arq_notas else " · anotações AINDA NÃO RECEBIDAS"),
                 escala="melhor 1,0 · boa 0,75 · ruim 0,0 · sem marca = não avaliado",
                 por_voz=media("voz"), por_ajuste=media("ajuste"), por_genero=media("genero"),
                 anotacoes_recebidas=sum(1 for r in res if r["anotacao_doug"]), itens=res, grafo=GA.ARQ)
    g = GA._g()
    novos = 0
    try:
        fb = "douglas_feedback"
        for r in res:
            if r["nota"] is None and not r["anotacao_doug"]:
                continue
            chave = hashlib.sha1(f"{r['categoria']}|{r['anotacao_doug']}".encode()).hexdigest()[:12]
            if no_grafo.get(str(r["n"])) == chave:
                continue
            voz = g.no(GA._nome("voz_xtts", r["voz"]), "voz XTTS " + r["voz"], tipo="entidade", camada="voz",
                       fatos={"genero": r["genero"]}, origem="uso_programa")
            aj = g.no(GA._nome("ajuste_voz", r["ajuste"]), f"ajuste {r['ajuste']} (velocidade {r['velocidade']}, temperatura {r['temperatura']})",
                      tipo="receita", camada="voz", fatos={"velocidade": r["velocidade"], "temperatura": r["temperatura"]}, origem="uso_programa")
            g.no_arquivo(r["arquivo"], f"rodada 2 #{r['n']} {r['voz']} {r['ajuste']}", origem="modelo_externo_alvo")
            ep = g.episodio(entrada=f"rodada 2 #{r['n']}: {r['voz']} / {r['ajuste']}", saida_arquivo=r["arquivo"], nos=[voz, aj], origem=fb)
            if r["nota"] is not None:
                g.feedback(ep, r["nota"], (r["categoria"] + (": " + r["anotacao_doug"] if r["anotacao_doug"] else ""))[:600], origem=fb)
            no_grafo[str(r["n"])] = chave
            novos += 1
        for v in saida["por_voz"]:
            if v["media"] is not None:
                g.variavel("media_doug_r2_" + GA._nome(v["nome"]).replace(".", "_"), v["media"], minimo=0, maximo=1, unidade="nota",
                           de=g._id(GA._nome("voz_xtts", v["nome"])), origem=fb)
    finally:
        g.fechar()
    saida["no_grafo"] = no_grafo
    json.dump(saida, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{novos} itens novos no grafo; anotações recebidas: {saida['anotacoes_recebidas']}")
    print("gênero:", [(x["nome"], x["media"]) for x in saida["por_genero"]])
    print("ajuste:", [(x["nome"], x["media"]) for x in saida["por_ajuste"]])
    for v in saida["por_voz"]:
        print(f"  {v['nome']:<22} {v['media']}  ({v['avaliados']}/{v['de']})")


if __name__ == "__main__":
    main()
