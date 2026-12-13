# -*- coding: utf-8 -*-
"""
audio_freq.py - Sintese de frequencias para transe/hipnose.

Tudo gerado por matematica pura (numpy). Nada de arquivos externos, nada online.

  * BINAURAL  : fones de ouvido OBRIGATORIOS. Toca freq F no ouvido esquerdo e
                F+batida no direito. O cerebro percebe a DIFERENCA (a "batida").
                Ex.: 200 Hz esq + 206 Hz dir -> batida de 6 Hz (faixa Theta).
  * ISOCRONICO: pulsos de um mesmo tom ligando/desligando N vezes por segundo.
                Funciona em auto-falante (nao precisa fone).
  * SOLFEGGIO : tons fixos da tradicao (396/417/528/639/741/852 Hz) + 432 Hz.

FAIXAS CEREBRAIS (a "batida" alvo, em Hz):
  Delta 0.5-4  (sono profundo)   Theta 4-8 (transe, meditacao profunda, hipnose)
  Alpha 8-13   (relaxado, foco)  Beta 13-30 (alerta)   Gamma 30-45 (insight)

MUDANCAS 10/11/2026:
  - ruido rosa vetorizado (Voss-McCartney). Antes era um laco Python amostra por
    amostra: 30 min de sessao = 79 milhoes de voltas (varios minutos travado).
  - senos gerados em blocos (fase em float64, saida float32): sessao longa nao
    estoura a RAM e a fase nao perde precisao.
  - isocronico com porta suave (tanh), sem convolucao gigante.
  - WAV gravado em blocos direto no disco.
  - novos: reamostrar() (interpolacao linear) e reverb_suave() para a voz.
"""
import numpy as np
import wave, io

SR = 44100  # taxa de amostragem
_BLOCO = 1 << 20  # ~24 s por bloco

FAIXAS = {
    "Delta 2 Hz (sono profundo)":      2.0,
    "Theta 4 Hz (transe leve)":        4.0,
    "Theta 6 Hz (hipnose)":            6.0,
    "Theta 7 Hz (meditacao profunda)": 7.0,
    "Alpha 10 Hz (relaxado/foco)":     10.0,
    "Alpha 12 Hz (calmo alerta)":      12.0,
    "Beta 15 Hz (concentracao)":       15.0,
    "Gamma 40 Hz (insight)":           40.0,
}

SOLFEGGIO = {
    "432 Hz (afinacao natural)":   432.0,
    "396 Hz (liberar medo)":       396.0,
    "417 Hz (mudanca)":            417.0,
    "528 Hz (transformacao/DNA)":  528.0,
    "639 Hz (relacoes)":           639.0,
    "741 Hz (limpeza)":            741.0,
    "852 Hz (intuicao)":           852.0,
    "963 Hz (conexao)":            963.0,
}

PORTADORA_PADRAO = 200.0


def _envelope(n, fade_s=2.0):
    """fade-in/out suave (float32)."""
    env = np.ones(n, np.float32)
    f = int(fade_s * SR)
    if f > 0 and 2 * f < n:
        env[:f] = np.linspace(0, 1, f, dtype=np.float32)
        env[-f:] = np.linspace(1, 0, f, dtype=np.float32)
    return env


def _seno(n, freq, fase0=0.0):
    """sin(2*pi*f*t) em blocos -> float32 (n,)."""
    out = np.empty(n, np.float32)
    for i in range(0, n, _BLOCO):
        j = min(n, i + _BLOCO)
        t = np.arange(i, j, dtype=np.float64) / SR
        out[i:j] = np.sin(2 * np.pi * freq * t + fase0)
    return out


def gerar_binaural(dur_s, batida, portadora=PORTADORA_PADRAO, vol=0.35):
    """Array stereo (n,2) float32. PRECISA de fones de ouvido."""
    n = int(dur_s * SR)
    env = _envelope(n) * np.float32(vol)
    st = np.empty((n, 2), np.float32)
    st[:, 0] = _seno(n, portadora) * env
    st[:, 1] = _seno(n, portadora + batida) * env
    return st


def gerar_isocronico(dur_s, batida, tom=PORTADORA_PADRAO, vol=0.35):
    """Pulsos on/off suaves de um tom. Funciona em auto-falante."""
    n = int(dur_s * SR)
    sinal = _seno(n, tom)
    porta = _seno(n, batida)
    porta = 0.5 * (1.0 + np.tanh(6.0 * porta))  # liga/desliga sem clique
    sinal *= porta.astype(np.float32)
    sinal *= _envelope(n) * np.float32(vol)
    return np.stack([sinal, sinal], axis=1)


