# -*- coding: utf-8 -*-
"""
estudio_audio.py - ESTUDIO DE AUDIO: manipulacao da mixagem (numpy, offline).

  - mixer por canal: voz, batida, paisagens, musica propria, subliminar
  - ducking: o fundo abaixa sozinho enquanto a voz fala
  - voz: equalizador (graves/agudos), posicao (pan), voz 8D girando ao redor da
    cabeca, "dupla inducao" (eco da voz no ouvido oposto)
  - musica propria importada (mp3/wav/ogg/m4a/flac -> ffmpeg local)
  - afirmacoes subliminares em volume baixissimo, em loop
  - fade de entrada/saida, limitador e nivel final (loudness aproximado)
  - analise: forma de onda por canal, espectrograma PNG e niveis medidos
"""
import os, subprocess, tempfile
import numpy as np

SR = 44100

MIXER_PADRAO = {
    "voz": 1.0, "batida": 1.0, "paisagem": 1.0, "musica": 0.6, "subliminar": 0.03,
    # revisao 10/11 (doug: "voz suave, em camadas, com presenca acima da vibracao"):
    # fundo abaixa mais na fala, voz mais quente e sem agudo aspero, e uma
    # 2a camada da propria voz bem baixinha (dobra suave)
    "ducking": 0.6, "fade_in": 6.0, "fade_out": 10.0,
    "voz_graves": 2.5, "voz_agudos": -3.0, "voz_pan": 0.0, "voz_8d": 0.0, "voz_dupla": 0.15,
    "voz_tom_extra": 0, "musica_arquivo": "", "musica_loop": True,
    "subliminar_ativo": False, "subliminar_texto": "", "limitador": True, "nivel_final": -18.0,
}


def mixer_da_sessao(s):
    return dict(MIXER_PADRAO, **(s.get("mixer") or {}))


# ------------------------------------------------------------------ voz
def eq_voz(aud, graves_db=0.0, agudos_db=0.0):
    """Prateleiras suaves: graves (<250 Hz) e agudos (>3 kHz), em dB."""
    if abs(graves_db) < 0.05 and abs(agudos_db) < 0.05 or aud.shape[0] < 64:
        return aud
    n = aud.shape[0]
    F = np.fft.rfft(aud, axis=0)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    g = 10 ** (graves_db / 20.0 * (1.0 / (1.0 + (f / 250.0) ** 2)))
    g *= 10 ** (agudos_db / 20.0 * ((f / 3000.0) ** 2 / (1.0 + (f / 3000.0) ** 2)))
    return np.fft.irfft(F * g[:, None], n, axis=0).astype(np.float32)


def espacializar_voz(faixa, pan=0.0, rpm_8d=0.0, dupla=0.0):
    """faixa (n,2) da voz -> posicao fixa, giro 8D e/ou eco no ouvido oposto."""
    if abs(pan) < 1e-3 and rpm_8d <= 0 and dupla <= 0:
        return faixa
    n = faixa.shape[0]
    mono = faixa.mean(axis=1)
    out = np.empty_like(faixa)
    B = 1 << 20
    for i in range(0, n, B):
        j = min(n, i + B)
        if rpm_8d > 0:
            t = np.arange(i, j, dtype=np.float64) / SR
            p = 0.5 + 0.5 * np.sin(2 * np.pi * rpm_8d / 60.0 * t)
            p = np.clip(p * 0.9 + 0.05 + pan * 0.25, 0, 1)
        else:
            p = np.full(j - i, 0.5 + 0.5 * np.clip(pan, -1, 1))
        out[i:j, 0] = mono[i:j] * np.cos(p * np.pi / 2).astype(np.float32) * 1.41
        out[i:j, 1] = mono[i:j] * np.sin(p * np.pi / 2).astype(np.float32) * 1.41
    if dupla > 0:
        d1, d2 = int(0.025 * SR), int(0.041 * SR)
        out[d1:, 1] += mono[:-d1] * np.float32(dupla * 0.6)
        out[d2:, 0] += mono[:-d2] * np.float32(dupla * 0.35)
    return out


