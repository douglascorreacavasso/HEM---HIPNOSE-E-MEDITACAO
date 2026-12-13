# -*- coding: utf-8 -*-
"""
sensibilidade.py - TESTE DE SENSIBILIDADE (pedido do doug 10/11).

O laboratorio toca uma sequencia de trechos curtos (15 s). Cada trecho muda UMA
coisa: a faixa da batida (delta/theta/alpha/beta), a portadora (grave/aguda),
o tipo (binaural/isocronico), o ruido, a paisagem, o volume, ou um efeito
visual. A pessoa vai marcando "aqui senti tal coisa" com um grau de 1 a 10.

A analise junta as marcas de cada trecho (descontando ~2 s de reacao) e monta um
PERFIL: o que ajuda a entrar em transe e o que incomoda (importante para quem tem
hipersensibilidade auditiva). Depois o perfil e aplicado numa sessao
personalizada: dose, portadora, tipo, volume, paisagem, tela e efeitos.

Base: as faixas de onda cerebral e o uso de batidas binaurais/isocronicas sao
conhecidos da pesquisa, mas a resposta de cada pessoa varia muito - por isso o
teste e individual e as marcas da pessoa valem mais que a teoria.
"""
import os, json, datetime
import numpy as np

SR = 44100
DUR = 15.0          # segundos por trecho
CRUZA = 1.0         # cruzamento entre trechos
REACAO = 2.0        # atraso tipico entre sentir e clicar

_RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ_PERFIL = os.path.join(_RAIZ, "dados", "perfil_sensibilidade.json")

# revisao 15/11 (doug: "tem que ser mastigado: aperte tal tecla se sentir tal coisa").
# Teclas FIXAS, uma por sensacao, agrupadas por mao (dá para usar de olhos fechados):
#   mao esquerda (A S D F) = o que AJUDA     mao direita (J K L Ç) = o que ATRAPALHA
#   Enter = "nada mudou" (neutro explicito)  1..5 = nota do trecho  Backspace = desfaz
# O GRAU vem do tempo segurando a tecla: toque = leve (3), 1 s = medio (~6), 2 s ou mais = forte (10).
# Cada sensacao tem uma DIMENSAO (corpo, mente, som, visual) e um PESO (+ ajuda, - atrapalha):
# viram variaveis padronizadas para o aprendizado.
SENSACOES = {
    "relaxei": dict(icone="😌", nome="relaxei", tecla="A", dimensao="corpo", peso=+1.0, cor="#34d399"),
    "sono": dict(icone="😴", nome="peso / sono", tecla="S", dimensao="corpo", peso=+0.8, cor="#818cf8"),
    "transe": dict(icone="🌀", nome="afundei / transe", tecla="D", dimensao="mente", peso=+1.3, cor="#c084fc"),
    "arrepio": dict(icone="✨", nome="arrepio / formigamento", tecla="F", dimensao="corpo", peso=+0.9, cor="#facc15"),
    "incomodo": dict(icone="😣", nome="incômodo", tecla="J", dimensao="mente", peso=-1.0, cor="#fb923c"),
    "som_forte": dict(icone="🔊", nome="som forte / agudo demais", tecla="K", dimensao="som", peso=-1.4, cor="#f87171"),
    "visual_forte": dict(icone="👁", nome="visual forte demais", tecla="L", dimensao="visual", peso=-1.2, cor="#f472b6"),
    "tontura": dict(icone="😵", nome="tontura / enjoo", tecla="Ç", dimensao="corpo", peso=-1.5, cor="#ef4444"),
    "neutro": dict(icone="⚪", nome="nada mudou", tecla="Enter", dimensao="geral", peso=0.0, cor="#a7a3d6"),
    # antigo (testes de antes de 15/11): sem tecla, so para ler perfis velhos
    "foco": dict(icone="🎯", nome="foco", tecla="", dimensao="mente", peso=+0.6, cor="#22d3ee"),
}
NOTA_PESO = 1.5      # nota 1..5 do trecho: (nota-3)/2 * 1.5  -> -1,5 .. +1,5
ARQ_TESTES = os.path.join(_RAIZ, "dados", "testes_sensibilidade")
ARQ_FEEDBACK = os.path.join(_RAIZ, "dados", "feedback_sessoes.jsonl")


