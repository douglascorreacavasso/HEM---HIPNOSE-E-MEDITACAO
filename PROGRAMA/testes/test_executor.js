'use strict';
const R=require('./executar_testes.js'),path=require('node:path');
function testar(R,path){
 let n=0;const check=(x)=>{n++;if(!x)throw Error('assertion '+n);};
 const entry=(name,isFile=true)=>({name,isFile:()=>isFile}),root=path.resolve('projeto');
 const io={readdirSync:()=>[entry('test_b.js'),entry('test_a.py'),entry('executar_testes.js'),entry('test_dir.py',false)],existsSync:()=>true};
 const suites=R.descobrir(root,io);
 check(suites.length===3);check(suites[0].endsWith('test_a.py'));check(suites[1].endsWith('test_b.js'));check(suites[2].endsWith('test_engine.js'));
 for(const bad of [{...io,existsSync:()=>false},{...io,readdirSync:()=>[entry('test_b.js')]}]){
  let failed=false;try{R.descobrir(root,bad);}catch(e){failed=true;}check(failed);
 }
 let seq=0;const removidos=[],chamadas=[],criadas=[];
 const deps={fs:{mkdtempSync:p=>p+(++seq),mkdirSync:p=>criadas.push(p),rmSync:p=>removidos.push(p)},os:{tmpdir:()=>path.resolve('tmp')},
 cp:{spawnSync:(cmd,args,opt)=>{chamadas.push({cmd,args,opt});return chamadas.length===1?{status:0}:chamadas.length===2?{status:1}:{status:null,error:Error('timeout'),signal:'SIGTERM'};}}};
 const env={AUTOHIPNOSE_GEP:'grafo-real',AUTOHIPNOSE_XTTS_MODELO:'modelo-real',AUTOHIPNOSE_RAIZ:'dados-reais',KEEP:'ok'};
 const opts={env,python:'py-test',node:'node-test',timeout:12,print:()=>{}};
 const r=R.executar(root,suites,deps,opts);
 check(r.length===3);check(r[0].ok);check(!r[1].ok);check(!r[2].ok);check(r[2].erro==='timeout');check(chamadas.length===3);
 check(chamadas[0].cmd==='py-test');check(chamadas[1].cmd==='node-test');check(removidos.length===3);check(criadas.length===3);check(new Set(removidos).size===3);
 for(let i=0;i<3;i++){const o=chamadas[i].opt;check(o.shell===false);check(o.timeout===12);check(o.env.AUTOHIPNOSE_RAIZ===removidos[i]);check(o.env.AUTOHIPNOSE_GEP!==env.AUTOHIPNOSE_GEP);check(!('AUTOHIPNOSE_XTTS_MODELO' in o.env));check(o.env.KEEP==='ok');check(o.env.TMP===removidos[i]);}
 check(env.AUTOHIPNOSE_RAIZ==='dados-reais');
 const cleanup=R.executar(root,[suites[0]],{...deps,fs:{...deps.fs,rmSync:()=>{throw Error('ocupado');}},cp:{spawnSync:()=>({status:0})}},opts);
 check(!cleanup[0].ok);check(cleanup[0].erro.includes('Limpeza'));
 const thrown=R.executar(root,[suites[0]],{...deps,cp:{spawnSync:()=>{throw Error('indisponível');}}},opts);
 check(!thrown[0].ok);check(thrown[0].erro==='indisponível');
 return n;
}
console.log('Asserções aprovadas:',testar(R,path));
