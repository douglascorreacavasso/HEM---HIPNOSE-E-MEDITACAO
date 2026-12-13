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
import os, sys
import tkinter as tk
from tkinter import filedialog, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sessao as S

BG = "#07070f"; FG = "#e6e6f5"; AC = "#3b2a55"


class MenuPrincipal(tk.Tk):
    def __init__(self):
        super().__init__()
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
