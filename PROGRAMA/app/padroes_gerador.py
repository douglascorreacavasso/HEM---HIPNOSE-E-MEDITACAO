# -*- coding: utf-8 -*-
"""
padroes_gerador.py - GALERIA e GERADOR de padrões das telas de transe (revisão 15/11).

Pedido do doug: o programa original tinha uma lista de uns 30+ padrões e dava para
usar os que já existiam para GERAR outros (aleatório ou seguindo um padrão) e, se
gostasse, SALVAR o novo padrão. O motor (engine_mandala) tem 46 estilos e 30
fundos; aqui:
  - catalogo(): estilos e fundos do motor + os padrões salvos pelo usuário;
  - miniatura(): desenho pequeno (JPEG) de qualquer padrão, com a paleta escolhida;
  - gerar(): novos padrões a partir de um existente:
        "variar"    -> mesma família e elemento, números diferentes;
        "aleatorio" -> família, elemento e números sorteados;
        "cruzar"    -> mistura dois padrões (cada característica vem de um dos pais);
    opcionalmente varia o fundo junto;
  - salvar()/apagar(): padrões favoritos em dados/padroes_salvos.json.
A sessão guarda a configuração completa do padrão (mandala.estilo_cfg/fundo_cfg),
então o vídeo sai igual mesmo em outro computador.
"""
import os, io, json, time, random, hashlib

import engine_mandala as E

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(AQUI)
ARQ_SALVOS = os.path.join(RAIZ, "dados", "padroes_salvos.json")

ELEM_RING = ["star", "dot", "mix"]
ELEM_ORBIT = ["pavao", "dentada", "flor", "dente", "estrela", "mista"]
NOVOS = {"vortex": "espiral", "web": "teia", "snow": "cristal", "yantra": "triangulo", "maze": "anel",
         "burst": "raio", "wave": "onda", "hex": "hexagono", "compass": "seta", "lotus": "petala",
         "gear": "dente", "portal": "aro"}
FAMILIAS = ["ring", "orbit"] + list(NOVOS)
NOME_FAM = {"ring": "Anéis", "orbit": "Órbita", "vortex": "Vórtice", "web": "Teia", "snow": "Cristal",
            "yantra": "Yantra", "maze": "Labirinto", "burst": "Explosão", "wave": "Ondas", "hex": "Colmeia",
            "compass": "Rosa", "lotus": "Lótus", "gear": "Engrenagem", "portal": "Portal"}
ADJ = ["Dourado", "Profundo", "Cristalino", "Etéreo", "Lunar", "Solar", "Místico", "Sereno", "Infinito",
       "Astral", "Sagrado", "Hipnótico", "Silencioso", "Cósmico", "Líquido", "Ancestral", "Radiante", "Noturno"]
FAIXAS = {"layers": (8, 28), "spk": (4, 32), "inner": (0.5, 0.92), "glow": (4, 13)}
FAIXAS_FUNDO = {"arms": (20, 64), "curl": (0.0, 0.008), "step": (6, 14), "wamp": (0, 18), "wfreq": (0.01, 0.045),
                "spin": (0.0, 2.2), "width": (1, 6), "alpha": (0.06, 0.6), "hb": (0, 359), "hs": (10, 180),
                "warm": (0, 6), "whue": (15, 300), "sat": (0.8, 1.0), "lum": (0.4, 0.58)}
INTEIROS = {"layers", "spk", "glow", "arms", "step", "wamp", "width", "hb", "hs", "warm", "whue"}


def _limpa(v, k, faixas):
    a, b = faixas[k]
    v = max(a, min(b, v))
    return int(round(v)) if k in INTEIROS else round(float(v), 4)


# ------------------------------------------------------------ salvos
def ler_salvos():
    try:
        with open(ARQ_SALVOS, encoding="utf-8") as f:
            d = json.load(f)
        return [x for x in d if isinstance(x, dict) and isinstance(x.get("estilo_cfg"), dict)]
    except Exception:
        return []


