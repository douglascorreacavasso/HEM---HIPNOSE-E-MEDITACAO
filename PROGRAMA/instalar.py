# -*- coding: utf-8 -*-
"""
instalar.py - INSTALADOR/VERIFICADOR do HIPNO-LAB (Windows 10+, Linux, macOS).

Roda com o Python do sistema (so biblioteca padrao). Ele:
  1. confere a versao do Python (3.10 ou mais nova);
  2. cria o ambiente .venv na pasta do programa, se nao existir;
  3. confere cada biblioteca IMPORTANDO de verdade e instala so o que falta;
  4. confere o ffmpeg (vem junto do imageio-ffmpeg), as vozes do sistema
     (Windows: OneCore/SAPI; macOS: 'say'; Linux: espeak-ng) e a voz neural
     Piper (opcional; usa vozes .onnx ja presentes no computador);
  5. grava um relatorio curto e devolve 0 se o programa pode abrir.

Uso:  python instalar.py            (confere e instala o que faltar)
      python instalar.py --so-conferir  (diagnóstico sem instalar ou gravar relatório)
      python instalar.py --verificar-inicio  (somente dependências obrigatórias)
O INICIAR.bat (Windows) e o iniciar.sh (Linux/macOS) chamam isto sozinhos.
"""
import os, sys, subprocess, platform, shutil, json, glob, time, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(AQUI, ".venv")
WIN = os.name == "nt"
MAC = sys.platform == "darwin"
PY_VENV = os.path.join(VENV, "Scripts", "python.exe") if WIN else os.path.join(VENV, "bin", "python")
MARCA = os.path.join(VENV, "instalado.json")

# (modulo para importar, pacote pip, obrigatorio?)
BIBLIOTECAS = [
    ("numpy", "numpy>=1.24", True),
    ("PIL", "pillow>=10.0", True),
    ("imageio", "imageio>=2.31", True),
    ("imageio_ffmpeg", "imageio-ffmpeg>=0.4.9", True),
    ("pyttsx3", "pyttsx3>=2.90", False),        # voz do sistema (Windows/macOS/Linux com espeak)
    ("piper", "piper-tts>=1.2", False),          # voz neural offline (opcional)
    # janela PROPRIA do programa (WebView2 no Windows); sem ela abre numa janela de app do Edge/Chrome
    ("webview", "pywebview>=5.0", WIN),
]


def diz(msg):
    print(msg, flush=True)


