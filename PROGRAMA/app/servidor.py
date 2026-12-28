# -*- coding: utf-8 -*-
"""
servidor.py - Servidor LOCAL (127.0.0.1) da interface HIPNO·LAB.

A interface (app/web/) roda numa janela do Edge em modo aplicativo e conversa
com este servidor; todo o trabalho pesado (voz, audio, imagens, video) e feito
pelo motor Python. Nada sai do computador.

Iniciar: python app/main.py   (ou INICIAR.bat)
"""
import os, sys, io, json, time, uuid, shutil, threading, traceback, base64, re, glob
import tempfile, datetime, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import sessao as S
import audio_freq as AF
import doses as D
import paisagens as P
import roteiros_inducao as RI
import chakras as CH
import engine_mandala as E
import telas_transe as TT
import geradores_imagem as GI
import aprendizado as AP
import exportar_video as EV
import estudio_audio as EA
import clonar_audio as CL
import sensibilidade as SB
import estudio_voz as EVZ
import padroes_gerador as PG
import youtube as YT
import grafo_aprendizado as GA
import preferencias_grafo as PGRAF
import ouvido_fonemas as OF


def _grafo(fn, *a, **k):
    """O grafo de aprendizado nunca derruba uma funcao que ja funciona."""
    try:
        return fn(*a, **k)
    except Exception as e:
        print("[grafo] nao gravou:", repr(e)[:200], flush=True)
        return None
try:
    import tts_voz as TTS
except Exception:
    TTS = None

RAIZ = S.RAIZ
WEB = os.path.join(AQUI, "web")
PASTAS = {
    "sessoes": S.PASTA_SESSOES,
    "imagens": os.path.join(RAIZ, "midia", "imagens"),
    "padroes": os.path.join(RAIZ, "midia", "padroes"),
    "videos": os.path.join(RAIZ, "saida_videos"),
    "audios": os.path.join(RAIZ, "saida_audios"),
    "lixeira": os.path.join(RAIZ, "sessoes", "_lixeira"),
    "musicas": os.path.join(RAIZ, "midia", "musicas"),
    "importados": os.path.join(RAIZ, "midia", "importados"),
}
for _p in PASTAS.values():
    os.makedirs(_p, exist_ok=True)
# revisao 15/11: cache temporario POR PROCESSO (autohipnose_cache\<pid>). Antes era uma
# pasta so, apagada ao abrir/fechar: um segundo HIPNO·LAB (ou um teste) apagava as vozes
# do primeiro no meio da exportacao -> "WinError 3 caminho nao encontrado".
_CACHE_BASE = os.path.join(tempfile.gettempdir(), "autohipnose_cache")


def _processo_vivo(pid):
    if pid == os.getpid():
        return True
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    codigo = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codigo))
    ctypes.windll.kernel32.CloseHandle(h)
    return codigo.value == 259   # STILL_ACTIVE


def _limpar_caches_orfaos():
    """Apaga so os caches de HIPNO·LAB que ja fecharam (e sobras do formato antigo)."""
    try:
        for nome in os.listdir(_CACHE_BASE):
            cam = os.path.join(_CACHE_BASE, nome)
            if nome.isdigit() and os.path.isdir(cam):
                if not _processo_vivo(int(nome)):
                    shutil.rmtree(cam, ignore_errors=True)
            elif time.time() - os.path.getmtime(cam) > 6 * 3600:
                (shutil.rmtree if os.path.isdir(cam) else os.remove)(cam)
    except OSError:
        pass


_limpar_caches_orfaos()
CACHE = os.path.join(_CACHE_BASE, str(os.getpid()))
os.makedirs(CACHE, exist_ok=True)
os.environ["AUTOHIPNOSE_CACHE"] = CACHE   # exportar_video / estudio_audio / processos de render

_ultimo_ping = time.time()
JOBS = {}
_trava_jobs = threading.Lock()
_previas = {}          # id -> (sessao, criado)
_comps = {}            # (id, w, h) -> Compositor
_mini = {}             # cache de miniaturas
_trava_comp = threading.Lock()
_vel_render = {"qps_1080": 9.0}   # medido 10/11: 1080p com 2 camadas ~9 quadros/s


# ------------------------------------------------------------------ utilidades
def _rel(caminho):
    """Caminho absoluto -> relativo a RAIZ (com /) para a interface."""
    return os.path.relpath(caminho, RAIZ).replace("\\", "/")


def _url_arquivo(caminho):
    if caminho.startswith(CACHE):
        return "/cache/" + quote(os.path.relpath(caminho, CACHE).replace("\\", "/"))
    return "/arquivo?c=" + quote(_rel(caminho))


def _seguro(caminho_rel, bases=None):
    """Resolve caminho relativo dentro de RAIZ (sem fugir com ..)."""
    cam = os.path.normpath(os.path.join(RAIZ, caminho_rel.replace("/", os.sep)))
    bases = bases or [RAIZ]
    for b in bases:
        b = os.path.normpath(b)
        if cam == b or cam.startswith(b + os.sep):
            return cam
    raise ValueError("caminho fora da pasta do programa")


def _livre_gb(caminho):
    try:
        return round(shutil.disk_usage(caminho).free / 1e9, 1)
    except Exception:
        return None


def _listar(pasta, exts):
    itens = []
    for cam in glob.glob(os.path.join(pasta, "*")):
        if os.path.splitext(cam)[1].lower() in exts and os.path.isfile(cam):
            st = os.stat(cam)
            itens.append(dict(nome=os.path.basename(cam), arquivo=_rel(cam), url=_url_arquivo(cam),
                              tamanho=st.st_size, data=datetime.datetime.fromtimestamp(st.st_mtime)
                              .isoformat(timespec="seconds")))
    itens.sort(key=lambda x: x["data"], reverse=True)
    return itens


_fila_video = threading.Semaphore(1)   # revisao 10/11: 2 videos juntos = 28 processos


def _novo_job(tipo, funcao):
    jid = uuid.uuid4().hex[:10]
    job = dict(id=jid, tipo=tipo, progresso=0.0, msg="na fila", pronto=False, erro=None,
               resultado=None, cancelar=False, inicio=time.time())
    with _trava_jobs:
        JOBS[jid] = job

    def rodar():
        def prog(frac, msg):
            if frac is not None:
                job["progresso"] = max(0.0, min(1.0, float(frac)))
            if msg:
                job["msg"] = str(msg)
        try:
            if tipo == "video":
                if not _fila_video.acquire(blocking=False):
                    job["msg"] = "Na fila: esperando o outro vídeo terminar..."
                    while not _fila_video.acquire(timeout=1):
                        if job["cancelar"]:
                            raise RuntimeError("Exportação cancelada.")
                try:
                    job["resultado"] = funcao(prog, lambda: job["cancelar"])
                finally:
                    _fila_video.release()
            else:
                job["resultado"] = funcao(prog, lambda: job["cancelar"])
            job["progresso"] = 1.0
            job["msg"] = "pronto"
        except Exception as e:
            job["erro"] = str(e)
            traceback.print_exc()
        finally:
            job["pronto"] = True
            job["fim"] = time.time()
    threading.Thread(target=rodar, daemon=True).start()
    return jid


_sessao_lock = threading.RLock()


def _arquivo_sessao(arquivo):
    """Aceita somente documentos de sessão na raiz da biblioteca, sem links simbólicos."""
    cam = _seguro(str(arquivo), [PASTAS["sessoes"]])
    raiz = os.path.realpath(PASTAS["sessoes"])
    if (os.path.normcase(os.path.realpath(os.path.dirname(cam))) != os.path.normcase(raiz)
            or not cam.endswith(".hipnose.json") or os.path.islink(cam)):
        raise ValueError("arquivo de sessão inválido")
    return cam


def _nome_disponivel_sessao(pasta, nome):
    alvo = os.path.join(pasta, nome + ".hipnose.json")
    k = 2
    while os.path.lexists(alvo):
        alvo = os.path.join(pasta, f"{nome}_{k}.hipnose.json")
        k += 1
    return alvo


