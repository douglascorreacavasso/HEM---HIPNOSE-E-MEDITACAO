# -*- coding: utf-8 -*-
"""
tela_biblioteca.py - Lista TODAS as sessoes salvas na pasta e permite
abrir/reproduzir/duplicar/excluir. (o 'ler todos que ja tiver' do Doug)
"""
import os, shutil
import tkinter as tk
from tkinter import ttk, messagebox

import sessao as S

BG = "#0e0e1a"; BG2 = "#141426"; FG = "#dcdcf0"


class Biblioteca(tk.Toplevel):
    def __init__(self, master, abrir_editor, abrir_player):
        super().__init__(master)
        self.abrir_editor = abrir_editor
        self.abrir_player = abrir_player
        self.title("📚 BIBLIOTECA DE SESSOES")
        self.geometry("760x520"); self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self._voltar)

        top = tk.Frame(self, bg=BG); top.pack(fill="x", padx=8, pady=6)
        tk.Button(top, text="⟵ Menu", command=self._voltar, bg="#2a2a44", fg="white").pack(side="left")
        tk.Button(top, text="🔄 Recarregar", command=self._recarregar, bg="#2a2a44", fg="white").pack(side="left", padx=4)
        tk.Label(top, text=f"pasta: {S.PASTA_SESSOES}", bg=BG, fg="#778").pack(side="left", padx=10)

        self.lst = ttk.Treeview(self, columns=("nome", "modo", "n", "data"), show="headings", height=16)
        for c, txt, w in [("nome", "Nome", 300), ("modo", "Modo", 90), ("n", "Frases", 70), ("data", "Salva em", 180)]:
            self.lst.heading(c, text=txt); self.lst.column(c, width=w, anchor="w")
        self.lst.pack(fill="both", expand=True, padx=8, pady=4)
        self.lst.bind("<Double-1>", lambda e: self._abrir())

        bar = tk.Frame(self, bg=BG); bar.pack(fill="x", padx=8, pady=6)
        tk.Button(bar, text="✎ Abrir no editor", command=self._abrir, bg="#3b2a55", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left")
        tk.Button(bar, text="▶ Reproduzir", command=self._reproduzir, bg="#2a553b", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left", padx=4)
        tk.Button(bar, text="⧉ Duplicar", command=self._duplicar, bg="#2a2a44", fg="white").pack(side="left")
        tk.Button(bar, text="✖ Excluir", command=self._excluir, bg="#552a2a", fg="white").pack(side="left", padx=4)

        self._itens = []
        self._recarregar()

    def _recarregar(self):
        for i in self.lst.get_children():
            self.lst.delete(i)
        self._itens = S.listar()
        for it in self._itens:
            self.lst.insert("", "end", values=(it["nome"], it["modo"], it["n_frases"], it["salva_em"]))
        if not self._itens:
            self.lst.insert("", "end", values=("(nenhuma sessao salva ainda)", "", "", ""))

    def _sel(self):
        s = self.lst.selection()
        if not s or not self._itens:
            return None
        idx = self.lst.index(s[0])
        if idx >= len(self._itens):
            return None
        return self._itens[idx]

    def _abrir(self):
        it = self._sel()
        if not it:
            return
        try:
            sess = S.carregar(it["caminho"])
        except Exception as e:
            messagebox.showerror("Erro", str(e)); return
        self.withdraw()
        self.abrir_editor(sess, retorno=self)

    def _reproduzir(self):
        it = self._sel()
        if not it:
            return
        try:
            sess = S.carregar(it["caminho"])
        except Exception as e:
            messagebox.showerror("Erro", str(e)); return
        self.withdraw()
        self.abrir_player(sess, retorno=self)

    def _duplicar(self):
        it = self._sel()
        if not it:
            return
        sess = S.carregar(it["caminho"])
        sess["nome"] = sess.get("nome", "Sessao") + " (copia)"
        S.salvar(sess)
        self._recarregar()

    def _excluir(self):
        it = self._sel()
        if not it:
            return
        if messagebox.askyesno("Excluir", f"Excluir '{it['nome']}'?"):
            try:
                os.remove(it["caminho"])
            except Exception as e:
                messagebox.showerror("Erro", str(e))
            self._recarregar()

    def _voltar(self):
        try:
            if self.master is not None:
                self.master.deiconify(); self.master.lift()
        except Exception:
            pass
        self.destroy()
