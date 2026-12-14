# -*- coding: utf-8 -*-
"""
mandala3d.py - motor 3D das mandalas (07/12/2026). Feito pelo Claude a partir do "Manual tecnico - Reconstrucao do
gerador tridimensional de mandalas" que o doug mandou. Infraestrutura do Claude, nao aprendizado do NERAEL.

Como funciona (separado em motores, como o manual pede):
  GEOMETRIA  cada um dos 28 modelos tem a sua receita (receita_<id>) e monta uma Cena de pecas 3D de verdade:
             faces (poligonos com x, y, z), filamentos (linhas com espessura) e esferas. Raio do modelo = 1.
  VARIACOES  as 15 variacoes sao estrategias do manual aplicadas a modelos-fonte escolhidos por semente
             (genoma com fontes, estrategias, semente e geracao).
  CAMERA     gira em volta do centro e inclina (inclinacao 0 = de frente, como sempre foi; o diagnostico usa 55 graus),
             perspectiva: o que esta mais perto (z maior) fica maior; o que esta para tras (z negativo) diminui.
  ORDEM      pintor: tudo e ordenado pela profundidade depois da camera e desenhado de tras para frente.
  LUZ        cada face tem a sua normal; luz difusa de cima a esquerda + brilho especular nos metais.
             A luz so anda DENTRO do degrade da paleta (sombra = cor funda da paleta, realce = cor clara),
             entao nenhuma luz traz uma cor que a paleta nao tem.
  COR        30 paletas com as 5 cores do manual e a regra de distribuicao de cada uma; paletas de duas familias
             (Ciano-Ouro, Esmeralda-Rubi, ...) usam mascara: uma familia para a estrutura, outra para os detalhes.
             Trocar a paleta nao muda nenhum ponto da geometria.
Requer Pillow. Sem numpy obrigatorio.
"""
import math, random, colorsys, hashlib
try:
    from geometria_mandala import normal_face, indice_variacao
except ImportError:
    from .geometria_mandala import normal_face, indice_variacao

AUREO = math.pi * (3 - math.sqrt(5))          # 137,50776 graus
TAU = 2 * math.pi

# ============================================================ PALETAS (manual, secoes 30 a 32)
PALETAS3D = {
    "Psicodelico (HSL vivo)":     dict(c=["#FF00D4", "#6935FF", "#00DFFF", "#65FF00", "#FFDC00"], regra="psico", mat="neon"),
    "Ciano-Ouro (foto original)": dict(c=["#122B35", "#008EAE", "#25E6EE", "#DAA520", "#FFE18A"], regra="mascara",
                                       estrutura=["#4A3208", "#DAA520", "#FFE18A"], detalhe=["#122B35", "#008EAE", "#25E6EE"], mat="metal"),
    "Amarelo Sumidouro":          dict(c=["#171302", "#5A4600", "#C69A00", "#F2D000", "#FFF2A5"], regra="sumidouro"),
    "Violeta Neon":               dict(c=["#21083E", "#6425D8", "#A83DFF", "#DF79FF", "#F5C6FF"], regra="violeta", mat="neon"),
    "Fogo":                       dict(c=["#2A0703", "#951D0A", "#F04408", "#FF9500", "#FFF0A0"], regra="fogo", mat="fogo"),
    "Agua":                       dict(c=["#062D4D", "#116CB4", "#25B9E8", "#8AE9FA", "#DAFAFF"], regra="agua"),
    "Floresta":                   dict(c=["#142719", "#24582A", "#428B3A", "#8BBE52", "#D7E8A0"], regra="floresta", mat="organico"),
    "Rosa Choque":                dict(c=["#580B37", "#BC086A", "#FF168F", "#FF69C4", "#FFD2EC"], regra="rosa"),
    "Dourado Solar":              dict(c=["#7D4400", "#C88308", "#FFBB22", "#FFD95D", "#FFF6B4"], regra="solar", mat="metal"),
    "Gelo":                       dict(c=["#183D5B", "#6AA9D2", "#B7E2F2", "#E6F8FF", "#FFFFFF"], regra="gelo", mat="gelo"),
    # 06/12 o doug pediu um por-do-sol dourado, sem o roxo e o magenta; o manual sugere violeta e rosa nas duas primeiras
    # cores. Ficou o pedido do doug: as duas cores escuras viraram vermelho-tijolo (mesma luz das do manual).
    "Por-do-Sol":                 dict(c=["#4A1C10", "#A83A22", "#E76A53", "#FFAB57", "#FFDA8B"], regra="pordosol"),
    "Esmeralda-Rubi":             dict(c=["#06482D", "#009B60", "#47E5A4", "#A90D38", "#ED4163"], regra="mascara",
                                       estrutura=["#06482D", "#009B60", "#47E5A4"], detalhe=["#4A0618", "#A90D38", "#ED4163"], mat="cristal"),
    "Cobre-Turquesa":             dict(c=["#593123", "#BC7045", "#E7AF81", "#008E91", "#5CE0D5"], regra="mascara",
                                       estrutura=["#593123", "#BC7045", "#E7AF81"], detalhe=["#004A4C", "#008E91", "#5CE0D5"], mat="cobre"),
    "Aurora Boreal":              dict(c=["#101C49", "#1A8C85", "#49EE9C", "#5BBCEB", "#A66EED"], regra="aurora", mat="neon"),
    "Magenta-Ciano":              dict(c=["#270B45", "#D600AD", "#FF58DB", "#00BDE8", "#62F6FF"], regra="mascara",
                                       estrutura=["#270B45", "#D600AD", "#FF58DB"], detalhe=["#003A48", "#00BDE8", "#62F6FF"], mat="neon"),
    "Lava":                       dict(c=["#190D0B", "#55201A", "#AF2811", "#FF4C0C", "#FFBD3A"], regra="mascara",
                                       estrutura=["#0F0807", "#2A1410", "#55201A"], detalhe=["#AF2811", "#FF4C0C", "#FFBD3A"], mat="fogo"),
    "Oceano Profundo":            dict(c=["#010E26", "#08264A", "#104C7D", "#087EAB", "#46C4D8"], regra="oceano"),
    "Neon Tokyo":                 dict(c=["#170C36", "#663CFF", "#FF2B97", "#00DCE9", "#F7F16A"], regra="mascara",
                                       estrutura=["#170C36", "#663CFF", "#A58CFF"], detalhe=["#5A0F36", "#FF2B97", "#FF8CC6"],
                                       acento=["#004C52", "#00DCE9", "#F7F16A"], mat="neon"),
    "Ametista":                   dict(c=["#301840", "#653B86", "#9362B8", "#C19DDA", "#E7D6F3"], regra="ametista", mat="cristal"),
    "Verde Acido":                dict(c=["#172700", "#416600", "#8FD600", "#C6FF00", "#F2FF9C"], regra="acido", mat="neon"),
    "Coral":                      dict(c=["#783F40", "#C86464", "#F48576", "#FFA894", "#FFE1C9"], regra="coral", mat="organico"),
    "Vinho-Ouro":                 dict(c=["#300B21", "#6B1738", "#9A294E", "#BE923A", "#F3D37D"], regra="mascara",
                                       estrutura=["#300B21", "#6B1738", "#9A294E"], detalhe=["#6B4D18", "#BE923A", "#F3D37D"], mat="metal"),
    "Turquesa Gelo":              dict(c=["#064A57", "#158D9D", "#55D5D7", "#A7F1ED", "#E9FFFF"], regra="turqgelo", mat="gelo"),
    "Arco-Iris":                  dict(c=["#F13B43", "#FFAE22", "#53CE4D", "#258FF5", "#AC49E7"], regra="arcoiris"),
    "Fumaca Roxa":                dict(c=["#1E1729", "#42354E", "#70577C", "#9F85AE", "#CABCD2"], regra="fumaca", mat="fumaca"),
    "Ferro & Brasa":              dict(c=["#17191D", "#41454B", "#777A80", "#A72C14", "#FF8425"], regra="mascara",
                                       estrutura=["#17191D", "#41454B", "#777A80"], detalhe=["#5A1408", "#A72C14", "#FF8425"], mat="ferro"),
    "Menta":                      dict(c=["#215C4D", "#429E85", "#77D8B8", "#B5F0D6", "#E9FFF5"], regra="menta"),
    # Dourado Real (manual 32): ouro metalico, bronze e creme; matiz so entre 32 e 52 graus, sem ciano, verde, azul ou violeta
    "Dourado Real":               dict(c=["#51320A", "#896018", "#C79A38", "#EBCB70", "#FFF1B9"], regra="real", mat="metal",
                                       faixa_matiz=(32, 52)),
    "Indigo Eletrico":            dict(c=["#110C39", "#29217D", "#493CF1", "#7770FF", "#BFC4FF"], regra="indigo", mat="neon"),
    "Sol de Fogo":                dict(c=["#62110A", "#D73B10", "#FF8313", "#FFD339", "#FFF6AD"], regra="soldefogo", mat="fogo"),
}
# materiais (manual 38): metalicidade, rugosidade (vira o tamanho do brilho), emissao (vira a forca do brilho difuso)
MATERIAIS = {
    "metal":    dict(metal=0.90, rug=0.28, emite=0.02),
    "cobre":    dict(metal=0.85, rug=0.35, emite=0.02),
    "ferro":    dict(metal=0.90, rug=0.50, emite=0.0),
    "cristal":  dict(metal=0.0, rug=0.12, emite=0.03),
    "organico": dict(metal=0.0, rug=0.55, emite=0.0),
    "neon":     dict(metal=0.10, rug=0.30, emite=0.45),
    "fogo":     dict(metal=0.0, rug=0.40, emite=0.55),
    "fumaca":   dict(metal=0.0, rug=0.85, emite=0.05),
    "gelo":     dict(metal=0.0, rug=0.15, emite=0.02),
    "padrao":   dict(metal=0.0, rug=0.45, emite=0.12),
}


def _rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def _mix(a, b, f):
    f = 0.0 if f < 0 else 1.0 if f > 1 else f
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)


def _ruido(*xs):
    """ruido deterministico suave, -1..1."""
    s = 0.0
    for k, x in enumerate(xs):
        s += math.sin(x * (1.7 + k * 0.9) + 1.3 * k) + 0.5 * math.sin(x * (3.1 + k) - 0.7)
    return max(-1.0, min(1.0, s / (1.5 * max(1, len(xs)))))


def _hash01(*xs):
    """numero 0..1 fixo para os mesmos argumentos (semente reproduzivel)."""
    h = hashlib.md5(repr(xs).encode()).digest()
    return int.from_bytes(h[:4], "little") / 4294967296.0


