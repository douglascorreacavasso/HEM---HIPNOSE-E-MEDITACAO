# -*- coding: utf-8 -*-
"""
treinar_fonemas_v2.py - treina o aprendiz de fonemas v2 e mede contra o v1 (16/11).
Mesma divisao do v1 (semente 7, 80/20): os 20% de teste nunca sao vistos. Do treino, 20
audios ficam separados so para ajustar o peso das transicoes e a penalidade.
Depois de gravar no grafo, RECARREGA o reconhecedor so do grafo e mede de novo (prova de
que o conhecimento esta nos nos e arestas, nao num arquivo solto).
"""
import os, sys, json, time, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
import numpy as np                    # noqa: E402
import fonemas_grafo as V1            # noqa: E402
import fonemas_grafo_v2 as V2         # noqa: E402
from treinar_fonemas import coletar, P  # noqa: E402


def medir(teste, modelo):
    erros, tempo, dur, por_voz = [], 0.0, 0.0, {}
    for a, v in teste:
        x = V1.ler_audio(a)
        t1 = time.time()
        hip = V2.reconhecer(x, modelo)
        tempo += time.time() - t1
        dur += x.size / V1.SR
        e = V1.taxa_erro(V1.rotulos(a), hip)
        erros.append(e); por_voz.setdefault(v, []).append(e)
    return erros, tempo / max(dur, 1e-6), {v: round(float(np.mean(e)), 3) for v, e in por_voz.items()}


def main():
    voz = coletar()
    arqs = sorted(voz)
    V1.rotular_com_professor(arqs)                       # so os novos (o resto ja esta no cache)
    arqs = [a for a in arqs if V1.rotulos(a)]
    random.Random(7).shuffle(arqs)
    corte = int(len(arqs) * 0.8)
    treino, teste = arqs[:corte], arqs[corte:]
    dev, treino = treino[-20:], treino[:-20]
    print(f"{len(treino)} audios de treino, {len(dev)} para ajuste, {len(teste)} de teste nunca vistos", flush=True)
    import grafo_aprendizado as GA
    g = GA._g()
    try:
        t0 = time.time()
        modelo = V2.treinar(treino, lambda a: voz[a], V1.rotulos, dev=dev, gep=g, log=lambda s: print(s, flush=True))
        print(f"treino v2: {len(modelo['toks'])} fonemas em {time.time() - t0:.0f} s", flush=True)
        erros, vel, pv = medir([(a, voz[a]) for a in teste], modelo)
        do_grafo = V2.carregar_do_grafo(g)
        erros_g, vel_g, _ = medir([(a, voz[a]) for a in teste[:15]], do_grafo)
        erros_m, _, _ = medir([(a, voz[a]) for a in teste[:15]], modelo)
        v1 = json.load(open(os.path.join(P, "fonemas_modelo_v1.json"), encoding="utf-8"))["resultado"]
        r = dict(audios_treino=len(treino), audios_ajuste=len(dev), audios_teste=len(teste),
                 erro_v1=v1["erro_fonemas_medio"], erro_v2=round(float(np.mean(erros)), 3),
                 acerto_v2=round(1 - float(np.mean(erros)), 3), segundos_calculo_por_segundo_audio=round(vel, 4),
                 recarregado_do_grafo_igual=bool(abs(np.mean(erros_g) - np.mean(erros_m)) < 0.01),
                 erro_recarregado_15=round(float(np.mean(erros_g)), 3), erro_por_voz=pv,
                 peso_lm=modelo["peso_lm"], penalidade=modelo["penalidade"])
        print(json.dumps(r, ensure_ascii=False), flush=True)
        ex = teste[0]
        print("exemplo professor:", "".join(t for t, _ in V1.rotulos(ex))[:120])
        print("exemplo grafo v2 :", "".join(t for t, _ in V2.reconhecer(V1.ler_audio(ex), modelo))[:120])
        g.episodio(entrada=f"treino do aprendiz de fonemas v2: {len(treino)} audios; teste em {len(teste)} nunca vistos: "
                           f"erro {r['erro_v2']} (v1 era {r['erro_v1']})",
                   nos=[g._id("ouvido.fonemas_v2")] + [g._id("fonema." + V1._slug_fon(t)) for t in modelo["toks"][:30]],
                   origem="simulacao_propria")
        json.dump(r, open(os.path.join(P, "fonemas_resultado_v2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    finally:
        g.fechar()


if __name__ == "__main__":
    main()
