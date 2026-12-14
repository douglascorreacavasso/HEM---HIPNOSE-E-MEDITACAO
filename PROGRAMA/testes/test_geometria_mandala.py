# -*- coding: utf-8 -*-
"""Regressão da geometria, independente de Pillow e da interface."""
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from geometria_mandala import normal_face, indice_variacao


class Geometria(unittest.TestCase):
    def test_normal_historica(self):
        self.assertEqual(normal_face([(0,0,0),(1,0,0),(1,1,0),(0,1,0)]), (0,0,1))

    def test_ponta_repetida(self):
        self.assertEqual(normal_face([(0,0,0),(0,0,0),(1,0,0),(0,1,0)]), (0,0,1))

    def test_colinear_parcial(self):
        self.assertEqual(normal_face([(0,0,0),(1,0,0),(2,0,0),(2,1,0),(0,1,0)]), (0,0,1))

    def test_degenerados(self):
        for pts in ([], [(0,0,0)]*4, [(i,0,0) for i in range(4)],
                    [(0,0,0),(1,1,0),(0,1,0),(1,0,0)],
                    [(0,0,0),(1,0,0),(0,float("nan"),0)],
                    [(0,0,0),(float("inf"),0,0),(0,1,0)]):
            self.assertIsNone(normal_face(pts))

    def test_rotacoes(self):
        rng = random.Random(20261214)
        for _ in range(10000):
            a = rng.uniform(-math.pi, math.pi)
            b = rng.uniform(-math.pi, math.pi)
            def rot(x,y,z):
                yy, zz = y*math.cos(a)-z*math.sin(a), y*math.sin(a)+z*math.cos(a)
                return x*math.cos(b)+zz*math.sin(b), yy, -x*math.sin(b)+zz*math.cos(b)
            pts = [rot(*p) for p in [(0,0,0),(0,0,0),(1,0,0),(0,1,0)]]
            expected = rot(0,0,1)
            n = normal_face(pts)
            self.assertIsNotNone(n)
            self.assertAlmostEqual(math.hypot(*n), 1, places=10)
            self.assertAlmostEqual(sum(x*y for x,y in zip(n,expected)), 1, places=10)

    def test_variacoes(self):
        for n in range(1,16):
            self.assertEqual(indice_variacao("Variacao %02d" % n), n)
        for name in (None, "", "Variacao 0", "Variacao 16", "Variacao -1",
                     "Variacao 999999", "Variacao 1 extra", "Variacao ١"):
            self.assertIsNone(indice_variacao(name))


if __name__ == "__main__":
    unittest.main(verbosity=2)
