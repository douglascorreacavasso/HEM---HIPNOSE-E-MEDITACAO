# -*- coding: utf-8 -*-
"""
xtts_worker.py - voz NEURAL XTTS v2 (Coqui), offline, rodando no Python que tem o
pacote TTS (a venv do Orfeu). O modelo e carregado DIRETO da pasta (sem internet)
e so uma vez por lote. Licenca CPML gratuita (uso nao comercial), ja aceita pelo
doug (tos_agreed.txt na pasta do modelo).

Processo PESADO (GPU/RAM): respeita a trava compartilhada
  C:\\Users\\Douglas\\Downloads\\ARCH-NEURAL 3D-MNLS v3\\FORJA\\TRAVA_PROCESSO_PESADO.json
so entra quando ela nao existe, cria ao entrar e apaga ao sair.

Uso: python xtts_worker.py lote.json
  {"speaker": "Ana Florence", "velocidade": 0.85, "pasta_modelo": "...",
   "itens": [{"texto": "...", "saida": "x.wav"}]}
Pausas: "..." = 1,2 s ; [pausa N] = N s (cortadas aqui e coladas como silencio).
"""
import os, sys, json, re, time, wave, datetime

TRAVA = os.environ.get("AUTOHIPNOSE_TRAVA",
                       r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\TRAVA_PROCESSO_PESADO.json")
RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)


def pedacos(texto):
    marcas = [(m.start(), m.end(), float(m.group(1).replace(",", "."))) for m in RE_PAUSA.finditer(texto)]
    marcas += [(m.start(), m.end(), 1.2) for m in re.finditer(r"\.\.\.|…", texto)]
    # 15/11 (rodada 2 dos 100 audios): ponto, interrogacao, exclamacao, ponto e virgula e
    # dois-pontos NO MEIO da fala tambem viram corte (0,45 s). Se ficarem no texto, o XTTS
    # le em voz alta: "ponto", "ponto-i", "ponto-com" (o doug ouviu em 23 dos 100).
    marcas += [(m.start(), m.end(), 0.45) for m in re.finditer(r"(?<!\.)[.!?;:](?!\.)(?=\s|$)", texto)]
    marcas.sort()
    out, pos = [], 0
    for a, b, s in marcas:
        if a < pos:
            continue
        out.append((texto[pos:a], s)); pos = b
    out.append((texto[pos:], 0.0))
    out = [(t.strip(" ,;\n"), s) for t, s in out if t.strip(" ,;\n") or s > 0]
    # Auditoria 10/11 (Whisper): o XTTS fala "ponto" no fim de pedacos e inventa
    # som em pedacos de 1-2 palavras ("Cinco" -> "Sim, com"). Entao: tira a
    # pontuacao final e junta pedacos curtos com o seguinte (virgula = pausa curta).
    limpo = []
    for t, sil in out:
        t = t.rstrip(".!?…: ").strip()
        if limpo and limpo[-1][0] and len(limpo[-1][0].split()) < 3 and t:
            ant, _ = limpo.pop()
            limpo.append((ant + ", " + t, sil))
            continue
        limpo.append((t, sil))
    if len(limpo) >= 2 and limpo[-1][0] and len(limpo[-1][0].split()) < 3 and limpo[-2][0]:
        t, sil = limpo.pop()
        ant, _ = limpo.pop()
        limpo.append((ant + ", " + t, sil))
    return limpo


def pegar_trava(espera_max):
    """Espera a trava sumir e cria a nossa de forma ATOMICA (revisao 15/11: dois
    processos esperando ao mesmo tempo nao entram juntos)."""
    t0 = time.time()
    os.makedirs(os.path.dirname(TRAVA), exist_ok=True)
    while True:
        try:
            fd = os.open(TRAVA, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if time.time() - t0 > espera_max:
                return False
            time.sleep(2 + (os.getpid() % 7) * 0.3)
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"dono": "HIPNO-LAB (voz XTTS)", "desde": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       "o_que": "XTTS v2 sintetizando frases de inducao"}, f, ensure_ascii=False)
        return True


def main():
    lote = json.load(open(sys.argv[1], encoding="utf-8"))
    if not pegar_trava(float(lote.get("espera_trava", 600))):
        print("TRAVA|outro processo pesado esta rodando", flush=True)
        return
    try:
        import numpy as np, soundfile as sf
        pasta = lote.get("pasta_modelo") or r"E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2"
        os.environ.setdefault("TTS_HOME", os.path.dirname(os.path.dirname(pasta)))
        from TTS.api import TTS
        import torch
        disp = "cuda" if torch.cuda.is_available() else "cpu"
        tts = TTS(model_path=pasta, config_path=os.path.join(pasta, "config.json")).to(disp)
        spk = lote.get("speaker", "Ana Florence")
        vel = float(lote.get("velocidade", 0.85))
        ok = 0
        tmp = os.path.join(os.path.dirname(lote["itens"][0]["saida"]) if lote["itens"] else ".", "_xtts_seg.wav")
        for it in lote["itens"]:
            try:
                blocos, sr = [], 24000
                for tx, sil in pedacos(it["texto"]):
                    if tx:
                        tts.tts_to_file(text=tx, speaker=it.get("speaker", spk), language="pt", file_path=tmp, speed=float(it.get("velocidade", vel)),
                                        temperature=float(it.get("temperatura", lote.get("temperatura", 0.65))),
                                        repetition_penalty=float(lote.get("repeticao", 5.0)), top_p=float(lote.get("top_p", 0.85)))
                        y, sr = sf.read(tmp)
                        y = y if y.ndim == 1 else y.mean(1)
                        # corta "alucinacao" (repeticao no fim de textos curtos)
                        letras = len([c for c in tx if c.isalnum()])
                        lim = int((0.16 * letras / max(0.5, vel) + 1.0) * sr)
                        if len(y) > lim:
                            y = y[:lim]; y[-int(0.03 * sr):] *= np.linspace(1, 0, int(0.03 * sr))
                        blocos.append(y)
                    if sil > 0:
                        blocos.append(np.zeros(int(sil * sr)))
                z = np.concatenate(blocos) if blocos else np.zeros(sr // 2)
                pcm = (np.clip(z, -1, 1) * 32767).astype(np.int16)
                with wave.open(it["saida"], "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
                ok += 1
                print("FEITO|" + str(ok), flush=True)
            except Exception as e:
                print("ERRO|" + it.get("saida", "?") + "|" + str(e)[:300], flush=True)
        try:
            os.remove(tmp)
        except Exception:
            pass
        print("OK|" + str(ok), flush=True)
    finally:
        try:
            os.remove(TRAVA)
        except Exception:
            pass


if __name__ == "__main__":
    main()
