'use strict';
const M=require('../app/web/ciclo_previa.js');
async function testar(M){
 let n=0;
 const check=(ok,msg)=>{n++;if(!ok)throw Error(msg||"assertion "+n);};
 const defer=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return{promise,resolve,reject};};
 const flush=async()=>{for(let i=0;i<12;i++)await Promise.resolve();};
 function env(){
   let next=0;const timers=new Map(),prep=[],frames=[],shown=[],status=[];
   let clears=0;
   const ui={schedule:(fn,ms)=>{timers.set(++next,{fn,ms});return next;},cancel:id=>timers.delete(id),
     controller:()=>{const signal={aborted:false};return{signal,abort:()=>{signal.aborted=true;}};},
     prepare:()=>{const d=defer();prep.push(d);return d.promise;},
     frame:(id,signal)=>{const d=defer();frames.push({...d,id,signal});return d.promise;},
     show:b=>shown.push(b),clear:()=>clears++,status:s=>status.push(s)};
   const C=M.criarPrevia(ui);
   async function tick(ms){const item=[...timers].find(([_,t])=>t.ms===ms);check(!!item,"timer "+ms);timers.delete(item[0]);item[1].fn();await flush();}
   async function ready(id){await tick(250);prep.at(-1).resolve(id);await flush();await tick(0);}
   return{C,timers,prep,frames,shown,status,tick,ready,clears:()=>clears};
 }
 const ok=blob=>({ok:true,status:200,blob:async()=>blob});
 {const e=env();e.C.refresh();check(e.timers.size===0);e.C.activate();e.C.refresh();e.C.refresh();check(e.timers.size===1);await e.ready("last");check(e.prep.length===1);check(e.frames[0].id==="last");e.C.deactivate();check(e.frames[0].signal.aborted);}
 {const e=env();e.C.activate();await e.tick(250);e.C.refresh();await e.tick(250);e.prep[1].resolve("new");await flush();e.prep[0].resolve("old");await flush();await e.tick(0);check(e.frames[0].id==="new");check(e.C.state().id==="new");e.C.deactivate();}
 {const e=env();e.C.activate();await e.ready("a");const old=e.frames[0];e.C.refresh();check(old.signal.aborted);await e.ready("b");old.resolve(ok("stale"));await flush();check(e.shown.length===0);e.frames[1].resolve(ok("fresh"));await flush();check(e.shown.join()==="fresh");e.C.deactivate();check(e.timers.size===0);}
 {const e=env();e.C.activate();await e.ready("a");const data=defer();e.frames[0].resolve({ok:true,blob:()=>data.promise});await flush();e.C.deactivate();e.C.activate();await e.ready("b");data.resolve("old blob");await flush();check(e.shown.length===0);e.frames[1].resolve(ok("new blob"));await flush();check(e.shown.join()==="new blob");e.C.deactivate();}
 {const e=env();e.C.activate();await e.ready("a");check(e.C.togglePause());check(e.frames[0].signal.aborted);e.frames[0].resolve(ok("paused"));await flush();check(e.shown.length===0&&e.timers.size===0);check(!e.C.togglePause());await e.tick(0);check(e.frames[1].id==="a");e.frames[1].resolve(ok("resumed"));await flush();check(e.shown.join()==="resumed");e.C.deactivate();}
 {const e=env();e.C.activate();await e.ready("a");e.frames[0].resolve({status:410,ok:false});await flush();check(e.C.state().id===null);await e.ready("b");check(e.frames[1].id==="b");e.C.refresh();await e.ready("c");e.frames[1].resolve({status:410,ok:false});await flush();check(e.C.state().id==="c");e.C.deactivate();}
 {const e=env();e.C.activate();await e.tick(250);e.prep[0].reject(Error("network"));await flush();check([...e.timers.values()][0].ms===1000);await e.tick(1000);e.prep[1].resolve("a");await flush();await e.tick(0);e.frames[0].resolve({status:500,ok:false});await flush();check([...e.timers.values()][0].ms===500);e.C.deactivate();check(e.timers.size===0);}
 {const e=env();for(let i=0;i<1000;i++){e.C.activate();e.C.refresh();check(e.timers.size===1);e.C.deactivate();check(e.timers.size===0);check(!e.C.state().ativa);}}
 return n;
}
testar(M).then(n=>console.log('Asserções aprovadas:',n)).catch(e=>{console.error(e);process.exitCode=1;});
