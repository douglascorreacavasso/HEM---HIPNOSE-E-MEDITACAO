# -*- coding: utf-8 -*-
"""
estudio_voz.py - ferramentas de verdade da tela "Voz de Indução" (revisao 15/11).

Pedido do doug: a tela de voz estava "superficial", so escolha de voz e 3 controles.
Aqui ficam as pecas do laboratorio de voz:
  - DICIONARIO DE PRONUNCIA editavel (escrito -> como falar), usado por todas as vozes;
  - ANALISE DO TEXTO da fala: palavras, duracao no ritmo escolhido, pausas, comandos
    embutidos, palavras que o dicionario corrige e avisos de linguagem hipnotica
    ("nao", "tente", "nunca": o inconsciente ignora a negacao);
  - MEDIDOR da fala gravada: tempo de voz, pausas reais, palavras por minuto MEDIDAS e
    o envelope (forma de onda) para desenhar na tela;
  - CONFERENCIA DE PRONUNCIA: o Whisper (modelo local) escuta a fala gravada e diz,
    palavra por palavra, o que entendeu (pega "fiche" no lugar de "feche");
  - CURVA DE RITMO da sessao: a voz desacelera e fica mais grave ao longo do transe;
  - situacao do BANCO DE FALAS VERIFICADAS para as frases da sessao atual.
"""
import os, re, json, wave, hashlib, tempfile, subprocess, unicodedata
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(AQUI)
ARQ_DICIONARIO = os.path.join(RAIZ, "dados", "pronuncia.json")
WHISPER_PY = None if os.environ.get("HEM_QA_ISOLADO")=="1" else next((c for c in [os.environ.get("AUTOHIPNOSE_WHISPER_PY", ""),
                               r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"]
                   if c and os.path.exists(c)), None)
_SEM_JANELA = 0x08000000 if os.name == "nt" else 0

# entradas iniciais (as que ja corrigiam o "Feche" -> "fiche") - o usuario pode mudar
DICIONARIO_INICIAL = [
    {"escrito": "feche", "falado": "féche", "nota": "a voz dizia \"fiche\""},
    {"escrito": "fechem", "falado": "féchem", "nota": ""},
    {"escrito": "chakra", "falado": "xácra", "nota": "palavra estrangeira"},
    {"escrito": "chakras", "falado": "xácras", "nota": ""},
]

# linguagem hipnotica: o que costuma atrapalhar (o inconsciente ignora a negacao e
# "tente" pressupoe dificuldade) e o que costuma ajudar
EVITAR = {
    "não": "o inconsciente tende a ignorar a negação (\"não pense em tensão\" faz pensar em tensão)",
    "nunca": "negação forte; prefira dizer o que você quer que aconteça",
    "tente": "\"tente\" pressupõe dificuldade; use \"permita\", \"deixe\"",
    "tenta": "\"tenta\" pressupõe esforço; use \"permita\", \"deixe\"",
    "tentar": "\"tentar\" pressupõe dificuldade",
    "difícil": "palavra que sugere esforço",
    "dor": "evite nomear o desconforto; descreva o conforto",
    "medo": "evite reforçar a palavra do problema",
    "ansiedade": "evite repetir a palavra do problema; descreva a calma",
    "acorde": "na indução, use \"desperte\" só no final",
}
AJUDAM = ["permita", "deixe", "perceba", "imagine", "talvez", "enquanto", "cada vez mais",
          "mais fundo", "agora", "você pode", "naturalmente", "e quanto mais"]


def _sem_acento(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------ dicionario
def ler_dicionario():
    try:
        with open(ARQ_DICIONARIO, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, list):
            return [x for x in d if isinstance(x, dict) and x.get("escrito")]
    except Exception:
        pass
    return [dict(x) for x in DICIONARIO_INICIAL]


def salvar_dicionario(lista):
    limpo, vistos = [], set()
    for x in lista or []:
        e = str(x.get("escrito", "")).strip()
        f = str(x.get("falado", "")).strip()
        if not e or not f or len(e) > 60 or len(f) > 80:
            continue
        k = e.lower()
        if k in vistos:
            continue
        vistos.add(k)
        limpo.append({"escrito": e, "falado": f, "nota": str(x.get("nota", ""))[:120]})
    os.makedirs(os.path.dirname(ARQ_DICIONARIO), exist_ok=True)
    tmp = ARQ_DICIONARIO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(limpo[:500], f, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ_DICIONARIO)
    return limpo[:500]


def aplicar_dicionario(texto, lista=None):
    """Troca as palavras do dicionario (inteiras, sem diferenciar maiuscula) pela forma
    falada, mantendo a maiuscula inicial. Devolve (texto, trocas)."""
    lista = ler_dicionario() if lista is None else lista
    trocas = []
    for x in sorted(lista, key=lambda y: -len(y["escrito"])):
        e, fal = x["escrito"], x["falado"]
        rx = re.compile(r"(?<![\wÀ-ÿ])" + re.escape(e) + r"(?![\wÀ-ÿ])", re.I)

        def troca(m, fal=fal):
            s = m.group(0)
            trocas.append((s, fal))
            return fal[:1].upper() + fal[1:] if s[:1].isupper() else fal
        texto = rx.sub(troca, texto)
    return texto, trocas


# ------------------------------------------------------------ analise do texto
_RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)
_RE_CMD = re.compile(r"\{([^{}]+)\}")


def analisar_texto(texto, ppm=110):
    texto = str(texto or "")[:4000]
    ppm = max(60.0, min(200.0, float(ppm or 110)))
    pausas = [float(m.group(1).replace(",", ".")) for m in _RE_PAUSA.finditer(texto)]
    reticencias = len(re.findall(r"\.\.\.|…", texto))
    quebras = texto.count("\n")
    comandos = [m.group(1).strip() for m in _RE_CMD.finditer(texto)]
    limpo = _RE_PAUSA.sub(" ", texto).replace("{", "").replace("}", "")
    palavras = re.findall(r"[\wÀ-ÿ']+", limpo)
    tempo_fala = len(palavras) / ppm * 60.0
    tempo_pausas = sum(pausas) + 1.2 * reticencias + 0.8 * quebras + 0.35 * len(comandos)
    _, trocas = aplicar_dicionario(limpo)
    avisos = []
    sa = [_sem_acento(p) for p in palavras]
    for k, v in EVITAR.items():
        n = sa.count(_sem_acento(k))
        if n:
            avisos.append({"palavra": k, "vezes": n, "por_que": v})
    ajudam = [a for a in AJUDAM if _sem_acento(a) in _sem_acento(limpo)]
    # blocos para desenhar a linha do tempo da frase (palavra / pausa / comando)
    blocos = []
    pos = 0
    marcas = [(m.start(), m.end(), "p", float(m.group(1).replace(",", "."))) for m in _RE_PAUSA.finditer(texto)]
    marcas += [(m.start(), m.end(), "p", 1.2) for m in re.finditer(r"\.\.\.|…", texto)]
    marcas += [(m.start(), m.end(), "c", m.group(1)) for m in _RE_CMD.finditer(texto)]
    marcas.sort()
    for a, b, tipo, val in marcas:
        if a < pos:
            continue
        trecho = texto[pos:a]
        n = len(re.findall(r"[\wÀ-ÿ']+", trecho))
        if n:
            blocos.append({"tipo": "fala", "texto": trecho.strip(), "s": round(n / ppm * 60, 2)})
        if tipo == "p":
            blocos.append({"tipo": "pausa", "s": round(val, 2)})
        else:
            n = len(re.findall(r"[\wÀ-ÿ']+", val))
            blocos.append({"tipo": "pausa", "s": 0.35})
            blocos.append({"tipo": "comando", "texto": val.strip(), "s": round(n / (ppm * 0.82) * 60, 2)})
        pos = b
    trecho = texto[pos:]
    n = len(re.findall(r"[\wÀ-ÿ']+", trecho))
    if n:
        blocos.append({"tipo": "fala", "texto": trecho.strip(), "s": round(n / ppm * 60, 2)})
    return dict(palavras=len(palavras), ppm=ppm, fala_s=round(tempo_fala, 1), pausas_s=round(tempo_pausas, 1),
                total_s=round(tempo_fala + tempo_pausas, 1), comandos=comandos,
                trocas=[{"escrito": a, "falado": b} for a, b in trocas], avisos=avisos, ajudam=ajudam, blocos=blocos)


# ------------------------------------------------------------ medidor
def _ler_wav_mono(cam):
    with wave.open(cam, "rb") as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        a = np.frombuffer(raw, np.int32).astype(np.float32) / 2147483648.0
    else:
        a = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, sr


def medir_fala(cam, texto=""):
    """Tempo de voz, pausas reais (>= 0,25 s), palavras por minuto medidas e envelope."""
    a, sr = _ler_wav_mono(cam)
    if a.size == 0:
        return dict(dur=0, voz_s=0, pausas=[], ppm_medido=0, envelope=[])
    jan = max(1, int(sr * 0.02))
    n = a.size // jan
    rms = np.sqrt(np.mean(a[:n * jan].reshape(n, jan) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    limiar = max(db.max() - 38.0, -60.0)
    fala = db > limiar
    pausas, i = [], 0
    while i < n:
        if not fala[i]:
            j = i
            while j < n and not fala[j]:
                j += 1
            dur = (j - i) * 0.02
            if dur >= 0.25 and i > 0 and j < n:
                pausas.append({"ini": round(i * 0.02, 2), "s": round(dur, 2)})
            i = j
        else:
            i += 1
    voz_s = float(fala.sum()) * 0.02
    palavras = len(re.findall(r"[\wÀ-ÿ']+", _RE_PAUSA.sub(" ", str(texto)).replace("{", "").replace("}", "")))
    pts = 240
    env = []
    for k in range(pts):
        seg = rms[k * n // pts:max(k * n // pts + 1, (k + 1) * n // pts)]
        env.append(round(float(seg.max()) if seg.size else 0.0, 4))
    pico = max(env) or 1.0
    env = [round(v / pico, 3) for v in env]
    return dict(dur=round(a.size / sr, 2), voz_s=round(voz_s, 2), pausas=pausas,
                ppm_medido=round(palavras / voz_s * 60, 1) if voz_s > 0.3 and palavras else 0,
                pico_db=round(float(20 * np.log10(np.abs(a).max() + 1e-9)), 1), envelope=env)


# ------------------------------------------------------------ conferencia (Whisper)
_ESCUTAR = r'''
import json, sys
from faster_whisper import WhisperModel
it = json.load(open(sys.argv[1], encoding="utf-8"))
m = WhisperModel(it.get("modelo", "medium"), device="cpu", compute_type="int8", cpu_threads=4)
s, _ = m.transcribe(it["wav"], language="pt", beam_size=5, temperature=0, word_timestamps=True)
pal = []
txt = []
for seg in s:
    txt.append(seg.text)
    for w in (seg.words or []):
        pal.append({"p": w.word.strip(), "ini": round(w.start, 2), "fim": round(w.end, 2), "conf": round(w.probability, 3)})
it["ouvido"] = " ".join(t.strip() for t in txt).strip()
it["palavras"] = pal
json.dump(it, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
'''
_NUM = {"um": "1", "uma": "1", "dois": "2", "duas": "2", "tres": "3", "quatro": "4", "cinco": "5",
        "seis": "6", "sete": "7", "oito": "8", "nove": "9", "dez": "10"}


def _tokens(t):
    t = _RE_PAUSA.sub(" ", str(t)).replace("{", " ").replace("}", " ")
    return [_NUM.get(w, w) for w in re.findall(r"[a-z0-9]+", _sem_acento(t))]


def tem_whisper():
    return bool(WHISPER_PY)


def conferir_pronuncia(cam_wav, texto, modelo="medium", progresso=None):
    """Escuta a gravacao com o Whisper e compara palavra por palavra com o texto."""
    if not WHISPER_PY:
        raise RuntimeError("O conferidor (Whisper) não está instalado neste computador.")
    tmp = tempfile.mkdtemp(prefix="hipno_conferir_")
    arq = os.path.join(tmp, "item.json")
    scr = os.path.join(tmp, "escutar.py")
    with open(scr, "w", encoding="utf-8") as f:
        f.write(_ESCUTAR)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"wav": cam_wav, "modelo": modelo}, f, ensure_ascii=False)
    if progresso:
        progresso(0.2, "Carregando o ouvido de máquina (Whisper " + modelo + ")...")
    r = subprocess.run([WHISPER_PY, scr, arq], capture_output=True, text=True, timeout=600, creationflags=_SEM_JANELA)
    try:
        with open(arq, encoding="utf-8") as f:
            it = json.load(f)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    if "ouvido" not in it:
        raise RuntimeError("O conferidor falhou: " + (r.stderr or "")[-300:])
    ouvido = _tokens(it["ouvido"])
    resto = list(ouvido)
    resultado = []
    for w in re.findall(r"[\wÀ-ÿ']+", _RE_PAUSA.sub(" ", str(texto)).replace("{", " ").replace("}", " ")):
        tk = _tokens(w)
        ok = all(t in resto for t in tk) if tk else True
        for t in tk:
            if t in resto:
                resto.remove(t)
        resultado.append({"palavra": w, "ok": ok or len(_sem_acento(w)) <= 2})
    erros = [x["palavra"] for x in resultado if not x["ok"]]
    return dict(ouvido=it["ouvido"], palavras=resultado, erros=erros, sobras=resto[:20],
                tempos=it.get("palavras", []), modelo=modelo)


# ------------------------------------------------------------ curva de ritmo
def curva_padrao():
    return {"ativa": False, "vel_ini": 105, "vel_fim": 90, "tom_fim": -6, "vol_fim": 0.85, "forma": "suave"}


def params_da_frase(voz, k, n):
    """(velocidade, tom_extra, volume) da frase k de n segundo a curva de ritmo."""
    vel = int(voz.get("velocidade", 110))
    vol = float(voz.get("volume", 0.9))
    c = voz.get("curva") or {}
    if not c.get("ativa") or n <= 1:
        return vel, 0, vol
    f = k / float(n - 1)
    if c.get("forma", "suave") == "suave":
        f = 0.5 - 0.5 * np.cos(np.pi * f)
    elif c.get("forma") == "vale":   # desce ate o meio e volta (despertar)
        f = np.sin(np.pi * f)
    v0, v1 = float(c.get("vel_ini", vel)), float(c.get("vel_fim", vel))
    vel_k = int(round((v0 + (v1 - v0) * f) / 5.0) * 5)          # de 5 em 5: reaproveita gravacoes
    tom_k = int(round(float(c.get("tom_fim", 0)) * f))
    vol_k = round(vol + (float(c.get("vol_fim", vol)) - vol) * f, 2)
    return max(70, min(160, vel_k)), max(-20, min(10, tom_k)), max(0.2, min(1.0, vol_k))


# ------------------------------------------------------------ banco de falas
def chave_fala(texto, modelo, velocidade, volume=0.9, tom=0):
    # IGUAL a exportar_video._sintetizar_frases e ferramentas/banco_falas.py
    return hashlib.sha1(json.dumps([texto, modelo, int(velocidade), round(float(volume), 3), tom]).encode()).hexdigest()[:16]


def situacao_banco(sessao):
    voz = sessao.get("voz") or {}
    modelo = str(voz.get("modelo", ""))
    pasta = os.path.join(RAIZ, "dados", "falas_verificadas", modelo)
    idx = {}
    try:
        with open(os.path.join(pasta, "indice.json"), encoding="utf-8") as f:
            idx = json.load(f)
    except Exception:
        pass
    frases = [fr for fr in (sessao.get("frases") or []) if str(fr.get("texto", "")).strip()]
    tom_base = int(float((sessao.get("mixer") or {}).get("voz_tom_extra", 0) or 0))
    ok = falhou = 0
    lista = []
    for k, fr in enumerate(frases):
        vel, tom_k, vol = params_da_frase(voz, k, len(frases))
        ch = chave_fala(fr["texto"], modelo, vel, vol, tom_base + tom_k)
        if os.path.exists(os.path.join(pasta, ch + ".wav")):
            ok += 1; estado = "verificada"
        elif ch in idx and not idx[ch].get("ok"):
            falhou += 1; estado = "errou: " + ", ".join(idx[ch].get("erradas", [])[:4])
        else:
            estado = "sem conferir"
        lista.append({"n": k + 1, "texto": fr["texto"][:80], "estado": estado})
    return dict(modelo=modelo, total=len(frases), verificadas=ok, com_erro=falhou, frases=lista,
                tem_whisper=tem_whisper())


_ESCUTAR_LOTE = r'''
import json, sys
from faster_whisper import WhisperModel
itens = json.load(open(sys.argv[1], encoding="utf-8"))
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
for it in itens:
    s, _ = m.transcribe(it["wav"], language="pt", beam_size=5, temperature=0)
    it["ouvido"] = " ".join(x.text for x in s).strip()
json.dump(itens, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
'''


def verificar_sessao(sessao, rodadas=3, progresso=None, cancelar=None):
    """Grava as frases da sessao, confere cada uma no Whisper e regrava as que
    sairem com palavra errada (a voz neural varia a cada gravacao). As aprovadas
    entram no BANCO DE FALAS VERIFICADAS e a exportacao usa elas primeiro."""
    import shutil, time
    import tts_voz as TTS
    if not WHISPER_PY:
        raise RuntimeError("O conferidor (Whisper) não está instalado neste computador.")
    prog = progresso or (lambda f, m: None)
    voz = sessao.get("voz") or {}
    modelo = str(voz.get("modelo", ""))
    if modelo not in TTS.PERFIS:
        raise RuntimeError("Essa voz não existe neste computador.")
    frases = [fr for fr in (sessao.get("frases") or []) if str(fr.get("texto", "")).strip()]
    tom_base = int(float((sessao.get("mixer") or {}).get("voz_tom_extra", 0) or 0))
    pasta = os.path.join(RAIZ, "dados", "falas_verificadas", modelo)
    os.makedirs(pasta, exist_ok=True)
    arq_idx = os.path.join(pasta, "indice.json")
    try:
        with open(arq_idx, encoding="utf-8") as f:
            indice = json.load(f)
    except Exception:
        indice = {}
    pend = []
    for k, fr in enumerate(frases):
        vel, tk, vol = params_da_frase(voz, k, len(frases))
        ch = chave_fala(fr["texto"], modelo, vel, vol, tom_base + tk)
        if not os.path.exists(os.path.join(pasta, ch + ".wav")):
            pend.append(dict(texto=fr["texto"], vel=vel, vol=vol, tom=tom_base + tk, chave=ch))
    total = len(frases)
    ja = total - len(pend)
    if not pend:
        return dict(total=total, verificadas=total, com_erro=0, rodadas=0, erros=[])
    tmp = tempfile.mkdtemp(prefix="hipno_verificar_")
    neural = TTS.PERFIS[modelo].get("motor") == "xtts"
    try:
        for rodada in range(1, max(1, int(rodadas)) + 1):
            if not pend or (cancelar and cancelar()):
                break
            prog(0.05 + 0.9 * (rodada - 1) / rodadas, f"Rodada {rodada}: gravando {len(pend)} frases"
                 + (" (voz neural: espera a trava de processo pesado se outro programa estiver usando)" if neural else "") + "...")
            grupos = {}
            for it in pend:
                grupos.setdefault((it["vel"], it["vol"], it["tom"]), []).append(it)
            for (vel, vol, tom), lst in grupos.items():
                sub = tempfile.mkdtemp(prefix="r%d_" % rodada, dir=tmp)
                if neural:
                    wavs = TTS._lote_xtts([(x["texto"], os.path.join(sub, "f%03d.wav" % i)) for i, x in enumerate(lst)],
                                          modelo, vel, espera_trava=1800)
                else:
                    wavs = TTS.sintetizar_lote([x["texto"] for x in lst], modelo, vel, vol, sub, tom_extra=tom)
                for x, w in zip(lst, wavs):
                    x["wav"] = w
            gravados = [x for x in pend if x.get("wav")]
            prog(0.05 + 0.9 * (rodada - 0.5) / rodadas, f"Rodada {rodada}: o Whisper está escutando {len(gravados)} frases...")
            arq = os.path.join(tmp, "lote_%d.json" % rodada)
            scr = os.path.join(tmp, "escutar_lote.py")
            with open(scr, "w", encoding="utf-8") as f:
                f.write(_ESCUTAR_LOTE)
            with open(arq, "w", encoding="utf-8") as f:
                json.dump([dict(wav=x["wav"], chave=x["chave"]) for x in gravados], f, ensure_ascii=False)
            subprocess.run([WHISPER_PY, scr, arq], capture_output=True, timeout=3600, creationflags=_SEM_JANELA)
            with open(arq, encoding="utf-8") as f:
                ouvidos = {x["chave"]: x.get("ouvido", "") for x in json.load(f)}
            novos = []
            for x in pend:
                ouv = ouvidos.get(x["chave"])
                if not x.get("wav") or ouv is None:
                    novos.append(x); continue
                tk = _tokens(ouv)
                err = [w for w in _tokens(x["texto"]) if w not in tk and len(w) > 2]
                if not err:
                    shutil.copy2(x["wav"], os.path.join(pasta, x["chave"] + ".wav"))
                    indice[x["chave"]] = dict(texto=x["texto"], vel=x["vel"], ok=True, ouvido=ouv, rodada=rodada,
                                              quando=time.strftime("%Y-%m-%d %H:%M"))
                else:
                    indice[x["chave"]] = dict(texto=x["texto"], vel=x["vel"], ok=False, ouvido=ouv, erradas=err, rodada=rodada)
                    x.pop("wav", None)
                    novos.append(x)
            pend = novos
            with open(arq_idx + ".tmp", "w", encoding="utf-8") as f:
                json.dump(indice, f, ensure_ascii=False, indent=1)
            os.replace(arq_idx + ".tmp", arq_idx)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dict(total=total, verificadas=total - len(pend), antes=ja, com_erro=len(pend), rodadas=rodada,
                erros=[{"texto": x["texto"][:80], "erradas": indice.get(x["chave"], {}).get("erradas", [])} for x in pend])
