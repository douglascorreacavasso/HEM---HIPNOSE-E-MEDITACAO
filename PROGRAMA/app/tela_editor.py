# -*- coding: utf-8 -*-
"""
tela_editor.py - EDITOR da sessao de auto-hipnose.

Aqui o Doug monta tudo:
  - nome + modo (transe / guiado)
  - imagem de foco (fundo de leve, estilo "O Segredo") + opacidade
  - objetivo (o que quer vibrar)
  - lista de frases com timing por frase, respiracao, pausa, repeticoes, chakra
  - config da mandala (estilo/paleta/fundo/respiracao/velocidade/rastro)
  - config de frequencia (binaural/isocronico/tom + faixa + solfeggio + ruido rosa)
  - config de voz (3 modelos, velocidade, volume, pausa)
  - botoes: SALVAR, REPRODUZIR, EXPORTAR MP4
"""
import os, threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser

import engine_mandala as E
import audio_freq as AF
import sessao as S
import chakras as CH
import tts_voz as TTS


BG = "#0e0e1a"; BG2 = "#141426"; FG = "#dcdcf0"; AC = "#3b2a55"


def _sub(parent, txt):
    f = tk.LabelFrame(parent, text=txt, bg=BG2, fg="#9a9ad0",
                      font=("Arial", 10, "bold"), bd=1, relief="groove")
    f.pack(fill="x", padx=8, pady=5)
    return f


def _lbl(parent, txt, **kw):
    return tk.Label(parent, text=txt, bg=parent["bg"], fg=FG, **kw)


