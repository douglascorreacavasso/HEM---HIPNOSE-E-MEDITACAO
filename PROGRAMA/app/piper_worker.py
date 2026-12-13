# -*- coding: utf-8 -*-
"""
piper_worker.py - roda DENTRO de um Python que tem o pacote `piper` (ex.: a venv
do Orfeu, E:\\ORFEU_TRABALHO\\ORFEU\\venv). O HIPNO·LAB chama este arquivo com um
JSON de trabalho e recebe os WAV prontos. Voz neural offline (Piper, pt-BR).

Uso: python piper_worker.py lote.json
  lote.json = {"modelo": ".../pt_BR-faber-medium.onnx",
               "itens": [{"texto": "...", "saida": "x.wav", "length_scale": 1.2}]}
Pausas no texto: "..." = 1,2 s ; [pausa N] = N s (o Piper nao entende SSML,
entao o texto e cortado nesses pontos e o silencio e colado aqui).
"""
import sys, json, re, wave, io

RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)


def pedacos(texto):
    """[(texto, silencio_depois_s), ...]"""
    out = []
    pos = 0
    marcas = []
    for m in RE_PAUSA.finditer(texto):
        marcas.append((m.start(), m.end(), float(m.group(1).replace(",", "."))))
    for m in re.finditer(r"\.\.\.|…", texto):
        marcas.append((m.start(), m.end(), 1.2))
    marcas.sort()
    for a, b, s in marcas:
        if a < pos:
            continue
        out.append((texto[pos:a], s))
        pos = b
    out.append((texto[pos:], 0.0))
    return [(t.strip(" ,;\n"), s) for t, s in out if t.strip(" ,;\n") or s > 0]


def main():
    from piper import PiperVoice, SynthesisConfig
    lote = json.load(open(sys.argv[1], encoding="utf-8"))
    voz = PiperVoice.load(lote["modelo"])
    sr = voz.config.sample_rate
    ok = 0
    for it in lote["itens"]:
        try:
            cfg = SynthesisConfig(length_scale=float(it.get("length_scale", 1.15)),
                                  noise_scale=float(lote.get("noise_scale", 0.667)),
                                  noise_w_scale=float(lote.get("noise_w_scale", 0.8)))
            pcm = bytearray()
            for tx, sil in pedacos(it["texto"]):
                if tx:
                    buf = io.BytesIO()
                    with wave.open(buf, "wb") as w:
                        voz.synthesize_wav(tx if tx[-1] in ".!?" else tx + ".", w, syn_config=cfg)
                    buf.seek(0)
                    with wave.open(buf, "rb") as r:
                        pcm += r.readframes(r.getnframes())
                if sil > 0:
                    pcm += b"\x00\x00" * int(sil * sr)
            with wave.open(it["saida"], "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
                w.writeframes(bytes(pcm))
            ok += 1
        except Exception as e:
            print("ERRO|" + it.get("saida", "?") + "|" + str(e), flush=True)
    print("OK|" + str(ok), flush=True)


if __name__ == "__main__":
    main()
