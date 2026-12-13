# -*- coding: utf-8 -*-
"""
fonemas_grafo.py - APRENDIZ DE FONEMAS no grafo (16/11).

Pedido do doug: o grafo deste programa precisa desenvolver a habilidade de FONEMAS,
ENTONACAO e SOTAQUE, aprender com muitos audios (mimetismo) e ENTENDER A VOZ PELO SOM,
sem converter em texto. Respeitando o hardware.

Como funciona (v1):
  1. PROFESSOR (so no treino): o ouvido de fonemas (wav2vec2, E:/MODELOS_AI/fonemas) marca
     em cada audio onde comeca cada fonema. O resultado fica em cache (cada audio e ouvido
     uma vez so).
  2. MEDIDA DE CADA SOM (numpy puro): timbre (13 coeficientes cepstrais, MFCC), duracao,
     tom (F0) e energia de cada pedaco de fonema. O timbre e normalizado por voz (tira a
     media da voz): o que sobra e o SOM, e a media tirada e o jeito daquela voz (sotaque/timbre).
  3. GRAFO (contrato GEP): um no por fonema ("fonema.ɛ") com o prototipo do som; um no por
     voz ("falante.nova_hogarth") com o desvio de cada fonema (o sotaque daquela voz);
     arestas fonema -> fonema 'antes_de' com quantas vezes um vem depois do outro (o que soa
     natural no portugues), e a duracao/tom tipicos.
  4. RECONHECEDOR SO DO GRAFO (sem modelo, sem texto): o audio vira quadros de 10 ms, cada
     quadro acende o fonema mais parecido, e um caminho de Viterbi usa as arestas 'antes_de'
     do grafo para escolher a sequencia mais provavel. Mede-se o acerto contra o professor
     em audios que o grafo nunca viu, e o tempo (precisa ser rapido para ouvir ao vivo).
Leitura paginada (regra do doug para RAM): os audios e o cache sao lidos um de cada vez.
"""
import os, json, math, hashlib, wave
import numpy as np

SR = 16000
JAN, PASSO = 400, 160          # 25 ms / 10 ms
N_MEL, N_CEP = 26, 13
CACHE = r"E:\HIPNOLAB_PESQUISA\fonemas_cache"
SILENCIO = "_"


