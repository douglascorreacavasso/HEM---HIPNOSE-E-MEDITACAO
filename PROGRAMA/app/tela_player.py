# -*- coding: utf-8 -*-
"""
tela_player.py - PLAYER AO VIVO da sessao de auto-hipnose (tela cheia).

Mostra: imagem de foco (fundo de leve) + mandala hipnotica por cima +
frase atual (fade in/out) + circulo de respiracao + audio (freq + voz) tocando.
Dirigido por relogio de parede pra sincronizar com o audio pre-montado.

ESC ou botao VOLTAR encerra.
"""
import os, math, time, threading
import tkinter as tk

import engine_mandala as E
import audio_freq as AF
import player_audio as PA
import exportar_video as EV
from engine_mandala import Image, ImageDraw, ImageFilter
try:
    from PIL import ImageTk
    TEM_TK_IMG = True
except Exception:
    TEM_TK_IMG = False


def _fase_respiracao(t, modo):
    return E.fase_respiracao(t, modo)


class PlayerHipnose(tk.Toplevel):
    def __init__(self, master, sessao):
        super().__init__(master)
        self.sessao = sessao
        self.title("● SESSAO — " + sessao.get("nome", ""))
        self.configure(bg="#04040a")
        self.geometry("1100x700")
        self._job = None
        self._t = 0.0
        self._cena = None
        self._wh = (0, 0)
        self._foco_cache = None
        self._foco_wh = (0, 0)
        self._tk_img = None
        self._t0 = None
        self.tocador = PA.TocadorWav()

        m = sessao.get("mandala", {})
        self.pal = E.PALETAS.get(m.get("paleta"))
        self.ecfg = E.ESTILOS_MAP.get(m.get("estilo"), E.ESTILOS[0][1])
        self.fcfg = E.FUNDOS_MAP.get(m.get("fundo"))
        self.vel = float(m.get("velocidade", 1.0))
        self.rastro = bool(m.get("rastro", True))
        self.fade = float(m.get("fade", 0.12))
        self.respira = m.get("respiracao", "off")

        # barra minima
        bar = tk.Frame(self, bg="#0e0e1a"); bar.pack(fill="x")
        tk.Button(bar, text="⟵ VOLTAR (ESC)", command=self._sair,
                  bg="#2a2a44", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=4, pady=3)
        self.lbl_status = tk.Label(bar, text="preparando audio...", fg="#88f", bg="#0e0e1a")
        self.lbl_status.pack(side="left", padx=10)
        tk.Button(bar, text="⛶ TELA CHEIA", command=self._toggle_cheia,
                  bg="#2a2a44", fg="white").pack(side="right", padx=4)

        self.cv = tk.Canvas(self, bg="#04040a", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda e: self._sair())
        self.protocol("WM_DELETE_WINDOW", self._sair)
        self._cheia = False

        # constroi audio em thread pra nao travar a abertura
        self.segs = []
        self.dur_total = EV._linha_do_tempo(sessao)[1] or 30.0
        threading.Thread(target=self._preparar_audio, daemon=True).start()
        self._job = self.after(80, self._frame)

    # ---------------------------------------------------- audio
    def _preparar_audio(self):
        try:
            wav, dur, segs = EV.construir_audio_completo(
                self.sessao, log=lambda *a: None)
            self.segs = segs
            self.dur_total = dur
            back = self.tocador.backend or "sem audio"
            self.after(0, lambda: self.lbl_status.config(
                text=f"tocando · audio: {back} · {dur:.0f}s"))
            self._t0 = time.time()
            self.tocador.tocar(wav, loop=False)
        except Exception as e:
            self.after(0, lambda: self.lbl_status.config(text=f"audio falhou: {e}"))
            self._t0 = time.time()

    # ---------------------------------------------------- imagem de foco
    def _foco(self, w, h):
        cam = self.sessao.get("imagem_foco", "")
        if not cam or not os.path.exists(cam):
            return None
        if self._foco_cache is not None and self._foco_wh == (w, h):
            return self._foco_cache
        img = EV._carregar_foco(cam, w, h, float(self.sessao.get("imagem_opacidade", 0.25)))
        self._foco_cache = img
        self._foco_wh = (w, h)
        return img

    # ---------------------------------------------------- frase atual
    def _frase_em(self, ts):
        for sg in self.segs:
            if sg["ini"] <= ts < sg["ini"] + sg["dur"]:
                d = ts - sg["ini"]
                a = min(1.0, d / 1.5, (sg["dur"] - d) / 1.5)
                return sg["texto"], max(0.0, a), sg.get("cor", "")
        return "", 0.0, ""

    # ---------------------------------------------------- dims
    def _dims(self):
        w = self.cv.winfo_width() or 1080
        h = self.cv.winfo_height() or 640
        return max(320, w), max(320, h)

    # ---------------------------------------------------- loop de quadro
    def _frame(self):
        w, h = self._dims()
        self.cv.delete("all")
        ts = (time.time() - self._t0) if self._t0 else 0.0

        if TEM_TK_IMG and E.TEM_PIL:
            if self._cena is None or self._wh != (w, h):
                self._cena = Image.new("RGBA", (w, h), E.FUNDO_BASE + (255,))
                self._wh = (w, h)
            fade = self.fade if self.rastro else 1.0
            # base = foco + mandala com trail
            preto = Image.new("RGBA", (w, h), E.FUNDO_BASE + (255,))
            self._cena = Image.blend(self._cena, preto, fade)
            bgl, ink, g = E._desenha_conteudo(self._t, w, h, self.pal, self.ecfg, self.fcfg)
            foco = self._foco(w, h)
            if foco is not None:
                self._cena.alpha_composite(foco)
            self._cena.alpha_composite(bgl)
            self._cena.alpha_composite(ink.filter(ImageFilter.GaussianBlur(g)))
            self._cena.alpha_composite(ink)
            self._tk_img = ImageTk.PhotoImage(self._cena.convert("RGB"))
            self.cv.create_image(w // 2, h // 2, image=self._tk_img)
        else:
            self.cv.create_text(w//2, h//2, text="Instale Pillow p/ o visual.", fill="white")

        # frase por cima (texto nativo do canvas -> nitido)
        texto, alpha, cor = self._frase_em(ts)
        if texto and alpha > 0.02:
            grad = int(230 * alpha)
            fill = f"#{grad:02x}{grad:02x}{grad:02x}"
            self.cv.create_text(w/2, h*0.74, text=texto, fill=fill,
                                font=("Georgia", max(16, w//32), "bold"),
                                width=int(w*0.8), justify="center")

        # respiracao
        fr2, txt = _fase_respiracao(self._t, self.respira)
        if fr2 is not None:
            cx, cy = w/2, h*0.30
            rr = 14 + 30 * fr2
            hueN = (self._t*10 + 90) % 360
            r, g2, b, _ = E.hsla(hueN, 1.0, 0.6, 1.0)
            self.cv.create_oval(cx-rr, cy-rr, cx+rr, cy+rr, outline=f"#{r:02x}{g2:02x}{b:02x}", width=3)
            self.cv.create_text(cx, cy, text=txt, fill="white", font=("Arial", 11, "bold"))

        # terminou?
        if ts >= self.dur_total + 1:
            self.lbl_status.config(text="sessao concluida")

        self._t += 0.05 * self.vel
        self._job = self.after(45, self._frame)

    # ---------------------------------------------------- controles
    def _toggle_cheia(self):
        self._cheia = not self._cheia
        try:
            self.attributes("-fullscreen", self._cheia)
        except Exception:
            pass
        self._cena = None
        self._foco_cache = None

    def _sair(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = None
        try:
            self.tocador.parar()
        except Exception:
            pass
        try:
            if self.master is not None:
                self.master.deiconify(); self.master.lift()
        except Exception:
            pass
        self.destroy()
