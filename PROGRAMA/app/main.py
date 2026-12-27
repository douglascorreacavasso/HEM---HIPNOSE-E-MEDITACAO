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
def janela_desktop(win):
    """Windows. Reutiliza o cabeçalho do aplicativo, sem título duplicado."""
    import sys
    if sys.platform != 'win32' or not hasattr(win.events, 'before_show'):
        return win

    def comando_janela_v2(action):
        import ctypes as c
        from ctypes import wintypes as w
        u = c.WinDLL('user32')
        h = w.HWND(win.native.Handle.ToInt64())
        if action in ('min', 'max', 'close'):
            cmd = {'min':0xf020,'max':0xf120 if u.IsZoomed(h) else 0xf030,'close':0xf060}
            u.PostMessageW(h, 0x112, cmd[action], 0)
        elif action == 'move':
            u.PostMessageW(h, 0xA1, 2, 0)
        elif win.resizable and not u.IsZoomed(h):
            hit = {'w':10,'e':11,'n':12,'nw':13,'ne':14,'s':15,'sw':16,'se':17}
            if action in hit:
                u.PostMessageW(h, 0xA1, hit[action], 0)

    attached = False
    def attach():
        nonlocal attached
        if attached:
            return
        from System.Drawing import Region
        from System.Drawing.Drawing2D import GraphicsPath
        from System.Windows.Forms import FormWindowState, FormBorderStyle, Screen
        form = win.native
        def resize(*args):
            if form.IsDisposed or form.WindowState == FormWindowState.Minimized:
                return
            w, h = int(form.Width), int(form.Height)
            if min(w, h) < 64:
                return
            if form.WindowState == FormWindowState.Maximized:
                form.Region = None
                return
            r = min(30, round(14 * int(getattr(form, 'DeviceDpi', 96)) / 96))
            shape = GraphicsPath()
            try:
                shape.AddArc(0, 0, 2*r, 2*r, 180, 90)
                shape.AddArc(w-2*r, 0, 2*r, 2*r, 270, 90)
                shape.AddLine(w, r, w, h)
                shape.AddLine(w, h, 0, h)
                shape.CloseFigure()
                form.Region = Region(shape)
            finally:
                shape.Dispose()
        def monitor(*args):
            if form.WindowState == FormWindowState.Normal:
                form.MaximizedBounds = Screen.FromControl(form).WorkingArea
        form.FormBorderStyle = getattr(FormBorderStyle, 'None')
        attached = True
        form.Resize += resize
        form.LocationChanged += monitor
        monitor()
        resize()

    def loaded():
        if not win.evaluate_js(r"""
(() => {
 if (document.getElementById('desktop-controls-v2')) return true;
 const api = window.pywebview?.api;
 if (!api?.comando_janela_v2) return false;
 const send = action => api.comando_janela_v2(action);
 const box = document.createElement('div');
 box.id = 'desktop-controls-v2';
 box.setAttribute('role','group');
 box.setAttribute('aria-label','Janela');
 box.style.cssText='display:flex;align-items:center;gap:4px;position:fixed;right:10px;top:8px;z-index:2147483646;color:#fff;user-select:none';
 const grip=document.createElement('span');
 grip.textContent='⠿';
 grip.title='Arrastar janela';
 grip.style.cssText='cursor:move;font:20px/28px Segoe UI Symbol,sans-serif;padding:0 4px;color:inherit';
 box.append(grip);
 for (const [act,icon,label] of [['min','−','Minimizar'],['max','□','Maximizar ou restaurar'],['close','×','Fechar']]) {
   const b=document.createElement('button');
   b.type='button'; b.title=label; b.setAttribute('aria-label',label);
   b.textContent=icon;
   b.style.cssText='all:initial;box-sizing:border-box;display:grid;place-items:center;width:30px;height:30px;cursor:pointer;font:16px/1 Segoe UI,sans-serif;color:inherit;border:1px solid #8886;border-radius:8px;background:#8882';
   b.onmouseenter=()=>b.style.background=act==='close'?'#c03232':'#8885';
   b.onmouseleave=()=>b.style.background='#8882';
   b.onfocus=()=>b.style.outline='2px solid currentColor';
   b.onblur=()=>b.style.outline='';
   b.onclick=e=>{e.stopPropagation();send(act)};
   box.append(b);
 }
 document.body.append(box);
 let head;
 function sync(){
   const next=document.querySelector('header') || document.querySelector('header,.topbar,.topo,.top,.titulo');
   if(next && next!==head){
     head=next;
     head.style.setProperty('padding-right','148px','important');
     head.style.setProperty('box-sizing','border-box','important');
     if(getComputedStyle(head).display==='flex') head.style.flexWrap='wrap';
   }
   const bounds=head?.getBoundingClientRect();
   box.style.top=(bounds && bounds.top>=-1 && bounds.top<32 ? Math.max(5,bounds.top+(Math.min(62,bounds.height)-30)/2):7)+'px';
   box.style.color=head?getComputedStyle(head).color:'white';
   box.style.background=(!bounds || bounds.bottom<34 || bounds.top>32)?'#202329':'transparent';
   if(box.style.background==='#202329'||box.style.background==='rgb(32, 35, 41)') box.style.color='white';
   box.style.borderRadius='8px';
   box.hidden=!!document.fullscreenElement;
   box.style.display=box.hidden?'none':'flex';
 }
 sync();
 window.addEventListener('resize',sync);
 document.addEventListener('fullscreenchange',sync);
 window.addEventListener('scroll',sync,{passive:true});
 new MutationObserver(()=>{if(!head?.isConnected)sync();if(!box.isConnected)document.body.append(box)}).observe(document.body,{childList:true,subtree:true});
 document.addEventListener('mousedown',e=>{
   if(e.button!==0 || e.target.closest('button,input,textarea,a,select,[role=button],[onclick],[contenteditable],label,canvas,svg,.chip,[data-action]'))return;
   if(e.target===grip || e.target===head || (head?.contains(e.target)&&e.target.matches('h1,h2,.brand,.marca,strong,small'))){
     e.preventDefault();send(e.detail===2?'max':'move');
   }
 });
 for(const [edge,style] of Object.entries({n:'top:0;left:6px;right:6px;height:4px',s:'bottom:0;left:6px;right:6px;height:4px',w:'left:0;top:6px;bottom:6px;width:4px',e:'right:0;top:6px;bottom:6px;width:4px',sw:'left:0;bottom:0',se:'right:0;bottom:0',nw:'left:0;top:0',ne:'right:0;top:0'})){
   const el=document.createElement('div');
   el.style.cssText='position:fixed;z-index:2147483647;cursor:'+edge+'-resize;'+style+(edge.length===2?';width:9px;height:9px':'');
   el.onmousedown=e=>{if(!e.button){e.preventDefault();send(edge)}};
   document.body.append(el);
 }
 return true;
})()

"""):
            return
        from System import Action
        win.native.Invoke(Action(attach))

    win.expose(comando_janela_v2)
    win.events.loaded += loaded
    return win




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
