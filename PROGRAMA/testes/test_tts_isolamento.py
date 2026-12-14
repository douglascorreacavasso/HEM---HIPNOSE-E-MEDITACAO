"""Regressão de isolamento TTS: workers simulados, arquivos WAV reais."""
import sys
import json
import tempfile
import unittest
import wave
import struct
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import tts_voz as T

def fake_worker(command, **kwargs):
    if command[0] != sys.executable:
        raise FileNotFoundError(command[0])
    with open(command[-1], encoding="utf-8") as f:
        data = json.load(f)
    for r in data if isinstance(data, list) else data["itens"]:
        value = int(r["texto"])
        if value < 0:
            Path(r["saida"]).write_bytes(b"not a wav" * 20)
            continue
        with wave.open(r["saida"], "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            w.writeframes(struct.pack("<h", value) * 100)
    return subprocess.CompletedProcess(command, 0, stdout="", stderr="")


class TestTTS(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        worker = patch.object(T.subprocess, "run", side_effect=fake_worker)
        worker.start()
        self.addCleanup(worker.stop)

    def run_worker(self, values, tag, as_list=False):
        paths = [str(self.root / f"{tag}-{i}.wav") for i in range(len(values))]
        itens = list(zip(map(str, values), paths))
        regs = [dict(texto=v, saida=p) for v,p in itens]
        data = regs if as_list else {"itens": regs}
        return T._executar_lote_worker(data, itens, [sys.executable, "worker.py"], 15, "[teste]")

    def sample(self, path):
        with wave.open(str(path), "rb") as w:
            return struct.unpack("<h", w.readframes(1))[0]

    def test_lote_pcm(self):
        out = self.run_worker([123, 456], "pcm", True)
        self.assertEqual([self.sample(p) for p in out], [123, 456])

    def test_lotes_concorrentes(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda i: self.run_worker([i+1, i+101], str(i)), range(24)))
        for i, paths in enumerate(results):
            self.assertEqual([self.sample(p) for p in paths], [i+1, i+101])

    def test_parcial_preserva_anterior(self):
        old = self.root / "partial-1.wav"
        old.write_bytes(b"anterior")
        out = self.run_worker([42, -1], "partial")
        self.assertEqual(self.sample(out[0]), 42)
        self.assertIsNone(out[1])
        self.assertEqual(old.read_bytes(), b"anterior")

    def test_truncado(self):
        out = self.run_worker([12], "trunc")[0]
        p = Path(out)
        p.write_bytes(p.read_bytes()[:-20])
        self.assertFalse(T._wav_valido(p))

    def test_timeout_parcial(self):
        def timeout_after(command, **kwargs):
            fake_worker(command, **kwargs)
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        with patch.object(T.subprocess, "run", side_effect=timeout_after):
            out = self.run_worker([33, -1], "timeout")
        self.assertEqual(self.sample(out[0]), 33)
        self.assertIsNone(out[1])

    def test_sem_worker(self):
        with self.assertRaises(OSError):
            T._executar_lote_worker([{"texto":"1","saida":"x"}], [("1", str(self.root/"x.wav"))],
                                     [str(self.root/"missing")], 1, "[teste]")
        self.assertFalse((self.root/"x.wav").exists())

    def test_publicacao_atomica(self):
        src = self.run_worker([5], "source")[0]
        dest = self.root / "dest.wav"
        dest.write_bytes(b"anterior")
        with patch.object(T.os, "replace", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                T._publicar_wav(src, dest)
        self.assertEqual(dest.read_bytes(), b"anterior")
        self.assertEqual(list(self.root.glob(".hem-voz-*")), [])

if __name__ == "__main__":
    unittest.main(verbosity=2)
