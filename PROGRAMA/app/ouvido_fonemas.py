# -*- coding: utf-8 -*-
"""
ouvido_fonemas.py - CONFERIDOR DE PRONUNCIA por fonemas (15/11).

Pedido do doug: "pronuncia perfeita, palavra por palavra" e "ouvir perfeitamente".
  - PRONUNCIA ESPERADA: espeak-ng pt-BR (vem dentro do Piper, ja no PC) transforma o
    texto em fonemas, palavra por palavra (feche = f ɛ ʃ ɪ; fiche = f i ʃ ɪ).
  - ESCUTA: o professor de teste (wav2vec2 de fonemas, ferramentas/ouvido_fonemas_worker.py,
    Python do Orfeu) ouve o audio e devolve so FONEMAS, sem dicionario - nao "corrige"
    o que ouviu como o Whisper faz.
  - COMPARACAO: alinhamento de edicao entre os fonemas esperados e os ouvidos, com custo
    menor para vogais parecidas (e/ɛ, o/ɔ, i/ɪ, u/ʊ, nasais), e cada erro atribuido a
    palavra certa. Fonemas que sobram ENTRE palavras viram "insercao" (e assim que aparece
    o "ponto" lido em voz alta).
O resultado vai para o grafo GEP (no palavra -> pronunciou certo/errado, com os fonemas
esperados e ouvidos), para o programa aprender a pronuncia pela experiencia.
"""
import os, re, sys, json, tempfile, subprocess, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(os.path.dirname(AQUI), "ferramentas", "ouvido_fonemas_worker.py")
PY_PROFESSOR = next((c for c in [os.environ.get("AUTOHIPNOSE_FONEMAS_PY", ""), r"E:\ORFEU_TRABALHO\ORFEU\venv\Scripts\python.exe"]
                     if c and os.path.exists(c)), None)
MODELO = os.environ.get("AUTOHIPNOSE_FONEMAS_MODELO", r"E:\MODELOS_AI\fonemas\wav2vec2-lv-60-espeak-cv-ft")
_SEM_JANELA = 0x08000000 if os.name == "nt" else 0
_ESPEAK = None
_VOCAB = None

# vogais e consoantes "parentes": trocar uma pela outra custa menos (sotaque, reducao)
GRUPOS = [set("eɛɪiᵻɨ"), set("oɔʊu"), set("aɐ"), {"ẽ", "ɛ̃", "ĩ"}, {"õ", "ɔ̃", "ũ", "ɐ̃ʊ̃"}, {"ɐ̃", "ã", "ɐ̃ʊ̃"},
          {"ɾ", "r", "x", "ʁ", "h", "ɹ", "ɣ"}, {"s", "z", "ʃ", "ʒ"}, {"t", "tʃ"}, {"d", "dʒ"}, {"l", "ɫ", "w", "ʎ"},
          {"ʎ", "j", "lʲ"}, {"j", "i"}, {"w", "u"}, {"n", "ŋ", "m", "ɲ"}, {"v", "b", "β"}, {"ɡ", "k", "ɣ"}]
VOGAIS = set("aeiouɐɛɔɪʊᵻ") | {"ẽ", "õ", "ĩ", "ũ", "ɐ̃", "ɛ̃", "ɔ̃", "ɐ̃ʊ̃", "ã"}


def disponivel():
    return bool(PY_PROFESSOR and os.path.exists(os.path.join(MODELO, "pytorch_model.bin")) and _espeak() is not None)


def _espeak():
    global _ESPEAK
    if _ESPEAK is None:
        try:
            from piper import espeakbridge as E
            from piper.phonemize_espeak import ESPEAK_DATA_DIR
            E.initialize(str(ESPEAK_DATA_DIR))
            E.set_voice("pt-br")
            _ESPEAK = E
        except Exception:
            _ESPEAK = False
    return _ESPEAK or None


