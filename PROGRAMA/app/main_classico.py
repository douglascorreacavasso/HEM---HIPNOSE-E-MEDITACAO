# -*- coding: utf-8 -*-
"""
main.py - MENU PRINCIPAL do estudio de auto-hipnose.

Fluxo pedido pelo Doug:
  - CRIAR NOVA sessao
  - IMPORTAR uma sessao (arquivo .hipnose.json)
  - BIBLIOTECA: ler todas as que ja existem na pasta
  De qualquer sessao: editar, reproduzir (tela cheia), exportar MP4 longo com som.

Roda 100% local. Iniciado pelo INICIAR.bat (cria venv + instala tudo).
"""
# Janela do Windows • infraestrutura Codex, 27/12/2026
def janela_desktop(root):
    import sys
    if sys.platform == 'win32':
        root.after(60, lambda: _integrar_topo(root))
    return root


def _integrar_topo(root):
    import ctypes
    from ctypes import wintypes
    import tkinter as tk
    from tkinter import ttk
    name = ''
    head = root.nametowidget(name) if name else root
    u=ctypes.WinDLL('user32',use_last_error=True);g=ctypes.WinDLL('gdi32')
    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
    u.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int];u.GetWindowLongW.restype=ctypes.c_long
    u.SetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long];u.SetWindowLongW.restype=ctypes.c_long
    u.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
    u.IsZoomed.argtypes=[wintypes.HWND];u.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    u.ShowWindow.argtypes=[wintypes.HWND,ctypes.c_int]
    u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    u.SetWindowRgn.argtypes=[wintypes.HWND,wintypes.HANDLE,wintypes.BOOL]
    g.CreateRoundRectRgn.argtypes=[ctypes.c_int]*6;g.CreateRoundRectRgn.restype=wintypes.HANDLE
    g.DeleteObject.argtypes=[wintypes.HANDLE]
    g.CreateRectRgn.argtypes=[ctypes.c_int]*4;g.CreateRectRgn.restype=wintypes.HANDLE
    g.CombineRgn.argtypes=[wintypes.HANDLE,wintypes.HANDLE,wintypes.HANDLE,ctypes.c_int]
    def hwnd():return u.GetAncestor(root.winfo_id(),2)
    last_region=[None]
    def region(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        a=wintypes.RECT();u.GetWindowRect(h,ctypes.byref(a));w=a.right-a.left;z=a.bottom-a.top
        zoomed=bool(u.IsZoomed(h));key=(h,w,z,zoomed)
        if key==last_region[0] or min(w,z)<30:return
        last_region[0]=key
        if zoomed:u.SetWindowRgn(h,None,True)
        else:
            reg=g.CreateRoundRectRgn(0,0,w+1,z+1,28,28)
            bottom=g.CreateRectRgn(0,22,w+1,z+1);g.CombineRgn(reg,reg,bottom,2);g.DeleteObject(bottom)
            if not u.SetWindowRgn(h,reg,True):g.DeleteObject(reg)
    def frame(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        s=u.GetWindowLongW(h,-16)
        desired=s&~(0x00C00000|0x00040000) # sem título e sem borda; grip Tk mantém redimensionamento
        if s!=desired:
            u.SetWindowLongW(h,-16,desired)
            u.SetWindowPos(h,None,0,0,0,0,0x37)
        region()
    def toggle():
        h=hwnd()
        if h:u.ShowWindow(h,9 if u.IsZoomed(h) else 3)
    def minimise():
        h=hwnd()
        if h:u.ShowWindow(h,6)
    def close():
        # original WM_DELETE_WINDOW custom protocol (investigation stop/return) preserved.
        protocol=root.protocol('WM_DELETE_WINDOW')
        if protocol:root.tk.eval(protocol)
        else:root.destroy()
    def drag(e):
        h=hwnd()
        if h:u.ReleaseCapture();u.SendMessageW(h,0xA1,2,0)
        return 'break'
    bg = head.cget('background') if 'background' in head.keys() else ttk.Style().lookup('TFrame','background') or '#eeeeee'
    fg = '#f4f5fa' if sum(root.winfo_rgb(bg)) < 100000 else '#1f2732'
    ctrl = tk.Frame(head, bg=bg)
    if name:
        ctrl.pack(side='right',before=head.pack_slaves()[0],padx=(3,9))
    else:
        ctrl.place(relx=1,x=-9,y=8,anchor='ne')
    handle = tk.Label(ctrl,text='⠿',bg=bg,fg=fg,cursor='fleur',font=('Segoe UI Symbol',12))
    handle.pack(side='left',padx=3)
    for label,action in [('−',minimise),('□',toggle),('×',close)]:
        tk.Button(ctrl,text=label,command=action,takefocus=True,width=2,relief='flat',bd=0,
                  bg=bg,fg=fg,activebackground='#b33139' if label=='×' else '#506079',
                  activeforeground='white',font=('Segoe UI Symbol',12)).pack(side='left',padx=1)
    handle.bind('<ButtonPress-1>',drag)
    if name:
        head.bind('<ButtonPress-1>',drag,add='+')
        head.bind('<Double-Button-1>',lambda e:toggle(),add='+')
    root.bind('<Map>',frame,add='+');root.bind('<Configure>',region,add='+')
    root.after_idle(frame)
    # Native Tk sizegrip maintains resize without the Windows rim.
    grip=ttk.Sizegrip(root);grip.place(relx=1,rely=1,anchor='se',x=-2,y=-2)
    root._frame_controls=ctrl
    root._frame_grip=grip






import os, sys
import tkinter as tk
from tkinter import filedialog, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sessao as S

BG = "#07070f"; FG = "#e6e6f5"; AC = "#3b2a55"


class MenuPrincipal(tk.Tk):
    def __init__(self):
        super().__init__(); janela_desktop(self)
        self.title("🌀 ESTUDIO DE AUTO-HIPNOSE")
        self.geometry("560x560")
        self.configure(bg=BG)

        tk.Label(self, text="🌀", bg=BG, font=("Arial", 54)).pack(pady=(28, 0))
        tk.Label(self, text="ESTUDIO DE AUTO-HIPNOSE", bg=BG, fg=FG,
                 font=("Georgia", 20, "bold")).pack()
        tk.Label(self, text="mandala · frequencias · voz · auto-programacao",
                 bg=BG, fg="#8888aa", font=("Arial", 10)).pack(pady=(2, 24))

        def botao(txt, cmd, cor):
            b = tk.Button(self, text=txt, command=cmd, bg=cor, fg="white",
                          font=("Arial", 13, "bold"), width=28, height=2, bd=0,
                          activebackground="#4a3a66")
            b.pack(pady=7)
            return b

        botao("＋  CRIAR NOVA SESSAO", self.criar_nova, "#2a553b")
        botao("📂  IMPORTAR SESSAO", self.importar, "#2a2a55")
        botao("📚  BIBLIOTECA (todas)", self.biblioteca, "#3b2a55")
        botao("✕  SAIR", self.destroy, "#552a2a")

        tk.Label(self, text=f"sessoes em: {S.PASTA_SESSOES}", bg=BG, fg="#556",
                 font=("Arial", 8)).pack(side="bottom", pady=10)

    # -------------------------------------------------- acoes
    def abrir_editor(self, sess, retorno=None):
        import tela_editor
        self.withdraw()
        def voltar():
            if retorno is not None:
                try:
                    retorno.deiconify(); retorno._recarregar(); retorno.lift()
                    return
                except Exception:
                    pass
            self.deiconify(); self.lift()
        tela_editor.EditorSessao(self, sess, ao_fechar=voltar)

    def abrir_player(self, sess, retorno=None):
        import tela_player
        origem = retorno or self
        origem.withdraw() if retorno is not None else self.withdraw()
        pl = tela_player.PlayerHipnose(self, sess)
        pl.focus_force()

    def criar_nova(self):
        self.abrir_editor(S.sessao_nova("Nova Sessao"))

    def importar(self):
        cam = filedialog.askopenfilename(
            title="Importar sessao",
            initialdir=S.PASTA_SESSOES,
            filetypes=[("Sessao de hipnose", "*.hipnose.json"), ("JSON", "*.json"), ("Todos", "*.*")])
        if not cam:
            return
        try:
            sess = S.carregar(cam)
        except Exception as e:
            messagebox.showerror("Erro ao importar", str(e))
            return
        self.abrir_editor(sess)

    def biblioteca(self):
        import tela_biblioteca
        self.withdraw()
        tela_biblioteca.Biblioteca(self, self.abrir_editor, self.abrir_player)


def main():
    app = MenuPrincipal()
    app.mainloop()


if __name__ == "__main__":
    main()
