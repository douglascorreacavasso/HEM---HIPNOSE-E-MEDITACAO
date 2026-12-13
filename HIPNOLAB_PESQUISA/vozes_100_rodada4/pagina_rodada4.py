# -*- coding: utf-8 -*-
"""Pagina de avaliacao da RODADA 4 (Claude, 30/11/2026).
- cada cartao mostra a voz, o tom e a FRASE (todas diferentes);
- dar play num audio PAUSA qualquer outro que esteja tocando (pedido do doug);
- filtros por tom, por genero e por voz;
- FEEDBACK PADRAO do doug (Feedbacks\\_montar\\feedback_padrao.js + feedback_shim.js): ✅/❌/🟡, etiquetas, nota,
  salva sozinho a cada marcacao e manda ao servidor de notas (Feedbacks\\_NOTAS);
- o que o doug escreve fica TAMBEM dentro do codigo da pagina (texto da caixa), entao copiar o HTML leva as notas junto.
Uso: python pagina_rodada4.py   (refaz a pagina a partir de itens.json)"""
import html, json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
MONTAR = r"C:\Users\Douglas\Downloads\Feedbacks\_montar"
ETIQUETAS = ["voz robótica", "pronúncia", "ritmo", "pausas", "volume", "chiado/ruído", "emoção", "tom não combina",
             "sussurro artificial", "frase boa", "gostei da voz", "corte/emenda"]


def pagina(itens, nome="OUVIR_VOZES_4.html"):
    tons, vozes = [], []
    for it in itens:
        if it["tom_nome"] not in tons:
            tons.append(it["tom_nome"])
        if it["voz"] not in vozes:
            vozes.append(it["voz"])
    cards = []
    for it in sorted(itens, key=lambda x: x["n"]):
        aviso = []
        if it.get("palavras_ok", 1) < 0.9:
            aviso.append(f"conferência ouviu {round(100 * it['palavras_ok'])}% das palavras")
        if it.get("falou_ponto"):
            aviso.append("⚠ leu “ponto”")
        cards.append(
            f'<div class="card" data-tom="{html.escape(it["tom_nome"])}" data-genero="{it["genero"]}" data-voz="{html.escape(it["voz"])}">'
            f'<h3>{it["n"]:03d} · {html.escape(it["voz"])} <span>({it["genero"]})</span></h3>'
            f'<p class="tom">{html.escape(it["tom_nome"])}</p>'
            f'<p class="frase">“{html.escape(it["frase"])}”</p>'
            f'<audio controls preload="none" src="{it["arquivo"]}"></audio>'
            + (f'<p class="aviso">{" · ".join(aviso)}</p>' if aviso else "") + '</div>')
    opc_tom = "".join(f'<option>{html.escape(t)}</option>' for t in tons)
    opc_voz = "".join(f'<option>{html.escape(v)}</option>' for v in vozes)
    cfg = json.dumps(dict(seletor=".card", etiquetas=ETIQUETAS, semJuntar=1), ensure_ascii=False)
    try:
        js = open(os.path.join(MONTAR, "feedback_shim.js"), encoding="utf-8").read() + "\n" + \
             open(os.path.join(MONTAR, "feedback_padrao.js"), encoding="utf-8").read()
        js = js.replace("</script", "<\\/script")
    except OSError:
        js = ""
    doc = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HIPNO·LAB — Vozes, rodada 4</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f1ec;color:#2f2a26;margin:0;padding:16px;font-size:17px}}
