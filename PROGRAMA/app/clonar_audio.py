# -*- coding: utf-8 -*-
"""
clonar_audio.py - CLONAR e MELHORAR audios de transe (numpy + ffmpeg local).

ANALISAR / CLONAR: le qualquer arquivo e descobre, janela por janela:
  - batida binaural (pico do ouvido esquerdo x pico do direito), portadora
  - batida isocronica (modulacao do volume do tom) e monaural (dois tons juntos)
  - cor do ruido de fundo (branco / rosa / marrom) pela inclinacao do espectro
  - se ha fala, nivel (RMS) e pico
  e transforma a curva da batida em ETAPAS de dose (vira uma dose sua).

MELHORAR: corta, tira DC, reduz chiado (porta espectral), equaliza, muda a
velocidade, poe eco, fades e nivel final com limitador.

Honestidade: clonar aqui e recriar os PARAMETROS do som (batida, portadora,
ruido, nivel), nao copiar a gravacao. Clonar uma VOZ humana exigiria um modelo
neural grande que nao esta instalado.
"""
import os, subprocess, io
import numpy as np

SR = 44100
MAX_S = 3 * 3600


def decodificar(caminho, max_s=MAX_S):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([ff, "-v", "error", "-t", str(int(max_s)), "-i", caminho, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode != 0 or not r.stdout:
        raise ValueError("não consegui ler esse áudio")
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
    if x.shape[0] < SR:
        raise ValueError("áudio curto demais (menos de 1 s)")
    return x


def _pico(sp, f, lo, hi):
    """Frequencia do maior pico em [lo,hi] com interpolacao parabolica + proeminencia (dB)."""
    i0, i1 = np.searchsorted(f, lo), np.searchsorted(f, hi)
    if i1 - i0 < 5:
        return None, 0.0
    seg = sp[i0:i1]
    k = int(np.argmax(seg))
    prom = 10 * np.log10((seg[k] + 1e-20) / (np.median(seg) + 1e-20))
    if 0 < k < len(seg) - 1:
        a, b, c = np.log(seg[k - 1] + 1e-20), np.log(seg[k] + 1e-20), np.log(seg[k + 1] + 1e-20)
        d = 0.5 * (a - c) / (a - 2 * b + c + 1e-20)
    else:
        d = 0.0
    df = f[1] - f[0]
    return f[i0 + k] + d * df, float(prom)


def _rdp(pts, tol):
    """Ramer-Douglas-Peucker para simplificar a curva da batida."""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    best, idx = -1.0, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        yl = y0 + (y1 - y0) * (x - x0) / (x1 - x0 + 1e-12)
        if abs(y - yl) > best:
            best, idx = abs(y - yl), i
    if best <= tol:
        return [pts[0], pts[-1]]
    return _rdp(pts[:idx + 1], tol)[:-1] + _rdp(pts[idx:], tol)


def analisar(x):
    n = x.shape[0]
    dur = n / SR
    jan = 8.0
    passo = max(jan, dur / 300.0)
    tempos, batidas, portadoras, tipos = [], [], [], []
    w = int(jan * SR)
    hann = np.hanning(w).astype(np.float32)
    f = np.fft.rfftfreq(w, 1 / SR)
    for t0 in np.arange(0, max(0.0, dur - jan) + 1e-9, passo):
        i = int(t0 * SR)
        seg = x[i:i + w]
        if seg.shape[0] < w:
            break
        L = np.abs(np.fft.rfft(seg[:, 0] * hann)) ** 2
        Rr = np.abs(np.fft.rfft(seg[:, 1] * hann)) ** 2
        fl, pl = _pico(L, f, 40, 1200)
        fr, pr = _pico(Rr, f, 40, 1200)
        tipo, bat, port = None, None, None
        if fl and fr and pl > 18 and pr > 18 and 0.3 <= abs(fr - fl) <= 45:
            tipo, bat, port = "binaural", abs(fr - fl), min(fl, fr)
        else:
            mono = seg.mean(axis=1)
            M = np.abs(np.fft.rfft(mono * hann)) ** 2
            f1, p1 = _pico(M, f, 40, 1200)
            if f1 and p1 > 18:
                # monaural: segundo pico perto do primeiro
                M2 = M.copy(); k = np.searchsorted(f, f1); M2[max(0, k - 3):k + 4] = 0
                f2, p2 = _pico(M2, f, max(40, f1 - 45), f1 + 45)
                simetrico = False
                if f2:
                    # isocronico tem bandas laterais dos DOIS lados do tom (f1 - b e f1 + b);
                    # monaural sao so dois tons de altura parecida
                    b_ = abs(f2 - f1); kc = np.searchsorted(f, f1)
                    ka, kb = np.searchsorted(f, f1 - b_), np.searchsorted(f, f1 + b_)
                    viz = lambda k: float(M[max(0, k - 2):k + 3].max())
                    lados = min(viz(ka), viz(kb)); centro = viz(kc)
                    queda = 10 * np.log10(centro / (lados + 1e-20))   # isocronico ~4 dB; monaural >20 dB
                    dif12 = 10 * np.log10(centro / (viz(np.searchsorted(f, f2)) + 1e-20))  # monaural ~0 dB
                    simetrico = 1.5 < queda < 10 and dif12 > 1.5
                if f2 and p2 > 18 and 0.3 <= abs(f2 - f1) <= 45 and not simetrico:
                    tipo, bat, port = "monaural", abs(f2 - f1), min(f1, f2)
                elif simetrico:
                    tipo, bat, port = "isocronico", abs(f2 - f1), f1
                else:
                    # isocronico: modulacao do envelope do tom
                    banda = np.fft.rfft(mono)
                    ff = np.fft.rfftfreq(mono.size, 1 / SR)
                    banda[(ff < f1 * 0.8) | (ff > f1 * 1.2)] = 0
                    env = np.abs(np.fft.irfft(banda, mono.size))
                    env = env[: env.size // 200 * 200].reshape(-1, 200).mean(axis=1)  # 220,5 Hz
                    E = np.abs(np.fft.rfft(env - env.mean())) ** 2
                    fe = np.fft.rfftfreq(env.size, 200 / SR)
                    fb, pb = _pico(E, fe, 0.5, 45)
                    if fb and pb > 15:
                        tipo, bat, port = "isocronico", fb, f1
                    else:
                        tipo, port = "tom", f1
        tempos.append(float(t0 + jan / 2)); batidas.append(bat); portadoras.append(port); tipos.append(tipo)
    validos = [k for k, b in enumerate(batidas) if b is not None]
    from collections import Counter
    tipo_dom = Counter(t for t in tipos if t).most_common(1)
    tipo_dom = tipo_dom[0][0] if tipo_dom else "nenhum"
    curva = [(tempos[k], batidas[k]) for k in validos]
    if len(curva) >= 3:  # mediana de 3 para tirar soluco
        ys = [c[1] for c in curva]
        ys = [float(np.median(ys[max(0, i - 1):i + 2])) for i in range(len(ys))]
        curva = [(c[0], y) for c, y in zip(curva, ys)]
    etapas = []
    if curva:
        pts = [(0.0, curva[0][1])] + curva + [(dur, curva[-1][1])]
        tol = 0.25
        simp = _rdp(pts, tol)
        while len(simp) > 11:
            tol *= 1.5; simp = _rdp(pts, tol)
        for (xa, ya), (xb, yb) in zip(simp[:-1], simp[1:]):
            if xb - xa > 1e-6:
                etapas.append([round((xb - xa) / dur, 4), round(float(ya), 2), round(float(yb), 2)])
    port_ok = [p for p in portadoras if p]
    # ruido: inclinacao do espectro medio entre 150 e 6000 Hz (regiao sem o tom)
    mono = x.mean(axis=1)
    m = min(mono.size, SR * 120)
    idx = np.linspace(0, mono.size - m, 1).astype(int)[0]
    sp = np.abs(np.fft.rfft(mono[idx:idx + m])) ** 2
    fs = np.fft.rfftfreq(m, 1 / SR)
    sel = (fs > 150) & (fs < 6000)
    if port_ok:
        bats = [b for b in batidas if b]
        larg = 30 + 4 * (max(bats) if bats else 0)   # tom + bandas laterais da batida
        for p in set(round(v) for v in port_ok):
            sel &= np.abs(fs - p) > larg
    bandas = np.geomspace(150, 6000, 24)
    pot = [np.mean(sp[sel & (fs >= a) & (fs < b)]) for a, b in zip(bandas[:-1], bandas[1:]) if np.any(sel & (fs >= a) & (fs < b))]
    inclin = 0.0
    if len(pot) > 4:
        xs = np.log10(np.sqrt(bandas[:-1] * bandas[1:]))[:len(pot)]
        inclin = float(np.polyfit(xs, np.log10(np.array(pot) + 1e-20), 1)[0])  # ~0 branco, -1 rosa, -2 marrom
    cor = "branco" if inclin > -0.5 else ("rosa" if inclin > -1.5 else "marrom")
    # ha ruido de verdade? potencia fora do tom comparada com a total
    frac = float(sp[sel].sum() / (sp.sum() + 1e-20)) if np.any(sel) else 0.0
    if frac < 1e-3:
        cor = "nenhum"
    # fala: energia na banda da voz que oscila no ritmo de silabas (3-7 Hz)
    vb = np.fft.rfft(mono[idx:idx + m]); vb[(fs < 300) | (fs > 3400)] = 0
    ve = np.abs(np.fft.irfft(vb, m)); ve = ve[: ve.size // 441 * 441].reshape(-1, 441).mean(axis=1)
    VE = np.abs(np.fft.rfft(ve - ve.mean())) ** 2; fv = np.fft.rfftfreq(ve.size, 0.01)
    fala = float(VE[(fv > 3) & (fv < 7)].sum() / (VE[(fv > 0.2) & (fv < 20)].sum() + 1e-20))
    rms = float(np.sqrt(np.mean(x[::5] ** 2))) + 1e-12
    total_ruido = float(np.sqrt(np.mean(sp[sel]))) if np.any(sel) else 0.0
    return {
        "duracao": round(dur, 1), "tipo": tipo_dom,
        "portadora": round(float(np.median(port_ok)), 1) if port_ok else None,
        "batida_media": round(float(np.mean([c[1] for c in curva])), 2) if curva else None,
        "curva": [[round(t, 1), round(b, 2)] for t, b in curva],
        "etapas": etapas, "janelas": len(tempos), "janelas_com_batida": len(validos),
        "ruido": {"cor": cor, "inclinacao": round(inclin, 2), "presente": cor != "nenhum",
                  "fracao": round(frac, 4)},
        "fala_provavel": fala > 0.35, "indice_fala": round(fala, 2),
        "rms_db": round(20 * np.log10(rms), 1), "pico_db": round(20 * np.log10(float(np.abs(x).max()) + 1e-12), 1),
    }


# ------------------------------------------------------------------ melhorar
def _blocos(x, func, bloco_s=30.0, sobra_s=1.0):
    """Aplica func em blocos com margem dos dois lados e guarda so o miolo:
    a margem absorve as bordas do filtro (memoria baixa em arquivos longos)."""
    n = x.shape[0]
    B, X = int(bloco_s * SR), int(sobra_s * SR)
    if n <= B + 2 * X:
        return func(x)
    out = np.empty_like(x)
    for i in range(0, n, B):
        a, b = max(0, i - X), min(n, i + B + X)
        y = func(x[a:b])
        k = min(B, n - i)
        out[i:i + k] = y[i - a:i - a + k]
    return out


def reduzir_chiado(x, forca=0.6):
    """Porta espectral: estima o 'chao' de ruido por frequencia e subtrai."""
    if forca <= 0:
        return x
    N, H = 2048, 512
    win = np.hanning(N).astype(np.float32)

    def proc(seg):
        out = np.zeros_like(seg)
        for c in range(seg.shape[1]):
            s = seg[:, c]
            m = (len(s) - N) // H + 1
            if m < 4:
                out[:, c] = s; continue
            idx = np.arange(N)[None, :] + H * np.arange(m)[:, None]
            Q = np.fft.rfft(s[idx] * win, axis=1)
            mag = np.abs(Q)
            chao = np.percentile(mag, 15, axis=0)
            g = np.clip(1 - forca * 1.5 * chao / (mag + 1e-9), 0.08, 1.0)
            y = np.fft.irfft(Q * g, N, axis=1) * win
            acc = np.zeros(len(s), np.float32); peso = np.zeros(len(s), np.float32)
            np.add.at(acc, idx, y.astype(np.float32)); np.add.at(peso, idx, np.tile(win ** 2, (m, 1)))
            out[:, c] = np.where(peso > 1e-3, acc / np.maximum(peso, 1e-3), s)
        return out
    return _blocos(x, proc, 20.0, 0.5)


def melhorar(x, op):
    """op: dict com inicio, fim, chiado, graves, agudos, velocidade, eco, fade_in,
    fade_out, nivel, limitador, mono."""
    import estudio_audio as EA, audio_freq as AF
    n = x.shape[0]
    a = int(max(0.0, float(op.get("inicio", 0))) * SR)
    fim = float(op.get("fim", 0) or 0)
    b = n if fim <= 0 else min(n, int(fim * SR))
    x = x[a:b].copy()
    if x.shape[0] < SR // 2:
        raise ValueError("o corte deixou o áudio vazio")
    x -= x.mean(axis=0, keepdims=True)
    if op.get("mono"):
        x[:] = x.mean(axis=1, keepdims=True)
    x = reduzir_chiado(x, float(op.get("chiado", 0)))
    g, ag = float(op.get("graves", 0)), float(op.get("agudos", 0))
    if abs(g) > 0.05 or abs(ag) > 0.05:
        x = _blocos(x, lambda s: EA.eq_voz(s, g, ag), 30.0, 0.5)
    vel = float(op.get("velocidade", 1.0))
    if abs(vel - 1.0) > 0.005:
        vel = max(0.5, min(2.0, vel))
        x = AF.reamostrar(x, SR * vel, SR)   # mais lento = mais grave (efeito fita)
    eco = float(op.get("eco", 0))
    if eco > 0:
        x = _blocos(x, lambda s: AF.reverb_suave(s, eco), 30.0, 2.0)
    EA.fades(x, float(op.get("fade_in", 0)), float(op.get("fade_out", 0)))
    EA.nivel_e_limite(x, float(op.get("nivel", -16)), bool(op.get("limitador", True)))
    return x