class EditorSessao(tk.Toplevel):
    def __init__(self, master, sessao=None, ao_fechar=None):
        super().__init__(master)
        self.sessao = sessao or S.sessao_nova()
        self.ao_fechar = ao_fechar
        self.title("✎ EDITOR — " + self.sessao.get("nome", "Nova Sessao"))
        self.geometry("980x760")
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self._voltar)

        # ---- topo: acoes principais
        topo = tk.Frame(self, bg=BG); topo.pack(fill="x", padx=8, pady=6)
        tk.Button(topo, text="⟵ Menu", command=self._voltar, bg="#2a2a44", fg="white").pack(side="left")
        tk.Button(topo, text="💾 SALVAR", command=self._salvar, bg="#2a553b", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left", padx=4)
        tk.Button(topo, text="▶ REPRODUZIR", command=self._reproduzir, bg="#3b2a55", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left", padx=4)
        tk.Button(topo, text="🎬 EXPORTAR MP4", command=self._exportar, bg="#553b2a", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left", padx=4)
        tk.Button(topo, text="🎧 EXPORTAR ÁUDIO", command=self._exportar_audio, bg="#2a4a55", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left", padx=4)
        self.lbl_msg = tk.Label(topo, text="", bg=BG, fg="#8f8")
        self.lbl_msg.pack(side="left", padx=10)

        # ---- corpo com scroll
        cont = tk.Frame(self, bg=BG); cont.pack(fill="both", expand=True)
        canvas = tk.Canvas(cont, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(cont, orient="vertical", command=canvas.yview)
        self.corpo = tk.Frame(canvas, bg=BG)
        self.corpo.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.corpo, anchor="nw", width=940)
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta/120), "units"))

        self._montar_geral()
        self._montar_frases()
        self._montar_mandala()
        self._montar_frequencia()
        self._montar_voz()
        self._preencher()

    # ============================================= SECOES
    def _montar_geral(self):
        f = _sub(self.corpo, "1 · GERAL")
        lin = tk.Frame(f, bg=BG2); lin.pack(fill="x", padx=6, pady=4)
        _lbl(lin, "Nome:").pack(side="left")
        self.var_nome = tk.StringVar()
        tk.Entry(lin, textvariable=self.var_nome, width=32).pack(side="left", padx=4)
        _lbl(lin, "Modo:").pack(side="left", padx=(12, 2))
        self.var_modo = tk.StringVar()
        ttk.Combobox(lin, textvariable=self.var_modo, values=S.MODOS, width=10,
                     state="readonly").pack(side="left")

        lin2 = tk.Frame(f, bg=BG2); lin2.pack(fill="x", padx=6, pady=4)
        _lbl(lin2, "Objetivo (o que voce quer vibrar / manifestar):").pack(anchor="w")
        self.txt_obj = tk.Text(lin2, height=2, width=100, bg="#0a0a18", fg=FG, insertbackground=FG)
        self.txt_obj.pack(fill="x", pady=2)

        lin3 = tk.Frame(f, bg=BG2); lin3.pack(fill="x", padx=6, pady=4)
        _lbl(lin3, "Imagem de foco (fundo):").pack(side="left")
        self.var_img = tk.StringVar()
        tk.Entry(lin3, textvariable=self.var_img, width=52).pack(side="left", padx=4)
        tk.Button(lin3, text="Escolher...", command=self._escolher_img,
                  bg="#2a2a44", fg="white").pack(side="left")
        _lbl(lin3, "Opacidade:").pack(side="left", padx=(10, 2))
        self.var_opac = tk.DoubleVar(value=0.25)
        tk.Scale(lin3, from_=0.05, to=0.9, resolution=0.05, orient="horizontal",
                 variable=self.var_opac, length=120, bg=BG2, fg=FG, highlightthickness=0).pack(side="left")

    def _montar_frases(self):
        f = _sub(self.corpo, "2 · FRASES (afirmacoes / comandos)  —  limite " + str(S.LIMITE_FRASES))
        top = tk.Frame(f, bg=BG2); top.pack(fill="x", padx=6, pady=3)
        tk.Button(top, text="＋ Add frase", command=self._add_frase, bg="#2a553b", fg="white").pack(side="left")
        tk.Button(top, text="✎ Editar", command=self._edit_frase, bg="#2a2a44", fg="white").pack(side="left", padx=3)
        tk.Button(top, text="✖ Remover", command=self._rem_frase, bg="#552a2a", fg="white").pack(side="left")
        tk.Button(top, text="▲", command=lambda: self._mover(-1), bg="#2a2a44", fg="white", width=3).pack(side="left", padx=(10,1))
        tk.Button(top, text="▼", command=lambda: self._mover(1), bg="#2a2a44", fg="white", width=3).pack(side="left")
        tk.Button(top, text="🕉 Carregar ABERTURA DE CHAKRAS", command=self._carregar_chakras,
                  bg="#3b2a55", fg="white").pack(side="right")
        tk.Button(top, text="🌀 Carregar INDUÇÃO HIPNÓTICA", command=self._carregar_inducao,
                  bg="#2a4a55", fg="white").pack(side="right", padx=4)

        self.lst =ttk.Treeview(f, columns=("t", "s", "resp", "chk"), show="headings", height=8)
        for c, txt, wid in [("t", "Frase", 420), ("s", "seg", 50), ("resp", "Respiracao", 140), ("chk", "Chakra", 150)]:
            self.lst.heading(c, text=txt); self.lst.column(c, width=wid, anchor="w")
        self.lst.pack(fill="x", padx=6, pady=4)
        self.lbl_dur = tk.Label(f, text="", bg=BG2, fg="#8ad")
        self.lbl_dur.pack(anchor="w", padx=6, pady=(0, 4))

    def _montar_mandala(self):
        f = _sub(self.corpo, "3 · MANDALA (visual hipnotico)")
        g = tk.Frame(f, bg=BG2); g.pack(fill="x", padx=6, pady=4)
        _lbl(g, "Estilo:").grid(row=0, column=0, sticky="w")
        self.var_estilo = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_estilo, values=E.ESTILOS_NOMES, width=28,
                     state="readonly").grid(row=0, column=1, padx=4, pady=2)
        _lbl(g, "Paleta:").grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.var_paleta = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_paleta, values=list(E.PALETAS), width=24,
                     state="readonly").grid(row=0, column=3, padx=4)
        _lbl(g, "Fundo:").grid(row=1, column=0, sticky="w")
        self.var_fundo = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_fundo, values=E.FUNDOS_NOMES, width=28,
                     state="readonly").grid(row=1, column=1, padx=4, pady=2)
        _lbl(g, "Respiracao:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        self.var_resp_m = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_resp_m, values=["off"] + list(E.RESPIRACOES),
                     width=24, state="readonly").grid(row=1, column=3, padx=4)
        _lbl(g, "Velocidade:").grid(row=2, column=0, sticky="w")
        self.var_vel_m = tk.DoubleVar(value=1.0)
        tk.Scale(g, from_=0.2, to=4.0, resolution=0.1, orient="horizontal", variable=self.var_vel_m,
                 length=160, bg=BG2, fg=FG, highlightthickness=0).grid(row=2, column=1, sticky="w")
        self.var_rastro = tk.BooleanVar(value=True)
        tk.Checkbutton(g, text="Rastro", variable=self.var_rastro, bg=BG2, fg=FG,
                       selectcolor="#2a2a44", activebackground=BG2).grid(row=2, column=2, sticky="w", padx=(10,0))
        tk.Button(g, text="🎲 aleatorio", command=self._aleatorio_mandala, bg="#2a2a44",
                  fg="white").grid(row=2, column=3, sticky="w")

    def _montar_frequencia(self):
        f = _sub(self.corpo, "4 · FREQUENCIA SONORA (fones recomendados p/ binaural)")
        g = tk.Frame(f, bg=BG2); g.pack(fill="x", padx=6, pady=4)
        _lbl(g, "Tipo:").grid(row=0, column=0, sticky="w")
        self.var_ftipo = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_ftipo, values=["binaural", "isocronico", "tom", "off"],
                     width=14, state="readonly").grid(row=0, column=1, padx=4)
        _lbl(g, "Faixa cerebral:").grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.var_faixa = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_faixa, values=list(AF.FAIXAS), width=28,
                     state="readonly").grid(row=0, column=3, padx=4)
        _lbl(g, "Portadora Hz:").grid(row=1, column=0, sticky="w")
        self.var_port = tk.DoubleVar(value=200.0)
        tk.Scale(g, from_=80, to=440, resolution=1, orient="horizontal", variable=self.var_port,
                 length=160, bg=BG2, fg=FG, highlightthickness=0).grid(row=1, column=1, sticky="w")
        _lbl(g, "Solfeggio (p/ 'tom'):").grid(row=1, column=2, sticky="w", padx=(10, 0))
        self.var_solf = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_solf, values=list(AF.SOLFEGGIO), width=28,
                     state="readonly").grid(row=1, column=3, padx=4)
        _lbl(g, "Volume:").grid(row=2, column=0, sticky="w")
        self.var_fvol = tk.DoubleVar(value=0.35)
        tk.Scale(g, from_=0.0, to=1.0, resolution=0.05, orient="horizontal", variable=self.var_fvol,
                 length=160, bg=BG2, fg=FG, highlightthickness=0).grid(row=2, column=1, sticky="w")
        self.var_ruido = tk.BooleanVar(value=True)
        tk.Checkbutton(g, text="Ruido rosa (chuva)", variable=self.var_ruido, bg=BG2, fg=FG,
                       selectcolor="#2a2a44", activebackground=BG2).grid(row=2, column=2, sticky="w", padx=(10,0))
        self.var_rvol = tk.DoubleVar(value=0.10)
        tk.Scale(g, from_=0.0, to=0.5, resolution=0.02, orient="horizontal", variable=self.var_rvol,
                 length=120, bg=BG2, fg=FG, highlightthickness=0).grid(row=2, column=3, sticky="w")
        tk.Button(g, text="▶ testar 5s", command=self._testar_freq, bg="#2a2a44",
                  fg="white").grid(row=0, column=4, padx=8)

    def _montar_voz(self):
        f = _sub(self.corpo, "5 · VOZ (fala de indução — offline, vozes do Windows)")
        g = tk.Frame(f, bg=BG2); g.pack(fill="x", padx=6, pady=4)
        self.var_voz_on = tk.BooleanVar(value=True)
        tk.Checkbutton(g, text="Voz ativa", variable=self.var_voz_on, bg=BG2, fg=FG,
                       selectcolor="#2a2a44", activebackground=BG2).grid(row=0, column=0, sticky="w")
        _lbl(g, "Modelo:").grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.var_voz_m = tk.StringVar()
        ttk.Combobox(g, textvariable=self.var_voz_m, values=list(TTS.PERFIS_ROTULOS.values()),
                     width=28, state="readonly").grid(row=0, column=2, padx=4)
        _lbl(g, "Velocidade (palavras/min):").grid(row=1, column=0, sticky="w")
        self.var_voz_vel = tk.IntVar(value=110)
        tk.Scale(g, from_=70, to=200, resolution=5, orient="horizontal", variable=self.var_voz_vel,
                 length=160, bg=BG2, fg=FG, highlightthickness=0).grid(row=1, column=1, sticky="w")
        _lbl(g, "Volume:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        self.var_voz_vol = tk.DoubleVar(value=0.9)
        tk.Scale(g, from_=0.2, to=1.0, resolution=0.05, orient="horizontal", variable=self.var_voz_vol,
                 length=140, bg=BG2, fg=FG, highlightthickness=0).grid(row=1, column=3, sticky="w")
        _lbl(g, "Pausa entre frases (s):").grid(row=2, column=0, sticky="w")
        self.var_voz_pausa = tk.DoubleVar(value=3.0)
        tk.Scale(g, from_=0.0, to=10.0, resolution=0.5, orient="horizontal", variable=self.var_voz_pausa,
                 length=160, bg=BG2, fg=FG, highlightthickness=0).grid(row=2, column=1, sticky="w")
        _lbl(g, "Eco (sala):").grid(row=2, column=2, sticky="w", padx=(10, 0))
        self.var_voz_eco = tk.DoubleVar(value=0.25)
        tk.Scale(g, from_=0.0, to=0.8, resolution=0.05, orient="horizontal", variable=self.var_voz_eco,
                 length=140, bg=BG2, fg=FG, highlightthickness=0).grid(row=2, column=3, sticky="w")
        tem = getattr(TTS, "TEM_TTS", False)
        stat = ("✓ " + TTS.descricao_motor()) if tem else "⚠ sem motor de voz"
        tk.Label(g, text=stat + "   ·   pausas no texto: ...  ou  [pausa 3]", bg=BG2,
                 fg=("#8f8" if tem else "#fa8")).grid(row=3, column=0, columnspan=4, sticky="w")

    # ============================================= PREENCHER / COLETAR
    def _preencher(self):
        s = self.sessao
        self.var_nome.set(s.get("nome", ""))
        self.var_modo.set(s.get("modo", "transe"))
        self.txt_obj.delete("1.0", "end"); self.txt_obj.insert("1.0", s.get("objetivo", ""))
        self.var_img.set(s.get("imagem_foco", ""))
        self.var_opac.set(s.get("imagem_opacidade", 0.25))
        m = s.get("mandala", {})
        self.var_estilo.set(m.get("estilo", E.ESTILOS_NOMES[0]))
        self.var_paleta.set(m.get("paleta", list(E.PALETAS)[1]))
        self.var_fundo.set(m.get("fundo", E.FUNDOS_NOMES[1]))
        self.var_resp_m.set(m.get("respiracao", "off"))
        self.var_vel_m.set(m.get("velocidade", 1.0))
        self.var_rastro.set(m.get("rastro", True))
        fq = s.get("frequencia", {})
        self.var_ftipo.set(fq.get("tipo", "binaural"))
        self.var_faixa.set(fq.get("faixa", list(AF.FAIXAS)[2]))
        self.var_port.set(fq.get("portadora", 200.0))
        self.var_solf.set(fq.get("solfeggio", list(AF.SOLFEGGIO)[3]))
        self.var_fvol.set(fq.get("vol", 0.35))
        self.var_ruido.set(fq.get("ruido_rosa", True))
        self.var_rvol.set(fq.get("vol_ruido", 0.10))
        vz = s.get("voz", {})
        self.var_voz_on.set(vz.get("ativa", True))
        rot = TTS.PERFIS_ROTULOS.get(vz.get("modelo", "masculina_hipnose"))
        self.var_voz_m.set(rot)
        self.var_voz_vel.set(vz.get("velocidade", 110))
        self.var_voz_vol.set(vz.get("volume", 0.9))
        self.var_voz_pausa.set(vz.get("pausa_entre_frases", 3.0))
        self.var_voz_eco.set(vz.get("eco", 0.25))
        self._refresh_frases()

    def _coletar(self):
        s = self.sessao
        s["nome"] = self.var_nome.get().strip() or "Sessao"
        s["modo"] = self.var_modo.get()
        s["objetivo"] = self.txt_obj.get("1.0", "end").strip()
        s["imagem_foco"] = self.var_img.get().strip()
        s["imagem_opacidade"] = float(self.var_opac.get())
        s["mandala"] = dict(estilo=self.var_estilo.get(), paleta=self.var_paleta.get(),
                            fundo=self.var_fundo.get(), respiracao=self.var_resp_m.get(),
                            velocidade=float(self.var_vel_m.get()), rastro=bool(self.var_rastro.get()),
                            fade=s.get("mandala", {}).get("fade", 0.12))
        s["frequencia"] = dict(tipo=self.var_ftipo.get(), faixa=self.var_faixa.get(),
                               portadora=float(self.var_port.get()), solfeggio=self.var_solf.get(),
                               vol=float(self.var_fvol.get()), ruido_rosa=bool(self.var_ruido.get()),
                               vol_ruido=float(self.var_rvol.get()))
        rot2mod = {v: k for k, v in TTS.PERFIS_ROTULOS.items()}
        s["voz"] = dict(ativa=bool(self.var_voz_on.get()),
                        modelo=rot2mod.get(self.var_voz_m.get(), "masculina_hipnose"),
                        velocidade=int(self.var_voz_vel.get()), volume=float(self.var_voz_vol.get()),
                        pausa_entre_frases=float(self.var_voz_pausa.get()),
                        eco=float(self.var_voz_eco.get()))
        return s

    # ============================================= FRASES
    def _refresh_frases(self):
        for i in self.lst.get_children():
            self.lst.delete(i)
        for fr in self.sessao.get("frases", []):
            txt = fr.get("texto", "")[:70]
            self.lst.insert("", "end", values=(txt, fr.get("segundos", 15),
                            fr.get("respiracao", "off"), fr.get("chakra", "")))
        self.lbl_dur.config(text=f"{len(self.sessao.get('frases', []))} frase(s) · "
                                 f"duracao estimada ~ {S.duracao_estimada(self._coletar_soft()):.0f}s")

    def _coletar_soft(self):
        # coleta so o necessario pra estimar duracao sem mexer em tudo
        try:
            self.sessao["voz"]["pausa_entre_frases"] = float(self.var_voz_pausa.get())
            self.sessao["voz"]["ativa"] = bool(self.var_voz_on.get())
        except Exception:
            pass
        return self.sessao

    def _add_frase(self):
        if len(self.sessao.get("frases", [])) >= S.LIMITE_FRASES:
            messagebox.showwarning("Limite", f"Maximo de {S.LIMITE_FRASES} frases.")
            return
        self._dialog_frase(S.frase_nova())

    def _edit_frase(self):
        sel = self.lst.selection()
        if not sel:
            return
        idx = self.lst.index(sel[0])
        self._dialog_frase(self.sessao["frases"][idx], idx)

    def _rem_frase(self):
        sel = self.lst.selection()
        if not sel:
            return
        idx = self.lst.index(sel[0])
        del self.sessao["frases"][idx]
        self._refresh_frases()

    def _mover(self, d):
        sel = self.lst.selection()
        if not sel:
            return
        i = self.lst.index(sel[0]); j = i + d
        fr = self.sessao["frases"]
        if 0 <= j < len(fr):
            fr[i], fr[j] = fr[j], fr[i]
            self._refresh_frases()
            self.lst.selection_set(self.lst.get_children()[j])

    def _dialog_frase(self, frase, idx=None):
        d = tk.Toplevel(self); d.title("Frase"); d.configure(bg=BG2); d.geometry("560x420")
        d.transient(self); d.grab_set()
        _lbl(d, "Texto da frase / comando:").pack(anchor="w", padx=10, pady=(10, 0))
        txt = tk.Text(d, height=4, width=60, bg="#0a0a18", fg=FG, insertbackground=FG)
        txt.pack(fill="x", padx=10); txt.insert("1.0", frase.get("texto", ""))
        g = tk.Frame(d, bg=BG2); g.pack(fill="x", padx=10, pady=8)
        _lbl(g, "Duracao (s):").grid(row=0, column=0, sticky="w")
        v_seg = tk.DoubleVar(value=frase.get("segundos", 15))
        tk.Spinbox(g, from_=2, to=300, textvariable=v_seg, width=6, increment=1).grid(row=0, column=1, padx=4)
        _lbl(g, "Pausa depois (s):").grid(row=0, column=2, sticky="w", padx=(10, 0))
        v_pausa = tk.DoubleVar(value=frase.get("pausa", 1.5))
        tk.Spinbox(g, from_=0, to=60, textvariable=v_pausa, width=6, increment=0.5).grid(row=0, column=3, padx=4)
        _lbl(g, "Repeticoes:").grid(row=1, column=0, sticky="w")
        v_rep = tk.IntVar(value=frase.get("repeticoes", 1))
        tk.Spinbox(g, from_=1, to=20, textvariable=v_rep, width=6).grid(row=1, column=1, padx=4)
        _lbl(g, "Respiracao:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        v_resp = tk.StringVar(value=frase.get("respiracao", "off"))
        ttk.Combobox(g, textvariable=v_resp, values=["off"] + list(E.RESPIRACOES), width=18,
                     state="readonly").grid(row=1, column=3, padx=4)
        _lbl(g, "Chakra (opcional, modo guiado):").grid(row=2, column=0, columnspan=2, sticky="w", pady=(8,0))
        v_chk = tk.StringVar(value=frase.get("chakra", ""))
        ttk.Combobox(g, textvariable=v_chk, values=[""] + CH.CHAKRA_NOMES, width=26,
                     state="readonly").grid(row=2, column=2, columnspan=2, sticky="w", pady=(8,0))

        def salvar():
            frase["texto"] = txt.get("1.0", "end").strip()
            frase["segundos"] = float(v_seg.get())
            frase["pausa"] = float(v_pausa.get())
            frase["repeticoes"] = int(v_rep.get())
            frase["respiracao"] = v_resp.get()
            chk = v_chk.get()
            frase["chakra"] = chk
            if chk and chk in CH.CHAKRA_MAP:
                c = CH.CHAKRA_MAP[chk]
                frase["cor"] = c["cor"]; frase["freq"] = c["freq"]; frase["mantra"] = c["mantra"]
            if idx is None:
                self.sessao.setdefault("frases", []).append(frase)
            self._refresh_frases()
            d.destroy()

        bf = tk.Frame(d, bg=BG2); bf.pack(fill="x", padx=10, pady=10)
        tk.Button(bf, text="Salvar frase", command=salvar, bg="#2a553b", fg="white",
                  font=("Arial", 10, "bold")).pack(side="left")
        tk.Button(bf, text="Cancelar", command=d.destroy, bg="#552a2a", fg="white").pack(side="left", padx=4)

    def _carregar_chakras(self):
        if self.sessao.get("frases") and not messagebox.askyesno(
                "Chakras", "Isso vai ADICIONAR as 7 frases dos chakras. Continuar?"):
            return
        for fr in CH.roteiro_abertura_chakras():
            base = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"])
            base.update(chakra=fr["chakra"], cor=fr["cor"], freq=fr["freq"], mantra=fr["mantra"])
            self.sessao.setdefault("frases", []).append(base)
        self.var_modo.set("guiado")
        self._refresh_frases()

    def _carregar_inducao(self):
        import roteiros_inducao as RI
        resp = messagebox.askyesnocancel(
            "Indução hipnótica",
            "Vou SUBSTITUIR as frases pela fala de indução completa\n"
            "(respiração, relaxamento, escada 10→1, lugar seguro, sugestões do\n"
            "seu OBJETIVO, âncora e final).\n\n"
            "SIM = terminar DESPERTANDO (contagem 1→5)\n"
            "NÃO = terminar deixando DORMIR (sessão de sono)")
        if resp is None:
            return
        objetivo = self.txt_obj.get("1.0", "end").strip()
        self.sessao["frases"] = []
        for fr in RI.roteiro_inducao(objetivo, "despertar" if resp else "dormir"):
            base = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"])
            base["pausa"] = fr["pausa"]
            self.sessao["frases"].append(base)
        self.var_modo.set("transe")
        self._refresh_frases()

    # ============================================= ACOES
    def _escolher_img(self):
        cam = filedialog.askopenfilename(title="Imagem de foco",
                filetypes=[("Imagens", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Todos", "*.*")])
        if cam:
            self.var_img.set(cam)

    def _aleatorio_mandala(self):
        import random
        self.var_estilo.set(random.choice(E.ESTILOS_NOMES))
        self.var_paleta.set(random.choice(list(E.PALETAS)))
        self.var_fundo.set(random.choice(E.FUNDOS_NOMES[1:]))

    def _testar_freq(self):
        try:
            import tempfile, player_audio
            cfg = dict(tipo=self.var_ftipo.get(), faixa=self.var_faixa.get(),
                       portadora=float(self.var_port.get()), solfeggio=self.var_solf.get(),
                       vol=float(self.var_fvol.get()), ruido_rosa=bool(self.var_ruido.get()),
                       vol_ruido=float(self.var_rvol.get()))
            tr = AF.construir_trilha(cfg, 5.0)
            wav = os.path.join(tempfile.gettempdir(), "_teste_freq.wav")
            AF.salvar_wav(tr, wav)
            if not hasattr(self, "_toc"):
                self._toc = player_audio.TocadorWav()
            self._toc.tocar(wav)
            self.lbl_msg.config(text=f"tocando 5s ({self._toc.backend})", fg="#8f8")
        except Exception as e:
            self.lbl_msg.config(text=f"erro: {e}", fg="#fa8")

    def _salvar(self):
        self._coletar()
        cam = S.salvar(self.sessao)
        self.lbl_msg.config(text="salvo: " + os.path.basename(cam), fg="#8f8")
        self.title("✎ EDITOR — " + self.sessao["nome"])

    def _reproduzir(self):
        self._coletar()
        if not self.sessao.get("frases"):
            if not messagebox.askyesno("Sem frases", "Nenhuma frase. Reproduzir so a mandala+som?"):
                return
        import tela_player
        self.withdraw()
        pl = tela_player.PlayerHipnose(self, self.sessao)
        pl.focus_force()

    def _exportar(self):
        self._coletar()
        cam = filedialog.asksaveasfilename(title="Salvar MP4", defaultextension=".mp4",
                initialfile=S._slug(self.sessao["nome"]) + ".mp4",
                initialdir=os.path.join(os.path.dirname(S.PASTA_SESSOES), "saida_videos"),
                filetypes=[("MP4", "*.mp4")])
        if not cam:
            return
        prog = tk.Toplevel(self); prog.title("Exportando..."); prog.configure(bg=BG2); prog.geometry("420x120")
        prog.transient(self); prog.grab_set()
        lbl = tk.Label(prog, text="Iniciando...", bg=BG2, fg=FG); lbl.pack(pady=10)
        pb = ttk.Progressbar(prog, length=360, mode="determinate"); pb.pack(pady=6)

        def atualizar(frac, msg):
            def go():
                if frac is not None:
                    pb["value"] = frac * 100
                lbl.config(text=msg[:60])
            try:
                prog.after(0, go)
            except Exception:
                pass

        def worker():
            try:
                import exportar_video as EV
                res = EV.exportar(self.sessao, cam, w=1280, h=720, fps=24, progresso=atualizar)
                prog.after(0, lambda: (prog.destroy(),
                           messagebox.showinfo("Pronto", f"MP4 salvo:\n{res}")))
            except Exception as e:
                erro = str(e)  # 'e' some depois do except; guarda o texto
                prog.after(0, lambda: (prog.destroy(),
                           messagebox.showerror("Erro", erro)))
        threading.Thread(target=worker, daemon=True).start()

    def _exportar_audio(self):
        self._coletar()
        pasta = os.path.join(os.path.dirname(S.PASTA_SESSOES), "saida_audios")
        os.makedirs(pasta, exist_ok=True)
        cam = filedialog.asksaveasfilename(title="Salvar áudio da indução", defaultextension=".mp3",
                initialfile=S._slug(self.sessao["nome"]) + ".mp3", initialdir=pasta,
                filetypes=[("MP3", "*.mp3"), ("WAV", "*.wav"), ("M4A", "*.m4a")])
        if not cam:
            return
        prog = tk.Toplevel(self); prog.title("Gerando áudio..."); prog.configure(bg=BG2); prog.geometry("460x90")
        prog.transient(self); prog.grab_set()
        lbl = tk.Label(prog, text="Iniciando...", bg=BG2, fg=FG); lbl.pack(pady=24)

        def log(msg):
            try:
                prog.after(0, lambda: lbl.config(text=str(msg)[:70]))
            except Exception:
                pass

        def worker():
            try:
                import exportar_video as EV
                res = EV.exportar_audio(self.sessao, cam, log=log)
                prog.after(0, lambda: (prog.destroy(),
                           messagebox.showinfo("Pronto", f"Áudio salvo:\n{res}")))
            except Exception as e:
                erro = str(e)
                prog.after(0, lambda: (prog.destroy(),
                           messagebox.showerror("Erro", erro)))
        threading.Thread(target=worker, daemon=True).start()

    def _voltar(self):
        try:
            if hasattr(self, "_toc"):
                self._toc.parar()
        except Exception:
            pass
        if self.ao_fechar:
            self.ao_fechar()
        try:
            if self.master is not None:
                self.master.deiconify(); self.master.lift()
        except Exception:
            pass
        self.destroy()
