# -*- coding: utf-8 -*-
"""
grafo_aprendizado.py - GRAFO DE EXPERIENCIA do HIPNO-LAB no contrato unico GEP V1 (15/11).

Regra do doug: todo programa tem por baixo um aprendizado em grafo (nos, arestas com
peso, frequencia de uso, variaveis, experiencia com feedback) no formato do cerebro
do Nerael, alimentado pelo uso; depois esse pedaco e encaixado no cerebro.
Contrato e biblioteca: FORJA/CONTRATO_GRAFO_PROGRAMAS (CONTRATO_GEP_V1.md, gep.py,
validar_gep.py). Arquivo: E:/NERAEL_GEP/hipnolab.gep.sqlite. O programa nunca escreve
no cerebro (.ngb). Nada se apaga: feedback ruim enfraquece e conta falha.

O que vira grafo (ids hipnolab:<nome>):
  var.<fator>.<valor>  variavel da sessao (faixa.theta, portadora.200, voz.xtts_ana,
                       ritmo.100, tela.tunel, paisagem.chuva.sim, tema.solucoes...)
  sens.<tipo>          sensacao (relaxei, transe, som_forte...) -- tipo 'estado'
  efeito.bom / efeito.ruim   o efeito geral que o pulso procura / evita
  nota.<1..5>          resultado de uma sessao avaliada
  sessao.<nome>        sessao usada/exportada -- tipo 'entidade'
  palavra.<voz>.<p>    palavra conferida pelo Whisper
Arestas (tipos do contrato; a relacao original fica em fatos.relacao):
  provoca -> 'causa'   resulta_em -> 'gera'   usa -> 'usa'   combina_com -> 'coativacao'
  prefere -> 'usa' (de usuario)   pronuncia -> 'gera'
Peso >= 0 (forca da ligacao); bom e ruim sao arestas separadas (efeito.bom / efeito.ruim),
com usos, sucessos, falhas e energia. Cada aprendizado tambem vira um EPISODIO com nota.
Pulso: acende efeito.bom e as sensacoes boas, apaga as ruins e corre as arestas ao
contrario ate as variaveis; a resposta vem com o rastro (arestas, pesos, evidencias).
"""
import os, sys, json, math, time, hashlib, sqlite3, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
_GEP_DIR = r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS"
_LOCAL_GEP = os.path.join(AQUI, "_gep_contrato")      # copia da biblioteca para rodar em outro PC
for _p in ((_LOCAL_GEP,) if os.environ.get("HEM_QA_ISOLADO")=="1" else (_GEP_DIR, _LOCAL_GEP)):
    if os.path.exists(os.path.join(_p, "gep.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
        break
from gep import GEP, _slug  # noqa: E402

PROGRAMA = "hipnolab"
VERSAO = "HIPNO-LAB 15/11"
if os.environ.get("AUTOHIPNOSE_GEP"):
    ARQ = os.environ["AUTOHIPNOSE_GEP"]
elif os.environ.get("AUTOHIPNOSE_RAIZ"):   # testes: nunca no grafo de verdade
    ARQ = os.path.join(os.environ["AUTOHIPNOSE_RAIZ"], "dados", "hipnolab.gep.sqlite")
elif os.path.isdir("E:\\"):
    ARQ = r"E:\NERAEL_GEP\hipnolab.gep.sqlite"
else:
    ARQ = os.path.join(os.path.dirname(AQUI), "dados", "hipnolab.gep.sqlite")
_trava = threading.Lock()

TIPO_NO = {"variavel": "variavel", "sensacao": "estado", "resultado": "estado", "sessao": "entidade",
           "padrao": "padrao", "palavra": "palavra", "usuario": "entidade"}
TIPO_ARESTA = {"provoca": "causa", "resulta_em": "gera", "usa": "usa", "combina_com": "coativacao",
               "prefere": "usa", "pronuncia": "gera"}
CAMADA_Z = {"variavel": 0.0, "sensacao": 1.0, "resultado": 1.4, "sessao": -1.0, "padrao": -0.6, "palavra": -1.6, "usuario": 2.0}
SENS_PESO = {"relaxei": 1.0, "sono": 0.8, "transe": 1.3, "arrepio": 0.9, "foco": 0.6,
             "incomodo": -1.0, "som_forte": -1.4, "visual_forte": -1.2, "tontura": -1.5, "neutro": 0.0}


def _g():
    return GEP(PROGRAMA, ARQ, versao_programa=VERSAO, autor="hipnolab")


def _pos(nome, kind):
    h = hashlib.sha1(nome.encode()).digest()
    a = h[0] / 255 * 2 * math.pi
    r = 0.35 + h[1] / 255 * 0.65
    partes = nome.split(".")
    if partes[0] == "var" and len(partes) > 1:   # variaveis do mesmo fator ficam juntas
        hf = hashlib.sha1(partes[1].encode()).digest()
        a = hf[0] / 255 * 2 * math.pi + (h[0] / 255 - 0.5) * 0.6
    return [round(r * math.cos(a), 4), round(r * math.sin(a), 4), round(CAMADA_Z.get(kind, 0.0) + (h[2] / 255 - 0.5) * 0.2, 4)]


def _nome(*partes):
    return ".".join(_slug(p) for p in partes)


def _no(g, nome, texto, kind, origem="uso_programa", **fatos):
    fatos = dict(fatos, pos=_pos(nome, kind), tipo_hipnolab=kind)
    return g.no(nome, str(texto)[:300], tipo=TIPO_NO.get(kind, "conceito"), camada=kind, fatos=fatos, origem=origem)


def _reforcar(g, de, para, relacao, ok=True, intensidade=1.0, origem="uso_programa", evidencia=None):
    """Aresta do contrato + frequencia de uso; ok=True sucesso, False falha. Peso sempre >= 0."""
    tipo = TIPO_ARESTA[relacao]
    eid = g.aresta(de, para, tipo, 0.1, fatos={"relacao": relacao}, origem=origem)
    k = max(0.02, min(1.0, float(intensidade)))
    agora = time.strftime("%Y-%m-%d %H:%M:%S")
    if ok:
        g.con.execute("UPDATE gep_arestas SET usos=usos+1, sucessos=sucessos+1, energia=energia+?, peso=MIN(1.0, peso+?*(1.0-peso)), "
                      "ultimo_uso=? WHERE id=?", (k, 0.3 * k, agora, eid))
    else:
        g.con.execute("UPDATE gep_arestas SET usos=usos+1, falhas=falhas+1, peso=MAX(0.0, peso-?*peso), ultimo_uso=? WHERE id=?",
                      (0.3 * k, agora, eid))
    if evidencia:
        f = json.loads(g.con.execute("SELECT fatos FROM gep_arestas WHERE id=?", (eid,)).fetchone()[0] or "{}")
        f["ultimas"] = (f.get("ultimas", []) + [evidencia])[-8:]
        g.con.execute("UPDATE gep_arestas SET fatos=? WHERE id=?", (json.dumps(f, ensure_ascii=False)[:2000], eid))
    return eid


def _efeito(g, origem):
    return (_no(g, "efeito.bom", "efeito bom (ajudou o transe)", "sensacao", origem),
            _no(g, "efeito.ruim", "efeito ruim (atrapalhou)", "sensacao", origem))


# ------------------------------------------------------------ vocabulario unico
def normalizar(fator, valor):
    fator, valor = str(fator), str(valor)
    if fator == "ruido":
        return ("paisagem." + valor, "sim") if valor not in ("nenhum", "") else None
    if fator == "paisagem":
        return ("paisagem." + valor, "sim") if valor not in ("nenhuma", "") else None
    if fator == "visual":
        if valor in ("ondulacao", "cruzamento", "pulso"):
            return ("efeito." + valor, "sim")
        return ("tela", valor)
    return (fator, valor)


def _faixa_da_dose(nome):
    try:
        import doses as D
        et = (D.DOSES.get(nome) or {}).get("etapas")
        hz = min(min(float(e[1]), float(e[2])) for e in et)
        return "delta" if hz < 4 else "theta" if hz < 8 else "alpha" if hz < 13 else "beta"
    except Exception:
        return None


def variaveis_da_sessao(s):
    fq = s.get("frequencia") or {}
    vis = s.get("visual") or {}
    voz = s.get("voz") or {}
    mand = s.get("mandala") or {}
    v = {}
    if fq.get("dose"):
        v["dose"] = fq["dose"]
        fx = _faixa_da_dose(fq["dose"])
        if fx:
            v["faixa"] = fx
    v["tipo"] = fq.get("tipo", "binaural")
    try:
        port = float(fq.get("portadora", 200) or 200)
        v["portadora"] = 100 if port < 150 else 200 if port < 300 else 450
    except (TypeError, ValueError):
        pass
    for k, val in (fq.get("paisagem") or {}).items():
        try:
            if float(val) > 0.05:
                v["paisagem." + k] = "sim"
        except (TypeError, ValueError):
            pass
    if vis.get("camada"):
        v["tela"] = vis["camada"]
    for k in ("efeito_rotacao", "efeito_zoom", "efeito_ondulacao", "efeito_redemoinho", "efeito_cruzamento", "efeito_cor"):
        try:
            if float(vis.get(k, 0) or 0) >= 0.3:
                v["efeito." + k.replace("efeito_", "")] = "sim"
        except (TypeError, ValueError):
            pass
    if voz.get("ativa", True) and voz.get("modelo"):
        v["voz"] = voz["modelo"]
        try:
            v["ritmo"] = int(round(float(voz.get("velocidade", 100)) / 10.0) * 10)
        except (TypeError, ValueError):
            pass
    if s.get("tema"):
        v["tema"] = s["tema"]
    if isinstance(mand.get("estilo_cfg"), dict):
        v["padrao"] = mand.get("estilo_nome") or "gerado"
    elif mand.get("estilo"):
        v["estilo"] = mand["estilo"]
    return v


def _nos_variaveis(g, vars_, origem):
    return [_no(g, _nome("var", f, val), f"{f} = {val}", "variavel", origem, fator=f, valor=str(val)) for f, val in vars_.items()]


def _variaveis_continuas(g, s, origem):
    """parametros numericos da sessao entram como VARIAVEIS do contrato (com historico)."""
    voz, fq, mx = s.get("voz") or {}, s.get("frequencia") or {}, s.get("mixer") or {}
    out = []
    for nome, val, mn, mxv, un in (("voz_velocidade", voz.get("velocidade"), 70, 160, "ppm"), ("voz_eco", voz.get("eco"), 0, 0.8, ""),
                                   ("batida_volume", fq.get("vol"), 0, 1, ""), ("ducking", mx.get("ducking"), 0, 1, ""),
                                   ("nivel_final", mx.get("nivel_final"), -40, 0, "dB")):
        try:
            if val is not None:
                out.append(g.variavel(nome, float(val), minimo=mn, maximo=mxv, unidade=un, origem=origem))
        except (TypeError, ValueError):
            pass
    return out


# ------------------------------------------------------------ o uso alimenta o grafo
def aprender_sensacao(vars_, tipo, grau, peso_sensacao, origem_txt, peso_fonte=1.0):
    """Tecla/sensacao num contexto (teclas durante o transe)."""
    with _trava:
        g = _g()
        try:
            orig = "douglas_feedback"
            ids = _nos_variaveis(g, vars_, orig)
            s = _no(g, _nome("sens", tipo), tipo, "sensacao", orig)
            bom, ruim = _efeito(g, orig)
            inten = abs(peso_sensacao) * max(1, min(10, int(grau))) / 10.0 * peso_fonte
            for i in ids:
                _reforcar(g, i, s, "provoca", True, max(0.05, inten), orig, dict(origem=origem_txt, grau=grau))
                if peso_sensacao > 0:
                    _reforcar(g, i, bom, "provoca", True, inten, orig)
                elif peso_sensacao < 0:
                    _reforcar(g, i, ruim, "provoca", True, inten, orig)
            ep = g.episodio(entrada=f"tecla {tipo} grau {grau} ({origem_txt})", nos=list(dict.fromkeys(ids + [s])), origem=orig)
            if peso_sensacao:
                g.feedback(ep, 0.5 + (0.5 if peso_sensacao > 0 else -0.5) * min(1.0, grau / 10.0), f"{tipo} {grau}/10", origem=orig)
        finally:
            g.fechar()


def aprender_teste_sensibilidade(perfil):
    with _trava:
        g = _g()
        try:
            orig = "douglas_feedback"
            bom, ruim = _efeito(g, orig)
            n = 0
            usados = []
            for tr in perfil.get("trechos") or []:
                if tr.get("fator") in (None, "referencia") or not (tr.get("marcas") or tr.get("nota")):
                    continue
                nv = normalizar(tr["fator"], tr["valor"])
                if not nv:
                    continue
                f, val = nv
                vid = _no(g, _nome("var", f, val), tr.get("rotulo") or f"{f} = {val}", "variavel", orig, fator=f, valor=str(val))
                saldo = float(tr.get("saldo", 0))
                if abs(saldo) > 0.05:
                    _reforcar(g, vid, bom if saldo > 0 else ruim, "provoca", True, min(1.0, abs(saldo) / 2.0), orig,
                              dict(origem="teste_sensibilidade", saldo=saldo, nota=tr.get("nota")))
                for m in tr.get("marcas") or []:
                    _reforcar(g, vid, _no(g, _nome("sens", m["tipo"]), m["tipo"], "sensacao", orig), "provoca", True,
                              m.get("grau", 5) / 10.0, orig)
                usados.append(vid)
                n += 1
            if usados:
                g.episodio(entrada=f"teste de sensibilidade {perfil.get('data', '')}: {n} trechos respondidos", nos=list(dict.fromkeys(usados)), origem=orig)
            return n
        finally:
            g.fechar()


def aprender_nota(sessao, nota, profundidade=5):
    vars_ = variaveis_da_sessao(sessao)
    nota = max(1, min(5, int(nota)))
    prof = max(1, min(10, int(profundidade)))
    valor = 0.6 * (nota - 1) / 4.0 + 0.4 * (prof - 1) / 9.0          # 0..1
    with _trava:
        g = _g()
        try:
            orig = "douglas_feedback"
            ids = _nos_variaveis(g, vars_, orig)
            cont = _variaveis_continuas(g, sessao, orig)
            bom, ruim = _efeito(g, orig)
            alvo = _no(g, _nome("nota", nota), f"nota {nota}", "resultado", orig)
            sid = _no(g, _nome("sessao", sessao.get("nome", "sessao")), sessao.get("nome", "sessao"), "sessao", orig)
            for i in ids:
                _reforcar(g, i, alvo, "resulta_em", True, 0.5, orig)
                _reforcar(g, i, bom if valor >= 0.5 else ruim, "provoca", True, abs(valor - 0.5) * 2, orig,
                          dict(origem="nota", nota=nota, profundidade=prof))
                _reforcar(g, sid, i, "usa", True, 0.5, orig)
            ep = g.episodio(entrada=f"sessao '{sessao.get('nome', '')}' avaliada: nota {nota}, profundidade {prof}",
                            nos=list(dict.fromkeys(ids + cont)), origem=orig)
            g.feedback(ep, round(valor, 3), f"nota {nota}/5, profundidade {prof}/10", origem=orig)
        finally:
            g.fechar()


def aprender_uso(sessao, acao, arquivo=None):
    vars_ = variaveis_da_sessao(sessao)
    with _trava:
        g = _g()
        try:
            orig = "uso_programa"
            ids = _nos_variaveis(g, vars_, orig)
            cont = _variaveis_continuas(g, sessao, orig)
            sid = _no(g, _nome("sessao", sessao.get("nome", "sessao")), sessao.get("nome", "sessao"), "sessao", orig)
            u = _no(g, "usuario.doug", "quem usa o programa", "usuario", orig)
            nos = ids + cont
            if arquivo and os.path.exists(arquivo):
                nos.append(g.no_arquivo(arquivo, f"{acao}: {os.path.basename(arquivo)}", origem=orig))
            for i in ids:
                _reforcar(g, sid, i, "usa", True, 0.5, orig)
                _reforcar(g, u, i, "prefere", True, 0.08, orig, dict(acao=acao))
            g.episodio(entrada=f"{acao}: {sessao.get('nome', '')}", saida_arquivo=arquivo if arquivo and os.path.exists(arquivo) else None,
                       nos=list(dict.fromkeys(nos)), origem=orig)
        finally:
            g.fechar()


def aprender_preferencia(fator, valor, acao, forca=0.3):
    with _trava:
        g = _g()
        try:
            orig = "douglas_feedback"
            u = _no(g, "usuario.doug", "quem usa o programa", "usuario", orig)
            v = _no(g, _nome("var", fator, valor), f"{fator} = {valor}", "variavel", orig, fator=str(fator), valor=str(valor))
            _reforcar(g, u, v, "prefere", True, forca, orig, dict(acao=acao))
            g.episodio(entrada=f"{acao}: {fator} = {valor}", nos=[u, v], origem=orig)
        finally:
            g.fechar()


def aprender_pronuncia(voz, palavras, origem="uso_programa"):
    with _trava:
        g = _g()
        try:
            ok = _no(g, "pron.ok", "pronunciou certo", "resultado", origem)
            err = _no(g, "pron.errada", "pronunciou errado", "resultado", origem)
            ids = []
            for p in palavras or []:
                w = str(p.get("palavra", "")).lower().strip(".,;:!?…")
                if len(w) < 2:
                    continue
                pid = _no(g, _nome("palavra", voz, w), w, "palavra", origem, voz=str(voz),
                          fonemas_esperados=p.get("fonemas_esperados", ""), fonemas_ouvidos=p.get("fonemas_ouvidos", ""))
                _reforcar(g, pid, ok if p.get("ok") else err, "pronuncia", True, 0.5, origem)
                ids.append(pid)
            if ids:
                g.episodio(entrada=f"conferencia de pronuncia ({voz}): {len(ids)} palavras", nos=list(dict.fromkeys(ids)), origem=origem)
        finally:
            g.fechar()


# ------------------------------------------------------------ consulta
def _ler():
    con = sqlite3.connect(f"file:{ARQ}?mode=ro", uri=True) if os.path.exists(ARQ) else None
    return con


def pulso(fatores=None, limite=5):
    con = _ler()
    if con is None:
        return {}
    P = PROGRAMA + ":"
    alvos = {P + "efeito.bom": 1.0, P + "efeito.ruim": -1.0}
    for t, w in SENS_PESO.items():
        if w:
            alvos[P + "sens." + t] = 0.5 * w
    for n in range(1, 6):
        alvos[P + f"nota.{n}"] = (n - 3) * 0.25
    score, rastro = {}, {}
    for alvo, energia in alvos.items():
        for de, para, tipo, peso, usos, suc, fal, fatos in con.execute(
                "SELECT de,para,tipo,peso,usos,sucessos,falhas,fatos FROM gep_arestas WHERE para=? AND estado='ativa'", (alvo,)):
            if not de.startswith(P + "var."):
                continue
            conf = 1 - 1 / (1 + usos)
            contrib = energia * peso * conf
            score[de] = score.get(de, 0.0) + contrib
            rastro.setdefault(de, []).append(dict(aresta=f"{de} -{tipo}-> {para}", peso=round(peso, 3), usos=usos,
                                                  acertos=suc, falhas=fal, energia=round(contrib, 3)))
    for de, para, peso, usos in con.execute("SELECT de,para,peso,usos FROM gep_arestas WHERE de=? AND tipo='usa'", (P + "usuario.doug",)):
        score[para] = score.get(para, 0.0) + 0.15 * peso
        rastro.setdefault(para, []).append(dict(aresta=f"{de} -usa(prefere)-> {para}", peso=round(peso, 3), usos=usos, energia=round(0.15 * peso, 3)))
    nomes = {r[0]: json.loads(r[1] or "{}") for r in con.execute("SELECT id,fatos FROM gep_nos WHERE id LIKE ?", (P + "var.%",))}
    con.close()
    por = {}
    for vid, sc in score.items():
        f = nomes.get(vid, {})
        fator, valor = f.get("fator") or vid.split(".")[1], f.get("valor") or vid.split(".")[-1]
        if fatores and fator not in fatores:
            continue
        por.setdefault(fator, []).append(dict(valor=valor, score=round(sc, 3), rastro=sorted(rastro[vid], key=lambda r: -abs(r["energia"]))[:4]))
    for f in por:
        por[f].sort(key=lambda x: -x["score"])
        por[f] = por[f][:limite]
    return por


def estatisticas(n_arestas=40):
    con = _ler()
    if con is None:
        return dict(arquivo=ARQ, nos={}, arestas={}, eventos={}, total_nos=0, total_arestas=0, principais=[])
    nos = dict(con.execute("SELECT camada,COUNT(*) FROM gep_nos GROUP BY camada").fetchall())
    ar = dict(con.execute("SELECT tipo,COUNT(*) FROM gep_arestas GROUP BY tipo").fetchall())
    ep = dict(con.execute("SELECT origem,COUNT(*) FROM gep_episodios GROUP BY origem").fetchall())
    top = []
    for de, para, tipo, peso, usos, suc, fal, fatos in con.execute(
            "SELECT de,para,tipo,peso,usos,sucessos,falhas,fatos FROM gep_arestas WHERE tipo IN ('causa','gera') "
            "ORDER BY peso*usos DESC LIMIT ?", (n_arestas,)):
        sinal = -1 if para.endswith("efeito.ruim") else 1
        top.append(dict(de=de.split(":", 1)[1], para=para.split(":", 1)[1], relacao=json.loads(fatos or "{}").get("relacao", tipo),
                        peso=round(sinal * peso, 3), acertos=suc, falhas=fal, usos=usos))
    con.close()
    return dict(arquivo=ARQ, contrato="GEP_V1", nos=nos, arestas=ar, eventos=ep, total_nos=sum(nos.values()),
                total_arestas=sum(ar.values()), principais=top)


def desenho(maximo=400):
    con = _ler()
    if con is None:
        return dict(nos=[], arestas=[])
    ar = con.execute("SELECT de,para,tipo,peso,usos FROM gep_arestas WHERE estado='ativa' AND tipo!='variavel_de' "
                     "ORDER BY peso*(usos+1) DESC LIMIT ?", (maximo,)).fetchall()
    ids = {a for a, *_ in ar} | {b for _, b, *_ in ar}
    nos = []
    for nid in ids:
        r = con.execute("SELECT camada,texto,fatos FROM gep_nos WHERE id=?", (nid,)).fetchone()
        if r:
            pos = json.loads(r[2] or "{}").get("pos") or _pos(nid, r[0])
            nos.append(dict(id=nid, tipo=r[0], rotulo=r[1], x=pos[0], y=pos[1], z=pos[2]))
    con.close()
    return dict(nos=nos, arestas=[dict(de=a, para=b, rel=t, peso=round(-w if b.endswith("efeito.ruim") else w, 3), n=n) for a, b, t, w, n in ar])
