# -*- coding: utf-8 -*-
"""RODADA 3 das vozes (Claude, 18/11/2026) - corrige o que a rodada 2 mostrou (notas do doug em FEEDBACK_DOUG_RODADA2.json):
  - so as vozes com nota >= 0,85 na rodada 2 (8 vozes: 5 femininas, 3 masculinas);
  - "calma" (pior ajuste, 0,54) saiu; "expressiva" (melhor, 0,83) e "natural" ficaram;
  - PAUSAS de gente: a voz humana de referencia pausa ~1,5 s entre frases e a nossa so 0,45 s -> aqui cada frase e
    falada separada e a pausa entre elas e de 1,3 s (variantes "pausada");
  - sem ler a pontuacao ("ponto"): cada frase vai SEM a pontuacao final para o XTTS;
  - cada audio e conferido pelo leitor (faster-whisper): se faltar palavra ou aparecer "ponto", refaz (ate 3 vezes).
Mesma frase da rodada 2, para comparar. Roda com o Python do Orfeu (coqui-tts). Placa de video se tiver memoria; senao processador."""
import json, os, re, sys, time
import numpy as np

SAIDA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"E:\ORFEU_TRABALHO\TESTES_QUALIDADE")
MODELO = r"E:\MODELOS_AI\coqui\tts\tts_models--multilingual--multi-dataset--xtts_v2"
FRASE = ("Deixe os seus olhos se fecharem devagar... e respire fundo. A cada respiração, o seu corpo afunda um pouco mais. "
         "Leve a atenção para o centro do peito, onde uma luz verde se abre, suave. Você está seguro, aqui e agora.")
VOZES = [("Tammy Grit", "feminina"), ("Aaron Dreschner", "masculina"), ("Asya Anara", "feminina"), ("Zofija Kendrick", "feminina"),
         ("Baldur Sanjin", "masculina"), ("Nova Hogarth", "feminina"), ("Narelle Moon", "feminina"), ("Luis Moray", "masculina")]
AJUSTES = [  # rotulo, velocidade, temperatura, pausa entre frases (s)
    ("expressiva", 1.00, 0.85, 0.45),
    ("expressiva_pausada", 1.00, 0.85, 1.30),
    ("natural_pausada", 1.00, 0.65, 1.30),
]
SR = 24000


def frases(t):
    partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\.\.\.\s*", t) if p.strip()]
    return [re.sub(r"[.!?;:,]+$", "", p).strip() for p in partes]


