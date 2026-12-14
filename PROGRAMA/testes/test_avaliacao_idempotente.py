"""Idempotência de avaliações: dados sintéticos, sem executar o grafo."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import aprendizado as A


class AvaliacaoIdempotente(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arq = Path(pasta.name) / "aprendizado.json"
        p = patch.object(A, "ARQ", str(self.arq))
        p.start()
        self.addCleanup(p.stop)
        self.id = "a" * 32

    def registrar(self, nota=4, ident=None):
        return A.registrar_avaliacao({"nome":"Teste"}, nota, 7, "Comentário",
                                     self.id if ident is None else ident)

    def test_reenvio(self):
        a, novo = self.registrar()
        original = self.arq.read_bytes()
        b, repetido = self.registrar()
        self.assertTrue(novo)
        self.assertFalse(repetido)
        self.assertEqual(a, b)
        self.assertEqual(self.arq.read_bytes(), original)
        self.assertEqual(A.estatisticas()["total"], 1)

    def test_concorrencia(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            resultados = list(pool.map(lambda _: self.registrar(), range(100)))
        self.assertEqual(sum(novo for _, novo in resultados), 1)
        self.assertEqual(A.estatisticas()["total"], 1)

    def test_conflito(self):
        self.registrar()
        original = self.arq.read_bytes()
        with self.assertRaises(ValueError):
            self.registrar(nota=5)
        self.assertEqual(self.arq.read_bytes(), original)

    def test_identificadores_invalidos(self):
        for ident in ("", "a"*31, "G"*32, 12, []):
            with self.assertRaises(ValueError):
                self.registrar(ident=ident)
        self.assertFalse(self.arq.exists())

    def test_falha_gravacao(self):
        with patch.object(A.os, "replace", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                self.registrar()
        self.assertFalse(self.arq.exists())
        self.assertTrue(self.registrar()[1])

    def test_legado_e_distintos(self):
        A.avaliar({}, 3, 5)
        self.registrar()
        self.registrar(ident="b"*32)
        self.assertEqual(A.estatisticas()["total"], 3)

    def test_impressao(self):
        a = A.impressao_pedido({"a":1,"b":2}, 4, 7, "")
        b = A.impressao_pedido({"b":2,"a":1}, 4, 7, "")
        self.assertEqual(a, b)
        self.assertNotEqual(a, A.impressao_pedido({"a":2,"b":2}, 4, 7, ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
