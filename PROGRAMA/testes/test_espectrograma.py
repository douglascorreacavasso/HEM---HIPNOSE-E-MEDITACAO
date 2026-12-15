"""Espectro estéreo, sinais sintéticos e PNG; sem dispositivos de áudio."""
import io
import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import estudio_audio as A


class Espectrograma(unittest.TestCase):
    def tom(self, bin_fft=93, amp=.5, n=8192):
        return amp * np.sin(2*np.pi*bin_fft*np.arange(n)/4096)

    def test_oposicao_de_fase(self):
        x = self.tom()
        a = np.column_stack((x, x))
        b = np.column_stack((x, -x))
        np.testing.assert_allclose(A._espectro_db(a, 35, 256), A._espectro_db(b, 35, 256), atol=1e-10)
        self.assertGreater(A._espectro_db(b, 35, 256).max(), -15)
        self.assertEqual(A.espectrograma(a, 35, 256), A.espectrograma(b, 35, 256))

    def test_silencio_e_nivel_absoluto(self):
        d = A._espectro_db(np.zeros((8192, 2)), 40, 128)
        np.testing.assert_array_equal(d, np.full((40, 128), -80.0))
        x = self.tom()
        alto = A._espectro_db(x, 20, 256)
        baixo = A._espectro_db(x*.1, 20, 256)
        self.assertAlmostEqual(float(alto.max()-baixo.max()), 20, places=8)

    def test_um_canal_e_duas_frequencias(self):
        x = self.tom(bin_fft=93)
        y = self.tom(bin_fft=371)
        mono = A._espectro_db(x, 32, 512)
        um = A._espectro_db(np.column_stack((x, np.zeros_like(x))), 32, 512)
        self.assertAlmostEqual(float(mono.max()-um.max()), 10*np.log10(2), places=8)
        d = A._espectro_db(np.column_stack((x,y)), 32, 512)
        f = np.geomspace(30, 16000, 512)
        for bin_fft in (93,371):
            hz = bin_fft*A.SR/4096
            perto = np.abs(f-hz) < 2*A.SR/4096
            self.assertTrue(perto.any())
            self.assertGreater(float(d[:,perto].max()), -20)

    def test_curto_e_vazio(self):
        for n in (1,2,17,4095,4096,8191):
            x = np.zeros((n,2), np.float32)
            png = A.espectrograma(x, 17, 21)
            with Image.open(io.BytesIO(png)) as im:
                im.load()
                self.assertEqual(im.size,(17,21))
                self.assertEqual(im.mode,"RGB")
        self.assertEqual(A.espectrograma(np.empty((0,2))), b"")

    def test_entrada_invalida(self):
        for x in (np.zeros((20,3)), np.zeros((20,0)), np.zeros((1,2,3)),
                  np.array([float("nan")]), np.array([float("inf")]), np.array([1j])):
            with self.assertRaises(ValueError):
                A._espectro_db(x, 4, 5)
        for w,h in ((0,5),(4097,2),(3,1025),(2.5,4)):
            with self.assertRaises(ValueError):
                A._espectro_db(np.zeros(4),w,h)

    def test_blocos_e_limites(self):
        x=self.tom(n=16000)
        d=A._espectro_db(x,65,80)
        self.assertEqual(d.shape,(65,80))
        self.assertTrue(np.isfinite(d).all())
        self.assertTrue(np.all((d>=-80)&(d<=0)))
        self.assertAlmostEqual(float(d[0].max()),float(d[-1].max()), places=2)


    def test_todos_bins_internos(self):
        # Tons alinhados à FFT, incluindo agudos entre pixels logarítmicos.
        for k in range(3, 1487):
            x = self.tom(bin_fft=k, n=4096)
            db = A._espectro_db(x, 1, 256)
            self.assertAlmostEqual(float(db.max()), 20*np.log10(.5), places=3)

    def test_janelas_repetidas(self):
        from unittest.mock import patch
        x = self.tom(n=4096)
        with patch.object(np.fft, "rfft", wraps=np.fft.rfft) as fft:
            d = A._espectro_db(x, 900, 256)
            self.assertEqual(fft.call_count, 1)
            self.assertEqual(fft.call_args.args[0].shape[0], 1)
        np.testing.assert_array_equal(d, np.repeat(d[:1], 900, axis=0))

    def test_amostra_invalida_entre_janelas(self):
        x = np.zeros((40000, 2))
        x[20000, 0] = np.nan
        with self.assertRaises(ValueError):
            A._espectro_db(x, 2, 8)

    def test_altura_unitaria(self):
        x = self.tom(bin_fft=1300)
        d = A._espectro_db(x, 4, 1)
        self.assertEqual(d.shape, (4, 1))
        np.testing.assert_allclose(d, 20*np.log10(.5), atol=1e-4)


if __name__=="__main__":
    unittest.main(verbosity=2)