h1{{font-size:24px;margin:4px 0 8px}} .intro{{max-width:1100px;line-height:1.5}}
.grade{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}}
.card{{background:#fffdf9;border:1px solid #e3dccf;border-radius:12px;padding:10px 12px}}
h3{{margin:2px 0 4px;font-size:17px}} h3 span{{font-weight:normal;color:#7a6b60;font-size:15px}}
.tom{{margin:0 0 4px;color:#5b6f8a;font-weight:600;font-size:15px}} .frase{{margin:0 0 6px;font-size:16px;line-height:1.4}}
audio{{width:100%}} .aviso{{font-size:14px;color:#8a5a20;margin:4px 0}}
#barra{{position:sticky;top:0;background:#f4f1ec;padding:8px 0;border-bottom:1px solid #e3dccf;z-index:2;display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
select{{font-size:16px;padding:6px 8px;border-radius:8px;border:1px solid #cfc5b5;background:#fff}}</style></head><body>
<h1>Vozes · rodada 4 ({len(itens)} áudios, cada um com uma frase diferente)</h1>
<div class="intro"><p><b>Corrigida em 06/12 com a avaliação do beta tester Ti:</b> saíram Henriette Usha, Gilberto Mathias, Craig Gutsy e Torcull Diarmuid;
cada pedaço da fala foi gerado até 3 vezes e ficou o que a escuta automática entendeu melhor (sem palavra duplicada, sem corte no fim, como em "suave" e "peito");
a vírgula agora tem a sua respiração curta; os tons animado e de entonação definida ficaram menos forçados.</p>
<p><b>O que mudou depois das suas notas:</b> as vozes da rodada 2, cada uma em 10 tons (ASMR perto do microfone, sussurro no ouvido,
sussurrado devagar e pausado, concentrado, voz de comando, animado, triste, calma e suave, entonação mais definida e natural).
<b>Nenhuma frase se repete</b>: são 200 frases, de dormir, de acordar, de foco, de ânimo e de acolhimento. A frase antiga não aparece mais.
Cada frase foi conferida pela escuta automática (refeita se faltou palavra ou leu “ponto”), o chiado foi limpo, o volume foi igualado e as
masculinas saíram com menos variação (para tirar o toque robótico). Depois da sua escuta de 07/12, saíram o sussurro sintético (deixava o ASMR abafado e metálico) e a mudança de tom (deixava o comando duplicado, o animado “alienígena” e o triste abafado): ASMR e sussurro agora são a voz suave, baixinha e perto do microfone; o “no ouvido” toca mais de um lado (use fone).</p>
<p><b>Dar play num áudio pausa o que estiver tocando.</b> As marcações salvam sozinhas; o que você escreve fica também dentro do código da página.</p></div>
<div id="barra">tom <select id="f-tom"><option value="">todos</option>{opc_tom}</select>
gênero <select id="f-gen"><option value="">todos</option><option>feminina</option><option>masculina</option></select>
voz <select id="f-voz"><option value="">todas</option>{opc_voz}</select> <span id="qtd"></span></div>
<div class="grade">{"".join(cards)}</div>
<script>
// dar play num audio pausa todos os outros (pedido do doug, 30/11)
document.addEventListener("play", function (e) {{
  if (e.target.tagName !== "AUDIO") return;
  document.querySelectorAll("audio").forEach(function (a) {{ if (a !== e.target && !a.paused) a.pause(); }});
}}, true);
// filtros
function filtrar() {{
  var t = document.getElementById("f-tom").value, g = document.getElementById("f-gen").value, v = document.getElementById("f-voz").value, n = 0;
  document.querySelectorAll(".card").forEach(function (c) {{
    var ok = (!t || c.dataset.tom === t) && (!g || c.dataset.genero === g) && (!v || c.dataset.voz === v);
    c.style.display = ok ? "" : "none"; if (ok) n++;
  }});
  document.getElementById("qtd").textContent = n + " áudios";
}}
["f-tom", "f-gen", "f-voz"].forEach(function (id) {{ document.getElementById(id).onchange = filtrar; }}); filtrar();
// o texto escrito vai para DENTRO do codigo da pagina (copiar o HTML leva as notas)
function gravarNoHtml(a) {{ if (a && a.tagName === "TEXTAREA") a.textContent = a.value; }}
document.addEventListener("input", function (e) {{ gravarNoHtml(e.target); }}, true);
setTimeout(function () {{ document.querySelectorAll("textarea").forEach(gravarNoHtml); }}, 1500);
</script>
<!-- FBP-INICIO -->
<script>window.FBP_CFG={cfg};</script>
<script>
{js}
</script>
<!-- FBP-FIM -->
</body></html>'''
    open(os.path.join(AQUI, nome), "w", encoding="utf-8").write(doc)
    return os.path.join(AQUI, nome)


if __name__ == "__main__":
    print(pagina(json.load(open(os.path.join(AQUI, "itens.json"), encoding="utf-8"))))
