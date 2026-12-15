"""Testes do importador GEP em banco temporário. Sem dados pessoais."""
import os
import sys
import tempfile
import unittest
import sqlite3
from contextlib import closing
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
from unittest.mock import patch
import preferencias_grafo as P
import grafo_aprendizado as GA
from validar_gep import carregar, validar

def row(method="visual", goal="relax", comfort=5):
    return dict(goal=goal, method=method, comfort=comfort, focus=4, repeat=5)

def doc(rows):
    return dict(schema=2, ratings=rows)

class TestPreferenciasGrafo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = patch.object(GA, "ARQ", str(Path(self.tmp.name) / "test.gep.sqlite"))
        self.patch.start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.patch.stop)

    def test_vazio_nao_cria_banco(self):
        self.assertIsNone(P.atual())
        with self.assertRaises(ValueError):
            P.importar(doc([]))
        self.assertFalse(Path(GA.ARQ).exists())

    def test_legado(self):
        r = row()
        del r["goal"]
        s = P.importar(dict(schema=1, ratings=[r]))
        self.assertEqual(s["groups"][0]["methods"][0]["n"], 1)
        self.assertEqual(s["groups"][1]["methods"][0]["n"], 0)

    def test_isolamento_e_desconforto(self):
        rows = [row(m) for m in P.METHODS for _ in range(2)]
        rows += [row("visual", comfort=1), row("visual", "focus")]
        s = P.importar(doc(rows))
        self.assertEqual(s["groups"][1]["preferred"], ["text", "quiet"])
        self.assertEqual(s["groups"][2]["preferred"], [])
        self.assertEqual(GA.pulso(), {})

    def test_repeticao_e_ordem(self):
        rows = [row(), row("quiet"), row()]
        a = P.importar(doc(rows))
        b = P.importar(doc(list(reversed(rows))))
        self.assertEqual(a["id"], b["id"])
        self.assertTrue(b["reutilizado"])
        with closing(sqlite3.connect(GA.ARQ)) as con, con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM gep_episodios").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM gep_arestas").fetchone()[0], 2)

    def test_fotografias_nao_somadas(self):
        a = P.importar(doc([row()]))
        b = P.importar(doc([row(), row()]))
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(P.atual()["total"], 2)
        P.importar(doc([row()]))
        self.assertEqual(P.atual()["total"], 1)
        with closing(sqlite3.connect(GA.ARQ)) as con, con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM gep_episodios").fetchone()[0], 2)

    def test_invalido_preserva_fotografia(self):
        a = P.importar(doc([row()]))
        for bad in [doc([row(), row(comfort=True)]), doc([row("foo")]), doc([row(goal="foo")]), {"schema": True, "ratings":[row()]}]:
            with self.assertRaises(ValueError):
                P.importar(bad)
        self.assertEqual(P.atual()["id"], a["id"])

    def test_rollback(self):
        a = P.importar(doc([row()]))
        with closing(sqlite3.connect(GA.ARQ)) as con, con:
            con.execute("CREATE TRIGGER falha_snapshot BEFORE INSERT ON gep_episodios BEGIN SELECT RAISE(ABORT,'teste'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            P.importar(doc([row("text")]))
        self.assertEqual(P.atual()["id"], a["id"])
        with closing(sqlite3.connect(GA.ARQ)) as con, con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM gep_nos").fetchone()[0], 2)

    def test_contrato_preservado(self):
        GA.aprender_preferencia("tema", "livre", "teste")
        antes = GA.pulso()
        P.importar(doc([row(m, g) for g in P.GOALS for m in P.METHODS]))
        self.assertEqual(antes, GA.pulso())
        errors, warnings = validar(carregar(GA.ARQ))
        self.assertEqual(errors, [])

    def test_validador_libera_arquivo(self):
        P.importar(doc([row()]))
        original = Path(GA.ARQ)
        # '?' é reservado no Windows; '#' e '%' são válidos nos três sistemas.
        destino = original.with_name("grafo #50% espaço.gep.sqlite")
        original.rename(destino)
        antes = destino.read_bytes()
        errors, warnings = validar(carregar(destino))
        self.assertEqual(errors, [])
        self.assertEqual(destino.read_bytes(), antes)
        destino.unlink()
        self.assertFalse(destino.exists())

    def test_validador_libera_em_erro(self):
        caminho = Path(self.tmp.name) / "incompleto.gep.sqlite"
        with closing(sqlite3.connect(caminho)) as con, con:
            con.execute("CREATE TABLE gep_meta(chave, valor)")
        with self.assertRaises(sqlite3.OperationalError):
            carregar(caminho)
        caminho.unlink()
        self.assertFalse(caminho.exists())

    def test_limite(self):
        with self.assertRaises(ValueError):
            P.importar(doc([row()] * (P.MAX_ROWS + 1)))

if __name__ == "__main__":
    unittest.main(verbosity=2)
