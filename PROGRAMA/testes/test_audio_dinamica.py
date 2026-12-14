"""Regressão da dinâmica de mixagem em arrays PCM estéreo reais (sem dispositivos)."""
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import estudio_audio as A

class Dinamica(unittest.TestCase):
    def test_picos_nas_bordas(self):
        for i in range(257):
            x = np.zeros((257, 2), np.float32)
            x[i] = [2.0, -1.0]
            y = A.limitador(x, teto=0.65)
            self.assertLessEqual(float(np.abs(y).max()), 0.650001)
            self.assertAlmostEqual(float(y[i, 1]), -float(y[i, 0]) / 2, places=6)

    def test_sinais_variados(self):
        rng = np.random.default_rng(20261214)
        for _ in range(10000):
            n = int(rng.integers(1, 513))
            teto = float(rng.uniform(0.1, 1))
            x = rng.normal(0, 1, (n, 2)).astype(np.float32)
            y = A.limitador(x, teto, float(rng.choice([0, 5, 20])), float(rng.choice([0, 30, 120])))
            self.assertEqual(y.shape, (n, 2))
            self.assertTrue(np.isfinite(y).all())
            self.assertLessEqual(float(np.abs(y).max()), teto + 1e-6)

    def test_sem_alterar_abaixo_teto(self):
        x = np.full((333, 2), 0.2, np.float32)
        np.testing.assert_array_equal(A.limitador(x.copy()), x)

    def test_fades_curtos_e_sobrepostos(self):
        for n in (1, 2, 17, 1000, 44101):
            x = A.fades(np.ones((n, 2), np.float32), 6, 10)
            self.assertTrue(np.isfinite(x).all())
            self.assertTrue((x >= 0).all() and (x <= 1).all())
            self.assertEqual(float(x[0, 0]), 0)
            self.assertEqual(float(x[-1, 1]), 0)

    def test_fades_longos_preservam_centro(self):
        x = A.fades(np.ones((1000, 2), np.float32), 0.001, 0.001)
        self.assertEqual(float(x[500, 0]), 1)
        self.assertEqual(float(x[0, 0]), 0)
        self.assertEqual(float(x[-1, 0]), 0)

    def test_vazio(self):
        x = np.empty((0, 2), np.float32)
        self.assertEqual(A.limitador(x).shape, (0, 2))
        self.assertEqual(A.fades(x, 6, 10).shape, (0, 2))

    def test_parametros_invalidos(self):
        for teto, ataque, solta in [(0, 5, 120), (2, 5, 120), (float('nan'), 5, 120), (.8, -1, 120), (.8, 5, -1)]:
            with self.assertRaises(ValueError):
                A.limitador(np.ones((64, 2), np.float32), teto, ataque, solta)

if __name__ == "__main__":
    unittest.main(verbosity=2)
