# -*- coding: utf-8 -*-
"""
aprendizado.py - O programa aprende com as SUAS notas.

Depois de cada sessao voce da nota (1-5) e diz quao fundo foi o transe (1-10).
Para cada escolha (dose, camada visual, voz, velocidade, paisagem, tema) o
programa calcula uma media "encolhida" (bayesiana: poucas notas pesam menos) e
recomenda a combinacao que mais funcionou PARA VOCE, deixando 1 em cada 5
sugestoes para explorar algo ainda pouco testado.

Dados em: <programa>/dados/aprendizado.json
"""
import os, json, datetime, random, threading

_RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(_RAIZ, "dados", "aprendizado.json")
_trava = threading.Lock()

CARACTERISTICAS = ["dose", "camada", "voz", "velocidade", "paisagem", "tema", "estilo"]


def _ler():
    try:
        with open(ARQ, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"avaliacoes": []}


def _gravar(d):
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    tmp = ARQ + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ)


def caracteristicas_da_sessao(s):
    fq = s.get("frequencia", {}) or {}
    vis = s.get("visual", {}) or {}
    voz = s.get("voz", {}) or {}
    pais = fq.get("paisagem") or {}
    pais_txt = "+".join(sorted(k for k, v in pais.items() if float(v) > 0)) or "nenhuma"
    vel = int(voz.get("velocidade", 110))
    faixa_vel = "lenta (<100)" if vel < 100 else ("média (100-120)" if vel <= 120 else "rápida (>120)")
    return {
        "dose": fq.get("dose") or fq.get("faixa") or fq.get("tipo", "?"),
        "camada": vis.get("camada", "mandala"),
        "voz": voz.get("modelo", "masculina_hipnose") if voz.get("ativa", True) else "sem voz",
        "velocidade": faixa_vel,
        "paisagem": pais_txt,
        "tema": s.get("tema", "livre"),
        "estilo": (s.get("mandala") or {}).get("estilo", "?"),
    }


def avaliar(sessao, nota, profundidade, comentario=""):
    nota = max(1, min(5, int(nota)))
    profundidade = max(1, min(10, int(profundidade)))
    reg = dict(data=datetime.datetime.now().isoformat(timespec="seconds"),
               sessao=sessao.get("nome", "?"), nota=nota, profundidade=profundidade,
               comentario=str(comentario)[:300], **caracteristicas_da_sessao(sessao))
    with _trava:
        d = _ler()
        d["avaliacoes"].append(reg)
        _gravar(d)
    return reg


def _pontuacao(r):
    # nota (1-5) e profundidade (1-10) viram 0..1 e pesam igual
    return 0.5 * (r["nota"] - 1) / 4.0 + 0.5 * (r["profundidade"] - 1) / 9.0


def estatisticas():
    d = _ler()
    av = d["avaliacoes"]
    if not av:
        return {"total": 0, "media": None, "por": {}, "ultimas": []}
    glob = sum(_pontuacao(r) for r in av) / len(av)
    k = 3.0  # forca do "encolhimento" para a media geral
    por = {}
    for c in CARACTERISTICAS:
        grupos = {}
        for r in av:
            grupos.setdefault(str(r.get(c, "?")), []).append(_pontuacao(r))
        lst = []
        for val, ps in grupos.items():
            m = (sum(ps) + k * glob) / (len(ps) + k)
            lst.append(dict(valor=val, n=len(ps), pontos=round(m * 100, 1),
                            media_bruta=round(sum(ps) / len(ps) * 100, 1)))
        lst.sort(key=lambda x: -x["pontos"])
        por[c] = lst
    return {"total": len(av), "media": round(glob * 100, 1), "por": por, "ultimas": av[-10:][::-1]}


def sugestao(opcoes, semente=None):
    """opcoes: {caracteristica: [valores possiveis]}. Devolve escolha por item."""
    rng = random.Random(semente)
    est = estatisticas()
    sug, motivo = {}, {}
    explorar = rng.random() < 0.2
    for c, valores in opcoes.items():
        ranking = {x["valor"]: x for x in est["por"].get(c, [])}
        testados = [v for v in valores if str(v) in ranking]
        if testados and not explorar:
            melhor = max(testados, key=lambda v: ranking[str(v)]["pontos"])
            sug[c] = melhor
            motivo[c] = f"sua melhor nota ({ranking[str(melhor)]['pontos']} pts em {ranking[str(melhor)]['n']} sessões)"
        else:
            pouco = sorted(valores, key=lambda v: ranking.get(str(v), {"n": 0})["n"])
            sug[c] = rng.choice(pouco[:max(1, len(pouco) // 3)])
            motivo[c] = "explorando algo pouco testado"
    return {"sugestao": sug, "motivo": motivo, "explorando": explorar, "total": est["total"]}
