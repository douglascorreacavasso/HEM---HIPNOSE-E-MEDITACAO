# -*- coding: utf-8 -*-
"""Homologação do catálogo 3D com Pillow, sem abrir a interface."""
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import mandala3d as M
from geometria_mandala import normal_face


def normal_referencia(pts):
    """Implementação de referência do lote 16, anterior à otimização."""
    n = len(pts)
    if n < 3 or any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in pts):
        return None
    a, b, c = pts[0], pts[n // 3], pts[2 * n // 3]
    u = tuple(b[i] - a[i] for i in range(3))
    v = tuple(c[i] - a[i] for i in range(3))
    x, y, z = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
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


class Catalogo(unittest.TestCase):
    def test_catalogo_renderizado(self):
        nomes = M.NOMES_RECEITAS + [f'Variacao {n:02d}' for n in range(1, 16)]
        self.assertEqual(len(set(nomes)), 43)
        pal = M.Paleta3D('Dourado Real')
        quadros = 0
        for nome in nomes:
            for t in (0.0, 3.0):
                with self.subTest(modelo=nome, tempo=t):
                    cena = M.cena_de(nome, t, {'detalhe': 1.0})
                    self.assertGreater(cena.total(), 0)
                    self.assertEqual(M.conferir_geometria(cena), [])
                    for pts, *_ in cena.faces:
                        self.assertEqual(normal_face(pts), normal_referencia(pts))
                    for angulo in (0, 55):
                        def quadro(fn):
                            im = Image.new('RGBA', (240, 240), (10, 9, 14, 255))
                            with patch.object(M, 'normal_face', fn):
                                count = M.desenhar(ImageDraw.Draw(im), cena, 240, 240, pal, t, angulo)
                            return count, im
                        n0, antes = quadro(normal_referencia)
                        n1, depois = quadro(normal_face)
                        self.assertGreater(n1, 0)
                        self.assertEqual(n0, n1)
                        self.assertGreater(len(depois.getcolors(240*240)), 1)
                        self.assertEqual(antes.tobytes(), depois.tobytes())
                        quadros += 1
        self.assertEqual(quadros, 172)

    def test_normais_limite(self):
        for pts in ([], [(0,0,0)]*4, [(0,0,0),(0,0,0),(1,0,0),(0,1,0)],
                    [(0,0,0),(1,1,0),(0,1,0),(1,0,0)],
                    [(0,0,0),(1,0,0),(0,float('nan'),0)]):
            self.assertEqual(normal_face(pts), normal_referencia(pts))


if __name__ == '__main__':
    unittest.main(verbosity=2)