class Paleta3D:
    """cor de uma peca = degrade da paleta na posicao u (regra do manual) + luz andando dentro do degrade."""

    def __init__(self, nome):
        cfg = PALETAS3D.get(nome) or PALETAS3D["Dourado Real"]
        self.nome = nome if nome in PALETAS3D else "Dourado Real"
        self.cfg = cfg
        self.regra = cfg["regra"]
        self.st = [_rgb(c) for c in cfg["c"]]
        self.grupos = {k: [_rgb(c) for c in cfg[k]] for k in ("estrutura", "detalhe", "acento") if k in cfg}
        self.mat = MATERIAIS[cfg.get("mat", "padrao")]

    @staticmethod
    def _g(st, u):
        u = (0.0 if u < 0 else 1.0 if u > 1 else u) * (len(st) - 1)
        i = min(int(u), len(st) - 2)
        return _mix(st[i], st[i + 1], u - i)

    def u_de(self, r, th, l, t):
        R = self.regra
        if R == "sumidouro":
            return min(1, r) ** 0.6
        if R == "violeta":
            return 0.3 + 0.7 * abs(math.sin(8 * th + 3 * r))
        if R == "fogo":
            return 1 - r + 0.12 * _ruido(r * 5, th * 2, t * 0.5)
        if R == "agua":
            return 0.5 + 0.5 * math.sin(12 * r - 1.2 * t)
        if R == "floresta":
            return 0.25 + 0.5 * r + 0.2 * _ruido(r * 5, th * 2)
        if R == "rosa":
            return 0.4 + 0.6 * math.sin(5 * th + math.pi * r) ** 2
        if R == "solar":
            return (1 - min(r, 1)) ** 0.4
        if R == "gelo":
            return 0.35 + 0.65 * l
        if R == "pordosol":
            return 0.5 + 0.5 * r * math.sin(th)
        if R == "aurora":
            return 0.5 + 0.5 * math.sin(5 * th + 8 * r - 0.8 * t)
        if R == "oceano":
            return min(1, r) ** 1.8 * 0.85 + 0.15 * l
        if R == "ametista":
            return 0.25 + 0.75 * l
        if R == "acido":
            return 0.4 + 0.6 * math.sin(math.pi * r) ** 2
        if R == "coral":
            return 0.3 + 0.7 * min(1, r) ** 0.8
        if R == "turqgelo":
            return 0.3 + 0.7 * (1 - min(r, 1)) ** 0.7
        if R == "fumaca":
            return 0.5 + 0.3 * _ruido(r * 4, th * 3, t * 0.4)
        if R == "menta":
            return 0.3 + 0.7 * min(1, r) ** 0.5
        if R == "real":
            return 0.3 + 0.4 * min(1, r) + 0.3 * l
        if R == "indigo":
            return 0.4 + 0.6 * math.sin(6 * th + 2 * math.pi * r) ** 2
        if R == "soldefogo":
            return (1 - min(r, 1)) ** 0.5
        return 0.25 + 0.5 * l + 0.25 * min(1, r)          # mascara: posicao dentro da familia

    def cor(self, r, th, l, t, luz, papel):
        """luz: 0 = sombra, 0.5 = cor da peca, 1 = realce. Devolve (r, g, b)."""
        if self.regra in ("psico", "arcoiris"):
            v = (th % TAU) / TAU
            hh = (v + (0.4 if self.regra == "psico" else 0.2) * r + (0.05 * t if self.regra == "psico" else 0)) % 1.0
            rr, gg, bb = colorsys.hls_to_rgb(hh, 0.22 + 0.5 * luz, 1.0 if self.regra == "psico" else 0.8)
            return (rr * 255, gg * 255, bb * 255)
        st = self.st
        if self.grupos:
            st = self.grupos.get(papel) or self.grupos.get("estrutura") or st
            if papel == "acento" and "acento" not in self.grupos:
                st = self.grupos.get("detalhe", st)
        u = self.u_de(r, th, l, t)
        if not self.grupos:
            u += {"detalhe": -0.22, "acento": 0.25}.get(papel, 0.0)
        # a luz anda dentro do degrade: sombra puxa u para baixo, realce para cima (nunca sai das cores da paleta)
        u2 = u + (luz - 0.5) * (1.1 if self.mat["metal"] > 0.5 else 0.8)
        c = self._g(st, u2)
        if luz > 0.88 and self.mat["metal"] > 0.5:      # brilho especular do metal: vai para a cor mais clara da familia
            c = _mix(c, st[-1], (luz - 0.88) * 5)
        return c


# ============================================================ CENA (pecas 3D)
class Cena:
    """pecas em coordenadas do modelo (raio 1). papel = estrutura | detalhe | acento (mascara de cor).
    l = camada/altura normalizada 0..1 (entra na regra de cor)."""
    __slots__ = ("faces", "fios", "esferas", "meta")

    def __init__(self):
        self.faces, self.fios, self.esferas, self.meta = [], [], [], {}

    def face(self, pts, papel="estrutura", l=0.5, a=0.95, borda=False):
        if len(pts) >= 3:
            self.faces.append([pts, papel, l, a, borda])

    def fio(self, pts, larg=0.006, papel="detalhe", l=0.5, a=0.95):
        if len(pts) >= 2:
            self.fios.append([pts, larg, papel, l, a])

    def esfera(self, p, raio, papel="detalhe", l=0.5, a=1.0):
        self.esferas.append([p, raio, papel, l, a])

    def juntar(self, outra):
        self.faces += outra.faces; self.fios += outra.fios; self.esferas += outra.esferas
        return self

    def mapear(self, f):
        """aplica f(x, y, z) -> (x, y, z) em todos os pontos (variacoes)."""
        for fa in self.faces:
            fa[0] = [f(*p) for p in fa[0]]
        for fi in self.fios:
            fi[0] = [f(*p) for p in fi[0]]
        for e in self.esferas:
            e[0] = f(*e[0])
        return self

    def filtrar(self, cond):
        """mantem so as pecas cujo centro (x, y) satisfaz cond(r, th)."""
        def ok(pts):
            x = sum(p[0] for p in pts) / len(pts); y = sum(p[1] for p in pts) / len(pts)
            return cond(math.hypot(x, y), math.atan2(y, x))
        self.faces = [f for f in self.faces if ok(f[0])]
        self.fios = [f for f in self.fios if ok(f[0])]
        self.esferas = [e for e in self.esferas if ok([e[0]])]
        return self

    def total(self):
        return len(self.faces) + len(self.fios) + len(self.esferas)


def P(r, th, z=0.0):
    return (r * math.cos(th), r * math.sin(th), z)


def _local(ang, r0, x, y, z):
    """ponto de uma peca radial: x ao longo do raio (a partir de r0), y para o lado, z para cima."""
    ca, sa = math.cos(ang), math.sin(ang)
    rr = r0 + x
    return (rr * ca - y * sa, rr * sa + y * ca, z)


def petala3d(cn, ang, r0, L, W, p=1.0, H=0.05, C=0.02, nu=5, papel="estrutura", l=0.5, a=0.95,
             serra=0.0, dentes=0, z0=0.0, inclina=0.0):
    """superficie parametrica do manual (35): x = L u, y = v W sin^p(pi u) [1 + serra T], z = H sin(pi u) + C v^2 sin(pi u).
    inclina: a peca sobe ao longo do comprimento (lotus). Faz duas metades (v<0 e v>0): a nervura do meio aparece pela luz."""
    def w_(u):
        s = math.sin(math.pi * u)
        w = W * (abs(s) ** p)
        if dentes and serra:
            x = dentes * u
            w *= 1 + serra * (1 - 4 * abs((x - math.floor(x)) - 0.5))
        return w

    def pt(u, v):
        s = math.sin(math.pi * u)
        z = z0 + H * s + C * v * v * s + inclina * u
        return _local(ang, r0, L * u, v * w_(u), z)
    us = [k / nu for k in range(nu + 1)]
    for lado in (-1, 1):
        for k in range(nu):
            u0, u1 = us[k], us[k + 1]
            cn.face([pt(u0, 0), pt(u1, 0), pt(u1, lado), pt(u0, lado)], papel, l, a)


def pena3d(cn, ang, r0, L, W, l=0.5, ocelos=4, z0=0.0):
    """pena do pavao (manual 08): contorno w(u) = Wmax sin^p(pi u), haste, chevrons e ocelo de 4 elipses perto da ponta."""
    petala3d(cn, ang, r0, L, W, p=0.75, H=0.05, C=0.015, nu=6, papel="estrutura", l=l, z0=z0)
    cn.fio([_local(ang, r0, 0, 0, z0 + 0.06), _local(ang, r0, L * 0.98, 0, z0 + 0.06)], 0.004, "detalhe", l)
    for k in range(1, 5):                                       # chevrons
        u = 0.15 + k * 0.11
        x = L * u; w = W * math.sin(math.pi * u) ** 0.75 * 0.8
        cn.fio([_local(ang, r0, x - L * 0.05, -w, z0 + 0.062), _local(ang, r0, x, 0, z0 + 0.065),
                _local(ang, r0, x - L * 0.05, w, z0 + 0.062)], 0.003, "detalhe", l)
    uc = 0.76
    for k in range(ocelos):                                     # ocelo: elipses concentricas, a de fora mais escura
        f = 1 - k / ocelos
        rx, ry = L * 0.13 * f, W * 0.62 * f
        pts = [_local(ang, r0, L * uc + rx * math.cos(s), ry * math.sin(s), z0 + 0.07 + 0.006 * k)
               for s in [i * TAU / 14 for i in range(14)]]
        cn.face(pts, "detalhe" if k % 2 else "acento", 0.15 + 0.85 * k / ocelos, 0.97)


def prisma(cn, base, z0, z1, papel="estrutura", l=0.5, a=0.95, paredes=True):
    """poligono extrudado: topo em z1 e paredes laterais ate z0 (espessura real, GEO-005)."""
    cn.face([(x, y, z1) for x, y in base], papel, l, a)
    if paredes:
        n = len(base)
        for i in range(n):
            (x0, y0), (x1, y1) = base[i], base[(i + 1) % n]
            cn.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], papel, l * 0.7, a)


