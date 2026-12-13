# -*- coding: utf-8 -*-
"""
banco_falas.py - BANCO DE FALAS VERIFICADAS (ferramenta de desenvolvimento).

Pedido do doug 10/11: a voz "nao pode errar" nenhuma palavra. Este script grava
cada frase dos roteiros com uma voz neural (XTTS), confere cada gravacao com o
Whisper (transcreve e compara palavra por palavra) e REGRAVA as que sairem
erradas (o XTTS varia a cada gravacao) ate passar ou acabar as tentativas.

As gravacoes aprovadas vao para <programa>/dados/falas_verificadas/, com o mesmo
nome que o motor usa no cache; o programa usa essas falas antes de gravar de novo.

Uso (Python do HIPNO-LAB):
  python ferramentas\\banco_falas.py --voz xtts_ana --rodadas 4
Precisa de um Python com faster-whisper (padrao: a .venv do NERAEL, so leitura).
"""
import os, sys, json, re, time, shutil, hashlib, subprocess, unicodedata, argparse, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(AQUI), "app")
sys.path.insert(0, APP)
import tts_voz as T, roteiros_inducao as RI, chakras as CH  # noqa: E402

RAIZ = os.environ.get("AUTOHIPNOSE_RAIZ") or os.path.dirname(AQUI)
BANCO = os.path.join(RAIZ, "dados", "falas_verificadas")
WHISPER_PY = os.environ.get("AUTOHIPNOSE_WHISPER_PY", r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe")

TRANSCREVER = r'''
import json, sys
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
itens = json.load(open(sys.argv[1], encoding="utf-8"))
for it in itens:
    s, _ = m.transcribe(it["wav"], language="pt", beam_size=5, temperature=0)
    it["ouvido"] = " ".join(x.text for x in s).strip()
json.dump(itens, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
'''

NUM = {"um": "1", "dois": "2", "tres": "3", "quatro": "4", "cinco": "5", "seis": "6", "sete": "7", "oito": "8", "nove": "9", "dez": "10"}


def palavras(t):
    t = re.sub(r"\[\s*pausa[^\]]*\]", " ", t, flags=re.I)
    t = unicodedata.normalize("NFD", t.lower())
    return [NUM.get(w, w) for w in re.findall(r"[a-z]+", "".join(c for c in t if unicodedata.category(c) != "Mn"))]


def erradas(texto, ouvido):
    b = palavras(ouvido) + re.findall(r"\d+", ouvido)
    err = [w for w in palavras(texto) if w not in b and len(w) > 2]
    # 15/11: o XTTS lendo a pontuacao ("ponto") e palavra A MAIS - tambem reprova
    if "ponto" in palavras(ouvido) and "ponto" not in palavras(texto):
        err.append("(leu o ponto)")
    return err


def chave(texto, modelo, velocidade, volume=0.9, tom=0):
    # IGUAL a exportar_video._sintetizar_frases
    return hashlib.sha1(json.dumps([texto, modelo, int(velocidade), round(float(volume), 3), tom]).encode()).hexdigest()[:16]


def frases_dos_roteiros():
    lista = []
    # 07/12: as sessoes de exemplo que vem com o programa primeiro (o doug abre elas antes de tudo)
    import glob
    for arq in sorted(glob.glob(os.path.join(RAIZ, "sessoes", "EXEMPLO*.json"))):
        try:
            for fr in json.load(open(arq, encoding="utf-8")).get("frases", []):
                lista.append((fr["texto"], 100))
        except Exception:
            pass
    for t in RI.TEMAS:
        for a in RI.APROFUNDAMENTOS:
            for f in ("despertar", "dormir"):
                for fr in RI.roteiro_inducao("", f, t, a):
                    lista.append((fr["texto"], 100))   # 15/11: ritmo padrao 100
    for fr in CH.roteiro_meditacao_cantada():
        lista.append((fr["texto"], 100))
    vistos, out = set(), []
    for tx, v in lista:
        if (tx, v) not in vistos:
            vistos.add((tx, v)); out.append((tx, v))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voz", default="xtts_ana")
    ap.add_argument("--rodadas", type=int, default=4)
    a = ap.parse_args()
    if a.voz not in T.PERFIS:
        sys.exit(f"voz {a.voz} nao existe neste computador")
    pasta = os.path.join(BANCO, a.voz); os.makedirs(pasta, exist_ok=True)
    indice_arq = os.path.join(pasta, "indice.json")
    indice = json.load(open(indice_arq, encoding="utf-8")) if os.path.exists(indice_arq) else {}
    pendentes = [(tx, v) for tx, v in frases_dos_roteiros() if indice.get(chave(tx, a.voz, v), {}).get("ok") is not True]
    print(f"{len(pendentes)} frases para gravar/conferir com {a.voz}", flush=True)
    tmp = tempfile.mkdtemp(prefix="banco_falas_")
    for rodada in range(1, a.rodadas + 1):
        if not pendentes:
            break
        t0 = time.time()
        por_vel = {}
        for tx, v in pendentes:
            por_vel.setdefault(v, []).append(tx)
        gravados = []
        for v, textos in por_vel.items():
            itens = [(tx, os.path.join(tmp, f"r{rodada}_{v}_{i:03d}.wav")) for i, tx in enumerate(textos)]
            wavs = T._lote_xtts(itens, a.voz, v, espera_trava=6 * 3600) if T.PERFIS[a.voz].get("motor") == "xtts" \
                else T.sintetizar_lote(textos, a.voz, v, 0.9, tmp)
            gravados += [dict(texto=tx, vel=v, wav=w) for tx, w in zip(textos, wavs) if w]
        arq = os.path.join(tmp, f"conferir_{rodada}.json")
        json.dump(gravados, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
        script = os.path.join(tmp, "transcrever.py")
        open(script, "w", encoding="utf-8").write(TRANSCREVER)
        subprocess.run([WHISPER_PY, script, arq], capture_output=True)
        conferidos = json.load(open(arq, encoding="utf-8"))
        novos_pend = []
        for it in conferidos:
            err = erradas(it["texto"], it.get("ouvido", ""))
            k = chave(it["texto"], a.voz, it["vel"])
            if not err:
                shutil.copy2(it["wav"], os.path.join(pasta, k + ".wav"))
                indice[k] = dict(texto=it["texto"], vel=it["vel"], ok=True, ouvido=it["ouvido"], rodada=rodada)
            else:
                indice[k] = dict(texto=it["texto"], vel=it["vel"], ok=False, ouvido=it.get("ouvido", ""), erradas=err, rodada=rodada)
                novos_pend.append((it["texto"], it["vel"]))
        pendentes = novos_pend
        json.dump(indice, open(indice_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"rodada {rodada}: aprovadas {len(conferidos) - len(novos_pend)}, a regravar {len(novos_pend)} ({time.time() - t0:.0f} s)", flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(1 for v in indice.values() if v.get("ok"))
    print(f"BANCO {a.voz}: {ok} aprovadas de {len(indice)}; sem aprovar: {[v['texto'][:50] for v in indice.values() if not v.get('ok')]}", flush=True)


if __name__ == "__main__":
    main()
