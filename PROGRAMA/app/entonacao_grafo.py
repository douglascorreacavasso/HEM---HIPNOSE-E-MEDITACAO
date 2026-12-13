# -*- coding: utf-8 -*-
"""
entonacao_grafo.py - APRENDIZ DE ENTONACAO no grafo (16/11).

Pedido do doug: o grafo precisa desenvolver ENTONACAO e SOTAQUE pelo som, sem texto.
Como funciona (numpy puro, sem modelo):
  1. O audio e cortado em frases pelas pausas (silencio de 0,25 s ou mais).
  2. De cada frase sai a CURVA DE TOM: o tom (F0) de cada quadro em semitons em relacao ao
     tom normal daquela voz, alisada e reamostrada em 16 pontos; mais a curva de volume, a
     duracao e a inclinacao do fim (sobe = jeito de pergunta; cai = jeito de afirmacao/calma).
  3. As curvas de todas as vozes sao agrupadas em PADROES DE ENTONACAO (k-medias). Cada padrao
     vira um no do grafo ('entonacao.padrao_N') com a curva-prototipo e uma descricao feita a
     partir da forma (comeca alto, termina caindo...). As vozes ligam aos padroes que usam
     ('usa', com a frequencia), e o FEEDBACK DO DOUG nos 100 audios liga cada padrao ao efeito
     ('causa' -> efeito.bom / efeito.ruim) pela nota media dos audios que usam aquele padrao.
  4. ENTENDER PELO SOM: uma frase nova (por exemplo a voz do doug) e reconhecida pelo padrao
     mais parecido, sem passar para texto. As frases do doug com pergunta/exclamacao conhecidas
     ligam o padrao ao significado ('exemplo_de' -> entonacao.pergunta / exclamacao / afirmacao).
Leitura paginada: um audio por vez.
"""
import json
import numpy as np
import fonemas_grafo as V1

PONTOS = 16


def frases(x):
    """cortes do audio em frases pelas pausas: lista de (ini, fim) em quadros, mais en e f0."""
    mf, en, f0 = V1.quadros(x)
    if en.size < 30:
        return [], en, f0
    thr = np.percentile(en, 95) - 30
    fala = en > thr
    segs, ini, sil = [], None, 0
    for i, v in enumerate(fala):
        if v:
            if ini is None:
                ini = i
            sil = 0
        elif ini is not None:
            sil += 1
            if sil >= 25:
                segs.append((ini, i - sil + 1)); ini, sil = None, 0
    if ini is not None:
        segs.append((ini, len(fala) - sil))
    return [(a, b) for a, b in segs if b - a >= 40], en, f0


