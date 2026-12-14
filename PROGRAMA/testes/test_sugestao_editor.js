'use strict';
const fs=require('node:fs');const path=require('node:path');
async function testar(app){
 let n=0;
 const check=(v)=>{n++;if(!v)throw Error("assertion "+n);};
 const a=app.indexOf('$("#ap-sugerir").onclick = async () => {'),z=app.indexOf('\n};',a);
 const src=app.slice(a,z+3);
 function env(){
  const btn={disabled:false},msg={},calls=[],deferred=[];
  const S={frequencia:{dose:"original",etapas:[1]},visual:{camada:"original"},voz:{modelo:"original"},tema:"livre"};
  const deps={S,$:id=>id==="#ap-sugerir"?btn:msg,NOMES_CAR:{},esc:String,mudou:c=>calls.push(c),toast(){},api:()=>new Promise((resolve,reject)=>deferred.push({resolve,reject}))};
  const api=new Function(...Object.keys(deps),"let sessaoGeracao=0,sessaoRevisao=0,PAGINA='aprendizado';\n"+src+"\nreturn {editar:()=>sessaoRevisao++,trocar:()=>sessaoGeracao++,sair:()=>PAGINA='painel'};")(...Object.values(deps));
  return {...api,btn,msg,calls,deferred,S};
 }
 {const e=env();const p=e.btn.onclick();check(e.btn.disabled);await e.btn.onclick();check(e.deferred.length===1);e.deferred[0].resolve({total:0,sugestao:{},aviso:"Histórico inválido"});await p;check(e.msg.textContent==="Histórico inválido");check(e.S.frequencia.dose==="original");check(e.calls.length===0);check(e.btn.disabled);}
 {const e=env();const p=e.btn.onclick();e.deferred[0].resolve({total:1,sugestao:{voz:"nova"},motivo:{voz:"preferência"}});await p;check(e.S.voz.modelo==="nova");check(e.S.frequencia.dose==="original");check(e.S.frequencia.etapas.length===1);check(e.S.tema==="livre");check(e.calls.length===2);check(!e.btn.disabled);}
 for(const action of ["editar","trocar","sair"]){const e=env();const p=e.btn.onclick();e[action]();e.deferred[0].resolve({total:1,sugestao:{dose:"nova"},motivo:{}});await p;check(e.S.frequencia.dose==="original");check(e.calls.length===0);check(!e.btn.disabled);}
 {const e=env();const p=e.btn.onclick();e.deferred[0].reject(Error("rede"));await p;check(!e.btn.disabled);check(e.calls.length===0);}
 return n;
}
testar(fs.readFileSync(path.join(__dirname,'../app/web/app.js'),'utf8')).then(n=>console.log('Asserções aprovadas:',n)).catch(e=>{console.error(e);process.exitCode=1;});