def salvar_sessao(s, arquivo_atual=None):
    """Serializa alterações da biblioteca neste servidor; grava antes de remover o nome antigo."""
    with _sessao_lock:
        s["salva_em"] = datetime.datetime.now().isoformat(timespec="seconds")
        base = S._slug(str(s.get("nome", "sessao")))
        atual = _arquivo_sessao(arquivo_atual) if arquivo_atual else None
        if atual and not os.path.isfile(atual):
            raise ValueError("sessão original não encontrada; recarregue a biblioteca")
        destino = os.path.join(PASTAS["sessoes"], base + ".hipnose.json")
        mesmo_nome = False
        if atual:
            try:
                with open(atual, encoding="utf-8") as f:
                    mesmo_nome = json.load(f).get("nome") == s.get("nome")
            except (ValueError, AttributeError):
                pass
        if atual and (mesmo_nome or os.path.normcase(destino) == os.path.normcase(atual)):
            alvo = atual
        else:
            alvo = _nome_disponivel_sessao(PASTAS["sessoes"], base)
        S.gravar_json_atomico(alvo, s)
        if atual and os.path.normcase(atual) != os.path.normcase(alvo):
            os.remove(atual)
        return alvo


def _pasta_lixeira():
    pasta = PASTAS["lixeira"]
    raiz = os.path.realpath(PASTAS["sessoes"])
    if (os.path.islink(pasta) or
            os.path.normcase(os.path.realpath(pasta)) != os.path.normcase(os.path.join(raiz, "_lixeira"))):
        raise ValueError("lixeira inválida")
    return pasta


def listar_lixeira():
    """Lista somente arquivos regulares; não segue links nem lê fora da lixeira."""
    with _sessao_lock:
        pasta = _pasta_lixeira()
        if not os.path.isdir(pasta):
            return []
        itens = []
        for nome in sorted(os.listdir(pasta)):
            cam = os.path.join(pasta, nome)
            if not nome.endswith(".hipnose.json") or os.path.islink(cam) or not os.path.isfile(cam):
                continue
            item = {"arquivo": _rel(cam), "nome": nome, "valido": False}
            try:
                with open(cam, encoding="utf-8") as f:
                    dados = json.load(f)
                if not isinstance(dados, dict):
                    raise ValueError("sessão inválida")
                item.update(nome=str(dados.get("nome") or nome), valido=True)
            except (OSError, ValueError, UnicodeError):
                pass
            itens.append(item)
        return itens


def restaurar_sessao(arquivo):
    """Recupera o documento original, sem alterar o conteúdo nem sobrescrever outra sessão."""
    with _sessao_lock:
        pasta = _pasta_lixeira()
        cam = _seguro(str(arquivo), [pasta])
        if (os.path.normcase(os.path.dirname(cam)) != os.path.normcase(pasta)
                or not cam.endswith(".hipnose.json") or os.path.islink(cam)
                or not os.path.isfile(cam)):
            raise ValueError("arquivo da lixeira inválido ou não encontrado")
        with open(cam, encoding="utf-8") as f:
            dados = json.load(f)
        if not isinstance(dados, dict):
            raise ValueError("sessão inválida; arquivo preservado na lixeira")
        nome = os.path.basename(cam)[:-len(".hipnose.json")]
        alvo = _nome_disponivel_sessao(PASTAS["sessoes"], nome)
        # Mesmo volume: renomeação atômica. A trava protege os pedidos deste processo.
        os.rename(cam, alvo)
        return {"ok": True, "arquivo": _rel(alvo)}


def apagar_sessao(arquivo):
    """Move para lixeira sem sobrescrever sessões anteriormente excluídas."""
    with _sessao_lock:
        cam = _arquivo_sessao(arquivo)
        if not os.path.isfile(cam):
            return {"ok": True}
        lixeira = _pasta_lixeira()
        os.makedirs(lixeira, exist_ok=True)
        nome = os.path.basename(cam)[:-len(".hipnose.json")]
        alvo = _nome_disponivel_sessao(lixeira, nome)
        shutil.move(cam, alvo)
        return {"ok": True, "lixeira": _rel(alvo)}


def _sessao_completa(s):
    """Completa uma sessao vinda da interface com os campos padrao."""
    base = S.sessao_nova(s.get("nome", "Sessao") if isinstance(s, dict) else "Sessao")
    if not isinstance(s, dict):
        return base
    for k, v in base.items():
        if k not in s:
            s[k] = v
        elif isinstance(v, dict) and isinstance(s[k], dict):
            for k2, v2 in v.items():
                s[k].setdefault(k2, v2)
    frases = []
    for fr in (s.get("frases") or [])[:S.LIMITE_FRASES]:
        if not isinstance(fr, dict):
            continue
        f = S.frase_nova()
        f.update({k: fr[k] for k in fr if k in f})
        try:
            f["segundos"] = max(1.0, min(300.0, float(f["segundos"])))
            f["pausa"] = max(0.0, min(120.0, float(f["pausa"])))
            f["repeticoes"] = max(1, min(20, int(f["repeticoes"])))
        except Exception:
            f["segundos"], f["pausa"], f["repeticoes"] = 8.0, 2.0, 1
        f["texto"] = str(f.get("texto", ""))[:1200]
        frases.append(f)
    s["frases"] = frases
    return s


# ------------------------------------------------------------------ catalogo
def _amigavel(e):
    """Mensagem de erro em portugues claro (sem 'TypeError: ...')."""
    t = str(e).strip().strip("'\"")
    if isinstance(e, KeyError):
        return f"faltou a informação '{t}'" if t else "faltou uma informação no pedido"
    if isinstance(e, TypeError) or not t or re.search(r"[a-z_]+\(\)|object|NoneType|argument", t):
        return "dados inválidos no pedido"
    return t


def catalogo():
    return dict(
        estilos=E.ESTILOS_NOMES, paletas=list(E.PALETAS), fundos=E.FUNDOS_NOMES,
        respiracoes=["off"] + list(E.RESPIRACOES), faixas=list(AF.FAIXAS),
        solfeggio=list(AF.SOLFEGGIO), doses=D.catalogo(), paisagens=P.catalogo(),
        camadas=[dict(id=k, nome=v) for k, v in TT.CAMADAS.items()],
        texto_estilos=TT.TEXTO_ESTILOS,
        vozes=[dict(id=k, nome=v) for k, v in (TTS.PERFIS_ROTULOS.items() if TTS else [])],
        temas=[dict(id=k, icone=v["icone"], nome=v["nome"]) for k, v in RI.TEMAS.items()],
        aprofundamentos=[dict(id=k, nome=v) for k, v in RI.APROFUNDAMENTOS.items()],
        geradores=[dict(id=k, nome=v) for k, v in GI.GERADORES.items()],
        resolucoes_imagem=list(GI.RESOLUCOES), chakras=CH.CHAKRA_NOMES,
        limite_frases=S.LIMITE_FRASES, qualidades=list(EV.QUALIDADES), mixer_padrao=EA.MIXER_PADRAO,
    )


def status():
    return dict(voz=TTS.descricao_motor() if TTS else "sem voz", tem_voz=bool(TTS and TTS.TEM_TTS),
                nucleos=os.cpu_count(), livre_programa_gb=_livre_gb(RAIZ),
                pasta=RAIZ, qps_1080=_vel_render["qps_1080"],
                jobs_ativos=sum(1 for j in JOBS.values() if not j["pronto"]))


# ------------------------------------------------------------------ sessao magica
VISUAL_TEMA = {
    "relaxamento": ("ondas", "Oceano Profundo"), "sono": ("estrelas", "Indigo Eletrico"),
    "confianca": ("tunel", "Dourado Solar"), "foco": ("espiral", "Gelo"),
    "calma": ("plasma", "Menta"), "autoestima": ("mandala", "Rosa Choque"),
    "prosperidade": ("mandala", "Dourado Real"), "criatividade": ("caleidoscopio", "Neon Tokyo"),
    "habitos": ("tunel", "Floresta"), "livre": ("mandala", "Ciano-Ouro (foto original)"),
    "chakras_limpeza": ("mandala", "Arco-Iris"), "solucoes": ("tunel", "Cobre-Turquesa"),
    "intuicao": ("caleidoscopio", "Indigo Eletrico"), "capacidades": ("espiral", "Aurora Boreal"),
}
DOSE_TEMA = {
    "relaxamento": "Relaxamento Profundo", "sono": "Sono Delta", "confianca": "Auto-hipnose Clássica",
    "foco": "Foco Laser", "calma": "Calma Rápida", "autoestima": "Transe Theta",
    "prosperidade": "Auto-hipnose Clássica", "criatividade": "Fluxo Criativo",
    "habitos": "Transe Theta", "livre": "Auto-hipnose Clássica",
    "chakras_limpeza": "Meditação Profunda", "solucoes": "Transe Theta", "intuicao": "Sonho Lúcido",
    "capacidades": "Auto-hipnose Clássica",
}
PAISAGEM_TEMA = {
    "relaxamento": {"ondas": 0.35, "drone": 0.15}, "sono": {"chuva": 0.35, "marrom": 0.2},
    "confianca": {"drone": 0.25, "coracao": 0.2}, "foco": {"rosa": 0.15},
    "calma": {"vento": 0.25, "tigelas": 0.3}, "autoestima": {"tigelas": 0.3, "drone": 0.2},
    "prosperidade": {"drone": 0.25, "tigelas": 0.25}, "criatividade": {"chuva": 0.2, "drone": 0.2},
    "habitos": {"fogueira": 0.3}, "livre": {"ondas": 0.25, "drone": 0.15},
    "chakras_limpeza": {"tigelas": 0.4, "drone": 0.3}, "solucoes": {"drone": 0.25, "marrom": 0.15},
    "intuicao": {"tigelas": 0.25, "drone": 0.3}, "capacidades": {"drone": 0.2, "coracao": 0.15},
}