def _mediana_movel(v, k=5):
    p = np.pad(v, (k // 2, k // 2), mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)


def curvas(x, f0_ref=None):
    """curvas de tom de cada frase do audio (semitons em relacao a voz)."""
    segs, en, f0 = frases(x)
    voz = f0[f0 > 0]
    if voz.size < 30:
        return [], 0.0
    ref = f0_ref or float(np.median(voz))
    out = []
    for a, b in segs:
        s = f0[a:b]; e = en[a:b]
        idx = np.where(s > 0)[0]
        if idx.size < 15:
            continue
        st = 12 * np.log2(s[idx] / ref)
        st = np.where(np.abs(st - np.median(st)) > 7, np.median(st), st)   # tira saltos de oitava
        st = _mediana_movel(st, 5)
        pos = (idx - idx[0]) / max(1, idx[-1] - idx[0])
        c = np.interp(np.linspace(0, 1, PONTOS), pos, st)
        vol = np.interp(np.linspace(0, 1, 8), np.linspace(0, 1, e.size), e - e.max())
        fim = float(np.polyfit(np.arange(4), c[-4:], 1)[0])
        out.append(dict(curva=c.round(2).tolist(), volume=vol.round(1).tolist(), dur=round((b - a) * 0.01, 2),
                        inclinacao_fim=round(fim, 2), faixa=round(float(c.max() - c.min()), 2), nivel=round(float(c.mean()), 2),
                        ini=round(a * 0.01, 2)))
    return out, ref


def descrever(c):
    c = np.asarray(c)
    ini, meio, fim = c[:5].mean(), c[5:11].mean(), c[11:].mean()
    incl = np.polyfit(np.arange(4), c[-4:], 1)[0]
    partes = []
    partes.append("começa alto" if ini > meio + 1 else "começa baixo" if ini < meio - 1 else "começa no meio")
    if meio > max(ini, fim) + 1:
        partes.append("sobe no meio")
    elif meio < min(ini, fim) - 1:
        partes.append("afunda no meio")
    partes.append("termina subindo (jeito de pergunta)" if incl > 0.6 else
                  "termina caindo (jeito de fim/calma)" if incl < -0.6 else "termina reto")
    faixa = c.max() - c.min()
    partes.append("melodia ampla" if faixa > 6 else "melodia contida" if faixa < 3 else "melodia média")
    return ", ".join(partes)


def agrupar(C, k=8, semente=7, it=30):
    rng = np.random.default_rng(semente)
    C = np.asarray(C, np.float64)
    k = min(k, len(C))
    cent = [C[rng.integers(len(C))]]
    for _ in range(1, k):                                       # k-medias++
        d = np.min([((C - c) ** 2).sum(1) for c in cent], axis=0)
        cent.append(C[rng.choice(len(C), p=d / d.sum())])
    cent = np.array(cent)
    for _ in range(it):
        a = ((C[:, None] - cent[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (a == j).any():
                cent[j] = C[a == j].mean(0)
    return cent, a


def vetor(fr):
    """o que conta para comparar duas frases: a forma da curva (centrada) e o fim."""
    c = np.asarray(fr["curva"])
    return np.concatenate([c - c.mean(), [fr["inclinacao_fim"] * 3, fr["faixa"] * 0.5]])


def reconhecer(fr, padroes):
    v = vetor(fr)
    d = [float(((v - np.asarray(p["centro"])) ** 2).sum()) for p in padroes]
    j = int(np.argmin(d))
    return padroes[j], d[j]


def gravar_no_grafo(g, padroes, por_voz, efeito, significado, origem="simulacao_propria"):
    ids = []
    for p in padroes:
        nid = g.no(f"entonacao.padrao_{p['n']}", f"entonação {p['n']}: {p['descricao']}", tipo="conceito", camada="entonacao", origem=origem)
        g.con.execute("UPDATE gep_nos SET fatos=? WHERE id=?", (json.dumps(dict(
            n=p["n"], curva=p["curva"], centro=p["centro"], inclinacao_fim=p["inclinacao_fim"], faixa=p["faixa"], frases=p["frases"],
            descricao=p["descricao"]), ensure_ascii=False), nid))
        ids.append(nid)
    for v, cont in por_voz.items():
        fid = g.no("falante." + V1._slug_fon(v), f"voz {v}", tipo="entidade", camada="falante", origem=origem)
        tot = sum(cont.values())
        for j, n in cont.items():
            eid = g.aresta(fid, ids[j], "usa", round(n / tot, 3), origem=origem)
            g.con.execute("UPDATE gep_arestas SET peso=?, fatos=? WHERE id=?", (round(n / tot, 3), json.dumps(dict(frases=n)), eid))
    bom = g.no("efeito.bom", "efeito bom", tipo="conceito", camada="efeito", origem="douglas_feedback")
    ruim = g.no("efeito.ruim", "efeito ruim", tipo="conceito", camada="efeito", origem="douglas_feedback")
    for j, (media, n, marcas) in efeito.items():
        alvo, peso = (bom, media) if media >= 0.5 else (ruim, 1 - media)
        eid = g.aresta(ids[j], alvo, "causa", round(peso, 3), origem="douglas_feedback")
        g.con.execute("UPDATE gep_arestas SET peso=?, fatos=? WHERE id=?", (round(peso, 3), json.dumps(dict(
            nota_media_doug=round(media, 3), frases_avaliadas=n, marcas_do_doug=marcas), ensure_ascii=False), eid))
    for sig, cont in significado.items():
        sid = g.no(f"entonacao.{sig}", f"entonação de {sig}", tipo="conceito", camada="entonacao", origem="uso_programa")
        tot = sum(cont.values())
        for j, n in cont.items():
            eid = g.aresta(ids[j], sid, "exemplo_de", round(n / tot, 3), origem="uso_programa")
            g.con.execute("UPDATE gep_arestas SET peso=? WHERE id=?", (round(n / tot, 3), eid))
    g.con.commit()
    return ids


def carregar_do_grafo(g):
    out = []
    for nid, fat in g.con.execute("SELECT id, fatos FROM gep_nos WHERE camada='entonacao'"):
        f = json.loads(fat or "{}")
        if "centro" in f and "n" in f:
            out.append(f)
    return sorted(out, key=lambda p: p["n"])
