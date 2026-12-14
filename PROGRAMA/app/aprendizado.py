# -*- coding: utf-8 -*-
"""
aprendizado.py - O programa aprende com as SUAS notas.

Depois de cada sessao voce da nota (1-5) e diz quao fundo foi o transe (1-10).
Para cada escolha (dose, camada visual, voz, velocidade, paisagem, tema) o
programa calcula uma media "encolhida" (bayesiana: poucas notas pesam menos) e
recomenda a combinacao que mais funcionou PARA VOCE, deixando 1 em cada 5
sugestoes para explorar algo ainda pouco testado.

Dados em: <programa>/dados/aprendizado.json
"""
import os, json, datetime, random, threading, tempfile, hashlib, re, time, errno
from contextlib import contextmanager

_RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(_RAIZ, "dados", "aprendizado.json")
_trava = threading.Lock()

CARACTERISTICAS = ["dose", "camada", "voz", "velocidade", "paisagem", "tema", "estilo"]


@contextmanager
def _trava_arquivo(timeout=10.0):
    """Serializa escritores cooperantes, inclusive de processos diferentes."""
    caminho = os.path.abspath(ARQ) + ".lock"
    try:
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        f = open(caminho, "a+b")
    except OSError as e:
        raise RuntimeError("Não foi possível abrir a trava do histórico.") from e
    with f:
        if os.name == "nt":
            import msvcrt
            def adquirir():
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            def liberar():
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            def adquirir():
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            def liberar():
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        limite = time.monotonic() + timeout
        while True:
            try:
                adquirir()
                break
            except OSError as e:
                if e.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK, errno.EINTR):
                    raise RuntimeError("Falha ao bloquear o histórico.") from e
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise RuntimeError("Histórico ocupado por outra instância. Tente novamente.") from e
                time.sleep(min(0.05, restante))
        try:
            yield
        finally:
            liberar()
    # Não excluir o arquivo .lock: outro processo pode ter aberto o mesmo inode.


def _ler():
    """Somente arquivo ausente significa histórico vazio; falhas preservam os dados."""
    try:
        with open(ARQ, "r", encoding="utf-8") as f:
            d = json.load(f, parse_constant=_constante_invalida)
    except FileNotFoundError:
        return {"avaliacoes": []}
    except (OSError, UnicodeError, ValueError) as e:
        raise RuntimeError("Histórico de avaliações ilegível. Arquivo preservado; faça uma cópia antes de reparar.") from e
    if not isinstance(d, dict) or not isinstance(d.get("avaliacoes"), list):
        raise RuntimeError("Formato do histórico de avaliações inválido. Arquivo preservado.")
    for r in d["avaliacoes"]:
        if (not isinstance(r, dict) or type(r.get("nota")) is not int
                or not 1 <= r["nota"] <= 5 or type(r.get("profundidade")) is not int
                or not 1 <= r["profundidade"] <= 10):
            raise RuntimeError("Histórico contém avaliação inválida. Arquivo preservado.")
    return d


def _constante_invalida(valor):
    raise ValueError("Número JSON inválido")


