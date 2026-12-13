# -*- coding: utf-8 -*-
"""
youtube.py - pacote para postar o video de transe no YouTube (revisao 15/11).

Pedido do doug: gravar a tela de transe "justamente para postar no YouTube".
Junto com o MP4 o programa cria:
  - a CAPA (1280x720 JPG, o tamanho que o YouTube pede): um quadro da propria tela
    de transe com o titulo em neon e a frequencia;
  - a DESCRICAO (.txt): titulo, o que a sessao faz, frequencias/dose, como usar
    (fones, nao dirigir), aviso de luz pulsante quando houver, capitulos e tags.
Nada e enviado: os arquivos ficam na pasta de videos para o usuario postar.
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter

import telas_transe as TT
import doses as D


def _fmt(s):
    s = int(round(s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def info_dose(sessao):
    fq = sessao.get("frequencia") or {}
    nome = fq.get("dose") or ""
    d = D.DOSES.get(nome) if hasattr(D, "DOSES") else None
    tipo = fq.get("tipo", "binaural")
    if d:
        et = d.get("etapas") if isinstance(d, dict) else getattr(d, "etapas", None)
        try:
            ini, fim = float(et[0][1]), float(et[-1][2])
            fundo = min(min(float(e[1]), float(e[2])) for e in et)
            if fundo < min(ini, fim) - 0.2:          # desce e volta
                faixa = f"{ini:g} Hz → {fundo:g} Hz → {fim:g} Hz"
            elif abs(fim - ini) > 0.2:               # so desce ou so sobe
                faixa = f"{ini:g} Hz → {fim:g} Hz"
            else:
                faixa = f"{ini:g} Hz constante"
            faixa = faixa.replace(".", ",")
        except Exception:
            faixa = ""
        return nome, tipo, faixa
    return nome or fq.get("faixa", ""), tipo, fq.get("faixa", "")


def capa(sessao, titulo, caminho, subtitulo=""):
    w, h = 1280, 720
    import copy
    s2 = copy.deepcopy(sessao)
    s2.setdefault("mandala", {})["respiracao"] = "off"   # a capa nao leva o guia de respiracao
    comp = TT.Compositor(s2, w, h, segs=[], dur_total=600)
    img = comp.quadro(37.0, com_texto=False).convert("RGB")
    # escurece a base para o titulo aparecer
    sombra = Image.new("L", (w, h), 0)
    ds = ImageDraw.Draw(sombra)
    for y in range(h):
        ds.line([(0, y), (w, y)], fill=int(170 * max(0.0, (y - h * 0.35) / (h * 0.65)) ** 1.3))
    preto = Image.new("RGB", (w, h), (5, 4, 13))
    img = Image.composite(preto, img, sombra)
    titulo = (titulo or sessao.get("nome") or "Sessão de transe").strip()
    tam = 92
    f = TT._fonte(tam)
    d = ImageDraw.Draw(img)
    while d.textlength(titulo, font=f) > w - 120 and tam > 44:
        tam -= 4
        f = TT._fonte(tam)
    tx = (w - d.textlength(titulo, font=f)) / 2
    ty = h - 210
    brilho = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    db = ImageDraw.Draw(brilho)
    db.text((tx, ty), titulo, font=f, fill=(46, 242, 255, 255))
    brilho = brilho.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img.convert("RGBA"), brilho)
    d = ImageDraw.Draw(img)
    d.text((tx, ty), titulo, font=f, fill=(255, 255, 255, 255))
    if subtitulo:
        subtitulo = subtitulo.replace("→", "–")   # a fonte do Windows nao tem a seta
        f2 = TT._fonte(38)
        sx = (w - d.textlength(subtitulo, font=f2)) / 2
        d.text((sx, ty + tam + 22), subtitulo, font=f2, fill=(255, 140, 225, 255))
    img.convert("RGB").save(caminho, "JPEG", quality=92)
    return caminho


PLURAL = {"binaural": "binaurais", "isocronico": "isocrônicas", "monaural": "monaurais", "puro": "puras", "off": ""}


def descricao(sessao, titulo, dur_s, so_tela, caminho):
    nome, tipo, faixa = info_dose(sessao)
    tp = PLURAL.get(tipo, tipo)
    vis = sessao.get("visual") or {}
    pulso = float(vis.get("pulso_luz", 0) or 0) > 0
    linhas = [titulo, ""]
    if so_tela:
        linhas.append(f"{_fmt(dur_s)} de tela de transe com frequências {tp}" + (f" ({faixa})" if faixa else "") + ".")
    else:
        n = len(sessao.get("frases") or [])
        linhas.append(f"Sessão guiada de {_fmt(dur_s)} com {n} frases de indução, frequências {tp}" + (f" ({faixa})" if faixa else "") + ".")
    if nome:
        linhas.append(f"Programa de frequência: {nome}.")
    linhas += ["", "COMO USAR"]
    if tipo == "binaural":
        linhas.append("• Use FONES DE OUVIDO: o efeito binaural só acontece com um som em cada ouvido.")
    else:
        linhas.append("• Funciona com fones ou caixa de som.")
    linhas += ["• Volume baixo e confortável.", "• Sente ou deite num lugar tranquilo. Não ouça dirigindo ou operando máquinas."]
    if pulso:
        linhas += ["", "⚠ AVISO: este vídeo tem luz pulsante. Não assista se você tem epilepsia fotossensível ou sensibilidade à luz."]
    segs = []
    if not so_tela:
        try:
            import exportar_video as EV
            segs, _ = EV._linha_do_tempo(sessao)
        except Exception:
            segs = []
    if segs:
        linhas += ["", "CAPÍTULOS", "0:00 Início"]
        marcas = [0.2, 0.45, 0.75, 0.92]
        nomes = ["Relaxamento", "Aprofundamento", "Sugestões", "Retorno"]
        for f, nm in zip(marcas, nomes):
            linhas.append(f"{_fmt(dur_s * f)} {nm}")
    tags = ["hipnose", "auto hipnose", "meditação", "relaxamento", "frequência binaural", "ondas theta", "sono profundo", "transe"]
    if nome:
        tags.append(nome.lower())
    linhas += ["", "Feito no HIPNO·LAB (offline).", "", "#" + " #".join(t.replace(" ", "") for t in tags[:8]),
               "", "TAGS: " + ", ".join(tags)]
    with open(caminho, "w", encoding="utf-8") as fo:
        fo.write("\n".join(linhas) + "\n")
    return caminho