def lamina(cn, a0, a1, ponta, z_base, z_crista, papel="estrutura", l=0.5):
    """triangulo com crista no meio (dente, espinho, ponta de rosa dos ventos): duas facetas com luz diferente."""
    mx, my = (a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2
    meio = (mx + (ponta[0] - mx) * 0.25, my + (ponta[1] - my) * 0.25, z_crista)
    cn.face([(a0[0], a0[1], z_base), meio, (ponta[0], ponta[1], z_base + (z_crista - z_base) * 0.3)], papel, l)
    cn.face([meio, (a1[0], a1[1], z_base), (ponta[0], ponta[1], z_base + (z_crista - z_base) * 0.3)], papel, l)


def anel_faixa(cn, r_in, r_out_f, n, z_in, z_out, papel="estrutura", l=0.5, rot=0.0):
    """faixa circular (toro achatado) feita de quadrilateros; r_out_f(th) pode ondular."""
    for k in range(n):
        t0, t1 = rot + k * TAU / n, rot + (k + 1) * TAU / n
        cn.face([P(r_in, t0, z_in), P(r_out_f(t0), t0, z_out), P(r_out_f(t1), t1, z_out), P(r_in, t1, z_in)], papel, l)


def det(p, base, mn=1):
    """quantidade com o nivel de detalhe (0.3 a 1.5)."""
    return max(mn, int(round(base * p.get("detalhe", 1.0))))


def N_(p, n0):
    """ordem de simetria com o multiplicador das variacoes 01/02."""
    return max(3, int(round(n0 * p.get("kN", 1.0))))


# ============================================================ AS 28 RECEITAS
def receita_estrelas(t, p):        # 01 estrelas completas encaixadas, contrarrotacao
    cn = Cena(); N = N_(p, 8); L = 10; q = 0.55
    for j in range(L - 1, -1, -1):
        Rj = 0.14 + 0.84 * (j + 1) / L * (1 + 0.025 * math.sin(t * 1.2 - j * 0.5))
        rot = (1 if j % 2 else -1) * t * (0.18 + 0.02 * j) + j * math.pi / (2 * N)
        z = 0.11 * (1 - j / L)
        base = [(Rj * (1 if i % 2 == 0 else q) * math.cos(rot + math.pi * i / N - math.pi / 2),
                 Rj * (1 if i % 2 == 0 else q) * math.sin(rot + math.pi * i / N - math.pi / 2)) for i in range(2 * N)]
        prisma(cn, base, z - 0.012, z, "estrutura" if j % 2 == 0 else "detalhe", j / (L - 1))   # camadas alternam o tom
        cn.fio([(x, y, z + 0.002) for x, y in base + base[:1]], 0.004, "detalhe", j / (L - 1))
    cn.meta.update(pontas=N, camadas=L, primitiva="estrela extrudada")
    return cn


def receita_pontilhismo(t, p):     # 02 so pontos, disco uniforme r = sqrt((i+.5)/M), angulo de ouro
    cn = Cena(); M = det(p, 1300)
    for i in range(M):
        r = math.sqrt((i + 0.5) / M) * 0.97
        th = i * AUREO + t * 0.04
        z = 0.05 * math.sin(12 * r - 2.4 * t)
        s = (0.0045 + 0.0055 * (0.5 + 0.5 * math.sin(r * 9))) * (1 + 0.3 * math.sin(t * 2.2 + i * 0.37))
        cn.esfera(P(r, th, z), s, "estrutura" if i % 7 else "detalhe", 0.5 + z * 8)
    cn.meta.update(pontos=M, primitiva="esfera", linhas=0)
    return cn


def receita_estrela_pontos(t, p):  # 03 estrela dominante + pontos nas arestas
    cn = Cena(); N = N_(p, 8); rot = t * 0.15
    def estrela(R, q, z, rr):
        return [(R * (1 if i % 2 == 0 else q) * math.cos(rr + math.pi * i / N - math.pi / 2),
                 R * (1 if i % 2 == 0 else q) * math.sin(rr + math.pi * i / N - math.pi / 2)) for i in range(2 * N)]
    for k, (R, z) in enumerate([(0.56, 0.02), (0.38, 0.03), (0.24, 0.04), (0.13, 0.05)]):
        prisma(cn, estrela(R, 0.5, z, -rot * 1.5 + k * 0.4), z - 0.01, z, "detalhe", 0.3 + 0.15 * k, paredes=False)
    vs = estrela(0.94, 0.42, 0.08, rot)                     # estrela principal (60% da hierarquia)
    prisma(cn, vs, 0.0, 0.08, "estrutura", 0.6)
    m = det(p, 10); cam = int(t * 6) % (2 * N)
    for i in range(2 * N):
        a, b = vs[i], vs[(i + 1) % (2 * N)]
        for j in range(1, m + 1):
            u = j / (m + 1)
            cn.esfera(((1 - u) * a[0] + u * b[0], (1 - u) * a[1] + u * b[1], 0.1), 0.007,
                      "acento", 1.0 if i == cam else 0.55)
        cn.esfera((a[0], a[1], 0.11), 0.016, "acento", 0.9)
    cn.meta.update(pontas=N, estrelas_secundarias=4, primitiva="estrela + esferas")
    return cn


def _bezier2(p0, p1, p2, n=6):
    return [((1 - u) ** 2 * p0[0] + 2 * u * (1 - u) * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * u * (1 - u) * p1[1] + u * u * p2[1],
             (1 - u) ** 2 * p0[2] + 2 * u * (1 - u) * p1[2] + u * u * p2[2]) for u in [k / n for k in range(n + 1)]]


def receita_coroa_espinhos(t, p):  # 04 aneis entrelacados + espinhos curvos so na faixa do anel
    cn = Cena(); rng = random.Random(4); m = 5; n = 120
    for k in range(3):
        ph = k * TAU / 3 + t * 0.12
        pts = [P(0.62 + 0.05 * math.sin(m * th + ph), th, 0.03 + 0.03 * math.sin(m * th + ph + k))
               for th in [i * TAU / n for i in range(n + 1)]]
        cn.fio(pts, 0.016, "estrutura", 0.3 + 0.25 * k)
    E = det(p, 72)
    for i in range(E):
        th = i * TAU / E + rng.uniform(-0.03, 0.03)
        r0 = 0.62 + 0.05 * math.sin(m * th + t * 0.12)
        Lr = rng.uniform(0.06, 0.22) * (1 + 0.08 * math.sin(t * 1.3 + i))
        fora = 1 if i % 2 == 0 else -1
        curva = rng.uniform(-0.6, 0.6) + 0.15 * math.sin(t * 0.9 + i * 0.5)
        p0 = P(r0, th, 0.04); p2 = P(r0 + fora * Lr, th + curva * Lr * 0.9, 0.04 + 0.05 * rng.random())
        p1 = P(r0 + fora * Lr * 0.5, th + curva * Lr * 0.2, 0.08)
        crv = _bezier2(p0, p1, p2, 5)
        for j in range(len(crv) - 1):                       # espinho afilado: largura cai ate a ponta
            w0 = 0.012 * (1 - j / 5); w1 = 0.012 * (1 - (j + 1) / 5)
            (x0, y0, z0), (x1, y1, z1) = crv[j], crv[j + 1]
            dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy) or 1e-9; nx, ny = -dy / d, dx / d
            cn.face([(x0 + nx * w0, y0 + ny * w0, z0), (x1 + nx * w1, y1 + ny * w1, z1),
                     (x1 - nx * w1, y1 - ny * w1, z1), (x0 - nx * w0, y0 - ny * w0, z0)], "detalhe", 0.3 + 0.7 * j / 5)
    cn.meta.update(aneis=3, espinhos=E, centro_vazio=True)
    return cn


def receita_aneis_fogo(t, p):      # 05 aneis completos com borda de chama
    cn = Cena(); n = det(p, 120)
    for j in range(6, 0, -1):
        Rj = 0.15 + 0.13 * j; m = 12 + 5 * j; w = 1.8 + 0.4 * j
        def r_out(th, Rj=Rj, m=m, w=w, j=j):
            ch = 0.5 + 0.5 * math.sin(m * th + w * t) * 0.7 + 0.3 * math.sin(3 * m * th - w * t)
            return Rj + 0.025 + 0.085 * max(0.0, ch) ** 3
        anel_faixa(cn, Rj - 0.05, r_out, n, 0.02 * (7 - j), 0.05 * (7 - j) * 0.5, "estrutura", j / 6)
        anel_faixa(cn, Rj - 0.05, lambda th, Rj=Rj: Rj - 0.03, n // 2, 0.02 * (7 - j) + 0.004, 0.02 * (7 - j) + 0.004,
                   "detalhe", 0.95)
    cn.meta.update(aneis=6, chamas=True)
    return cn


def receita_teia_cristalina(t, p):  # 06 rede facetada triangular, alturas alternadas
    cn = Cena(); N = N_(p, 12); L = 7; rot = t * 0.06 + math.floor(t * 0.5) * 0.0
    def v(j, k):
        th = rot + TAU * k / N + math.pi * (j % 2) / N
        return P(0.06 + 0.9 * (j + 1) / L, th, 0.09 if (j + k) % 2 else 0.02)
    for j in range(L - 1):
        for k in range(N):
            a, b = v(j, k), v(j, k + 1)
            c0 = v(j + 1, k if j % 2 == 0 else k + 1); c1 = v(j + 1, k + 1 if j % 2 == 0 else k + 2)
            if j % 2 == 0:
                c0, c1 = v(j + 1, k), v(j + 1, k + 1)
                cn.face([a, b, c1], "estrutura", j / L)
                cn.face([a, c1, c0] if False else [a, v(j + 1, k), v(j + 1, k + 1)][::-1] and [a, v(j + 1, k - 1 + 1), b], "estrutura", j / L)
            else:
                cn.face([a, b, v(j + 1, k + 1)], "estrutura", j / L)
            cn.fio([a, b], 0.003, "detalhe", 0.9)
            cn.fio([a, v(j + 1, k + (j % 2))], 0.003, "detalhe", 0.9)
            cn.fio([b, v(j + 1, k + (j % 2))], 0.003, "detalhe", 0.9)
    for k in range(N):                                      # miolo facetado
        cn.face([(0, 0, 0.12), v(0, k), v(0, k + 1)], "acento", 1.0)
    cn.meta.update(setores=N, camadas=L, faces="triangulares", curvas=0)
    return cn


def receita_olho_cosmico(t, p):    # 07 pupila, iris radial, palpebras amendoadas, aneis
    cn = Cena(); rp = 0.18 + 0.025 * math.sin(1.3 * t); F = det(p, 220)
    for k in range(F):
        ph = _hash01("iris", k) * TAU
        pts = []
        for s in range(7):
            r = rp + (0.68 - rp) * s / 6
            th = TAU * k / F + 0.03 * math.sin(6 * math.pi * r + ph + t * 0.3)
            pts.append(P(r, th, 0.07 * (1 - r * r)))
        cn.fio(pts, 0.0035, "estrutura" if k % 3 else "detalhe", 0.3 + 0.7 * _hash01("l", k))
    cn.face([P(rp, i * TAU / 40, 0.075) for i in range(40)], "detalhe", 0.0, 1.0)      # pupila (cor mais funda)
    cn.esfera((-0.06, -0.07, 0.09), 0.035, "acento", 1.0)                              # reflexo
    for R, w in ((0.7, 0.012), (0.76, 0.006)):
        cn.fio([P(R, i * TAU / 90, 0.02) for i in range(91)], w, "detalhe", 0.8)
    for s in (-1, 1):                                       # palpebras: o contorno de olho
        cn.fio([(0.98 * math.cos(u), s * 0.80 * math.sin(u) ** 1.1 * (1 if True else 0), 0.03)
                for u in [i * math.pi / 40 for i in range(41)]], 0.02, "estrutura", 0.9)
    for i in range(36):
        a = i * TAU / 36 + t * 0.05
        cn.esfera(P(0.86, a, 0.01), 0.008, "acento", 0.7)
    cn.meta.update(fibras=F, pupila=True, palpebras=True)
    return cn


def receita_pavao_tribal(t, p):    # 08 penas com ocelos, 2 camadas
    cn = Cena(); abre = 0.04 * math.sin(t * 0.7)
    for camada, (n, r0, L, W) in enumerate([(det(p, 22), 0.16, 0.8, 0.075), (det(p, 16), 0.1, 0.55, 0.07)]):
        for i in range(n):
            ang = i * TAU / n + camada * math.pi / n + abre * (1 if i % 2 else -1) + t * 0.03
            pena3d(cn, ang, r0, L * (1 + 0.03 * math.sin(t + i)), W, l=0.4 + 0.4 * camada, z0=0.03 * camada)
    for i in range(12):                                     # losangos tribais no miolo
        a = i * TAU / 12
        cn.face([P(0.03, a, 0.12), P(0.1, a - 0.18, 0.1), P(0.15, a, 0.11), P(0.1, a + 0.18, 0.1)], "acento", 0.8)
    cn.meta.update(penas=True, ocelos=4, camadas=2)
    return cn


