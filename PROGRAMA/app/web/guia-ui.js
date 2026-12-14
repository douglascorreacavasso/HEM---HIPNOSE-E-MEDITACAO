'use strict';
(function(){
const $=id=>document.getElementById(id);
let alvo=null, anterior=null;
const panel=$("guia-painel");
function limpar(){if(alvo){alvo.classList.remove("guia-destaque");alvo=null;}}
const guia=HEMGuia.createGuide({
 busy:()=>PL.on||cicloSB.estado()!=="idle"||$("modal-avaliar").classList.contains("on"),
 navigate:pg=>ir(pg,true),
 clear:limpar,
 highlight:(id,scroll)=>{
   limpar();
   const el=$(id);
   if(!el||!el.getClientRects().length)return;
   alvo=el;el.classList.add("guia-destaque");
   if(scroll)el.scrollIntoView({block:"center",inline:"nearest",behavior:"auto"});
 },
 restoreFocus:()=>{if(anterior&&anterior.isConnected)anterior.focus();anterior=null;},
 render:(step,index,total)=>{
   panel.hidden=!step;
   if(!step)return;
   $("guia-titulo").textContent=step.title;
   $("guia-texto").textContent=step.description;
   $("guia-progresso").textContent=(index+1)+" de "+total;
   $("guia-barra").max=total;$("guia-barra").value=index+1;
   $("guia-voltar").disabled=index===0;
   $("guia-avancar").textContent=index===total-1?"Concluir":"Avançar →";
 }
});
window.HEMTutorial=guia;
$("guia-abrir").addEventListener("click",()=>{
 if(guia.current()){ $("guia-fechar").focus();return;}
 anterior=document.activeElement;
 if(guia.open())$("guia-fechar").focus();
 else {anterior=null;toast("Encerre a reprodução, teste ou avaliação antes de abrir o guia.","erro");}
});
$("guia-voltar").addEventListener("click",()=>guia.move(-1));
$("guia-avancar").addEventListener("click",()=>{if(guia.index()===HEMGuia.steps.length-1)guia.close();else guia.move(1);});
$("guia-mostrar").addEventListener("click",()=>guia.go());
$("guia-fechar").addEventListener("click",()=>guia.close());
document.addEventListener("keydown",e=>{
 if(e.key==="Escape"&&guia.current()){e.preventDefault();e.stopImmediatePropagation();guia.close();}
},true);
window.addEventListener("pagehide",()=>guia.close(false));
})();
