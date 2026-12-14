# -*- coding: utf-8 -*-
"""
exportar_video.py - Renderiza a sessao inteira num MP4 longo com AUDIO.

Fluxo:
  1) calcula duracao total a partir das frases (sessao.duracao_estimada)
  2) sintetiza a voz de cada frase em WAV (tts_voz) e monta a faixa de voz
     posicionada no tempo certo (respeitando segundos/pausa de cada frase)
  3) gera a trilha de frequencia (audio_freq) com a duracao total
  4) mixa voz + frequencia
  5) renderiza os quadros da mandala (engine_mandala) + imagem de foco + texto
  6) junta quadros + audio num MP4 (imageio-ffmpeg)

Requer: pillow, numpy, imageio, imageio-ffmpeg. (pyttsx3 opcional p/ voz)
"""
import os, math, wave, tempfile, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import engine_mandala as E
import audio_freq as AF
import sessao as S
try:
    import tts_voz as TTS
except Exception:
    TTS = None

SR = AF.SR


# --------------------------------------------------------------------- FONTES
def _fonte(tam):
    for cam in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]:
        if os.path.exists(cam):
            try:
                return ImageFont.truetype(cam, tam)
            except Exception:
                pass
    return ImageFont.load_default()


# ----------------------------------------------------------- IMAGEM DE FOCO
def _carregar_foco(caminho, w, h, opacidade):
    """Le a imagem de foco, ajusta pra cobrir a tela e devolve RGBA de leve."""
    if not caminho or not os.path.exists(caminho):
        return None
    try:
        img = Image.open(caminho).convert("RGB")
    except Exception:
        return None
    # cover
    ir = img.width / img.height
    tr = w / h
    if ir > tr:
        nh = h; nw = int(h * ir)
    else:
        nw = w; nh = int(w / ir)
    img = img.resize((nw, nh)).crop(((nw - w) // 2, (nh - h) // 2,
                                     (nw - w) // 2 + w, (nh - h) // 2 + h))
    img = img.filter(ImageFilter.GaussianBlur(2))
    rgba = img.convert("RGBA")
    a = int(max(0.0, min(1.0, opacidade)) * 255)
    rgba.putalpha(a)
    return rgba


# --------------------------------------------------- TEXTO CENTRAL (frase)
def _desenhar_frase(base, texto, w, h, alpha=1.0):
    if not texto:
        return base
    fnt = _fonte(max(20, w // 22))
    d = ImageDraw.Draw(base)
    # quebra simples por largura
    palavras = texto.split()
    linhas, cur = [], ""
    for p in palavras:
        teste = (cur + " " + p).strip()
        if d.textlength(teste, font=fnt) > w * 0.8 and cur:
            linhas.append(cur); cur = p
        else:
            cur = teste
    if cur:
        linhas.append(cur)
    lh = fnt.size + 10
    y0 = h * 0.72 - len(linhas) * lh / 2
    col = int(255 * alpha)
    for i, ln in enumerate(linhas):
        tw = d.textlength(ln, font=fnt)
        x = (w - tw) / 2
        y = y0 + i * lh
        # sombra p/ legibilidade sobre a mandala
        d.text((x + 2, y + 2), ln, font=fnt, fill=(0, 0, 0, int(180 * alpha)))
        d.text((x, y), ln, font=fnt, fill=(col, col, col, col))
    return base


# ------------------------------------------------------ LINHA DO TEMPO
def _linha_do_tempo(sessao, dur_voz=None):
    """Lista de segmentos: dict(texto, fala, ini, dur, ...) e a duracao total.
    `dur_voz` (opcional): {indice_frase: segundos da fala sintetizada}. Se a fala
    for mais longa que os 'segundos' da frase, o segmento cresce (antes a voz
    atropelava a frase seguinte)."""
    voz = sessao.get("voz", {})
    pausa_extra = float(voz.get("pausa_entre_frases", 0)) if voz.get("ativa") else 0.0
    dur_voz = dur_voz or {}
    limpar = TTS.texto_limpo if TTS is not None else (lambda x: x)
    segs = []
    # 07/12 (doug: "a vibracao tem que comecar suave"): a voz so entra depois que o fundo ja subiu devagar
    t = float(voz.get("atraso_inicio", 5.0)) if voz.get("ativa", True) and sessao.get("frases") else 0.0
    for k, fr in enumerate(sessao.get("frases", [])):
        rep = int(fr.get("repeticoes", 1))
        for _ in range(rep):
            dur = float(fr.get("segundos", 15))
            if k in dur_voz:
                dur = max(dur, dur_voz[k] + 0.4)
            segs.append(dict(texto=limpar(fr.get("texto", "")), fala=fr.get("texto", ""),
                             idx=k, ini=t, dur=dur,
                             cor=fr.get("cor", ""), respiracao=fr.get("respiracao", "off"),
                             modelo_voz=voz.get("modelo", "masculina_hipnose")))
            t += dur + float(fr.get("pausa", 0)) + pausa_extra
    return segs, t


# ------------------------------------------------------ AUDIO: VOZ
def _wav_cache_valido(caminho):
    """Aceita somente PCM16 mono/estéreo completo, compatível com o mixer."""
    try:
        with wave.open(caminho, "rb") as w:
            nch, sw, fr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            if nch not in (1, 2) or sw != 2 or fr <= 0 or nf <= 0:
                return False
            restante = nf
            while restante:
                n = min(restante, 65536)
                if len(w.readframes(n)) != n * nch * sw:
                    return False
                restante -= n
            return True
    except (OSError, EOFError, ValueError, wave.Error):
        return False


def _publicar_cache(origem, destino):
    """Valida a cópia temporária antes de substituir atomicamente o cache."""
    pasta = os.path.dirname(os.path.abspath(destino))
    os.makedirs(pasta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".hem-cache-", suffix=".wav", dir=pasta)
    os.close(fd)
    try:
        shutil.copyfile(origem, tmp)
        if not _wav_cache_valido(tmp):
            return None
        os.replace(tmp, destino)
        return destino
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _wav_para_stereo(caminho):
    """Le um WAV 16-bit (mono ou stereo) -> float32 (n,2) em SR."""
    try:
        with wave.open(caminho, "rb") as w:
            nch, sw, fr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            if nch not in (1, 2) or sw != 2 or fr <= 0 or nf <= 0:
                return None
            raw = w.readframes(nf)
        if len(raw) != nf * nch * sw:
            return None
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        data = data.reshape(-1, 2) if nch == 2 else np.stack([data, data], axis=1)
        return AF.reamostrar_fft(data, fr, SR)  # revisao 10/11: sem chiado metalico
    except Exception:
        return None


def _p(log, frac, msg):
    """Envia mensagem + fracao de progresso (0..1) quando o ouvinte aceita."""
    try:
        log(msg, frac)
    except TypeError:
        log(msg)


def _sintetizar_frases(sessao, log=print):
    """Sintetiza a fala de cada frase (uma vez so, mesmo com repeticoes).
    Retorna {indice_frase: array (n,2)} ja com reverb suave."""
    voz = sessao.get("voz", {})
    if not voz.get("ativa") or TTS is None or not getattr(TTS, "TEM_TTS", False):
        return {}
    frases = sessao.get("frases", [])
    idxs = [k for k, fr in enumerate(frases) if TTS.texto_limpo(fr.get("texto", ""))]
    cantos = [k for k, fr in enumerate(frases) if int(fr.get("canto", 0) or 0) > 0 and fr.get("mantra")]
    if not idxs and not cantos:
        return {}
    # Cache v2 separado por motor esperado. O cache antigo não comprova origem.
    modelo = voz.get("modelo") or "masculina_hipnose"
    esperado = TTS.motor_preferido(modelo)
    cache = os.path.join(os.environ.get("AUTOHIPNOSE_CACHE") or os.path.join(tempfile.gettempdir(), "autohipnose_cache"),
                         "voz_v2", esperado or "desconhecido")
    import estudio_audio as EA
    M = EA.mixer_da_sessao(sessao)
    tom = int(M.get("voz_tom_extra", 0) or 0)
    # revisao 15/11: CURVA DE RITMO - cada frase pode ter a sua velocidade/tom/volume
    # (a voz desacelera e fica mais grave conforme o transe aprofunda)
    import estudio_voz as EVZ
    PAR = {k: EVZ.params_da_frase(voz, n, len(idxs)) for n, k in enumerate(idxs)}
    _txk = {}
    for k in idxs:
        _txk.setdefault(frases[k]["texto"], k)

    def chave(tx, k=None):
        k = _txk.get(tx) if k is None else k
        vel, tk, vol = PAR[k] if k in PAR else (int(voz.get("velocidade", 110)), 0, float(voz.get("volume", 0.9)))
        return EVZ.chave_fala(tx, voz.get("modelo"), vel, vol, tom + tk)
    wavs = [None] * len(idxs)
    faltam = []
    geradas = {}
    # banco de falas VERIFICADAS (ferramentas/banco_falas.py: gravadas e conferidas
    # pelo Whisper, regravadas ate sair sem erro). Tem prioridade sobre tudo.
    raiz = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    banco = os.path.join(raiz, "dados", "falas_verificadas", str(voz.get("modelo", "")))
    verificadas = 0
    for n, k in enumerate(idxs):
        b = os.path.join(banco, chave(frases[k]["texto"], k) + ".wav")
        c = os.path.join(cache, chave(frases[k]["texto"], k) + ".wav")
        if _wav_cache_valido(b):
            wavs[n] = b; verificadas += 1
        elif esperado and _wav_cache_valido(c):
            wavs[n] = c
        else:
            faltam.append(n)
    total = len(idxs)
    if verificadas:
        _p(log, 0.04, f"{verificadas} de {total} frases vêm do banco de falas verificadas.")
    if faltam:
        _p(log, 0.05, f"Gravando a voz: 0 de {len(faltam)} frases...")
        with tempfile.TemporaryDirectory(prefix="hipnose_voz_") as pasta:
            # voz neural XTTS carrega o modelo a cada lote: grava tudo de uma vez
            LOTE = len(faltam) if TTS.PERFIS.get(voz.get("modelo"), {}).get("motor") == "xtts" else 8
            # frases com o mesmo ritmo (curva de ritmo) vao juntas no mesmo lote
            grupos = {}
            for n in faltam:
                grupos.setdefault(PAR[idxs[n]], []).append(n)
            feitas = 0
            for (vel_g, tk_g, vol_g), membros in grupos.items():
                for i0 in range(0, len(membros), LOTE):
                    parte = membros[i0:i0 + LOTE]
                    sub = tempfile.mkdtemp(prefix="g_", dir=pasta)
                    motores = []
                    novos = TTS.sintetizar_lote([frases[idxs[n]]["texto"] for n in parte],
                                                modelo, vel_g, vol_g, sub, tom_extra=tom + tk_g,
                                                motores=motores)
                    for i, (n, cam) in enumerate(zip(parte, novos)):
                        if not cam:
                            continue
                        aud = _wav_para_stereo(cam)
                        if aud is None:
                            continue
                        geradas[idxs[n]] = aud
                        usado = motores[i] if i < len(motores) else None
                        if esperado and usado == esperado:
                            destino = os.path.join(cache, chave(frases[idxs[n]]["texto"], idxs[n]) + ".wav")
                            try:
                                _publicar_cache(cam, destino)
                            except OSError as e:
                                _p(log, None, f"Cache de voz indisponível: {e}")
                        else:
                            _p(log, None, f"Frase {idxs[n] + 1}: motor {usado or 'desconhecido'} em vez de {esperado or modelo}; sem cache.")
                    feitas += len(parte)
                    _p(log, 0.05 + 0.55 * feitas / len(faltam), f"Gravando a voz: {feitas} de {len(faltam)} frases...")
    else:
        _p(log, 0.55, f"Voz das {total} frases já estava pronta.")
    eco = float(voz.get("eco", 0.25))
    falas = {}
    for k, cam in zip(idxs, wavs):
        aud = geradas.pop(k, None)
        if aud is None and cam:
            aud = _wav_para_stereo(cam)
        if aud is None and not cam:
            _p(log, None, f"A voz da frase {k + 1} falhou; ela fica só na tela.")
            continue
        if aud is None:
            _p(log, None, f"WAV da frase {k + 1} ilegível; ela fica só na tela.")
            continue
        aud = EA.eq_voz(aud, float(M.get("voz_graves", 0)), float(M.get("voz_agudos", 0)))
        aud = AF.reverb_suave(aud, eco) if eco > 0 else aud
        falas[k] = _normalizar_fala(aud)
    _p(log, 0.6, f"Voz pronta: {len(falas)} de {len(idxs)} frases.")
    if cantos:
        import mantras as MT
        _p(log, 0.61, f"Cantando os mantras de {len(cantos)} frases...")
        for k in cantos:
            fr = frases[k]
            fem = TTS is not None and TTS.PERFIS.get(voz.get("modelo"), {}).get("genero") == "female"   # 07/12: canto no mesmo genero da voz
            canto = MT.sequencia([str(fr["mantra"])], repeticoes=min(9, int(fr["canto"])), dur=7.0, pausa=1.2, eco=0.5, feminino=fem)
            canto = canto * np.float32(0.95 * EA.RMS_CANTO if hasattr(EA, "RMS_CANTO") else 1.0)
            base = falas.get(k)
            if base is not None:
                sil = np.zeros((int(1.2 * SR), 2), np.float32)
                falas[k] = np.concatenate([base, sil, canto])
            else:
                falas[k] = canto
    return falas


# nivel da voz (RMS da parte falada) e ganho do fundo. Medido em 10/11/2026: sem
# isso a voz do Windows saia ~0 dB acima do binaural (enterrada no zumbido).
RMS_FALA = 0.20
GANHO_FUNDO = 0.25


def _suave(x, fin, fout):
    n = x.shape[0]
    for seg, fim in ((fin, False), (fout, True)):
        k = min(int(seg * SR), n // 2)
        if k > 1:
            r = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, k))).astype(np.float32)[:, None]
            if fim:
                x[-k:] *= r[::-1]
            else:
                x[:k] *= r
    return x


def _normalizar_fala(aud):
    """Leva a fala a RMS_FALA (so nos trechos com som), pico no maximo 0,95."""
    mono = np.abs(aud).max(axis=1)
    pico = float(mono.max()) if mono.size else 0.0
    if pico <= 1e-6:
        return aud
    ativo = aud[mono > 0.05 * pico]
    rms = float(np.sqrt(np.mean(ativo ** 2))) if ativo.size else pico
    ganho = min(RMS_FALA / (rms + 1e-9), 0.95 / pico)
    return aud * np.float32(ganho)


def _montar_audio(sessao, log=print, canais=None):
    """Mixagem completa (estudio_audio): voz com efeitos + batida + paisagens +
    musica propria + subliminar, com ducking, fades e nivel final.
    Retorna (mix (n,2), segs, dur_total). Se `canais` for um dict, ele recebe
    cada canal separado (para a analise)."""
    import estudio_audio as EA
    M = EA.mixer_da_sessao(sessao)
    falas = _sintetizar_frases(sessao, log)
    dur_voz = {k: a.shape[0] / SR for k, a in falas.items()}
    segs, dur_total = _linha_do_tempo(sessao, dur_voz)
    if dur_total < 3:
        dur_total = 8.0
    # revisao 15/11: video para o YouTube "so tela + frequencia" com duracao escolhida
    if float(sessao.get("duracao_fixa", 0) or 0) > 0:
        dur_total = max(dur_total, min(3 * 3600.0, float(sessao["duracao_fixa"])))
    dur_total += 3.0 + float(M.get("fade_out", 0)) * 0.3  # cauda para o fade final
    _p(log, 0.62, "Criando a batida e as paisagens sonoras...")
    fq = dict(sessao.get("frequencia", {}))
    fq["vol"] = float(fq.get("vol", 0.35)) * float(M["batida"])
    fq["paisagem"] = {k: float(v) * float(M["paisagem"]) for k, v in (fq.get("paisagem") or {}).items()}
    fq["vol_ruido"] = float(fq.get("vol_ruido", 0.1)) * float(M["paisagem"])
    fundo = AF.construir_trilha(fq, dur_total)
    fundo *= np.float32(GANHO_FUNDO if falas else 1.0)  # fundo por baixo da voz
    n = fundo.shape[0]
    musica = None
    if M.get("musica_arquivo") and float(M["musica"]) > 0:
        import telas_transe as TT
        _p(log, 0.8, "Carregando a sua música...")
        musica = EA.carregar_musica(TT.resolver_caminho(M["musica_arquivo"]), n, bool(M.get("musica_loop", True)))
        if musica is not None:
            musica *= np.float32(float(M["musica"]) * (GANHO_FUNDO * 1.6 if falas else 1.0))
    faixa = np.zeros((n, 2), np.float32)
    vol = float(sessao.get("voz", {}).get("volume", 0.9))
    for sg in segs:
        aud = falas.get(sg["idx"])
        if aud is None:
            continue
        ini = int(sg["ini"] * SR)
        fim = min(ini + aud.shape[0], n)
        if fim > ini:
            faixa[ini:fim] += aud[:fim - ini] * np.float32(vol)
    if falas:
        faixa = EA.espacializar_voz(faixa, float(M.get("voz_pan", 0)), float(M.get("voz_8d", 0)),
                                    float(M.get("voz_dupla", 0)))
        faixa *= np.float32(M["voz"])
    sub = None
    if M.get("subliminar_ativo") and str(M.get("subliminar_texto", "")).strip() and float(M["subliminar"]) > 0:
        _p(log, 0.84, "Gravando as afirmações subliminares...")
        sub = EA.subliminar(str(M["subliminar_texto"])[:600], n, sessao.get("voz", {}).get("modelo", "feminina"), log)
        if sub is not None:
            sub *= np.float32(M["subliminar"])
    batida = fundo.copy() if canais is not None else None
    if musica is not None:
        fundo += musica
    if falas and float(M.get("ducking", 0)) > 0:
        _p(log, 0.9, "Abaixando o fundo enquanto a voz fala...")
        env = EA.envelope_voz(faixa)
        ganho = (1.0 - float(M["ducking"]) * env)[:, None]
        fundo *= ganho
        if canais is not None:
            batida *= ganho
            if musica is not None:
                musica *= ganho
    # 07/12 (doug: "a vibracao tem que comecar suave e acabar suave"): o fundo (batida, paisagem, musica) sobe e desce
    # numa curva de cosseno, mais longa que o fade geral, sem degrau no comeco nem no fim
    _suave(fundo, max(10.0, float(M.get("fade_in", 0))), max(14.0, float(M.get("fade_out", 0))))
    mix = fundo + faixa
    if sub is not None:
        mix += sub
    EA.fades(mix, float(M.get("fade_in", 0)), float(M.get("fade_out", 0)))
    ref = float(np.abs(mix).max()) + 1e-12
    EA.nivel_e_limite(mix, float(M.get("nivel_final", -16)), bool(M.get("limitador", True)),
                      ref=faixa if falas else None)
    if canais is not None:
        g = float(np.abs(mix).max()) / ref  # mesmo ganho final em cada canal (aprox.)
        for nome, arr in (("voz", faixa if falas else None), ("batida_paisagem", batida),
                          ("musica", musica), ("subliminar", sub)):
            if arr is not None:
                canais[nome] = arr * np.float32(g)
    return mix, segs, dur_total


# ============================================================ AUDIO REUTILIZAVEL
def construir_audio_completo(sessao, caminho_wav=None, log=print):
    """Monta a trilha (freq + voz posicionada) e salva num WAV.
    Retorna (caminho_wav, dur_total, segmentos). Usado pelo player e pelo export."""
    mix, segs, dur_total = _montar_audio(sessao, log)
    if caminho_wav is None:
        caminho_wav = os.path.join(tempfile.gettempdir(), "_sessao_audio_ao_vivo.wav")
    AF.salvar_wav(mix, caminho_wav)
    return caminho_wav, dur_total, segs


def exportar_audio(sessao, caminho_saida, log=print):
    """Exporta SO o audio da inducao. .wav direto; .mp3 via ffmpeg local
    (imageio-ffmpeg). Retorna o caminho salvo."""
    os.makedirs(os.path.dirname(os.path.abspath(caminho_saida)), exist_ok=True)
    ext = os.path.splitext(caminho_saida)[1].lower()
    if ext == ".wav":
        cam, dur, _ = construir_audio_completo(sessao, caminho_saida, log)
        _p(log, 1.0, f"Áudio WAV pronto ({dur / 60:.1f} min).")
        return cam
    wav_tmp = os.path.join(tempfile.gettempdir(), "_audio_exportar.wav")
    _, dur, _ = construir_audio_completo(sessao, wav_tmp, log)
    import imageio_ffmpeg, subprocess
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    codec = ["-c:a", "libmp3lame", "-b:a", "192k"] if ext == ".mp3" else ["-c:a", "aac", "-b:a", "192k"]
    r = subprocess.run([ff, "-y", "-i", wav_tmp] + codec + [caminho_saida],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode != 0 or not os.path.exists(caminho_saida):
        import shutil
        alt = os.path.splitext(caminho_saida)[0] + ".wav"
        shutil.copy(wav_tmp, alt)
        _p(log, 1.0, "Não deu para gravar em MP3/M4A; salvei em WAV.")
        return alt
    _p(log, 1.0, f"Áudio pronto ({dur / 60:.1f} min).")
    return caminho_saida

# ============================================================ EXPORTAR VIDEO
QUALIDADES = {"rascunho": 28, "boa": 22, "alta": 18, "maxima": 15}  # CRF do x264


def exportar(sessao, caminho_mp4, w=1920, h=1080, fps=30, progresso=None,
             qualidade="alta", nucleos=None, cancelar=None, taxa_max=None):
    """
    Renderiza a sessao inteira num MP4 (H.264 + AAC) com a tela de transe
    (telas_transe.Compositor) desenhada em VARIOS nucleos e enviada direto ao
    ffmpeg (sem arquivo de video intermediario). `progresso(frac, msg)` e
    `cancelar()` -> True sao opcionais. Retorna o caminho salvo.
    """
    import subprocess, multiprocessing as mp, imageio_ffmpeg
    import render_worker as RW

    def log(msg, frac=None):
        if progresso:
            progresso(frac, msg)
        else:
            print(msg)

    w, h = int(w) // 2 * 2, int(h) // 2 * 2
    mix, segs, dur_total = _montar_audio(sessao, lambda m, f=None: log(m, None if f is None else f * 0.05))
    wav_audio = os.path.join(tempfile.gettempdir(), f"_mix_sessao_{os.getpid()}.wav")
    AF.salvar_wav(mix, wav_audio)
    del mix
    total = int(dur_total * fps)
    log(f"Som pronto ({dur_total / 60:.1f} min). Desenhando {total} quadros de vídeo...", 0.05)

    os.makedirs(os.path.dirname(os.path.abspath(caminho_mp4)) or ".", exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    crf = QUALIDADES.get(qualidade, 18)
    cmd = [ff, "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-i", wav_audio,
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p"]
    if taxa_max:   # teto de taxa (YouTube): telas de transe tem muito detalhe e o CRF sozinho estoura o tamanho
        cmd += ["-maxrate", f"{int(taxa_max)}k", "-bufsize", f"{int(taxa_max) * 2}k", "-g", str(int(fps) * 2)]
    cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", caminho_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE,
                            creationflags=0x08000000 if os.name == "nt" else 0)
    n_proc = nucleos or max(1, min(14, (os.cpu_count() or 2) - 2))  # medido: 14 -> ~16 quadros/s 1080p
    ctx = mp.get_context("spawn")
    cancelado = False
    try:
        with ctx.Pool(n_proc, initializer=RW.iniciar, initargs=(sessao, w, h, segs, fps, dur_total)) as pool:
            for k, dados in enumerate(pool.imap(RW.quadro, range(total), chunksize=2)):
                proc.stdin.write(dados)
                if k % max(1, total // 200) == 0:
                    log(f"Desenhando o vídeo: {100 * k // max(1, total)}% ({k} de {total} quadros, {n_proc} núcleos)",
                        0.05 + 0.93 * k / max(1, total))
                if cancelar and cancelar():
                    cancelado = True
                    pool.terminate()
                    break
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait()
        try:
            os.remove(wav_audio)
        except Exception:
            pass
    if cancelado:
        try:
            os.remove(caminho_mp4)
        except Exception:
            pass
        raise RuntimeError("Exportação cancelada.")
    if proc.returncode != 0 or not os.path.exists(caminho_mp4):
        erro = proc.stderr.read().decode("utf-8", "ignore")[-400:] if proc.stderr else ""
        raise RuntimeError("O gravador de vídeo (ffmpeg) falhou: " + erro)
    log("Vídeo pronto!", 1.0)
    return caminho_mp4


def _mux(video_mp4, audio_wav, saida_mp4, fps, log):
    """Junta video + audio. Tenta ffmpeg (imageio-ffmpeg); se falhar, salva
    o video sem audio + o wav ao lado."""
    try:
        import imageio_ffmpeg, subprocess
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        os.makedirs(os.path.dirname(saida_mp4) or ".", exist_ok=True)
        cmd = [ff, "-y", "-i", video_mp4, "-i", audio_wav,
               "-c:v", "copy", "-c:a", "aac", "-shortest", saida_mp4]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode == 0 and os.path.exists(saida_mp4):
            return saida_mp4
        log("[mux] ffmpeg retornou erro; salvando video+wav separados.")
    except Exception as e:
        log(f"[mux] sem ffmpeg ({e}); salvando video+wav separados.")
    # fallback
    import shutil
    shutil.copy(video_mp4, saida_mp4)
    shutil.copy(audio_wav, os.path.splitext(saida_mp4)[0] + "_audio.wav")
    return saida_mp4


if __name__ == "__main__":
    # teste real: sessao curta -> mp4
    s = S.sessao_nova("Teste Video")
    s["frases"] = [S.frase_nova("Eu estou em paz", 3), S.frase_nova("Eu sou luz", 3)]
    s["frequencia"] = {"tipo": "binaural", "faixa": "Theta 6 Hz (hipnose)",
                       "portadora": 200.0, "vol": 0.4, "ruido_rosa": True, "vol_ruido": 0.1}
    out = exportar(s, "/tmp/teste_sessao.mp4", w=480, h=270, fps=12)
    print("=> gerado:", out, os.path.getsize(out), "bytes")