def roda(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def conferir_python():
    v = sys.version_info
    diz(f"[ok] Python {platform.python_version()} em {platform.system()} {platform.release()} ({platform.machine()})")
    if v < (3, 10):
        diz("[ERRO] O HIPNO-LAB precisa do Python 3.10 ou mais novo.")
        if WIN:
            diz("       Instale em https://www.python.org/downloads/ (marque 'Add Python to PATH')")
            diz("       ou rode:  winget install Python.Python.3.12")
        elif MAC:
            diz("       Instale com:  brew install python@3.12   (ou pelo site python.org)")
        else:
            diz("       Instale com:  sudo apt install python3 python3-venv   (Debian/Ubuntu)")
        return False
    return True


def criar_venv():
    if os.path.exists(PY_VENV):
        return True
    diz("[..] Criando o ambiente .venv (só na primeira vez)...")
    r = roda([sys.executable, "-m", "venv", VENV])
    if r.returncode != 0:
        diz("[ERRO] Não consegui criar a .venv:\n" + (r.stderr or r.stdout)[-800:])
        if not WIN:
            diz("       No Linux falta o pacote venv:  sudo apt install python3-venv")
        return False
    return True


def tem_modulo(mod):
    r = roda([PY_VENV, "-c", f"import {mod}"])
    return r.returncode == 0


def instalar_bibliotecas(so_conferir=False):
    faltam_obrig, faltam_opc, ok = [], [], []
    for mod, pacote, obrig in BIBLIOTECAS:
        (ok if tem_modulo(mod) else (faltam_obrig if obrig else faltam_opc)).append((mod, pacote))
    for mod, _ in ok:
        diz(f"[ok] biblioteca {mod}")
    if so_conferir:
        for mod, _ in faltam_obrig + faltam_opc:
            diz(f"[--] falta {mod}")
        return not faltam_obrig
    if faltam_obrig or faltam_opc:
        diz("[..] Atualizando o pip...")
        roda([PY_VENV, "-m", "pip", "install", "--upgrade", "pip"])
    for mod, pacote in faltam_obrig:
        diz(f"[..] Instalando {pacote} ...")
        r = roda([PY_VENV, "-m", "pip", "install", pacote])
        if r.returncode != 0 or not tem_modulo(mod):
            diz(f"[ERRO] {pacote} não instalou. Precisa de internet só nesta etapa.\n" + (r.stderr or "")[-600:])
            return False
        diz(f"[ok] {mod} instalado")
    for mod, pacote in faltam_opc:
        diz(f"[..] Instalando o opcional {pacote} ...")
        r = roda([PY_VENV, "-m", "pip", "install", pacote])
        diz(f"[{'ok' if r.returncode == 0 and tem_modulo(mod) else 'aviso'}] {mod}"
            + ("" if r.returncode == 0 else " não instalou (o programa funciona sem ele)"))
    return True


def conferir_ffmpeg():
    r = roda([PY_VENV, "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"])
    if r.returncode == 0 and r.stdout.strip() and os.path.exists(r.stdout.strip()):
        diz("[ok] ffmpeg (gravador de áudio e vídeo)")
        return True
    if shutil.which("ffmpeg"):
        diz("[ok] ffmpeg do sistema")
        return True
    diz("[aviso] ffmpeg não encontrado: exportar MP3/MP4 vai falhar."
        + ("  Linux: sudo apt install ffmpeg" if not WIN and not MAC else "  macOS: brew install ffmpeg" if MAC else ""))
    return False


def conferir_vozes():
    achou = []
    if WIN:
        ps = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        script = os.path.join(AQUI, "app", "onecore_tts.ps1")
        if os.path.exists(ps) and os.path.exists(script):
            r = roda([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Listar"], timeout=60)
            vozes = [l.split("|")[0] for l in r.stdout.splitlines() if "|" in l]
            pt = [v for v in vozes if "Maria" in v or "Daniel" in v or "Francisca" in v or "Antonio" in v]
            if pt:
                achou.append("Windows OneCore: " + ", ".join(pt))
            elif vozes:
                diz("[aviso] Não há voz em português no Windows. Instale em Configurações > Hora e idioma > Fala > Adicionar vozes > Português (Brasil).")
    elif MAC:
        if shutil.which("say"):
            r = roda(["say", "-v", "?"])
            pt = [l.split()[0] for l in r.stdout.splitlines() if "pt_BR" in l or "pt-BR" in l]
            achou.append("macOS: " + (", ".join(pt) if pt else "voz do sistema (instale uma voz pt-BR em Ajustes > Acessibilidade > Conteúdo Falado)"))
    else:
        if shutil.which("espeak-ng") or shutil.which("espeak"):
            achou.append("Linux: espeak-ng")
        else:
            diz("[aviso] Sem voz do sistema no Linux. Instale:  sudo apt install espeak-ng")
    # voz neural Piper: procura vozes .onnx ja presentes (nao copia: economiza disco)
    lugares = [os.path.join(AQUI, "modelos", "vozes"), r"E:\ORFEU_TRABALHO\ORFEU\vozes",
               os.path.expanduser("~/.local/share/piper"), os.path.expanduser("~/piper/vozes")]
    vozes = []
    for c in lugares:
        vozes += glob.glob(os.path.join(c, "pt_BR-*.onnx"))
    if vozes and tem_modulo("piper"):
        achou.append("Piper neural: " + ", ".join(sorted({os.path.basename(x).split(".")[0] for x in vozes})))
    elif vozes:
        diz("[aviso] Há vozes Piper no computador, mas o pacote piper não instalou nesta .venv.")
    else:
        diz("[info] Voz neural Piper opcional: ponha arquivos pt_BR-*.onnx (+ .onnx.json) em modelos/vozes.")
    for a in achou:
        diz("[ok] voz " + a)
    if not achou:
        diz("[aviso] Nenhuma voz encontrada: as sessões funcionam, mas sem fala.")
    return bool(achou)


def compilar_exe():
    """Compila em pasta temporária; preserva o EXE anterior em caso de falha."""
    if not WIN:
        return None
    exe = os.path.join(AQUI, "HIPNO-LAB.exe")
    cs = os.path.join(AQUI, "ferramentas", "lancador", "HipnoLab.cs")
    ico = os.path.join(AQUI, "app", "web", "icone.ico")
    net = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Microsoft.NET")
    csc = next((p for p in (os.path.join(net, arch, "v4.0.30319", "csc.exe")
                           for arch in ("Framework64", "Framework"))
                if os.path.isfile(p)), None)
    if not (os.path.isfile(cs) and os.path.isfile(ico)):
        diz("[aviso] Código ou ícone do lançador ausente.")
        return None
    if os.path.isfile(exe) and os.path.getmtime(exe) >= max(os.path.getmtime(cs), os.path.getmtime(ico)):
        return exe
    if not csc:
        diz("[aviso] Compilador .NET Framework indisponível; lançador não atualizado.")
        return None
    try:
        with tempfile.TemporaryDirectory(prefix=".hem-exe-", dir=AQUI) as tmp:
            destino = os.path.join(tmp, "HIPNO-LAB.exe")
            r = roda([csc, "/nologo", "/target:winexe", "/win32icon:" + ico,
                      "/out:" + destino, cs], timeout=120)
            if r.returncode != 0 or not os.path.isfile(destino) or os.path.getsize(destino) < 64:
                diz("[aviso] Não consegui montar o HIPNO-LAB.exe: " + (r.stdout or r.stderr or "")[-300:])
                return None
            with open(destino, "rb") as f:
                if f.read(2) != b"MZ":
                    diz("[aviso] Compilação não produziu um executável Windows.")
                    return None
            os.replace(destino, exe)
    except (OSError, subprocess.SubprocessError) as e:
        diz("[aviso] Não consegui atualizar o HIPNO-LAB.exe: " + str(e))
        return None
    diz("[ok] programa HIPNO-LAB.exe (com o ícone)")
    return exe


def criar_atalho(refazer=False):
    """Windows: atalho 'HIPNO-LAB' na Area de Trabalho e no Menu Iniciar, com o
    icone do programa. Usa o HIPNO-LAB.exe; sem ele, o pythonw (sem janela preta)."""
    if not WIN:
        return False
    exe = compilar_exe()
    pyw = os.path.join(VENV, "Scripts", "pythonw.exe")
    alvo_main = os.path.join(AQUI, "app", "main.py")
    icone = os.path.join(AQUI, "app", "web", "icone.ico")
    if exe:
        alvo, args, ic = exe, "", exe + ",0"
    elif os.path.isfile(os.path.join(AQUI, "INICIAR.bat")):
        alvo, args, ic = os.path.join(AQUI, "INICIAR.bat"), "", icone + ",0"
    else:
        return False
    ps = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    criados = []
    for pasta_ps in ("[Environment]::GetFolderPath('Desktop')", "[Environment]::GetFolderPath('Programs')"):
        apaga = "Remove-Item $l -ErrorAction SilentlyContinue; " if refazer else "if (Test-Path $l) { 'ja:'+$l; exit }; "
        cmd = (f"$d={pasta_ps}; $l=Join-Path $d 'HIPNO-LAB.lnk'; " + apaga +
               f"$w=New-Object -ComObject WScript.Shell; $a=$w.CreateShortcut($l); "
               f"$a.TargetPath='{alvo}'; $a.Arguments='{args}'; $a.WorkingDirectory='{AQUI}'; "
               f"$a.IconLocation='{ic}'; $a.Description='HIPNO-LAB - Estudio de Transe'; $a.Save(); 'novo:'+$l")
        r = roda([ps, "-NoProfile", "-Command", cmd], timeout=60)
        criados += [l for l in r.stdout.splitlines() if l.startswith(("novo:", "ja:"))]
    for c in criados:
        diz(("[ok] atalho criado: " if c.startswith("novo:") else "[ok] atalho já existe: ") + c.split(":", 1)[1])
    return bool(criados)


def verificar_inicio():
    """Conferência rápida: não instala, não cria atalhos e não grava relatório."""
    if not conferir_python() or not os.path.isfile(PY_VENV):
        diz("[aviso] Ambiente local ausente ou Python incompatível.")
        return 1
    for mod, _, obrig in BIBLIOTECAS:
        if obrig and not tem_modulo(mod):
            diz(f"[aviso] Falta dependência obrigatória: {mod}")
            return 1
    return 0


def main():
    if "--verificar-inicio" in sys.argv:
        return verificar_inicio()
    so_conferir = "--so-conferir" in sys.argv
    t0 = time.time()
    diz("=" * 60)
    diz("  HIPNO-LAB - conferindo e instalando o que falta")
    diz("=" * 60)
    if not conferir_python():
        return 1
    if so_conferir:
        if not os.path.isfile(PY_VENV):
            diz("[aviso] Ambiente .venv ausente; execute instalar.py para criá-lo.")
            return 1
    elif not criar_venv():
        return 1
    if not instalar_bibliotecas(so_conferir):
        return 1
    ff = conferir_ffmpeg()
    vz = conferir_vozes()
    if so_conferir:
        diz("[ok] Diagnóstico concluído sem instalar ou gravar relatório.")
        return 0
    criar_atalho(refazer="--refazer-atalho" in sys.argv)
    rel = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), sistema=platform.platform(), python=platform.python_version(),
               ffmpeg=ff, voz=vz, segundos=round(time.time() - t0, 1))
    with open(MARCA, "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1)
    diz(f"[ok] tudo conferido em {rel['segundos']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
