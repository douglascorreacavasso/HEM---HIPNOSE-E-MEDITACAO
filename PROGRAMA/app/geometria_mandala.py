# -*- coding: utf-8 -*-
"""Validação geométrica das faces das mandalas, sem dependências externas."""
import math


def normal_face(pts):
    """Normal unitária; preserva a normal histórica quando ela é válida.

    Se os três pontos escolhidos coincidirem ou forem colineares, usa
    o vetor de área de Newell, que considera todo o contorno da face.
    Retorna None para contorno degenerado ou coordenada não finita.
    """
    n = len(pts)
    if n < 3 or any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in pts):
        return None
    a, b, c = pts[0], pts[n // 3], pts[2 * n // 3]
    u = tuple(b[i] - a[i] for i in range(3))
    v = tuple(c[i] - a[i] for i in range(3))
    x, y, z = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
    # A área global também detecta contornos que se cancelam.
    nx = ny = nz = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        px, py, pz = (p[i] - a[i] for i in range(3))
        qx, qy, qz = (q[i] - a[i] for i in range(3))
        nx += py*qz - pz*qy
        ny += pz*qx - px*qz
        nz += px*qy - py*qx
    area = math.hypot(nx, ny, nz)
    if not math.isfinite(area) or area < 1e-12:
        return None
    norma = math.hypot(x, y, z)
    if not math.isfinite(norma) or norma < 1e-12:
        x, y, z, norma = nx, ny, nz, area
    return x / norma, y / norma, z / norma


def indice_variacao(nome):
    """Aceita somente os quinze modelos de variação previstos no catálogo."""
    if not isinstance(nome, str) or not nome.startswith("Variacao "):
        return None
    parte = nome[len("Variacao "):]
    if not parte.isascii() or not parte.isdecimal() or len(parte) > 2:
        return None
    n = int(parte)
    return n if 1 <= n <= 15 else None