def grau_por_segurar(segundos):
    """toque = 3, 1 s = 6-7, 2 s ou mais = 10"""
    return int(max(1, min(10, round(3 + float(segundos or 0) * 3.5))))


_NEUTRO_VIS = {"camada": "plasma", "camada2": "off", "brilho": 0.55, "velocidade": 0.5, "vinheta": 0.8,
               "respiracao_guia": False, "texto_estilo": "off", "pulso_luz": 0.0}
_NEUTRO_SOM = {"tipo": "off", "paisagem": {}}


def protocolo(incluir_pulso=False):
    """Lista dos trechos. Cada um: id, rotulo, grupo, fator, valor, som, visual."""
    P = []
    def t(i, rot, grupo, fator, valor, som=None, vis=None, nivel=-26.0):
        P.append(dict(id=i, rotulo=rot, grupo=grupo, fator=fator, valor=valor,
                      som=dict(_NEUTRO_SOM, **(som or {})), visual=dict(_NEUTRO_VIS, **(vis or {})), nivel=nivel))
    bin_ = lambda b, port=200.0: {"tipo": "binaural", "etapas": [[1, b, b]], "portadora": port, "vol": 0.35}
    t("base", "Referência: silêncio e tela calma", "referencia", "referencia", "silencio")
    t("delta", "Batida Delta 2 Hz (sono profundo)", "som", "faixa", "delta", bin_(2.0, 150))
    t("theta", "Batida Theta 6 Hz (transe)", "som", "faixa", "theta", bin_(6.0))
    t("alpha", "Batida Alpha 10 Hz (relaxado)", "som", "faixa", "alpha", bin_(10.0))
    t("beta", "Batida Beta 18 Hz (alerta)", "som", "faixa", "beta", bin_(18.0, 250))
    t("port_grave", "Portadora grave 100 Hz", "som", "portadora", 100, bin_(6.0, 100))
    t("port_aguda", "Portadora aguda 450 Hz", "som", "portadora", 450, bin_(6.0, 450))
    t("iso", "Isocrônico 6 Hz (pulsos)", "som", "tipo", "isocronico", {"tipo": "isocronico", "etapas": [[1, 6, 6]], "portadora": 200.0, "vol": 0.35})
    t("mono", "Monaural 6 Hz", "som", "tipo", "monaural", {"tipo": "monaural", "etapas": [[1, 6, 6]], "portadora": 200.0, "vol": 0.35})
    t("rosa", "Ruído rosa", "som", "ruido", "rosa", {"paisagem": {"rosa": 0.5}})
    t("marrom", "Ruído marrom (mais grave)", "som", "ruido", "marrom", {"paisagem": {"marrom": 0.5}})
    t("chuva", "Chuva", "som", "paisagem", "chuva", {"paisagem": {"chuva": 0.5}})
    t("tigelas", "Tigelas e drone", "som", "paisagem", "tigelas", {"paisagem": {"tigelas": 0.5, "drone": 0.4}})
    t("alto", "Mesma batida Theta, mais alta", "som", "volume", "alto", bin_(6.0), nivel=-19.0)
    t("v_espiral", "Espiral girando", "visual", "visual", "espiral", vis={"camada": "espiral", "brilho": 1.0, "velocidade": 1.0, "efeito_rotacao": 0.5})
    t("v_tunel", "Túnel com zoom que respira", "visual", "visual", "tunel", vis={"camada": "tunel", "brilho": 1.0, "velocidade": 1.0, "efeito_zoom": 0.7, "efeito_ritmo": "livre"})
    t("v_onda", "Ondulação e redemoinho", "visual", "visual", "ondulacao", vis={"camada": "mandala", "brilho": 1.0, "velocidade": 1.0, "efeito_ondulacao": 0.7, "efeito_redemoinho": 0.6})
    t("v_cruz", "Giros cruzados e pulso de cor", "visual", "visual", "cruzamento", vis={"camada": "caleidoscopio", "brilho": 1.0, "velocidade": 1.0, "efeito_cruzamento": 0.8, "efeito_rotacao": 0.5, "efeito_cor": 0.6, "efeito_ritmo": "livre"})
    if incluir_pulso:
        t("v_pulso", "Pulso de luz suave (6 Hz)", "visual", "visual", "pulso", som={"tipo": "binaural", "etapas": [[1, 6, 6]], "portadora": 200.0, "vol": 0.25},
          vis={"camada": "ondas", "brilho": 1.0, "velocidade": 1.0, "pulso_luz": 0.15})
    return P