def _estimar_fala(texto, ppm):
    limpo = TTS.texto_limpo(texto) if TTS else texto
    pal = len(limpo.split())
    pausas = texto.count("...") * 1.2 + sum(float(x.replace(",", ".")) for x in
                                            re.findall(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)", texto, re.I))
    return pal / max(60.0, ppm) * 60.0 + pausas


def sessao_magica(p):
    tema = p.get("tema", "livre") if p.get("tema") in RI.TEMAS else "livre"
    objetivo = str(p.get("objetivo", ""))[:300]
    final = "dormir" if p.get("final") == "dormir" else "despertar"
    aprof = p.get("aprofundamento", "escada")
    minutos = max(3.0, min(90.0, float(p.get("minutos", 15))))
    s = S.sessao_nova(str(p.get("nome") or f"{RI.TEMAS[tema]['nome']} {datetime.date.today():%d/%m}"))
    s["tema"], s["objetivo"] = tema, objetivo
    camada, paleta = VISUAL_TEMA.get(tema, VISUAL_TEMA["livre"])
    s["visual"].update(camada=camada, paleta=paleta)
    s["mandala"]["paleta"] = paleta
    s["frequencia"].update(dose=DOSE_TEMA.get(tema), paisagem=dict(PAISAGEM_TEMA.get(tema, {})))
    if p.get("voz") in (TTS.PERFIS if TTS else {}):
        s["voz"]["modelo"] = p["voz"]
    motivo = {}
    if p.get("usar_aprendizado"):
        sg = AP.sugestao({"dose": D.DOSES_NOMES, "camada": list(TT.CAMADAS),
                          "voz": list(TTS.PERFIS) if TTS else ["masculina_hipnose"]})
        if sg["total"] > 0:
            escolhas = sg["sugestao"]
            if "dose" in escolhas:
                s["frequencia"]["dose"] = escolhas["dose"]
            if "camada" in escolhas:
                s["visual"]["camada"] = escolhas["camada"]
            if "voz" in escolhas:
                s["voz"]["modelo"] = escolhas["voz"]
            motivo = sg["motivo"]
        elif sg.get("aviso"):
            motivo["aprendizado"] = sg["aviso"]
    if p.get("usar_perfil"):
        pf = SB.ler_perfil()
        if pf:
            motivo["perfil de sensibilidade"] = "; ".join(SB.aplicar_perfil(s, pf))
    frases = []
    for fr in RI.roteiro_inducao(objetivo, final, tema, aprof):
        b = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"])
        b["pausa"] = fr["pausa"]
        frases.append(b)
    s["frases"] = frases
    # ajusta as pausas para chegar perto da duracao pedida
    ppm = float(s["voz"]["velocidade"]) - 7
    pausa_extra = float(s["voz"]["pausa_entre_frases"])
    fala = [max(f["segundos"], _estimar_fala(f["texto"], ppm) + 0.4) for f in frases]
    atual = sum(fala) + sum(f["pausa"] + pausa_extra for f in frases)
    alvo = minutos * 60.0
    if atual < alvo:
        sobra = alvo - atual
        # mais silencio onde aprofunda: lugar seguro, sugestoes e ancora
        pesos = [3.0 if ("lugar" in f["texto"] or "Sinta" in f["texto"] or "verdade" in f["texto"])
                 else 1.0 for f in frases]
        tot = sum(pesos)
        for f, pz in zip(frases, pesos):
            f["pausa"] = round(min(120.0, f["pausa"] + sobra * pz / tot), 1)
    return dict(sessao=s, estimada_s=round(max(atual, alvo)), motivo=motivo)


# ------------------------------------------------------------------ previa visual
def _comp(pid, w, h):
    with _trava_comp:
        k = (pid, w, h)
        if k not in _comps:
            if pid not in _previas:
                raise KeyError("previa expirada")
            if len(_comps) > 12:
                _comps.pop(next(iter(_comps)))
            pv = _previas[pid]
            _comps[k] = TT.Compositor(pv[0], w, h, None, pv[2] if len(pv) > 2 else None)
        return _comps[k]


def jpeg(img, q=82):
    b = io.BytesIO()
    img.save(b, "JPEG", quality=q)
    return b.getvalue()


def miniatura(camada, paleta, w=240, h=135):
    k = (camada, paleta, w, h)
    if k not in _mini:
        s = S.sessao_nova("m")
        s["visual"].update(camada=camada, paleta=paleta, respiracao_guia=False, texto_estilo="off")
        s["mandala"]["paleta"] = paleta or s["mandala"]["paleta"]
        _mini[k] = jpeg(TT.Compositor(s, w, h).quadro(4.0, com_texto=False), 78)
    return _mini[k]


# ------------------------------------------------------------------ audio
def voz_teste(p):
    if not TTS or not TTS.TEM_TTS:
        raise RuntimeError("Nenhum motor de voz disponível.")
    voz = p.get("voz") or {}
    texto = str(p.get("texto", "Deixe os seus olhos se fecharem... e respire fundo."))[:600]
    cam = os.path.join(CACHE, f"voz_{uuid.uuid4().hex[:8]}.wav")
    M = dict(EA.MIXER_PADRAO, **(p.get("mixer") or {}))
    r = TTS.sintetizar_para_wav(texto, voz.get("modelo", "masculina_hipnose"),
                                int(voz.get("velocidade", 110)), float(voz.get("volume", 0.9)), cam,
                                tom_extra=int(float(M.get("voz_tom_extra", 0) or 0)))
    if not r:
        raise RuntimeError("A voz falhou.")
    # revisao 15/11: guarda a fala CRUA (antes de eco/efeitos) para medir o ritmo e
    # para o conferidor de pronuncia escutar exatamente o que foi tocado
    cru = os.path.join(CACHE, "cru_" + os.path.basename(r))
    shutil.copy2(r, cru)
    try:
        medida = EVZ.medir_fala(cru, texto)
    except Exception:
        medida = None
    aud = EV._wav_para_stereo(r)
    eco = float(voz.get("eco", 0.25))
    if aud is not None:
        aud = EA.eq_voz(aud, float(M.get("voz_graves", 0)), float(M.get("voz_agudos", 0)))
        if eco > 0:
            aud = AF.reverb_suave(aud, eco)
        aud = EV._normalizar_fala(aud)
        if p.get("mixer"):
            aud = EA.espacializar_voz(aud, float(M.get("voz_pan", 0)), float(M.get("voz_8d", 0)) * 3,
                                      float(M.get("voz_dupla", 0)))  # 8D mais rapido no teste curto
            aud = aud / (float(abs(aud).max()) + 1e-9) * 0.9
        AF.salvar_wav(aud, r)
    return dict(url=_url_arquivo(r), dur=round(TTS.duracao_wav(r), 2), cru=os.path.basename(cru), medida=medida)


def voz_conferir_job(p):
    """Conferidor de pronuncia: o Whisper escuta a ultima fala testada."""
    nome = os.path.basename(str(p.get("cru", "")))
    if not re.fullmatch(r"cru_voz_[0-9a-f]{8}\.wav", nome):
        raise ValueError("Ouça a fala primeiro (botão Ouvir).")
    cam = os.path.join(CACHE, nome)
    if not os.path.exists(cam):
        raise ValueError("A fala testada expirou; ouça de novo.")
    texto = str(p.get("texto", ""))[:600]

    def f(prog, cancelar):
        r = EVZ.conferir_pronuncia(cam, texto, "medium", prog)
        # revisao 15/11: OUVIDO DE FONEMAS (espeak pt-BR x professor wav2vec2): pega vogal
        # trocada ("fiche") e sobras como o "ponto", que o Whisper corrige sem avisar
        if OF.disponivel():
            prog(0.6, "Ouvido de fonemas: comparando som a som...")
            try:
                fo = OF.ouvir([dict(wav=cam, texto=texto)])[0]
                if fo.get("resultado"):
                    r["fonemas"] = fo["resultado"]
                    ruins = set(fo["resultado"]["erradas"])
                    for pw in r["palavras"]:
                        f = next((x for x in fo["resultado"]["palavras"] if x["palavra"] == pw["palavra"]), None)
                        if f:
                            pw["fonemas_esperados"], pw["fonemas_ouvidos"] = f["esperado"], f["ouvido"]
                            # so acusa quando o som mudou de verdade: vogal trocada (fiche/feche) ou mais da metade
                            # dos sons diferentes; diferencas pequenas de sotaque ficam so na dica
                            if pw["palavra"] in ruins and len(f["esperado"]) > 3 and (f.get("vogal_trocada") or f["per"] > 0.6):
                                pw["ok"] = False
                                pw["motivo"] = "vogal trocada" if f.get("vogal_trocada") else "som diferente"
                    r["erros"] = [x["palavra"] for x in r["palavras"] if not x["ok"]]
            except Exception as e:
                r["fonemas_erro"] = str(e)[:200]
        _grafo(GA.aprender_pronuncia, str(p.get("voz") or "?"), r.get("palavras"))
        prog(0.95, "Comparando palavra por palavra...")
        return r
    return _novo_job("conferir", f)


def voz_verificar_job(p):
    s = _sessao_completa(p.get("sessao") or {})

    def f(prog, cancelar):
        return EVZ.verificar_sessao(s, int(p.get("rodadas", 3)), prog, cancelar)
    return _novo_job("verificar", f)


def youtube_job(p):
    """Video de transe pronto para o YouTube: MP4 + capa 1280x720 + descricao."""
    s = _sessao_completa(p.get("sessao") or {})
    so_tela = bool(p.get("so_tela"))
    titulo = str(p.get("titulo") or s.get("nome") or "Sessão de transe")[:90]
    if so_tela:
        s["frases"] = []
        s["voz"]["ativa"] = False
        s["duracao_fixa"] = max(1.0, min(180.0, float(p.get("duracao_min", 10)))) * 60.0
        s["nome"] = titulo
    res = {"1080p": (1920, 1080), "4k": (3840, 2160), "720p": (1280, 720)}.get(p.get("resolucao", "1080p"), (1920, 1080))
    fps = 24 if int(p.get("fps", 30)) == 24 else 30
    qual = p.get("qualidade", "alta") if p.get("qualidade") in EV.QUALIDADES else "alta"
    cam = _nome_saida(PASTAS["videos"], titulo + " - YouTube", ".mp4")

    def f(prog, cancelar):
        # taxas recomendadas pelo YouTube para SDR 30 qps (720p 5, 1080p 8, 4K 35-45 Mbps), com folga
        teto = {1280: 6500, 1920: 10000, 3840: 40000}.get(res[0], 10000)
        r = EV.exportar(s, cam, res[0], res[1], fps, progresso=lambda fr, m=None: prog(None if fr is None else fr * 0.96, m),
                        qualidade=qual, cancelar=cancelar, taxa_max=teto)
        prog(0.97, "Criando a capa (1280x720) e a descrição...")
        try:
            import imageio_ffmpeg
            dur = imageio_ffmpeg.count_frames_and_secs(r)[1]
        except Exception:
            dur = float(s.get("duracao_fixa", 0) or 0) or 600
        nome_d, tipo, faixa = YT.info_dose(s)
        sub = (f"{tipo} · {faixa}" if faixa else tipo) + (" · use fones" if tipo == "binaural" else "")
        base = os.path.splitext(r)[0]
        capa = YT.capa(s, titulo, base + "_capa.jpg", sub)
        desc = YT.descricao(s, titulo, dur, so_tela, base + "_descricao.txt")
        with open(desc, encoding="utf-8") as fo:
            texto = fo.read()
        _grafo(GA.aprender_uso, s, "video_youtube", r)
        return dict(arquivo=_rel(r), url=_url_arquivo(r), tamanho=os.path.getsize(r), capa=_url_arquivo(capa),
                    capa_arquivo=_rel(capa), descricao=texto, descricao_arquivo=_rel(desc), segundos=round(dur, 1))
    return _novo_job("video", f)   # "video": entra na fila de video (um por vez)


def audio_previa(p):
    seg = max(3.0, min(40.0, float(p.get("segundos", 15))))
    fq = dict(p.get("frequencia") or {})
    if p.get("batida") is not None:
        b = float(p["batida"])
        fq["etapas"] = [[1.0, b, b]]
    mix = AF.construir_trilha(fq, seg)
    # revisao 10/11: a previa saia bem mais alta que o fundo no resultado final
    EA.nivel_e_limite(mix, -24.0, True)
    cam = os.path.join(CACHE, f"previa_{uuid.uuid4().hex[:8]}.wav")
    AF.salvar_wav(mix, cam)
    return dict(url=_url_arquivo(cam))


# ------------------------------------------------------------------ exportar
def _nome_saida(pasta, nome, ext):
    base = S._slug(nome or "sessao")
    cam = os.path.join(pasta, base + ext)
    k = 2
    while os.path.exists(cam):
        cam = os.path.join(pasta, f"{base}_{k}{ext}"); k += 1
    return cam


def exportar_job(p):
    s = _sessao_completa(p.get("sessao") or {})
    tipo = p.get("tipo", "audio")
    if tipo == "audio":
        fmt = p.get("formato", "mp3") if p.get("formato") in ("mp3", "wav", "m4a") else "mp3"
        cam = _nome_saida(PASTAS["audios"], s["nome"], "." + fmt)

        def f(prog, cancelar):
            prog(0.05, "Sintetizando a voz e as frequências...")
            r = EV.exportar_audio(s, cam, log=lambda m, f=None: prog(f, m))
            _grafo(GA.aprender_uso, s, "exportou_audio", r)
            return dict(arquivo=_rel(r), url=_url_arquivo(r), tamanho=os.path.getsize(r))
        return _novo_job("audio", f)
    res = {"720p": (1280, 720), "1080p": (1920, 1080), "4k": (3840, 2160),
           "vertical": (1080, 1920), "previa": (854, 480)}.get(p.get("resolucao", "1080p"), (1920, 1080))
    fps = 24 if int(p.get("fps", 30)) == 24 else 30
    qual = p.get("qualidade", "alta") if p.get("qualidade") in EV.QUALIDADES else "alta"
    destino = PASTAS["videos"] if not p.get("cache") else CACHE
    cam = _nome_saida(destino, s["nome"], ".mp4")

    def f(prog, cancelar):
        t0 = time.time()
        r = EV.exportar(s, cam, res[0], res[1], fps, progresso=prog, qualidade=qual, cancelar=cancelar)
        _grafo(GA.aprender_uso, s, "exportou_video", r)
        try:   # guarda a velocidade real (em quadros 1080p por segundo) para as estimativas
            quadros = EV._linha_do_tempo(s)[1] * fps
            _vel_render["qps_1080"] = round(quadros / max(1.0, time.time() - t0) * (res[0] * res[1]) / (1920 * 1080), 1)
        except Exception:
            pass
        return dict(arquivo=_rel(r) if destino != CACHE else None, url=_url_arquivo(r),
                    tamanho=os.path.getsize(r), segundos=round(time.time() - t0, 1))
    return _novo_job("video", f)


def player_preparar(p):
    s = _sessao_completa(p.get("sessao") or {})

    def f(prog, cancelar):
        prog(0.1, "Preparando a voz e o som...")
        cam = os.path.join(CACHE, f"player_{uuid.uuid4().hex[:8]}.wav")
        wav, dur, segs = EV.construir_audio_completo(s, cam, log=lambda m, f=None: prog(f, m))
        pid = uuid.uuid4().hex[:10]
        _previas[pid] = (s, time.time(), dur)
        return dict(audio=_url_arquivo(wav), dur=dur, previa=pid,
                    segs=[dict(texto=g["texto"], ini=g["ini"], dur=g["dur"]) for g in segs])
    return _novo_job("player", f)


def analisar_job(p):
    s = _sessao_completa(p.get("sessao") or {})

    def f(prog, cancelar):
        prog(0.05, "Montando a mixagem completa...")
        canais = {}
        mix, segs, dur = EV._montar_audio(s, log=lambda m, f=None: prog(f, m), canais=canais)
        prog(0.8, "Analisando forma de onda e espectro...")
        info = EA.analisar(canais, mix)
        png = info.pop("espectrograma_png")
        url_png = None
        if png:
            cam_png = os.path.join(CACHE, f"espectro_{uuid.uuid4().hex[:8]}.png")
            with open(cam_png, "wb") as fo:
                fo.write(png)
            url_png = _url_arquivo(cam_png)
        cam = os.path.join(CACHE, f"mix_{uuid.uuid4().hex[:8]}.wav")
        AF.salvar_wav(mix, cam)
        info.update(url=_url_arquivo(cam), espectrograma=url_png)
        return info
    return _novo_job("analise", f)


EXT_AUDIO = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".opus", ".wma"}


