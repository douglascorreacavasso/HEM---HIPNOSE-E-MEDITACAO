'use strict';
const HEM = (function makeEngine(){
 const methods=["visual","text","quiet"];
 function valid(r){return !!r&&methods.includes(r.method)&&[r.comfort,r.focus,r.repeat].every(v=>Number.isInteger(v)&&v>=1&&v<=5);}
 function summarize(rows){
  const clean=Array.isArray(rows)?rows.filter(valid):[];
  return methods.map(method=>{
   const items=clean.filter(r=>r.method===method), n=items.length;
   return {method,n,score:n?items.reduce((a,r)=>a+r.comfort+r.focus+r.repeat,0)/(3*n):null,lowComfort:items.filter(r=>r.comfort<=2).length};
  });
 }
 function recommend(rows){
  const stats=summarize(rows);
  if(stats.some(r=>r.n<2))return [];
  const eligible=stats.filter(r=>r.lowComfort===0);
  if(!eligible.length)return [];
  const best=Math.max(...eligible.map(r=>r.score));
  return eligible.filter(r=>Math.abs(r.score-best)<1e-9).map(r=>r.method);
 }
 return {methods,valid,summarize,recommend};
})();
