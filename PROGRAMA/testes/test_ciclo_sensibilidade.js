'use strict';
const factory=require('../app/web/ciclo_sensibilidade.js');
const runTests=function runTests(factory){let n=0;const check=(v)=>{n++;if(!v)throw Error("Falha "+n);};
 let c=factory();check(c.estado()==="idle");let p=c.iniciar();check(p!==null);check(c.iniciar()===null);check(c.analisar(p)===false);check(c.ativar(p));check(c.ativar(p)===false);check(c.analisar(p));check(c.analisar(p)===false);check(c.finalizar(p));check(!c.vigente(p));check(c.estado()==="idle");
 for(let k=0;k<10000;k++){let old=c.iniciar();if(k%3>0)check(c.ativar(old));if(k%3===2)check(c.analisar(old));c.cancelar();let fresh=c.iniciar();check(!c.vigente(old));check(!c.ativar(old));check(!c.analisar(old));check(!c.finalizar(old));check(c.vigente(fresh));check(c.ativar(fresh));check(c.analisar(fresh));check(c.finalizar(fresh));check(!c.vigente(fresh));}
 return n;
};
console.log('Asserções aprovadas:',runTests(factory));
