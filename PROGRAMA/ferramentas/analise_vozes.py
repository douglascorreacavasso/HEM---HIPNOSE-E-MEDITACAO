# -*- coding: utf-8 -*-
"""
analise_vozes.py - ANALISE de fala de inducao (ferramenta de pesquisa, 15/11).

Pedido do doug: estudar videos de hipnose/meditacao guiada (chakras, resolver
problemas, habilidades) - o que e falado, COMO e falado, que sons sao usados - e
comparar a voz deles com a nossa.

Entrada: uma pasta com, para cada video, <id>.vtt (legenda automatica com tempo)
e/ou <id>.m4a|wav (um trecho do audio). Saida: JSON com as medidas e um resumo.

Medidas do TEXTO (legenda): palavras, palavras por minuto falado, tamanho das
frases, pausas entre falas, marcadores de linguagem hipnotica (permissiva,
pressuposicao, comando, respiracao, contagem, visualizacao, corpo, tempo,
chakras/cores/mantras), frequencias de 2 e 3 palavras (padroes de fala).
Medidas da VOZ (audio): tom medio e variacao (F0, YIN), brilho (centroide
espectral), inclinacao espectral (voz "macia" tem menos agudo), faixa dinamica,
proporcao de silencio. NADA de texto alheio vai para o programa: so numeros e
padroes; as frases do HIPNO-LAB sao escritas do zero.
"""
import os, re, sys, json, glob, wave, subprocess, collections, unicodedata
import numpy as np

SR = 16000

MARCADORES = {
    "permissiva": ["pode", "permita", "permite", "deixe", "deixa", "talvez", "se quiser", "quando quiser", "do seu jeito", "no seu tempo"],
    "pressuposicao": ["enquanto", "a cada", "quanto mais", "cada vez mais", "ja", "agora mesmo", "continua", "ainda mais"],
    "comando": ["relaxe", "respire", "sinta", "imagine", "visualize", "solte", "feche", "perceba", "observe", "concentre", "imagina"],
    "respiracao": ["respira", "respire", "inspire", "inspira", "expire", "solte o ar", "ar entra", "respiracao"],
    "aprofundar": ["mais fundo", "profundo", "profundamente", "afundando", "descendo", "mais e mais", "relaxado", "relaxada"],
    "contagem": ["dez", "nove", "oito", "sete", "seis", "cinco", "quatro", "tres", "dois", "um"],
    "visualizacao": ["luz", "cor", "brilho", "brilhante", "imagem", "veja", "enxergue", "energia", "esfera"],
    "corpo": ["corpo", "ombros", "bracos", "pernas", "peito", "coluna", "cabeca", "maos", "pes", "testa", "musculos"],
    "chakra": ["chakra", "raiz", "sacral", "sacro", "plexo", "cardiaco", "coracao", "laringeo", "garganta", "terceiro olho", "frontal", "coronario", "coroa"],
    "cores": ["vermelho", "vermelha", "laranja", "amarelo", "amarela", "verde", "azul", "indigo", "violeta", "dourada", "dourado", "branca", "branco", "prateada"],
    "mantra": ["lam", "vam", "ram", "yam", "ham", "om", "aum"],
    "tempo_futuro": ["a partir de agora", "daqui pra frente", "cada dia", "todos os dias", "amanha", "sempre que"],
    "seguranca": ["seguro", "segura", "protegido", "protegida", "em paz", "tranquilo", "tranquila", "calma"],
}


