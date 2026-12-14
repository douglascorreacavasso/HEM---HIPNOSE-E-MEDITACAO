"""Regressão dos fluxos de inicialização; não instala pacotes reais."""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('instalar', ROOT / 'instalar.py')
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)


class Inicializadores(unittest.TestCase):
    def test_rotulos_bat(self):
        s = (ROOT / 'INICIAR.bat').read_text()
        labels = set(re.findall(r'^:([\w]+)\s*$', s, re.M | re.I))
        self.assertTrue(set(re.findall(r'\bgoto\s+:?([\w]+)', s, re.I)) <= labels)
        self.assertIn('conferir', labels)
        self.assertIn('abrir', labels)

    def test_conferencia_rapida(self):
        with patch.object(I, 'conferir_python', return_value=True), patch.object(I.os.path, 'isfile', return_value=True), patch.object(I, 'tem_modulo', return_value=True) as probe, patch.object(I, 'criar_venv') as create, patch.object(I, 'instalar_bibliotecas') as install:
            self.assertEqual(I.verificar_inicio(), 0)
            self.assertEqual([x.args[0] for x in probe.call_args_list], [m for m, _, required in I.BIBLIOTECAS if required])
            create.assert_not_called()
            install.assert_not_called()

    def test_conferencia_falha(self):
        with patch.object(I, 'conferir_python', return_value=True), patch.object(I.os.path, 'isfile', return_value=True), patch.object(I, 'tem_modulo', return_value=False):
            self.assertEqual(I.verificar_inicio(), 1)

    def test_diagnostico_sem_venv(self):
        with patch.object(sys, 'argv', ['instalar.py', '--so-conferir']), patch.object(I, 'conferir_python', return_value=True), patch.object(I.os.path, 'isfile', return_value=False), patch.object(I, 'criar_venv') as create:
            self.assertEqual(I.main(), 1)
            create.assert_not_called()

    def test_diagnostico_nao_grava(self):
        with patch.object(sys, 'argv', ['instalar.py', '--so-conferir']), patch.object(I, 'conferir_python', return_value=True), patch.object(I.os.path, 'isfile', return_value=True), patch.object(I, 'instalar_bibliotecas', return_value=True) as probe, patch.object(I, 'conferir_ffmpeg', return_value=True), patch.object(I, 'conferir_vozes', return_value=True), patch.object(I, 'criar_atalho') as shortcut, patch('builtins.open') as file:
            self.assertEqual(I.main(), 0)
            probe.assert_called_once_with(True)
            shortcut.assert_not_called()
            file.assert_not_called()

    @unittest.skipUnless(shutil.which('bash'), 'Bash indisponível')
    def test_fluxos_shell(self):
        for scenario in ('pronto', 'reparar', 'falha'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(prefix='hem espaço ! ') as tmp:
                root = Path(tmp)
                shutil.copyfile(ROOT / 'iniciar.sh', root / 'iniciar.sh')
                (root / '.venv/bin').mkdir(parents=True)
                (root / 'app').mkdir()
                (root / 'app/main.py').touch()
                py = root / '.venv/bin/python'
                py.write_text('''#!/bin/sh
printf '%s\\n' "$*" >> log
case "$*" in
  'instalar.py --verificar-inicio') [ "$CENARIO" = pronto ] || [ -f reparado ]; exit $? ;;
  'instalar.py') [ "$CENARIO" != falha ] || exit 9; touch reparado; exit 0 ;;
  'app/main.py') exit 0 ;;
esac
exit 1
''')
                py.chmod(0o755)
                result = subprocess.run(['bash', str(root / 'iniciar.sh')], env=dict(os.environ, CENARIO=scenario), capture_output=True, timeout=10)
                calls = (root / 'log').read_text().splitlines()
                expected = ['instalar.py --verificar-inicio']
                if scenario != 'pronto':
                    expected += ['instalar.py']
                if scenario == 'reparar':
                    expected += ['instalar.py --verificar-inicio']
                if scenario != 'falha':
                    expected += ['app/main.py']
                self.assertEqual(calls, expected)
                self.assertEqual(result.returncode == 0, scenario != 'falha')


if __name__ == '__main__':
    unittest.main(verbosity=2)
