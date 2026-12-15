"""Teste integrado do ZIP extraído, sem GUI, dispositivos, modelos ou dados reais."""
import argparse
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request, ProxyHandler, build_opener
import zipfile
from PIL import Image
import empacotar as P


class Recursos(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "link"):
            url = attrs.get("src" if tag == "script" else "href", "")
            if url.startswith("/web/"):
                self.urls.add(url)


def exigir(cond, mensagem):
    if not cond:
        raise RuntimeError(mensagem)


def aguardar(proc, log, timeout=60):
    limite = time.monotonic() + timeout
    while time.monotonic() < limite:
        texto = log.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"HIPNO·LAB pronto em http://127\.0\.0\.1:(\d+)/", texto)
        if m:
            porta = int(m.group(1))
            if 1 <= porta <= 65535 and proc.poll() is None:
                return "http://127.0.0.1:" + str(porta)
        if proc.poll() is not None:
            raise RuntimeError("O motor terminou antes de iniciar: " + str(proc.returncode))
        time.sleep(.1)
    raise TimeoutError("O motor não iniciou em 60 segundos.")


def exercitar(base, raiz):
    # Não usar proxies do ambiente para uma aplicação local.
    opener = build_opener(ProxyHandler({}))
    def pedir(rota, dados=None, extra=None):
        headers = {"Origin": base}
        if extra:
            headers.update(extra)
        payload = None
        if dados is not None:
            headers["Content-Type"] = "application/json"
            payload = json.dumps(dados).encode("utf-8")
        with opener.open(Request(base + rota, data=payload, headers=headers), timeout=30) as r:
            exigir(r.status == 200, rota + ": HTTP " + str(r.status))
            raw = r.read()
            exigir(bool(raw), rota + ": resposta vazia")
            return raw

    def api(rota, dados=None, extra=None):
        return json.loads(pedir(rota, dados, extra))

    ping = api("/api/ping")
    exigir(ping.get("ok") is True and ping.get("app") == "HIPNO-LAB", "Identidade do motor inválida")
    status = api("/api/status")
    exigir(Path(status["pasta"]).resolve() == raiz.resolve(), "Raiz de dados não isolada")
    print("[OK] Motor local iniciado pelo main.py", flush=True)

    html = pedir("/").decode("utf-8")
    parser = Recursos()
    parser.feed(html)
    exigir({"/web/app.js", "/web/app.css", "/web/icone.png", "/web/guia.js"} <= parser.urls,
           "Recursos centrais ausentes na interface")
    for url in sorted(parser.urls):
        pedir(url)
    print("[OK] HTML e %d recursos locais carregados" % len(parser.urls), flush=True)

    catalogo = api("/api/catalogo")
    for k in ("estilos", "paletas", "doses", "paisagens", "camadas", "geradores"):
        exigir(bool(catalogo.get(k)), "Catálogo vazio: " + k)
    sessoes = api("/api/sessoes")
    exigir(any(x.get("arquivo", "").endswith("EXEMPLO_-_Abertura_de_Chakras.hipnose.json")
               for x in sessoes), "Sessão de exemplo não encontrada")
    print("[OK] Catálogos e exemplo de sessão", flush=True)

    s = api("/api/sessao/nova?" + urlencode({"nome": "Smoke HEM"}))
    s["objetivo"] = "Apenas teste sintético"
    salvo = api("/api/sessao/salvar", {"sessao": s})
    arq = salvo["arquivo"]
    reaberto = api("/api/sessao?" + urlencode({"arquivo": arq}))
    exigir(reaberto["nome"] == "Smoke HEM" and reaberto["objetivo"] == s["objetivo"],
           "Sessão reaberta não corresponde ao que foi salvo")
    apagado = api("/api/sessao/apagar", {"arquivo": arq})
    restaurado = api("/api/sessao/restaurar", {"arquivo": apagado["lixeira"]},
                     {"X-HEM-Action": "restaurar-sessao"})
    s2 = api("/api/sessao?" + urlencode({"arquivo": restaurado["arquivo"]}))
    exigir(s2["objetivo"] == s["objetivo"], "Restauração não preservou a sessão")
    print("[OK] Salvar, reabrir, excluir e restaurar sessão sintética", flush=True)

    raw = pedir("/api/mandala/diagnostico.jpg?" + urlencode({"estilo": "Variacao 01", "paleta": "Dourado Real", "t": 0}))
    with Image.open(io.BytesIO(raw)) as img:
        img.load()
        exigir(img.format == "JPEG" and img.width >= 64 and img.height >= 64,
               "Renderização JPEG inválida")
        exigir(any(lo != hi for lo, hi in img.convert("RGB").getextrema()), "Renderização uniforme")
        dimensoes = list(img.size)
    print("[OK] Mandala 3D renderizada e JPEG decodificado", flush=True)
    return {"recursos": len(parser.urls), "mandala_jpeg": dimensoes,
            "motor": True, "catalogos": True, "biblioteca": True}


def testar(zip_path):
    manifesto = P.conferir(zip_path)
    with tempfile.TemporaryDirectory(prefix="hem-smoke-") as tmp:
        pasta = Path(tmp)
        # Apenas entradas previamente verificadas pelo empacotador.
        with zipfile.ZipFile(zip_path) as z:
            for item in z.infolist():
                p = pasta / item.filename
                exigir(p.resolve().is_relative_to(pasta.resolve()), "Caminho de extração inválido")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(z.read(item))
        raiz = pasta / "HIPNO-LAB"
        temporarios = pasta / "temp"
        temporarios.mkdir()
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith("AUTOHIPNOSE_")}
        env.pop("PYTHONPATH", None)
        env.update(AUTOHIPNOSE_RAIZ=str(raiz), AUTOHIPNOSE_SEM_JANELA="1",
                   AUTOHIPNOSE_PORTA="0", AUTOHIPNOSE_GEP=str(raiz / "dados/hipnolab.gep.sqlite"),
                   TMP=str(temporarios), TEMP=str(temporarios), TMPDIR=str(temporarios),
                   PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        log = pasta / "motor.log"
        with log.open("wb") as out:
            proc = subprocess.Popen([sys.executable, "-u", str(raiz / "app/main.py")],
                                    cwd=raiz, env=env, stdout=out, stderr=subprocess.STDOUT)
            try:
                base = aguardar(proc, log)
                r = exercitar(base, raiz)
            except Exception:
                print(log.read_text(encoding="utf-8", errors="replace")[-12000:], file=sys.stderr)
                raise
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=10)
    return {"commit": manifesto["commit"], "sistema": manifesto["sistema"], **r}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    p.add_argument("--relatorio", type=Path, required=True)
    a = p.parse_args()
    r = testar(a.zip)
    a.relatorio.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[OK] Pacote extraído e exercitado:", a.zip)


if __name__ == "__main__":
    main()
