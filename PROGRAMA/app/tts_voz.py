# -*- coding: utf-8 -*-
"""
tts_voz.py - Geracao de voz OFFLINE para a inducao / meditacao guiada.

MOTORES (todos locais, gratis, sem internet):
  1) OneCore do Windows (preferido): vozes "Microsoft Daniel" (masculina pt-BR) e
     "Microsoft Maria" (feminina pt-BR), que ja vem no Windows 10/11. Aceita SSML,
     entao da para falar DEVAGAR, mais GRAVE e com PAUSAS reais no meio da frase
     (o que faz a fala de inducao funcionar). Chamado via PowerShell 5.1
     (onecore_tts.ps1), em LOTE: um processo so para todas as frases.
  2) SAPI5 via pyttsx3 (reserva): so enxerga "Maria Desktop" e "Zira" neste PC.

MARCAS DE PAUSA dentro do texto da frase (a voz respeita, a tela nao mostra):
    "..."          -> pausa de 1,2 s
    [pausa 3]      -> pausa de 3 s (aceita 0.5, 2, 10...)
    quebra de linha-> pausa de 0,8 s

CORRECAO 10/11/2026: antes as 3 vozes saiam IGUAIS, porque a busca por "male"
achava "female" (e o SAPI5 nao tem voz masculina pt-BR). Agora a masculina usa o
Daniel do OneCore.

GANCHO DE UPGRADE: Piper TTS (voz neural offline) em `sintetizar_piper()`.
"""
import os, re, sys, json, tempfile, subprocess, wave, shutil, threading
from xml.sax.saxutils import escape as _esc

try:
    import pyttsx3
    TEM_PYTTSX3 = True
except Exception:
    TEM_PYTTSX3 = False

_AQUI = os.path.dirname(os.path.abspath(__file__))
_PS1 = os.path.join(_AQUI, "onecore_tts.ps1")
_PS_EXE = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                       "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
_SEM_JANELA = 0x08000000 if os.name == "nt" else 0

# perfis -> voz OneCore + ajustes de prosodia (SSML) + reserva SAPI5
PERFIS = {
    "masculina_hipnose": dict(onecore="Microsoft Daniel", genero="male",
                              vel=-8, tom="-12%", vol=0.0,
                              rotulo="Masculina grave (hipnose) - Daniel"),
    "feminina":          dict(onecore="Microsoft Maria", genero="female",
                              vel=0, tom="-4%", vol=0.0,
                              rotulo="Feminina calma - Maria"),
    "feminina_suave":    dict(onecore="Microsoft Maria", genero="female",
                              vel=-12, tom="-8%", vol=-0.2,
                              rotulo="Feminina suave (sussurro) - Maria"),
}
# ---- voz NEURAL (Piper, offline): usa um Python que ja tenha o pacote piper
# (a venv do Orfeu) e as vozes .onnx que ja estao no disco. Nada e baixado.
_CANDIDATOS_PY = [os.environ.get("AUTOHIPNOSE_PIPER_PY", ""),
                  r"E:\ORFEU_TRABALHO\ORFEU\venv\Scripts\python.exe"]
_CANDIDATOS_VOZES = [os.environ.get("AUTOHIPNOSE_PIPER_VOZES", ""),
                     os.path.join(os.path.dirname(_AQUI), "modelos", "vozes"),
                     r"E:\ORFEU_TRABALHO\ORFEU\vozes"]
def _tem_piper_aqui():
    try:
        import importlib.util
        return importlib.util.find_spec("piper") is not None
    except Exception:
        return False


