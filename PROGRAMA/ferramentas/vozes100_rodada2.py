# -*- coding: utf-8 -*-
"""
vozes100_rodada2.py - SEGUNDA RODADA de 100 vozes para o doug ouvir (15/11).

O que mudou pelo feedback dele na rodada 1 (FEEDBACK_DOUG_15NOV.json):
  - metade MASCULINA (10 vozes) e metade feminina (as 5 mais aprovadas + 5 nunca ouvidas);
  - gerada pelo mesmo caminho do HIPNO-LAB (app/xtts_worker.py): frase por frase, sem a
    pontuacao final -> o XTTS para de falar "ponto", "ponto-i", "ponto-com";
  - ajustes perto do natural (o natural teve media 0,71; os lentos 0,34-0,38);
  - cada audio passa pelo Whisper (escuta automatica) e mostra na pagina as palavras que
    ele nao reconheceu;
  - a pagina tem o campo de ANOTACAO em cada audio, e o "Copiar" leva as anotacoes juntas.
Saida: E:/HIPNOLAB_PESQUISA/vozes_100_rodada2/ (OUVIR_VOZES_2.html + wav + itens.json).
Respeita a trava de processo pesado (espera a GPU ficar livre).
"""
import os, sys, json, time, subprocess, tempfile, html

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "app"))
sys.path.insert(0, AQUI)
import tts_voz as T          # noqa: E402
import banco_falas as B      # noqa: E402

SAIDA = r"E:\HIPNOLAB_PESQUISA\vozes_100_rodada2"
TEXTO = ("Deixe os seus olhos se fecharem devagar... e respire fundo. A cada respiração, o seu corpo afunda "
         "um pouco mais. Leve a atenção para o centro do peito, onde uma luz verde se abre, suave. "
         "Você está seguro, aqui e agora.")
FEMININAS = ["Nova Hogarth", "Henriette Usha", "Asya Anara", "Chandra MacFarland", "Tammy Grit",
             "Szofi Granger", "Camilla Holmström", "Lilya Stainthorpe", "Zofija Kendrick", "Narelle Moon"]
MASCULINAS = ["Damien Black", "Viktor Menelaos", "Gilberto Mathias", "Luis Moray", "Dionisio Schuyler",
              "Marcos Rudaski", "Aaron Dreschner", "Craig Gutsy", "Torcull Diarmuid", "Baldur Sanjin"]
AJUSTES = [  # rotulo, velocidade, temperatura, texto
    ("natural", 1.00, 0.65, TEXTO),
    ("natural_quente", 0.97, 0.55, TEXTO),
    ("expressiva", 1.00, 0.80, TEXTO),
    ("calma", 0.93, 0.65, TEXTO),
    ("pausada", 1.00, 0.65, TEXTO.replace(", ", "... ").replace(". ", "... [pausa 1.2] ")),
]