def receita_petalas_dentadas(t, p):  # 09 petalas com serrilha T(mu) nas bordas
    cn = Cena(); abre = 1 + 0.05 * math.sin(t * 0.8)
    for c, (n, r0, L, W) in enumerate([(N_(p, 24), 0.2, 0.75, 0.11), (N_(p, 18), 0.12, 0.55, 0.11), (N_(p, 12), 0.05, 0.35, 0.09)]):
        for i in range(n):
            ang = i * TAU / n + c * math.pi / n + t * 0.04 * (1 if c % 2 else -1)
            petala3d(cn, ang, r0, L * abre, W, p=1.0, H=0.05, C=0.02, nu=8, l=c / 2, z0=0.04 * c, serra=0.14, dentes=12)
    cn.meta.update(petalas=True, serrilha=12, camadas=3)
    return cn


def receita_flor_classica(t, p):   # 10 petalas redondas + miolo, respirando
    cn = Cena(); resp = 0.5 - 0.5 * math.cos(t * 0.6)
    for c in range(4):
        n = N_(p, 10) if c % 2 == 0 else N_(p, 10)
        for i in range(n):
            ang = i * TAU / n + c * math.pi / n
            L = (0.78 - c * 0.15) * (0.93 + 0.07 * resp)
            petala3d(cn, ang, 0.1, L, 0.26 - c * 0.04, p=0.6, H=0.04 + 0.03 * c * (1 - resp * 0.5), C=0.03, nu=5,
                     l=c / 3, z0=0.035 * c)
    for k in range(5):                                      # miolo abaulado
        r = 0.16 * (1 - k / 5)
        cn.face([P(r, i * TAU / 24, 0.16 + 0.012 * k) for i in range(24)], "detalhe", 0.2 + 0.15 * k)
    cn.meta.update(petalas=True, miolo=True, camadas=4)
    return cn


def receita_dentes(t, p):          # 11 laminas triangulares retas, regulares
    cn = Cena()
    for (n, rb, rt, z0, sentido) in [(N_(p, 64), 0.52, 0.97, 0.02, 1), (N_(p, 40), 0.3, 0.55, 0.06, -1)]:
        d = math.pi / n * 0.9
        for k in range(n):
            th = k * TAU / n + sentido * t * 0.1
            zc = z0 + 0.05 + 0.015 * (1 if k % 2 else -1) * math.sin(t * 1.5)
            lamina(cn, P(rb, th - d), P(rb, th + d), P(rt, th), z0, zc, "estrutura", rb)
    cn.fio([P(0.52, i * TAU / 120, 0.03) for i in range(121)], 0.01, "detalhe", 0.8)
    cn.fio([P(0.3, i * TAU / 80, 0.07) for i in range(81)], 0.01, "detalhe", 0.8)
    cn.meta.update(dentes=True, retos=True)
    return cn


def _folha(cn, x, y, ang, L, z, l):
    w = L * 0.35
    pts = [(x + L * u * math.cos(ang) - s * w * math.sin(math.pi * u) * math.sin(ang),
            y + L * u * math.sin(ang) + s * w * math.sin(math.pi * u) * math.cos(ang), z + 0.02 * math.sin(math.pi * u))
           for s, u in [(1, k / 6) for k in range(7)] + [(-1, k / 6) for k in range(6, -1, -1)]]
    cn.face(pts, "estrutura", l)


def receita_jardim(t, p):          # 12 setores botanicos com ramificacao P(n+1) = P(n) + l (cos, sin), l *= q
    cn = Cena(); S = N_(p, 8); q = 0.65
    def ramo(x, y, ang, ln, nivel, z):
        if nivel == 0:
            for k in range(5):                              # flor na ponta
                a = ang + k * TAU / 5
                cn.face([(x, y, z + 0.03), (x + 0.03 * math.cos(a - 0.4), y + 0.03 * math.sin(a - 0.4), z + 0.035),
                         (x + 0.045 * math.cos(a), y + 0.045 * math.sin(a), z + 0.03),
                         (x + 0.03 * math.cos(a + 0.4), y + 0.03 * math.sin(a + 0.4), z + 0.035)], "detalhe", 0.85)
            cn.esfera((x, y, z + 0.045), 0.01, "acento", 1.0)
            return
        bal = 0.08 * math.sin(t * 0.9 + nivel * 0.7 + x * 3)
        x2, y2 = x + ln * math.cos(ang + bal), y + ln * math.sin(ang + bal)
        cn.fio([(x, y, z), (x2, y2, z + 0.01)], 0.004 + 0.003 * nivel, "estrutura", 0.2 + 0.1 * nivel)
        _folha(cn, (x + x2) / 2, (y + y2) / 2, ang + bal + 0.9, ln * 0.45, z, 0.5)
        for s in (-1, 1):
            ramo(x2, y2, ang + bal + s * 0.5, ln * q, nivel - 1, z + 0.01)
    for s in range(S):
        a = s * TAU / S + t * 0.02
        ramo(0.12 * math.cos(a), 0.12 * math.sin(a), a, 0.3, 4 if p.get("detalhe", 1) >= 0.7 else 3, 0.0)
    cn.face([P(0.1, i * TAU / 24, 0.06) for i in range(24)], "detalhe", 0.6)
    cn.meta.update(setores=S, ramificacao=4, folhas=True, flores=True)
    return cn


def receita_suave(t, p):           # 13 curvas suaves, harmonicos pequenos, profundidade < 0.08
    cn = Cena(); N = N_(p, 8); ex = 1 + 0.03 * math.sin(t * 0.35)
    for j in range(6, 0, -1):
        r0 = 0.15 * j * ex
        amp = [0.03 * j / 6, 0.012, 0.005]
        def rf(th, r0=r0, amp=amp, j=j):
            return r0 + sum(a * math.cos((k + 1) * N * th + j * 0.4) for k, a in enumerate(amp))
        anel_faixa(cn, max(0.01, rf(0) * 0 + r0 - 0.07), rf, det(p, 96), 0.012 * (7 - j), 0.012 * (7 - j) + 0.01,
                   "estrutura", j / 6)
    cn.meta.update(suave=True, profundidade_max=0.08)
    return cn


def receita_girassol(t, p):        # 14 filotaxia no miolo + coroas de 21, 34 e 55 petalas
    cn = Cena(); Rm = 0.36; nS = det(p, 700); c = Rm / math.sqrt(nS) * 0.98; H = 0.09
    abre = 0.96 + 0.04 * math.sin(t * 0.5)
    for k, n in enumerate([34, 21]):                        # coroa de 34 por baixo e de 21 por cima (Fibonacci)
        Lp = (0.62 - k * 0.1) * abre
        for i in range(n):
            ang = i * TAU / n + k * math.pi / n + t * 0.03 * (1 if k % 2 else -1)
            petala3d(cn, ang, Rm * 0.9, Lp, 0.07 + 0.012 * k, p=1.25, H=0.045, C=0.02, nu=5,
                     l=0.55 + 0.3 * k, z0=0.005 + 0.025 * k, inclina=-0.03)
    flux = t * 2.0                                           # fluxo de filotaxia: as sementes nascem no centro e andam
    for n in range(nS):
        nn = n + (flux % 1.0)
        r = c * math.sqrt(nn); th = nn * AUREO + math.floor(flux) * AUREO
        if r > Rm:
            continue
        z = 0.06 + H * (1 - r * r / (Rm * Rm))
        e = c * (0.5 + 0.25 * r / Rm)                       # semente: losango orientado no raio, do tamanho do passo
        x, y = r * math.cos(th), r * math.sin(th)
        ca, sa = math.cos(th), math.sin(th)
        cn.face([(x + ca * e * 1.4, y + sa * e * 1.4, z), (x - sa * e, y + ca * e, z + 0.004),
                 (x - ca * e * 1.4, y - sa * e * 1.4, z), (x + sa * e, y - ca * e, z + 0.004)], "detalhe",
                0.0 + 0.25 * (r / Rm), 1.0)
    cn.meta.update(sementes=nS, angulo_graus=round(math.degrees(AUREO), 3), coroas=[34, 21], pavao=False)
    return cn


def _epitrocoide(a, b, d, n=360, s=1.0, rot=0.0, z=0.0):
    pts = []
    for i in range(n + 1):
        tt = i * TAU / n
        x = (a + b) * math.cos(tt) - d * math.cos((a + b) / b * tt)
        y = (a + b) * math.sin(tt) - d * math.sin((a + b) / b * tt)
        c, si = math.cos(rot), math.sin(rot)
        pts.append(((x * c - y * si) * s, (x * si + y * c) * s, z))
    return pts


def receita_renda(t, p):           # 15 filamentos finos (epitrocoides), muito espaco vazio
    cn = Cena(); S = N_(p, 18)
    for j in range(10):
        lobos = S if j % 2 == 0 else S // 2
        a = 1.0; b = a / lobos; d = b * (0.6 + 0.05 * j)
        R = 0.18 + 0.08 * j
        esc = R / (a + b + d)
        cn.fio(_epitrocoide(a, b, d, det(p, 300), esc, t * 0.03 * (1 if j % 2 else -1) + j * 0.1, 0.004 * j),
               0.0025, "estrutura" if j % 3 else "detalhe", j / 9)
    luz = (t * 0.4) % TAU                                    # percurso luminoso
    for i in range(S * 2):
        a = i * TAU / (S * 2)
        cn.esfera(P(0.97, a, 0.04), 0.006, "acento", 1.0 if abs(((a - luz + math.pi) % TAU) - math.pi) < 0.25 else 0.4)
    cn.meta.update(filamentos=10, vazio_alvo="50-75%")
    return cn


_CONST_CACHE = {}


def receita_constelacao(t, p):     # 16 estrelas com semente, grafo de vizinhos (2 a 4 ligacoes), cintilacao
    cn = Cena(); n = det(p, 200)
    if n not in _CONST_CACHE:
        rng = random.Random(16)
        pts = [(math.sqrt(rng.random()) * 0.96, rng.random() * TAU, rng.uniform(-0.12, 0.12), rng.random()) for _ in range(n)]
        xy = [(r * math.cos(a), r * math.sin(a)) for r, a, _, _ in pts]
        lig = set()
        grau = [0] * n
        for i in range(n):
            viz = sorted(range(n), key=lambda j: (xy[i][0] - xy[j][0]) ** 2 + (xy[i][1] - xy[j][1]) ** 2)[1:4]
            for j in viz:
                if grau[i] < 3 and grau[j] < 4 and (j, i) not in lig:
                    d = math.dist(xy[i], xy[j])
                    if d < 0.2:
                        lig.add((i, j)); grau[i] += 1; grau[j] += 1
        _CONST_CACHE[n] = (pts, sorted(lig))
    pts, lig = _CONST_CACHE[n]
    sx = 0.15 * math.sin(t * 0.25)                            # paralaxe: o que esta mais perto anda mais
    pos = [(r * math.cos(a + t * 0.01) + z * sx, r * math.sin(a + t * 0.01), z) for r, a, z, _ in pts]
    for i, j in lig:
        cn.fio([pos[i], pos[j]], 0.002, "detalhe", 0.45, 0.55)
    for i, (r, a, z, mag) in enumerate(pts):
        brilho = 0.5 + 0.5 * math.sin(t * (1.5 + mag * 3) + i)
        cn.esfera(pos[i], 0.004 + 0.012 * mag ** 2, "estrutura" if mag < 0.85 else "acento", 0.3 + 0.7 * brilho)
    cn.meta.update(estrelas=n, ligacoes=len(lig))
    return cn