def sem_acento(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------ legenda (VTT)
_RE_T = re.compile(r"(\d+):(\d+):(\d+)[.,](\d+)\s+-->\s+(\d+):(\d+):(\d+)[.,](\d+)")


def _seg(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def ler_vtt(caminho):
    """Falas (ini, fim, texto) sem as repeticoes do formato 'rolante' do YouTube."""
    blocos, atual = [], None
    for ln in open(caminho, encoding="utf-8", errors="ignore"):
        ln = ln.rstrip("\n")
        m = _RE_T.search(ln)
        if m:
            atual = [_seg(*m.groups()[:4]), _seg(*m.groups()[4:]), []]
            blocos.append(atual)
            continue
        if atual is not None and ln.strip() and not ln.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            atual[2].append(re.sub(r"<[^>]+>", "", ln).strip())
    falas, ultimo = [], ""
    for ini, fim, linhas in blocos:
        for l in linhas:
            if l and l != ultimo and not ultimo.endswith(l):
                novo = l[len(ultimo):].strip() if l.startswith(ultimo) and ultimo else l
                if novo:
                    falas.append((ini, fim, novo))
                ultimo = l
    return falas


_RE_PAL = re.compile(r"<(\d+):(\d+):(\d+)[.,](\d+)><c>([^<]*)</c>")


def palavras_tempo(caminho):
    """Legenda automatica do YouTube: (inicio, palavra) de cada palavra."""
    out, cue = [], None
    for ln in open(caminho, encoding="utf-8", errors="ignore"):
        m = _RE_T.search(ln)
        if m:
            cue = _seg(*m.groups()[:4])
            continue
        if "<c>" in ln and cue is not None:
            primeira = ln.split("<", 1)[0].strip()
            if primeira:
                out.append((cue, primeira))
            for g in _RE_PAL.finditer(ln):
                w = g.group(5).strip()
                if w:
                    out.append((_seg(*g.groups()[:4]), w))
    return out


def falas_de_palavras(pal, junta=0.9):
    """agrupa palavras em trechos de fala (pausa maior que 'junta' separa)."""
    fl = []
    for t, w in pal:
        if fl and t - fl[-1][3] <= junta:
            fl[-1][1] = t + 0.45; fl[-1][2].append(w); fl[-1][3] = t
        else:
            fl.append([t, t + 0.45, [w], t])
    return [(a, b, " ".join(ws)) for a, b, ws, _ in fl]


def ritmo_palavras(pal):
    if len(pal) < 20:
        return {}
    ts = np.array([t for t, _ in pal])
    g = np.diff(ts)
    fala = np.minimum(g, 0.9).sum()
    pausas = g[g > 1.2] - 0.45
    return dict(ppm_falando=round(len(pal) / max(1e-6, fala) * 60, 1),
                pausas_por_minuto=round(len(pausas) / max(1e-6, (ts[-1] - ts[0]) / 60), 1),
                pausa_mediana_s=round(float(np.median(pausas)), 2) if pausas.size else 0,
                pausa_p90_s=round(float(np.percentile(pausas, 90)), 2) if pausas.size else 0,
                tempo_em_silencio=round(float(pausas.sum() / max(1e-6, ts[-1] - ts[0])), 2),
                palavras_por_trecho=round(len(pal) / max(1, len(pausas) + 1), 1))


def analisar_texto(falas):
    if not falas:
        return {}
    texto = " ".join(f[2] for f in falas)
    pal = re.findall(r"[a-z0-9]+", sem_acento(texto))
    dur = max(f[1] for f in falas) - min(f[0] for f in falas)
    fala_s = sum(max(0.0, f[1] - f[0]) for f in falas)
    gaps = [falas[i + 1][0] - falas[i][1] for i in range(len(falas) - 1)]
    gaps = [g for g in gaps if g > 0.3]
    norm = " " + " ".join(pal) + " "
    marc = {}
    for k, lst in MARCADORES.items():
        n = sum(norm.count(" " + sem_acento(x) + " ") for x in lst)
        marc[k] = round(n / max(1, len(pal)) * 1000, 1)     # por mil palavras
    # estrutura: categoria dominante em cada decimo do audio (inducao -> trabalho -> retorno)
    t0, t1 = min(f[0] for f in falas), max(f[1] for f in falas)
    fases = []
    for k in range(10):
        a_, b_ = t0 + (t1 - t0) * k / 10, t0 + (t1 - t0) * (k + 1) / 10
        tx = " " + " ".join(re.findall(r"[a-z0-9]+", sem_acento(" ".join(f[2] for f in falas if a_ <= f[0] < b_)))) + " "
        cont = {cat: sum(tx.count(" " + sem_acento(x) + " ") for x in lst) for cat, lst in MARCADORES.items()}
        top = sorted(cont.items(), key=lambda kv: -kv[1])[:2]
        fases.append("+".join(c for c, n in top if n) or "-")
    unicas = len(set(pal)) / max(1, len(pal))
    bi = collections.Counter(zip(pal, pal[1:]))
    tri = collections.Counter(zip(pal, pal[1:], pal[2:]))
    return dict(palavras=len(pal), duracao_s=round(dur, 1),
                ppm_geral=round(len(pal) / max(1e-6, dur) * 60, 1),
                pausas_mais_de_0_3s=len(gaps), pausa_media_s=round(float(np.mean(gaps)), 2) if gaps else 0,
                pausa_p90_s=round(float(np.percentile(gaps, 90)), 2) if gaps else 0,
                marcadores_por_mil=marc, fases_por_decimo=fases, variedade_vocabulario=round(unicas, 3),
                pares_frequentes=[" ".join(k) for k, _ in bi.most_common(25)],
                trios_frequentes=[" ".join(k) for k, _ in tri.most_common(25)])


# ------------------------------------------------------------ audio
def decodificar(caminho, ini=None, dur=None):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-v", "error"]
    if ini is not None:
        cmd += ["-ss", str(ini)]
    cmd += ["-i", caminho]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def f0_yin(x, fmin=60, fmax=400, jan=0.04, passo=0.01, limiar=0.15):
    n, h = int(SR * jan), int(SR * passo)
    tmax = int(SR / fmin)
    f0 = []
    for i in range(0, len(x) - n - tmax, h):
        q = x[i:i + n + tmax]
        if np.sqrt(np.mean(q[:n] ** 2)) < 0.01:
            continue
        # funcao diferenca por FFT
        a = q[:n]
        d = np.zeros(tmax)
        e0 = np.sum(a ** 2)
        for tau in range(int(SR / fmax), tmax):
            b = q[tau:tau + n]
            d[tau] = e0 + np.sum(b ** 2) - 2 * np.dot(a, b)
        cm = np.ones(tmax)
        acum = np.cumsum(d[1:])
        cm[1:] = d[1:] * np.arange(1, tmax) / np.maximum(acum, 1e-9)
        cand = np.where(cm[int(SR / fmax):] < limiar)[0]
        if cand.size:
            tau = cand[0] + int(SR / fmax)
            while tau + 1 < tmax and cm[tau + 1] < cm[tau]:
                tau += 1
            f0.append(SR / tau)
    return np.array(f0)


def analisar_audio(x):
    if x.size < SR:
        return {}
    jan = int(0.03 * SR)
    m = x.size // jan
    rms = np.sqrt(np.mean(x[:m * jan].reshape(m, jan) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    voz = db > db.max() - 30
    # F0 numa amostra (para nao demorar): ate 40 s de trechos com voz
    amostra = x[: int(SR * 40)]
    f0 = f0_yin(amostra[::1])
    spec = np.abs(np.fft.rfft(x[: (x.size // 2048) * 2048].reshape(-1, 2048) * np.hanning(2048), axis=1))
    fr = np.fft.rfftfreq(2048, 1 / SR)
    pot = spec ** 2
    cent = float(np.sum(pot.mean(0) * fr) / np.sum(pot.mean(0)))
    graves = pot[:, (fr >= 80) & (fr < 500)].sum()
    agudos = pot[:, (fr >= 2000) & (fr < 6000)].sum()
    return dict(f0_mediana_hz=round(float(np.median(f0)), 1) if f0.size else 0,
                f0_variacao_semitons=round(float(12 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))), 1) if f0.size > 10 else 0,
                centroide_hz=round(cent),
                graves_sobre_agudos_db=round(float(10 * np.log10(graves / max(agudos, 1e-12))), 1),
                faixa_dinamica_db=round(float(np.percentile(db[voz], 95) - np.percentile(db[voz], 10)), 1) if voz.any() else 0,
                proporcao_silencio=round(float(1 - voz.mean()), 2))


def decodificar_estereo(caminho):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run([ff, "-v", "error", "-i", caminho, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768.0


def analisar_camadas(caminho, falas, offset=240.0):
    """Voz x fundo: nivel da voz acima da musica (dB), picos do fundo e se ha
    batida binaural (pico grave diferente entre esquerdo e direito)."""
    x = decodificar_estereo(caminho)
    if x.shape[0] < SR * 5:
        return {}
    dur = x.shape[0] / SR
    fala = np.zeros(x.shape[0], bool)
    for ini, fim, _ in falas:
        a, b = int((ini - offset) * SR), int((fim - offset) * SR)
        if b > 0 and a < x.shape[0]:
            fala[max(0, a):min(x.shape[0], b)] = True
    mono = x.mean(1)
    if fala.mean() < 0.05 or fala.mean() > 0.97:
        return dict(obs="sem trechos de fala/silencio suficientes para separar voz e fundo")
    rms = lambda v: float(np.sqrt(np.mean(v ** 2)) + 1e-9)
    voz_db = 20 * np.log10(rms(mono[fala]))
    fundo = x[~fala]
    fundo_db = 20 * np.log10(rms(fundo.mean(1)))
    # espectro do fundo (onde ninguem fala), canal a canal
    n = 1 << 16
    pedacos = [fundo[i:i + n] for i in range(0, fundo.shape[0] - n, n)][:20]
    out = dict(voz_acima_do_fundo_db=round(voz_db - fundo_db, 1), fundo_db=round(fundo_db, 1),
               fala_proporcao=round(float(fala.mean()), 2))
    if pedacos:
        fr = np.fft.rfftfreq(n, 1 / SR)
        L = np.mean([np.abs(np.fft.rfft(p[:, 0] * np.hanning(n))) for p in pedacos], axis=0)
        R = np.mean([np.abs(np.fft.rfft(p[:, 1] * np.hanning(n))) for p in pedacos], axis=0)
        M = (L + R) / 2
        faixa = (fr >= 40) & (fr <= 1200)
        idx = np.where(faixa)[0]
        top = idx[np.argsort(M[idx])[-6:]][::-1]
        out["picos_do_fundo_hz"] = [round(float(fr[i]), 1) for i in top]
        g = (fr >= 60) & (fr <= 600)
        gi = np.where(g)[0]
        pl, pr = fr[gi[np.argmax(L[gi])]], fr[gi[np.argmax(R[gi])]]
        dif = abs(pl - pr)
        corr = float(np.corrcoef(pedacos[0][:, 0], pedacos[0][:, 1])[0, 1])
        out["pico_esq_hz"], out["pico_dir_hz"] = round(float(pl), 1), round(float(pr), 1)
        out["binaural_provavel"] = bool(0.5 <= dif <= 40 and max(L[gi].max(), R[gi].max()) > 5 * np.median(M[gi]))
        out["batida_hz"] = round(float(dif), 1) if out["binaural_provavel"] else 0
        out["correlacao_esq_dir"] = round(corr, 2)
    return out


def main(pasta, saida):
    res = {}
    ids = sorted({os.path.splitext(os.path.basename(p))[0].split(".")[0] for p in glob.glob(os.path.join(pasta, "*"))})
    for i in ids:
        r = {}
        vtts = glob.glob(os.path.join(pasta, i + "*.vtt"))
        falas = []
        if vtts:
            pal = palavras_tempo(vtts[0])
            falas = falas_de_palavras(pal) if pal else ler_vtt(vtts[0])
            r["texto"] = analisar_texto(ler_vtt(vtts[0]))
            r["ritmo"] = ritmo_palavras(pal)
        auds = [p for p in glob.glob(os.path.join(pasta, i + "*")) if p.lower().endswith((".m4a", ".wav", ".webm", ".mp3", ".opus"))]
        if auds:
            r["voz"] = analisar_audio(decodificar(auds[0]))
            if vtts:
                try:
                    r["camadas"] = analisar_camadas(auds[0], falas)
                except Exception as e:
                    r["camadas"] = dict(erro=str(e))
        if r:
            res[i] = r
            print(i, json.dumps({k: (v if k != "texto" else {kk: v[kk] for kk in ("palavras", "ppm_geral", "pausa_media_s")}) for k, v in r.items()}, ensure_ascii=False)[:400], flush=True)
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
