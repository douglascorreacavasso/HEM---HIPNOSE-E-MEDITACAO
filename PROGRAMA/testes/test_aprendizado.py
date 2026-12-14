"""Regressão do histórico local; somente dados sintéticos."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import aprendizado as A


class Historico(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arq = Path(self.tmp.name) / "dados" / "aprendizado.json"
        p = patch.object(A, "ARQ", str(self.arq))
        p.start()
        self.addCleanup(p.stop)

    def escrever(self, raw):
        self.arq.parent.mkdir(parents=True, exist_ok=True)
        self.arq.write_bytes(raw)

    def test_ausente(self):
        self.assertEqual(A.estatisticas()["total"], 0)
        self.assertEqual(A.sugestao({"voz": ["a", "b"]})["sugestao"], {})
        self.assertFalse(self.arq.exists())

    def test_historico_invalido_preservado(self):
        for raw in (b"{", b"[]", b"{}", b'{"avaliacoes":{}}',
                    b'{"avaliacoes":[null]}', b'{"avaliacoes":[{"nota":true,"profundidade":4}]}',
                    b'{"avaliacoes":[{"nota":6,"profundidade":4}]}',
                    b'{"avaliacoes":[{"nota":4,"profundidade":0}]}',
                    b'{"avaliacoes":[{"nota":4,"profundidade":NaN}]}',
                    b"\xff"):
            with self.subTest(raw=raw):
                self.escrever(raw)
                self.assertIn("aviso", A.estatisticas())
                self.assertEqual(A.sugestao({"voz":["a"]})["sugestao"], {})
                with self.assertRaises(RuntimeError):
                    A.avaliar({}, 5, 8)
                self.assertEqual(self.arq.read_bytes(), raw)

    def test_erro_leitura(self):
        with patch("builtins.open", side_effect=PermissionError("simulado")):
            self.assertIn("aviso", A.estatisticas())
            with self.assertRaises(RuntimeError):
                A.avaliar({}, 4, 6)

    def test_legado_e_estatisticas(self):
        self.escrever(b'{"avaliacoes":[{"nota":5,"profundidade":10,"voz":"a"}],"extra":123}')
        A.avaliar({"voz":{"modelo":"b"}}, 1, 1)
        e = A.estatisticas()
        self.assertEqual(e["total"], 2)
        self.assertEqual(e["media"], 50)
        self.assertEqual(e["por"]["voz"][0]["valor"], "a")
        self.assertEqual(json.loads(self.arq.read_text())["extra"], 123)
        self.assertEqual(A.sugestao({"voz":["a","b"],"dose":[]}, semente=0)["sugestao"], {"voz":"a"})

    def test_gravacao_atomica(self):
        A.avaliar({}, 3, 5)
        original = self.arq.read_bytes()
        with patch.object(A.os, "replace", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                A.avaliar({}, 4, 6)
        self.assertEqual(self.arq.read_bytes(), original)
        self.assertEqual(list(self.arq.parent.glob(".aprendizado-*")), [])

    def test_concorrencia(self):
        def avaliar(i):
            A.avaliar({"nome":str(i)}, 4, 7)
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(avaliar, range(80)))
        e = A.estatisticas()
        self.assertEqual(e["total"], 80)
        self.assertEqual(len({r["sessao"] for r in json.loads(self.arq.read_text())["avaliacoes"]}), 80)

    def test_aprendizado_sem_opcoes(self):
        A.avaliar({}, 4, 7)
        for seed in range(1000):
            r = A.sugestao({"voz":[], "tema":["livre"]}, semente=seed)
            self.assertEqual(r["sugestao"], {"tema":"livre"})
            self.assertEqual(r["total"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