def receita_vortice(t, p):         # 17 bracos de espiral logaritmica + tunel z = -H(1-r)^p
    cn = Cena(); B = N_(p, 7); voltas = 3.0; b = math.log(1 / 0.03) / (voltas * TAU); H = 0.4
    nseg = det(p, 70)
    for k in range(B):
        fase = k * TAU / B + t * 0.5
        for s in range(nseg):
            u0, u1 = s / nseg, (s + 1) / nseg
            th0, th1 = u0 * voltas * TAU, u1 * voltas * TAU
            r0, r1 = 0.03 * math.exp(b * th0), 0.03 * math.exp(b * th1)
            w0, w1 = 0.35 * (TAU / B) * 0.25, 0.35 * (TAU / B) * 0.25
            z0, z1 = -H * (1 - r0) ** 1.5, -H * (1 - r1) ** 1.5
            cn.face([P(r0, fase + th0 - w0, z0), P(r1, fase + th1 - w1, z1), P(r1, fase + th1 + w1, z1),
                     P(r0, fase + th0 + w0, z0)], "estrutura", r0)
        for i in range(6):                                  # luzes descendo pelo braco
            u = ((t * 0.15 + i / 6) % 1.0)
            th = (1 - u) * voltas * TAU; r = 0.03 * math.exp(b * th)
            cn.esfera(P(r, fase + th, -H * (1 - r) ** 1.5 + 0.01), 0.01 * (0.3 + r), "acento", 1.0)
    cn.meta.update(bracos=B, voltas=voltas, tunel=H)
    return cn


def receita_teia_aranha(t, p):     # 18 fios radiais + transversais arqueados, centro claro
    cn = Cena(); N = N_(p, 20); V = det(p, 16); a = 0.06
    ths = [k * TAU / N + 0.02 * math.sin(k * 1.7) for k in range(N)]
    for th in ths:
        cn.fio([P(0.02, th, 0.0), P(0.98, th, 0.0)], 0.0035, "estrutura", 0.6)
    for j in range(1, V + 1):
        Rj = 0.1 + 0.86 * j / V + 0.004 * math.sin(t * 3 + j)
        for k in range(N):
            t0, t1 = ths[k], ths[(k + 1) % N] + (TAU if k == N - 1 else 0)
            pts = [P(Rj * (1 - a * math.sin(math.pi * u)), t0 + u * (t1 - t0),
                     0.015 * math.sin(math.pi * u) * math.sin(t * 2 + j)) for u in [i / 6 for i in range(7)]]
            cn.fio(pts, 0.0025, "detalhe", j / V)
    cn.fio([P(0.05, i * TAU / 30, 0.0) for i in range(31)], 0.006, "acento", 1.0)
    cn.meta.update(fios=N, voltas=V, celulas_preenchidas=0)
    return cn


def receita_floco(t, p):           # 19 seis bracos, ramos a +-60 graus, l *= q, prismas de gelo
    cn = Cena(); q = 0.5; cresce = 0.92 + 0.08 * (0.5 + 0.5 * math.sin(t * 0.4)); rot = t * 0.05
    niveis = 4 if p.get("detalhe", 1) >= 0.7 else 3
    def braco(x, y, ang, ln, nivel, z):
        x2, y2 = x + ln * math.cos(ang), y + ln * math.sin(ang)
        w = 0.012 * (nivel + 1)
        nx, ny = -math.sin(ang) * w, math.cos(ang) * w
        cn.face([(x, y, z), (x2, y2, z), (x2 + nx * 0.3, y2 + ny * 0.3, z + 0.01), (x + nx, y + ny, z + 0.03)], "estrutura", 0.3 + 0.15 * nivel)
        cn.face([(x - nx, y - ny, z + 0.03), (x2 - nx * 0.3, y2 - ny * 0.3, z + 0.01), (x2, y2, z), (x, y, z)], "estrutura", 0.55 + 0.15 * nivel)
        if nivel == 0:
            return
        for f in (0.4, 0.7):
            bx, by = x + ln * f * math.cos(ang), y + ln * f * math.sin(ang)
            for s in (-1, 1):
                braco(bx, by, ang + s * math.pi / 3, ln * q * (1.1 - f * 0.5), nivel - 1, z + 0.005)
    for k in range(6):
        ang = rot + k * math.pi / 3
        braco(0.0, 0.0, ang, 0.92 * cresce, niveis - 1, 0.0)
    hexa = [(0.14 * math.cos(rot + k * math.pi / 3), 0.14 * math.sin(rot + k * math.pi / 3)) for k in range(6)]
    prisma(cn, hexa, 0.02, 0.06, "detalhe", 0.9)
    cn.meta.update(bracos_principais=6, ramificacao=niveis, q=q)
    return cn


# Sri Yantra aproximado: 4 triangulos para cima e 5 para baixo (alturas de uma construcao conhecida, normalizadas ao
# circulo unitario). E uma aproximacao: a construcao tradicional verificada tem 43 triangulos pequenos exatos.
_YANTRA_CIMA = [(-0.668, 0.97), (-0.545, 0.682), (-0.399, 0.479), (-0.222, 0.267)]      # (base, ponta)
_YANTRA_BAIXO = [(0.81, -0.97), (0.668, -0.588), (0.478, -0.399), (0.305, -0.222), (0.15, -0.06)]


def receita_yantra(t, p):          # 20 9 triangulos, ponto, coroas de 8 e 16 petalas, moldura com 4 portas
    cn = Cena(); R = 0.42; rot = 0.02 * math.sin(t * 0.3); luz = int(t * 0.8) % 9
    def tri(base, ponta, idx, z):
        b = math.sqrt(max(0.0, 1 - base * base)) * (0.98 - 0.08 * (idx % 3))
        pts = [(0, ponta * R), (-b * R, base * R), (b * R, base * R)]
        pts = [(x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot), z) for x, y in pts]
        cn.fio(pts + pts[:1], 0.006, "estrutura", 1.0 if idx == luz else 0.45)
    for i, (b, pt) in enumerate(_YANTRA_BAIXO):
        tri(b, pt, i, 0.06)     # para baixo: base em cima, ponta embaixo
    for i, (b, pt) in enumerate(_YANTRA_CIMA):
        tri(b, pt, 5 + i, 0.065)
    cn.esfera((0, 0, 0.08), 0.02, "acento", 1.0)            # bindu
    for k, (n, r0, L, W, z) in enumerate([(8, R * 1.02, 0.17, 0.15, 0.03), (16, R * 1.36, 0.15, 0.095, 0.02)]):
        for i in range(n):                                  # coroas de 8 e 16 petalas encostadas umas nas outras
            petala3d(cn, i * TAU / n + rot + (math.pi / n if k else 0), r0, L, W, p=1.1, H=0.025, C=0.012, nu=4,
                     l=0.45 + 0.25 * k, z0=z)
    for r in (R * 1.02, R * 1.6, R * 1.66):
        cn.fio([P(r, i * TAU / 80, 0.02) for i in range(81)], 0.005, "detalhe", 0.6)
    s, g = 0.93, 0.12                                       # bhupura: quadrado com 4 portas em T
    for k in range(4):
        c, si = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        lado = [(s, -s), (s, -g), (s + 0.05, -g), (s + 0.05, g), (s, g), (s, s)]
        pts = [(x * c - y * si, x * si + y * c, 0.03) for x, y in lado]
        cn.fio(pts, 0.012, "estrutura", 0.8)
    cn.meta.update(triangulos=9, para_cima=4, para_baixo=5, petalas=[8, 16], moldura="quadrada com 4 portas",
                   aviso="aproximacao do Sri Yantra")
    return cn


_LAB_CACHE = {}


def _labirinto(aneis, setores, semente):
    """grafo de celulas polares (j, k); busca em profundidade derruba paredes; BFS confere o caminho borda->centro."""
    chave = (aneis, setores, semente)
    if chave in _LAB_CACHE:
        return _LAB_CACHE[chave]
    rng = random.Random(semente)
    vis = set(); aberto = set(); pilha = [(aneis - 1, 0)]; vis.add(pilha[0])
    while pilha:
        j, k = pilha[-1]
        viz = [(j, (k + 1) % setores), (j, (k - 1) % setores)]
        if j > 0:
            viz.append((j - 1, k))
        if j < aneis - 1:
            viz.append((j + 1, k))
        viz = [v for v in viz if v not in vis]
        if not viz:
            pilha.pop(); continue
        v = rng.choice(viz); vis.add(v); aberto.add(frozenset(((j, k), v))); pilha.append(v)
    entrada = (aneis - 1, 0)
    prev = {entrada: None}; fila = [entrada]
    while fila:                                             # BFS
        c = fila.pop(0)
        j, k = c
        for v in [(j, (k + 1) % setores), (j, (k - 1) % setores), (j - 1, k), (j + 1, k)]:
            if v not in prev and frozenset((c, v)) in aberto:
                prev[v] = c; fila.append(v)
    alvo = min((c for c in prev if c[0] == 0), key=lambda c: c[1], default=None)
    caminho = []
    c = alvo
    while c is not None:
        caminho.append(c); c = prev[c]
    res = (aberto, caminho[::-1])
    _LAB_CACHE[chave] = res
    return res


def receita_labirinto(t, p):       # 21 labirinto de verdade (DFS) com caminho validado por BFS
    cn = Cena(); A = 10; S = 32
    aberto, caminho = _labirinto(A, S, p.get("semente", 21))
    r0, r1 = 0.14, 0.96; dr = (r1 - r0) / A; rot = t * 0.03; h = 0.04
    def rr(j):
        return r0 + j * dr
    for j in range(A + 1):                                   # paredes circulares (parede do anel j por dentro)
        for k in range(S):
            if j == A and k == 0:
                continue                                    # entrada
            if 0 < j < A and frozenset(((j - 1, k), (j, k))) in aberto:
                continue
            if j == 0:
                continue
            a0, a1 = rot + k * TAU / S, rot + (k + 1) * TAU / S
            cn.face([P(rr(j), a0, 0), P(rr(j), a1, 0), P(rr(j), a1, h), P(rr(j), a0, h)], "estrutura", j / A)
            cn.fio([P(rr(j), a0, h), P(rr(j), a1, h)], 0.006, "estrutura", j / A)
    for j in range(A):                                       # paredes radiais
        for k in range(S):
            if frozenset(((j, k), (j, (k + 1) % S))) in aberto:
                continue
            a = rot + (k + 1) * TAU / S
            cn.face([P(rr(j), a, 0), P(rr(j + 1), a, 0), P(rr(j + 1), a, h), P(rr(j), a, h)], "estrutura", j / A)
            cn.fio([P(rr(j), a, h), P(rr(j + 1), a, h)], 0.006, "estrutura", j / A)
    if caminho:                                              # percurso: uma luz andando pelo caminho certo
        u = (t * 0.6) % len(caminho)
        i = int(u); j, k = caminho[i]
        cn.esfera(P(rr(j) + dr / 2, rot + (k + 0.5) * TAU / S, 0.02), dr * 0.3, "acento", 1.0)
    cn.face([P(r0, i * TAU / 30, 0.01) for i in range(30)], "detalhe", 0.9)
    cn.meta.update(aneis=A, setores=S, caminho_ok=bool(caminho and caminho[-1][0] == 0), passos_caminho=len(caminho))
    return cn


