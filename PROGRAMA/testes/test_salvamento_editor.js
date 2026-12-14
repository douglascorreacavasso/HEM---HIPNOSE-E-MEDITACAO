'use strict';
const fs=require('node:fs');
const path=require('node:path');
async function testar(app){
 let n=0;
 const check=(ok,msg)=>{n++;if(!ok)throw Error(msg||"assertion "+n);};
 const trecho=(a,b)=>{const i=app.indexOf(a),j=app.indexOf(b,i);if(i<0||j<=i)throw Error("Trecho ausente: "+a);return app.slice(i,j);};
 const src=[trecho("let S = null;","let STATUS = {};"),trecho("let rascunhoTimer = null;","// ------------------------------------------------------------------ duracao"),trecho("function aplicarSessao(","$(\"#bt-salvar\").onclick = salvar;")].join("\n");
 function ambiente(){
   let next=0;const timers=new Map(),pending=[],store={},button={disabled:false};
   const deps={CAT:null,PAGINA:"painel",AO_ENTRAR:{},document:{title:""},
     $:id=>id==="#bt-salvar"?button:{style:{}},LS:{gravar:(k,v)=>{store[k]=JSON.parse(JSON.stringify(v));}},
     setTimeout:fn=>{timers.set(++next,fn);return next;},clearTimeout:id=>timers.delete(id),
     lerBinds(){},atualizarChips(){},temMandala:()=>false,agendarPrevia(){},esc:String,toast(){},
     api:(route,body)=>new Promise((resolve,reject)=>pending.push({body,resolve,reject}))};
   const code=src+"\nreturn {aplicarSessao,salvar,gravarRascunhoAgora,editar:nome=>{S.nome=nome;sessaoRevisao++;SUJO=true;rascunho();},editarSemMarca:nome=>{S.nome=nome;},state:()=>({S,ARQ,SUJO,salvandoSessao})};";
   return {...new Function(...Object.keys(deps),code)(...Object.values(deps)),timers,pending,store,button};
 }
 const resposta=(arquivo,nome)=>({arquivo,sessao:{nome,voz:{},frequencia:{},visual:{},mandala:{},mixer:{}}});
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);e.editar("B");const p=e.salvar();check(e.button.disabled);check(e.pending.length===1);check(await e.salvar()===false);check(e.pending.length===1);e.pending[0].resolve(resposta("b.hipnose.json","B"));check(await p);check(!e.button.disabled);check(!e.state().SUJO);check(e.store.rascunho===null);check(e.timers.size===0);}
 {const e=ambiente();e.aplicarSessao({nome:"A"},"a.hipnose.json",true);const p=e.salvar();e.editar("B");check(e.pending[0].body.sessao.nome==="A");e.pending[0].resolve(resposta("renomeado.hipnose.json","A"));check(await p);check(e.state().S.nome==="B");check(e.state().SUJO);check(e.store.rascunho.S.nome==="B");check(e.store.rascunho.ARQ==="renomeado.hipnose.json");const p2=e.salvar();check(e.pending[1].body.arquivo==="renomeado.hipnose.json");e.pending[1].resolve(resposta("b.hipnose.json","B"));check(await p2);check(!e.state().SUJO);}
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);const p=e.salvar();e.aplicarSessao({nome:"Outra"},"outra.hipnose.json",true);e.editar("Outra editada");e.pending[0].resolve(resposta("a.hipnose.json","A"));check(await p);check(e.state().S.nome==="Outra editada");check(e.state().ARQ==="outra.hipnose.json");check(e.state().SUJO);check(e.store.arquivo==="outra.hipnose.json");e.gravarRascunhoAgora();check(e.store.rascunho.S.nome==="Outra editada");}
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);const p=e.salvar();e.editar("B");e.pending[0].reject(Error("disco"));check(await p===false);check(!e.button.disabled);check(e.state().SUJO);check(e.store.rascunho.S.nome==="B");check(e.state().ARQ===null);}
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);const p=e.salvar();e.pending[0].resolve({arquivo:"x",sessao:null});check(await p===false);check(e.state().S.nome==="A");check(e.state().ARQ===null);}
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);e.editar("B");const old=[...e.timers.values()][0];e.aplicarSessao({nome:"C"},"c",false);check(e.store.rascunho===null);old();check(e.store.rascunho===null);check(e.timers.size===0);e.editar("D");e.gravarRascunhoAgora();check(e.store.rascunho.S.nome==="D");check(e.timers.size===0);}
 {const e=ambiente();e.aplicarSessao({nome:"A"},null,true);const p=e.salvar();e.editarSemMarca("B");e.pending[0].resolve(resposta("a","A"));check(await p);check(e.state().S.nome==="B");check(e.state().SUJO);}
 {const e=ambiente();for(let i=0;i<1000;i++){e.aplicarSessao({nome:"A"+i},null,true);const p=e.salvar();e.editar("B"+i);e.pending[i].resolve(resposta("a"+i,"A"+i));check(await p);check(e.state().S.nome==="B"+i);check(e.store.rascunho.S.nome==="B"+i);check(!e.state().salvandoSessao);}}
 return n;
}
testar(fs.readFileSync(path.join(__dirname,'../app/web/app.js'),'utf8')).then(n=>console.log('Asserções aprovadas:',n)).catch(e=>{console.error(e);process.exitCode=1;});
