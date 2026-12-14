"""Testes reais de arrays estéreo e decodificação local FFmpeg."""
import sys
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import estudio_audio as A

class TestAudioLoop(unittest.TestCase):
    def test_constante_sem_soma(self):
        for k in (1, 2, 3, 20, 44101):
            a = np.tile(np.array([.3, -.6], np.float32), (k, 1))
            y = A._preencher_musica(a, k * 5 + 3)
            np.testing.assert_allclose(y, np.tile(a[0], (len(y), 1)), atol=1e-7)

    def test_transicao(self):
        a = np.linspace(-.7, .7, 200, dtype=np.float32)
        a = np.column_stack((a, -a))
        y = A._preencher_musica(a, 777)
        self.assertLess(float(np.abs(np.diff(y, axis=0)).max()), .03)
        np.testing.assert_allclose(y[:, 0], -y[:, 1])

    def test_variacoes(self):
        rng = np.random.default_rng(20261214)
        for _ in range(5000):
            k = int(rng.integers(1, 150))
            n = int(rng.integers(1, 600))
            a = rng.uniform(-1, 1, (k, 2)).astype(np.float32)
            y = A._preencher_musica(a, n)
            self.assertEqual(y.shape, (n, 2))
            self.assertTrue(np.isfinite(y).all())
            self.assertTrue((np.abs(y).max(axis=0) <= np.abs(a).max(axis=0) + 1e-6).all())

    def test_sem_loop_e_recorte(self):
        a = np.ones((10, 2), np.float32)
        y = A._preencher_musica(a, 17, False)
        np.testing.assert_array_equal(y[:10], a)
        self.assertFalse(y[10:].any())
        np.testing.assert_array_equal(A._preencher_musica(a, 3), a[:3])
        self.assertIsNone(A._preencher_musica(a[:0], 10))

    def test_ffmpeg_real(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'estéreo.wav'
            a = np.tile(np.array([8192, -16384], dtype='<i2'), (1000, 1))
            with wave.open(str(path), 'wb') as w:
                w.setparams((2, 2, A.SR, 0, 'NONE', 'not compressed'))
                w.writeframes(a.tobytes())
            y = A.carregar_musica(str(path), 3000)
            np.testing.assert_allclose(y, np.tile([.25, -.5], (3000, 1)), atol=1e-6)
            z = A.carregar_musica(str(path), 101)
            self.assertEqual(z.shape, (101, 2))
            np.testing.assert_allclose(z, np.tile([.25, -.5], (101, 1)), atol=1e-6)
            self.assertIsNone(A.carregar_musica(str(path) + '.missing', 10))

    def test_pico_final_e_rms(self):
        a = np.zeros((1003, 2), np.float32)
        a[-1] = 1
        b = np.full((17, 2), .5, np.float32)
        r = A.analisar({'curta': b}, a, pontos=10)
        self.assertEqual(len(r['onda']['total']), 10)
        self.assertEqual(r['onda']['total'][-1], 1)
        self.assertEqual(r['niveis']['total']['pico_db'], 0)
        self.assertEqual(r['niveis']['total']['rms_db'], round(20*np.log10(np.sqrt(1/1003)), 1))
        self.assertEqual(r['niveis']['curta']['rms_db'], -6.0)

    def test_analise_vazia_e_limites(self):
        a = np.empty((0, 2), np.float32)
        self.assertEqual(A.analisar({}, a)['onda'], {})
        with self.assertRaises(ValueError):
            A.analisar({}, a, 0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