# 1o a propria .venv (Windows/Linux/macOS), depois a venv do Orfeu
PIPER_PY = None if os.environ.get("HEM_QA_ISOLADO")=="1" else sys.executable if _tem_piper_aqui() else next((c for c in _CANDIDATOS_PY if c and os.path.exists(c)), None)
PIPER_VOZES = None if os.environ.get("HEM_QA_ISOLADO")=="1" else next((c for c in _CANDIDATOS_VOZES if c and os.path.isdir(c)), None)
_PIPER_WORKER = os.path.join(_AQUI, "piper_worker.py")
NEURAIS = {
    "neural_faber": dict(arquivo="pt_BR-faber-medium.onnx", genero="male", onecore="Microsoft Daniel",
                         vel=0, tom="0%", vol=0.0, ppm_base=215.0, expoente=0.64,
                         rotulo="Masculina NEURAL suave (Faber) - Piper"),
    "neural_edresson": dict(arquivo="pt_BR-edresson-low.onnx", genero="male", onecore="Microsoft Daniel",
                            vel=0, tom="0%", vol=0.0, ppm_base=131.0, expoente=0.80,
                            rotulo="Masculina NEURAL grave (Edresson) - Piper"),
}
TEM_PIPER = False
if PIPER_PY and PIPER_VOZES:
    for _k, _v in NEURAIS.items():
        _cam = os.path.join(PIPER_VOZES, _v["arquivo"])
        if os.path.exists(_cam):
            PERFIS[_k] = dict(_v, motor="piper", modelo=_cam)
            TEM_PIPER = True
# auditoria 10/11 (Whisper medium): o Piper pt-BR trocou palavras em 21 de 29
# frases dificeis em qualquer velocidade -> fica como EXPERIMENTAL
for _k in NEURAIS:
    if _k in PERFIS:
        PERFIS[_k]["rotulo"] = PERFIS[_k]["rotulo"].replace("NEURAL", "neural experimental (troca palavras)")

# ---- voz XTTS v2 (Coqui): pronuncia portugues muito melhor; pesada (GPU) e
# respeita a trava de processo pesado. Python com o pacote TTS = venv do Orfeu.
XTTS_PY = None if os.environ.get("HEM_QA_ISOLADO")=="1" else next((c for c in [os.environ.get("AUTOHIPNOSE_XTTS_PY", ""),
                            r"E:\ORFEU_TRABALHO\ORFEU\venv\Scripts\python.exe"] if c and os.path.exists(c)), None)
XTTS_PASTA = None if os.environ.get("HEM_QA_ISOLADO")=="1" else next((c for c in [os.environ.get("AUTOHIPNOSE_XTTS_MODELO", ""),
                               r"E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2"]
                   if c and os.path.exists(os.path.join(c, "model.pth")) and os.path.exists(os.path.join(c, "tos_agreed.txt"))), None)
_XTTS_WORKER = os.path.join(_AQUI, "xtts_worker.py")
XTTS_VOZES = {
    "xtts_ana": dict(speaker="Ana Florence", genero="female", rotulo="Feminina NEURAL suave (Ana) - XTTS"),
    "xtts_tammy": dict(speaker="Tammy Grit", genero="female", rotulo="Feminina NEURAL jovem (Tammy) - XTTS"),
    "xtts_damien": dict(speaker="Damien Black", genero="male", rotulo="Masculina NEURAL grave (Damien) - XTTS"),
    "xtts_craig": dict(speaker="Craig Gutsy", genero="male", rotulo="Masculina NEURAL firme (Craig) - XTTS"),
    # 15/11: audicao de 14 vozes (Whisper + medidas): as que sairam sem nenhuma palavra trocada
    # 15/11 notas do doug nos 100 audios (media das 5 versoes): Nova 0,93, Henriette 0,88, Asya 0,85
    "xtts_nova": dict(speaker="Nova Hogarth", genero="female", rotulo="Feminina NEURAL suave (Nova) - a mais aprovada - XTTS"),
    "xtts_henriette": dict(speaker="Henriette Usha", genero="female", rotulo="Feminina NEURAL serena (Henriette) - XTTS"),
    "xtts_asya": dict(speaker="Asya Anara", genero="female", rotulo="Feminina NEURAL calma (Asya) - XTTS"),
    "xtts_sofia": dict(speaker="Sofia Hellen", genero="female", rotulo="Feminina NEURAL suave e quente (Sofia) - XTTS"),
    "xtts_viktor": dict(speaker="Viktor Menelaos", genero="male", rotulo="Masculina NEURAL suave (Viktor) - XTTS"),
    # 16/11 notas do doug na rodada 2 (10 femininas + 10 masculinas x 5 ajustes): as masculinas mais aprovadas
    "xtts_aaron": dict(speaker="Aaron Dreschner", genero="male", rotulo="Masculina NEURAL (Aaron) - a masculina mais aprovada (1,0) - XTTS"),
    # 07/12: aprovada pelo doug na rodada 3 (expressiva e natural pausada) e "melhor" do beta tester Ti nas 3 versoes
    "xtts_zofija": dict(speaker="Zofija Kendrick", genero="female", rotulo="Feminina NEURAL (Zofija) - aprovada na rodada 3 e pelo beta tester - XTTS"),
    "xtts_baldur": dict(speaker="Baldur Sanjin", genero="male", rotulo="Masculina NEURAL (Baldur) - nota 0,95 - XTTS"),
    "xtts_luis": dict(speaker="Luis Moray", genero="male", rotulo="Masculina NEURAL (Luis) - nota 0,85 - XTTS"),
}
TEM_XTTS = bool(XTTS_PY and XTTS_PASTA)
if TEM_XTTS:
    for _k, _v in XTTS_VOZES.items():
        PERFIS[_k] = dict(_v, motor="xtts", onecore="Microsoft Maria" if _v["genero"] == "female" else "Microsoft Daniel",
                          vel=0, tom="0%", vol=0.0)
