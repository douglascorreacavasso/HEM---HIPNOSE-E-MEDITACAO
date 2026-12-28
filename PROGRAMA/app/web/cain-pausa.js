"use strict";
(()=>{const $p=id=>document.getElementById(id), el=(tag,text,cls)=>{const x=document.createElement(tag);if(text)x.textContent=text;if(cls)x.className=cls;return x;};
async function post(path,data){const x=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-HEM-Action":"cain-text"},body:JSON.stringify(data)});const y=await x.json();if(!x.ok||y.erro)throw Error(y.erro||"Erro no roteiro");return y;}
const gen=$p("cain-pa-gen"),status=$p("cain-pa-status"),results=$p("cain-pa-results");
if(!gen)return;
gen.onclick=async()=>{gen.disabled=true;results.replaceChildren();status.textContent="Montando alternativas...";
try{const response=await post("/api/cain/pausa",{goal:$p("cain-pa-goal").value,seconds:Number($p("cain-pa-secs").value),n:3});
status.textContent=response.variants.length+" roteiros · duração planejada, não efeito clínico";
for(const v of response.variants){const card=el("div","","painel mt");card.append(el("h4",v.source+" · "+v.duration+" s"));
for(const s of v.steps)card.append(el("p",s.seconds+" s · "+s.text));
if(v.id){const yes=el("button","Gostei do roteiro","bt mini"),no=el("button","Não gostei","bt mini"),save=el("button","Guardar roteiro textual","bt");
for(const [btn,useful] of [[yes,true],[no,false]])btn.onclick=async()=>{yes.disabled=no.disabled=true;try{await post("/api/cain/pausa/feedback",{id:v.id,useful});status.textContent="Preferência textual salva no CAIN separado."}catch(e){status.textContent=e.message;yes.disabled=no.disabled=false}};
save.onclick=async()=>{save.disabled=true;try{const r=await post("/api/cain/pausa/guardar",{id:v.id});status.textContent="Roteiro textual guardado: "+r.arquivo}catch(e){status.textContent=e.message;save.disabled=false}};card.append(yes,no,save)}
results.append(card)}
}catch(e){status.textContent=e.message}finally{gen.disabled=false}};
})();
