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
import venv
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

    @unittest.skipUnless(os.name != 'nt' and shutil.which('bash'), 'Iniciador POSIX; Windows usa teste BAT próprio')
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
                self.assertTrue((root / 'log').exists(), result.stderr.decode(errors='replace'))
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


    @unittest.skipUnless(os.name == 'nt', 'Iniciador nativo Windows')
    def test_fluxos_bat(self):
        # Venv real sem pip, mas instalar.py e app/main.py são stubs.
        # Assim testamos o .bat original sem instalar nem abrir a GUI.
        with tempfile.TemporaryDirectory(prefix='hem espaço ! ') as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'INICIAR.bat', root / 'INICIAR.bat')
            venv.EnvBuilder(with_pip=False).create(root / '.venv')
            # Força a alternativa síncrona já existente no .bat.
            (root / '.venv/Scripts/pythonw.exe').unlink(missing_ok=True)
            (root / 'app').mkdir()
            (root / 'instalar.py').write_text(
                "import os,sys\n"
                "from pathlib import Path\n"
                "with open('log','a',encoding='utf-8') as f:\n"
                "    f.write('instalar.py' + (' ' + ' '.join(sys.argv[1:]) if sys.argv[1:] else '') + '\\n')\n"
                "cen = os.environ['CENARIO']\n"
                "if '--verificar-inicio' in sys.argv:\n"
                "    sys.exit(0 if cen == 'pronto' or Path('reparado').exists() else 1)\n"
                "if cen == 'falha': sys.exit(9)\n"
                "Path('reparado').touch()\n", encoding='utf-8')
            (root / 'app/main.py').write_text(
                "with open('log','a',encoding='utf-8') as f: f.write('app/main.py\\n')\n",
                encoding='utf-8')
            for scenario in ('pronto', 'reparar', 'falha'):
                with self.subTest(scenario=scenario):
                    for nome in ('log', 'reparado'):
                        (root / nome).unlink(missing_ok=True)
                    result = subprocess.run(
                        ['cmd.exe', '/d', '/c', 'INICIAR.bat'], cwd=root,
                        env=dict(os.environ, CENARIO=scenario),
                        input=b'\n', capture_output=True, timeout=30)
                    self.assertTrue((root / 'log').exists(),
                                    result.stdout.decode(errors='replace') + result.stderr.decode(errors='replace'))
                    calls = (root / 'log').read_text(encoding='utf-8').splitlines()
                    expected = ['instalar.py --verificar-inicio']
                    if scenario != 'pronto':
                        expected += ['instalar.py']
                    if scenario == 'reparar':
                        expected += ['instalar.py --verificar-inicio']
                    if scenario != 'falha':
                        expected += ['app/main.py']
                    self.assertEqual(calls, expected)
                    self.assertEqual(result.returncode, 1 if scenario == 'falha' else 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
