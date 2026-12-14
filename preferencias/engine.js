'use strict';
const HEM = (function makeEngine(){
 const methods=Object.freeze(["visual","text","quiet"]);
 const goals=Object.freeze(["general","relax","focus","rest"]);
 const MAX_ROWS=10000, MAX_BYTES=2*1024*1024;
 function valid(r){return !!r&&typeof r==="object"&&!Array.isArray(r)&&methods.includes(r.method)&&[r.comfort,r.focus,r.repeat].every(v=>Number.isInteger(v)&&v>=1&&v<=5)&&(r.goal===undefined||goals.includes(r.goal));}
 function normalize(r){if(!valid(r))throw Error("rating");return {goal:r.goal===undefined?"general":r.goal,method:r.method,comfort:r.comfort,focus:r.focus,repeat:r.repeat};}
 function summarize(rows,goal="general"){
  if(!goals.includes(goal))throw Error("goal");
  const clean=Array.isArray(rows)?rows.filter(r=>valid(r)&&(r.goal===undefined?"general":r.goal)===goal):[];
  return methods.map(method=>{
   const items=clean.filter(r=>r.method===method),n=items.length;
   return {method,n,score:n?items.reduce((a,r)=>a+r.comfort+r.focus+r.repeat,0)/(3*n):null,lowComfort:items.filter(r=>r.comfort<=2).length};
  });
 }
 function recommend(rows,goal="general"){
  const stats=summarize(rows,goal);
  if(stats.some(r=>r.n<2))return [];
  const eligible=stats.filter(r=>r.lowComfort===0);
  if(!eligible.length)return [];
  const best=Math.max(...eligible.map(r=>r.score));
  return eligible.filter(r=>Math.abs(r.score-best)<1e-9).map(r=>r.method);
 }
 function parseImport(text){
  if(typeof text!=="string"||text.length>MAX_BYTES)throw Error("size");
  const obj=JSON.parse(text.replace(/^\uFEFF/,""));
  if(!obj||![1,2].includes(obj.schema)||!Array.isArray(obj.ratings)||obj.ratings.length>MAX_ROWS)throw Error("schema");
  return obj.ratings.map(r=>{
   if(!valid(r))throw Error("rating");
   if(obj.schema===2&&r.goal===undefined)throw Error("goal");
   if(obj.schema===1&&r.goal!==undefined&&r.goal!=="general")throw Error("goal");
   return normalize(r);
  });
 }
 function serialize(rows){
  if(!Array.isArray(rows)||rows.length>MAX_ROWS)throw Error("size");
  return JSON.stringify({schema:2,ratings:rows.map(normalize)},null,2);
 }
 return {methods,goals,MAX_ROWS,MAX_BYTES,valid,normalize,summarize,recommend,parseImport,serialize};
})();
if(typeof module==="object"&&module.exports)module.exports=HEM;