# ------------------------------------------------------------ medidas (numpy puro)
def ler_audio(caminho):
    import subprocess, imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run([ff, "-v", "error", "-i", caminho, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def _banco_mel():
    nfft = 512
    mel = lambda f: 2595 * np.log10(1 + f / 700.0)
    imel = lambda m: 700 * (10 ** (m / 2595.0) - 1)
    pts = imel(np.linspace(mel(60), mel(7600), N_MEL + 2))
    bins = np.floor((nfft + 1) * pts / SR).astype(int)
    fb = np.zeros((N_MEL, nfft // 2 + 1), np.float32)
    for m in range(1, N_MEL + 1):
        a, b, c = bins[m - 1], bins[m], bins[m + 1]
        for k in range(a, b):
            fb[m - 1, k] = (k - a) / max(1, b - a)
        for k in range(b, c):
            fb[m - 1, k] = (c - k) / max(1, c - b)
    dct = np.cos(np.pi / N_MEL * (np.arange(N_MEL)[None, :] + 0.5) * np.arange(N_CEP)[:, None]).astype(np.float32)
    return fb, dct


_FB, _DCT = _banco_mel()


def quadros(x):
    """MFCC (13), energia em dB e F0 aproximado por quadro de 10 ms."""
    if x.size < JAN:
        return np.zeros((0, N_CEP)), np.zeros(0), np.zeros(0)
    x = np.append(x[0], x[1:] - 0.97 * x[:-1])
    n = 1 + (x.size - JAN) // PASSO
    idx = np.arange(JAN)[None, :] + PASSO * np.arange(n)[:, None]
    fr = x[idx] * np.hamming(JAN).astype(np.float32)
    esp = np.abs(np.fft.rfft(fr, 512)) ** 2
    melv = np.log(esp @ _FB.T + 1e-9)
    mfcc = melv @ _DCT.T
    en = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    # F0 por autocorrelacao (60-400 Hz), so onde ha energia
    f0 = np.zeros(n, np.float32)
    lmin, lmax = SR // 400, SR // 60
    ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 1024)) ** 2)[:, :lmax + 1]
    for i in np.where(en > en.max() - 35)[0]:
        a = ac[i]
        if a[0] <= 0:
            continue
        k = lmin + int(np.argmax(a[lmin:lmax]))
        if a[k] / a[0] > 0.35:
            f0[i] = SR / k
    return mfcc.astype(np.float32), en.astype(np.float32), f0


# ------------------------------------------------------------ professor (so no treino)
def _sha(caminho):
    h = hashlib.sha1()
    with open(caminho, "rb") as f:
        h.update(f.read(1 << 20))
    h.update(str(os.path.getsize(caminho)).encode())
    return h.hexdigest()[:16]


def rotular_com_professor(arquivos, lote=8):
    """Ouve com o professor so os arquivos que ainda nao estao no cache (de 8 em 8)."""
    import ouvido_fonemas as OF, subprocess, tempfile
    os.makedirs(CACHE, exist_ok=True)
    faltam = [a for a in arquivos if not os.path.exists(os.path.join(CACHE, _sha(a) + ".json"))]
    for i in range(0, len(faltam), lote):
        parte = faltam[i:i + lote]
        tmp = os.path.join(tempfile.gettempdir(), "fonemas_lote.json")
        json.dump([dict(wav=a) for a in parte], open(tmp, "w", encoding="utf-8"))
        subprocess.run([OF.PY_PROFESSOR, OF.WORKER, tmp], capture_output=True, timeout=3600,
                       creationflags=0x08000000 if os.name == "nt" else 0)
        for a, r in zip(parte, json.load(open(tmp, encoding="utf-8"))):
            if r.get("fonemas") is not None:
                json.dump(dict(wav=a, fonemas=r["fonemas"]), open(os.path.join(CACHE, _sha(a) + ".json"), "w", encoding="utf-8"),
                          ensure_ascii=False)
        print(f"professor: {min(i + lote, len(faltam))}/{len(faltam)}", flush=True)
    return len(faltam)


def rotulos(caminho):
    p = os.path.join(CACHE, _sha(caminho) + ".json")
    return json.load(open(p, encoding="utf-8"))["fonemas"] if os.path.exists(p) else None


def _norm(tok):
    return tok.replace("ː", "")


def alinhar_quadros(n_quadros, fonemas):
    """rotulo por quadro: do inicio de um fonema ate o inicio do proximo (max 0,25 s), o resto e silencio."""
    lab = np.array([SILENCIO] * n_quadros, dtype=object)
    for k, (tok, t) in enumerate(fonemas):
        ini = int(round(t / 0.01))
        fim = int(round(fonemas[k + 1][1] / 0.01)) if k + 1 < len(fonemas) else ini + 12
        fim = min(fim, ini + 25, n_quadros)
        lab[ini:fim] = _norm(tok)
    return lab


# ------------------------------------------------------------ treino -> grafo
def treinar(arquivos, voz_de, gep=None, min_ex=20):
    """arquivos: lista de wav; voz_de(caminho) -> nome da voz. Le um audio por vez."""
    soma, soma2, cont, dur, f0s = {}, {}, {}, {}, {}
    trans = {}
    por_voz = {}
    for a in arquivos:
        fon = rotulos(a)
        if not fon:
            continue
        x = ler_audio(a)
        mf, en, f0 = quadros(x)
        if mf.shape[0] < 10:
            continue
        media_voz = mf[en > en.max() - 35].mean(0)          # o "jeito" da voz (timbre/sotaque)
        mfn = mf - media_voz
        lab = alinhar_quadros(mf.shape[0], fon)
        v = voz_de(a)
        pv = por_voz.setdefault(v, dict(media=np.zeros(N_CEP), n=0, f0=[], fon={}))
        pv["media"] += media_voz; pv["n"] += 1
        pv["f0"] += [float(z) for z in f0[f0 > 0][::5]]
        for t in set(lab):
            sel = lab == t
            vec = mfn[sel]
            soma[t] = soma.get(t, 0) + vec.sum(0); soma2[t] = soma2.get(t, 0) + (vec ** 2).sum(0); cont[t] = cont.get(t, 0) + vec.shape[0]
            ff = pv["fon"].setdefault(t, [np.zeros(N_CEP), 0])
            ff[0] += vec.sum(0); ff[1] += vec.shape[0]
        for k in range(len(fon) - 1):
            a1, b1 = _norm(fon[k][0]), _norm(fon[k + 1][0])
            trans[(a1, b1)] = trans.get((a1, b1), 0) + 1
            dur.setdefault(a1, []).append(min(0.4, fon[k + 1][1] - fon[k][1]))
            seg = f0[int(fon[k][1] / 0.01):int(fon[k + 1][1] / 0.01)]
            if (seg > 0).any():
                f0s.setdefault(a1, []).append(float(np.median(seg[seg > 0])))
    proto = {t: dict(media=(soma[t] / cont[t]).tolist(), desvio=np.sqrt(np.maximum(soma2[t] / cont[t] - (soma[t] / cont[t]) ** 2, 1e-4)).tolist(),
                     quadros=int(cont[t]), dur_media=round(float(np.median(dur.get(t, [0.08]))), 3),
                     f0_media=round(float(np.median(f0s[t])), 1) if f0s.get(t) else 0.0)
             for t in soma if cont[t] >= min_ex}
    modelo = dict(versao="fonemas_grafo_v1", n_cep=N_CEP, prototipos=proto,
                  transicoes={f"{a}|{b}": n for (a, b), n in trans.items() if a in proto and b in proto},
                  vozes={v: dict(media=(d["media"] / max(1, d["n"])).tolist(), audios=d["n"],
                                 f0_mediana=round(float(np.median(d["f0"])), 1) if d["f0"] else 0,
                                 desvios={t: ((s / max(1, n)) - np.array(proto[t]["media"])).round(3).tolist()
                                          for t, (s, n) in d["fon"].items() if t in proto and n >= 5}) for v, d in por_voz.items()})
    if gep is not None:
        gravar_no_grafo(gep, modelo)
    return modelo


def gravar_no_grafo(g, modelo, origem="simulacao_propria"):
    """Prototipos, transicoes e sotaques no contrato GEP (texto curto; vetores em fatos)."""
    ids = {}
    for t, p in modelo["prototipos"].items():
        ids[t] = g.no("fonema." + _slug_fon(t), f"fonema /{t}/", tipo="conceito", camada="fonema",
                      fatos=dict(simbolo=t, prototipo=[round(v, 3) for v in p["media"]], desvio=[round(v, 3) for v in p["desvio"]],
                                 quadros=p["quadros"], dur_media=p["dur_media"], f0_media=p["f0_media"]), origem=origem)
        g.con.execute("UPDATE gep_nos SET fatos=? WHERE id=?", (json.dumps(dict(simbolo=t, prototipo=[round(v, 3) for v in p["media"]],
                      desvio=[round(v, 3) for v in p["desvio"]], quadros=p["quadros"], dur_media=p["dur_media"],
                      f0_media=p["f0_media"]), ensure_ascii=False), ids[t]))
    tot = {}
    for k, n in modelo["transicoes"].items():
        a, b = k.split("|")
        tot[a] = tot.get(a, 0) + n
    for k, n in modelo["transicoes"].items():
        a, b = k.split("|")
        eid = g.aresta(ids[a], ids[b], "antes_de", round(n / tot[a], 4), fatos=dict(vezes=n), origem=origem)
        g.con.execute("UPDATE gep_arestas SET peso=?, usos=?, fatos=? WHERE id=?", (round(n / tot[a], 4), n, json.dumps(dict(vezes=n)), eid))
    for v, d in modelo["vozes"].items():
        fid = g.no("falante." + _slug_fon(v), f"voz {v}", tipo="entidade", camada="falante",
                   fatos=dict(timbre_medio=[round(x, 3) for x in d["media"]], f0_mediana=d["f0_mediana"], audios=d["audios"]), origem=origem)
        for t, dv in d["desvios"].items():
            # o SOTAQUE daquela voz: quanto cada fonema dela se afasta do prototipo comum
            dist = float(np.linalg.norm(dv))
            eid = g.aresta(fid, ids[t], "usa", round(1.0 / (1.0 + dist), 4), fatos=dict(desvio=dv), origem=origem)
    g.con.commit()


def _slug_fon(t):
    nomes = {"ɐ": "a_fechado", "ɛ": "e_aberto", "ɔ": "o_aberto", "ɪ": "i_fraco", "ʊ": "u_fraco", "ʃ": "ch", "ʒ": "j", "ɾ": "r_brando",
             "ʎ": "lh", "ɲ": "nh", "ŋ": "ng", "ɡ": "g", "ɨ": "i_central", "ə": "schwa", "ʁ": "r_garganta", "x": "r_forte", "_": "silencio",
             "ɐ̃": "a_nasal", "ẽ": "e_nasal", "ĩ": "i_nasal", "õ": "o_nasal", "ũ": "u_nasal", "ɐ̃ʊ̃": "ao_nasal", "tʃ": "tch", "dʒ": "dj",
             "ɹ": "r_ingles", "ɣ": "g_fricativo", "β": "b_fricativo", "ð": "d_fricativo", "θ": "th", "ɑ": "a_aberto_post",
             "æ": "ae", "ɔ̃": "o_nasal_aberto", "ɛ̃": "e_nasal_aberto", "ʌ": "u_ingles"}
    return nomes.get(t) or "u" + "_".join(f"{ord(c):04x}" for c in t) if not t.isascii() else t


# ------------------------------------------------------------ reconhecedor so do grafo
def reconhecer(x, modelo, media_voz=None):
    """audio -> sequencia de fonemas, usando so prototipos e transicoes do grafo."""
    toks = list(modelo["prototipos"])
    M = np.array([modelo["prototipos"][t]["media"] for t in toks], np.float32)
    S = np.array([modelo["prototipos"][t]["desvio"] for t in toks], np.float32) + 0.3
    mf, en, _ = quadros(x)
    if mf.shape[0] == 0:
        return []
    mu = media_voz if media_voz is not None else mf[en > en.max() - 35].mean(0)
    mfn = mf - mu
    # verossimilhanca gaussiana diagonal por quadro
    ll = -0.5 * (((mfn[:, None, :] - M[None]) / S[None]) ** 2).sum(-1) - np.log(S).sum(-1)[None]
    # transicoes do grafo (log), com forte tendencia a ficar no mesmo fonema (quadros de 10 ms)
    n = len(toks)
    T = np.full((n, n), -8.0, np.float32)
    tot = {}
    for k, c in modelo["transicoes"].items():
        a, b = k.split("|")
        tot[a] = tot.get(a, 0) + c
    pos = {t: i for i, t in enumerate(toks)}
    for k, c in modelo["transicoes"].items():
        a, b = k.split("|")
        T[pos[a], pos[b]] = math.log(c / tot[a]) - 2.0
    np.fill_diagonal(T, -0.08)
    # Viterbi
    V = ll[0].copy()
    trás = np.zeros((mf.shape[0], n), np.int32)
    for i in range(1, mf.shape[0]):
        cand = V[:, None] + T
        trás[i] = cand.argmax(0)
        V = cand.max(0) + ll[i]
    caminho = [int(V.argmax())]
    for i in range(mf.shape[0] - 1, 0, -1):
        caminho.append(int(trás[i, caminho[-1]]))
    caminho = caminho[::-1]
    seq, ant = [], None
    for i, k in enumerate(caminho):
        if k != ant:
            seq.append([toks[k], round(i * 0.01, 2)])
            ant = k
    return [s for s in seq if s[0] != SILENCIO]


def taxa_erro(ref, hip):
    """distancia de edicao normalizada entre duas sequencias de fonemas."""
    a, b = [_norm(t) for t, _ in ref], [t for t, _ in hip]
    D = np.arange(len(b) + 1, dtype=np.int32)
    for i in range(1, len(a) + 1):
        prev, D[0] = D.copy(), i
        for j in range(1, len(b) + 1):
            D[j] = min(prev[j] + 1, D[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
    return D[len(b)] / max(1, len(a))
