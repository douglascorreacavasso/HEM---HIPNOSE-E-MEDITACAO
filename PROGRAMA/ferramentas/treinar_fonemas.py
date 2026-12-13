# -*- coding: utf-8 -*-
"""
treinar_fonemas.py - treina o APRENDIZ DE FONEMAS do grafo e mede o acerto (16/11).
1) professor marca os fonemas de todos os audios de treino (cache; so os novos);
2) treina com 80% dos audios e grava prototipos/transicoes/sotaques no GEP;
3) testa o reconhecedor SO DO GRAFO nos 20% que ele nunca viu: taxa de erro de fonemas
   contra o professor e velocidade (segundos de calculo por segundo de audio).
Le um audio por vez (leitura paginada: pouca RAM).
"""
import os, sys, json, time, glob, random

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
import numpy as np                 # noqa: E402
import fonemas_grafo as FG         # noqa: E402

P = r"E:\HIPNOLAB_PESQUISA"


def coletar():
    voz = {}
    for f in glob.glob(os.path.join(P, "vozes_100", "xtts_*.wav")):
        voz[f] = None
    try:
        for it in json.load(open(os.path.join(P, "vozes_100", "xtts_itens.json"), encoding="utf-8")):
            voz[os.path.join(P, "vozes_100", it["arquivo"])] = it["voz"]
    except Exception:
        pass
    try:
        for it in json.load(open(os.path.join(P, "vozes_100_rodada2", "itens.json"), encoding="utf-8")):
            f = os.path.join(P, "vozes_100_rodada2", it["arquivo"])
            if os.path.exists(f):
                voz[f] = it["voz"]
    except Exception:
        pass
    # a voz do doug, gravada no programa (Voz de Inducao -> Ensinar a minha voz)
    for f in glob.glob(os.path.join(os.path.dirname(AQUI), "dados", "minha_voz", "*.wav")):
        voz[f] = "doug"
    for f in glob.glob(os.path.join(P, "audicao_vozes", "*.wav")):
        voz[f] = os.path.basename(f).rsplit("_", 1)[0].replace("_", " ")
    return {f: (v or "desconhecida") for f, v in voz.items() if os.path.exists(f)}


def main():
    voz = coletar()
    arqs = sorted(voz)
    print(len(arqs), "audios de", len(set(voz.values())), "vozes", flush=True)
    t0 = time.time()
    FG.rotular_com_professor(arqs)
    print(f"professor pronto em {time.time() - t0:.0f} s", flush=True)
    arqs = [a for a in arqs if FG.rotulos(a)]
    random.Random(7).shuffle(arqs)
    corte = int(len(arqs) * 0.8)
    treino, teste = arqs[:corte], arqs[corte:]
    import grafo_aprendizado as GA
    g = GA._g()
    try:
        t0 = time.time()
        modelo = FG.treinar(treino, lambda a: voz[a], gep=g)
        print(f"treino: {len(modelo['prototipos'])} fonemas, {len(modelo['transicoes'])} transicoes, {len(modelo['vozes'])} vozes "
              f"em {time.time() - t0:.0f} s", flush=True)
        erros, tempo, dur = [], 0.0, 0.0
        for a in teste:
            x = FG.ler_audio(a)
            t1 = time.time()
            hip = FG.reconhecer(x, modelo)
            tempo += time.time() - t1
            dur += x.size / FG.SR
            erros.append(FG.taxa_erro(FG.rotulos(a), hip))
        r = dict(audios_treino=len(treino), audios_teste=len(teste), erro_fonemas_medio=round(float(np.mean(erros)), 3),
                 acerto_aprox=round(1 - float(np.mean(erros)), 3), segundos_calculo_por_segundo_audio=round(tempo / max(dur, 1e-6), 4),
                 fonemas=len(modelo["prototipos"]), vozes=len(modelo["vozes"]))
        print(json.dumps(r, ensure_ascii=False), flush=True)
        ex = teste[0]
        print("exemplo professor:", "".join(t for t, _ in FG.rotulos(ex))[:120])
        print("exemplo grafo    :", "".join(t for t, _ in FG.reconhecer(FG.ler_audio(ex), modelo))[:120])
        g.episodio(entrada=f"treino do aprendiz de fonemas: {len(treino)} audios; teste em {len(teste)} nunca vistos: "
                           f"erro {r['erro_fonemas_medio']}", nos=[g._id("fonema." + FG._slug_fon(t)) for t in list(modelo["prototipos"])[:30]],
                   origem="simulacao_propria")
        json.dump(dict(resultado=r, modelo=modelo), open(os.path.join(P, "fonemas_modelo_v1.json"), "w", encoding="utf-8"), ensure_ascii=False)
    finally:
        g.fechar()


if __name__ == "__main__":
    main()