PERFIS_ROTULOS = {k: v["rotulo"] for k, v in PERFIS.items()}

_vozes_onecore = None


def vozes_onecore():
    """Lista (nome, idioma, genero) das vozes OneCore. Cacheado."""
    global _vozes_onecore
    if _vozes_onecore is not None:
        return _vozes_onecore
    _vozes_onecore = []
    if os.name != "nt" or not os.path.exists(_PS_EXE) or not os.path.exists(_PS1):
        return _vozes_onecore
    try:
        r = subprocess.run([_PS_EXE, "-NoProfile", "-ExecutionPolicy", "Bypass",
                            "-File", _PS1, "-Listar"], capture_output=True,
                           text=True, timeout=60, creationflags=_SEM_JANELA)
        for ln in r.stdout.splitlines():
            p = ln.strip().split("|")
            if len(p) == 3:
                _vozes_onecore.append(tuple(p))
    except Exception as e:
        print("[tts] OneCore indisponivel:", e)
    return _vozes_onecore


TEM_ONECORE = bool(vozes_onecore())
TEM_TTS = TEM_ONECORE or TEM_PYTTSX3 or TEM_XTTS or TEM_PIPER


def descricao_motor():
    extra = (" + XTTS neural" if TEM_XTTS else "") + (" + Piper (experimental)" if TEM_PIPER else "")
    if TEM_ONECORE:
        return "OneCore: " + ", ".join(v[0] for v in vozes_onecore()) + extra
    if TEM_XTTS or TEM_PIPER:
        return "Voz local:" + extra.removeprefix(" +") + (" + pyttsx3 (reserva)" if TEM_PYTTSX3 else "")
    if TEM_PYTTSX3:
        return "pyttsx3 (voz do sistema)"
    return "sem voz (nenhum motor)"


# ------------------------------------------------------------------ texto
_RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)


_RE_CMD = re.compile(r"\{([^{}]+)\}")   # {comando embutido}: mais lento, grave, com micro-pausa antes


def texto_limpo(texto):
    """Texto para MOSTRAR na tela (sem as marcas de pausa nem as chaves de comando)."""
    t = _RE_PAUSA.sub(" ", texto or "").replace("{", "").replace("}", "")
    t = re.sub(r"\s+", " ", t.replace("\n", " ")).strip()
    return t