def main():
    import torch
    from TTS.api import TTS
    import soundfile as sf
    import aud_base as A
    livre = 0
    if torch.cuda.is_available():
        livre = torch.cuda.mem_get_info()[0] / 2 ** 30
    dev = "cuda" if livre >= 3.0 else "cpu"
    print("aparelho:", dev, "memoria livre na placa", round(livre, 1), "GB", flush=True)
    tts = TTS(model_path=MODELO, config_path=os.path.join(MODELO, "config.json")).to(dev)
    itens_arq = os.path.join(SAIDA, "itens.json")
    itens = json.load(open(itens_arq, encoding="utf-8")) if os.path.exists(itens_arq) else []
    feitos = {i["arquivo"] for i in itens}
    n = 0
    for voz, genero in VOZES:
        for rot, vel, temp, pausa in AJUSTES:
            n += 1
            arq = f"voz3_{n:03d}.wav"
            if arq in feitos:
                continue
            melhor = None
            for tentativa in range(3):
                pedacos = []
                for f in frases(FRASE):
                    wav = tts.tts(text=f, speaker=voz, language="pt", speed=vel, temperature=temp + 0.03 * tentativa,
                                  repetition_penalty=5.0, top_p=0.85)
                    pedacos.append(np.asarray(wav, dtype=np.float32))
                    pedacos.append(np.zeros(int(pausa * SR), np.float32))
                audio = np.concatenate(pedacos[:-1])
                audio = audio / (np.abs(audio).max() + 1e-9) * 0.89
                cam = os.path.join(SAIDA, arq)
                sf.write(cam, audio, SR)
                ouviu = A.transcrever(cam, "pt")
                rec = A.recall_palavras(FRASE, ouviu)
                ponto = bool(re.search(r"\bponto\b", ouviu.lower()))
                cand = {"recall": round(rec, 3), "ponto": ponto, "ouviu": ouviu, "tentativas": tentativa + 1}
                if melhor is None or (not ponto and rec > melhor["recall"]):
                    melhor = cand
                    os.replace(cam, cam + ".melhor")
                if rec >= 0.97 and not ponto:
                    break
            os.replace(os.path.join(SAIDA, arq) + ".melhor", os.path.join(SAIDA, arq))
            itens.append({"n": n, "voz": voz, "genero": genero, "ajuste": rot, "velocidade": vel, "temperatura": temp,
                          "pausa_s": pausa, "arquivo": arq, "leitor_ouviu": melhor["ouviu"], "palavras_ok": melhor["recall"],
                          "falou_ponto": melhor["ponto"], "tentativas": melhor["tentativas"],
                          "duracao_s": round(sf.info(os.path.join(SAIDA, arq)).duration, 1)})
            json.dump(itens, open(itens_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(n, voz, rot, "palavras", melhor["recall"], "ponto", melhor["ponto"], flush=True)
    pagina(itens)
    open(os.path.join(SAIDA, "FIM.txt"), "w").write(time.strftime("%Y-%m-%d %H:%M"))
    print("FIM", len(itens), flush=True)


def pagina(itens):
    cards = []
    for it in sorted(itens, key=lambda x: x["n"]):
        cards.append(f'''<div class="card"><h3>{it["n"]:03d} · {it["voz"]} <span>({it["genero"]}, {it["ajuste"].replace("_", " ")})</span></h3>
<audio controls preload="none" src="{it["arquivo"]}"></audio>
<p class="med">pausa entre frases {it["pausa_s"]} s · palavras certas {round(100 * it["palavras_ok"])}% · {"⚠ leu 'ponto'" if it["falou_ponto"] else "sem 'ponto'"}</p>
<div class="notas">{"".join(f'<label><input type="radio" name="n{it["n"]}" value="{v}" data-n="{it["n"]}"> {t}</label>' for v, t in (("1.0", "melhor"), ("0.75", "boa"), ("0.4", "mais ou menos"), ("0.0", "ruim")))}</div>
<textarea data-c="{it["n"]}" placeholder="comentário (o que errou, o que gostou)"></textarea></div>''')
    html = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Vozes - rodada 3</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f1ec;color:#2f2a26;margin:0;padding:16px;font-size:17px}}
.grade{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}}
.card{{background:#fffdf9;border:1px solid #e3dccf;border-radius:12px;padding:10px 12px}} h3{{margin:2px 0 6px;font-size:17px}} h3 span{{font-weight:normal;color:#7a6b60;font-size:15px}}
audio{{width:100%}} .med{{font-size:14px;color:#6b5f55;margin:6px 0}} .notas label{{margin-right:10px;font-size:15px}} textarea{{width:100%;min-height:40px;font-size:15px}}
#barra{{position:sticky;top:0;background:#f4f1ec;padding:8px 0;border-bottom:1px solid #e3dccf;z-index:2}} button{{font-size:16px;padding:8px 14px;border-radius:8px;border:1px solid #bfb3a3;background:#fff;cursor:pointer}}
#saida{{width:100%;min-height:80px;font-size:13px}}</style></head><body>
<h1>Vozes · rodada 3 ({len(itens)} áudios)</h1>
<p><b>O que mudou depois das suas notas da rodada 2:</b> só as 8 vozes com nota 0,85 ou mais; saiu o ajuste "calma" (o pior); ficaram "expressiva" (o melhor) e "natural";
duas variantes novas <b>com pausa de gente</b> entre as frases (1,3 s; antes era 0,45 s); cada frase vai sem pontuação, para não ler "ponto"; cada áudio foi conferido e refeito se faltou palavra.
Mesma frase da rodada 2, para comparar.</p>
<div id="barra"><button onclick="salvar()">💾 Salvar minhas notas (arquivo em Downloads)</button> <button onclick="copiar()">📋 Copiar</button> <span id="ok"></span>
<textarea id="saida" readonly placeholder="aqui aparece o que você marcou (copie se o arquivo não salvar)"></textarea></div>
<div class="grade">{"".join(cards)}</div>
<script>
function notas(){{const o={{}};document.querySelectorAll('input[type=radio]:checked').forEach(e=>{{o[e.dataset.n]=o[e.dataset.n]||{{}};o[e.dataset.n].nota=e.value;}});
 document.querySelectorAll('textarea[data-c]').forEach(e=>{{if(e.value.trim()){{o[e.dataset.c]=o[e.dataset.c]||{{}};o[e.dataset.c].comentario=e.value;}}}});return o;}}
function atualizar(){{document.getElementById('saida').value=JSON.stringify(notas(),null,1);}}
document.addEventListener('input',atualizar);document.addEventListener('change',atualizar);
function salvar(){{atualizar();const b=new Blob([document.getElementById('saida').value],{{type:'application/json'}});const a=document.createElement('a');
 a.href=URL.createObjectURL(b);a.download='VOZES_RODADA3_NOTAS.json';document.body.appendChild(a);a.click();document.getElementById('ok').textContent='salvo: VOZES_RODADA3_NOTAS.json em Downloads';}}
function copiar(){{atualizar();const t=document.getElementById('saida');t.select();try{{document.execCommand('copy');document.getElementById('ok').textContent='copiado';}}catch(e){{}}}}
</script></body></html>'''
    open(os.path.join(SAIDA, "OUVIR_VOZES_3.html"), "w", encoding="utf-8").write(html)


if __name__ == "__main__":
    main()