def gerar_audio(P):
    """Audio do teste inteiro (n,2) e a linha do tempo de cada trecho."""
    import audio_freq as AF, estudio_audio as EA
    n_seg = int(DUR * SR)
    x = int(CRUZA * SR)
    total = n_seg * len(P)
    mix = np.zeros((total + x, 2), np.float32)
    rampa = np.linspace(0, 1, x, dtype=np.float32)[:, None]
    segs = []
    for k, tr in enumerate(P):
        i = k * n_seg
        if tr["som"].get("tipo") == "off" and not tr["som"].get("paisagem"):
            a = np.zeros((n_seg + x, 2), np.float32)
        else:
            a = AF.construir_trilha(dict(tr["som"]), (n_seg + x) / SR)
            EA.nivel_e_limite(a, tr["nivel"], True)
        a[:x] *= rampa
        a[-x:] *= rampa[::-1]
        mix[i:i + n_seg + x] += a[:n_seg + x]
        segs.append(dict(i=k, id=tr["id"], ini=k * DUR, dur=DUR, grupo=tr["grupo"]))
    return mix[:total], segs


def sessao_do_trecho(tr):
    """Sessao minima para o compositor desenhar o visual do trecho."""
    import sessao as S
    s = S.sessao_nova("teste")
    s["visual"].update(tr["visual"])
    s["frequencia"] = dict(s["frequencia"], **tr["som"])
    s["mandala"]["respiracao"] = "off"
    return s