def _vocab():
    global _VOCAB
    if _VOCAB is None:
        try:
            _VOCAB = set(json.load(open(os.path.join(MODELO, "vocab.json"), encoding="utf-8")))
        except Exception:
            _VOCAB = set("aeiouɐɛɔɪʊptkbdgfvszʃʒmnɲlʎɾrxwj")
    return _VOCAB


def tokenizar(ipa):
    """IPA do espeak -> tokens do vocabulario do professor (maior pedaco primeiro)."""
    s = unicodedata.normalize("NFC", re.sub(r"[ˈˌ\-_ːˑ]", "", ipa))
    voc = _vocab()
    out, i = [], 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        for n in (4, 3, 2, 1):
            p = s[i:i + n]
            if p in voc and p.strip():
                out.append(p)
                i += n
                break
        else:
            out.append(s[i])
            i += 1
    return out


def fonemas_esperados(texto):
    """[(palavra, ipa, tokens)] palavra por palavra (pontuacao nao e falada)."""
    E = _espeak()
    limpo = re.sub(r"\[\s*pausa[^\]]*\]", " ", str(texto)).replace("{", " ").replace("}", " ")
    pal = re.findall(r"[\wÀ-ÿ']+", limpo)
    res = []
    for w in pal:
        ipa = "".join(p for p, _, _ in E.get_phonemes(w)) if E else w
        res.append((w, ipa, tokenizar(ipa)))
    return res


def tonica(ipa, toks):
    """indice (em toks) da vogal tonica: a primeira vogal depois do ˈ do espeak."""
    if "ˈ" not in ipa:
        vs = [i for i, t in enumerate(toks) if t in VOGAIS]
        return vs[-1] if vs else -1
    antes = tokenizar(ipa.split("ˈ", 1)[0])
    for i in range(len(antes), len(toks)):
        if toks[i] in VOGAIS:
            return i
    return -1


def _custo(a, b):
    if a == b:
        return 0.0
    for g in GRUPOS:
        if a in g and b in g:
            return 0.45
    return 1.0


