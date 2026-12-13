# -*- coding: utf-8 -*-
"""
icone_hipnolab.py - desenha o ICONE do HIPNO-LAB (15/11): espiral hipnotica no
centro + mandala de petalas + simetria de caleidoscopio, no degrade neon do
programa (ciano -> violeta -> magenta) sobre um disco escuro.
Cada tamanho e desenhado separado (16, 20, 24, 32, 40, 48, 64, 128, 256): nos
pequenos os tracos ficam mais grossos e somem os detalhes finos, para continuar
nitido na barra de tarefas.
Uso: python ferramentas/icone_hipnolab.py <variante A|B|C> <pasta_saida>
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFilter

CORES = [(46, 242, 255), (139, 92, 246), (255, 62, 201), (46, 242, 255)]


def cor_angulo(a, alfa=255):
    """degrade conico ciano -> violeta -> magenta -> ciano."""
    f = (a / (2 * math.pi)) % 1.0 * 3
    i = int(f)
    t = f - i
    c0, c1 = CORES[i], CORES[i + 1]
    return tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3)) + (alfa,)


def _petala(cx, cy, ang, r0, r1, larg, n=24):
    """petala em lente entre r0 e r1, largura maxima 'larg' (em raio)."""
    pts = []
    for s in (1, -1):
        rng = range(n + 1) if s == 1 else range(n, -1, -1)
        for k in rng:
            u = k / n
            r = r0 + (r1 - r0) * u
            w = larg * math.sin(math.pi * u) ** 0.9 * s
            a = ang + w / max(r, 1e-6)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def desenhar(variante, tam):
    S = 8
    N = tam * S
    c = N / 2
    R = N * 0.48
    pequeno = tam <= 24
    medio = tam <= 48
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    # disco escuro com leve brilho no centro
    fundo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    df = ImageDraw.Draw(fundo)
    for k in range(40, 0, -1):
        r = R * k / 40
        v = 1 - k / 40
        df.ellipse([c - r, c - r, c + r, c + r], fill=(int(5 + 22 * v), int(4 + 12 * v), int(13 + 40 * v), 255))
    img.alpha_composite(fundo)
    tinta = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(tinta)
    # anel externo em degrade conico
    largura_anel = R * (0.11 if pequeno else 0.07 if medio else 0.05)
    passos = 360
    for k in range(passos):
        a0 = 2 * math.pi * k / passos
        a1 = 2 * math.pi * (k + 1.4) / passos
        d.arc([c - R + largura_anel / 2, c - R + largura_anel / 2, c + R - largura_anel / 2, c + R - largura_anel / 2],
              math.degrees(a0), math.degrees(a1), fill=cor_angulo(a0), width=max(1, int(largura_anel)))
    # mandala / caleidoscopio
    if variante == "A":
        n_pet = 8
        for k in range(n_pet):
            a = 2 * math.pi * k / n_pet - math.pi / 2
            d.polygon(_petala(c, c, a, R * 0.30, R * 0.84, R * (0.17 if pequeno else 0.15)), fill=cor_angulo(a, 235))
            if not medio:   # petala interna (camada 2 da mandala)
                a2 = a + math.pi / n_pet
                d.polygon(_petala(c, c, a2, R * 0.34, R * 0.66, R * 0.08), fill=cor_angulo(a2 + 1.0, 200))
    elif variante == "B":
        n_pet = 12 if not pequeno else 8
        for k in range(n_pet):
            a = 2 * math.pi * k / n_pet - math.pi / 2
            d.polygon(_petala(c, c, a, R * 0.32, R * 0.86, R * (0.13 if pequeno else 0.085)), fill=cor_angulo(a, 230))
        if not pequeno:   # hexagrama do caleidoscopio
            for rot in (0, math.pi / 3):
                p = [(c + R * 0.62 * math.cos(rot + 2 * math.pi * i / 3 - math.pi / 2),
                      c + R * 0.62 * math.sin(rot + 2 * math.pi * i / 3 - math.pi / 2)) for i in range(3)]
                d.line(p + [p[0]], fill=(255, 255, 255, 150), width=max(1, int(R * 0.025)), joint="curve")
    else:   # C: vortice de bracos espirais (caleidoscopio girando)
        n_br = 6
        for k in range(n_br):
            base = 2 * math.pi * k / n_br
            pts = []
            for i in range(80):
                u = i / 79
                r = R * (0.22 + 0.62 * u)
                a = base + 2.2 * u
                pts.append((c + r * math.cos(a), c + r * math.sin(a)))
            d.line(pts, fill=cor_angulo(base, 240), width=max(1, int(R * (0.13 if pequeno else 0.08))), joint="curve")
    # disco interno escuro: separa a espiral das petalas (fica nitida no pequeno)
    ri = R * (0.36 if variante != "C" else 0.29)
    d.ellipse([c - ri, c - ri, c + ri, c + ri], fill=(8, 6, 22, 255))
    for k in range(120):
        a0 = 2 * math.pi * k / 120
        d.arc([c - ri, c - ri, c + ri, c + ri], math.degrees(a0), math.degrees(a0) + 4,
              fill=cor_angulo(a0 + math.pi), width=max(1, int(R * (0.04 if pequeno else 0.022))))
    # espiral hipnotica no centro (dupla, branco -> ciano)
    voltas = 1.6 if pequeno else 2.3
    r_max = R * (0.30 if variante != "C" else 0.24)
    lw = max(1, int(R * (0.075 if pequeno else 0.05 if medio else 0.04)))
    for braco in (0, math.pi):
        pts = []
        for i in range(200):
            u = i / 199
            th = u * voltas * 2 * math.pi
            r = r_max * u
            pts.append((c + r * math.cos(th + braco), c + r * math.sin(th + braco)))
        for i in range(len(pts) - 1):
            u = i / (len(pts) - 1)
            col = (int(255 - 209 * u), int(255 - 13 * u), 255, 255)
            d.line([pts[i], pts[i + 1]], fill=col, width=lw)
    # ponto central
    rp = R * (0.07 if pequeno else 0.05)
    d.ellipse([c - rp, c - rp, c + rp, c + rp], fill=(255, 255, 255, 255))
    # brilho neon
    brilho = tinta.filter(ImageFilter.GaussianBlur(N * 0.012))
    img.alpha_composite(Image.blend(Image.new("RGBA", (N, N), (0, 0, 0, 0)), brilho, 0.8))
    img.alpha_composite(tinta)
    # recorta no circulo (antisserrilhado pelo superamostragem)
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).ellipse([c - R - 1, c - R - 1, c + R + 1, c + R + 1], fill=255)
    img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (N, N), 0), mask))
    return img.resize((tam, tam), Image.LANCZOS)


TAMANHOS = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def salvar(variante, pasta):
    os.makedirs(pasta, exist_ok=True)
    imgs = {t: desenhar(variante, t) for t in TAMANHOS}
    ico = os.path.join(pasta, "icone.ico")
    imgs[256].save(ico, format="ICO", sizes=[(t, t) for t in TAMANHOS],
                   append_images=[imgs[t] for t in TAMANHOS if t != 256])
    imgs[256].save(os.path.join(pasta, "icone.png"))
    desenhar(variante, 512).save(os.path.join(pasta, "icone_512.png"))
    return imgs


def folha(saida):
    """prova: as variantes em 256/64/32/24/16 (e ampliadas 4x), fundo escuro e claro."""
    vs = "ABC"
    f = Image.new("RGB", (len(vs) * 700 + 20, 2 * 330 + 20), (24, 22, 40))
    dr = ImageDraw.Draw(f)
    for i, v in enumerate(vs):
        for j, fundo in enumerate([(12, 10, 26), (236, 236, 240)]):
            x0, y0 = 10 + i * 700, 10 + j * 330
            dr.rectangle([x0, y0, x0 + 690, y0 + 320], fill=fundo)
            dr.text((x0 + 8, y0 + 4), "Variante " + v, fill=(130, 130, 150))
            im = desenhar(v, 256); f.paste(im, (x0 + 10, y0 + 40), im)
            x = x0 + 290
            for t in (64, 32, 24, 16):
                im = desenhar(v, t); f.paste(im, (x, y0 + 40), im)
                big = im.resize((t * 4 if t < 64 else 64, t * 4 if t < 64 else 64), Image.NEAREST)
                f.paste(big, (x, y0 + 130), big)
                x += max(70, big.size[0] + 12)
    f.save(saida)


if __name__ == "__main__":
    if sys.argv[1] == "folha":
        folha(sys.argv[2])
    else:
        salvar(sys.argv[1], sys.argv[2])
