# -*- coding: utf-8 -*-
"""
paisagens.py - Paisagens sonoras sintetizadas (numpy puro, offline).

Camadas: ruido branco, rosa, marrom, chuva, ondas do mar, vento, fogueira,
drone harmonico, tigelas tibetanas e coracao lento. Tudo gerado em blocos
(memoria baixa mesmo em sessoes de 1 hora) e somado direto no mix.

Uso: adicionar(mix, "chuva", vol=0.4, semente=1)   # mix = array (n,2) float32
"""
import numpy as np

SR = 44100
_X = 4096         # sobreposicao para emendar blocos de ruido sem clique
_B = (1 << 18) - _X  # bloco ~5,9 s; B+X = 2^18 -> FFT rapida


_GANHOS = {}


def _ganho(m, alpha, f_lo, f_hi):
    k = (m, alpha, f_lo, f_hi)
    if k not in _GANHOS:
        f = np.fft.rfftfreq(m, 1.0 / SR)
        g = 1.0 / np.maximum(f, 20.0) ** (alpha / 2.0)
        if f_lo:
            g *= 1.0 / np.sqrt(1.0 + (f_lo / np.maximum(f, 1.0)) ** 4)
        if f_hi:
            g *= 1.0 / np.sqrt(1.0 + (f / f_hi) ** 4)
        _GANHOS[k] = g.astype(np.complex64)
    return _GANHOS[k]


def _ruido_cor(rng, m, alpha, f_lo=None, f_hi=None, canais=2):
    """Ruido colorido 1/f^alpha (filtrado por FFT), RMS ~1 por canal.
    Formato (canais, m) internamente: FFT no eixo contiguo (medido 10/11: bem
    mais rapido que no eixo 0 de um array (m, 2))."""
    w = rng.standard_normal((canais, m), dtype=np.float32)
    F = np.fft.rfft(w, axis=-1)
    F *= _ganho(m, alpha, f_lo, f_hi)
    y = np.fft.irfft(F, m, axis=-1).astype(np.float32)
    y /= (y.std(axis=-1, keepdims=True) + 1e-9)
    return y.T


def _ruido_blocos(mix, rng, alpha, ganho_fn, f_lo=None, f_hi=None):
    """Soma ruido colorido continuo em mix, bloco a bloco, com emenda suave."""
    n = mix.shape[0]
    cauda = None
    ang = np.linspace(0, np.pi / 2, _X, dtype=np.float32)[:, None]
    fi, fo = np.sin(ang), np.cos(ang)
    for i in range(0, n, _B):
        L = min(_B, n - i)
        y = _ruido_cor(rng, L + _X, alpha, f_lo, f_hi)
        bloco = y[:L].copy()
        if cauda is not None:
            k = min(_X, L)
            bloco[:k] = cauda[:k] * fo[:k] + bloco[:k] * fi[:k]
        cauda = y[L:L + _X]
        t = (np.arange(i, i + L, dtype=np.float64) / SR)
        mix[i:i + L] += bloco * ganho_fn(t)


def _lfo_aleatorio(rng, dur_s, passo_s, lo, hi):
    """Envelope lento aleatorio (pontos a cada passo_s, interpolado e suavizado)."""
    k = int(dur_s / passo_s) + 3
    pts = rng.uniform(lo, hi, k)
    tk = np.arange(k) * passo_s
    def f(t):
        v = np.interp(t, tk, pts)
        return v
    return f


def _eventos(mix, tempos, gerar, rng):
    """Soma eventos curtos (gerar(rng) -> array (m,2)) nas posicoes 'tempos'."""
    n = mix.shape[0]
    for t0 in tempos:
        ev = gerar(rng)
        i = int(t0 * SR)
        if i >= n:
            continue
        j = min(n, i + ev.shape[0])
        mix[i:j] += ev[:j - i]


# ------------------------------------------------------------------ camadas
def _branco(mix, vol, rng, dur):
    _ruido_blocos(mix, rng, 0.0, lambda t: np.float32(vol * 0.30))


def _rosa(mix, vol, rng, dur):
    _ruido_blocos(mix, rng, 1.0, lambda t: np.float32(vol * 0.45))


def _marrom(mix, vol, rng, dur):
    _ruido_blocos(mix, rng, 2.0, lambda t: np.float32(vol * 0.55), f_lo=25)