def gerar_tom(dur_s, freq, vol=0.30):
    """Tom puro (solfeggio, 432 etc.) em stereo."""
    n = int(dur_s * SR)
    onda = _seno(n, freq) * _envelope(n) * np.float32(vol)
    return np.stack([onda, onda], axis=1)


def ruido_rosa(dur_s, vol=0.15, linhas=16, semente=None):
    """Ruido rosa (som de 'chuva'/mar suave) - Voss-McCartney vetorizado."""
    n = int(dur_s * SR)
    rng = np.random.default_rng(semente)
    acc = rng.standard_normal(n, dtype=np.float32)  # linha branca
    for k in range(1, linhas):
        passo = 1 << k
        m = n // passo + 2
        vals = rng.standard_normal(m, dtype=np.float32)
        off = int(rng.integers(0, passo))
        acc += np.repeat(vals, passo)[off:off + n]
    acc -= acc.mean()
    acc /= (np.max(np.abs(acc)) + 1e-9)
    acc *= _envelope(n) * np.float32(vol)
    return np.stack([acc, acc], axis=1)


def reamostrar(sinal, sr_de, sr_para=SR):
    """Reamostra (n,) ou (n,c) por interpolacao linear."""
    if sr_de == sr_para or sinal.shape[0] == 0:
        return sinal.astype(np.float32)
    n_novo = int(round(sinal.shape[0] * sr_para / float(sr_de)))
    x_velho = np.arange(sinal.shape[0], dtype=np.float64)
    x_novo = np.linspace(0, sinal.shape[0] - 1, n_novo)
    if sinal.ndim == 1:
        return np.interp(x_novo, x_velho, sinal).astype(np.float32)
    return np.stack([np.interp(x_novo, x_velho, sinal[:, c]) for c in range(sinal.shape[1])],
                    axis=1).astype(np.float32)