def clonar_job(p):
    cam = _seguro(str(p.get("arquivo", "")), [PASTAS["importados"], PASTAS["musicas"], PASTAS["audios"]])

    def f(prog, cancelar):
        prog(0.1, "Lendo o arquivo...")
        x = CL.decodificar(cam)
        prog(0.3, f"Analisando {x.shape[0] / EA.SR / 60:.1f} min janela por janela...")
        info = CL.analisar(x)
        prog(0.85, "Desenhando o espectrograma...")
        png = EA.espectrograma(x)
        info["espectrograma"] = None
        if png:
            cp = os.path.join(CACHE, f"clone_{uuid.uuid4().hex[:8]}.png")
            with open(cp, "wb") as fo:
                fo.write(png)
            info["espectrograma"] = _url_arquivo(cp)
        info["arquivo"] = _rel(cam)
        return info
    return _novo_job("clonar", f)


def melhorar_job(p):
    cam = _seguro(str(p.get("arquivo", "")), [PASTAS["importados"], PASTAS["musicas"], PASTAS["audios"]])
    fmt = p.get("formato", "mp3") if p.get("formato") in ("mp3", "wav", "m4a") else "mp3"
    op = p.get("op") or {}
    saida = _nome_saida(PASTAS["audios"], os.path.splitext(os.path.basename(cam))[0][:40] + "_melhorado", "." + fmt)

    def f(prog, cancelar):
        prog(0.1, "Lendo o arquivo...")
        x = CL.decodificar(cam)
        prog(0.3, "Limpando, equalizando e ajustando o nível...")
        y = CL.melhorar(x, op)
        prog(0.85, "Gravando...")
        wav = saida if fmt == "wav" else os.path.join(CACHE, f"melhor_{uuid.uuid4().hex[:8]}.wav")
        AF.salvar_wav(y, wav)
        if fmt != "wav":
            import imageio_ffmpeg, subprocess
            codec = ["-c:a", "libmp3lame", "-b:a", "192k"] if fmt == "mp3" else ["-c:a", "aac", "-b:a", "192k"]
            r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", wav] + codec + [saida],
                               capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
            os.remove(wav)
            if r.returncode != 0:
                raise RuntimeError("ffmpeg falhou ao gravar")
        return dict(arquivo=_rel(saida), url=_url_arquivo(saida), tamanho=os.path.getsize(saida),
                    duracao=round(y.shape[0] / EA.SR, 1))
    return _novo_job("melhorar", f)


