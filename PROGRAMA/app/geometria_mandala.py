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
    if n < 3:
        return None
    for p in pts:
        if len(p) != 3 or not (math.isfinite(p[0]) and math.isfinite(p[1]) and math.isfinite(p[2])):
            return None
    a, b, c = pts[0], pts[n // 3], pts[2 * n // 3]
    ax, ay, az = a
    ux, uy, uz = b[0] - ax, b[1] - ay, b[2] - az
    vx, vy, vz = c[0] - ax, c[1] - ay, c[2] - az
    x, y, z = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    # A área global também detecta contornos que se cancelam.
    # Cada vértice é transladado uma única vez, sem listas temporárias.
    nx = ny = nz = 0.0
    px = py = pz = 0.0
    for q in pts[1:]:
        qx, qy, qz = q[0] - ax, q[1] - ay, q[2] - az
        nx += py*qz - pz*qy
        ny += pz*qx - px*qz
        nz += px*qy - py*qx
        px, py, pz = qx, qy, qz
    # A última aresta termina na origem transladada; seu produto é zero.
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