def reamostrar_fft(sinal, sr_de, sr_para=SR):
    """Reamostragem limitada em banda (FFT). Revisao 10/11: a voz do Windows vem
    em 16 kHz e a interpolacao linear criava 'imagens' acima de 8 kHz (chiado
    metalico, 0,2% da energia). Aqui o espectro e copiado e o resto fica zerado."""
    if sr_de == sr_para or sinal.shape[0] == 0:
        return sinal.astype(np.float32)
    n = sinal.shape[0]
    n_novo = int(round(n * sr_para / float(sr_de)))
    F = np.fft.rfft(sinal.astype(np.float64), axis=0)
    k = min(F.shape[0], n_novo // 2 + 1)
    G = np.zeros((n_novo // 2 + 1,) + F.shape[1:], np.complex128)
    G[:k] = F[:k]
    # rampa suave nos ultimos 5% da banda (evita zumbido de corte)
    m = max(1, k // 20)
    rampa = np.linspace(1, 0, m)
    G[k - m:k] *= rampa.reshape((-1,) + (1,) * (G.ndim - 1))
    y = np.fft.irfft(G, n_novo, axis=0) * (n_novo / float(n))
    return y.astype(np.float32)


def reverb_suave(st, quant=0.25, cauda_s=1.4, semente=7):
    """Reverb leve (sala macia) por convolucao FFT com cauda de ruido decaindo.
    Deixa a voz menos 'robotica' e mais envolvente. quant 0..1."""
    if quant <= 0 or st.shape[0] == 0:
        return st
    rng = np.random.default_rng(semente)
    n_ir = int(cauda_s * SR)
    t = np.arange(n_ir) / SR
    pre = int(0.02 * SR)  # 20 ms de pre-delay
    saida = st.astype(np.float32).copy()
    nfft = 1 << int(np.ceil(np.log2(st.shape[0] + n_ir + pre)))
    fq = np.fft.rfftfreq(n_ir, 1 / SR)
    for c in range(st.shape[1]):
        # Revisao 10/11: antes a cauda era ruido branco puro (eco com chiado).
        # Agora: graves/medios somem devagar, agudos somem 3x mais rapido
        # (como numa sala de verdade) + 4 reflexoes iniciais.
        ruido = rng.standard_normal(n_ir)
        R = np.fft.rfft(ruido)
        baixo = np.fft.irfft(R / np.sqrt(1 + (fq / 2500.0) ** 2), n_ir)
        alto = ruido - baixo
        ir_cauda = baixo * np.exp(-t * (6.9 / cauda_s)) + 0.35 * alto * np.exp(-t * (6.9 / (cauda_s * 0.33)))
        ir = np.zeros(n_ir + pre, np.float64)
        ir[pre:] = ir_cauda / (np.sqrt(np.sum(ir_cauda ** 2)) + 1e-9)
        for ms, g in ((11 + 3 * c, 0.5), (17, 0.35), (23 + 2 * c, 0.25), (31, 0.18)):
            ir[int(ms / 1000 * SR)] += g
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
        mol = np.fft.irfft(np.fft.rfft(st[:, c], nfft) * np.fft.rfft(ir, nfft), nfft)
        saida[:, c] += np.float32(quant) * mol[:st.shape[0]].astype(np.float32)
    pico = np.max(np.abs(saida)) + 1e-9
    ref = np.max(np.abs(st)) + 1e-9
    if pico > ref:
        saida *= np.float32(ref / pico)
    return saida


def misturar(*camadas):
    """Soma camadas stereo e normaliza p/ nao clipar."""
    if not camadas:
        return np.zeros((0, 2), np.float32)
    n = max(c.shape[0] for c in camadas)
    mix = np.zeros((n, 2), np.float32)
    for c in camadas:
        mix[:c.shape[0]] += c
    pico = float(np.max(np.abs(mix))) + 1e-9
    if pico > 1.0:
        mix *= np.float32(0.98 / pico)
    return mix


def _pcm16(bloco):
    return (np.clip(bloco, -1, 1) * 32767).astype(np.int16).tobytes()


def para_wav_bytes(sinal):
    """array float32 (n,2) [-1,1] -> bytes WAV 16-bit."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(_pcm16(sinal))
    return buf.getvalue()


def salvar_wav(sinal, caminho):
    """Grava em blocos direto no disco (sessao longa sem dobrar a RAM)."""
    with wave.open(caminho, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        for i in range(0, sinal.shape[0], _BLOCO):
            w.writeframes(_pcm16(sinal[i:i + _BLOCO]))
    return caminho


def _camada_tonal(mix, tipo, portadora, tempos, batidas, vol):
    """Binaural / isocronico / monaural com batida que muda no tempo (rampa).
    Fase integrada amostra a amostra -> sem saltos, mesmo com a batida variando."""
    n = mix.shape[0]
    fase_c = 0.0  # portadora
    fase_b = 0.0  # batida
    env_total = None
    for i in range(0, n, _BLOCO):
        j = min(n, i + _BLOCO)
        t = np.arange(i, j, dtype=np.float64) / SR
        bat = np.interp(t, tempos, batidas)
        dfc = 2 * np.pi * portadora / SR
        fc = fase_c + dfc * np.arange(1, j - i + 1)
        fb = fase_b + np.cumsum(2 * np.pi * bat / SR)
        fase_c = float(fc[-1]); fase_b = float(fb[-1])
        if tipo == "binaural":
            esq = np.sin(fc); dir_ = np.sin(fc + fb)
            mix[i:j, 0] += (esq * vol).astype(np.float32)
            mix[i:j, 1] += (dir_ * vol).astype(np.float32)
        elif tipo == "monaural":
            s = 0.5 * (np.sin(fc) + np.sin(fc + fb))
            mix[i:j] += (s * vol).astype(np.float32)[:, None]
        else:  # isocronico
            porta = 0.5 * (1.0 + np.tanh(6.0 * np.sin(fb)))
            s = np.sin(fc) * porta
            mix[i:j] += (s * vol).astype(np.float32)[:, None]


def _fade_geral(mix, fade_s=2.0):
    f = int(fade_s * SR)
    if f > 0 and 2 * f < mix.shape[0]:
        r = np.linspace(0, 1, f, dtype=np.float32)[:, None]
        mix[:f] *= r
        mix[-f:] *= r[::-1]


def curva_batida(config, dur_total_s):
    """(tempos, batidas) da batida usada pela trilha (para grafico e testes)."""
    import doses as D
    etapas = config.get("etapas")
    if not etapas and config.get("dose") in D.DOSES:
        etapas = D.DOSES[config["dose"]]["etapas"]
    if etapas:
        return D.etapas_escaladas(etapas, dur_total_s)
    b = FAIXAS.get(config.get("faixa", "Theta 6 Hz (hipnose)"), 6.0)
    return [0.0, dur_total_s], [b, b]


def construir_trilha(config, dur_total_s):
    """
    Trilha de fundo. Chaves aceitas (todas opcionais):
      tipo: binaural | isocronico | monaural | tom | off
      faixa (nome em FAIXAS)  - batida fixa
      dose (nome em doses.DOSES) ou etapas [[fracao, ini, fim], ...] - batida em rampa
      portadora, solfeggio, vol
      ruido_rosa + vol_ruido  (compatibilidade com sessoes antigas)
      paisagem: {"chuva": 0.4, "ondas": 0.3, ...}  (ver paisagens.CAMADAS)
    Retorna array stereo (n,2) float32, pico <= 0.98.
    """
    import paisagens as P
    n = int(dur_total_s * SR)
    mix = np.zeros((n, 2), np.float32)
    if n == 0:
        return mix
    tipo = config.get("tipo", "binaural")
    vol = float(config.get("vol", 0.35))
    if tipo in ("binaural", "isocronico", "monaural"):
        tempos, batidas = curva_batida(config, dur_total_s)
        _camada_tonal(mix, tipo, float(config.get("portadora", PORTADORA_PADRAO)),
                      tempos, batidas, vol)
    elif tipo == "tom":
        freq = SOLFEGGIO.get(config.get("solfeggio", "528 Hz (transformacao/DNA)"), 528.0)
        mix += (_seno(n, freq) * np.float32(vol))[:, None]
    # camadas extras (multicamadas, pedido do doug 10/11): cada uma com tipo,
    # portadora e batida proprias; "segue" acompanha a curva da dose x multiplicador
    for ex in (config.get("camadas_extras") or [])[:4]:
        try:
            t_ex = ex.get("tipo", "binaural")
            if t_ex not in ("binaural", "isocronico", "monaural"):
                continue
            v_ex = max(0.0, min(0.6, float(ex.get("vol", 0.2))))
            if v_ex <= 0:
                continue
            port = max(40.0, min(1200.0, float(ex.get("portadora", 300.0))))
            if ex.get("modo", "segue") == "fixa":
                b = max(0.3, min(45.0, float(ex.get("batida", 10.0))))
                tk, bk = [0.0, dur_total_s], [b, b]
            else:
                tk, bk = curva_batida(config, dur_total_s)
                mult = max(0.1, min(8.0, float(ex.get("multiplica", 2.0))))
                bk = [max(0.3, min(45.0, v * mult)) for v in bk]
            _camada_tonal(mix, t_ex, port, tk, bk, v_ex * float(config.get("_ganho_extras", 1.0)))
        except (TypeError, ValueError):
            continue
    if config.get("ruido_rosa"):
        P.adicionar(mix, "rosa", float(config.get("vol_ruido", 0.12)) / 0.45 * 0.5)
    ativas = [(c, float(v)) for c, v in (config.get("paisagem") or {}).items()
              if c in P.CAMADAS and float(v) > 0]
    if len(ativas) > 1 and dur_total_s <= 40 * 60:
        # cada camada num array proprio, 3 ao mesmo tempo (medido: ~2,5x mais rapido)
        from concurrent.futures import ThreadPoolExecutor
        def uma(cv):
            m = np.zeros_like(mix)
            P.adicionar(m, cv[0], cv[1])
            return m
        with ThreadPoolExecutor(max_workers=3) as ex:
            for m in ex.map(uma, ativas):
                mix += m
                del m
    else:
        for camada, v in ativas:
            P.adicionar(mix, camada, v)
    _fade_geral(mix)
    pico = float(np.max(np.abs(mix))) + 1e-9
    if pico > 0.98:
        mix *= np.float32(0.98 / pico)
    return mix


if __name__ == "__main__":
    import time, tempfile, os
    t0 = time.time()
    cfg = {"tipo": "binaural", "faixa": "Theta 6 Hz (hipnose)",
           "portadora": 200.0, "vol": 0.4, "ruido_rosa": True, "vol_ruido": 0.1}
    tr = construir_trilha(cfg, 60.0)
    print("trilha 60 s:", tr.shape, tr.dtype, "pico:", float(np.max(np.abs(tr))),
          f"em {time.time() - t0:.2f}s")
    cam = os.path.join(tempfile.gettempdir(), "teste_binaural.wav")
    salvar_wav(tr, cam)
    print("wav salvo", cam)