FRASES_MINHA_VOZ = [   # foneticamente variadas + entonacoes (afirmacao, pergunta, exclamacao)
    "Feche os olhos devagar e respire fundo.",
    "A cada respiração, o seu corpo fica mais leve.",
    "O chakra do coração se abre com uma luz verde.",
    "Você está seguro, aqui e agora, em paz.",
    "Dez, nove, oito, sete, seis, cinco, quatro, três, dois, um.",
    "A chuva cai lá fora e o vento sopra baixinho.",
    "Quantos pontos você já fez? Será que ganhou?",
    "Que bom! Agora sim, tudo deu certo!",
    "Olhe a sombra da árvore e o brilho do sol.",
    "Lhama, ninho, chão, pão, mãe e irmão.",
    "O rato roeu a roupa do rei de Roma, no carro e na porta.",
    "Minha voz calma acompanha você até o fundo.",
]


def minha_voz_lista():
    pasta = os.path.join(RAIZ, "dados", "minha_voz")
    feitos = {}
    for f in glob.glob(os.path.join(pasta, "frase_*.wav")):
        k = int(os.path.basename(f).split("_")[1])
        feitos.setdefault(k, []).append(f)
    return [dict(n=i, texto=t, gravacoes=len(feitos.get(i, [])),
                 ultima=_url_arquivo(sorted(feitos[i])[-1]) if feitos.get(i) else None) for i, t in enumerate(FRASES_MINHA_VOZ)]


def minha_voz_enviar(handler, n):
    """Grava a fala do doug (frase n) como WAV 16 kHz em dados/minha_voz e leva ao grafo."""
    import subprocess, imageio_ffmpeg
    n = int(n)
    if not 0 <= n < len(FRASES_MINHA_VOZ):
        raise ValueError("frase inexistente")
    tam = int(handler.headers.get("Content-Length") or 0)
    if tam <= 0 or tam > 30_000_000:
        raise ValueError("gravação vazia ou grande demais")
    pasta = os.path.join(RAIZ, "dados", "minha_voz")
    os.makedirs(pasta, exist_ok=True)
    base = os.path.join(pasta, f"frase_{n:02d}_{time.strftime('%Y%m%d_%H%M%S')}")
    with open(base + ".webm", "wb") as fo:
        fo.write(handler.rfile.read(tam))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", base + ".webm", "-ac", "1", "-ar", "16000", base + ".wav"],
                   capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    os.remove(base + ".webm")
    if not os.path.exists(base + ".wav"):
        raise ValueError("não consegui ler a gravação")

    def _gep():
        g = GA._g()
        try:
            arq = g.no_arquivo(base + ".wav", f"voz do doug: frase {n}", origem="uso_programa")
            fal = g.no("falante.doug", "voz do doug", tipo="entidade", camada="falante", origem="uso_programa")
            g.aresta(fal, arq, "gera", 1.0, origem="uso_programa")
            g.episodio(entrada=FRASES_MINHA_VOZ[n], saida_arquivo=base + ".wav", nos=[fal, arq], origem="uso_programa")
        finally:
            g.fechar()
    _grafo(_gep)
    ouvido = _grafo(ouvir_pelo_grafo, base + ".wav")
    return dict(ok=True, arquivo=_rel(base + ".wav"), url=_url_arquivo(base + ".wav"), dur=round(os.path.getsize(base + ".wav") / 32000, 1),
                ouvido=ouvido)


_OUVIDO = {}


def ouvir_pelo_grafo(wav):
    """16/11: o grafo ouve a gravacao SEM texto: fonemas (reconhecedor v2 recarregado dos nos)
    e o padrao de entonacao de cada frase. Os modelos sao refeitos do grafo uma vez por processo."""
    import fonemas_grafo as FG1, fonemas_grafo_v2 as FG2, entonacao_grafo as EG
    if "fon" not in _OUVIDO:
        g = GA._g()
        try:
            _OUVIDO["fon"] = FG2.carregar_do_grafo(g)
            _OUVIDO["ent"] = EG.carregar_do_grafo(g)
        finally:
            g.fechar()
    x = FG1.ler_audio(wav)
    out = dict(fonemas="", entonacao=[])
    if _OUVIDO.get("fon"):
        out["fonemas"] = "".join(t for t, _ in FG2.reconhecer(x, _OUVIDO["fon"]))
    if _OUVIDO.get("ent"):
        for f in EG.curvas(x)[0]:
            p, _ = EG.reconhecer(f, _OUVIDO["ent"])
            out["entonacao"].append(dict(padrao=p["n"], descricao=p["descricao"], ini=f["ini"]))
    return out


