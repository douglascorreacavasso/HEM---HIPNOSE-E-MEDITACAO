'use strict';
const fs=require('node:fs');const path=require('node:path');
async function testar(app){
 let n=0;const check=(ok,msg)=>{n++;if(!ok)throw Error(msg||"assertion "+n);};
 const a=app.indexOf("let AV = {"),z=app.indexOf("// ------------------------------------------------------------------ PLAYER",a);
 if(a<0||z<=a)throw Error("Avaliação ausente");
 const src=app.slice(a,z);
 function env(){
  const nodes=new Map(),pending=[],stars=[],toasts=[];
  function node(){const set=new Set();return {value:"",textContent:"",disabled:false,dataset:{},classList:{add:x=>set.add(x),remove:x=>set.delete(x),contains:x=>set.has(x),toggle:(x,b)=>b?set.add(x):set.delete(x)},setAttribute(){}};}
  for(let i=1;i<=5;i++){const b=node();b.dataset.n=String(i);stars.push(b);}
  const $=k=>{if(!nodes.has(k))nodes.set(k,node());return nodes.get(k);};
  const S={nome:"Editor",visual:{camada:"a"}};
  let seq=0;
  const deps={S,$,$$:()=>stars,window:{},crypto:{getRandomValues:a=>{const i=++seq;a[0]=i&255;a[1]=(i>>8)&255;return a;}},confirm:()=>true,blip(){},PAGINA:"painel",AO_ENTRAR:{},esc:String,toast:t=>toasts.push(t),api:(route,body)=>new Promise((resolve,reject)=>pending.push({route,body,resolve,reject}))};
  const run=new Function(...Object.keys(deps),src+"\nreturn {abrirAvaliacao,fecharAvaliacao,AV};")(...Object.values(deps));
  return {...run,$,S,stars,pending,toasts};
 }
 {const e=env(),s={nome:"Reproduzida",visual:{camada:"x"}};check(e.abrirAvaliacao(s));s.visual.camada="y";e.S.nome="Outra";check(e.$("#av-sessao").textContent==="Reproduzida");check(e.AV.sessao.visual.camada==="x");check(!e.abrirAvaliacao(e.S));e.stars[4].onclick();e.$("#av-prof").value="9";e.$("#av-coment").value="Comentário";const p=e.$("#av-enviar").onclick();check(e.pending.length===1);check(e.$("#av-enviar").disabled);check(!e.fecharAvaliacao());check(await e.$("#av-enviar").onclick()===false);check(e.pending.length===1);check(e.pending[0].body.nota===5);check(e.pending[0].body.profundidade===9);check(e.pending[0].body.sessao.nome==="Reproduzida");e.pending[0].resolve({});check(await p);check(e.AV.sessao===null);check(!e.$("#modal-avaliar").classList.contains("on"));check(e.$("#av-coment").value==="");}
 {const e=env();e.abrirAvaliacao(e.S);e.stars[1].onclick();e.$("#av-prof").value="3";e.$("#av-coment").value="Manter";const p=e.$("#av-enviar").onclick();e.pending[0].reject(Error("rede"));check(await p===false);check(e.$("#modal-avaliar").classList.contains("on"));check(e.AV.nota===2);check(e.$("#av-prof").value==="3");check(e.$("#av-coment").value==="Manter");check(!e.$("#av-enviar").disabled);check(e.$("#av-status").textContent.includes("Confira o histórico"));check(e.$("#av-coment").disabled);const original=JSON.stringify(e.pending[0].body);e.$("#av-coment").value="alteração simulada";const retry=e.$("#av-enviar").onclick();check(JSON.stringify(e.pending[1].body)===original);e.pending[1].resolve({reutilizada:true});check(await retry);check(e.AV.sessao===null);check(e.abrirAvaliacao(e.S));check(e.AV.nota===4);check(e.$("#av-prof").value==="5");check(e.$("#av-coment").value==="");}
 {const e=env();check(await e.$("#av-enviar").onclick()===false);check(e.pending.length===0);e.$("#ap-avaliar").onclick();check(e.AV.sessao.nome==="Editor");check(e.fecharAvaliacao());}
 {const e=env();for(let i=0;i<1000;i++){check(e.abrirAvaliacao({nome:"S"+i}));const p=e.$("#av-enviar").onclick();check(e.pending[i].body.sessao.nome==="S"+i);check(/^[0-9a-f]{32}$/.test(e.pending[i].body.id_avaliacao));if(i)check(e.pending[i].body.id_avaliacao!==e.pending[i-1].body.id_avaliacao);e.pending[i].resolve({});check(await p);check(e.AV.sessao===null);}}
 return n;
}
testar(fs.readFileSync(path.join(__dirname,'../app/web/app.js'),'utf8')).then(n=>console.log('Asserções aprovadas:',n)).catch(e=>{console.error(e);process.exitCode=1;});