def gerar():
    os.makedirs(SAIDA, exist_ok=True)
    itens, lote = [], []
    n = 0
    for gen, vozes in (("feminina", FEMININAS), ("masculina", MASCULINAS)):
        for v in vozes:
            for rot, vel, temp, tx in AJUSTES:
                n += 1
                arq = os.path.join(SAIDA, f"voz2_{n:03d}.wav")
                itens.append(dict(n=n, genero=gen, voz=v, ajuste=rot, velocidade=vel, temperatura=temp, arquivo=os.path.basename(arq)))
                if not os.path.exists(arq):
                    lote.append(dict(texto=T._pronuncia(tx), saida=arq, speaker=v, velocidade=vel, temperatura=temp))
    json.dump(itens, open(os.path.join(SAIDA, "itens.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if lote:
        arq = os.path.join(SAIDA, "_lote.json")
        json.dump(dict(speaker="Nova Hogarth", velocidade=1.0, pasta_modelo=T.XTTS_PASTA, espera_trava=10 * 3600,
                       temperatura=0.65, repeticao=5.0, top_p=0.85, itens=lote), open(arq, "w", encoding="utf-8"), ensure_ascii=False)
        print("gravando", len(lote), "audios (espera a trava de GPU)...", flush=True)
        r = subprocess.run([T.XTTS_PY, T._XTTS_WORKER, arq], capture_output=True, text=True, timeout=12 * 3600)
        print((r.stdout or "")[-400:], (r.stderr or "")[-400:], flush=True)
    return itens


def escutar(itens):
    """Whisper medium confere cada audio: palavras do texto que ele nao ouviu."""
    tmp = tempfile.mkdtemp(prefix="vozes2_")
    scr = os.path.join(tmp, "t.py")
    open(scr, "w", encoding="utf-8").write(B.TRANSCREVER)
    lst = os.path.join(tmp, "l.json")
    ok = [it for it in itens if os.path.exists(os.path.join(SAIDA, it["arquivo"]))]
    json.dump([dict(wav=os.path.join(SAIDA, it["arquivo"])) for it in ok], open(lst, "w", encoding="utf-8"))
    subprocess.run([B.WHISPER_PY, scr, lst], capture_output=True, timeout=4 * 3600)
    ouv = {os.path.basename(x["wav"]): x.get("ouvido", "") for x in json.load(open(lst, encoding="utf-8"))}
    for it in itens:
        o = ouv.get(it["arquivo"])
        if o is None:
            continue
        it["whisper_ouviu"] = o
        it["palavras_nao_ouvidas"] = B.erradas(TEXTO, o)
        it["falou_ponto"] = " ponto" in (" " + o.lower())
    # ouvido de fonemas (professor wav2vec2 + espeak): sobras como o "ponto" e vogal tonica trocada
    try:
        import ouvido_fonemas as OF
        if OF.disponivel():
            lote = [dict(wav=os.path.join(SAIDA, it["arquivo"]), texto=TEXTO, n=it["n"]) for it in ok]
            OF.ouvir(lote)
            por_n = {x["n"]: x for x in lote}
            for it in itens:
                r = (por_n.get(it["n"]) or {}).get("resultado")
                if r:
                    it["fonemas_erro_pct"] = round(r["per_total"] * 100)
                    it["fonemas_sobras"] = [x["fonemas"] for x in r["insercoes"]]
                    it["fonemas_vogal_trocada"] = [p["palavra"] for p in r["palavras"] if p.get("vogal_trocada")]
                    it["falou_ponto"] = it.get("falou_ponto") or r["falou_ponto"]
    except Exception as e:
        print("ouvido de fonemas falhou:", e, flush=True)
    json.dump(itens, open(os.path.join(SAIDA, "itens.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return itens


def pagina(itens, nome="OUVIR_VOZES_2.html"):
    cards = []
    for it in itens:
        if not os.path.exists(os.path.join(SAIDA, it["arquivo"])):
            continue
        aviso = ""
        if it.get("palavras_nao_ouvidas"):
            aviso = '<div class="w">escuta automática não reconheceu: ' + html.escape(", ".join(it["palavras_nao_ouvidas"])) + "</div>"
        if it.get("falou_ponto"):
            aviso += '<div class="w">escuta automática ouviu "ponto"</div>'
        if it.get("fonemas_vogal_trocada"):
            aviso += '<div class="w">vogal forte trocada em: ' + html.escape(", ".join(it["fonemas_vogal_trocada"])) + '</div>'
        cards.append(
            f'<div class="c {it["genero"]}" data-id="{it["n"]}"><div class="t"><b>#{it["n"]}</b> <span>{html.escape(it["voz"])}</span>'
            f'<em>{it["ajuste"]}</em><small>{it["genero"]} · vel {it["velocidade"]} · temp {it["temperatura"]}</small></div>'
            f'<audio controls preload="none" src="{it["arquivo"]}"></audio>{aviso}'
            f'<div class="b"><button data-n="1">👍 boa</button><button data-n="2">❤️ melhor</button><button data-n="-1">👎 ruim</button></div>'
            f'<label class="lb">✎ o que você achou deste áudio</label><textarea class="nota" placeholder="ex.: natural, calma, erra tal palavra, robótica no fim..."></textarea></div>')
    doc = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HIPNO·LAB — Vozes, rodada 2</title><style>
:root{--f:#0b0716;--c:#171027;--t:#ece9ff;--s:#a7a3d6;--l:#3a2d5c;--ci:#2ef2ff;--mg:#ff3ec9}
body{margin:0;background:var(--f);color:var(--t);font:15px system-ui,Segoe UI,sans-serif}main{max-width:1200px;margin:auto;padding:18px}
h1{margin:4px 0;background:linear-gradient(90deg,var(--ci),var(--mg));-webkit-background-clip:text;color:transparent}p{color:var(--s)}
.barra{position:sticky;top:0;background:var(--f);padding:10px 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center;z-index:2;border-bottom:1px solid var(--l)}
button{background:#211735;color:var(--t);border:1px solid var(--l);border-radius:9px;padding:7px 11px;cursor:pointer}button.on{border-color:var(--ci);box-shadow:0 0 10px #2ef2ff66}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px;margin-top:12px}
.c{background:var(--c);border:1px solid var(--l);border-radius:12px;padding:10px}.c.masculina{border-left:4px solid #8b5cf6}.c.feminina{border-left:4px solid var(--mg)}
.c.m1{box-shadow:0 0 0 2px #34d399}.c.m2{box-shadow:0 0 0 2px var(--mg)}.c.m-1{opacity:.55}
.t{display:flex;gap:6px;flex-wrap:wrap;align-items:baseline}.t em{color:var(--ci);font-style:normal}.t small{color:var(--s);width:100%}
audio{width:100%;margin:6px 0}.b{display:flex;gap:6px}.w{font-size:12px;color:#ffd166;margin:2px 0}
#saida{display:none;margin-top:10px;background:#120e1a;border:1px solid var(--ci);border-radius:10px;padding:10px}
#saida textarea{width:100%;box-sizing:border-box;min-height:220px;background:#0b0716;color:var(--t);border:1px solid var(--l);border-radius:7px;font:13px ui-monospace,Consolas,monospace}
#aviso{color:#ffd166;font-size:13px}
.lb{display:block;font-size:12px;color:var(--ci);margin-top:8px}.nota{width:100%;box-sizing:border-box;min-height:52px;background:#120e1a;color:var(--t);border:1px solid var(--l);border-radius:7px;padding:6px;font:13px system-ui;resize:vertical}
</style></head><body><main>
<h1>HIPNO·LAB — Vozes, rodada 2 (femininas e masculinas)</h1>
<p>Gerada com o jeito do HIPNO·LAB (frase por frase, sem ler o “ponto”). Marque 👍 boa, ❤️ melhor ou 👎 ruim e <b>escreva o que achou</b> no campo de cada áudio.
Depois clique em <b>💾 Salvar arquivo</b> (vai para a pasta Downloads, o Claude lê de lá) e, se quiser, em <b>📋 Copiar</b> para colar na conversa.
Cada áudio sai separado: número, voz, ajuste, a sua marca e o que você escreveu. O que você escreve também fica DENTRO do código da página: se copiar o HTML inteiro ou salvar a página, as anotações vão junto.</p>
<div id="aviso"></div>
<div class="barra"><button id="sv">💾 Salvar arquivo com marcas e anotações</button><button id="cp">📋 Copiar marcas e anotações</button><button data-f="todas" class="on">todas</button>
<button data-f="feminina">só femininas</button><button data-f="masculina">só masculinas</button><button id="so">só as marcadas</button><span id="res"></span></div>
<div id="saida"><b>Tudo o que vai para o Claude (pode selecionar e copiar daqui também):</b><textarea id="txt" readonly></textarea></div>
<div class="g">""" + "\n".join(cards) + """</div></main><script>
const ROT={2:"melhor",1:"boa","-1":"ruim"};
let M={},N={};try{M=JSON.parse(localStorage.getItem("vozes2_marcas")||"{}");N=JSON.parse(localStorage.getItem("vozes2_notas")||"{}")}catch(e){}
const salvar=()=>{try{localStorage.setItem("vozes2_marcas",JSON.stringify(M));localStorage.setItem("vozes2_notas",JSON.stringify(N))}catch(e){}};
function resumo(){const g={2:[],1:[],"-1":[]};for(const k in M)g[M[k]].push(+k);for(const k in g)g[k].sort((a,b)=>a-b);
document.getElementById("res").textContent=`melhor: ${g[2].join(", ")||"—"} · boas: ${g[1].join(", ")||"—"} · ruins: ${g["-1"].join(", ")||"—"} · anotações: ${Object.keys(N).length}`;
document.querySelectorAll(".c").forEach(c=>{c.classList.remove("m1","m2","m-1");if(M[c.dataset.id])c.classList.add("m"+M[c.dataset.id])})}
// 17/11: a anotacao tambem vai PARA DENTRO DO HTML (texto da caixa + atributo no cartao), entao copiar o
// codigo da pagina, salvar a pagina ou imprimir leva junto o que foi escrito em cada audio.
const gravarNoHtml=(c,t)=>{t.textContent=t.value;if(t.value.trim())c.setAttribute("data-anotacao",t.value);else c.removeAttribute("data-anotacao");
if(M[c.dataset.id]!==undefined)c.setAttribute("data-marca",ROT[M[c.dataset.id]]);else c.removeAttribute("data-marca")};
document.querySelectorAll(".c").forEach(c=>{const t=c.querySelector(".nota");t.value=N[c.dataset.id]||"";gravarNoHtml(c,t);
t.oninput=()=>{N[c.dataset.id]=t.value;if(!t.value.trim())delete N[c.dataset.id];gravarNoHtml(c,t);salvar();resumo()};
c.querySelectorAll(".b button").forEach(b=>b.onclick=()=>{const v=+b.dataset.n;if(M[c.dataset.id]===v)delete M[c.dataset.id];else M[c.dataset.id]=v;gravarNoHtml(c,t);salvar();resumo()})});
document.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{document.querySelectorAll("[data-f]").forEach(x=>x.classList.toggle("on",x===b));
document.querySelectorAll(".c").forEach(c=>c.style.display=(b.dataset.f==="todas"||c.classList.contains(b.dataset.f))?"":"none")});
let so=false;document.getElementById("so").onclick=()=>{so=!so;document.querySelectorAll(".c").forEach(c=>c.style.display=(!so||M[c.dataset.id]||N[c.dataset.id])?"":"none")};
function dados(){const it=[];document.querySelectorAll(".c").forEach(c=>{const id=+c.dataset.id;
it.push({n:id,voz:c.querySelector(".t span").textContent,ajuste:c.querySelector(".t em").textContent,
genero:c.classList.contains("masculina")?"masculina":"feminina",marca:M[id]!==undefined?ROT[M[id]]:null,anotacao:(N[id]||"").trim()})});return it}
function texto(){const t=document.getElementById("res").textContent;
return "Vozes rodada 2 — "+t+"\\n\\n"+dados().filter(x=>x.marca||x.anotacao).map(x=>`#${x.n} ${x.voz} (${x.ajuste}, ${x.genero}) — ${x.marca||"sem marca"}${x.anotacao?"\\n   anotação: "+x.anotacao.replace(/\\n/g," / "):""}`).join("\\n")}
function mostrar(){const t=texto();const b=document.getElementById("saida");b.style.display="block";const a=document.getElementById("txt");a.value=t;return a}
document.getElementById("cp").onclick=()=>{const a=mostrar();const ok=()=>alert("Copiado: "+dados().filter(x=>x.marca).length+" marcas e "+dados().filter(x=>x.anotacao).length+" anotações, cada uma com o número do áudio.");
const velho=()=>{a.focus();a.select();try{document.execCommand("copy");ok()}catch(e){alert("Não consegui copiar sozinho: selecione o texto da caixa e copie (Ctrl+C).")}};
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(a.value).then(ok,velho)}else velho()};
document.getElementById("sv").onclick=()=>{mostrar();const d={pagina:"vozes_100_rodada2",salvo:new Date().toISOString(),resumo:document.getElementById("res").textContent,itens:dados()};
const b=new Blob([JSON.stringify(d,null,1)],{type:"application/json"});const u=URL.createObjectURL(b);const l=document.createElement("a");
l.href=u;l.download="HIPNOLAB_vozes2_anotacoes.json";document.body.appendChild(l);l.click();setTimeout(()=>{URL.revokeObjectURL(u);l.remove()},2000);
alert("Arquivo salvo na pasta Downloads: HIPNOLAB_vozes2_anotacoes.json ("+d.itens.filter(x=>x.anotacao).length+" anotações).")};
{const na=Object.keys(N).length,nm=Object.keys(M).length;document.getElementById("aviso").textContent=na||nm?`Recuperado deste navegador: ${nm} marcas e ${na} anotações.`:"Este navegador não tem marcas nem anotações salvas desta página."}
resumo();
</script></body></html>"""
    open(os.path.join(SAIDA, nome), "w", encoding="utf-8").write(doc)


if __name__ == "__main__":
    it = gerar()
    it = escutar(it)
    pagina(it)
    print("PRONTO", os.path.join(SAIDA, "OUVIR_VOZES_2.html"), flush=True)