# Pronuncia: grafias que fazem Daniel/Maria falarem certo (so na FALA; a tela
# mostra o texto original). Revisao 10/11: "Feche" saia como "fiche/feixe".
PRONUNCIA = {
    r"\bFeche\b": "Féche", r"\bfeche\b": "féche",
    r"\bFechem\b": "Féchem", r"\bfechem\b": "féchem",
}


def _pronuncia(t):
    # revisao 15/11: dicionario EDITAVEL na tela de voz (dados/pronuncia.json)
    try:
        import estudio_voz as _EV
        t, _ = _EV.aplicar_dicionario(t)
    except Exception:
        pass
    for a, b in PRONUNCIA.items():
        t = re.sub(a, b, t)
    return t


def _neural(t):
    """Vozes neurais nao entendem SSML: o comando embutido vira micro-pausa + trecho."""
    return _RE_CMD.sub(lambda m: "[pausa 0.4] " + m.group(1).strip(), t)


def _ssml(texto, perfil, velocidade, volume, tom_extra=0):
    """Monta o SSML com pausas, ritmo e tom do perfil."""
    texto = _pronuncia(texto)
    partes = []
    pos = 0
    for m in _RE_PAUSA.finditer(texto):
        partes.append(("t", texto[pos:m.start()]))
        partes.append(("p", float(m.group(1).replace(",", "."))))
        pos = m.end()
    partes.append(("t", texto[pos:]))
    corpo = []
    for tipo, val in partes:
        if tipo == "p":
            corpo.append(f'<break time="{int(val * 1000)}ms"/>')
            continue
        val = _esc(val)
        # comando embutido: micro-pausa e o trecho mais lento, mais grave e um pouco mais presente
        val = _RE_CMD.sub(lambda m: '<break time="350ms"/><prosody rate="-18%" pitch="-10%" volume="+15%">'
                          + m.group(1) + "</prosody>", val)
        val = re.sub(r"(\.\.\.|…)", '<break time="1200ms"/>', val)
        val = val.replace("\n", '<break time="800ms"/>')
        corpo.append(val)
    # 'velocidade' = palavras por minuto desejadas. Medido em 10/11/2026: Daniel e
    # Maria a 0% falam ~122 palavras/min. O perfil desloca um pouco mais.
    pct = int(round((float(velocidade) / 122.0 - 1.0) * 100 + perfil["vel"]))
    pct = max(-60, min(60, pct))
    vol = max(0.05, min(1.0, float(volume) + perfil["vol"]))
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            'xml:lang="pt-BR">'
            f'<voice name="{perfil["onecore"]}">'
            f'<prosody rate="{pct:+d}%" pitch="{_tom(perfil["tom"], tom_extra)}" volume="{int(vol * 100)}">'
            + "".join(corpo) + "</prosody></voice></speak>")


def _tom(base, extra):
    """'-12%' + extra (%) -> texto do SSML, limitado a +-40%."""
    try:
        v = float(str(base).rstrip("%")) + float(extra or 0)
    except Exception:
        v = 0.0
    return f"{max(-40, min(40, int(round(v)))):+d}%"


