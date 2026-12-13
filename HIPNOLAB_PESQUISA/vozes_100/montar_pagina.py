# -*- coding: utf-8 -*-
"""Monta OUVIR_VOZES.html com todas as variações geradas (lê *_itens.json). Claude, 15/11/2026."""
import glob, json, os, html

AQUI = os.path.dirname(os.path.abspath(__file__))
itens = []
for f in sorted(glob.glob(os.path.join(AQUI, "*_itens.json"))):
    itens += [i for i in json.load(open(f, encoding="utf-8")) if os.path.exists(os.path.join(AQUI, i["arquivo"]))]
for k, i in enumerate(itens, 1):
    i["id"] = k
linhas = "\n".join(
    f'<div class="c" data-id="{i["id"]}"><div class="t"><b>#{i["id"]}</b> <span>{html.escape(i["voz"])}</span>'
    f'<em>{html.escape(i["ajuste"])}</em><small>{html.escape(i["motor"])}</small></div>'
    f'<audio controls preload="none" src="{html.escape(i["arquivo"])}"></audio>'
    f'<div class="b"><button data-n="1">👍</button><button data-n="2">❤️ melhor</button><button data-n="-1">👎</button></div><textarea class="nota" placeholder="anotação…"></textarea></div>'
    for i in itens)
pag = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ouvir vozes</title><style>
:root{--f:#0f0c16;--p:#1a1424;--l:#33284a;--t:#ece6f5;--s:#a99cbf;--o:#e3c47e}
body{margin:0;background:var(--f);color:var(--t);font:15px system-ui,sans-serif;padding:16px}
h1{font-family:Georgia,serif;color:var(--o);font-weight:normal;margin:0 0 4px}
p{color:var(--s);margin:4px 0 14px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.c{background:var(--p);border:1px solid var(--l);border-radius:10px;padding:10px}
.c.v1{border-color:#6fbf8e}.c.v2{border-color:var(--o);box-shadow:0 0 0 2px #e3c47e55}.c.v-1{opacity:.45}
.t{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.t span{color:var(--o)}.t em{color:var(--s);font-size:13px}.t small{color:#776a8c;font-size:11px;width:100%}
audio{width:100%;margin:6px 0}.nota{width:100%;margin-top:6px;min-height:38px;background:#120e1a;color:var(--t);border:1px solid var(--l);border-radius:7px;padding:6px;font:13px system-ui;resize:vertical}.b{display:flex;gap:6px}
button{background:#251d33;color:var(--t);border:1px solid var(--l);border-radius:7px;padding:4px 10px;cursor:pointer}
.barra{position:sticky;top:0;background:var(--f);padding:8px 0 10px;z-index:2;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#res{flex:1;color:var(--s);font-size:13px}
</style></head><body>
<h1>Ouvir vozes — mesma frase, várias vozes e ajustes</h1>
<p>Marque 👍 nas boas, ❤️ na melhor e 👎 nas ruins. Depois clique em <b>Copiar minhas escolhas</b> e cole na conversa com o Claude. As marcas ficam salvas neste navegador.</p>
<div class="barra"><button id="cp">Copiar minhas escolhas</button><button id="so">Mostrar só as marcadas</button><span id="res"></span></div>
<div class="g">""" + linhas + """</div>
<script>
let M={},N={};try{M=JSON.parse(localStorage.getItem("vozes_marcas")||"{}");N=JSON.parse(localStorage.getItem("vozes_notas")||"{}")}catch(e){}
document.querySelectorAll(".c").forEach(c=>{const t=c.querySelector(".nota");t.value=N[c.dataset.id]||"";t.oninput=()=>{N[c.dataset.id]=t.value;if(!t.value.trim())delete N[c.dataset.id];try{localStorage.setItem("vozes_notas",JSON.stringify(N))}catch(e){}}});
const pinta=()=>{document.querySelectorAll(".c").forEach(c=>{c.className="c"+(M[c.dataset.id]?" v"+M[c.dataset.id]:"")});
 const g=k=>Object.keys(M).filter(i=>M[i]==k).sort((a,b)=>a-b);document.getElementById("res").textContent=`melhor: ${g(2).join(", ")||"-"} · boas: ${g(1).join(", ")||"-"} · ruins: ${g(-1).length}`};
document.querySelectorAll(".b button").forEach(b=>b.onclick=()=>{const id=b.closest(".c").dataset.id,n=+b.dataset.n;M[id]=M[id]===n?0:n;if(!M[id])delete M[id];
 try{localStorage.setItem("vozes_marcas",JSON.stringify(M))}catch(e){}pinta()});
document.querySelectorAll("audio").forEach(a=>a.onplay=()=>document.querySelectorAll("audio").forEach(o=>{if(o!==a)o.pause()}));
document.getElementById("cp").onclick=()=>{const t=document.getElementById("res").textContent;const ns=Object.keys(N).sort((a,b)=>a-b).map(i=>`#${i}: ${N[i]}`).join("\\n");navigator.clipboard.writeText("Vozes: "+t+(ns?"\\nAnotações:\\n"+ns:"")).then(()=>alert("Copiado: "+t))};
let so=false;document.getElementById("so").onclick=()=>{so=!so;document.querySelectorAll(".c").forEach(c=>c.style.display=so&&!M[c.dataset.id]&&!N[c.dataset.id]?"none":"")};
pinta();
</script></body></html>"""
open(os.path.join(AQUI, "OUVIR_VOZES.html"), "w", encoding="utf-8").write(pag)
print(len(itens), "variações na página")
