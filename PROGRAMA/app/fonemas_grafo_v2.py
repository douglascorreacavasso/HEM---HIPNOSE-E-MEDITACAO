# -*- coding: utf-8 -*-
"""
fonemas_grafo_v2.py - APRENDIZ DE FONEMAS v2 (16/11). O v1 (fonemas_grafo.py) continua intacto.

Por que o v1 acertava so ~10%:
  - cada quadro de 10 ms era olhado sozinho (13 numeros), sem o que vem antes e depois;
  - um so prototipo por fonema (um "a" de voz grave e de voz aguda viravam uma media borrada);
  - os rotulos do professor sao PICOS (onde o fonema comeca), e o v1 supunha que o fonema
    ia ate o proximo pico: muitos quadros ficavam com o rotulo errado;
  - o caminho podia trocar de fonema a cada 10 ms (muitas insercoes).

O que muda no v2 (tudo numpy, nada de modelo dentro do programa):
  1. MEDIDA: timbre (13) + como ele muda (velocidade e aceleracao: 39 numeros), normalizado
     por audio; mais 4 quadros antes e 4 depois (o contexto: 351 numeros).
  2. PROJECAO aprendida (LDA): 351 -> 40 direcoes que mais separam um fonema do outro.
  3. VARIOS PROTOTIPOS por fonema (mistura de ate 8): cada no do grafo guarda os seus jeitos.
  4. RE-ALINHAMENTO: depois do 1o treino, o proprio grafo realinha os rotulos de cada audio de
     treino (a sequencia do professor, dentro de uma faixa de tempo perto dos picos) e treina de
     novo. Repete 2 vezes.
  5. DURACAO MINIMA: cada fonema tem 3 estados em fila (pelo menos 30 ms), e a passagem de um
     fonema para o outro usa as arestas 'antes_de' do grafo (com peso e penalidade ajustados
     num pedaco do treino separado so para isso).
Tudo o que ele aprende vai para o grafo (contrato GEP): a projecao e os prototipos ficam nos
nos, as transicoes nas arestas. carregar_do_grafo() refaz o reconhecedor so a partir do grafo.
"""
import json, math
import numpy as np
import fonemas_grafo as V1

CTX, DIM, SUB = 4, 40, 3
SIL = V1.SILENCIO
NEG = -1e30


# ------------------------------------------------------------ medidas
def _deltas(f, N=2):
    T = f.shape[0]
    p = np.pad(f, ((N, N), (0, 0)), mode="edge")
    den = 2 * sum(n * n for n in range(1, N + 1))
    return sum(n * (p[N + n:N + n + T] - p[N - n:N - n + T]) for n in range(1, N + 1)) / den


def base(x):
    """39 numeros por quadro (timbre sem a media da voz + deltas), normalizados por audio."""
    mf, en, f0 = V1.quadros(x)
    if mf.shape[0] < 10:
        return None, None, en, f0
    fala = en > en.max() - 35
    media_voz = mf[fala].mean(0)
    d1 = _deltas(mf)
    f = np.hstack([mf - media_voz, d1, _deltas(d1)])
    f = f / (f[fala].std(0) + 1e-5)
    return f.astype(np.float32), media_voz, en, f0


def contexto(f):
    T = f.shape[0]
    p = np.pad(f, ((CTX, CTX), (0, 0)), mode="edge")
    return np.hstack([p[k:k + T] for k in range(2 * CTX + 1)])