def duracao_wav(caminho):
    try:
        with wave.open(caminho, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0


def _wav_valido(caminho):
    """Confere cabeçalho PCM e quantidade real de amostras, sem carregar tudo."""
    try:
        with wave.open(str(caminho), "rb") as w:
            frames = w.getnframes()
            if frames <= 0 or w.getframerate() <= 0:
                return False
            restante = frames * w.getnchannels() * w.getsampwidth()
            while restante:
                bloco = w.readframes(min(65536, frames))
                if not bloco:
                    return False
                restante -= len(bloco)
            return restante == 0
    except (OSError, EOFError, wave.Error, ValueError):
        return False


def _publicar_wav(origem, destino):
    """Publica somente um WAV validado; arquivo anterior fica intacto se falhar."""
    if not _wav_valido(origem):
        return None
    destino = os.fspath(destino)
    pasta = os.path.dirname(os.path.abspath(destino))
    fd, tmp = tempfile.mkstemp(prefix=".hem-voz-", suffix=".wav", dir=pasta)
    os.close(fd)
    try:
        shutil.copyfile(origem, tmp)
        os.replace(tmp, destino)
        return destino
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _executar_lote_worker(trabalho, itens, comando, timeout, etiqueta):
    """Um manifesto e uma área de saída exclusivos por chamada, inclusive no XTTS."""
    if not itens:
        return []
    with tempfile.TemporaryDirectory(prefix="hem-tts-") as pasta:
        registros = trabalho if isinstance(trabalho, list) else trabalho["itens"]
        if len(registros) != len(itens):
            raise ValueError("lote de voz inconsistente")
        preparados = [dict(r, saida=os.path.join(pasta, f"voz_{i:04d}.wav"))
                      for i, r in enumerate(registros)]
        payload = preparados if isinstance(trabalho, list) else dict(trabalho, itens=preparados)
        manifesto = os.path.join(pasta, "lote.json")
        with open(manifesto, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        try:
            r = subprocess.run([*comando, manifesto], capture_output=True, text=True,
                               timeout=timeout, creationflags=_SEM_JANELA)
            for ln in (r.stdout or "").splitlines():
                if ln.startswith(("ERRO|", "TRAVA|")):
                    print(etiqueta, ln)
            if r.returncode:
                print(etiqueta, "worker encerrou com código", r.returncode)
        except subprocess.TimeoutExpired:
            print(etiqueta, "tempo limite; aproveitando apenas WAVs completos")
        res = []
        for r, (_, destino) in zip(preparados, itens):
            try:
                res.append(_publicar_wav(r["saida"], destino))
            except OSError as e:
                print(etiqueta, "falha ao publicar WAV:", e)
                res.append(None)
        return res


# ------------------------------------------------------------- OneCore lote
def _lote_onecore(itens, modelo, velocidade, volume, tom_extra=0):
    perfil = PERFIS.get(modelo, PERFIS["masculina_hipnose"])
    trabalho = [dict(ssml=_ssml(tx, perfil, velocidade, volume, tom_extra), saida=sd)
                for tx, sd in itens]
    return _executar_lote_worker(trabalho, itens, [_PS_EXE, "-NoProfile", "-ExecutionPolicy", "Bypass",
                                  "-File", _PS1, "-Lote"], 60 + 30 * len(itens), "[tts]")


# ------------------------------------------------------------- Piper (neural)
def _lote_piper(itens, modelo, velocidade):
    perfil = PERFIS[modelo]
    # velocidade em palavras/min -> length_scale do Piper (maior = mais lento)
    # medido 10/11: palavras/min ~ base * ls^-expoente  ->  ls = (base/ppm)^(1/expoente)
    ls = (float(perfil.get("ppm_base", 150.0)) / max(60.0, float(velocidade))) ** (1.0 / float(perfil.get("expoente", 0.7)))
    ls = max(0.6, min(3.0, ls))
    trabalho = {"modelo": perfil["modelo"],
                "itens": [dict(texto=_pronuncia(_neural(tx)), saida=sd, length_scale=ls) for tx, sd in itens]}
    return _executar_lote_worker(trabalho, itens, [PIPER_PY, _PIPER_WORKER],
                                  120 + 20 * len(itens), "[tts piper]")


# ------------------------------------------------------------- XTTS (neural, pesado)
def _lote_xtts(itens, modelo, velocidade, espera_trava=180):
    perfil = PERFIS[modelo]
    # palavras/min -> fator do XTTS (1.0 ~ 150 ppm; hipnose ~ 105-110 -> ~0.8)
    # 15/11 (notas do doug nos 100 audios): velocidade natural soa humana; lenta soa robotica.
    # O ritmo de hipnose vem das pausas entre os pedacos; a voz fica perto do natural.
    vel = max(0.88, min(1.1, 0.95 + (float(velocidade) - 100.0) / 300.0))
    lote = {"speaker": perfil["speaker"], "velocidade": vel, "pasta_modelo": XTTS_PASTA, "espera_trava": espera_trava,
            "temperatura": 0.65, "repeticao": 5.0, "top_p": 0.85,   # o "natural" que o doug mais aprovou
            "itens": [dict(texto=_pronuncia(_neural(tx)), saida=sd) for tx, sd in itens]}
    return _executar_lote_worker(lote, itens, [XTTS_PY, _XTTS_WORKER],
                                  espera_trava + 300 + 40 * len(itens), "[tts xtts]")


# ------------------------------------------------------------- SAPI5 reserva
def _escolher_voz(engine, genero):
    """Voz SAPI5 do genero pedido, preferindo pt-BR.
    (corrigido: 'female' contem 'male', entao testa feminino primeiro)"""
    alvo = None
    for v in engine.getProperty("voices"):
        info = ((v.name or "") + " " + (getattr(v, "id", "") or "")).lower()
        eh_pt = ("pt" in info) or ("brazil" in info)
        eh_fem = ("female" in info) or any(n in info for n in ("zira", "maria", "helena", "francisca"))
        eh_masc = (not eh_fem) and (("male" in info) or any(n in info for n in ("david", "daniel", "antonio")))
        if (genero == "female" and eh_fem) or (genero == "male" and eh_masc):
            if eh_pt:
                return v.id
            alvo = alvo or v.id
    return alvo


_SAPI_LOCK = threading.Lock()


def _sapi5_para_wav(texto, modelo, velocidade, volume, caminho_wav):
    # pyttsx3 pode reutilizar a mesma instância global do driver.
    with _SAPI_LOCK:
        return _sapi5_para_wav_impl(texto, modelo, velocidade, volume, caminho_wav)


def _sapi5_para_wav_impl(texto, modelo, velocidade, volume, caminho_wav):
    if not TEM_PYTTSX3:
        return None
    perfil = PERFIS.get(modelo, PERFIS["masculina_hipnose"])
    eng = None
    try:
        with tempfile.TemporaryDirectory(prefix="hem-sapi-") as pasta:
            tmp = os.path.join(pasta, "voz.wav")
            eng = pyttsx3.init()
            vid = _escolher_voz(eng, perfil["genero"])
            if vid:
                eng.setProperty("voice", vid)
            eng.setProperty("rate", max(60, int(velocidade) + perfil["vel"]))
            eng.setProperty("volume", max(0.0, min(1.0, float(volume) + perfil["vol"])))
            eng.save_to_file(texto_limpo(texto), tmp)
            eng.runAndWait()
            return _publicar_wav(tmp, caminho_wav)
    except Exception as e:
        print("[tts] falha SAPI5:", e)
    finally:
        if eng is not None:
            try:
                eng.stop()
            except Exception:
                pass
    return None


# ------------------------------------------------------------- API publica
def motor_preferido(modelo):
    """Motor esperado para o cache; não confunde modelo ausente com reserva."""
    if modelo in XTTS_VOZES:
        return "xtts"
    if modelo in NEURAIS:
        return "piper"
    perfil = PERFIS.get(modelo)
    if perfil is None:
        return None
    return perfil.get("motor") or ("onecore" if TEM_ONECORE else "sapi5")


def sintetizar_lote(textos, modelo="masculina_hipnose", velocidade=135, volume=0.9,
                    pasta=None, tom_extra=0, motores=None):
    """Retorna caminhos WAV; opcionalmente preenche a lista de motores por fala."""
    pasta = pasta or tempfile.mkdtemp(prefix="hem-vozes-")
    itens = [(t, os.path.join(pasta, f"_voz_{i:03d}.wav")) for i, t in enumerate(textos)]
    res = [None] * len(itens)
    usados = [None] * len(itens)
    if motores is not None:
        motores.clear()
    motor = PERFIS.get(modelo, {}).get("motor")
    if itens and motor in ("xtts", "piper"):
        try:
            worker = _lote_xtts if motor == "xtts" else _lote_piper
            for i, r in zip(range(len(itens)), worker(itens, modelo, velocidade)):
                if r:
                    res[i], usados[i] = r, motor
        except Exception as e:
            print("[tts] voz neural falhou, indo para OneCore:", e)
    if TEM_ONECORE and any(r is None for r in res):
        try:
            faltam = [i for i, r in enumerate(res) if r is None]
            reserva = modelo
            if motor in ("piper", "xtts"):
                reserva = "feminina" if PERFIS[modelo].get("genero") == "female" else "masculina_hipnose"
            sub = _lote_onecore([itens[i] for i in faltam], reserva, velocidade, volume, tom_extra)
            for i, r in zip(faltam, sub):
                if r:
                    res[i], usados[i] = r, "onecore"
        except Exception as e:
            print("[tts] OneCore falhou, indo para SAPI5:", e)
    for i, (tx, sd) in enumerate(itens):
        if res[i] is None:
            r = _sapi5_para_wav(tx, modelo, velocidade, volume, sd)
            if r:
                res[i], usados[i] = r, "sapi5"
    if motores is not None:
        motores.extend(usados)
    return res


def sintetizar_para_wav(texto, modelo="masculina_hipnose", velocidade=135,
                        volume=0.9, caminho_wav=None, tom_extra=0):
    """Uma fala -> WAV. Retorna o caminho ou None."""
    if caminho_wav is None:
        caminho_wav = os.path.join(tempfile.mkdtemp(prefix="hem-fala-"), "hipnose_fala.wav")
    motor = PERFIS.get(modelo, {}).get("motor")
    if motor in ("piper", "xtts"):
        try:
            f = _lote_piper if motor == "piper" else _lote_xtts
            r = f([(texto, caminho_wav)], modelo, velocidade)[0]
            if r:
                return r
        except Exception as e:
            print("[tts] voz neural falhou:", e)
        modelo = "feminina" if PERFIS[modelo].get("genero") == "female" else "masculina_hipnose"
    if TEM_ONECORE:
        try:
            r = _lote_onecore([(texto, caminho_wav)], modelo, velocidade, volume, tom_extra)[0]
            if r:
                return r
        except Exception as e:
            print("[tts] OneCore falhou:", e)
    return _sapi5_para_wav(texto, modelo, velocidade, volume, caminho_wav)


def listar_vozes_sistema():
    """Diagnostico: vozes OneCore + SAPI5."""
    saida = [f"OneCore: {n} ({l}, {g})" for n, l, g in vozes_onecore()]
    if TEM_PYTTSX3:
        try:
            eng = pyttsx3.init()
            saida += [f"SAPI5: {v.name}" for v in eng.getProperty("voices")]
        except Exception as e:
            saida.append(f"SAPI5 erro: {e}")
    return saida or ["(nenhuma voz)"]


def falar_agora(texto, modelo="masculina_hipnose", velocidade=135, volume=0.9):
    """Fala direto no alto-falante (bloqueante)."""
    with tempfile.TemporaryDirectory(prefix="hem-falar-") as pasta:
        wav = sintetizar_para_wav(texto, modelo, velocidade, volume,
                                  os.path.join(pasta, "fala.wav"))
        if not wav:
            return False
        try:
            import winsound
            winsound.PlaySound(wav, winsound.SND_FILENAME)
            return True
        except Exception:
            return False


# ----------------- GANCHOS DE UPGRADE ------------------------------------------
def sintetizar_piper(texto, modelo_onnx, caminho_wav):
    """Upgrade: Piper TTS (voz neural offline, gratis). Ex. de voz pt-BR:
    pt_BR-faber-medium.onnx. Ainda nao baixado neste PC."""
    raise NotImplementedError("Piper ainda nao instalado.")


def sintetizar_api(texto, caminho_wav, api_key=None):
    """Nao usado: o projeto so usa modelos locais gratuitos."""
    raise NotImplementedError("Sem API externa neste projeto.")


if __name__ == "__main__":
    print("Motor:", descricao_motor())
    for v in listar_vozes_sistema():
        print("  ", v)
