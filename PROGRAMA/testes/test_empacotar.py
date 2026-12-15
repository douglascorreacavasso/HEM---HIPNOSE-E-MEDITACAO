"""Verifica distribuição sem dados pessoais; usa fixtures e o checkout real."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("empacotar", ROOT / "PROGRAMA/ferramentas/empacotar.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class Pacote(unittest.TestCase):
    def test_lista_real(self):
        a = P.listar(ROOT)
        self.assertTrue(P.MINIMOS <= a.keys())
        for k in ("dados/aprendizado.json", "dados/falas_verificadas/xtts_ana/indice.json",
                  "app/web/app.js.antes_manual3d_07dez", "ferramentas/saida_testes/teste.json",
                  "sessoes/pessoal.hipnose.json", ".venv/Scripts/python.exe"):
            self.assertFalse(P.incluir(k))
            self.assertNotIn(k, a)

    def test_tres_sistemas(self):
        a = P.listar(ROOT)
        with tempfile.TemporaryDirectory() as d:
            for sistema in P.START:
                with self.subTest(sistema=sistema):
                    p = Path(d) / (sistema + ".zip")
                    P.gerar(a, sistema, "a"*40, p, b"MZ"+b"x"*100 if sistema=="windows" else None)
                    m = P.conferir(p)
                    self.assertEqual(m["sistema"], sistema)
                    self.assertEqual(m["commit"], "a"*40)
                    self.assertEqual("HIPNO-LAB.exe" in m["arquivos"], sistema=="windows")
                    with zipfile.ZipFile(p) as z:
                        self.assertEqual((z.getinfo("HIPNO-LAB/iniciar.sh").external_attr >> 16) & 0o777, 0o755)
                        self.assertIsNone(z.testzip())

    def test_falha_preserva(self):
        a = P.listar(ROOT)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "existente.zip"
            p.write_bytes(b"anterior")
            with self.assertRaises(ValueError):
                P.gerar(a, "windows", "b"*40, p)
            self.assertEqual(p.read_bytes(), b"anterior")
            with self.assertRaises(ValueError):
                P.gerar(dict(a, **{"dados/pessoal.json":b"privado"}), "linux", "b"*40, p)
            self.assertEqual(p.read_bytes(), b"anterior")

    def test_manifesto_detecta_alteracao(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "linux.zip"
            P.gerar(P.listar(ROOT), "linux", "c"*40, p)
            with zipfile.ZipFile(p) as z:
                arquivos = {k:z.read(k) for k in z.namelist()}
            arquivos["HIPNO-LAB/app/main.py"] += b"\n# alterado"
            with zipfile.ZipFile(p, "w") as z:
                for k,v in arquivos.items():
                    z.writestr(k,v)
            with self.assertRaisesRegex(ValueError, "integridade"):
                P.conferir(p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
