# -*- coding: utf-8 -*-
"""
geradores_imagem.py - Criacao de IMAGENS de foco em alta resolucao (numpy/PIL,
offline, sem modelo externo). Cada gerador recebe paleta, semente e
complexidade e devolve uma imagem PIL RGB.

Geradores: fractal Julia, fractal Mandelbrot (zoom), Flor da Vida, Filotaxia
(girassol de Fibonacci), Plasma, Espiral, Tunel, Mandala classica e
Caleidoscopio do seu padrao.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import telas_transe as TT
import engine_mandala as E

GERADORES = {
    "julia":       "❄ Fractal Julia",
    "mandelbrot":  "🐚 Fractal Mandelbrot",
    "flor_vida":   "🌼 Flor da Vida",
    "filotaxia":   "🌻 Girassol de Fibonacci",
    "plasma":      "🌈 Plasma",
    "espiral":     "🌀 Espiral",
    "tunel":       "🌌 Túnel",
    "mandala":     "🌸 Mandala clássica",
    "caleidoscopio": "💠 Caleidoscópio do padrão",
}

RESOLUCOES = {"HD 1280x720": (1280, 720), "Full HD 1920x1080": (1920, 1080),
              "Quadrada 2048": (2048, 2048), "4K 3840x2160": (3840, 2160),
              "Celular 1080x1920": (1080, 1920)}


def _fractal(w, h, lut, semente, complexidade, tipo):
    rng = np.random.default_rng(semente)
    it_max = int(40 + 40 * complexidade)
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    s = 1.6 / min(w, h) * 2
    if tipo == "julia":
        ang = rng.uniform(0, 2 * np.pi)
        c = 0.7885 * complex(math.cos(ang), math.sin(ang))
        z = (x - w / 2) * s + 1j * (y - h / 2) * s
        cc = np.full(z.shape, c)
    else:
        alvos = [(-0.743643887, 0.131825904), (-0.1011, 0.9563), (-1.25066, 0.02012), (-0.7453, 0.1127)]
        ax, ay = alvos[int(rng.integers(0, len(alvos)))]
        zoom = 10 ** (1 + 2.5 * complexidade)
        cc = (ax + (x - w / 2) * s / zoom) + 1j * (ay + (y - h / 2) * s / zoom)
        z = np.zeros_like(cc)
    n = np.zeros(z.shape, np.float64)
    vivo = np.ones(z.shape, bool)
    for k in range(it_max):
        z[vivo] = z[vivo] ** 2 + cc[vivo]
        esc = vivo & (np.abs(z) > 4)
        n[esc] = k + 1 - np.log2(np.log(np.abs(z[esc]) + 1e-9) + 1e-9)
        vivo &= ~esc
        if not vivo.any():
            break
    v = np.where(vivo, 0, n / it_max)
    cor = TT._colorir((v * 3.0 + rng.uniform()).astype(np.float32), lut).astype(np.float32)
    luz = np.where(vivo, 0.05, np.clip(0.25 + v * 2.5, 0, 1.2))
    return Image.fromarray(np.clip(cor * luz[..., None], 0, 255).astype(np.uint8))


def _flor_vida(w, h, lut, semente, complexidade):
    img = Image.new("RGB", (w, h), (3, 3, 10))
    d = ImageDraw.Draw(img)
    cx, cy = w / 2, h / 2
    R = min(w, h) * 0.11
    aneis = 2 + int(complexidade * 3)
    centros = {(0.0, 0.0)}
    for _ in range(aneis):
        novos = set()
        for (px, py) in centros:
            for k in range(6):
                a = k * math.pi / 3
                novos.add((round(px + math.cos(a), 6), round(py + math.sin(a), 6)))
        centros |= novos
    lw = max(2, min(w, h) // 360)
    for i, (px, py) in enumerate(sorted(centros, key=lambda p: p[0] ** 2 + p[1] ** 2)):
        dist = math.hypot(px, py)
        if dist > aneis + 0.01:
            continue
        c = lut[int((dist * 40 + semente * 13) % 256)]
        x, y = cx + px * R, cy + py * R
        d.ellipse([x - R, y - R, x + R, y + R], outline=tuple(int(v) for v in c), width=lw)
    d.ellipse([cx - R * (aneis + 1), cy - R * (aneis + 1), cx + R * (aneis + 1), cy + R * (aneis + 1)],
              outline=tuple(int(v) for v in lut[200]), width=lw * 2)
    return Image.blend(img, img.filter(ImageFilter.GaussianBlur(max(3, w // 300))), 0.45)


def _filotaxia(w, h, lut, semente, complexidade):
    img = Image.new("RGB", (w, h), (3, 3, 10))
    d = ImageDraw.Draw(img)
    n = int(600 + 2400 * complexidade)
    ouro = math.pi * (3 - math.sqrt(5))
    cx, cy = w / 2, h / 2
    esc = min(w, h) * 0.47 / math.sqrt(n)
    for k in range(n):
        r = esc * math.sqrt(k)
        a = k * ouro + semente
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        tam = max(1.5, esc * 0.42 * (0.6 + 0.4 * k / n))
        c = lut[int((k * 0.37 + semente * 20) % 256)]
        d.ellipse([x - tam, y - tam, x + tam, y + tam], fill=tuple(int(v) for v in c))
    return Image.blend(img, img.filter(ImageFilter.GaussianBlur(max(3, w // 260))), 0.4)


def gerar(gerador, paleta="", semente=1, complexidade=0.5, resolucao="Full HD 1920x1080",
          estilo_mandala=None, padrao="", simetria=8):
    w, h = RESOLUCOES.get(resolucao, (1920, 1080))
    semente = int(semente)
    complexidade = max(0.0, min(1.0, float(complexidade)))
    lut = TT.lut_paleta(paleta, (semente % 97) / 97.0)
    if gerador in ("julia", "mandelbrot"):
        return _fractal(w, h, lut, semente, complexidade, gerador)
    if gerador == "flor_vida":
        return _flor_vida(w, h, lut, semente, complexidade)
    if gerador == "filotaxia":
        return _filotaxia(w, h, lut, semente, complexidade)
    sessao = {"mandala": {"estilo": estilo_mandala or E.ESTILOS_NOMES[semente % len(E.ESTILOS_NOMES)],
                          "paleta": paleta, "fundo": E.FUNDOS_NOMES[1 + semente % (len(E.FUNDOS_NOMES) - 1)],
                          "respiracao": "off"},
              "visual": {"camada": gerador if gerador in TT.CAMADAS else "plasma", "paleta": paleta,
                         "padrao": padrao, "simetria": simetria, "vinheta": 0.4,
                         "respiracao_guia": False, "texto_estilo": "off"}}
    comp = TT.Compositor(sessao, w, h)
    return comp.quadro(semente * 1.37 + complexidade * 5, com_texto=False)
