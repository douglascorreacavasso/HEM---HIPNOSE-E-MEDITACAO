'use strict';
const HEM=require('./engine.js');
function test(HEM){
 let n=0;const check=(x,label)=>{n++;if(!x)throw Error(label||"assertion "+n);};
 const throws=(fn)=>{let failed=false;try{fn();}catch(e){failed=true;}check(failed,"expected rejection");};
 const mk=(method,goal="general",comfort=5,focus=4,repeat=4)=>({goal,method,comfort,focus,repeat});
 const legacy={method:"visual",comfort:4,focus:3,repeat:5};
 check(HEM.valid(legacy));check(HEM.parseImport(JSON.stringify({schema:1,ratings:[legacy]}))[0].goal==="general");
 check(HEM.summarize([legacy],"relax").every(x=>x.n===0));
 check(HEM.summarize([legacy])[0].score===4);
 for(const bad of [null,[],{}, {schema:3,ratings:[]},{schema:2,ratings:[legacy]},{schema:1,ratings:[mk("visual","focus")]},{schema:2,ratings:[mk("visual","general",0)]},{schema:2,ratings:[mk("unknown")]},{schema:2,ratings:[mk("visual","unknown")]},{schema:2,ratings:[mk("visual","general",true)]}])throws(()=>HEM.parseImport(JSON.stringify(bad)));
 throws(()=>HEM.parseImport("{"));throws(()=>HEM.parseImport(" ".repeat(HEM.MAX_BYTES+1)));
 throws(()=>HEM.parseImport(JSON.stringify({schema:2,ratings:Array(HEM.MAX_ROWS+1).fill(mk("visual"))})));
 throws(()=>HEM.serialize([null]));throws(()=>HEM.summarize([],"unknown"));
 check(HEM.parseImport("\uFEFF"+HEM.serialize([legacy]))[0].goal==="general");
 const all=HEM.methods.flatMap(m=>[mk(m),mk(m)]);
 check(HEM.recommend(all).length===3);check(HEM.recommend(all.slice(1)).length===0);
 check(!HEM.recommend([...all,mk("visual","general",2)]).includes("visual"));
 check(HEM.recommend([...all,...HEM.methods.map(m=>mk(m,"general",1))]).length===0);
 const max=Array(HEM.MAX_ROWS).fill(mk("visual"));check(HEM.parseImport(HEM.serialize(max)).length===HEM.MAX_ROWS);
 const clean=HEM.parseImport(JSON.stringify({schema:2,ratings:[{...mk("visual"),extra:"ignored"}]}));check(!("extra" in clean[0]));
 for(let k=0;k<10000;k++){
  const goal=HEM.goals[k%4],other=HEM.goals[(k+1)%4];
  const rows=HEM.methods.flatMap((m,i)=>[mk(m,goal,3+(k+i)%3,1+(k*3+i)%5,1+(k+i*2)%5),mk(m,goal,3+(k+i)%3,1+(k*2+i)%5,1+(k+i)%5)]);
  const original=JSON.stringify(rows),restored=HEM.parseImport(HEM.serialize(rows));
  check(JSON.stringify(restored)===original,"roundtrip");
  check(HEM.summarize(restored,goal).every(x=>x.n===2),"count");
  check(HEM.summarize(restored,other).every(x=>x.n===0),"isolation");
  const stats=HEM.summarize(rows,goal),best=Math.max(...stats.map(s=>s.score));
  check(HEM.recommend(rows,goal).every(m=>Math.abs(stats.find(x=>x.method===m).score-best)<1e-9),"ranking");
  const disliked=mk(HEM.methods[k%3],goal,1,5,5);
  check(!HEM.recommend([...rows,disliked],goal).includes(disliked.method),"discomfort");
  check(JSON.stringify(rows)===original,"no mutation");
 }
 return n;
}
console.log('Asserções aprovadas:',test(HEM));