def enviar_musica(handler, nome, pasta=None):
    n = int(handler.headers.get("Content-Length") or 0)
    if n <= 0 or n > 300_000_000:
        raise ValueError("arquivo vazio ou maior que 300 MB")
    ext = os.path.splitext(nome)[1].lower()
    if ext not in EXT_AUDIO:
        raise ValueError("formato de audio nao suportado")
    cam = _nome_saida(pasta or PASTAS["musicas"], os.path.splitext(nome)[0][:50], ext)
    resta = n
    with open(cam, "wb") as fo:
        while resta > 0:
            b = handler.rfile.read(min(1 << 20, resta))
            if not b:
                break
            fo.write(b); resta -= len(b)
    teste = EA.carregar_musica(cam, EA.SR * 3, loop=False)
    if teste is None:
        os.remove(cam)
        raise ValueError("nao consegui ler esse audio")
    dur = 0.0
    try:
        import imageio_ffmpeg, subprocess
        r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", cam], capture_output=True, text=True,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        if m:
            dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return dict(arquivo=_rel(cam), url=_url_arquivo(cam), duracao=round(dur, 1))


TESTES = {}   # id -> dict(protocolo, segs, comps)


def sensib_preparar(p):
    P = SB.protocolo(bool(p.get("incluir_pulso")))

    def f(prog, cancelar):
        prog(0.1, "Criando os sons do teste...")
        mix, segs = SB.gerar_audio(P)
        prog(0.8, "Gravando...")
        tid = uuid.uuid4().hex[:10]
        cam = os.path.join(CACHE, f"teste_{tid}.wav")
        AF.salvar_wav(mix, cam)
        TESTES[tid] = dict(protocolo=P, segs=segs, comps={})
        while len(TESTES) > 5:
            TESTES.pop(next(iter(TESTES)))
        return dict(id=tid, audio=_url_arquivo(cam), dur=len(P) * SB.DUR, duracao_trecho=SB.DUR,
                    rotulos=[tr["rotulo"] for tr in P],
                    segs=[dict(i=g["i"], ini=g["ini"], dur=g["dur"], grupo=g["grupo"]) for g in segs])
    return _novo_job("teste", f)