# ------------------------------------------------------------ projecao (LDA) por acumulacao
def lda(arquivos_f, labs, dim=DIM):
    """Acumula por classe (um audio por vez) e acha as direcoes que mais separam os fonemas."""
    D = arquivos_f[0].shape[1] * (2 * CTX + 1)
    n, s, ss = {}, {}, {}
    for f, lab in zip(arquivos_f, labs):
        X = contexto(f).astype(np.float64)
        for t in np.unique(lab):
            Z = X[lab == t]
            n[t] = n.get(t, 0) + Z.shape[0]
            s[t] = s.get(t, 0) + Z.sum(0)
            ss[t] = ss.get(t, 0) + Z.T @ Z
    N = sum(n.values())
    mu = sum(s.values()) / N
    Sw = np.zeros((D, D)); Sb = np.zeros((D, D))
    for t in n:
        m = s[t] / n[t]
        Sw += ss[t] - n[t] * np.outer(m, m)
        Sb += n[t] * np.outer(m - mu, m - mu)
    Sw /= N; Sb /= N
    Sw += np.eye(D) * 1e-3 * np.trace(Sw) / D
    w, U = np.linalg.eigh(Sw)
    W = U / np.sqrt(np.maximum(w, 1e-10))
    w2, V = np.linalg.eigh(W.T @ Sb @ W)
    P = W @ V[:, np.argsort(w2)[::-1][:dim]]
    return P.astype(np.float32), mu.astype(np.float32)


def projetar(f, P, mu):
    return (contexto(f) - mu) @ P


# ------------------------------------------------------------ misturas por fonema
def _ll_comp(Y, C, var, w):
    iv = 1.0 / var
    return (-0.5 * ((Y ** 2) @ iv.T - 2 * Y @ (C * iv).T + (C ** 2 * iv).sum(1))
            - 0.5 * np.log(2 * np.pi * var).sum(1) + np.log(w))


