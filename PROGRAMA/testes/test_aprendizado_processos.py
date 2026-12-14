"""Concorrência real entre processos locais; usa somente dados temporários."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
import aprendizado as A

WORKER = """
import sys
import aprendizado as A
A.ARQ = sys.argv[1]
i = int(sys.argv[2])
for j in range(20):
    A.registrar_avaliacao({'nome': '%s-%s' % (i,j)}, 4, 7, id_avaliacao='%032x' % (i*20+j+1))
for j in range(20):
    A.registrar_avaliacao({'nome':'comum'}, 4, 7, id_avaliacao='f'*32)
"""
HOLDER = """
import sys,time
from pathlib import Path
import aprendizado as A
A.ARQ = sys.argv[1]
with A._trava_arquivo():
    Path(sys.argv[2]).touch()
    time.sleep(60)
"""


class Processos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arq = Path(self.tmp.name) / 'dados' / 'aprendizado.json'
        p = patch.object(A, 'ARQ', str(self.arq))
        p.start()
        self.addCleanup(p.stop)
        self.ps = []
        self.addCleanup(self.encerrar)

    def encerrar(self):
        for p in self.ps:
            if p.poll() is None:
                p.kill()
            p.communicate(timeout=10)

    def iniciar(self, codigo, *args):
        p = subprocess.Popen([sys.executable, '-c', codigo, str(self.arq), *args],
                             cwd=APP, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.ps.append(p)
        return p

    def test_gravacoes_e_reenvios_concorrentes(self):
        A.avaliar({'nome':'legado'}, 3, 5)
        processos = [self.iniciar(WORKER, str(i)) for i in range(8)]
        for p in processos:
            _, err = p.communicate(timeout=30)
            self.assertEqual(p.returncode, 0, err.decode(errors='replace'))
        regs = json.loads(self.arq.read_text(encoding='utf-8'))['avaliacoes']
        self.assertEqual(len(regs), 162)
        self.assertEqual(len({r['nome'] if 'nome' in r else r['sessao'] for r in regs}), 162)
        self.assertEqual(len({r['id_avaliacao'] for r in regs if 'id_avaliacao' in r}), 161)
        self.assertEqual(A.estatisticas()['total'], 162)

    def test_trava_timeout_e_morte_do_processo(self):
        A.avaliar({}, 4, 7)
        original = self.arq.read_bytes()
        pronto = Path(self.tmp.name) / 'pronto'
        p = self.iniciar(HOLDER, str(pronto))
        limite = time.monotonic() + 10
        while not pronto.exists() and time.monotonic() < limite:
            self.assertIsNone(p.poll())
            time.sleep(0.02)
        self.assertTrue(pronto.exists())
        with self.assertRaisesRegex(RuntimeError, 'ocupado'):
            with A._trava_arquivo(timeout=0.15):
                self.fail('entrou enquanto outro processo detinha a trava')
        self.assertEqual(self.arq.read_bytes(), original)
        p.kill()
        p.communicate(timeout=10)
        A.avaliar({}, 5, 8)
        self.assertEqual(A.estatisticas()['total'], 2)
        self.assertTrue(Path(str(self.arq)+'.lock').exists())

    def test_liberacao_em_excecao(self):
        with self.assertRaisesRegex(ValueError, 'simulada'):
            with A._trava_arquivo():
                raise ValueError('simulada')
        A.avaliar({}, 5, 7)
        self.assertEqual(A.estatisticas()['total'], 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
