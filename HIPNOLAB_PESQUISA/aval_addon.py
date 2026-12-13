# -*- coding: utf-8 -*-
"""Coloca nas paginas de avaliacao (galerias de vozes) o que o doug pediu (18/11/2026):
 1) AS NOTAS NAO SE PERDEM: tudo o que e marcado ou escrito fica salvo sozinho no navegador (volta ao reabrir), e o botao
    "📄 Salvar pagina com as notas" grava uma COPIA DO PROPRIO HTML com as notas dentro (o tester manda esse arquivo de
    volta e o doug abre e ve tudo, em qualquer PC). Continua o 💾 arquivo de notas e a caixa visivel para copiar.
 2) MICROFONE (opcional): em cada comentario um botao 🎤 grava a fala; se o navegador souber, ja escreve o texto ditado
    na caixa; o audio gravado fica embaixo do comentario e vai junto na pagina salva.
Uso: python aval_addon.py pagina1.html [pagina2.html ...]  (refaz sem duplicar)"""
import re
import sys

MARCA_INI = "<!-- AVAL_ADDON_INICIO -->"
MARCA_FIM = "<!-- AVAL_ADDON_FIM -->"

ADDON = MARCA_INI + r'''
<style>
#aval-barra{position:fixed;right:12px;bottom:12px;z-index:99;background:#fffdf9;border:1px solid #d9cfc0;border-radius:12px;padding:8px 10px;
 box-shadow:0 2px 10px rgba(0,0,0,.12);font:15px Segoe UI,Arial,sans-serif;max-width:340px}
#aval-barra button{font-size:15px;padding:6px 10px;border-radius:8px;border:1px solid #bfb3a3;background:#fff;cursor:pointer;margin:2px}
#aval-barra .info{font-size:13px;color:#6b5f55;margin-top:4px}
.aval-mic{font-size:15px;padding:4px 9px;border-radius:8px;border:1px solid #bfb3a3;background:#fff;cursor:pointer;margin:4px 0}
.aval-mic.gravando{background:#f6d5cf;border-color:#c4776a}
.aval-voz audio{width:100%;height:32px;margin-top:4px}
</style>
<div id="aval-barra"><b>Suas notas</b> <span id="aval-estado">salvas neste navegador</span><br>
 <button onclick="AVAL.salvarPagina()" title="Grava uma cópia desta página COM as suas notas e gravações dentro. É esse arquivo que você manda de volta.">📄 Salvar página com as notas</button>
 <button onclick="AVAL.limpar()" title="Apaga as notas guardadas neste navegador">🧹</button>
 <div class="info">🎤 em cada comentário: fale a sua opinião (opcional). O arquivo salvo vai para a pasta Downloads.</div></div>
<script>
const AVAL=(function(){
 const CH='aval:'+location.pathname;
 const campos=()=>[...document.querySelectorAll('textarea,select,input[type=radio],input[type=checkbox],input[type=number],input[type=text]')]
   .filter(e=>!e.closest('#aval-barra')&&e.id!=='saida'&&!e.readOnly);
 const chave=(e,i)=>e.type==='radio'?('r:'+e.name+':'+e.value):('c:'+i);
 let vozes={};
 function guardar(){const o={};campos().forEach((e,i)=>{const k=chave(e,i);
   if(e.type==='radio'||e.type==='checkbox')o[k]=e.checked;else o[k]=e.value;});
   try{localStorage.setItem(CH,JSON.stringify({campos:o,vozes}));document.getElementById('aval-estado').textContent='salvas neste navegador ✓ '+new Date().toLocaleTimeString();}
   catch(err){document.getElementById('aval-estado').textContent='não deu para guardar no navegador: use 📄 Salvar página';}}
 function restaurar(){let d=null;try{d=JSON.parse(localStorage.getItem(CH)||'null');}catch(e){}
   if(!d)return; vozes=d.vozes||{};
   campos().forEach((e,i)=>{const k=chave(e,i);if(!(k in d.campos))return;
     if(e.type==='radio'||e.type==='checkbox')e.checked=!!d.campos[k];else if(!e.value)e.value=d.campos[k];});
   for(const id in vozes)mostrarVoz(id,vozes[id]);
   document.querySelectorAll('textarea,select,input').forEach(e=>e.dispatchEvent(new Event('change',{bubbles:true})));}
 function mostrarVoz(id,url){const box=document.querySelector('[data-aval-voz="'+id+'"]');if(!box)return;
   box.innerHTML='<audio controls src="'+url+'"></audio>';}
 function microfones(){const tas=[...document.querySelectorAll('textarea')].filter(t=>!t.closest('#aval-barra')&&t.id!=='saida'&&!t.readOnly);
   tas.forEach((t,i)=>{if(t.dataset.avalMic)return;t.dataset.avalMic=i;
     const b=document.createElement('button');b.type='button';b.className='aval-mic';b.textContent='🎤 falar';
     const box=document.createElement('div');box.className='aval-voz';box.dataset.avalVoz=i;
     t.after(b,box);b.onclick=()=>gravar(t,b,i);});}
 let rec=null,dit=null;
 async function gravar(t,b,i){
   if(rec&&rec.state==='recording'){rec.stop();if(dit)try{dit.stop();}catch(e){}return;}
   let fluxo;try{fluxo=await navigator.mediaDevices.getUserMedia({audio:true});}
   catch(e){alert('O navegador não deixou usar o microfone ('+e.name+'). Você pode escrever normalmente.');return;}
   const pedacos=[];rec=new MediaRecorder(fluxo);rec.ondataavailable=ev=>pedacos.push(ev.data);
   rec.onstop=()=>{fluxo.getTracks().forEach(x=>x.stop());b.classList.remove('gravando');b.textContent='🎤 falar';
     const blob=new Blob(pedacos,{type:rec.mimeType||'audio/webm'});const fr=new FileReader();
     fr.onload=()=>{vozes[i]=fr.result;mostrarVoz(i,fr.result);guardar();};fr.readAsDataURL(blob);};
   rec.start();b.classList.add('gravando');b.textContent='⏹ parar';
   const SR=window.SpeechRecognition||window.webkitSpeechRecognition;   // ditado: so se o navegador souber
   if(SR){try{dit=new SR();dit.lang='pt-BR';dit.continuous=true;dit.interimResults=false;
     dit.onresult=ev=>{for(let k=ev.resultIndex;k<ev.results.length;k++)if(ev.results[k].isFinal){
       t.value=(t.value?t.value+' ':'')+ev.results[k][0].transcript.trim();t.dispatchEvent(new Event('input',{bubbles:true}));}};
     dit.start();}catch(e){dit=null;}}}
 function salvarPagina(){guardar();
   const copia=document.documentElement.cloneNode(true);
   const orig=campos(),cop=[...copia.querySelectorAll('textarea,select,input[type=radio],input[type=checkbox],input[type=number],input[type=text]')]
     .filter(e=>!e.closest('#aval-barra')&&e.id!=='saida'&&!e.readOnly);
   cop.forEach((e,i)=>{const o=orig[i];if(!o)return;
     if(e.tagName==='TEXTAREA')e.textContent=o.value;
     else if(e.tagName==='SELECT'){[...e.options].forEach((op,j)=>{if(j===o.selectedIndex)op.setAttribute('selected','');else op.removeAttribute('selected');});}
     else if(e.type==='radio'||e.type==='checkbox'){if(o.checked)e.setAttribute('checked','');else e.removeAttribute('checked');}
     else e.setAttribute('value',o.value);});
   const s=copia.querySelector('#saida');if(s&&document.getElementById('saida'))s.textContent=document.getElementById('saida').value;
   const html='<!doctype html>\n'+copia.outerHTML;
   const nome=(location.pathname.split('/').pop()||'pagina.html').replace(/(_COM_NOTAS)?\.html?$/i,'')+'_COM_NOTAS.html';
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([html],{type:'text/html'}));a.download=nome;document.body.appendChild(a);a.click();
   document.getElementById('aval-estado').textContent='salvo: '+nome+' (pasta Downloads)';}
 function limpar(){if(confirm('Apagar as notas guardadas neste navegador? (o que já está na página continua)')){localStorage.removeItem(CH);vozes={};document.getElementById('aval-estado').textContent='apagadas do navegador';}}
 document.addEventListener('input',guardar);document.addEventListener('change',e=>{if(e.isTrusted)guardar();});
 window.addEventListener('load',()=>{microfones();restaurar();});
 if(document.readyState!=='loading'){microfones();restaurar();}
 return {salvarPagina,limpar};})();
</script>
''' + MARCA_FIM


def aplicar(caminho):
    s = open(caminho, encoding="utf-8").read()
    s = re.sub(re.escape(MARCA_INI) + r".*?" + re.escape(MARCA_FIM), "", s, flags=re.S)
    i = s.lower().rfind("</body>")
    s = (s[:i] + ADDON + "\n" + s[i:]) if i >= 0 else (s + ADDON)
    open(caminho, "w", encoding="utf-8").write(s)
    print("ok:", caminho)


if __name__ == "__main__":
    for c in sys.argv[1:]:
        aplicar(c)