def mistura(Y, K, rng, it=10):
    n = Y.shape[0]
    K = int(max(1, min(K, n // 150)))
    C = Y[rng.choice(n, K, replace=False)].copy()
    for _ in range(6):                                   # k-medias para comecar
        d = (Y ** 2).sum(1)[:, None] - 2 * Y @ C.T + (C ** 2).sum(1)[None]
        a = d.argmin(1)
        for k in range(K):
            if (a == k).any():
                C[k] = Y[a == k].mean(0)
    var = np.tile(Y.var(0), (K, 1)); w = np.full(K, 1.0 / K)
    for _ in range(it):                                  # EM com variancia diagonal
        ll = _ll_comp(Y, C, var, w)
        r = np.exp(ll - ll.max(1, keepdims=True)); r /= r.sum(1, keepdims=True)
        nk = r.sum(0) + 1e-6
        C = (r.T @ Y) / nk[:, None]
        var = np.maximum((r.T @ (Y ** 2)) / nk[:, None] - C ** 2, 0.05)
        w = nk / nk.sum()
    return dict(medias=C.astype(np.float32), var=var.astype(np.float32), pesos=w.astype(np.float32))


def emissao(Y, modelo):
    """log p(quadro | fonema) para cada quadro e cada fonema."""
    out = np.empty((Y.shape[0], len(modelo["toks"])), np.float32)
    for i, t in enumerate(modelo["toks"]):
        g = modelo["gmm"][t]
        ll = _ll_comp(Y, g["medias"], g["var"], g["pesos"])
        m = ll.max(1)
        out[:, i] = m + np.log(np.exp(ll - m[:, None]).sum(1))
    return out


# ------------------------------------------------------------ alinhamento forcado (re-rotulo)
def alinhar_forcado(E, unidades, opcional, faixas, fica, sai):
    """E: (T x fonemas) log-emissao; unidades: indice do fonema de cada unidade; opcional: a unidade
    (silencio) pode ser pulada; faixas: (ini, fim) em quadros onde a unidade pode estar.
    Devolve o indice da unidade por quadro, ou None se nao couber."""
    T, L = E.shape[0], len(unidades)
    u = np.array(unidades)
    em = E[:, u]
    mask = np.full((T, L), NEG, np.float32)
    for j, (a, b) in enumerate(faixas):
        mask[max(0, a):min(T, b), j] = 0.0
    em = np.maximum(em + mask, NEG)
    st, ad = fica[u], sai[u]
    opc = np.array(opcional)
    V = np.full((L, SUB), NEG)
    V[0, 0] = em[0, 0]
    if L > 1 and opc[0]:
        V[1, 0] = em[0, 1]
    bp0 = np.zeros((T, L), np.int8)     # 0 fica, 1 veio da unidade anterior, 2 pulou a opcional
    bp12 = np.zeros((T, L, SUB - 1), bool)
    for t in range(1, T):
        N = np.empty_like(V)
        a = np.full(L, NEG); a[1:] = V[:-1, -1] + ad[:-1]
        b = np.full(L, NEG)
        if L > 2:
            b[2:] = np.where(opc[1:-1], V[:-2, -1] + ad[:-2], NEG)
        ent = np.maximum(a, b)
        f0 = V[:, 0] + st
        bp0[t] = np.where(f0 >= ent, 0, np.where(a >= b, 1, 2))
        N[:, 0] = np.maximum(f0, ent)
        for s in range(1, SUB):
            ff, aa = V[:, s] + st, V[:, s - 1] + ad
            bp12[t, :, s - 1] = aa > ff
            N[:, s] = np.maximum(ff, aa)
        V = N + em[t][:, None]
    fins = [(L - 1, V[L - 1, -1])]
    if L > 1 and opc[-1]:
        fins.append((L - 2, V[L - 2, -1]))
    j, val = max(fins, key=lambda z: z[1])
    if val < -1e29:
        return None
    s, rot = SUB - 1, np.zeros(T, np.int32)
    for t in range(T - 1, -1, -1):
        rot[t] = j
        if t == 0:
            break
        if s > 0:
            if bp12[t, j, s - 1]:
                s -= 1
        else:
            k = bp0[t, j]
            if k == 1:
                j, s = j - 1, SUB - 1
            elif k == 2:
                j, s = j - 2, SUB - 1
    return rot


def unidades_do_professor(fon, pos, T, folga=20):
    """sequencia do professor -> unidades [sil?] f1 [sil?] f2 ... fn [sil?] com faixas de tempo."""
    un, opc, fx = [pos[SIL]], [True], []
    ts = [int(round(t / 0.01)) for _, t in fon]
    fx.append((0, (ts[0] if ts else T) + folga))
    for k, (tok, _) in enumerate(fon):
        t = V1._norm(tok)
        if t not in pos:
            continue
        prox = ts[k + 1] if k + 1 < len(ts) else T
        un.append(pos[t]); opc.append(False); fx.append((ts[k] - folga, prox + folga))
        un.append(pos[SIL]); opc.append(True); fx.append((ts[k] - folga, prox + folga))
    fx[-1] = (fx[-1][0], T)
    return un, opc, fx


# ------------------------------------------------------------ decodificacao livre (so o grafo)
def reconhecer(x, modelo, peso_lm=None, pen=None):
    f, _, _, _ = base(x)
    if f is None:
        return []
    return decodificar(emissao(projetar(f, modelo["P"], modelo["mu"]), modelo), modelo, peso_lm, pen)


def decodificar(E, modelo, peso_lm=None, pen=None):
    peso_lm = modelo["peso_lm"] if peso_lm is None else peso_lm
    pen = modelo["penalidade"] if pen is None else pen
    toks = modelo["toks"]
    C = len(toks)
    st, ad = modelo["fica"], modelo["sai"]
    B = peso_lm * modelo["bigrama"] + pen                      # C x C (de -> para)
    T = E.shape[0]
    V = np.full((C, SUB), NEG); V[:, 0] = E[0]
    bp0 = np.full((T, C), -1, np.int16)
    bp12 = np.zeros((T, C, SUB - 1), bool)
    for t in range(1, T):
        N = np.empty_like(V)
        cand = (V[:, -1] + ad)[:, None] + B                    # sair do ultimo estado de c para d
        orig = cand.argmax(0)
        ent = cand[orig, np.arange(C)]
        f0 = V[:, 0] + st
        bp0[t] = np.where(f0 >= ent, -1, orig)
        N[:, 0] = np.maximum(f0, ent)
        for s in range(1, SUB):
            ff, aa = V[:, s] + st, V[:, s - 1] + ad
            bp12[t, :, s - 1] = aa > ff
            N[:, s] = np.maximum(ff, aa)
        V = N + E[t][:, None]
    c, s = int(V[:, -1].argmax()), SUB - 1
    rot = np.zeros(T, np.int32)
    for t in range(T - 1, -1, -1):
        rot[t] = c
        if t == 0:
            break
        if s > 0:
            if bp12[t, c, s - 1]:
                s -= 1
        elif bp0[t, c] >= 0:
            c, s = int(bp0[t, c]), SUB - 1
    seq, ant = [], -1
    for t, k in enumerate(rot):
        if k != ant or (t > 0 and _nova_entrada(bp0, t, k, s)):
            seq.append([toks[k], round(t * 0.01, 2)])
        ant = k
    return [z for z in seq if z[0] != SIL]


def _nova_entrada(bp0, t, k, s):
    return False


# ------------------------------------------------------------ treino completo
def treinar(arquivos, voz_de, rotulos, dev=None, gep=None, iteracoes=2, K=8, log=print, semente=7):
    rng = np.random.default_rng(semente)
    F, fons, vozes, medias = [], [], [], []
    for a in arquivos:                                       # um audio por vez; guarda so os 39 numeros/quadro
        fon = rotulos(a)
        x = V1.ler_audio(a)
        f, mv, en, f0 = base(x)
        if f is None or not fon:
            continue
        F.append(f); fons.append(fon); vozes.append(voz_de(a)); medias.append((mv, V1.quadros(x)[0]))
    labs = [V1.alinhar_quadros(f.shape[0], fon) for f, fon in zip(F, fons)]
    modelo = None
    for it in range(iteracoes + 1):
        P, mu = lda(F, labs)
        Ys = [projetar(f, P, mu) for f in F]
        cont = {}
        for lab in labs:
            for t, c in zip(*np.unique(lab, return_counts=True)):
                cont[t] = cont.get(t, 0) + int(c)
        toks = sorted([t for t, c in cont.items() if c >= 60], key=lambda t: (t != SIL, t))
        pos = {t: i for i, t in enumerate(toks)}
        gmm = {}
        for t in toks:
            Y = np.concatenate([Y[lab == t] for Y, lab in zip(Ys, labs) if (lab == t).any()])
            if Y.shape[0] > 25000:
                Y = Y[rng.choice(Y.shape[0], 25000, replace=False)]
            gmm[t] = mistura(Y, K, rng)
        # duracao e transicoes a partir dos rotulos atuais
        durs, big = {t: [] for t in toks}, np.ones((len(toks), len(toks)))
        for lab in labs:
            corr = [(lab[0], 1)]
            for z in lab[1:]:
                if z == corr[-1][0]:
                    corr[-1] = (z, corr[-1][1] + 1)
                else:
                    corr.append((z, 1))
            corr = [c for c in corr if c[0] in pos]
            for (a1, n1), (b1, _) in zip(corr, corr[1:]):
                durs[a1].append(n1)
                if a1 != b1:
                    big[pos[a1], pos[b1]] += 1
        np.fill_diagonal(big, 1e-3)
        big = np.log(big / big.sum(1, keepdims=True))
        dm = np.array([max(SUB + 0.5, float(np.mean(durs[t])) if durs[t] else 8.0) for t in toks])
        p_fica = np.clip(1 - SUB / dm, 0.05, 0.97)
        modelo = dict(versao="fonemas_grafo_v2", toks=toks, P=P, mu=mu, gmm=gmm, bigrama=big.astype(np.float32),
                      fica=np.log(p_fica).astype(np.float32), sai=np.log(1 - p_fica).astype(np.float32),
                      dur_media=dict(zip(toks, (dm * 0.01).round(3).tolist())), peso_lm=1.0, penalidade=-4.0)
        if it == iteracoes:
            break
        novos, ok = [], 0
        for Y, fon, lab in zip(Ys, fons, labs):
            E = emissao(Y, modelo)
            un, opc, fx = unidades_do_professor(fon, pos, E.shape[0])
            r = alinhar_forcado(E, un, opc, fx, modelo["fica"], modelo["sai"])
            if r is None:
                novos.append(lab)
            else:
                novos.append(np.array([toks[un[j]] for j in r], dtype=object)); ok += 1
        mud = float(np.mean([np.mean(a != b) for a, b in zip(labs, novos)]))
        labs = novos
        log(f"  realinhamento {it + 1}: {ok}/{len(labs)} audios realinhados; {mud * 100:.1f}% dos quadros mudaram de rotulo")
    # ajuste do peso das transicoes e da penalidade num pedaco separado (dev)
    if dev:
        melhor = None
        Edev = []
        for a in dev:
            f, _, _, _ = base(V1.ler_audio(a))
            if f is not None and rotulos(a):
                Edev.append((emissao(projetar(f, modelo["P"], modelo["mu"]), modelo), rotulos(a)))
        for lm in (1.0, 2.0, 3.0, 4.0, 6.0):
            for pen in (-3.0, -6.0, -10.0, -15.0, -20.0, -28.0):
                e = float(np.mean([V1.taxa_erro(ref, decodificar(E, modelo, lm, pen)) for E, ref in Edev]))
                if melhor is None or e < melhor[0]:
                    melhor = (e, lm, pen)
        modelo["peso_lm"], modelo["penalidade"] = melhor[1], melhor[2]
        log(f"  ajuste no pedaco separado: peso das transicoes {melhor[1]}, penalidade {melhor[2]}, erro {melhor[0]:.3f}")
    # sotaque por voz (timbre medio + desvio de cada fonema), como no v1, com os rotulos realinhados
    pv = {}
    for (mv, mf), lab, v in zip(medias, labs, vozes):
        d = pv.setdefault(v, dict(media=np.zeros(V1.N_CEP), n=0, fon={}))
        d["media"] += mv; d["n"] += 1
        n = min(mf.shape[0], lab.shape[0])
        for t in set(lab[:n]):
            sel = lab[:n] == t
            q = d["fon"].setdefault(t, [np.zeros(V1.N_CEP), 0])
            q[0] += (mf[:n][sel] - mv).sum(0); q[1] += int(sel.sum())
    glob_ = {}
    for d in pv.values():
        for t, (s_, n_) in d["fon"].items():
            g_ = glob_.setdefault(t, [np.zeros(V1.N_CEP), 0]); g_[0] += s_; g_[1] += n_
    modelo["vozes"] = {v: dict(media=(d["media"] / max(1, d["n"])).round(3).tolist(), audios=d["n"],
                               desvios={t: (s_ / n_ - glob_[t][0] / glob_[t][1]).round(3).tolist()
                                        for t, (s_, n_) in d["fon"].items() if n_ >= 30 and t in glob_})
                       for v, d in pv.items()}
    if gep is not None:
        gravar_no_grafo(gep, modelo)
    return modelo


# ------------------------------------------------------------ grafo (contrato GEP)
def _lista(a, casas=4):
    return np.round(np.asarray(a, np.float64), casas).tolist()


def gravar_no_grafo(g, modelo, origem="simulacao_propria"):
    """Projecao num no 'ouvido.fonemas_v2'; prototipos (misturas) em cada no de fonema;
    transicoes e duracoes nas arestas 'antes_de'; sotaque nas arestas falante -> fonema."""
    ouv = g.no("ouvido.fonemas_v2", "ouvido de fonemas v2 (projecao aprendida)", tipo="conceito", camada="ouvido", origem=origem)
    g.con.execute("UPDATE gep_nos SET fatos=? WHERE id=?", (json.dumps(dict(
        versao=modelo["versao"], P=_lista(modelo["P"]), mu=_lista(modelo["mu"]), toks=modelo["toks"],
        peso_lm=modelo["peso_lm"], penalidade=modelo["penalidade"], ctx=CTX, sub=SUB), ensure_ascii=False), ouv))
    ids = {}
    for i, t in enumerate(modelo["toks"]):
        gm = modelo["gmm"][t]
        ids[t] = g.no("fonema." + V1._slug_fon(t), f"fonema /{t}/", tipo="conceito", camada="fonema", origem=origem)
        r = g.con.execute("SELECT fatos FROM gep_nos WHERE id=?", (ids[t],)).fetchone()
        fat = json.loads(r[0] or "{}") if r else {}
        fat.update(simbolo=t, v2=dict(medias=_lista(gm["medias"], 3), var=_lista(gm["var"], 3), pesos=_lista(gm["pesos"]),
                                      fica=float(modelo["fica"][i]), sai=float(modelo["sai"][i]), dur_media=modelo["dur_media"][t]))
        g.con.execute("UPDATE gep_nos SET fatos=? WHERE id=?", (json.dumps(fat, ensure_ascii=False), ids[t]))
        g.aresta(ouv, ids[t], "usa", 1.0, origem=origem)
    B = modelo["bigrama"]
    for i, a in enumerate(modelo["toks"]):
        for j, b in enumerate(modelo["toks"]):
            p = float(np.exp(B[i, j]))
            if i == j or p < 0.01:
                continue
            eid = g.aresta(ids[a], ids[b], "antes_de", round(p, 4), origem=origem)
            r = g.con.execute("SELECT fatos FROM gep_arestas WHERE id=?", (eid,)).fetchone()
            fat = json.loads(r[0] or "{}") if r else {}
            fat["v2_prob"] = round(p, 4)
            g.con.execute("UPDATE gep_arestas SET peso=?, fatos=? WHERE id=?", (round(p, 4), json.dumps(fat), eid))
    for v, d in modelo.get("vozes", {}).items():
        fid = g.no("falante." + V1._slug_fon(v), f"voz {v}", tipo="entidade", camada="falante", origem=origem)
        for t, dv in d["desvios"].items():
            if t in ids:
                eid = g.aresta(fid, ids[t], "usa", round(1.0 / (1.0 + float(np.linalg.norm(dv))), 4), origem=origem)
                r = g.con.execute("SELECT fatos FROM gep_arestas WHERE id=?", (eid,)).fetchone()
                fat = json.loads(r[0] or "{}") if r else {}
                fat["desvio_v2"] = dv
                g.con.execute("UPDATE gep_arestas SET fatos=? WHERE id=?", (json.dumps(fat), eid))
    g.con.commit()


def carregar_do_grafo(g):
    """Refaz o reconhecedor v2 SO a partir do grafo (nos e arestas)."""
    r = g.con.execute("SELECT fatos FROM gep_nos WHERE id=?", (g._id("ouvido.fonemas_v2"),)).fetchone()
    if not r:
        return None
    o = json.loads(r[0])
    toks = o["toks"]
    gmm, fica, sai, dur, ids = {}, [], [], {}, {}
    for t in toks:
        ids[t] = g._id("fonema." + V1._slug_fon(t))
        v2 = json.loads(g.con.execute("SELECT fatos FROM gep_nos WHERE id=?", (ids[t],)).fetchone()[0])["v2"]
        gmm[t] = dict(medias=np.array(v2["medias"], np.float32), var=np.array(v2["var"], np.float32), pesos=np.array(v2["pesos"], np.float32))
        fica.append(v2["fica"]); sai.append(v2["sai"]); dur[t] = v2["dur_media"]
    pos = {ids[t]: i for i, t in enumerate(toks)}
    B = np.full((len(toks), len(toks)), 0.0)
    for de, para, fat in g.con.execute("SELECT de, para, fatos FROM gep_arestas WHERE tipo='antes_de'"):
        if de in pos and para in pos:
            p = json.loads(fat or "{}").get("v2_prob")
            if p:
                B[pos[de], pos[para]] = p
    B = B + 1e-4
    np.fill_diagonal(B, 1e-6)
    B = np.log(B / B.sum(1, keepdims=True))
    return dict(versao=o["versao"], toks=toks, P=np.array(o["P"], np.float32), mu=np.array(o["mu"], np.float32), gmm=gmm,
                bigrama=B.astype(np.float32), fica=np.array(fica, np.float32), sai=np.array(sai, np.float32), dur_media=dur,
                peso_lm=o["peso_lm"], penalidade=o["penalidade"])