def _chuva(mix, vol, rng, dur):
    lfo = _lfo_aleatorio(rng, dur, 4.0, 0.75, 1.0)
    _ruido_blocos(mix, rng, 0.6, lambda t: (vol * 0.35 * lfo(t)).astype(np.float32)[:, None],
                  f_lo=700, f_hi=9000)
    # gotas: pulsos curtos em posicoes aleatorias
    n_gotas = int(dur * 14)
    tempos = np.sort(rng.uniform(0, dur, n_gotas))
    def gota(r):
        m = int(SR * r.uniform(0.008, 0.03))
        tt = np.arange(m) / SR
        s = np.sin(2 * np.pi * r.uniform(1800, 5200) * tt) * np.exp(-tt * r.uniform(120, 300))
        a = vol * r.uniform(0.04, 0.16)
        p = r.uniform(0, 1)
        return np.stack([s * a * (1 - p), s * a * p], axis=1).astype(np.float32)
    _eventos(mix, tempos, gota, rng)


def _chuva_funda(mix, vol, rng, dur):
    """17/11: chuva aprendida das musicas que o doug escuta (referencias_musica.json): nas gravacoes
    reais de chuva o brilho fica perto de 700 Hz, o volume sobe e desce uns 10 dB e os graves passam
    os agudos em ~8 dB. A 'chuva' antiga (700-9000 Hz, ~3700 Hz de brilho, quase sem variacao) continua igual."""
    lfo = _lfo_aleatorio(rng, dur, 3.0, 0.12, 1.0)                     # mais vai-e-vem (faixa dinamica)
    _ruido_blocos(mix, rng, 1.3, lambda t: (vol * 0.42 * lfo(t)).astype(np.float32)[:, None],
                  f_lo=90, f_hi=2600)                                  # corpo da chuva, mais grave
    lfo2 = _lfo_aleatorio(rng, dur, 7.0, 0.2, 0.8)
    _ruido_blocos(mix, rng, 2.0, lambda t: (vol * 0.22 * lfo2(t)).astype(np.float32)[:, None],
                  f_lo=30, f_hi=300)                                   # ronco distante (chuva longe/telhado)
    n_gotas = int(dur * 6)
    tempos = np.sort(rng.uniform(0, dur, n_gotas))
    def gota(r):
        m = int(SR * r.uniform(0.01, 0.04))
        tt = np.arange(m) / SR
        s = np.sin(2 * np.pi * r.uniform(700, 2200) * tt) * np.exp(-tt * r.uniform(90, 220))
        a = vol * r.uniform(0.02, 0.07)
        p = r.uniform(0, 1)
        return np.stack([s * a * (1 - p), s * a * p], axis=1).astype(np.float32)
    _eventos(mix, tempos, gota, rng)


def _ondas(mix, vol, rng, dur):
    per = rng.uniform(9, 12)
    def g(t):
        fase = 2 * np.pi * t / per + 0.6 * np.sin(2 * np.pi * t / 61.0)
        e = (0.5 - 0.5 * np.cos(fase)) ** 1.7
        pan = 0.5 + 0.35 * np.sin(2 * np.pi * t / 37.0)
        out = np.empty((t.shape[0], 2), np.float32)
        base = vol * 0.6 * (0.15 + 0.85 * e)
        out[:, 0] = base * (1 - pan) * 0.9  # medido 10/11: 1.4 dava pico 1.6 em vol 0.5
        out[:, 1] = base * pan * 0.9
        return out
    _ruido_blocos(mix, rng, 1.5, g, f_lo=60, f_hi=3000)


def _vento(mix, vol, rng, dur):
    lfo = _lfo_aleatorio(rng, dur, 3.0, 0.2, 1.0)
    def g(t):
        v = lfo(t)
        return (vol * 0.5 * v * v).astype(np.float32)[:, None]
    _ruido_blocos(mix, rng, 1.2, g, f_lo=180, f_hi=1400)


def _fogueira(mix, vol, rng, dur):
    _ruido_blocos(mix, rng, 2.0, lambda t: np.float32(vol * 0.35), f_lo=40, f_hi=900)
    n = int(dur * 9)
    tempos = np.sort(rng.uniform(0, dur, n))
    def estalo(r):
        m = int(SR * r.uniform(0.002, 0.012))
        s = r.standard_normal(m) * np.exp(-np.arange(m) / (m / 4.0))
        a = vol * r.uniform(0.05, 0.35)
        p = r.uniform(0.2, 0.8)
        return np.stack([s * a * (1 - p), s * a * p], axis=1).astype(np.float32)
    _eventos(mix, tempos, estalo, rng)