def sensib_quadro(q):
    T = TESTES.get(q.get("id", ""))
    if not T:
        raise KeyError("teste expirado")
    t = max(0.0, float(q.get("t", 0)))
    w = max(64, min(1280, int(q.get("w", 640)))); h = max(36, min(720, int(q.get("h", 360))))
    k = int(min(len(T["protocolo"]) - 1, t // SB.DUR))
    chave = (k, w, h)
    with _trava_comp:
        if chave not in T["comps"]:
            if len(T["comps"]) > 8:
                T["comps"].pop(next(iter(T["comps"])))
            T["comps"][chave] = TT.Compositor(SB.sessao_do_trecho(T["protocolo"][k]), w, h, None, len(T["protocolo"]) * SB.DUR)
        c = T["comps"][chave]
    return jpeg(c.quadro(t, com_texto=False), 80)


def sensib_analisar(p):
    T = TESTES.get(str(p.get("id", "")))
    P = T["protocolo"] if T else SB.protocolo(bool(p.get("incluir_pulso")))
    notas = p.get("notas") or {}
    perfil = SB.analisar(P, p.get("marcas") or [], notas)
    perfil["arquivo_teste"] = SB.registrar_teste(P, p.get("marcas") or [], notas, perfil)
    SB.acumular(perfil, SB.ler_perfil())
    perfil["feedback_ao_vivo"] = int((SB.ler_perfil() or {}).get("feedback_ao_vivo", 0))
    perfil["resumo"] = SB.resumo_texto(perfil)
    SB.salvar_perfil(perfil)
    perfil["grafo_trechos"] = _grafo(GA.aprender_teste_sensibilidade, perfil)
    return perfil


def gerar_imagem(p):
    img = GI.gerar(p.get("gerador", "julia"), p.get("paleta", ""), int(p.get("semente", 1)),
                   float(p.get("complexidade", 0.5)), p.get("resolucao", "Full HD 1920x1080"),
                   p.get("estilo") or None,
                   TT.resolver_caminho(p.get("padrao", "")) if p.get("padrao") else "",
                   int(p.get("simetria", 8)))
    nome = f"{p.get('gerador', 'img')}_{int(p.get('semente', 1))}_{datetime.datetime.now():%H%M%S}.png"
    cam = os.path.join(PASTAS["imagens"], nome)
    img.save(cam, "PNG")
    return dict(arquivo=_rel(cam), url=_url_arquivo(cam), w=img.width, h=img.height)


def salvar_padrao(p):
    dados = str(p.get("png", ""))
    m = re.match(r"data:image/png;base64,(.+)$", dados, re.S)
    if not m:
        raise ValueError("PNG inválido")
    bruto = base64.b64decode(m.group(1))
    if len(bruto) > 20_000_000:
        raise ValueError("imagem grande demais")
    nome = S._slug(str(p.get("nome") or "padrao"))[:40]
    cam = _nome_saida(PASTAS["padroes"], nome, ".png")
    from PIL import Image
    try:   # bateria 10/11: PNG quebrado dava erro 500
        img = Image.open(io.BytesIO(bruto)).convert("RGBA")
    except Exception:
        raise ValueError("o desenho não é um PNG válido")
    img.save(cam, "PNG")
    return dict(arquivo=_rel(cam), url=_url_arquivo(cam))


def apagar_arquivo(p):
    cam = _seguro(str(p.get("arquivo", "")), [PASTAS["imagens"], PASTAS["padroes"],
                                              PASTAS["videos"], PASTAS["audios"], PASTAS["musicas"],
                                              PASTAS["importados"]])
    if os.path.isfile(cam):
        os.remove(cam)
    return dict(ok=True)


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "HipnoLab/1.0"

    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _bytes(self, b, tipo, cache=False):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _arquivo(self, cam):
        if not os.path.isfile(cam):
            return self._json({"erro": "arquivo não encontrado"}, 404)
        tam = os.path.getsize(cam)
        tipo = mimetypes.guess_type(cam)[0] or "application/octet-stream"
        if cam.endswith(".js"):
            tipo = "text/javascript; charset=utf-8"
        ini, fim = 0, tam - 1
        rng = self.headers.get("Range")
        parcial = False
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    ini = int(m.group(1))
                    if m.group(2):
                        fim = min(int(m.group(2)), tam - 1)
                elif m.group(2):
                    ini = max(0, tam - int(m.group(2)))
                parcial = True
        if ini > fim or ini >= max(1, tam):
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{tam}")
            self.end_headers()
            return
        self.send_response(206 if parcial else 200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        if parcial:
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with open(cam, "rb") as f:
            f.seek(ini)
            resta = fim - ini + 1
            while resta > 0:
                bloco = f.read(min(1 << 20, resta))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                resta -= len(bloco)

    def _corpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 60_000_000:
            raise ValueError("pedido grande demais")
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def do_GET(self):
        global _ultimo_ping
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            r = u.path
            if r in ("/", "/index.html"):
                return self._arquivo(os.path.join(WEB, "index.html"))
            if r.startswith("/web/"):
                cam = os.path.normpath(os.path.join(WEB, r[5:].replace("/", os.sep)))
                if not cam.startswith(os.path.normpath(WEB) + os.sep):
                    return self._json({"erro": "proibido"}, 403)
                return self._arquivo(cam)
            if r.startswith("/cache/"):
                cam = os.path.normpath(os.path.join(CACHE, r[7:]))
                if not cam.startswith(os.path.normpath(CACHE) + os.sep):
                    return self._json({"erro": "proibido"}, 403)
                return self._arquivo(cam)
            if r == "/arquivo":
                return self._arquivo(_seguro(q.get("c", "")))
            if r == "/api/ping":
                _ultimo_ping = time.time()
                return self._json({"ok": True, "t": time.time(), "app": "HIPNO-LAB"})
            if r == "/api/catalogo":
                return self._json(catalogo())
            if r == "/api/status":
                return self._json(status())
            if r == "/api/sessao/nova":
                return self._json(S.sessao_nova(q.get("nome", "Nova Sessão")))
            if r == "/api/sessoes/lixeira":
                return self._json(listar_lixeira())
            if r == "/api/sessoes":
                lst = S.listar()
                for it in lst:
                    it["arquivo"] = _rel(it.pop("caminho"))
                return self._json(lst)
            if r == "/api/sessao":
                return self._json(_sessao_completa(S.carregar(_arquivo_sessao(q.get("arquivo", "")))))
            if r == "/api/roteiro/chakras/cantado":
                out = []
                for fr in CH.roteiro_meditacao_cantada(int(q.get("rep", 3))):
                    b = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"])
                    b.update({k: fr[k] for k in fr if k in b})
                    out.append(b)
                return self._json({"frases": out, "config": CH.CONFIG_CANTADA})
            if r == "/api/roteiro/chakras":
                out = []
                for fr in CH.roteiro_abertura_chakras():
                    b = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"])
                    b.update(chakra=fr["chakra"], cor=fr["cor"], freq=fr["freq"], mantra=fr["mantra"])
                    out.append(b)
                return self._json(out)
            if r == "/api/dose/curva":
                xs, ys = D.curva(q.get("nome", D.DOSES_NOMES[0]), float(q.get("dur", 900)))
                return self._json({"x": xs, "y": ys})
            if r == "/api/quadro.jpg":
                w = max(64, min(1920, int(q.get("w", 640)))); h = max(36, min(1080, int(q.get("h", 360))))
                c = _comp(q.get("id", ""), w, h)
                img = c.quadro(float(q.get("t", 0)), com_texto=q.get("texto", "0") == "1")
                return self._bytes(jpeg(img, int(q.get("q", 80))), "image/jpeg")
            if r == "/api/mandala/diagnostico.jpg":   # 07/12 manual: modo diagnostico do motor 3D
                est = q.get("estilo", "")
                pal = q.get("paleta", "") or "Psicodelico (HSL vivo)"
                if not E.M3.tem_receita(est):
                    return self._json({"erro": "este estilo nao tem receita 3D (os 3 especiais HTML usam o desenho original)"}, 404)
                return self._bytes(jpeg(E.M3.diagnostico(est, pal, 520, float(q.get("t", 3.0))), 88), "image/jpeg")
            if r == "/api/padroes/catalogo":
                return self._json(PG.catalogo())
            if r == "/api/padroes/mini.jpg":
                return self._bytes(PG.miniatura(q.get("id", ""), q.get("p") or None, q.get("f") or None,
                                                int(q.get("tam", 200))), "image/jpeg", cache=True)
            if r == "/api/miniatura.jpg":
                return self._bytes(miniatura(q.get("camada", "mandala"), q.get("paleta", "")),
                                   "image/jpeg", cache=True)
            if r == "/api/job":
                j = JOBS.get(q.get("id", ""))
                if not j:
                    return self._json({"erro": "job não existe"}, 404)
                return self._json({k: v for k, v in j.items() if k != "cancelar"})
            if r == "/api/saidas":
                return self._json(dict(videos=_listar(PASTAS["videos"], {".mp4"}),
                                       audios=_listar(PASTAS["audios"], {".mp3", ".wav", ".m4a"})))
            if r == "/api/imagens":
                return self._json(_listar(PASTAS["imagens"], {".png", ".jpg", ".jpeg", ".webp"}) +
                                  _listar(os.path.join(RAIZ, "midia"), {".png", ".jpg", ".jpeg"}))
            if r == "/api/padroes":
                return self._json(_listar(PASTAS["padroes"], {".png"}))
            if r == "/api/voz/dicionario":
                return self._json({"lista": EVZ.ler_dicionario(), "tem_whisper": EVZ.tem_whisper()})
            if r == "/api/importados":
                return self._json(_listar(PASTAS["importados"], EXT_AUDIO) + _listar(PASTAS["musicas"], EXT_AUDIO))
            if r == "/api/musicas":
                return self._json(_listar(PASTAS["musicas"], {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".opus", ".wma"}))
            if r == "/api/aprendizado":
                return self._json(AP.estatisticas())
            if r == "/api/grafo/praticas":
                porta = self.server.server_address[1]
                if (self.headers.get("Host", "") not in (f"127.0.0.1:{porta}", f"localhost:{porta}")
                        or self.headers.get("X-HEM-Action") != "preferencias-pratica"):
                    return self._json({"erro": "Ação permitida somente na interface local"}, 403)
                return self._json(PGRAF.atual())
            if r == "/api/grafo":
                return self._json(GA.estatisticas())
            if r == "/api/minha_voz":
                return self._json(minha_voz_lista())
            if r == "/api/grafo/desenho":
                return self._json(GA.desenho(int(q.get("max", 400))))
            if r == "/api/sensibilidade/quadro.jpg":
                return self._bytes(sensib_quadro(q), "image/jpeg")
            if r == "/api/sensibilidade/perfil":
                pf = SB.ler_perfil()
                if pf:
                    pf["resumo"] = SB.resumo_texto(pf)
                return self._json(pf or {})
            if r == "/api/sensibilidade/sensacoes":
                return self._json(SB.SENSACOES)
            return self._json({"erro": "rota desconhecida"}, 404)
        except KeyError as e:
            return self._json({"erro": str(e)}, 410)
        except (ValueError, FileNotFoundError) as e:
            return self._json({"erro": str(e)}, 400)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as e:
            traceback.print_exc()
            return self._json({"erro": "erro interno do motor: " + _amigavel(e)}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        try:
            if u.path == "/api/grafo/praticas":
                porta = self.server.server_address[1]
                host = self.headers.get("Host", "")
                if (host not in (f"127.0.0.1:{porta}", f"localhost:{porta}")
                        or self.headers.get("Origin") != "http://" + host
                        or self.headers.get("X-HEM-Action") != "preferencias-pratica"
                        or self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json"):
                    return self._json({"erro": "Ação permitida somente na interface local"}, 403)
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 < n <= PGRAF.MAX_BYTES:
                    return self._json({"erro": "Histórico acima do limite ou vazio"}, 400)
                return self._json(PGRAF.importar(self._corpo()))
            if u.path == "/api/importar/enviar":
                nome = parse_qs(u.query).get("nome", ["audio.mp3"])[0]
                return self._json(enviar_musica(self, os.path.basename(nome), PASTAS["importados"]))
            if u.path == "/api/minha_voz/enviar":
                return self._json(minha_voz_enviar(self, parse_qs(u.query).get("n", ["-1"])[0]))
            if u.path == "/api/musica/enviar":
                nome = parse_qs(u.query).get("nome", ["musica.mp3"])[0]
                return self._json(enviar_musica(self, os.path.basename(nome)))
            p = self._corpo()
            if not isinstance(p, dict):
                raise ValueError("JSON deve ser um objeto")
            r = u.path
            if r == "/api/sessao/salvar":
                s = _sessao_completa(p.get("sessao") or {})
                cam = salvar_sessao(s, p.get("arquivo"))
                return self._json({"arquivo": _rel(cam), "sessao": s})
            if r == "/api/sessao/restaurar":
                porta = self.server.server_address[1]
                host = self.headers.get("Host", "")
                if (host not in (f"127.0.0.1:{porta}", f"localhost:{porta}")
                        or self.headers.get("Origin") != "http://" + host
                        or self.headers.get("X-HEM-Action") != "restaurar-sessao"
                        or self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json"):
                    return self._json({"erro": "Ação permitida somente na interface local"}, 403)
                return self._json(restaurar_sessao(p.get("arquivo", "")))
            if r == "/api/sessao/apagar":
                return self._json(apagar_sessao(p.get("arquivo", "")))
            if r == "/api/sessao/magica":
                return self._json(sessao_magica(p))
            if r in ("/api/cain/pausa","/api/cain/pausa/feedback","/api/cain/pausa/guardar"):
                porta=self.server.server_address[1];host=self.headers.get("Host","")
                if host not in (f"127.0.0.1:{porta}",f"localhost:{porta}") or self.headers.get("Origin")!="http://"+host or self.headers.get("X-HEM-Action")!="cain-text" or self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":
                    return self._json({"erro":"Ação permitida somente na interface local"},403)
                import cain_pausa as CP
                if r=="/api/cain/pausa":
                    goal=p.get("goal","general");duration=p.get("seconds",60);n=p.get("n",3)
                    if goal not in CP.GOALS or type(duration) is not int or duration not in (60,90,120) or type(n) is not int or not 1<=n<=3:raise ValueError("Opções fora dos limites")
                    try: result=CP.variants(RAIZ,goal,duration,n)
                    except (OSError,ValueError,ImportError,TimeoutError) as ex:
                        if n==1: raise
                        result=CP.variants(RAIZ,goal,duration,1)
                    return self._json({"variants":result})
                if r.endswith("/feedback"):return self._json(CP.feedback(RAIZ,p.get("id"),p.get("useful")))
                duration,steps=CP.load(RAIZ,p.get("id"))
                # Save a separate text-only artifact, never a playable hypnosis session.
                pasta=os.path.join(RAIZ,"cain-r24","roteiros")
                os.makedirs(pasta,exist_ok=True)
                cam=os.path.join(pasta,"pausa-"+uuid.uuid4().hex+".txt")
                with open(cam,"x",encoding="utf-8") as f:
                    f.write("Pausa textual voluntária ("+str(duration)+" s planejados), sem finalidade clínica.\\n\\n")
                    for step in steps:f.write(str(step["seconds"])+" s — "+step["text"]+"\\n")
                return self._json({"arquivo":_rel(cam),"duration":duration})
            if r == "/api/roteiro":
                out = []
                for fr in RI.roteiro_inducao(str(p.get("objetivo", ""))[:300],
                                             "dormir" if p.get("final") == "dormir" else "despertar",
                                             p.get("tema", "livre"), p.get("aprofundamento", "escada")):
                    b = S.frase_nova(fr["texto"], fr["segundos"], fr["respiracao"]); b["pausa"] = fr["pausa"]
                    out.append(b)
                return self._json(out)
            if r == "/api/visual/previa":
                s = _sessao_completa(p.get("sessao") or {})
                pid = uuid.uuid4().hex[:10]
                _previas[pid] = (s, time.time())
                if len(_previas) > 40:
                    for k in sorted(_previas, key=lambda k: _previas[k][1])[:10]:
                        _previas.pop(k, None)
                return self._json({"id": pid})
            if r == "/api/voz/teste":
                return self._json(voz_teste(p))
            if r == "/api/padroes/gerar":
                return self._json(PG.gerar(p.get("base"), p.get("modo", "variar"), int(p.get("n", 8)), p.get("outro"),
                                           bool(p.get("variar_fundo")), p.get("fundo"), float(p.get("forca", 0.35))))
            if r == "/api/padroes/salvar":
                r_s = PG.salvar(p.get("id"), p.get("nome"), p.get("paleta"))
                _grafo(GA.aprender_preferencia, "padrao", r_s["nome"], "salvou_padrao", 0.5)
                return self._json(r_s)
            if r == "/api/padroes/apagar":
                return self._json({"ok": PG.apagar(p.get("id"))})
            if r == "/api/padroes/usar":
                return self._json(PG.config_para_sessao(str(p.get("id", ""))))
            if r == "/api/youtube/exportar":
                return self._json({"job": youtube_job(p)})
            if r == "/api/voz/analisar":
                return self._json(EVZ.analisar_texto(p.get("texto", ""), p.get("ppm", 110)))
            if r == "/api/voz/dicionario":
                return self._json({"lista": EVZ.salvar_dicionario(p.get("lista") or [])})
            if r == "/api/voz/conferir":
                return self._json({"job": voz_conferir_job(p)})
            if r == "/api/voz/banco":
                return self._json(EVZ.situacao_banco(_sessao_completa(p.get("sessao") or {})))
            if r == "/api/voz/verificar":
                return self._json({"job": voz_verificar_job(p)})
            if r == "/api/audio/previa":
                return self._json(audio_previa(p))
            if r == "/api/dose/curva":
                xs, ys = D.curva(p.get("etapas") or D.DOSES_NOMES[0], float(p.get("dur", 900)))
                return self._json({"x": xs, "y": ys})
            if r == "/api/imagem/gerar":
                return self._json(gerar_imagem(p))
            if r == "/api/padrao/salvar":
                return self._json(salvar_padrao(p))
            if r == "/api/arquivo/apagar":
                return self._json(apagar_arquivo(p))
            if r == "/api/exportar":
                return self._json({"job": exportar_job(p)})
            if r == "/api/sensibilidade/preparar":
                return self._json({"job": sensib_preparar(p)})
            if r == "/api/sensibilidade/analisar":
                return self._json(sensib_analisar(p))
            if r == "/api/sensibilidade/marcar_sessao":
                s2 = _sessao_completa(p.get("sessao") or {})
                reg = SB.registrar_feedback_sessao(s2, float(p.get("t", 0)), str(p.get("tipo", "")), int(p.get("grau", 5)))
                vv = dict(GA.normalizar(k, v) for k, v in reg["variaveis"].items() if GA.normalizar(k, v))
                _grafo(GA.aprender_sensacao, vv, reg["tipo"], reg["grau"], SB.SENSACOES[reg["tipo"]]["peso"], "tecla_ao_vivo", 0.5)
                return self._json(reg)
            if r == "/api/sensibilidade/aplicar":
                pf = SB.ler_perfil()
                if not pf:
                    raise ValueError("faça o teste de sensibilidade primeiro")
                s2 = _sessao_completa(p.get("sessao") or {})
                mud = SB.aplicar_perfil(s2, pf, bool(p.get("manter_dose")))
                return self._json({"sessao": s2, "mudou": mud})
            if r == "/api/clonar/analisar":
                return self._json({"job": clonar_job(p)})
            if r == "/api/clonar/melhorar":
                return self._json({"job": melhorar_job(p)})
            if r == "/api/audio/analisar":
                return self._json({"job": analisar_job(p)})
            if r == "/api/player/preparar":
                return self._json({"job": player_preparar(p)})
            if r == "/api/job/cancelar":
                j = JOBS.get(str(p.get("id", "")))
                if j:
                    j["cancelar"] = True
                return self._json({"ok": bool(j)})
            if r == "/api/avaliar":
                original = p.get("sessao") or {}
                nota, prof, comentario = p.get("nota", 3), p.get("profundidade", 5), p.get("comentario", "")
                ident = p.get("id_avaliacao")
                impressao = AP.impressao_pedido(original, nota, prof, comentario) if ident is not None else None
                s_av = _sessao_completa(original)
                r_av, novo = AP.registrar_avaliacao(s_av, nota, prof, comentario, ident, impressao=impressao)
                if novo:
                    _grafo(GA.aprender_nota, s_av, r_av["nota"], r_av["profundidade"])
                return self._json(dict(r_av, reutilizada=not novo))
            if r == "/api/grafo/pulso":
                return self._json(GA.pulso(p.get("fatores") or None))
            if r == "/api/grafo/preferencia":
                GA.aprender_preferencia(str(p.get("fator", ""))[:40], str(p.get("valor", ""))[:80], str(p.get("acao", "escolheu"))[:40])
                return self._json({"ok": True})
            if r == "/api/sugestao":
                return self._json(AP.sugestao({"dose": D.DOSES_NOMES, "camada": list(TT.CAMADAS),
                                               "voz": list(TTS.PERFIS) if TTS else ["masculina_hipnose"],
                                               "tema": list(RI.TEMAS)}))
            return self._json({"erro": "rota desconhecida"}, 404)
        except json.JSONDecodeError:
            return self._json({"erro": "o pedido chegou quebrado"}, 400)
        except FileNotFoundError:
            return self._json({"erro": "arquivo não encontrado"}, 400)
        except (ValueError, KeyError, TypeError) as e:
            return self._json({"erro": _amigavel(e)}, 400)
        except RuntimeError as e:
            return self._json({"erro": str(e)}, 409)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as e:
            traceback.print_exc()
            return self._json({"erro": "erro interno do motor: " + _amigavel(e)}, 500)


def limpar_cache():
    shutil.rmtree(CACHE, ignore_errors=True)
    try:
        os.rmdir(_CACHE_BASE)   # so some se ficou vazia (outro HIPNO·LAB aberto mantem a dele)
    except OSError:
        pass


def servir_vigia(srv):
    """Desliga sozinho 4 min depois que a janela some (modo navegador/reserva)."""
    def vigiar():
        while True:
            time.sleep(10)
            ocupado = any(not j["pronto"] for j in JOBS.values())
            if not ocupado and time.time() - _ultimo_ping > 240:
                print("[HIPNO·LAB] janela fechada - desligando.")
                srv.shutdown()
                return
    threading.Thread(target=vigiar, daemon=True).start()


def esperar_trabalhos(limite_s=6 * 3600):
    """Janela nativa fechou: espera exportacoes em andamento terminarem."""
    t0 = time.time()
    while any(not j["pronto"] for j in JOBS.values()) and time.time() - t0 < limite_s:
        time.sleep(1)


def servir(porta=0, vigia=False):
    """Sobe o servidor. vigia=True: desliga sozinho 4 min depois que a janela fecha."""
    srv = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    srv.daemon_threads = True
    if vigia:
        servir_vigia(srv)
    return srv


if __name__ == "__main__":
    srv = servir(int(os.environ.get("AUTOHIPNOSE_PORTA", "47861")))
    print("HIPNO·LAB em http://127.0.0.1:%d" % srv.server_address[1])
    try:
        srv.serve_forever()
    finally:
        limpar_cache()
