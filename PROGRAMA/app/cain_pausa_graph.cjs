"use strict";
const G=require("./cain_r24/R17/motores/grafo_aprendizado.js");let s="";
process.stdin.setEncoding("utf8");process.stdin.on("data",c=>{s+=c;if(s.length>2e6)process.exit(2)});
process.stdin.on("end",()=>{try{const x=JSON.parse(s),g=new G("hem-cain-text-"+x.goal,{tarefa:"text-preference",armazenamento:null});for(const f of x.rows)f.roles.forEach((v,i)=>g.registrar("part-"+i,v,"part-"+(i+1),f.useful,1,null,f.id+"-"+i));const scores={};for(const a of g.arestas())scores[a.acao]=(scores[a.acao]||0)+a.acertos-a.erros;console.log(JSON.stringify({scores,stats:g.estatisticas()}))}catch(e){process.exitCode=1}});