def _drone(mix, vol, rng, dur, f0=108.0):
    """Drone harmonico quente (parciais com batimento lento entre ouvidos).
    Calculado a SR/4 (o drone so vai ate ~430 Hz) e ampliado por interpolacao:
    medido 10/11, 4x mais rapido e sem diferenca audivel."""
    n = mix.shape[0]
    D = 4
    parciais = [(1.0, 1.0), (1.5, 0.45), (2.0, 0.35), (3.0, 0.18), (4.0, 0.10)]
    pers = [17.0, 23.0, 29.0, 31.0, 37.0]
    for i in range(0, n, _B):
        j = min(n, i + _B)
        i0, j0 = i // D, j // D + 2
        tb = np.arange(i0, j0, dtype=np.float64) * D / SR
        acc = np.zeros((2, j0 - i0), np.float64)
        for (r, a), p in zip(parciais, pers):
            env = a * (0.6 + 0.4 * np.sin(2 * np.pi * tb / p + r))
            f = f0 * r
            acc[0] += env * np.sin(2 * np.pi * (f + 0.12) * tb)
            acc[1] += env * np.sin(2 * np.pi * (f - 0.12) * tb + 0.7)
        t = np.arange(i, j, dtype=np.float64) / SR
        for c in range(2):
            mix[i:j, c] += (np.interp(t, tb, acc[c]) * (vol * 0.22)).astype(np.float32)


def _tigelas(mix, vol, rng, dur):
    """Tigelas tibetanas: toques a cada 14-24 s, parciais inarmonicos."""
    tempos, t = [], rng.uniform(1, 4)
    while t < dur:
        tempos.append(t); t += rng.uniform(14, 24)
    def toque(r):
        f0 = r.choice([196.0, 220.0, 246.9, 261.6, 293.7])
        m = int(SR * 14)
        tt = np.arange(m) / SR
        s = np.zeros(m)
        for k, (rat, amp) in enumerate([(1.0, 1.0), (2.71, 0.5), (5.15, 0.25), (8.43, 0.12)]):
            tau = 7.0 / (1 + k * 0.8)
            s += amp * np.exp(-tt / tau) * (np.sin(2 * np.pi * f0 * rat * tt) +
                                            0.6 * np.sin(2 * np.pi * (f0 * rat + 0.9) * tt))
        s *= np.minimum(1.0, tt / 0.01)  # ataque
        a = vol * 0.12
        p = r.uniform(0.3, 0.7)
        return np.stack([s * a * (1 - p) * 2, s * a * p * 2], axis=1).astype(np.float32)
    _eventos(mix, tempos, toque, rng)


def _coracao(mix, vol, rng, dur, bpm=56.0):
    """Batida de coracao lenta e grave (ancora ritmica)."""
    tempos = np.arange(0.5, dur, 60.0 / bpm)
    m = int(SR * 0.42)
    tt = np.arange(m) / SR
    def bat(t0, amp):
        s = np.zeros(m)
        for d, a in ((0.0, 1.0), (0.26, 0.6)):
            u = tt - d
            ok = u >= 0
            s[ok] += a * np.sin(2 * np.pi * 52 * u[ok]) * np.exp(-u[ok] / 0.07)
        return s * amp
    pulso = bat(0, vol * 0.5)
    ev = np.stack([pulso, pulso], axis=1).astype(np.float32)
    _eventos(mix, tempos, lambda r: ev, rng)


CAMADAS = {
    "chuva":    dict(icone="🌧", nome="Chuva", f=_chuva),
    "chuva_funda": dict(icone="🌧", nome="Chuva funda (das suas músicas)", f=_chuva_funda),
    "ondas":    dict(icone="🌊", nome="Ondas do mar", f=_ondas),
    "vento":    dict(icone="🌬", nome="Vento", f=_vento),
    "fogueira": dict(icone="🔥", nome="Fogueira", f=_fogueira),
    "drone":    dict(icone="🎼", nome="Drone harmônico", f=_drone),
    "tigelas":  dict(icone="🔔", nome="Tigelas tibetanas", f=_tigelas),
    "coracao":  dict(icone="💓", nome="Coração lento", f=_coracao),
    "branco":   dict(icone="⚪", nome="Ruído branco", f=_branco),
    "rosa":     dict(icone="🌸", nome="Ruído rosa", f=_rosa),
    "marrom":   dict(icone="🍂", nome="Ruído marrom", f=_marrom),
}


def adicionar(mix, camada, vol=0.3, semente=0):
    """Soma a camada no mix (n,2) in-place."""
    if camada not in CAMADAS or vol <= 0 or mix.shape[0] == 0:
        return mix
    rng = np.random.default_rng(sum(map(ord, camada)) * 7919 + int(semente))  # estavel
    CAMADAS[camada]["f"](mix, float(vol), rng, mix.shape[0] / SR)
    return mix


def catalogo():
    return [dict(id=k, icone=v["icone"], nome=v["nome"]) for k, v in CAMADAS.items()]
