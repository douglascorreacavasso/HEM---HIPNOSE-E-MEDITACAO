"""Empacota o aplicativo local a partir dos arquivos versionados, sem dados de uso."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
START = {"windows": "HIPNO-LAB.exe", "linux": "iniciar.sh", "macos": "HIPNO-LAB.command"}
FIXOS = {"INICIAR.bat", "iniciar.sh", "HIPNO-LAB.command", "instalar.py", "requirements.txt",
         "LEIA-ME.md", "midia/LEIA.txt", "midia/foco_teste.jpg", "saida_videos/LEIA.txt",
         "sessoes/EXEMPLO_-_Abertura_de_Chakras.hipnose.json"}
EXT = {".py", ".ps1", ".js", ".css", ".html", ".ico", ".png", ".jpg", ".svg", ".md", ".cs"}
MINIMOS = {"app/main.py", "app/servidor.py", "app/web/index.html", "app/web/app.js",
           "app/web/icone.ico", "app/_gep_contrato/gep.py", "instalar.py", "INICIAR.bat",
           "iniciar.sh", "HIPNO-LAB.command", "requirements.txt", "ferramentas/lancador/HipnoLab.cs"}


def sha(dados):
    return hashlib.sha256(dados).hexdigest()


def incluir(rel):
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or "\\" in rel:
        return False
    if rel in FIXOS:
        return True
    if any(x.startswith(".") or x in {"__pycache__", "saida_testes"} for x in p.parts):
        return False
    return p.parts[0] in {"app", "ferramentas"} and p.suffix.lower() in EXT


def listar(root):
    raw = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--", "PROGRAMA"])
    nomes = [x.decode("utf-8").removeprefix("PROGRAMA/") for x in raw.split(b"\0") if x]
    arquivos = {}
    for rel in sorted(nomes):
        if not incluir(rel):
            continue
        p = root / "PROGRAMA" / rel
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to((root / "PROGRAMA").resolve()):
            raise ValueError("Arquivo versionado indisponível: " + rel)
        arquivos[rel] = p.read_bytes()
    return arquivos


def compilar_windows(arquivos):
    if os.name != "nt":
        raise RuntimeError("O lançador deve ser compilado em Windows.")
    import importlib.util
    with tempfile.TemporaryDirectory(prefix="hem-build-") as tmp:
        root = Path(tmp)
        for rel in ("app/web/icone.ico", "ferramentas/lancador/HipnoLab.cs", "instalar.py"):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(arquivos[rel])
        spec = importlib.util.spec_from_file_location("hem_build_instalar", root / "instalar.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        exe = mod.compilar_exe()
        if not exe:
            raise RuntimeError("Não foi possível compilar HIPNO-LAB.exe.")
        return Path(exe).read_bytes()


def instrucoes(sistema, commit):
    return (
        "HIPNO-LAB — pacote de teste\n\n"
        f"Sistema: {sistema}\nRevisão: {commit}\n\n"
        "Extraia todo o ZIP em uma pasta nova e gravável. Não substitua seus dados existentes.\n"
        "Requer Python 3.10+; na primeira abertura, internet para instalar dependências.\n"
        f"Abra {START[sistema]}.\n"
        "No Linux/macOS, se necessário: chmod +x iniciar.sh HIPNO-LAB.command; bash iniciar.sh\n"
        "No Windows, INICIAR.bat também pode conferir/reparar o ambiente.\n"
        "Modelos neurais, gravações pessoais, histórico e laboratórios externos não acompanham o pacote.\n"
        "Não é instalador autônomo nem build assinado. Interface gráfica ainda requer teste no computador.\n"
        "Use apenas em local seguro, nunca dirigindo; não substitui tratamento de saúde.\n"
    ).encode("utf-8")


def gerar(arquivos, sistema, commit, destino, exe=None):
    if sistema not in START or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Sistema ou revisão inválidos.")
    faltam = MINIMOS - arquivos.keys()
    if faltam:
        raise ValueError("Arquivos obrigatórios ausentes: " + ", ".join(sorted(faltam)))
    if any(not incluir(rel) for rel in arquivos):
        raise ValueError("Entrada fora da lista de distribuição.")
    arquivos = dict(arquivos)
    if sistema == "windows":
        if not exe or len(exe) < 64 or exe[:2] != b"MZ":
            raise ValueError("Lançador Windows não compilado.")
        arquivos["HIPNO-LAB.exe"] = exe
    arquivos["COMO-ABRIR.txt"] = instrucoes(sistema, commit)
    manifesto = {"schema": 1, "commit": commit, "sistema": sistema,
                 "arquivos": {k: {"bytes": len(v), "sha256": sha(v)}
                              for k, v in sorted(arquivos.items())}}
    arquivos["MANIFESTO.json"] = json.dumps(manifesto, ensure_ascii=False, indent=2).encode("utf-8")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".hem-pacote-", suffix=".zip", dir=destino.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for rel, dados in sorted(arquivos.items()):
                info = zipfile.ZipInfo("HIPNO-LAB/" + rel)
                info.create_system = 3
                modo = 0o755 if rel.endswith((".sh", ".command", ".exe")) else 0o644
                info.external_attr = (stat.S_IFREG | modo) << 16
                z.writestr(info, dados, compress_type=zipfile.ZIP_DEFLATED)
        conferir(temp)
        os.replace(temp, destino)
    finally:
        Path(temp).unlink(missing_ok=True)
    return destino


def conferir(caminho):
    with zipfile.ZipFile(caminho) as z:
        nomes = z.namelist()
        prefixo = "HIPNO-LAB/"
        if len(nomes) != len(set(nomes)) or z.testzip():
            raise ValueError("ZIP duplicado ou corrompido.")
        m = json.loads(z.read(prefixo + "MANIFESTO.json"))
        if m["schema"] != 1 or m["sistema"] not in START:
            raise ValueError("Manifesto inválido.")
        esperados = {prefixo + rel for rel in m["arquivos"]} | {prefixo + "MANIFESTO.json"}
        if set(nomes) != esperados:
            raise ValueError("Conteúdo diferente do manifesto.")
        if not MINIMOS.issubset(m["arquivos"]) or START[m["sistema"]] not in m["arquivos"]:
            raise ValueError("Pacote incompleto.")
        especiais = {"COMO-ABRIR.txt"}
        if m["sistema"] == "windows":
            especiais.add("HIPNO-LAB.exe")
        for rel, meta in m["arquivos"].items():
            if not (incluir(rel) or rel in especiais):
                raise ValueError("Entrada não permitida: " + rel)
            dados = z.read(prefixo + rel)
            if len(dados) != meta["bytes"] or sha(dados) != meta["sha256"]:
                raise ValueError("Falha de integridade: " + rel)
    return m


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sistema", required=True, choices=START)
    p.add_argument("--saida", required=True, type=Path)
    args = p.parse_args()
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"]):
        raise RuntimeError("Arquivos versionados modificados; empacote uma revisão limpa.")
    arquivos = listar(ROOT)
    exe = compilar_windows(arquivos) if args.sistema == "windows" else None
    caminho = gerar(arquivos, args.sistema, commit, args.saida, exe)
    digest = sha(caminho.read_bytes())
    caminho.with_suffix(caminho.suffix + ".sha256").write_text(
        digest + "  " + caminho.name + "\n", encoding="ascii")
    print(caminho, digest)


if __name__ == "__main__":
    main()