def _gravar_salvos(lista):
    os.makedirs(os.path.dirname(ARQ_SALVOS), exist_ok=True)
    with open(ARQ_SALVOS + ".tmp", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
    os.replace(ARQ_SALVOS + ".tmp", ARQ_SALVOS)


GERADOS = {}   # id "g:..." -> padrao gerado nesta sessao do programa (ainda nao salvo)


def _id(cfg, fundo):
    return hashlib.sha1(json.dumps([cfg, fundo], sort_keys=True).encode()).hexdigest()[:12]


def resolver(pid):
    """id -> (nome, estilo_cfg, fundo_cfg ou None)."""
    pid = str(pid or "")
    if pid.startswith("e:"):
        n = pid[2:]
        if n in E.ESTILOS_MAP:
            return n, dict(E.ESTILOS_MAP[n]), None
    if pid.startswith("f:"):
        n = pid[2:]
        if n in E.FUNDOS_MAP:
            return n, None, dict(E.FUNDOS_MAP[n])
    if pid.startswith("g:") and pid in GERADOS:
        g = GERADOS[pid]
        return g["nome"], dict(g["estilo_cfg"]), (dict(g["fundo_cfg"]) if g.get("fundo_cfg") else None)
    if pid.startswith("s:"):
        for x in ler_salvos():
            if x.get("id") == pid:
                return x["nome"], dict(x["estilo_cfg"]), (dict(x["fundo_cfg"]) if x.get("fundo_cfg") else None)
    raise ValueError("padrão não encontrado: " + pid)


def catalogo():
    def grupo(n, c):
        if c.get("kind", "").startswith("html"):
            return "animados"
        if n.startswith("Variacao"):
            return "variações"
        return NOME_FAM.get(c.get("fam"), "outros")
    return dict(
        estilos=[{"id": "e:" + n, "nome": n.replace("Variacao", "Variação"), "grupo": grupo(n, c)} for n, c in E.ESTILOS],
        fundos=[{"id": "f:" + n, "nome": n} for n, _ in E.FUNDOS],
        salvos=[{"id": x["id"], "nome": x["nome"], "criado": x.get("criado", "")} for x in ler_salvos()],
        paletas=list(E.PALETAS),
    )


# ------------------------------------------------------------ miniatura
_MINI = {}


def miniatura(pid, paleta=None, fundo=None, tam=200, t=3.0):
    tam = max(64, min(400, int(tam)))
    chave = (pid, paleta, fundo, tam, t)
    if chave in _MINI:
        return _MINI[chave]
    nome, est, fun = resolver(pid)
    if est is None:   # miniatura de um FUNDO: mostra o fundo com uma mandala discreta
        est = dict(E.ESTILOS_MAP.get("Estrelas Concentricas", E.ESTILOS[3][1]))
        est["glow"] = 4
    if fun is None and fundo:
        try:
            _, _, fun = resolver(fundo)
        except Exception:
            fun = E.FUNDOS_MAP.get(fundo)
    pal = E.PALETAS.get(paleta) if paleta else None
    im = E.montar_quadro(t, tam, tam, pal, est, fun)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=84)
    if len(_MINI) > 600:
        _MINI.clear()
    _MINI[chave] = b.getvalue()
    return _MINI[chave]


# ------------------------------------------------------------ gerador
def _extras(rng, c, forca=1.0, base=None):
    """matiz/tempo/fase: o que mais muda o visual sem trocar a familia."""
    base = base or {}
    c["matiz"] = int(round((float(base.get("matiz", 0)) + rng.uniform(-180, 180) * forca) % 360))
    c["tempo"] = round(max(0.4, min(2.0, float(base.get("tempo", 1.0)) * (1 + rng.uniform(-0.6, 0.6) * forca))), 2)
    c["fase"] = round(rng.uniform(0, 30), 2)
    return c


def _sortear_estilo(rng, fam=None):
    fam = fam or rng.choice(FAMILIAS)
    cfg = dict(kind="param", fam=fam, layers=rng.randint(12, 26), glow=rng.randint(5, 11))
    if fam == "ring":
        cfg.update(elem=rng.choice(ELEM_RING), spk=rng.choice([8, 10, 12, 14, 16, 18, 24, 30]),
                   inner=round(rng.uniform(0.55, 0.9), 2), warm=rng.random() < 0.5)
    elif fam == "orbit":
        cfg.update(elem=rng.choice(ELEM_ORBIT))
    else:
        cfg.update(elem=NOVOS[fam], spk=rng.choice([6, 8, 12, 16, 20, 24, 28]))
    return _extras(rng, cfg)


def _variar_estilo(rng, base, forca=0.35):
    c = dict(base)
    if c.get("receita"):
        # 07/12 (manual tecnico): estilo com receita 3D varia pelas estrategias do manual, com semente propria
        c["semente"] = rng.randint(1, 10 ** 6)
        c["estrategias"] = rng.sample([4, 5, 9, 10, 11, 12, 13], 1 + int(rng.random() < forca))
        c["intensidade"] = round(0.05 + 0.3 * forca * rng.random(), 3)
        c["detalhe"] = round(rng.uniform(0.75, 1.2), 2)
        return c
    if c.get("kind") != "param":
        return _sortear_estilo(rng)
    for k in ("layers", "spk", "inner", "glow"):
        if k in c or (k == "spk" and c.get("fam") != "orbit"):
            a, b = FAIXAS[k]
            v = float(c.get(k, (a + b) / 2))
            c[k] = _limpa(v + rng.gauss(0, (b - a) * forca * 0.5), k, FAIXAS)
    if c.get("fam") == "ring" and rng.random() < forca:
        c["elem"] = rng.choice(ELEM_RING)
    if c.get("fam") == "ring" and rng.random() < forca * 0.6:
        c["warm"] = not c.get("warm", False)
    if c.get("fam") == "orbit" and rng.random() < forca * 0.8:
        c["elem"] = rng.choice(ELEM_ORBIT)
    return _extras(rng, c, forca, base)


