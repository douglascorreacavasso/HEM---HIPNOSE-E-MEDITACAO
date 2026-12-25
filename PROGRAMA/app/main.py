# -*- coding: utf-8 -*-
"""
main.py - Abre o HIPNO·LAB como PROGRAMA do Windows (janela propria, sem navegador).

Revisao 15/11 (doug: "tem que ser um programa no Windows, nao um navegador"):
  - a interface roda numa JANELA NATIVA (pywebview + WebView2 do Windows, o mesmo
    motor de desenho que o Windows 10/11 ja traz), com titulo, icone e barra de
    tarefas do proprio HIPNO·LAB; sem barra de endereco, sem abas, sem navegador;
  - o motor (servidor local 127.0.0.1) roda dentro do mesmo processo e fecha junto
    com a janela;
  - porta propria 47861 (a 8765 e usada por outro programa do doug);
  - no Windows nunca abre no navegador: se a janela nativa falhar, avisa o motivo;
  - se o pywebview faltar (Linux/macOS sem as bibliotecas), cai para uma janela de
    aplicativo do Chrome/Edge.

Interface antiga (Tkinter): python app/main_classico.py
"""
import os, sys, subprocess, webbrowser, threading, json

if __name__=="__main__" and os.environ.get("HEM_WINDOW_QA"):
    sys.argv=[sys.argv[0],os.environ["HEM_WINDOW_QA"]]
    from qa_shell import run as shell_qa
    shell_qa(sys.argv[1])
    raise SystemExit(0)

AQUI = os.path.dirname(os.path.abspath(__file__))
# aberto pelo atalho (pythonw, sem console): avisos e erros vao para um registro
if sys.stdout is None or sys.stderr is None or os.path.basename(sys.executable).lower() == "pythonw.exe":
    _reg_dir = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "HipnoLab")
    os.makedirs(_reg_dir, exist_ok=True)
    _reg = os.path.join(_reg_dir, "registro.txt")
    if os.path.exists(_reg) and os.path.getsize(_reg) > 512 * 1024:
        os.replace(_reg, _reg + ".antigo")
    sys.stdout = sys.stderr = open(_reg, "a", encoding="utf-8", buffering=1)
sys.path.insert(0, AQUI)
if os.name == "nt":
    # programas auxiliares (ffmpeg, PowerShell) rodam escondidos, sem janela preta piscando
    class _PopenEscondido(subprocess.Popen):
        def __init__(self, *args, **kw):
            if len(args) < 14:   # creationflags nao veio por posicao
                kw["creationflags"] = kw.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
            super().__init__(*args, **kw)
    subprocess.Popen = _PopenEscondido
PORTA = int(os.environ.get("AUTOHIPNOSE_PORTA", "47861"))
ICONE = os.path.join(AQUI, "web", "icone.ico")
TITULO = "HIPNO·LAB — Estúdio de Transe"


