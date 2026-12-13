"""Regressão HTTP da biblioteca, sem tocar nos dados reais."""
import os, sys, tempfile, threading, unittest, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch

TEMP = tempfile.TemporaryDirectory(prefix="hem-biblioteca-")
os.environ["AUTOHIPNOSE_RAIZ"] = TEMP.name
tempfile.tempdir = TEMP.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import servidor as srv
import sessao as S

class BibliotecaHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = srv.servir(0)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        srv.limpar_cache()

    def api(self, path, data=None, status=200, local=True):
        req = Request(self.base + path, data=None if data is None else json.dumps(data).encode(),
                      headers={"Content-Type":"application/json", **({"Origin": self.base, "X-HEM-Action":"restaurar-sessao"} if local else {})})
        try:
            with urlopen(req, timeout=10) as r:
                self.assertEqual(r.status, status)
                return json.load(r)
        except HTTPError as e:
            self.assertEqual(e.code, status)
            return json.load(e)

    def salvar(self, nome, arquivo=None, objetivo=""):
        return self.api("/api/sessao/salvar", {"sessao":{"nome":nome,"objetivo":objetivo},"arquivo":arquivo})["arquivo"]

    def test_concorrencia(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            paths = list(pool.map(lambda n:self.salvar("Concorrente",objetivo=str(n)), range(24)))
        self.assertEqual(len(set(paths)),24)
        self.assertEqual({json.loads((Path(TEMP.name)/x).read_text())["objetivo"] for x in paths}, set(map(str,range(24))))

    def test_edicao_nome_repetido(self):
        a = self.salvar("Repetida")
        b = self.salvar("Repetida")
        self.assertNotEqual(a,b)
        self.assertEqual(self.salvar("Repetida",b,"editada"),b)
        self.assertEqual(json.loads((Path(TEMP.name)/b).read_text())["objetivo"],"editada")

    def test_renomear(self):
        a = self.salvar("Velho")
        b = self.salvar("Novo")
        c = self.salvar("Novo",a)
        self.assertNotEqual(b,c)
        self.assertFalse((Path(TEMP.name)/a).exists())
        self.assertTrue((Path(TEMP.name)/b).exists())

    def test_lixeira_sem_perdas(self):
        a = self.salvar("Excluir",objetivo="primeiro")
        x = self.api("/api/sessao/apagar",{"arquivo":a})["lixeira"]
        b = self.salvar("Excluir",objetivo="segundo")
        y = self.api("/api/sessao/apagar",{"arquivo":b})["lixeira"]
        self.assertNotEqual(x,y)
        self.assertEqual(json.loads((Path(TEMP.name)/x).read_text())["objetivo"],"primeiro")
        self.assertEqual(json.loads((Path(TEMP.name)/y).read_text())["objetivo"],"segundo")

    def test_restaurar_sem_colisao(self):
        a = self.salvar("Recuperar", objetivo="original")
        original = (Path(TEMP.name)/a).read_bytes()
        x = self.api("/api/sessao/apagar", {"arquivo":a})["lixeira"]
        b = self.salvar("Recuperar", objetivo="nova")
        self.assertIn(x, [r["arquivo"] for r in self.api("/api/sessoes/lixeira")])
        c = self.api("/api/sessao/restaurar", {"arquivo":x})["arquivo"]
        self.assertNotEqual(b,c)
        self.assertEqual((Path(TEMP.name)/c).read_bytes(), original)
        self.assertEqual(json.loads((Path(TEMP.name)/b).read_text())["objetivo"], "nova")
        self.assertFalse((Path(TEMP.name)/x).exists())
        self.assertNotIn(x, [r["arquivo"] for r in self.api("/api/sessoes/lixeira")])
        self.api("/api/sessao/restaurar", {"arquivo":x}, 400)

    def test_restaurar_rejeita_origem(self):
        a = self.salvar("Origem")
        x = self.api("/api/sessao/apagar", {"arquivo":a})["lixeira"]
        self.api("/api/sessao/restaurar", {"arquivo":x}, 403, local=False)
        self.assertTrue((Path(TEMP.name)/x).exists())

    def test_restaurar_rejeita_fora(self):
        a = self.salvar("Fora")
        self.api("/api/sessao/restaurar", {"arquivo":a}, 400)
        self.api("/api/sessao/restaurar", {"arquivo":"../externo.hipnose.json"}, 400)
        self.assertTrue((Path(TEMP.name)/a).exists())

    def test_restaurar_corrompido(self):
        x = Path(TEMP.name)/"sessoes/_lixeira/corrompido.hipnose.json"
        x.write_bytes(b'{quebrado')
        rel = x.relative_to(TEMP.name).as_posix()
        r = next(r for r in self.api("/api/sessoes/lixeira") if r["arquivo"] == rel)
        self.assertFalse(r["valido"])
        self.api("/api/sessao/restaurar", {"arquivo":rel}, 400)
        self.assertEqual(x.read_bytes(), b'{quebrado')

    def test_restaurar_rejeita_link(self):
        a = self.salvar("AlvoLink")
        x = Path(TEMP.name)/"sessoes/_lixeira/atalho.hipnose.json"
        try:
            x.symlink_to(Path(TEMP.name)/a)
        except (OSError, NotImplementedError):
            self.skipTest("ambiente sem suporte a symlink")
        rel = x.relative_to(TEMP.name).as_posix()
        self.assertNotIn(rel, [r["arquivo"] for r in self.api("/api/sessoes/lixeira")])
        self.api("/api/sessao/restaurar", {"arquivo":rel}, 400)
        self.assertTrue((Path(TEMP.name)/a).exists())

    def test_restaurar_concorrente(self):
        a = self.salvar("RestaurarConcorrente")
        x = self.api("/api/sessao/apagar", {"arquivo":a})["lixeira"]
        def tentativa(_):
            req = Request(self.base + "/api/sessao/restaurar",
                          data=json.dumps({"arquivo":x}).encode(),
                          headers={"Content-Type":"application/json", "Origin":self.base, "X-HEM-Action":"restaurar-sessao"})
            try:
                with urlopen(req, timeout=10) as r:
                    return r.status
            except HTTPError as e:
                return e.code
        with ThreadPoolExecutor(max_workers=6) as pool:
            statuses = list(pool.map(tentativa, range(12)))
        self.assertEqual(statuses.count(200),1)
        self.assertEqual(statuses.count(400),11)

    def test_rejeita_caminho_invalido(self):
        self.api("/api/sessao/apagar",{"arquivo":"../fora.hipnose.json"},400)
        self.api("/api/sessao/apagar",{"arquivo":"sessoes/_lixeira/qualquer.hipnose.json"},400)
        self.api("/api/sessao/apagar",{"arquivo":"sessoes/qualquer.txt"},400)

    def test_rejeita_link(self):
        outside = Path(TEMP.name)/"externo.json"
        outside.write_text("{}")
        link = Path(TEMP.name)/"sessoes"/"link.hipnose.json"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("ambiente sem suporte a symlink")
        self.api("/api/sessao/apagar",{"arquivo":"sessoes/link.hipnose.json"},400)
        self.assertTrue(outside.exists())

    def test_edicao_desatualizada(self):
        a = self.salvar("Desatualizada")
        self.api("/api/sessao/apagar",{"arquivo":a})
        self.api("/api/sessao/salvar",{"sessao":{"nome":"Desatualizada"},"arquivo":a},400)

    def test_falha_gravacao_preserva_original(self):
        a = self.salvar("Falha")
        path = Path(TEMP.name)/a
        original = path.read_bytes()
        with patch.object(S.os,"replace",side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                S.gravar_json_atomico(path,{"nome":"alterada"})
        self.assertEqual(path.read_bytes(),original)
        self.assertFalse(list(path.parent.glob(".hem-*.tmp")))

    def test_json_invalido_preserva_original(self):
        a = self.salvar("Invalida")
        path = Path(TEMP.name)/a
        original = path.read_bytes()
        with self.assertRaises(ValueError):
            S.gravar_json_atomico(path,{"valor":float("nan")})
        self.assertEqual(path.read_bytes(),original)
        self.assertFalse(list(path.parent.glob(".hem-*.tmp")))

    def test_classico_salva_carrega(self):
        path = S.salvar({"nome":"Clássico","frases":[]})
        self.assertEqual(S.carregar(path)["nome"],"Clássico")

if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        TEMP.cleanup()
