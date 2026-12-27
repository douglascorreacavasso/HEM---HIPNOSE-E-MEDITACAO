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
# Janela do Windows • infraestrutura Codex, 27/12/2026
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



import os, sys, subprocess, webbrowser, threading, json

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
    win = janela_desktop(webview.create_window(TITULO, url, width=1440, height=920, min_size=(1000, 680),
                                background_color="#05040d", text_select=True))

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