def _marca(msg):
    if os.environ.get("AUTOHIPNOSE_LOG"):
        import time
        with open(os.environ["AUTOHIPNOSE_LOG"], "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + msg + chr(10))


def ja_aberto(porta):
    """So reaproveita se quem responde e o PROPRIO HIPNO·LAB."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/ping", timeout=1.5) as r:
            d = json.loads(r.read().decode())
            return bool(d.get("ok")) and d.get("app") == "HIPNO-LAB"
    except Exception:
        return False


def janela_navegador(url):
    """Reserva (sem pywebview): janela de aplicativo do Edge/Chrome."""
    import shutil
    perfil = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "HipnoLab", "perfil_edge")
    args = [f"--app={url}", f"--user-data-dir={perfil}", "--window-size=1440,920",
            "--autoplay-policy=no-user-gesture-required", "--no-first-run", "--no-default-browser-check"]
    cand = []
    if os.name == "nt":
        for v in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData"):
            base = os.environ.get(v, "")
            cand += [os.path.join(base, r"Microsoft\Edge\Application\msedge.exe"),
                     os.path.join(base, r"Google\Chrome\Application\chrome.exe")]
    elif sys.platform == "darwin":
        cand += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    else:
        cand += [shutil.which(n) or "" for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")]
    for e in cand:
        if e and os.path.exists(e):
            p = subprocess.Popen([e] + args)
            return p
    webbrowser.open(url)
    return None


def avisar_sem_janela():
    """Windows: diz por que a janela nao abriu, em vez de cair no navegador."""
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, "Não foi possível abrir a janela do HEM.\n\n" + ERRO_JANELA[0] +
                                     "\n\nReinstale o programa ou instale o Microsoft Edge WebView2 Runtime.", TITULO, 0x10)


ERRO_JANELA = [""]
AO_FECHAR = []   # funcoes chamadas quando o usuario fecha a janela


def janela_nativa(url):
    """Janela nativa. Retorna quando o usuario fecha a janela. False se nao deu."""
    try:
        import webview
    except Exception as e:
        ERRO_JANELA[0] = str(e)
        return False
    if os.name == "nt":   # identidade propria na barra de tarefas (agrupa e usa o icone do HIPNO-LAB)
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HipnoLab.EstudioDeTranse")
        except Exception:
            pass
    dados = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "HipnoLab", "janela")
    os.makedirs(dados, exist_ok=True)
    from shell_window import options as shell_options,attach as attach_shell
    win = webview.create_window(TITULO, url, width=1440, height=920, min_size=(1000, 680),
                                background_color="#05040d", text_select=True, **shell_options())
    desktop_shell = attach_shell(win)

    # o icone vai pelo webview.start(icon=...): o proprio pywebview poe na janela e
    # na barra de tarefas. (Revisao 15/11: trocar o icone pelo evento 'shown' travava
    # a janela de vez em quando - impasse entre o fio do evento e o da janela.)
    win.events.shown += lambda *a: _marca("janela mostrada")
    win.events.loaded += lambda *a: _marca("pagina carregada")

    def ao_fechar(*_a):
        # revisao 15/11: em alguns casos o webview.start() nao volta depois do X;
        # entao o proprio evento de fechar desliga o motor e encerra o processo
        _marca("janela fechada")
        for f in AO_FECHAR:
            try:
                f()
            except Exception:
                pass
        os._exit(0)
    win.events.closed += ao_fechar
    if os.environ.get("AUTOHIPNOSE_TESTE_FECHAR"):   # teste: clica no X sozinho depois de N s
        def clicar_x():
            import time, ctypes
            time.sleep(float(os.environ["AUTOHIPNOSE_TESTE_FECHAR"]))
            _marca("teste: WM_CLOSE na propria janela")
            ctypes.windll.user32.PostMessageW(int(win.native.Handle.ToInt64()), 0x10, 0, 0)
        win.events.loaded += lambda *a: threading.Thread(target=clicar_x, daemon=True).start()
    if os.environ.get("AUTOHIPNOSE_FOTO"):   # conferencia: fotografa a janela e fecha
        import foto_janela
        _pv = os.environ.get("AUTOHIPNOSE_FOTO_PAGINAS", "painel")
        pgs = _pv.split(";;") if ";;" in _pv else _pv.split(",")
        estado = {"foi": False}

        def ao_carregar(*_a):
            if not estado["foi"]:
                estado["foi"] = True
                threading.Thread(target=foto_janela.rodar, args=(win, os.environ["AUTOHIPNOSE_FOTO"], pgs), daemon=True).start()
        win.events.loaded += ao_carregar
    _marca("webview.start")
    try:
        webview.start(private_mode=False, storage_path=dados, icon=ICONE if os.path.exists(ICONE) else None)
    except TypeError:
        webview.start(private_mode=False, storage_path=dados)
    _marca("webview.start voltou")
    return True


def main():
    sem_janela = bool(os.environ.get("AUTOHIPNOSE_SEM_JANELA"))
    if ja_aberto(PORTA):
        if not sem_janela:
            url = f"http://127.0.0.1:{PORTA}/"
            if not janela_nativa(url):
                avisar_sem_janela() if os.name == "nt" else janela_navegador(url)
        return
    import servidor
    try:
        srv = servidor.servir(PORTA, vigia=sem_janela)
    except OSError:
        srv = servidor.servir(0, vigia=sem_janela)   # porta ocupada -> qualquer livre
    url = f"http://127.0.0.1:{srv.server_address[1]}/" + os.environ.get("AUTOHIPNOSE_URL_EXTRA", "")
    print("HIPNO·LAB pronto em", url, flush=True)
    if sem_janela:
        try:
            srv.serve_forever()
        finally:
            servidor.limpar_cache()
        return
    fio = threading.Thread(target=srv.serve_forever, daemon=True)
    fio.start()

    def encerrar():
        servidor.esperar_trabalhos()   # um video exportando termina antes de sair
        srv.shutdown()
        servidor.limpar_cache()
        _marca("motor desligado")
    AO_FECHAR.append(encerrar)
    try:
        if not janela_nativa(url):
            if os.name == "nt":
                avisar_sem_janela()
                return
            # sem pywebview: janela de app do navegador + desligamento pelo vigia
            janela_navegador(url)
            servidor.servir_vigia(srv)
            fio.join()
            return
        # a janela fechou: espera um video que ainda esteja sendo exportado
        _marca("esperando trabalhos")
        servidor.esperar_trabalhos()
    finally:
        _marca("desligando servidor")
        srv.shutdown()
        servidor.limpar_cache()
        _marca("fim do main")


if __name__ == "__main__":
    main()
    # revisao 15/11: fechar a janela no X deixava o processo vivo (fios do
    # WebView2/pythonnet); depois de limpar tudo, encerra de vez.
    os._exit(0)
