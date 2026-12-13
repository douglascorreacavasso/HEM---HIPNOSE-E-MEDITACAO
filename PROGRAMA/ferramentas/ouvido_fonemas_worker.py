# -*- coding: utf-8 -*-
"""
ouvido_fonemas_worker.py - PROFESSOR de teste do ouvido de fonemas (15/11).

Roda no Python do Orfeu (tem transformers + torch). Usa o modelo livre
facebook/wav2vec2-lv-60-espeak-cv-ft (baixado com autorizacao do doug em
E:/MODELOS_AI/fonemas, so como professor de teste): ouve o audio e devolve a
sequencia de FONEMAS (simbolos do espeak) com o tempo de cada um. Nao conhece
palavras nem dicionario, entao NAO "corrige" para a palavra certa como o Whisper:
se a voz disse "fiche", ele ouve [f i ʃ ...].
Uso: python ouvido_fonemas_worker.py lote.json   (lote: [{"wav": ...}], grava "fonemas")
"""
import json, sys, os
import numpy as np

MODELO = os.environ.get("AUTOHIPNOSE_FONEMAS_MODELO", r"E:\MODELOS_AI\fonemas\wav2vec2-lv-60-espeak-cv-ft")


def main():
    import torch, soundfile as sf
    from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
    torch.set_num_threads(4)
    # sem o tokenizer (ele exige o pacote phonemizer, que nao precisamos: so decodificamos)
    proc = Wav2Vec2FeatureExtractor.from_pretrained(MODELO)
    mod = Wav2Vec2ForCTC.from_pretrained(MODELO).eval()
    voc = json.load(open(os.path.join(MODELO, "vocab.json"), encoding="utf-8"))
    inv = {v: k for k, v in voc.items()}
    pad = voc.get("<pad>", 0)
    itens = json.load(open(sys.argv[1], encoding="utf-8"))
    for it in itens:
        try:
            y, sr = sf.read(it["wav"], dtype="float32", always_2d=True)
            y = y.mean(1)
            if sr != 16000:
                import librosa
                y = librosa.resample(y, orig_sr=sr, target_sr=16000)
            seq, passo = [], 0.02
            bloco = 16000 * 25
            for i0 in range(0, len(y), bloco):
                pedaco = y[i0:i0 + bloco]
                if len(pedaco) < 1600:
                    continue
                x = proc(pedaco, sampling_rate=16000, return_tensors="pt").input_values
                with torch.no_grad():
                    lg = mod(x).logits[0]
                ids = lg.argmax(-1).tolist()
                t0 = i0 / 16000.0
                ant = None
                for k, t in enumerate(ids):
                    if t != ant and t != pad and not inv.get(t, "").startswith("<"):
                        seq.append([inv.get(t, "?"), round(t0 + k * passo, 2)])
                    ant = t
            it["fonemas"] = seq
        except Exception as e:
            it["erro"] = repr(e)[:300]
    json.dump(itens, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