def analisar(P, marcas, notas=None):
    """marcas: [{t, tipo, grau}] ; notas: {indice_do_trecho: 1..5} -> perfil.
    Cada trecho vira um REGISTRO padronizado (fator, valor, positivo, negativo,
    nota, saldo) e cada fator/valor vira uma VARIAVEL com evidencias."""
    por = {tr["id"]: dict(id=tr["id"], rotulo=tr["rotulo"], grupo=tr["grupo"], fator=tr["fator"],
                          valor=tr["valor"], positivo=0.0, negativo=0.0, marcas=[], nota=None,
                          dimensoes={}) for tr in P}
    ordem = [tr["id"] for tr in P]
    for m in marcas or []:
        try:
            t = float(m.get("t", 0)) - REACAO
            tipo = str(m.get("tipo", ""))
            grau = max(1, min(10, int(m.get("grau", 5))))
        except (TypeError, ValueError):
            continue
        if tipo not in SENSACOES:
            continue
        k = int(max(0, min(len(P) - 1, t // DUR)))
        reg = por[ordem[k]]
        sens = SENSACOES[tipo]
        peso = sens["peso"] * grau / 10.0
        if peso > 0:
            reg["positivo"] += peso
        else:
            reg["negativo"] += -peso
        dim = sens["dimensao"]
        reg["dimensoes"][dim] = round(reg["dimensoes"].get(dim, 0.0) + peso, 2)
        reg["marcas"].append(dict(tipo=tipo, grau=grau, t=round(float(m.get("t", 0)), 1)))
    for k, n in (notas or {}).items():
        try:
            k, n = int(k), int(n)
        except (TypeError, ValueError):
            continue
        if 0 <= k < len(P) and 1 <= n <= 5:
            reg = por[ordem[k]]
            reg["nota"] = n
            v = (n - 3) / 2.0 * NOTA_PESO
            if v > 0:
                reg["positivo"] += v
            else:
                reg["negativo"] += -v
    base = por["base"]
    ref = base["positivo"] - base["negativo"]
    for r in por.values():
        r["saldo"] = round(r["positivo"] - r["negativo"] - (ref if r["id"] != "base" else 0) * 0.5, 2)
        r["positivo"] = round(r["positivo"], 2)
        r["negativo"] = round(r["negativo"], 2)
        r["respondido"] = bool(r["marcas"] or r["nota"] is not None)

    variaveis = {}
    for r in por.values():
        if r["fator"] == "referencia" or not r["respondido"]:
            continue
        chave = str(r["fator"]) + ":" + str(r["valor"])
        variaveis[chave] = dict(fator=r["fator"], valor=r["valor"], rotulo=r["rotulo"],
                                score=r["saldo"], evidencias=len(r["marcas"]) + (1 if r["nota"] else 0))

    def melhor(fator, padrao):
        cand = [r for r in por.values() if r["fator"] == fator and r["respondido"]]
        if not cand:
            return padrao, False
        r = max(cand, key=lambda r: r["saldo"])
        if r["saldo"] <= 0:          # so respostas negativas: fica o padrao (e entra em evitar)
            return padrao, False
        return r["valor"], True

    faixa, f1 = melhor("faixa", "theta")
    portadora, f2 = melhor("portadora", 200)
    tipo, f3 = melhor("tipo", "binaural")
    ruido, f4 = melhor("ruido", "nenhum")
    paisagem, f5 = melhor("paisagem", "nenhuma")
    visual, f6 = melhor("visual", "mandala")
    # o binaural "normal" (theta 6 Hz a 200 Hz) entra na comparacao de tipo
    if por["theta"]["saldo"] >= por["iso"]["saldo"] and por["theta"]["saldo"] >= por["mono"]["saldo"]:
        tipo = "binaural"
    evitar = [r["rotulo"] for r in por.values() if r["negativo"] >= 0.5 and r["saldo"] < 0]
    som_forte = sum(1 for r in por.values() if any(m["tipo"] == "som_forte" for m in r["marcas"]))
    visual_forte = sum(1 for r in por.values() if any(m["tipo"] in ("visual_forte", "tontura") for m in r["marcas"]))
    hiper = som_forte >= 2 or por["alto"]["saldo"] < -0.3
    portadoras_ruins = [r["valor"] for r in por.values() if r["fator"] == "portadora" and r["saldo"] < -0.3]
    respondidos = sum(1 for r in por.values() if r["respondido"])
    perfil = dict(
        data=datetime.datetime.now().isoformat(timespec="seconds"),
        total_marcas=sum(len(r["marcas"]) for r in por.values()),
        total_notas=sum(1 for r in por.values() if r["nota"] is not None),
        respondidos=respondidos, total_trechos=len(P),
        trechos=[por[i] for i in ordem],
        variaveis=variaveis,
        preferencias=dict(faixa=faixa, portadora=portadora, tipo=tipo, ruido=ruido, paisagem=paisagem, visual=visual),
        confiavel=dict(faixa=f1, portadora=f2, tipo=f3, ruido=f4, paisagem=f5, visual=f6),
        sensibilidade=dict(auditiva_alta=hiper, marcas_som_forte=som_forte, visual_forte=visual_forte,
                           portadoras_evitar=portadoras_ruins,
                           pulso_luz_ok=("v_pulso" in por and por["v_pulso"]["saldo"] > 0.2)),
        evitar=evitar,
    )
    return perfil


def registrar_teste(P, marcas, notas, perfil):
    """Guarda o teste BRUTO (para treinar/reanalisar depois) em dados/testes_sensibilidade."""
    os.makedirs(ARQ_TESTES, exist_ok=True)
    nome = datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
    d = dict(data=perfil["data"], versao=2, duracao_trecho=DUR, reacao=REACAO,
             protocolo=[dict(i=k, id=tr["id"], fator=tr["fator"], valor=tr["valor"], grupo=tr["grupo"]) for k, tr in enumerate(P)],
             marcas=marcas or [], notas={str(k): v for k, v in (notas or {}).items()},
             variaveis=perfil.get("variaveis", {}))
    with open(os.path.join(ARQ_TESTES, nome), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    return nome


def acumular(perfil, anterior, peso_novo=1.0):
    """VARIAVEIS APRENDIDAS: media ponderada entre testes (os antigos pesam 80%)."""
    acc = dict((anterior or {}).get("aprendido") or {})
    for k, v in (perfil.get("variaveis") or {}).items():
        a = acc.get(k) or dict(fator=v["fator"], valor=v["valor"], rotulo=v["rotulo"], score=0.0, evidencias=0.0, testes=0)
        n_ant = float(a["evidencias"]) * 0.8
        n_novo = max(1.0, float(v["evidencias"])) * peso_novo
        a["score"] = round((a["score"] * n_ant + v["score"] * n_novo) / (n_ant + n_novo), 3)
        a["evidencias"] = round(n_ant + n_novo, 2)
        a["testes"] = int(a.get("testes", 0)) + 1
        if "(sessão)" in str(a.get("rotulo", "(sessão)")):
            a["rotulo"] = v.get("rotulo", a.get("rotulo"))
        acc[k] = a
    perfil["aprendido"] = acc
    # preferencias passam a vir do que foi APRENDIDO (varios testes), quando ha evidencia
    for fator in ("faixa", "portadora", "tipo", "ruido", "paisagem", "visual"):
        cand = [a for a in acc.values() if a["fator"] == fator and a["evidencias"] >= 1]
        if cand:
            m = max(cand, key=lambda a: a["score"])
            if m["score"] > 0:
                perfil["preferencias"][fator] = m["valor"]
                perfil["confiavel"][fator] = True
    return perfil


def contexto_sessao(sessao, t):
    """Fator/valor ativos na sessao no instante t (para o feedback ao vivo)."""
    import doses as D
    fq = sessao.get("frequencia") or {}
    try:
        import exportar_video as EV
        _, dur = EV._linha_do_tempo(sessao)
    except Exception:
        dur = 900.0
    dur = max(10.0, float(dur))
    et = fq.get("etapas") or (D.DOSES.get(fq.get("dose") or "", {}) or {}).get("etapas") or [[1, 6, 6]]
    tot = sum(max(0.0, float(e[0])) for e in et) or 1.0
    f, acc, hz = min(1.0, t / dur), 0.0, float(et[-1][2])
    for e in et:
        fr = max(0.0, float(e[0])) / tot
        if f <= acc + fr:
            u = (f - acc) / fr if fr > 0 else 1.0
            hz = float(e[1]) + (float(e[2]) - float(e[1])) * u
            break
        acc += fr
    faixa = "delta" if hz < 4 else "theta" if hz < 8 else "alpha" if hz < 13 else "beta"
    port = float(fq.get("portadora", 200) or 200)
    ctx = dict(t=round(t, 1), fracao=round(f, 3), hz=round(hz, 2))
    vars_ = {"faixa": faixa, "portadora": 100 if port < 150 else 200 if port < 300 else 450,
             "tipo": fq.get("tipo", "binaural")}
    pais = {k: float(v) for k, v in (fq.get("paisagem") or {}).items() if float(v or 0) > 0}
    if pais:
        dom = max(pais, key=pais.get)
        if dom in ("rosa", "marrom"):
            vars_["ruido"] = dom
        elif dom in ("chuva", "tigelas"):
            vars_["paisagem"] = dom
    cam = (sessao.get("visual") or {}).get("camada")
    if cam in ("espiral", "tunel", "mandala"):
        vars_["visual"] = cam
    ctx["variaveis"] = vars_
    return ctx


def registrar_feedback_sessao(sessao, t, tipo, grau):
    """Tecla apertada DURANTE uma sessao (modo transe): grava com o contexto do
    instante e soma nas variaveis aprendidas com meio peso."""
    if tipo not in SENSACOES:
        raise ValueError("sensação desconhecida")
    grau = max(1, min(10, int(grau)))
    ctx = contexto_sessao(sessao, float(t))
    reg = dict(quando=datetime.datetime.now().isoformat(timespec="seconds"), sessao=sessao.get("nome", ""),
               tipo=tipo, grau=grau, **ctx)
    os.makedirs(os.path.dirname(ARQ_FEEDBACK), exist_ok=True)
    with open(ARQ_FEEDBACK, "a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + chr(10))
    pf = ler_perfil()
    peso = SENSACOES[tipo]["peso"] * grau / 10.0
    if pf and peso:
        variaveis = {str(k) + ":" + str(v): dict(fator=k, valor=v, rotulo=str(k) + " " + str(v) + " (sessão)", score=peso, evidencias=1)
                     for k, v in ctx["variaveis"].items()}
        pf2 = acumular(dict(pf, variaveis=variaveis), pf, peso_novo=0.5)
        pf2.pop("variaveis", None)
        pf2["feedback_ao_vivo"] = int(pf.get("feedback_ao_vivo", 0)) + 1
        tmp = ARQ_PERFIL + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fo:
            json.dump(pf2, fo, ensure_ascii=False, indent=1)
        os.replace(tmp, ARQ_PERFIL)
    return reg


def resumo_texto(perfil):
    p, s = perfil["preferencias"], perfil["sensibilidade"]
    c = perfil.get("confiavel", {})
    nomes = {"delta": "Delta (sono profundo)", "theta": "Theta (transe)", "alpha": "Alpha (relaxado)", "beta": "Beta (alerta)"}
    sem = " (sem marcas nesses trechos: mantive o padrão)"
    linhas = [f"Faixa da batida: {nomes.get(p['faixa'], p['faixa'])}" + ("" if c.get("faixa") else sem),
              f"Portadora: {p['portadora']} Hz" + ("" if c.get("portadora") else sem),
              f"Tipo de batida: {p['tipo']}" + ("" if c.get("tipo") else sem),
              f"Ruído: {p['ruido']} · paisagem: {p['paisagem']}" + ("" if (c.get("ruido") or c.get("paisagem")) else sem),
              f"Tela: {p['visual']}" + ("" if c.get("visual") else sem)]
    tot, resp = perfil.get("total_trechos", 0), perfil.get("respondidos", 0)
    if tot:
        linhas.append(f"Você respondeu {resp} de {tot} trechos ({perfil.get('total_marcas', 0)} teclas, {perfil.get('total_notas', 0)} notas).")
    if perfil.get("total_marcas", 0) + perfil.get("total_notas", 0) < 6:
        linhas.append("Poucas respostas: refaça o teste apertando mais vezes (ou dando nota a cada trecho) para o perfil ficar confiável.")
    n_apr = len(perfil.get("aprendido") or {})
    if n_apr:
        nt = max([a.get("testes", 1) for a in perfil["aprendido"].values()] or [1])
        linhas.append(f"Aprendido até agora: {n_apr} variáveis, juntando {nt} teste(s)" +
                      (f" e {perfil['feedback_ao_vivo']} teclas durante sessões" if perfil.get("feedback_ao_vivo") else "") + ".")
    if s["auditiva_alta"]:
        linhas.append("Sensibilidade auditiva alta: o volume da batida fica mais baixo e sem portadora aguda.")
    if s["visual_forte"]:
        linhas.append("Visual forte demais em alguns trechos: os efeitos ficam mais suaves.")
    if perfil["evitar"]:
        linhas.append("Evitar: " + "; ".join(perfil["evitar"]))
    return linhas


def salvar_perfil(perfil):
    os.makedirs(os.path.dirname(ARQ_PERFIL), exist_ok=True)
    hist = []
    try:
        hist = json.load(open(ARQ_PERFIL, encoding="utf-8")).get("historico", [])
    except Exception:
        pass
    hist = (hist + [dict(data=perfil["data"], preferencias=perfil["preferencias"])])[-20:]
    d = dict(perfil, historico=hist)
    tmp = ARQ_PERFIL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ_PERFIL)


def ler_perfil():
    try:
        return json.load(open(ARQ_PERFIL, encoding="utf-8"))
    except Exception:
        return None


DOSE_POR_FAIXA = {"delta": "Sono Delta", "theta": "Transe Theta", "alpha": "Relaxamento Profundo", "beta": "Foco Laser"}
CAMADA_POR_VISUAL = {"espiral": ("espiral", {"efeito_rotacao": 0.4}), "tunel": ("tunel", {"efeito_zoom": 0.5}),
                     "ondulacao": ("mandala", {"efeito_ondulacao": 0.5, "efeito_redemoinho": 0.4}),
                     "cruzamento": ("caleidoscopio", {"efeito_cruzamento": 0.6, "efeito_rotacao": 0.4, "efeito_cor": 0.4}),
                     "pulso": ("ondas", {}), "mandala": ("mandala", {})}


def aplicar_perfil(s, perfil, manter_dose=False):
    """Ajusta a sessao ao perfil. Retorna lista do que mudou (para mostrar)."""
    mud = []
    p, sens = perfil["preferencias"], perfil["sensibilidade"]
    fq = s.setdefault("frequencia", {})
    if not manter_dose and p.get("faixa") in DOSE_POR_FAIXA:
        fq["dose"] = DOSE_POR_FAIXA[p["faixa"]]; fq.pop("etapas", None)
        mud.append(f"dose {fq['dose']}")
    if p.get("tipo") in ("binaural", "isocronico", "monaural"):
        fq["tipo"] = p["tipo"]; mud.append(f"tipo {p['tipo']}")
    try:
        port = float(p.get("portadora", 200))
    except (TypeError, ValueError):
        port = 200.0
    if sens.get("auditiva_alta") and port > 300:
        port = 200.0
    fq["portadora"] = port; mud.append(f"portadora {int(port)} Hz")
    pais = {}
    if p.get("ruido") in ("rosa", "marrom"):
        pais[p["ruido"]] = 0.25
    if p.get("paisagem") == "chuva":
        pais["chuva"] = 0.35
    elif p.get("paisagem") == "tigelas":
        pais.update(tigelas=0.3, drone=0.2)
    if pais:
        fq["paisagem"] = pais; mud.append("paisagem " + "+".join(pais))
    if sens.get("auditiva_alta"):
        fq["vol"] = min(float(fq.get("vol", 0.35)), 0.2)
        mx = s.setdefault("mixer", {})
        mx["batida"] = min(float(mx.get("batida", 1.0)), 0.6)
        mx["nivel_final"] = min(float(mx.get("nivel_final", -18)), -22)
        mx["limitador"] = True
        mud.append("volume da batida e nível final mais baixos (sensibilidade auditiva)")
    vis = s.setdefault("visual", {})
    cam, efx = CAMADA_POR_VISUAL.get(p.get("visual"), ("mandala", {}))
    vis["camada"] = cam; vis.update(efx); mud.append(f"tela {cam}")
    if sens.get("visual_forte"):
        for k in list(vis):
            if k.startswith("efeito_") and isinstance(vis[k], (int, float)):
                vis[k] = round(vis[k] * 0.5, 2)
        mud.append("efeitos visuais pela metade")
    vis["pulso_luz"] = 0.08 if sens.get("pulso_luz_ok") else 0.0
    s["sensibilidade_aplicada"] = perfil.get("data")
    return mud
