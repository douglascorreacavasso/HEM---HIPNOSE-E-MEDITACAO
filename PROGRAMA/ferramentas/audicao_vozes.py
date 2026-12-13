# -*- coding: utf-8 -*-
"""
audicao_vozes.py - AUDICAO das vozes neurais (XTTS) para escolher (15/11):
  - feminina suave (hoje: Ana Florence)
  - masculina grave (hoje: Damien Black)
  - masculina SUAVE (nova, pedido do doug: "pode ter opcao masculina suave tambem")
Grava o mesmo texto de inducao em varias vozes (um lote so, respeitando a trava de
processo pesado), confere cada gravacao no Whisper (palavras trocadas) e mede a voz
(tom, brilho, graves/agudos, ritmo). Saida: pasta com os WAV + resultado.json.
Uso: python ferramentas/audicao_vozes.py <pasta_saida>
"""
import os, sys, json, time, subprocess, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
sys.path.insert(0, AQUI)
import tts_voz as T            # noqa: E402
import analise_vozes as A      # noqa: E402
import banco_falas as B        # noqa: E402

CANDIDATAS = {
    "feminina": ["Ana Florence", "Claribel Dervla", "Sofia Hellen", "Alma María", "Gracie Wise", "Daisy Studious"],
    "masculina": ["Damien Black", "Gilberto Mathias", "Luis Moray", "Marcos Rudaski", "Dionisio Schuyler",
                  "Aaron Dreschner", "Craig Gutsy", "Viktor Menelaos"],
}
TEXTOS = [
    "Encontre uma posição confortável, e permita que o corpo seja todo apoiado.",
    "A cada respiração, você vai mais fundo, mais tranquilo, e mais em paz.",
    "Leve a atenção para o centro do peito, e perceba uma luz verde, suave, se abrindo devagar.",
]


def main(saida):
    os.makedirs(saida, exist_ok=True)
    itens, meta = [], []
    for gen, nomes in CANDIDATAS.items():
        for spk in nomes:
            for k, tx in enumerate(TEXTOS):
                cam = os.path.join(saida, f"{spk.replace(' ', '_')}_{k}.wav")
                itens.append(dict(texto=T._pronuncia(tx), saida=cam, speaker=spk, velocidade=0.78))
                meta.append(dict(genero=gen, speaker=spk, k=k, texto=tx, wav=cam))
    lote = dict(speaker="Ana Florence", velocidade=0.78, pasta_modelo=T.XTTS_PASTA, espera_trava=8 * 3600, itens=itens)
    arq = os.path.join(saida, "_lote.json")
    json.dump(lote, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
    t0 = time.time()
    print("gravando", len(itens), "falas (espera a trava se outro processo pesado estiver rodando)...", flush=True)
    r = subprocess.run([T.XTTS_PY, T._XTTS_WORKER, arq], capture_output=True, text=True, timeout=10 * 3600)
    print((r.stdout or "")[-500:], (r.stderr or "")[-500:], flush=True)
    feitos = [m for m in meta if os.path.exists(m["wav"])]
    print(f"{len(feitos)} de {len(meta)} gravadas em {time.time() - t0:.0f} s", flush=True)
    # Whisper confere as palavras
    tmp = tempfile.mkdtemp(prefix="audicao_")
    scr = os.path.join(tmp, "t.py"); open(scr, "w", encoding="utf-8").write(B.TRANSCREVER)
    lst = os.path.join(tmp, "l.json"); json.dump([dict(wav=m["wav"]) for m in feitos], open(lst, "w", encoding="utf-8"))
    subprocess.run([B.WHISPER_PY, scr, lst], capture_output=True, timeout=3 * 3600)
    ouvidos = {x["wav"]: x.get("ouvido", "") for x in json.load(open(lst, encoding="utf-8"))}
    res = {}
    for m in feitos:
        e = res.setdefault(m["speaker"], dict(genero=m["genero"], erros=[], medidas=[]))
        err = B.erradas(m["texto"], ouvidos.get(m["wav"], ""))
        if err:
            e["erros"].append(dict(k=m["k"], erradas=err, ouvido=ouvidos.get(m["wav"], "")))
        x = A.decodificar(m["wav"])
        med = A.analisar_audio(x)
        med["ppm"] = round(len(m["texto"].split()) / max(0.5, len(x) / A.SR * (1 - med.get("proporcao_silencio", 0))) * 60, 1)
        e["medidas"].append(med)
    for spk, e in res.items():
        ms = e.pop("medidas")
        e["media"] = {k: round(sum(m[k] for m in ms) / len(ms), 1) for k in ms[0]} if ms else {}
        e["n_erros"] = len(e["erros"])
    json.dump(res, open(os.path.join(saida, "resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for spk, e in sorted(res.items(), key=lambda kv: (kv[1]["genero"], kv[1]["n_erros"])):
        print(e["genero"], spk, "erros:", e["n_erros"], e["media"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