def envelope_voz(faixa, ataque_s=0.08, solta_s=0.9):
    """0..1 de quanto a voz esta soando (para o ducking)."""
    n = faixa.shape[0]
    passo = 441  # 10 ms
    m = n // passo + 1
    pad = np.zeros(m * passo, np.float32)
    pad[:n] = np.abs(faixa).max(axis=1)
    nivel = pad.reshape(m, passo).max(axis=1)
    ref = np.percentile(nivel[nivel > 1e-4], 90) if np.any(nivel > 1e-4) else 1.0
    alvo = np.clip(nivel / (ref + 1e-9), 0, 1)
    env = np.zeros(m, np.float32)
    a = 1 - np.exp(-0.01 / ataque_s); r = 1 - np.exp(-0.01 / solta_s)
    v = 0.0
    for k in range(m):   # m = 1 ponto a cada 10 ms (90 min = 540 mil passos)
        x = alvo[k]
        v += (x - v) * (a if x > v else r)
        env[k] = v
    t_env = np.arange(m) * passo
    return np.interp(np.arange(n), t_env, env).astype(np.float32)


# ------------------------------------------------------------------ musica
def _preencher_musica(a, n, loop=True):
    """Preenche a duração com emendas de ganho complementar, sem somar picos."""
    if a.shape[0] == 0 or n <= 0:
        return None
    if a.shape[0] >= n:
        return a[:n].copy()
    out = np.zeros((n, 2), np.float32)
    tamanho = a.shape[0]
    out[:tamanho] = a
    if not loop:
        return out
    # No máximo meia faixa: evita sobreposição tripla em clipes muito curtos.
    x = min(int(0.5 * SR), tamanho // 2)
    if x:
        rampa = np.linspace(0, 1, x, dtype=np.float32)[:, None] if x > 1 else np.full((1, 1), 0.5, np.float32)
    fim = tamanho
    while fim < n:
        inicio = fim - x
        m = min(tamanho, n - inicio)
        if x:
            out[inicio:fim] = out[inicio:fim] * (1 - rampa) + a[:x] * rampa
        out[fim:inicio + m] = a[x:m]
        fim = inicio + m
    return out


def carregar_musica(caminho, n, loop=True):
    """Decodifica áudio local -> (n,2) float32; limita leitura à duração solicitada."""
    if not caminho or not os.path.isfile(caminho) or n <= 0:
        return None
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([ff, "-nostdin", "-v", "error", "-i", caminho, "-t", f"{n / SR:.9f}",
                        "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode != 0 or not r.stdout or len(r.stdout) % 8:
        return None
    a = np.frombuffer(r.stdout, dtype="<f4").reshape(-1, 2)
    if not np.isfinite(a).all():
        return None
    return _preencher_musica(a, n, loop)


def subliminar(texto, n, voz_modelo, log=print):
    """Afirmacoes faladas em loop continuo, para ficar MUITO baixo sob a mixagem."""
    if not texto.strip() or n <= 0:
        return None
    import tts_voz as TTS, exportar_video as EV
    cam = os.path.join(os.environ.get("AUTOHIPNOSE_CACHE") or os.path.join(tempfile.gettempdir(), "autohipnose_cache"), "subliminar.wav")
    os.makedirs(os.path.dirname(cam), exist_ok=True)
    w = TTS.sintetizar_para_wav(texto, voz_modelo, 150, 1.0, cam)
    if not w:
        return None
    aud = EV._wav_para_stereo(w)
    if aud is None or aud.shape[0] == 0:
        return None
    aud = aud / (np.abs(aud).max() + 1e-9)
    reps = n // aud.shape[0] + 1
    return np.tile(aud, (reps, 1))[:n].astype(np.float32)


# ------------------------------------------------------------------ final
def fades(mix, fin, fout):
    for seg, lado in ((fin, 0), (fout, 1)):
        k = min(mix.shape[0], int(max(0.0, seg) * SR))
        if k > 0:
            r = np.linspace(0, 1, k, dtype=np.float32)[:, None] ** 1.5
            if lado == 0:
                mix[:k] *= r
            else:
                mix[-k:] *= r[::-1]
    return mix


def limitador(mix, teto=0.89, ataque_ms=5.0, solta_ms=120.0):
    """Limitador com envelope de ganho (olha 5 ms a frente). Revisao 10/11: o
    anterior cortava cada amostra com tanh (distorcia os picos da voz)."""
    n = mix.shape[0]
    if n == 0:
        return mix
    if not np.isfinite(teto) or not 0 < teto <= 1:
        raise ValueError("teto deve estar entre 0 e 1")
    if not np.isfinite(ataque_ms) or not np.isfinite(solta_ms) or ataque_ms < 0 or solta_ms < 0:
        raise ValueError("tempos do limitador inválidos")
    B = 64
    m = (n + B - 1) // B
    pad = np.zeros(m * B, np.float32)
    pad[:n] = np.abs(mix).max(axis=1)
    pico = pad.reshape(m, B).max(axis=1)
    alvo = np.minimum(1.0, teto / np.maximum(pico, 1e-9))
    viz = min(m - 1, max(1, int(ataque_ms / 1000 * SR / B)))
    # olhar a frente: o ganho ja comeca a baixar antes do pico chegar
    ah = alvo.copy()
    for k in range(1, viz + 1):
        ah[:-k] = np.minimum(ah[:-k], alvo[k:])
    if ah.min() >= 1.0:
        return mix
    r = np.exp(-B / max(1e-9, solta_ms / 1000 * SR))
    g = np.empty(m, np.float32)
    v = 1.0
    for k in range(m):
        x = ah[k]
        v = x if x < v else x + (v - x) * r
        g[k] = v
    # Nas fronteiras, use o menor ganho dos blocos vizinhos. Assim toda a
    # interpolação dentro de um bloco fica <= g[k] <= alvo[k], inclusive
    # para picos no começo/fim do bloco. Os dois canais usam o mesmo ganho.
    bordas = np.empty(m + 1, np.float32)
    bordas[0], bordas[-1] = g[0], g[-1]
    bordas[1:-1] = np.minimum(g[:-1], g[1:])
    ganho = np.interp(np.arange(n), np.arange(m + 1) * B, bordas).astype(np.float32)
    mix *= ganho[:, None]
    return mix


def nivel_e_limite(mix, alvo_db=-16.0, limitador_on=True, ref=None):
    """Nivel final (RMS dos trechos com som, em dBFS) + limitador.
    Se `ref` (a faixa da voz) vier, mede o nivel SO onde a voz fala - assim o
    volume final e o da voz, nao o do fundo."""
    if mix.shape[0] == 0:
        return mix
    passo = 4410
    m = mix.shape[0] // passo
    if m > 0:
        rms = np.sqrt((mix[:m * passo] ** 2).reshape(m, passo, 2).mean(axis=(1, 2)))
        if ref is not None and ref.shape[0] >= m * passo:
            rv = np.sqrt((ref[:m * passo] ** 2).reshape(m, passo, 2).mean(axis=(1, 2)))
            usar = rv > max(1e-4, np.percentile(rv, 95) * 0.1)
            ativos = rms[usar] if usar.any() else rms[rms > 1e-4]
        else:
            ativos = rms[rms > 1e-4]
        if ativos.size:
            atual = 20 * np.log10(np.sqrt(np.mean(ativos ** 2)) + 1e-12)
            ganho = 10 ** ((float(alvo_db) - atual) / 20.0)
            mix *= np.float32(min(ganho, 8.0))
    if limitador_on:
        limitador(mix)
    pico = float(np.abs(mix).max()) + 1e-9
    if pico > 0.99:
        mix *= np.float32(0.99 / pico)
    return mix


# ------------------------------------------------------------------ analise
def analisar(canais, mix, pontos=600):
    """Forma de onda por canal (picos), niveis em dB e espectrograma (PNG em bytes)."""
    n = mix.shape[0]
    out = {"duracao": round(n / SR, 1), "onda": {}, "niveis": {}}
    if not isinstance(pontos, (int, np.integer)) or pontos <= 0:
        raise ValueError("pontos deve ser um inteiro positivo")
    for nome, a in list(canais.items()) + [("total", mix)]:
        if a is None or a.shape[0] == 0:
            continue
        tamanho = a.shape[0]
        # Cada faixa tem seus próprios intervalos, cobrindo inclusive a cauda.
        limites = np.linspace(0, tamanho, min(pontos, tamanho) + 1, dtype=np.int64)
        pk = np.maximum.reduceat(np.abs(a).max(axis=1), limites[:-1])
        out["onda"][nome] = [round(float(v), 3) for v in pk]
        energia = 0.0
        for inicio in range(0, tamanho, 65536):
            bloco = a[inicio:inicio + 65536].astype(np.float64)
            energia += float(np.sum(bloco * bloco))
        rms = np.sqrt(energia / a.size) + 1e-12
        out["niveis"][nome] = {"rms_db": round(20 * np.log10(rms), 1),
                               "pico_db": round(20 * np.log10(float(pk.max()) + 1e-12), 1)}
    out["espectrograma_png"] = espectrograma(mix)
    return out


def _espectro_db(mix, largura=900, altura=256):
    """Potência média por canal, em escala dBFS de amplitude de senoide.

    A análise não soma os sinais: canais em oposição de fase continuam
    visíveis. Retorna matriz (tempo, frequência crescente) ou None se vazio.
    """
    if (type(largura) is not int or type(altura) is not int
            or not 1 <= largura <= 4096 or not 1 <= altura <= 1024):
        raise ValueError("Dimensões do espectrograma fora dos limites")
    x = np.asarray(mix)
    if x.ndim == 1:
        x = x[:, None]
    if x.ndim != 2 or x.shape[1] not in (1, 2):
        raise ValueError("Áudio deve ser mono ou estéreo")
    if not np.issubdtype(x.dtype, np.number) or np.iscomplexobj(x):
        raise ValueError("Áudio deve conter amostras reais")
    n = x.shape[0]
    if n == 0:
        return None

    janela = 4096
    usados = min(n, janela)
    w = np.hanning(usados) if usados >= 3 else np.ones(usados)
    escala = 2.0 / w.sum()
    for inicio in range(0, n, 65536):
        if not np.isfinite(x[inicio:inicio + 65536]).all():
            raise ValueError("Áudio contém amostras não finitas")
    pos = np.linspace(0, n - usados, largura, dtype=np.int64)
    unicas, inversa = np.unique(pos, return_inverse=True)
    # Interpolação central + pico por faixa logarítmica: nenhum bin interno
    # desaparece só porque está entre dois pixels, especialmente nos agudos.
    bins = np.geomspace(30, 16000, altura) * janela / SR
    lo = np.clip(np.floor(bins).astype(np.int64), 1, janela // 2 - 1)
    peso = bins - lo
    bordas = np.sqrt(bins[:-1] * bins[1:])
    faixa = np.arange(int(np.ceil(30 * janela / SR)),
                      int(np.floor(16000 * janela / SR)) + 1)
    linhas = np.searchsorted(bordas, faixa, side="right")
    out = np.empty((len(unicas), altura), dtype=np.float64)
    # Limita os temporários da FFT e calcula cada posição apenas uma vez.
    for inicio in range(0, len(unicas), 32):
        ps = unicas[inicio:inicio + 32]
        quadros = np.stack([x[p:p + usados] for p in ps]).astype(np.float64)
        F = np.fft.rfft(quadros * w[None, :, None], n=janela, axis=1)
        potencia = np.mean(np.abs(F * escala) ** 2, axis=2)
        valores = potencia[:, lo] * (1 - peso) + potencia[:, lo + 1] * peso
        np.maximum.at(valores.T, linhas, potencia[:, faixa].T)
        out[inicio:inicio + len(ps)] = 10 * np.log10(np.maximum(valores, 1e-8))
    return np.clip(out[inversa], -80.0, 0.0)


def espectrograma(mix, largura=900, altura=256):
    import io
    from PIL import Image

    db = _espectro_db(mix, largura, altura)
    if db is None:
        return b""
    # Mesma paleta visual, agora com escala absoluta: -80 a 0 dBFS.
    S = ((db + 80.0) / 80.0).T[::-1]
    r = np.clip(S * 3 - 1.2, 0, 1)
    g = np.clip(S * 2.2 - 0.9, 0, 1) * 0.9
    b = np.clip(0.35 + S * 1.6, 0, 1) * (1 - r * 0.5)
    img = Image.fromarray((np.stack([r, g, b], axis=-1) * 255).astype(np.uint8), "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()