def _gravar(d):
    pasta = os.path.dirname(os.path.abspath(ARQ))
    os.makedirs(pasta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".aprendizado-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, ARQ)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def caracteristicas_da_sessao(s):
    fq = s.get("frequencia", {}) or {}
    vis = s.get("visual", {}) or {}
    voz = s.get("voz", {}) or {}
    pais = fq.get("paisagem") or {}
    pais_txt = "+".join(sorted(k for k, v in pais.items() if float(v) > 0)) or "nenhuma"
    vel = int(voz.get("velocidade", 110))
    faixa_vel = "lenta (<100)" if vel < 100 else ("média (100-120)" if vel <= 120 else "rápida (>120)")
    return {
        "dose": fq.get("dose") or fq.get("faixa") or fq.get("tipo", "?"),
        "camada": vis.get("camada", "mandala"),
        "voz": voz.get("modelo", "masculina_hipnose") if voz.get("ativa", True) else "sem voz",
        "velocidade": faixa_vel,
        "paisagem": pais_txt,
        "tema": s.get("tema", "livre"),
        "estilo": (s.get("mandala") or {}).get("estilo", "?"),
    }


def impressao_pedido(sessao, nota, profundidade, comentario):
    """Impressão do pedido antes de completar os campos padrão da sessão."""
    dados = json.dumps([sessao, nota, profundidade, comentario], sort_keys=True,
                       ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(dados.encode("utf-8")).hexdigest()


def registrar_avaliacao(sessao, nota, profundidade, comentario="", id_avaliacao=None, *, impressao=None):
    """Retorna (registro, novo). Identificador opcional mantém clientes antigos."""
    if id_avaliacao is not None:
        if not isinstance(id_avaliacao, str) or not re.fullmatch(r"[0-9a-f]{32}", id_avaliacao):
            raise ValueError("Identificador de avaliação inválido.")
        if impressao is None:
            impressao = impressao_pedido(sessao, nota, profundidade, comentario)
        if not isinstance(impressao, str) or not re.fullmatch(r"[0-9a-f]{64}", impressao):
            raise ValueError("Impressão de avaliação inválida.")
    nota = max(1, min(5, int(nota)))
    profundidade = max(1, min(10, int(profundidade)))
    reg = dict(data=datetime.datetime.now().isoformat(timespec="seconds"),
               sessao=sessao.get("nome", "?"), nota=nota, profundidade=profundidade,
               comentario=str(comentario)[:300], **caracteristicas_da_sessao(sessao))
    with _trava, _trava_arquivo():
        d = _ler()
        if id_avaliacao is not None:
            for anterior in d["avaliacoes"]:
                if anterior.get("id_avaliacao") == id_avaliacao:
                    if anterior.get("impressao_pedido") != impressao:
                        raise ValueError("Este identificador já pertence a outro pedido de avaliação.")
                    return anterior, False
            reg.update(id_avaliacao=id_avaliacao, impressao_pedido=impressao)
        d["avaliacoes"].append(reg)
        _gravar(d)
    return reg, True


def avaliar(sessao, nota, profundidade, comentario=""):
    """API histórica para chamadas sem identificador."""
    return registrar_avaliacao(sessao, nota, profundidade, comentario)[0]


def _pontuacao(r):
    # nota (1-5) e profundidade (1-10) viram 0..1 e pesam igual
    return 0.5 * (r["nota"] - 1) / 4.0 + 0.5 * (r["profundidade"] - 1) / 9.0


def estatisticas():
    try:
        d = _ler()
    except RuntimeError as e:
        return {"total": 0, "media": None, "por": {}, "ultimas": [], "aviso": str(e)}
    av = d["avaliacoes"]
    if not av:
        return {"total": 0, "media": None, "por": {}, "ultimas": []}
    glob = sum(_pontuacao(r) for r in av) / len(av)
    k = 3.0  # forca do "encolhimento" para a media geral
    por = {}
    for c in CARACTERISTICAS:
        grupos = {}
        for r in av:
            grupos.setdefault(str(r.get(c, "?")), []).append(_pontuacao(r))
        lst = []
        for val, ps in grupos.items():
            m = (sum(ps) + k * glob) / (len(ps) + k)
            lst.append(dict(valor=val, n=len(ps), pontos=round(m * 100, 1),
                            media_bruta=round(sum(ps) / len(ps) * 100, 1)))
        lst.sort(key=lambda x: -x["pontos"])
        por[c] = lst
    return {"total": len(av), "media": round(glob * 100, 1), "por": por, "ultimas": av[-10:][::-1]}


def sugestao(opcoes, semente=None):
    """opcoes: {caracteristica: [valores possiveis]}. Devolve escolha por item."""
    rng = random.Random(semente)
    est = estatisticas()
    if not est["total"]:
        return {"sugestao": {}, "motivo": {}, "explorando": False, "total": 0,
                "aviso": est.get("aviso", "Ainda não há avaliações para fundamentar uma sugestão.")}
    sug, motivo = {}, {}
    explorar = rng.random() < 0.2
    for c, valores in opcoes.items():
        if not valores:
            continue
        ranking = {x["valor"]: x for x in est["por"].get(c, [])}
        testados = [v for v in valores if str(v) in ranking]
        if testados and not explorar:
            melhor = max(testados, key=lambda v: ranking[str(v)]["pontos"])
            sug[c] = melhor
            motivo[c] = f"sua melhor nota ({ranking[str(melhor)]['pontos']} pts em {ranking[str(melhor)]['n']} sessões)"
        else:
            pouco = sorted(valores, key=lambda v: ranking.get(str(v), {"n": 0})["n"])
            sug[c] = rng.choice(pouco[:max(1, len(pouco) // 3)])
            motivo[c] = "explorando algo pouco testado"
    return {"sugestao": sug, "motivo": motivo, "explorando": explorar, "total": est["total"]}