def receita_explosao(t, p):        # 22 raios + particulas r = r0 + v u + a u^2/2, intensidade (1-u)^p, reciclagem
    cn = Cena(); R_ = det(p, 90); Pn = det(p, 600)
    for k in range(R_):
        a = k * TAU / R_ + 0.02 * math.sin(k * 3.1)
        L = 0.5 + 0.45 * (0.5 + 0.5 * math.sin(t * 2.5 + k * 1.7))
        w = 0.006 if k % 3 else 0.012
        cn.face([P(0.06, a - w * 3, 0.02), P(L, a, 0.0), P(0.06, a + w * 3, 0.02)], "estrutura", 0.3 + 0.4 * (L - 0.5))
    for i in range(Pn):
        a = _hash01("pa", i) * TAU; v = 0.6 + 0.6 * _hash01("pv", i); ac = 0.4 * _hash01("pac", i)
        u = (t * (0.18 + 0.1 * _hash01("pt", i)) + _hash01("pf", i)) % 1.0
        r = 0.05 + v * u + 0.5 * ac * u * u
        if r > 1.0:
            continue
        cn.esfera(P(r, a, 0.04 * (1 - u)), 0.003 + 0.006 * (1 - u), "acento" if i % 5 == 0 else "detalhe", (1 - u) ** 1.5)
    for k in range(4):
        cn.face([P(0.07 * (1 - k / 4), i * TAU / 24, 0.05 + 0.01 * k) for i in range(24)], "acento", 0.7 + 0.1 * k)
    cn.meta.update(raios=R_, particulas=Pn, direcao="radial")
    return cn


def receita_ondas(t, p):           # 23 superficie z = A e^(-lr) sin(kr - wt), deslocamento em Z
    cn = Cena(); nr, nt = det(p, 30), det(p, 64); A = 0.07; lam = 1.2; k = 26.0; w = 2.2
    def z(r):
        return A * math.exp(-lam * r) * math.sin(k * r - w * t)
    for i in range(nr):
        ra, rb = 0.02 + 0.96 * i / nr, 0.02 + 0.96 * (i + 1) / nr
        za, zb = z(ra), z(rb)
        for j in range(nt):
            ta, tb = j * TAU / nt, (j + 1) * TAU / nt
            cn.face([P(ra, ta, za), P(rb, ta, zb), P(rb, tb, zb), P(ra, tb, za)], "estrutura", 0.5 + za / (2 * A))
    cn.meta.update(cristas=round(k * 0.96 / TAU, 1), eixo="Z")
    return cn


def receita_colmeia(t, p):         # 24 celulas hexagonais (coordenadas axiais), paredes, elevacao em onda
    cn = Cena(); an = 7 if p.get("detalhe", 1) >= 0.7 else 5; a = 0.92 / (an * 1.5 + 1)
    celulas = []
    for q in range(-an, an + 1):
        for r in range(max(-an, -q - an), min(an, -q + an) + 1):
            x = a * math.sqrt(3) * (q + r / 2); y = 1.5 * a * r
            celulas.append((x, y))
    for x, y in sorted(celulas, key=lambda c: -math.hypot(*c)):
        d = math.hypot(x, y)
        if d > 0.96:
            continue
        zt = 0.03 + 0.04 * (0.5 + 0.5 * math.sin(t * 1.5 - d * 7))
        hexa = [(x + a * 0.86 * math.cos(math.pi / 3 * k + math.pi / 6), y + a * 0.86 * math.sin(math.pi / 3 * k + math.pi / 6))
                for k in range(6)]
        prisma(cn, hexa, 0.0, zt, "estrutura", d)
        cn.fio([(px, py, zt + 0.001) for px, py in hexa + hexa[:1]], 0.003, "detalhe", 0.9)
    cn.meta.update(celulas=len(celulas), lados=6, sobreposicao=0)
    return cn


def receita_rosa_ventos(t, p):     # 25 16 pontas com hierarquia R, 0.75R, 0.48R + aneis graduados
    cn = Cena(); N = 16; destaque = 0.5 + 0.5 * math.sin(t * 1.2)
    for nivel, cond, R, z in [(2, lambda k: k % 2 == 1, 0.48, 0.02), (1, lambda k: k % 4 == 2, 0.75, 0.04),
                              (0, lambda k: k % 4 == 0, 0.97, 0.06)]:
        for k in range(N):
            if not cond(k):
                continue
            th = k * TAU / N - math.pi / 2
            w = 0.16 / (1 + nivel * 0.5)
            lamina(cn, P(0.08, th - w), P(0.08, th + w), P(R, th), z, z + 0.05, "estrutura" if nivel else "acento",
                   (0.9 if nivel == 0 and destaque > 0.5 else 0.6) - 0.2 * nivel)
    for i, r in enumerate((0.32, 0.55, 0.82)):
        cn.fio([P(r, j * TAU / 120, 0.01) for j in range(121)], 0.004, "detalhe", 0.6)
        for j in range(64):
            a = j * TAU / 64 + t * 0.02 * (1 if i % 2 else -1)
            cn.fio([P(r, a, 0.012), P(r + (0.03 if j % 4 == 0 else 0.015), a, 0.012)], 0.003, "detalhe", 0.7)
    cn.esfera((0, 0, 0.12), 0.04, "acento", 1.0)
    cn.meta.update(pontas=16, eixos_principais=4, hierarquia=[1.0, 0.75, 0.48])
    return cn


def receita_lotus(t, p):           # 26 petalas pontudas w = sin^1.5, z = H sin(pi u / 2), internas mais em pe
    cn = Cena(); C = 5; ab = 0.5 - 0.5 * math.cos(t * 0.35)              # desabrochar e fechar
    for c in range(C):                                      # de fora para dentro
        n = N_(p, 16) if c < 2 else N_(p, 12)
        abert = (1 - c / C) * (0.75 + 0.25 * ab)
        L = (0.9 - 0.13 * c) * (0.55 + 0.45 * abert)
        H = 0.05 + 0.25 * (c / C) * (1.1 - 0.3 * ab)
        for i in range(n):
            ang = i * TAU / n + c * math.pi / n
            petala3d(cn, ang, 0.08, L, 0.12 - 0.01 * c, p=1.5, H=0.03, C=0.03, nu=5, l=c / (C - 1), z0=0.02 * c,
                     inclina=H)
    for i in range(12):
        a = i * TAU / 12
        cn.esfera(P(0.04, a, 0.3), 0.012, "acento", 1.0)
    cn.face([P(0.07, i * TAU / 20, 0.28) for i in range(20)], "detalhe", 0.7)
    cn.meta.update(camadas=C, pontudas=True, taca=True)
    return cn


def receita_engrenagem(t, p):      # 27 engrenagens com dentes trapezoidais, raios, w2 = -w1 N1/N2
    cn = Cena()
    eng = [(0.84, 0.96, N_(p, 60)), (0.6, 0.72, N_(p, 44)), (0.38, 0.5, N_(p, 30)), (0.18, 0.28, N_(p, 16))]
    w1 = 0.25
    for gi, (rb, rt, N) in enumerate(eng):
        w = w1 * (eng[0][2] / N) * (1 if gi % 2 == 0 else -1)
        rot = t * w
        z = 0.02 + 0.025 * gi
        for k in range(N):
            a0 = rot + k * TAU / N; d = TAU / N
            pts = [P(rb, a0, z), P(rb, a0 + d * 0.15, z), P(rt, a0 + d * 0.3, z + 0.01), P(rt, a0 + d * 0.7, z + 0.01),
                   P(rb, a0 + d * 0.85, z), P(rb, a0 + d, z)]
            cn.face(pts + [P(rb - 0.05, a0 + d, z), P(rb - 0.05, a0, z)], "estrutura", gi / 3)
        nr = 6 - gi
        for k in range(nr):                                 # raios estruturais
            a = rot + k * TAU / nr
            cn.face([P(rb - 0.06, a - 0.02, z - 0.01), P(rb - 0.06, a + 0.02, z - 0.01),
                     P(rb - 0.17 if gi < 3 else 0.02, a + 0.02, z - 0.01), P(rb - 0.17 if gi < 3 else 0.02, a - 0.02, z - 0.01)],
                    "detalhe", 0.5)
        cn.fio([P(rb - 0.05, i * TAU / 90 + rot, z + 0.001) for i in range(91)], 0.006, "detalhe", 0.8)
    cn.esfera((0, 0, 0.14), 0.05, "acento", 1.0)
    cn.meta.update(engrenagens=len(eng), dentes=[e[2] for e in eng], relacao="w2 = -w1 N1/N2")
    return cn


def receita_portal(t, p):          # 28 aneis r = R q^j recuando em z = -D j, fluxo axial
    cn = Cena(); J = det(p, 18); q = 0.86; D = 0.09; N = 24; flux = (t * 0.35) % 1.0
    for jj in range(J, -1, -1):
        j = jj + 1 - flux                                    # os aneis andam para fora e renascem no fundo
        r = 0.98 * q ** j; z = -D * j
        rot = j * 0.17 + t * 0.1 * (1 if jj % 2 else -1)
        larg = 0.05 * q ** j
        for k in range(N):
            a0 = rot + k * TAU / N; a1 = a0 + TAU / N * 0.82
            cn.face([P(r, a0, z), P(r + larg, a0, z + 0.01), P(r + larg, a1, z + 0.01), P(r, a1, z)], "estrutura",
                    1 - min(1, j / J))
    cn.meta.update(aneis=J, q=q, profundidade=round(D * J, 2))
    return cn


RECEITAS = {
    "Estrelas Concentricas": receita_estrelas, "Pontilhismo Digital": receita_pontilhismo,
    "Estrela + Pontos": receita_estrela_pontos, "Coroa de Espinhos": receita_coroa_espinhos,
    "Aneis de Fogo": receita_aneis_fogo, "Teia Cristalina": receita_teia_cristalina,
    "Olho Cosmico": receita_olho_cosmico, "Pavao Tribal": receita_pavao_tribal,
    "Petalas Dentadas": receita_petalas_dentadas, "Flor Classica": receita_flor_classica,
    "Dentes Afiados": receita_dentes, "Jardim Mistico": receita_jardim, "Mandala Suave": receita_suave,
    "Girassol Infinito": receita_girassol, "Renda Fina": receita_renda, "Constelacao": receita_constelacao,
    "Vortex Hipnotico": receita_vortice, "Teia de Aranha": receita_teia_aranha, "Floco de Neve": receita_floco,
    "Yantra Sagrado": receita_yantra, "Labirinto Circular": receita_labirinto, "Explosao Estelar": receita_explosao,
    "Ondas Concentricas": receita_ondas, "Colmeia Hexagonal": receita_colmeia, "Rosa dos Ventos": receita_rosa_ventos,
    "Mandala Lotus": receita_lotus, "Engrenagem Mistica": receita_engrenagem, "Portal Dimensional": receita_portal,
}
NOMES_RECEITAS = list(RECEITAS)

