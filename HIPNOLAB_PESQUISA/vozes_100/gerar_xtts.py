# -*- coding: utf-8 -*-
"""100 variações de voz feminina (XTTS v2, a mesma base do Orfeu e do HIPNO-LAB) - Claude, 15/11/2026.
Mesma frase (~15 s) em 20 vozes x 5 ajustes (velocidade x temperatura), para o doug ouvir e escolher.
Roda com o Python do Orfeu (tem coqui-tts + CUDA). Não mexe em nada do Orfeu nem do HIPNO-LAB."""
import json, os, sys, time
import torch
from TTS.api import TTS

SAIDA = os.path.dirname(os.path.abspath(__file__))
MODELO = r"E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2"
FRASE = ("Feche os olhos devagar, e respire fundo. Sinta o seu corpo ficando leve, cada vez mais leve. "
         "Uma luz dourada desce sobre você, e tudo o que pesa vai embora. Você está seguro, aqui, agora.")
FEMININAS = ["Ana Florence", "Claribel Dervla", "Daisy Studious", "Gracie Wise", "Tammie Ema", "Alison Dietlinde",
             "Annmarie Nele", "Asya Anara", "Brenda Stern", "Gitta Nikolina", "Henriette Usha", "Sofia Hellen",
             "Tammy Grit", "Tanja Adelina", "Vjollca Johnnie", "Nova Hogarth", "Maja Ruoho", "Uta Obando",
             "Lidiya Szekeres", "Chandra MacFarland", "Szofi Granger", "Camilla Holmström", "Lilya Stainthorpe",
             "Zofija Kendrick", "Narelle Moon", "Barbora MacLean", "Alexandra Hisakawa", "Alma María", "Rosemary Okafor"]
AJUSTES = [  # (rótulo, velocidade, temperatura)
    ("natural", 1.00, 0.65),
    ("natural_expressiva", 1.00, 0.85),
    ("calma", 0.92, 0.70),
    ("lenta", 0.85, 0.70),
    ("bem_lenta_como_hipnolab", 0.78, 0.75),
]

dev = "cuda" if torch.cuda.is_available() else "cpu"
tts = TTS(model_path=MODELO, config_path=os.path.join(MODELO, "config.json")).to(dev)
disp = set(tts.synthesizer.tts_model.speaker_manager.speakers.keys())
vozes = [v for v in FEMININAS if v in disp][:20]
print("vozes:", len(vozes), vozes, flush=True)
itens, n = [], 0
for v in vozes:
    for rot, vel, temp in AJUSTES:
        n += 1
        arq = f"xtts_{n:03d}.wav"
        if not os.path.exists(os.path.join(SAIDA, arq)):
            t = time.time()
            tts.tts_to_file(text=FRASE, speaker=v, language="pt", file_path=os.path.join(SAIDA, arq), speed=vel,
                            temperature=temp, repetition_penalty=5.0, top_p=0.85)
            print(n, v, rot, round(time.time() - t, 1), "s", flush=True)
        itens.append({"n": n, "motor": "XTTS v2 (base do Orfeu/HIPNO-LAB)", "voz": v, "ajuste": rot,
                      "velocidade": vel, "temperatura": temp, "arquivo": arq})
json.dump(itens, open(os.path.join(SAIDA, "xtts_itens.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FIM", len(itens), flush=True)