def _cruzar_estilo(rng, a, b):
    if a.get("kind") != "param" and b.get("kind") != "param":
        return _sortear_estilo(rng)
    if a.get("kind") != "param":
        a = b
    if b.get("kind") != "param":
        b = a
    pai = a if rng.random() < 0.5 else b
    c = dict(kind="param", fam=pai["fam"], elem=pai["elem"])
    for k in ("layers", "spk", "inner", "glow", "warm"):
        va, vb = a.get(k), b.get(k)
        if va is None and vb is None:
            continue
        if k == "warm":
            c[k] = rng.choice([x for x in (va, vb) if x is not None])
            continue
        va = vb if va is None else va
        vb = va if vb is None else vb
        m = rng.uniform(0.25, 0.75)
        c[k] = _limpa(va * m + vb * (1 - m), k, FAIXAS)
    return _extras(rng, c, 0.5, rng.choice([a, b]))


def _variar_fundo(rng, base, forca=0.35):
    c = dict(base or E.FUNDOS[rng.randrange(len(E.FUNDOS))][1])
    for k, (a, b) in FAIXAS_FUNDO.items():
        if k in c and isinstance(c[k], (int, float)) and not isinstance(c[k], bool):
            c[k] = _limpa(float(c[k]) + rng.gauss(0, (b - a) * forca * 0.4), k, FAIXAS_FUNDO)
    if rng.random() < forca * 0.5:
        c["kind"] = rng.choice(["linhas", "linhas", "pontos", "fita", "malha", "raios"])
        if c["kind"] == "pontos":
            c["alpha"] = max(c.get("alpha", 0.4), 0.35)
        elif c.get("alpha", 0.1) > 0.2:
            c["alpha"] = 0.1
    return c


def _nome(rng, cfg):
    return f"{NOME_FAM.get(cfg.get('fam'), 'Padrão')} {rng.choice(ADJ)} {rng.randint(10, 99)}"


def gerar(base_id=None, modo="variar", n=8, outro_id=None, variar_fundo=False, fundo_id=None, forca=0.35, semente=None):
    """Gera n padroes novos. Devolve [{id, nome, estilo_cfg, fundo_cfg}]."""
    rng = random.Random(semente if semente is not None else time.time_ns())
    n = max(1, min(16, int(n)))
    forca = max(0.05, min(1.0, float(forca)))
    base_est, base_fun = None, None
    if base_id:
        _, base_est, base_fun = resolver(base_id)
    if fundo_id and base_fun is None:
        try:
            _, _, base_fun = resolver(fundo_id)
        except Exception:
            base_fun = None
    outro_est = None
    if modo == "cruzar":
        if not outro_id:
            raise ValueError("Escolha o segundo padrão para cruzar.")
        _, outro_est, outro_fun = resolver(outro_id)
    out = []
    for _ in range(n):
        if modo == "aleatorio" or base_est is None:
            est = _sortear_estilo(rng)
        elif modo == "cruzar":
            est = _cruzar_estilo(rng, base_est, outro_est)
        else:
            est = _variar_estilo(rng, base_est, forca)
        fun = _variar_fundo(rng, base_fun, forca) if variar_fundo or modo == "aleatorio" else (dict(base_fun) if base_fun else None)
        pid = "g:" + _id(est, fun)
        g = dict(id=pid, nome=_nome(rng, est), estilo_cfg=est, fundo_cfg=fun)
        GERADOS[pid] = g
        out.append(g)
    if len(GERADOS) > 400:
        for k in list(GERADOS)[:200]:
            GERADOS.pop(k, None)
    return out


def salvar(pid, nome=None, paleta=None):
    n0, est, fun = resolver(pid)
    nome = (str(nome or "").strip() or n0)[:60]
    lista = ler_salvos()
    sid = "s:" + _id(est, fun)
    lista = [x for x in lista if x.get("id") != sid]
    lista.append(dict(id=sid, nome=nome, estilo_cfg=est, fundo_cfg=fun, paleta=paleta or "",
                      criado=time.strftime("%Y-%m-%d %H:%M")))
    _gravar_salvos(lista[-300:])
    return dict(id=sid, nome=nome)


def apagar(pid):
    lista = ler_salvos()
    nova = [x for x in lista if x.get("id") != pid]
    if len(nova) == len(lista):
        raise ValueError("padrão salvo não encontrado")
    _gravar_salvos(nova)
    return True


def config_para_sessao(pid):
    """Campos que a sessao guarda ao escolher um padrao."""
    nome, est, fun = resolver(pid)
    if pid.startswith("e:"):
        return dict(estilo=nome, estilo_cfg=None, estilo_nome=nome)
    if pid.startswith("f:"):
        return dict(fundo=nome, fundo_cfg=None)
    d = dict(estilo_cfg=est, estilo_nome=nome)
    if fun:
        d["fundo_cfg"] = fun
    return d
