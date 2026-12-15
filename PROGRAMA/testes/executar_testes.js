'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),cp=require('node:child_process');
const ROOT=path.resolve(__dirname,'../..');
function descobrir(root,io=fs){
 const suites=io.readdirSync(path.join(root,'PROGRAMA','testes'),{withFileTypes:true})
  .filter(e=>e.isFile()&&/^test_[\w-]+\.(py|js)$/.test(e.name))
  .map(e=>path.join(root,'PROGRAMA','testes',e.name)).sort();
 const web=path.join(root,'preferencias','test_engine.js');
 if(!io.existsSync(web)||!suites.some(p=>p.endsWith('.py')))throw Error('Suítes obrigatórias ausentes');
 return [...suites,web];
}
function executar(root,suites,deps={fs,os,cp},opts={}){
 const {fs:io,os:sistema,cp:child}=deps,env=opts.env||process.env,print=opts.print||console.log;
 const python=opts.python||env.HEM_TEST_PYTHON||'python',node=opts.node||process.execPath;
 const resultados=[];
 for(const suite of suites){
  let temp,erro=null,codigo=null,sinal=null;
  const nome=path.relative(root,suite),inicio=Date.now();
  print('\n=== '+nome+' ===');
  try{
   temp=io.mkdtempSync(path.join(sistema.tmpdir(),'hem-reg-'));
   const dados=path.join(temp,'dados'),childEnv={...env};
   for(const k of Object.keys(childEnv))if(k.toUpperCase().startsWith('AUTOHIPNOSE_'))delete childEnv[k];
   Object.assign(childEnv,{AUTOHIPNOSE_RAIZ:temp,AUTOHIPNOSE_CACHE:path.join(temp,'cache'),AUTOHIPNOSE_GEP:path.join(dados,'teste.gep.sqlite'),TMP:temp,TEMP:temp,TMPDIR:temp,PYTHONUTF8:'1',PYTHONIOENCODING:'utf-8'});
   io.mkdirSync(dados,{recursive:true});
   const r=child.spawnSync(suite.endsWith('.py')?python:node,[suite],{cwd:root,env:childEnv,stdio:'inherit',shell:false,timeout:opts.timeout??180000,windowsHide:true});
   codigo=r.status;sinal=r.signal||null;if(r.error)erro=r.error.message;
  }catch(e){erro=e.message;}
  finally{if(temp)try{io.rmSync(temp,{recursive:true,force:true,maxRetries:3,retryDelay:100});}catch(e){erro=(erro?erro+'; ':'')+'Limpeza: '+e.message;}}
  const ok=codigo===0&&!erro&&!sinal;
  resultados.push({suite:nome,ok,codigo,sinal,erro,ms:Date.now()-inicio});
  print(ok?'APROVADA':'FALHOU: '+(erro||sinal||codigo));
 }
 return resultados;
}
function main(){
 try{
  const r=executar(ROOT,descobrir(ROOT)),falhas=r.filter(x=>!x.ok);
  console.log('\nResumo: '+(r.length-falhas.length)+'/'+r.length+' suítes aprovadas.');
  for(const x of falhas)console.error(x.suite,x.erro||x.sinal||x.codigo);
  if(process.env.HEM_TEST_RELATORIO)fs.writeFileSync(process.env.HEM_TEST_RELATORIO,JSON.stringify(r,null,2),'utf8');
  process.exitCode=falhas.length?1:0;
 }catch(e){console.error(e.message);process.exitCode=1;}
}
module.exports={descobrir,executar};
if(require.main===module)main();
