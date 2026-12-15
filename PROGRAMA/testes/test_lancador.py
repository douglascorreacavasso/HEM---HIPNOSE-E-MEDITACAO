"""Publicação do lançador: testes isolados e compilação nativa no Windows."""
import importlib.util
import os
import subprocess
import tempfile
import unittest
import shutil
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("instalar", ROOT / "instalar.py")
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)


class Lancador(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cs = self.root / "ferramentas/lancador/HipnoLab.cs"
        self.ico = self.root / "app/web/icone.ico"
        self.exe = self.root / "HIPNO-LAB.exe"
        self.csc = self.root / "Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe"
        for p in (self.cs, self.ico, self.csc):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"fixture")
        for p in (patch.object(I, "AQUI", str(self.root)), patch.object(I, "WIN", True),
                  patch.dict(os.environ, SystemRoot=str(self.root/"Windows"))):
            p.start()
            self.addCleanup(p.stop)

    def velho(self):
        self.exe.write_bytes(b"MZ" + b"anterior"*20)
        os.utime(self.exe, (1000000000, 1000000000))
        return self.exe.read_bytes()

    def compilar(self, payload, codigo=0):
        def fake(cmd, **kw):
            destino = Path(next(x[5:] for x in cmd if x.startswith("/out:")))
            destino.write_bytes(payload)
            self.assertNotEqual(destino, self.exe)
            self.assertEqual(cmd[0], str(self.csc))
            return subprocess.CompletedProcess(cmd, codigo, stdout="", stderr="")
        return fake

    def test_publicacao(self):
        self.velho()
        novo = b"MZ" + b"novo"*30
        with patch.object(I, "roda", side_effect=self.compilar(novo)) as r:
            self.assertEqual(I.compilar_exe(), str(self.exe))
            self.assertEqual(self.exe.read_bytes(), novo)
            self.assertEqual(I.compilar_exe(), str(self.exe))
            self.assertEqual(r.call_count, 1)
        self.assertEqual(list(self.root.glob(".hem-exe-*")), [])

    def test_falhas_preservam_anterior(self):
        original = self.velho()
        for payload, codigo in ((b"MZ"+b"a"*100, 1), (b"invalido"*20, 0), (b"MZ", 0)):
            with self.subTest(codigo=codigo, tamanho=len(payload)):
                with patch.object(I, "roda", side_effect=self.compilar(payload, codigo)):
                    self.assertIsNone(I.compilar_exe())
                self.assertEqual(self.exe.read_bytes(), original)
                self.assertEqual(list(self.root.glob(".hem-exe-*")), [])

    def test_timeout_e_substituicao(self):
        original = self.velho()
        with patch.object(I, "roda", side_effect=subprocess.TimeoutExpired("csc", 120)):
            self.assertIsNone(I.compilar_exe())
        with patch.object(I, "roda", side_effect=self.compilar(b"MZ"+b"a"*100)), \
             patch.object(I.os, "replace", side_effect=PermissionError("simulado")):
            self.assertIsNone(I.compilar_exe())
        self.assertEqual(self.exe.read_bytes(), original)
        self.assertEqual(list(self.root.glob(".hem-exe-*")), [])

    def test_compilador_ausente(self):
        self.velho()
        self.csc.unlink()
        self.assertIsNone(I.compilar_exe())


@unittest.skipUnless(os.name == "nt", "Compilação nativa Windows")
class CompilacaoWindows(unittest.TestCase):
    def test_compilar_codigo_real(self):
        with tempfile.TemporaryDirectory(prefix="HEM espaço ! ") as tmp:
            root = Path(tmp)
            for rel in ("ferramentas/lancador/HipnoLab.cs", "app/web/icone.ico"):
                destino = root / rel
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, destino)
            with patch.object(I, "AQUI", str(root)):
                exe = I.compilar_exe()
            self.assertIsNotNone(exe, "Compilador .NET Framework ou compilação indisponível")
            self.assertEqual(Path(exe).read_bytes()[:2], b"MZ")


if __name__ == "__main__":
    unittest.main(verbosity=2)