# animacao propria de cada familia (manual 37): o que cada receita faz com t, para o diagnostico
ANIMACOES = {
    "Estrelas Concentricas": "contrarrotacao + expansao", "Pontilhismo Digital": "ondas de pontos + pulsacao",
    "Estrela + Pontos": "rotacao + percurso luminoso", "Coroa de Espinhos": "torcao lenta + flexao",
    "Aneis de Fogo": "oscilacao termica", "Teia Cristalina": "rotacao facetada", "Olho Cosmico": "dilatacao da pupila",
    "Pavao Tribal": "abertura das penas", "Petalas Dentadas": "abertura floral", "Flor Classica": "respiracao floral",
    "Dentes Afiados": "rotacao mecanica + altura alternada", "Jardim Mistico": "balanco dos ramos",
    "Mandala Suave": "expansao lenta", "Girassol Infinito": "fluxo de filotaxia + abertura",
    "Renda Fina": "rotacao lenta + percurso luminoso", "Constelacao": "cintilacao + paralaxe",
    "Vortex Hipnotico": "fluxo espiral em profundidade", "Teia de Aranha": "vibracao dos fios",
    "Floco de Neve": "rotacao lenta + crescimento", "Yantra Sagrado": "iluminacao sequencial",
    "Labirinto Circular": "percurso pelo caminho", "Explosao Estelar": "expansao radial + reciclagem",
    "Ondas Concentricas": "propagacao em Z", "Colmeia Hexagonal": "elevacao das celulas",
    "Rosa dos Ventos": "destaque dos eixos", "Mandala Lotus": "desabrochar", "Engrenagem Mistica": "rotacao mecanica",
    "Portal Dimensional": "fluxo axial",
}


# ============================================================ 15 VARIACOES (manual 29)
ESTRATEGIAS = {
    1: "multiplicacao de simetria", 2: "reducao de simetria", 3: "sobreposicao concentrica", 4: "torcao radial",
    5: "espelhamento", 6: "combinacao de dois modelos", 7: "combinacao alternada", 8: "subdivisao fractal",
    9: "expansao tridimensional", 10: "ondulacao geometrica", 11: "fragmentacao ornamental", 12: "trancado radial",
    13: "evolucao organica", 14: "reconstrucao multicamadas", 15: "sintese procedural avancada",
}
# so receitas com simetria propria entram em 01/02 (as outras nao mudariam)
_COM_N = ["Estrelas Concentricas", "Estrela + Pontos", "Teia Cristalina", "Petalas Dentadas", "Flor Classica",
          "Dentes Afiados", "Jardim Mistico", "Mandala Suave", "Renda Fina", "Vortex Hipnotico", "Teia de Aranha",
          "Mandala Lotus", "Engrenagem Mistica"]


def genoma_variacao(n, semente=None):
    """genoma (manual 29.2): fontes, estrategias, semente, geracao. Deterministico pela semente."""
    if type(n) is not int or n not in ESTRATEGIAS:
        raise ValueError("variação fora do catálogo (1–15)")
    s = 7000 + n * 131 if semente is None else int(semente)
    rng = random.Random(s)
    if n in (1, 2):
        fontes = [rng.choice(_COM_N)]
        estr = [n]
    elif n in (6, 7):
        fontes = rng.sample(NOMES_RECEITAS, 2); estr = [n]
    elif n == 14:
        fontes = rng.sample(NOMES_RECEITAS, rng.randint(3, 5)); estr = [14]
    elif n == 15:
        fontes = rng.sample(NOMES_RECEITAS, 2)
        estr = [rng.choice([6, 7])] + rng.sample([4, 5, 9, 10, 11, 12, 13], rng.randint(1, 3))
    else:
        fontes = [rng.choice(NOMES_RECEITAS)]; estr = [n]
    return dict(id="Variacao %02d" % n, fontes=fontes, estrategias=estr,
                nomes=[ESTRATEGIAS[e] for e in estr], semente=s, geracao=1,
                intensidade=round(0.05 + 0.25 * rng.random(), 3))


def _polar_map(f):
    def g(x, y, z):
        r, th = math.hypot(x, y), math.atan2(y, x)
        r, th, z = f(r, th, z)
        return (r * math.cos(th), r * math.sin(th), z)
    return g


def _aplicar(cn, e, g, t, rng):
    k = g["intensidade"]
    if e == 4:
        a = 1.2 + 4 * k
        cn.mapear(_polar_map(lambda r, th, z: (r, th + a * r ** 1.3, z)))
    elif e == 5:
        al = TAU / 8
        def esp(r, th, z):
            s = math.floor((th % TAU) / al)
            if s % 2:
                th = s * al + (al - ((th % TAU) - s * al))
            return r, th, z
        cn.mapear(_polar_map(esp))
    elif e == 9:
        H = 0.15 + 0.6 * k
        cn.mapear(lambda x, y, z: (x, y, z + H * max(0.0, 1 - math.hypot(x, y)) ** 1.5))
    elif e == 10:
        m = 5 + int(rng.random() * 6); A = 0.04 + 0.12 * k
        cn.mapear(_polar_map(lambda r, th, z: (r * (1 + A * math.sin(m * th + t * 0.6)), th, z)))
    elif e == 11:
        novas = []
        for f in cn.faces:
            pts = f[0]
            cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts); cz = sum(q[2] for q in pts) / len(pts)
            if len(pts) < 4 or len(novas) > 6000:
                novas.append(f); continue
            for i in range(len(pts)):                       # leque de triangulos, cada um encolhido: mesmo contorno, em pedacos
                a, b = pts[i], pts[(i + 1) % len(pts)]
                tri = [(cx, cy, cz), a, b]
                mx = sum(q[0] for q in tri) / 3; my = sum(q[1] for q in tri) / 3; mz = sum(q[2] for q in tri) / 3
                novas.append([[(mx + (q[0] - mx) * 0.72, my + (q[1] - my) * 0.72, mz + (q[2] - mz) * 0.72) for q in tri],
                              f[1], f[2], f[3], f[4]])
        cn.faces = novas
        fios = []
        for f in cn.fios:                                   # fios viram tracejado
            pts = f[0]
            if len(pts) == 2:
                (x0, y0, z0), (x1, y1, z1) = pts
                pts = [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u) for u in [i / 6 for i in range(7)]]
            for i in range(0, len(pts) - 1, 2):
                fios.append([pts[i:i + 2], f[1], f[2], f[3], f[4]])
        cn.fios = fios
    elif e == 12:
        a = 0.8 + 2 * k
        outra = Cena(); outra.faces = [[list(f[0]), f[1], f[2], f[3], f[4]] for f in cn.faces]
        outra.fios = [[list(f[0]), f[1], f[2], f[3], f[4]] for f in cn.fios]
        outra.esferas = [[e2[0], e2[1], e2[2], e2[3], e2[4]] for e2 in cn.esferas]
        cn.mapear(_polar_map(lambda r, th, z: (r, th + a * r, z + 0.04 * math.sin(8 * th))))
        outra.mapear(_polar_map(lambda r, th, z: (r * 0.97, th - a * r, z - 0.04 * math.sin(8 * th))))
        cn.juntar(outra)
    elif e == 13:                                           # crescimento organico: o contorno respira e se deforma
        A = 0.10 + 0.15 * k; sd = (g["semente"] % 97) * 0.37
        cn.mapear(_polar_map(lambda r, th, z: (r * (1 + A * _ruido(th * 3 + sd, r * 6, t * 0.2)),
                                               th + A * 0.8 * _ruido(r * 5 - sd, th * 2), z + A * 0.4 * _ruido(r * 4, th * 3, sd))))
    return cn


def receita_variacao(n, t, p, semente=None):
    g = genoma_variacao(n, semente)
    rng = random.Random(g["semente"])
    fontes = g["fontes"]; e0 = g["estrategias"][0]
    if e0 in (1, 2):
        pp = dict(p, kN=(rng.choice([2, 3]) if e0 == 1 else 1 / rng.choice([2, 3])))
        cn = RECEITAS[fontes[0]](t, pp)
    elif e0 == 3:
        cn = Cena(); q = 0.62
        for j in range(3):
            s = q ** j
            c2 = RECEITAS[fontes[0]](t * (1 + 0.3 * j), dict(p, detalhe=p.get("detalhe", 1) * (0.7 if j else 0.8)))
            c2.mapear(lambda x, y, z, s=s, j=j: (x * s, y * s, z * s + 0.06 * j))
            cn.juntar(c2)
    elif e0 == 6:
        a = RECEITAS[fontes[0]](t, dict(p, detalhe=0.7)).mapear(lambda x, y, z: (x * 0.5, y * 0.5, z * 0.6 + 0.05))
        b = RECEITAS[fontes[1]](t, dict(p, detalhe=0.8)).filtrar(lambda r, th: r > 0.5)
        cn = b.juntar(a)
    elif e0 == 7:
        S = 8
        a = RECEITAS[fontes[0]](t, dict(p, detalhe=0.8)).filtrar(lambda r, th: int(((th % TAU) / TAU) * S) % 2 == 0)
        b = RECEITAS[fontes[1]](t, dict(p, detalhe=0.8)).filtrar(lambda r, th: int(((th % TAU) / TAU) * S) % 2 == 1)
        cn = a.juntar(b)
    elif e0 == 8:
        cn = RECEITAS[fontes[0]](t, dict(p, detalhe=0.8)).filtrar(lambda r, th: r < 0.62)
        for k in range(6):
            a = k * TAU / 6 + t * 0.05
            c2 = RECEITAS[fontes[0]](t, dict(p, detalhe=0.35))
            c2.mapear(lambda x, y, z, a=a: (0.76 * math.cos(a) + x * 0.22, 0.76 * math.sin(a) + y * 0.22, z * 0.4 + 0.03))
            cn.juntar(c2)
    elif e0 == 14:
        cn = Cena(); n_ = len(fontes)
        for i, f in enumerate(fontes):                       # cada fonte num anel: de dentro para fora
            r_a, r_b = i / n_, (i + 1) / n_
            c2 = RECEITAS[f](t, dict(p, detalhe=0.6)).filtrar(lambda r, th, r_a=r_a, r_b=r_b: r_a <= r < r_b)
            cn.juntar(c2)
    else:
        cn = RECEITAS[fontes[0]](t, p)
    for e in g["estrategias"]:
        if e in (4, 5, 9, 10, 11, 12, 13):
            _aplicar(cn, e, g, t, rng)
    cn.meta.update(genoma=g)
    return cn


def cena_de(nome, t, p=None, semente=None):
    p = dict(p or {})
    if nome in RECEITAS:
        return RECEITAS[nome](t, p)
    indice = indice_variacao(nome)
    if indice is not None:
        return receita_variacao(indice, t, p, semente)
    raise KeyError(nome)


def tem_receita(nome):
    return isinstance(nome, str) and (nome in RECEITAS or indice_variacao(nome) is not None)


# ============================================================ CAMERA, LUZ E DESENHO
_LUZ = (-0.38, -0.50, 0.78)
_ln = math.sqrt(sum(c * c for c in _LUZ)); _LUZ = tuple(c / _ln for c in _LUZ)


