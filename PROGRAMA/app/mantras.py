# -*- coding: utf-8 -*-
"""
mantras.py - MANTRAS CANTADOS (sintese por formantes, offline, numpy).

Pedido do doug 10/11: na meditacao dos chakras, em vez de so falar, cantar cada
mantra bem longo ("LAAAAAMMMM", "OOOOMMMM"), com tigelas tibetanas por baixo.

Como funciona: uma "garganta" sintetica (soma de harmonicos, como as pregas
vocais) passa por "boca" que muda no tempo (formantes das vogais A, O, U e do
M fechado). Duas vozes levemente desafinadas dao corpo (coro), vibrato lento,
respiracao suave e um eco de templo. Nao e uma voz humana gravada: e um canto
sintetico calmo e constante, feito para meditacao.
"""
import math
import numpy as np

SR = 44100

# formantes (Hz, ganho dB, largura Hz) - valores classicos de voz masculina
VOGAIS = {
    "A": [(730, 0, 90), (1090, -5, 110), (2440, -18, 160)],
    "O": [(500, 0, 80), (840, -6, 100), (2400, -22, 160)],
    "U": [(330, 0, 70), (750, -10, 90), (2250, -26, 170)],
    "E": [(530, 0, 80), (1840, -9, 120), (2480, -16, 160)],
    "M": [(260, 0, 60), (1200, -30, 200), (2500, -40, 200)],   # boca fechada, som pelo nariz
}

# mantra -> sequencia (fonema, fracao do tempo); consoante inicial vira um ataque curto
MANTRAS = {
    "LAM": [("E", 0.05), ("A", 0.62), ("M", 0.33)],
    "VAM": [("U", 0.05), ("A", 0.62), ("M", 0.33)],
    "RAM": [("E", 0.04), ("A", 0.63), ("M", 0.33)],
    "YAM": [("E", 0.06), ("A", 0.61), ("M", 0.33)],
    "HAM": [("A", 0.67), ("M", 0.33)],
    "OM":  [("O", 0.62), ("M", 0.38)],
    "AUM": [("A", 0.30), ("U", 0.30), ("M", 0.40)],
    "AH":  [("A", 1.0)],
}

# nota de cada chakra (escala subindo, como nas meditacoes de chakras)
NOTAS = {"LAM": 130.81, "VAM": 146.83, "RAM": 164.81, "YAM": 174.61, "HAM": 196.00, "OM": 220.00, "AUM": 110.0, "AH": 246.94}


def _ganho_formantes(f, forms):
    g = np.zeros_like(f)
    for fc, db, bw in forms:
        g += (10 ** (db / 20.0)) / (1.0 + ((f - fc) / (bw / 2.0)) ** 2)
    return g


def cantar(mantra="OM", f0=None, dur=8.0, semente=1, vozes=2, feminino=False):
    """Um mantra cantado (n,2) float32, ~RMS 0.15, com entrada e saida suaves.
    07/12 (doug: voz masculina e feminina juntas quebram o transe): com feminino=True o canto sobe uma oitava e as
    vogais usam formantes de voz feminina (~17% mais altos), para combinar com a voz que narra a sessao."""
    mantra = (mantra or "OM").upper().strip()
    seq = MANTRAS.get(mantra, MANTRAS["OM"])
    f0 = float(f0 or NOTAS.get(mantra, 130.81)) * (2.0 if feminino else 1.0)
    fem = 1.17 if feminino else 1.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(semente)
    # trajetoria das vogais: fronteiras suaves (0,25 s) entre fonemas
    marcos, acc = [], 0.0
    for fon, fr in seq:
        marcos.append((acc, acc + fr * dur, fon)); acc += fr * dur
    out = np.zeros((n, 2), np.float32)
    passo = 2205   # atualiza a "boca" a cada 50 ms
    for v in range(vozes):
        desaf = 1.0 + (v - (vozes - 1) / 2) * 0.004          # coro: 0,4% de diferenca
        vib = 1 + 0.006 * np.sin(2 * np.pi * (4.6 + 0.3 * v) * t + v) * np.clip(t / 2.0, 0, 1)
        deriva = 1 + 0.002 * np.sin(2 * np.pi * 0.13 * t + 2 * v)
        fase = 2 * np.pi * np.cumsum(f0 * desaf * vib * deriva) / SR
        nh = int(4200 / f0)
        sinal = np.zeros(n)
        for i0 in range(0, n, passo):
            i1 = min(n, i0 + passo)
            tm = (i0 + i1) / 2 / SR
            # mistura das vogais vizinhas no instante tm
            pesos = []
            for a, b, fon in marcos:
                c = (a + b) / 2
                w = max(0.0, 1.0 - max(0.0, abs(tm - c) - (b - a) / 2) / 0.25)
                if w > 0:
                    pesos.append((w, fon))
            tot = sum(w for w, _ in pesos) or 1.0
            hs = np.arange(1, nh + 1)
            fh = hs * f0 * desaf
            g = sum(w / tot * _ganho_formantes(fh, [(fc * fem, db, bw * fem) for fc, db, bw in VOGAIS[fon]]) for w, fon in pesos)
            g = g / hs ** 0.6            # fonte glotal suave (menos aspera)
            ph = fase[i0:i1]
            sinal[i0:i1] = (g[:, None] * np.sin(hs[:, None] * ph[None, :])).sum(axis=0)
        # respiracao (sopro) bem leve
        sopro = rng.standard_normal(n) * 0.01
        sinal = sinal + np.convolve(sopro, np.ones(30) / 30, mode="same")
        pan = 0.5 + (v - (vozes - 1) / 2) * 0.3
        out[:, 0] += (sinal * (1 - pan) * 1.4).astype(np.float32)
        out[:, 1] += (sinal * pan * 1.4).astype(np.float32)
    # envelope: entra devagar, segura, sai devagar
    env = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (dur - t) / 1.6)
    env = np.clip(env, 0, 1) ** 1.3
    out *= env[:, None].astype(np.float32)
    rms = float(np.sqrt(np.mean(out ** 2))) + 1e-9
    out *= np.float32(0.15 / rms)
    return out


def sequencia(mantras, repeticoes=3, dur=8.0, pausa=1.5, eco=0.55, feminino=False):
    """Varios mantras seguidos (ex.: os 7 chakras), cada um repetido, com eco de templo."""
    import audio_freq as AF
    partes = []
    sil = np.zeros((int(pausa * SR), 2), np.float32)
    for k, m in enumerate(mantras):
        for r in range(repeticoes):
            partes.append(cantar(m, dur=dur, semente=k * 10 + r, feminino=feminino)); partes.append(sil)
    x = np.concatenate(partes) if partes else np.zeros((SR, 2), np.float32)
    return AF.reverb_suave(x, eco, cauda_s=3.2) if eco > 0 else x