def alinhar(esp, ouv):
    """Levenshtein com custo por parentesco; devolve operacoes (tipo, i_esp, j_ouv)."""
    n, m = len(esp), len(ouv)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j * 0.8
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j - 1] + _custo(esp[i - 1], ouv[j - 1]), D[i - 1][j] + 1.0, D[i][j - 1] + 0.8)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and abs(D[i][j] - (D[i - 1][j - 1] + _custo(esp[i - 1], ouv[j - 1]))) < 1e-9:
            ops.append(("igual" if esp[i - 1] == ouv[j - 1] else "troca", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and abs(D[i][j] - (D[i - 1][j] + 1.0)) < 1e-9:
            ops.append(("falta", i - 1, None)); i -= 1
        else:
            ops.append(("sobra", None, j - 1)); j -= 1
    return ops[::-1]


def comparar(texto, fonemas_ouvidos):
    """fonemas_ouvidos: [[token, tempo]] do professor."""
    pal = fonemas_esperados(texto)
    esp, dono, inicio, ton = [], [], [], []
    for k, (_, ipa, toks) in enumerate(pal):
        inicio.append(len(esp))
        ton.append(tonica(ipa, toks))
        esp += toks
        dono += [k] * len(toks)
    trocas_tonica = [[] for _ in pal]
    ouv = [t.replace("ː", "") for t, _ in fonemas_ouvidos]
    tempos = [tt for _, tt in fonemas_ouvidos]
    ops = alinhar(esp, ouv)
    erros = [0.0] * len(pal)
    ouvido = [[] for _ in pal]
    trocas = [[] for _ in pal]
    insercoes, cur, ultimo = [], [], -1
    for tipo, i, j in ops:
        if tipo in ("igual", "troca"):
            k = dono[i]
            if cur:
                insercoes.append(dict(depois_de=pal[ultimo][0] if ultimo >= 0 else "(início)", fonemas="".join(cur),
                                      n=len(cur), tempo=tempos[j] if j is not None else None))
                cur = []
            ouvido[k].append(ouv[j])
            if tipo == "troca":
                erros[k] += _custo(esp[i], ouv[j])
                trocas[k].append(f"{esp[i]}→{ouv[j]}")
                if i - inicio[k] == ton[k]:
                    trocas_tonica[k].append((esp[i], ouv[j]))
            ultimo = k
        elif tipo == "falta":
            erros[dono[i]] += 1.0
            trocas[dono[i]].append(f"{esp[i]}→∅")
        else:
            # sobra no meio de uma palavra conta para ela; entre palavras vira insercao
            cur.append(ouv[j])
    if cur:
        insercoes.append(dict(depois_de=pal[ultimo][0] if ultimo >= 0 else "(início)", fonemas="".join(cur), n=len(cur)))
    palavras = []
    for k, (w, ipa, toks) in enumerate(pal):
        per = erros[k] / max(1, len(toks))
        # troca de vogal que muda a palavra: so na vogal TONICA (feche -> fiche; olho -> ulho);
        # nas atonas o sotaque brasileiro ja troca e por i ("divagar") e o por u, e isso e certo
        FECHADAS, ABERTAS = {"i", "ɪ", "ĩ", "u", "ʊ", "ũ"}, {"e", "ɛ", "ẽ", "ɛ̃", "o", "ɔ", "õ", "ɔ̃", "a", "ɐ"}
        vogal_trocada = any((e in ABERTAS and o in FECHADAS) or (e in FECHADAS and o in ABERTAS - {"a", "ɐ"})
                            for e, o in trocas_tonica[k]) and len(toks) > 2   # 'e', 'o' viram 'i', 'u' na fala: normal
        limite = 0.6 if len(toks) <= 2 else 0.34          # palavras curtas ("e", "os") variam mais na fala corrida
        palavras.append(dict(palavra=w, esperado="".join(toks), ouvido="".join(ouvido[k]), per=round(per, 2),
                             trocas=trocas[k], vogal_trocada=bool(vogal_trocada), ok=per <= limite and not (vogal_trocada and len(toks) > 2)))
    # insercoes relevantes: 3+ fonemas com vogal (ex.: "pontu" do ponto lido em voz alta)
    sobras = [x for x in insercoes if x["n"] >= 3 and any(c in VOGAIS for c in x["fonemas"])]
    for x in sobras:
        x["parece_ponto"] = bool(re.search(r"p(o|õ|ɔ|ɔ̃|ɐ̃ʊ̃|ɐ̃|ʊ|u|ũ)[nŋm]?t(ʊ|u|o|ɨ|ɪ|i)", x["fonemas"]))
    total = sum(erros) / max(1, len(esp))
    return dict(per_total=round(total, 3), palavras=palavras, insercoes=sobras,
                erradas=[p["palavra"] for p in palavras if not p["ok"]],
                falou_ponto=any(x.get("parece_ponto") for x in sobras))


def ouvir(itens):
    """itens: [{wav, texto}] -> mesma lista com 'resultado' (chama o professor uma vez para todos)."""
    if not disponivel():
        raise RuntimeError("O ouvido de fonemas não está instalado neste computador.")
    tmp = tempfile.mkdtemp(prefix="ouvido_")
    arq = os.path.join(tmp, "lote.json")
    json.dump([dict(wav=it["wav"]) for it in itens], open(arq, "w", encoding="utf-8"))
    r = subprocess.run([PY_PROFESSOR, WORKER, arq], capture_output=True, text=True, timeout=3600, creationflags=_SEM_JANELA)
    saida = json.load(open(arq, encoding="utf-8"))
    for it, s in zip(itens, saida):
        if s.get("fonemas") is not None:
            it["fonemas_ouvidos"] = "".join(t for t, _ in s["fonemas"])
            it["resultado"] = comparar(it["texto"], s["fonemas"])
        else:
            it["erro"] = s.get("erro") or (r.stderr or "")[-300:]
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return itens