def desenhar(draw, cn, w, h, pal, t, incl_graus=0.0, giro=0.0, escala=1.0, dist=3.2):
    """camera + pintor + luz. pal: Paleta3D. Devolve quantas pecas foram desenhadas."""
    cx, cy = w / 2, h / 2
    S = min(w, h) * 0.465 * escala
    a = math.radians(incl_graus); ca, sa = math.cos(a), math.sin(a)
    cg, sg = math.cos(giro), math.sin(giro)
    metal = pal.mat["metal"] > 0.5; brilho_exp = 4 + int(40 * (1 - pal.mat["rug"]))

    def cam(x, y, z):
        x, y = x * cg - y * sg, x * sg + y * cg
        y2 = y * ca - z * sa
        z2 = y * sa + z * ca
        f = dist / (dist - z2) if z2 < dist - 0.2 else dist / 0.2
        return cx + x * f * S, cy + y2 * f * S, z2, f

    itens = []
    for pts, papel, l, al, _b in cn.faces:
        normal = normal_face(pts)
        if normal is None:
            continue  # GEO-001: contorno degenerado ou inválido
        nx, ny, nz = normal
        pr = [cam(*q) for q in pts]
        nx, ny = nx * cg - ny * sg, nx * sg + ny * cg
        ny, nz = ny * ca - nz * sa, ny * sa + nz * ca
        if nz < 0:
            nx, ny, nz = -nx, -ny, -nz
        dif = max(0.0, nx * _LUZ[0] + ny * _LUZ[1] + nz * _LUZ[2])
        zm = sum(q[2] for q in pts) / len(pts)
        luz = 0.06 + 0.56 * dif + 0.7 * zm          # o que esta mais fundo recebe menos luz (oclusao simples)
        if metal:                                            # especular (Blinn): meio entre luz e olho (0,0,1)
            hx, hy, hz = _LUZ[0], _LUZ[1], _LUZ[2] + 1
            hn = math.sqrt(hx * hx + hy * hy + hz * hz)
            spec = max(0.0, (nx * hx + ny * hy + nz * hz) / hn) ** brilho_exp
            luz += 0.45 * spec
        mx = sum(q[0] for q in pts) / len(pts); my = sum(q[1] for q in pts) / len(pts)
        zc = sum(q[2] for q in pr) / len(pr)
        itens.append((zc, 0, pr, papel, l, al, luz, math.hypot(mx, my), math.atan2(my, mx), None))
    for pts, larg, papel, l, al in cn.fios:
        pr = [cam(*q) for q in pts]
        zc = sum(q[2] for q in pr) / len(pr) + 0.0005
        mx = sum(q[0] for q in pts) / len(pts); my = sum(q[1] for q in pts) / len(pts)
        zz = sum(q[2] for q in pts) / len(pts)
        itens.append((zc, 1, pr, papel, l, al, 0.5 + 1.5 * zz, math.hypot(mx, my), math.atan2(my, mx), larg))
    for pt, raio, papel, l, al in cn.esferas:
        pr = cam(*pt)
        itens.append((pr[2] + 0.001, 2, pr, papel, l, al, 0.5 + 1.5 * pt[2], math.hypot(pt[0], pt[1]),
                      math.atan2(pt[1], pt[0]), raio))
    itens.sort(key=lambda it: (it[0], it[1]))
    for zc, tipo, pr, papel, l, al, luz, r, th, extra in itens:
        luz = 0.0 if luz < 0 else 1.0 if luz > 1 else luz
        c = pal.cor(r, th, l, t, luz, papel)
        A = int(255 * (0.0 if al < 0 else 1.0 if al > 1 else al))
        if tipo == 0:
            cb = pal.cor(r, th, l, t, max(0.0, luz - 0.2), papel)       # aresta um tom abaixo: separa as faces
            draw.polygon([(q[0], q[1]) for q in pr], fill=(int(c[0]), int(c[1]), int(c[2]), A),
                         outline=(int(cb[0]), int(cb[1]), int(cb[2]), max(1, A - 1)))   # A-1: a aresta sempre e desenhada
        elif tipo == 1:
            fm = sum(q[3] for q in pr) / len(pr)
            wpx = max(1, int(round(extra * S * fm)))
            draw.line([(q[0], q[1]) for q in pr], fill=(int(c[0]), int(c[1]), int(c[2]), A), width=wpx, joint="curve")
        else:
            x, y, _, f = pr
            rp = max(0.6, extra * S * f)
            draw.ellipse([x - rp, y - rp, x + rp, y + rp], fill=(int(c[0]), int(c[1]), int(c[2]), A))
            if rp >= 3:                                      # esfera: reflexo pequeno do lado da luz
                c2 = pal.cor(r, th, l, t, min(1.0, luz + 0.35), papel)
                hr = rp * 0.42; hx, hy = x - rp * 0.32, y - rp * 0.36
                draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(int(c2[0]), int(c2[1]), int(c2[2]), A))
    return len(itens)


def assinatura(cn):
    """assinatura estrutural (manual 29.3: detectar repeticoes identicas)."""
    hist = [0] * 10
    for pts, *_ in cn.faces:
        x = sum(q[0] for q in pts) / len(pts); y = sum(q[1] for q in pts) / len(pts)
        hist[min(9, int(math.hypot(x, y) * 10))] += 1
    return (len(cn.faces), len(cn.fios), len(cn.esferas), tuple(hist))


def conferir_geometria(cn):
    """GEO-001/006: sem NaN, sem infinito, sem face de area zero. Devolve lista de problemas."""
    prob = []
    for nome, lista in (("face", cn.faces), ("fio", cn.fios)):
        for item in lista:
            if nome == "face" and normal_face(item[0]) is None:
                prob.append("face degenerada ou com coordenada invalida")
                continue
            for q in item[0]:
                if any(math.isnan(v) or math.isinf(v) for v in q):
                    prob.append(nome + " com coordenada invalida"); break
    for e in cn.esferas:
        if any(math.isnan(v) or math.isinf(v) for v in e[0]) or not (math.isfinite(e[1]) and e[1] > 0):
            prob.append("esfera invalida")
    return prob


# ============================================================ LIGACAO COM O PROGRAMA (engine_mandala)
def paleta_de_matizes(nome, matizes):
    """paleta sem cores do manual (lista de matizes vinda de fora): monta 5 tons de cada matiz em ordem de luz."""
    if nome in PALETAS3D:
        return Paleta3D(nome)
    p = Paleta3D("Dourado Real")
    hs = list(matizes or [40])
    st = []
    for i in range(5):
        h = hs[i % len(hs)] / 360.0
        rr, gg, bb = colorsys.hls_to_rgb(h, 0.12 + 0.18 * i, 0.75)
        st.append((rr * 255, gg * 255, bb * 255))
    p.nome, p.regra, p.st, p.grupos, p.mat = nome or "matizes", "mascara", st, {}, MATERIAIS["padrao"]
    return p


def tempo_movimento(t, cfg):
    """manual 37: movimento normal, reduzido (mais lento e mais curto) ou estatico (quadro parado)."""
    mv = (cfg or {}).get("movimento", "normal")
    if mv == "estatico":
        return 3.0
    if mv == "reduzido":
        return 3.0 + (t - 3.0) * 0.3
    return t


def cena_cfg(cfg, t):
    """monta a cena de um estilo do catalogo (cfg com 'receita') ou de um padrao gerado a partir dele
    (cfg com 'estrategias' extras do manual, semente e detalhe)."""
    nome = cfg["receita"]
    p = dict(detalhe=float(cfg.get("detalhe", 1.0)), semente=int(cfg.get("semente", 21)))
    cn = cena_de(nome, t, p, cfg.get("semente_variacao"))
    extras = [e for e in cfg.get("estrategias", []) if e in (4, 5, 9, 10, 11, 12, 13)]
    if extras:
        g = dict(intensidade=float(cfg.get("intensidade", 0.15)), semente=int(cfg.get("semente", 21)))
        rng = random.Random(g["semente"])
        for e in extras:
            _aplicar(cn, e, g, t, rng)
    return cn


def render_cfg(draw, t, w, h, pal3d, cfg):
    t = tempo_movimento(t, cfg)
    cn = cena_cfg(cfg, t)
    return desenhar(draw, cn, w, h, pal3d, t, float(cfg.get("inclinacao", 0.0)), float(cfg.get("giro", 0.0)),
                    float(cfg.get("escala", 1.0)))


def lut_da_paleta(pal3d):
    """degrade 256 tons (escuro -> claro) da paleta, para os 3 especiais HTML ganharem a identidade da paleta."""
    st = pal3d.st
    if pal3d.grupos:
        st = pal3d.grupos.get("detalhe", st)[:2] + pal3d.grupos.get("estrutura", st)[1:]
    return [Paleta3D._g(st, i / 255.0) for i in range(256)]


def remapear(ink, pal3d):
    """troca a cor de cada pixel pela cor da paleta com a mesma luminosidade (mantem o desenho e a transparencia)."""
    from PIL import Image
    lut = lut_da_paleta(pal3d)
    r, g, b, a = ink.split()
    L = Image.merge("RGB", (r, g, b)).convert("L")
    L = L.point(lambda v: min(255, int(v * 1.15)))        # os especiais desenham meio-tons: puxa um pouco para cima
    canais = [L.point([int(c[k]) for c in lut]) for k in range(3)]
    return Image.merge("RGBA", canais + [a])


def emissao(pal3d):
    """forca do brilho difuso (bloom) pelo material: metal quase nada, neon e fogo um pouco (manual 36: sem bloom em excesso)."""
    return pal3d.mat["emite"]


def diagnostico(nome, nome_paleta, tam=520, t=3.0):
    """modo diagnostico (manual): vista de frente, vista inclinada, faixa da paleta e os numeros do modelo."""
    from PIL import Image, ImageDraw
    pal = Paleta3D(nome_paleta) if nome_paleta in PALETAS3D else Paleta3D("Psicodelico (HSL vivo)")
    W = tam * 2 + 30
    im = Image.new("RGB", (W, tam + 210), (10, 9, 14))
    for k, incl in enumerate((0.0, 55.0)):
        q = Image.new("RGBA", (tam, tam), (10, 9, 14, 255))
        cn = cena_de(nome, t, {})
        desenhar(ImageDraw.Draw(q), cn, tam, tam, pal, t, incl)
        im.paste(q.convert("RGB"), (10 + k * (tam + 10), 10))
    d = ImageDraw.Draw(im)
    y = tam + 22
    for i, c in enumerate(pal.st):
        d.rectangle([10 + i * 60, y, 64 + i * 60, y + 30], fill=tuple(int(v) for v in c))
    cn = cena_de(nome, t, {})
    meta = dict(cn.meta); meta.pop("genoma", None)
    linhas = ["modelo: %s   paleta: %s   regra de cor: %s" % (nome, pal.nome, pal.regra),
              "pecas: %d faces, %d fios, %d esferas   animacao: %s" % (len(cn.faces), len(cn.fios), len(cn.esferas),
                                                                        ANIMACOES.get(nome, "da estrategia")),
              "medidas: " + ", ".join("%s=%s" % kv for kv in list(meta.items())[:8])]
    if nome.startswith("Variacao "):
        g = genoma_variacao(int(nome.split()[-1]))
        linhas.append("genoma: fontes=%s  estrategias=%s  semente=%d" % (", ".join(g["fontes"]), ", ".join(g["nomes"]), g["semente"]))
    prob = conferir_geometria(cn)
    linhas.append("geometria: " + ("ok" if not prob else "; ".join(prob[:3])))
    for i, s in enumerate(linhas):
        d.text((10, y + 42 + i * 20), s[:150], fill=(225, 220, 210))
    return im
