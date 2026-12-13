# -*- coding: utf-8 -*-
"""
telas_transe.py - Compositor das TELAS DE TRANSE (preview ao vivo e video).

Camadas visuais (numpy, rapidas, deterministicas pelo tempo t -> servem para
render em varios nucleos):
  mandala       motor classico (46 estilos, 30 paletas, 31 fundos)
  espiral       espiral hipnotica logaritmica
  tunel         tunel infinito
  plasma        plasma psicodelico
  ondas         ondas radiais pulsando
  estrelas      viagem pelas estrelas (warp)
  pendulo       pendulo de luz
  caleidoscopio padrao proprio (desenho/imagem) espelhado em N gomos

Sobreposicoes: imagem de foco, 2a camada (mistura "tela"), pulso de luz na
batida da dose (CUIDADO fotossensivel, limitado), guia de respiracao, vinheta,
frase falada em texto neon.
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import engine_mandala as E

CAMADAS = {
    "mandala":       "🌸 Mandala clássica",
    "espiral":       "🌀 Espiral hipnótica",
    "tunel":         "🌌 Túnel infinito",
    "plasma":        "🌈 Plasma psicodélico",
    "ondas":         "🎯 Ondas radiais",
    "estrelas":      "✨ Viagem estelar",
    "pendulo":       "🔮 Pêndulo de luz",
    "caleidoscopio": "💠 Caleidoscópio do seu padrão",
}
TEXTO_ESTILOS = ["neon", "suave", "off"]

VISUAL_PADRAO = {
    "camada": "mandala",
    "camada2": "off",
    "mistura2": 0.45,
    "paleta": "",            # vazio = usa a paleta da mandala
    "velocidade": 1.0,
    "padrao": "",            # imagem usada pelo caleidoscopio
    "simetria": 8,
    "pulso_luz": 0.0,        # 0..0.3 (fotossensivel: deixe 0 se tiver epilepsia)
    "respiracao_guia": True,
    "vinheta": 0.5,
    "texto_estilo": "neon",
    "brilho": 1.0,
    # efeitos de transe (0 = desligado, 1 = forte). Pedido do doug 10/11:
    # movimento, angulos cruzados, distorcoes suaves, pulso de cor.
    "efeito_rotacao": 0.0,     # giro lento da tela toda
    "efeito_zoom": 0.0,        # zoom que respira (entra e sai)
    "efeito_ondulacao": 0.0,   # ondas suaves que deformam a imagem
    "efeito_redemoinho": 0.0,  # torcao no centro (puxa para dentro)
    "efeito_cruzamento": 0.0,  # copia girando ao contrario, cruzando
    "efeito_cor": 0.0,         # pulso de cor (matiz gira)
    "efeito_ritmo": "respiracao",  # respiracao | batida | livre
}
EFEITOS = {
    "efeito_rotacao": "🔄 Giro lento", "efeito_zoom": "🔍 Zoom que respira", "efeito_ondulacao": "🌊 Ondulação suave",
    "efeito_redemoinho": "🌀 Redemoinho", "efeito_cruzamento": "✖ Giros cruzados", "efeito_cor": "🎨 Pulso de cor",
}

_RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fonte(tam):
    for cam in ["C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(cam):
            try:
                return ImageFont.truetype(cam, tam)
            except Exception:
                pass
    return ImageFont.load_default()


def resolver_caminho(c):
    """Caminho relativo a pasta do programa -> absoluto."""
    if not c:
        return ""
    if os.path.isabs(c):
        return c
    return os.path.join(_RAIZ, c)


# ------------------------------------------------------------- cores (LUT)
def lut_paleta(nome_paleta, desloc=0.0):
    """Tabela 256x3 uint8 com o degrade da paleta (None = arco-iris)."""
    pal = E.PALETAS.get(nome_paleta) if nome_paleta else None
    if pal is None:
        hues = [(desloc * 360 + k * 60) % 360 for k in range(7)]
    else:
        hues = [(h + desloc * 40) % 360 for h in list(pal) + [pal[0]]]
    import colorsys
    pts = []
    for k, h in enumerate(hues):
        luz = 0.18 if k % 2 else 0.55
        r, g, b = colorsys.hls_to_rgb(h / 360.0, luz, 0.95)
        pts.append((r, g, b))
    pts = np.array(pts)
    x = np.linspace(0, len(pts) - 1, 256)
    lut = np.stack([np.interp(x, np.arange(len(pts)), pts[:, c]) for c in range(3)], axis=1)
    return (lut * 255).astype(np.uint8)


class _Grade:
    """Coordenadas polares cacheadas por resolucao."""
    _cache = {}

    @classmethod
    def de(cls, w, h):
        k = (w, h)
        if k not in cls._cache:
            y, x = np.mgrid[0:h, 0:w].astype(np.float32)
            s = min(w, h) / 2.0
            x = (x - w / 2.0) / s
            y = (y - h / 2.0) / s
            r = np.sqrt(x * x + y * y)
            th = np.arctan2(y, x)
            if len(cls._cache) >= 4:   # ate 4 resolucoes (efeitos usam a metade)
                cls._cache.pop(next(iter(cls._cache)))
            cls._cache[k] = (x, y, r, th)
        return cls._cache[k]


def _colorir(v, lut):
    idx = (v * 255.0).astype(np.int32) & 255
    return np.take(lut, idx, axis=0)


# ------------------------------------------------------------- camadas numpy
def _espiral(w, h, t, lut, cfg):
    x, y, r, th = _Grade.de(w, h)
    bracos = 4
    fase = bracos * th - 7.0 * np.log(r + 0.03) + t * 2.2
    v = 0.5 + 0.5 * np.tanh(3.0 * np.sin(fase))
    cor = _colorir(v * 0.55 + r * 0.25 + t * 0.03, lut).astype(np.float32)
    luz = (0.35 + 0.65 * v) * np.clip(1.25 - r * 0.35, 0.2, 1.2)
    return cor * luz[..., None]


def _tunel(w, h, t, lut, cfg):
    x, y, r, th = _Grade.de(w, h)
    u = 0.6 / (r + 0.06) + t * 1.4
    vt = th / np.pi * 6 + t * 0.25
    xadrez = np.sin(2 * np.pi * u) * np.sin(np.pi * vt)
    v = 0.5 + 0.5 * np.tanh(2.5 * xadrez)
    cor = _colorir(u * 0.08 + v * 0.3, lut).astype(np.float32)
    nevoa = np.clip(r * 1.4, 0, 1) ** 0.8
    brilho_centro = np.exp(-r * 9) * 1.6
    luz = (0.25 + 0.75 * v) * nevoa + brilho_centro
    return cor * luz[..., None]


def _plasma(w, h, t, lut, cfg):
    x, y, r, th = _Grade.de(w, h)
    v = (np.sin(x * 3.1 + t) + np.sin(y * 2.7 - t * 1.3) +
         np.sin((x + y) * 2.2 + t * 0.7) + np.sin(r * 6.0 - t * 1.9)) / 8.0 + 0.5
    cor = _colorir(v + t * 0.02, lut).astype(np.float32)
    return cor * (0.55 + 0.6 * v)[..., None]


def _ondas(w, h, t, lut, cfg):
    x, y, r, th = _Grade.de(w, h)
    v = np.sin(r * 26 - t * 4.0 + 0.6 * np.sin(th * 6 + t))
    v = 0.5 + 0.5 * np.tanh(2.0 * v)
    cor = _colorir(r * 0.4 + t * 0.04, lut).astype(np.float32)
    luz = v * np.exp(-r * 0.7) + 0.08
    return cor * luz[..., None]


def _estrelas(w, h, t, lut, cfg):
    img = Image.new("RGB", (w, h), (2, 2, 8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(42)
    n = 420
    ang = rng.uniform(0, 2 * np.pi, n)
    vel = rng.uniform(0.08, 0.25, n)
    off = rng.uniform(0, 1, n)
    hue = rng.integers(0, 256, n)
    R = math.hypot(w, h) / 2
    prog = np.mod(t * vel + off, 1.0)
    rad = (prog ** 2.2) * R
    cx, cy = w / 2, h / 2
    for k in range(n):
        rr = rad[k]
        x0 = cx + math.cos(ang[k]) * rr
        y0 = cy + math.sin(ang[k]) * rr
        x1 = cx + math.cos(ang[k]) * rr * 0.92
        y1 = cy + math.sin(ang[k]) * rr * 0.92
        c = lut[hue[k]]
        a = min(1.0, prog[k] * 2.0)
        col = tuple(int(min(255, cc * a + 120 * a)) for cc in c)
        d.line([(x1, y1), (x0, y0)], fill=col, width=max(1, int(1 + prog[k] * 3 * w / 1280)))
    img = Image.blend(img, img.filter(ImageFilter.GaussianBlur(max(2, w // 400))), 0.5)
    return np.asarray(img, dtype=np.float32) * 1.3


def _pendulo(w, h, t, lut, cfg):
    img = Image.new("RGB", (w, h), (3, 3, 10))
    d = ImageDraw.Draw(img)
    cx, top = w / 2, h * 0.08
    L = h * 0.62
    for k in range(18, -1, -1):
        tk = t - k * 0.035
        ang = 0.55 * math.sin(tk * 1.25)
        x = cx + math.sin(ang) * L
        y = top + math.cos(ang) * L
        a = (1 - k / 19.0) ** 2
        c = lut[int((tk * 30) % 256)]
        raio = h * 0.045 * (1 if k == 0 else 0.85)
        col = tuple(int(cc * a) for cc in c)
        if k == 0:
            d.line([(cx, top), (x, y)], fill=(90, 90, 120), width=max(1, w // 640))
        d.ellipse([x - raio, y - raio, x + raio, y + raio], fill=col)
    img = Image.blend(img, img.filter(ImageFilter.GaussianBlur(max(4, w // 120))), 0.6)
    return np.asarray(img, dtype=np.float32) * 1.6


class _Caleido:
    def __init__(self, caminho):
        self.src = None
        cam = resolver_caminho(caminho)
        if cam and os.path.exists(cam):
            try:
                im = Image.open(cam).convert("RGB")
                im.thumbnail((1024, 1024))
                self.src = np.asarray(im, dtype=np.float32)
            except Exception:
                self.src = None

    def render(self, w, h, t, lut, cfg):
        """Caleidoscopio ABERTO (pedido do doug 10/11): o padrao e espelhado ate as
        bordas e continua alem delas (espelho infinito), sem circulo fechado."""
        x, y, r, th = _Grade.de(w, h)
        n = max(3, int(cfg.get("simetria", 8)))
        seg = 2 * np.pi / n
        a = np.mod(th + t * 0.25, seg)
        a = np.where(a > seg / 2, seg - a, a)
        zoom = 0.75 + 0.12 * math.sin(t * 0.5)
        R = r * zoom + t * 0.04
        px, py = np.cos(a) * R, np.sin(a) * R
        dobra = lambda u: 1.0 - np.abs(np.mod(u + 1.0, 4.0) - 2.0)   # espelho infinito em [-1, 1]
        px, py = dobra(px), dobra(py)
        if self.src is None:
            v = np.sin(px * 9 + t) * np.cos(py * 9 - t * 0.7) * 0.5 + 0.5
            return _colorir(v * 0.6 + R * 0.2 + t * 0.03, lut).astype(np.float32) * (0.45 + 0.75 * v)[..., None]
        hs, ws = self.src.shape[:2]
        sx = (px * 0.5 + 0.5) * (ws - 1)
        sy = (py * 0.5 + 0.5) * (hs - 1)
        return self.src[sy.astype(np.int32), sx.astype(np.int32)]


def _mandala(w, h, t, cfg_m):
    pal = E.PALETAS.get(cfg_m.get("paleta"))
    est = E.ESTILOS_MAP.get(cfg_m.get("estilo"), E.ESTILOS[0][1])
    fun = E.FUNDOS_MAP.get(cfg_m.get("fundo"))
    # revisao 15/11: padrao GERADO/SALVO pela galeria vem com a configuracao inteira
    if isinstance(cfg_m.get("estilo_cfg"), dict) and cfg_m["estilo_cfg"].get("kind"):
        est = cfg_m["estilo_cfg"]
    if isinstance(cfg_m.get("fundo_cfg"), dict) and cfg_m["fundo_cfg"].get("kind"):
        fun = cfg_m["fundo_cfg"]
    if est.get("receita"):          # 07/12 manual: profundidade 3D e movimento reduzido/estatico
        est = dict(est, inclinacao=float(cfg_m.get("inclinacao", 0) or 0), movimento=cfg_m.get("movimento", "normal") or "normal")
    try:
        return E.montar_quadro(t, w, h, pal, est, fun)
    except Exception:   # configuracao estragada (sessao editada a mao): volta ao padrao do catalogo
        return E.montar_quadro(t, w, h, pal, E.ESTILOS_MAP.get(cfg_m.get("estilo"), E.ESTILOS[0][1]),
                               E.FUNDOS_MAP.get(cfg_m.get("fundo")))


def _para_pil(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ------------------------------------------------------------- compositor
class Compositor:
    """Monta o quadro. Camadas procedurais (campos suaves) sao calculadas em
    resolucao interna menor (metade em 1080p+) e ampliadas com LANCZOS; a
    mandala, o texto e a respiracao sao desenhados na resolucao final.
    Misturas em C (PIL ImageChops) - medido 10/11: 4x mais rapido que numpy."""

    def __init__(self, sessao, w, h, segs=None, dur_total=None):
        from PIL import ImageChops, ImageEnhance
        self._chops, self._enh = ImageChops, ImageEnhance
        self.w, self.h = int(w), int(h)
        esc = 2 if self.w >= 1600 else 1
        self.wi, self.hi = max(2, self.w // esc), max(2, self.h // esc)
        self.vis = dict(VISUAL_PADRAO, **(sessao.get("visual") or {}))
        self.mand = dict(sessao.get("mandala") or {})
        self.nome_pal = self.vis.get("paleta") or self.mand.get("paleta") or ""
        self.cal = _Caleido(self.vis.get("padrao", ""))
        self.segs = segs or []
        self.resp = self.mand.get("respiracao", "off")
        self.vel = float(self.vis.get("velocidade", 1.0)) * float(self.mand.get("velocidade", 1.0) or 1.0)
        self.foco = self._carregar_foco(sessao.get("imagem_foco", ""),
                                        float(sessao.get("imagem_opacidade", 0.25)))
        self.fnt = _fonte(max(18, self.w // 26))
        self.pulso = max(0.0, min(0.3, float(self.vis.get("pulso_luz", 0.0))))
        self.efx = {k: max(0.0, min(1.0, float(self.vis.get(k, 0) or 0))) for k in EFEITOS}
        self.ritmo = self.vis.get("efeito_ritmo", "respiracao")
        self._fase = None
        if self.pulso > 0 or (self.ritmo == "batida" and any(v > 0 for v in self.efx.values())):
            import audio_freq as AF
            import exportar_video as EV
            # Revisao 10/11: usa a duracao REAL do audio (a mesma em que a curva da
            # dose foi esticada). Antes usava a estimada: o pulso saia de sincronia
            # com a batida e congelava no fim das sessoes longas.
            dur = float(dur_total) if dur_total else max(10.0, EV._linha_do_tempo(sessao)[1])
            tk, bk = AF.curva_batida(sessao.get("frequencia", {}), dur)
            grade = np.arange(0, dur + 600, 0.01)
            b = np.interp(grade, tk, bk)
            self._fase = (grade, np.cumsum(b) * 0.01)
        self._vinheta = None

    def _carregar_foco(self, caminho, opac):
        cam = resolver_caminho(caminho)
        if not cam or not os.path.exists(cam) or opac <= 0:
            return None
        try:
            img = Image.open(cam).convert("RGB")
        except Exception:
            return None
        w, h = self.w, self.h
        ir, tr = img.width / img.height, w / h
        nw, nh = (int(h * ir), h) if ir > tr else (w, int(w / ir))
        img = img.resize((max(1, nw), max(1, nh))).crop(((nw - w) // 2, (nh - h) // 2,
                                                          (nw - w) // 2 + w, (nh - h) // 2 + h))
        img = img.filter(ImageFilter.GaussianBlur(2))
        return self._enh.Brightness(img).enhance(max(0.0, min(1.0, opac)) * 0.9)

    def _camada(self, nome, t, lut):
        """Camada como PIL RGB na resolucao FINAL."""
        w, h = self.w, self.h
        if nome == "mandala":
            # 07/12: a Paleta escolhida na tela (visual.paleta) vale tambem para a mandala; antes ela ficava
            # sempre com a paleta guardada em mandala.paleta e a escolha da tela so mudava os outros efeitos
            return _mandala(w, h, t * 1.6, dict(self.mand, paleta=self.nome_pal) if self.nome_pal else self.mand)
        wi, hi = self.wi, self.hi
        if nome == "caleidoscopio":
            arr = self.cal.render(wi, hi, t, lut, self.vis)
        else:
            f = {"espiral": _espiral, "tunel": _tunel, "plasma": _plasma, "ondas": _ondas,
                 "estrelas": _estrelas, "pendulo": _pendulo}.get(nome)
            arr = f(wi, hi, t, lut, self.vis) if f else np.zeros((hi, wi, 3), np.float32)
        img = _para_pil(arr)
        if (wi, hi) != (w, h):
            img = img.resize((w, h), Image.LANCZOS)
        return img

    def _vinh(self):
        if self._vinheta is None:
            x, y, r, th = _Grade.de(self.w, self.h)
            k = float(self.vis.get("vinheta", 0.5))
            v = np.clip(1.0 - k * np.clip(r - 0.6, 0, None) ** 1.5, 0.0, 1.0)
            self._vinheta = Image.fromarray((v * 255).astype(np.uint8), "L").convert("RGB")
        return self._vinheta

    def frase_em(self, ts):
        for sg in self.segs:
            if sg["ini"] <= ts < sg["ini"] + sg["dur"]:
                dentro = ts - sg["ini"]
                a = min(1.0, dentro / 1.2, (sg["dur"] - dentro) / 1.2)
                return sg["texto"], max(0.0, a)
        return "", 0.0

    def quadro(self, ts, com_texto=True):
        """Quadro RGB (PIL) no tempo ts (segundos)."""
        C = self._chops
        t = ts * self.vel
        lut = lut_paleta(self.nome_pal, t * 0.01)
        cam1 = self.vis.get("camada", "mandala")
        img = self._camada(cam1, t, lut)
        c2 = self.vis.get("camada2", "off")
        if c2 and c2 != "off" and c2 != cam1:
            outra = self._camada(c2, t * 0.8 + 3.0, lut)
            m = max(0.0, min(1.0, float(self.vis.get("mistura2", 0.45))))
            img = C.screen(img, self._enh.Brightness(outra).enhance(m))
        if self.foco is not None:
            img = C.screen(img, self.foco)
        if any(v > 0 for v in self.efx.values()):
            img = self._efeitos(img, ts, t)
        fator = float(self.vis.get("brilho", 1.0))
        if self._fase is not None:
            fase = float(np.interp(ts, self._fase[0], self._fase[1]))
            fator *= 1.0 + self.pulso * math.sin(2 * math.pi * fase)
        if abs(fator - 1.0) > 1e-3:
            img = self._enh.Brightness(img).enhance(fator)
        if float(self.vis.get("vinheta", 0.5)) > 0:
            img = C.multiply(img, self._vinh())
        if self.vis.get("respiracao_guia", True) and self.resp != "off":
            img = self._respiracao(img, ts)
        if com_texto and self.vis.get("texto_estilo", "neon") != "off":
            texto, alpha = self.frase_em(ts)
            if texto and alpha > 0.02:
                img = self._texto(img, texto, alpha)
        return img

    def _onda_ritmo(self, ts, t):
        """0..1 suave no ritmo escolhido (respiracao, batida/8 ou livre)."""
        if self.ritmo == "batida" and self._fase is not None:
            fase = float(np.interp(ts, self._fase[0], self._fase[1])) / 8.0  # 1/8 da batida (seguro)
            return 0.5 + 0.5 * math.sin(2 * math.pi * fase)
        if self.ritmo == "respiracao" and self.resp != "off":
            v, _ = E.fase_respiracao(ts, self.resp)
            if v is not None:
                return float(v)
        return 0.5 + 0.5 * math.sin(t * 0.6)

    def _efeitos(self, img, ts, t):
        """Distorcoes geometricas numa so passada (um remapeamento) + giros
        cruzados + pulso de cor. Bordas espelhadas: nunca aparece canto preto."""
        e = self.efx
        w, h = self.w, self.h
        # mapas de deformacao calculados na METADE da resolucao e ampliados
        # (bilinear): 4x menos conta, sem diferenca visivel (campos suaves)
        wm, hm = max(2, w // 2), max(2, h // 2)
        x, y, r, th = _Grade.de(wm, hm)
        s = min(w, h) / 2.0
        onda = self._onda_ritmo(ts, t)
        arr = np.asarray(img, dtype=np.uint8)
        plano = arr.reshape(-1, 3)

        def amostrar(rot_sinal):
            ang = th + rot_sinal * e["efeito_rotacao"] * t * 0.12
            if e["efeito_redemoinho"] > 0:
                ang = ang + e["efeito_redemoinho"] * 1.6 * np.exp(-r * 1.3) * math.sin(t * 0.35)
            rr = r
            if e["efeito_zoom"] > 0:
                rr = rr * (1.0 - e["efeito_zoom"] * 0.16 * (onda - 0.5) * 2)
            if e["efeito_ondulacao"] > 0:
                rr = rr + e["efeito_ondulacao"] * 0.035 * np.sin(r * 14 - t * 1.8)
            xs = rr * np.cos(ang) * s + w / 2.0
            ys = rr * np.sin(ang) * s + h / 2.0
            if e["efeito_ondulacao"] > 0:
                xs = xs + e["efeito_ondulacao"] * 0.012 * s * np.sin(y * 5 + t * 1.1)
                ys = ys + e["efeito_ondulacao"] * 0.012 * s * np.sin(x * 5 - t * 0.9)
            # espelho nas bordas (nunca aparece canto preto) - feito na metade da resolucao
            xs = (w - 1) - np.abs(np.mod(xs, 2 * (w - 1)) - (w - 1))
            ys = (h - 1) - np.abs(np.mod(ys, 2 * (h - 1)) - (h - 1))
            xs = np.asarray(Image.fromarray(xs.astype(np.float32), "F").resize((w, h), Image.BILINEAR))
            ys = np.asarray(Image.fromarray(ys.astype(np.float32), "F").resize((w, h), Image.BILINEAR))
            idx = ys.astype(np.int32) * w + xs.astype(np.int32)   # 1 indice so: bem mais rapido
            return np.take(plano, idx, axis=0)

        geo = e["efeito_rotacao"] + e["efeito_zoom"] + e["efeito_ondulacao"] + e["efeito_redemoinho"]
        out = amostrar(+1) if geo > 0 else arr
        if e["efeito_cruzamento"] > 0:
            outra = Image.fromarray(np.ascontiguousarray(amostrar(-1)), "RGB")
            base = Image.fromarray(np.ascontiguousarray(out), "RGB")
            out = np.asarray(self._chops.screen(base, self._enh.Brightness(outra).enhance(e["efeito_cruzamento"] * 0.55)))
        res = Image.fromarray(np.ascontiguousarray(out), "RGB")
        if e["efeito_cor"] > 0:
            ang = e["efeito_cor"] * 0.9 * (onda - 0.5) * 2 * math.pi / 3
            c, sn = math.cos(ang), math.sin(ang)
            k = 1 / 3.0; q = math.sqrt(k)
            M = [c + (1 - c) * k, k * (1 - c) - q * sn, k * (1 - c) + q * sn, 0,
                 k * (1 - c) + q * sn, c + k * (1 - c), k * (1 - c) - q * sn, 0,
                 k * (1 - c) - q * sn, k * (1 - c) + q * sn, c + k * (1 - c), 0]
            res = res.convert("RGB", M)
        return res

    def _respiracao(self, img, ts):
        val, nome = E.fase_respiracao(ts, self.resp)
        if val is None:
            return img
        w, h = self.w, self.h
        d = ImageDraw.Draw(img)
        r = h * (0.05 + 0.07 * val)
        cx, cy = w * 0.92, h * 0.12
        lw = max(2, w // 500)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(140, 240, 255), width=lw)
        f = _fonte(max(10, w // 90))
        tw = d.textlength(nome, font=f)
        d.text((cx - tw / 2, cy + h * 0.13), nome, font=f, fill=(170, 230, 255))
        return img

    def _texto(self, img, texto, alpha):
        w, h = self.w, self.h
        fnt = self.fnt
        cam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(cam)
        palavras, linhas, cur = texto.split(), [], ""
        for p in palavras:
            teste = (cur + " " + p).strip()
            if d.textlength(teste, font=fnt) > w * 0.8 and cur:
                linhas.append(cur); cur = p
            else:
                cur = teste
        if cur:
            linhas.append(cur)
        lh = fnt.size + max(6, h // 90)
        y0 = h * 0.76 - len(linhas) * lh / 2
        a = int(255 * alpha)
        neon = self.vis.get("texto_estilo", "neon") == "neon"
        for i, ln in enumerate(linhas):
            tw = d.textlength(ln, font=fnt)
            d.text(((w - tw) / 2, y0 + i * lh), ln, font=fnt,
                   fill=(120, 230, 255, a) if neon else (255, 255, 255, a))
        if neon:
            # brilho so na faixa do texto (borrar a tela toda custava ~130 ms em 1080p)
            mg = max(12, w // 60)
            y_a = max(0, int(y0 - mg)); y_b = min(h, int(y0 + len(linhas) * lh + mg))
            faixa = cam.crop((0, y_a, w, y_b)).filter(ImageFilter.GaussianBlur(max(3, w // 300)))
            base = img.convert("RGBA")
            base.alpha_composite(faixa, (0, y_a))
            base.alpha_composite(faixa, (0, y_a))
            d2 = ImageDraw.Draw(base)
            for i, ln in enumerate(linhas):
                tw = d2.textlength(ln, font=fnt)
                d2.text(((w - tw) / 2, y0 + i * lh), ln, font=fnt, fill=(255, 255, 255, a))
            return base.convert("RGB")
        base = img.convert("RGBA")
        base.alpha_composite(cam)
        return base.convert("RGB")
