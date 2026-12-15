'use strict';
const fs=require('node:fs');const path=require('node:path');
function testar(app){
 const a=app.indexOf("function mostrarEspectrograma("),z=app.indexOf('$("#es-analisar").onclick',a);
 if(a<0||z<=a)throw Error("Função ausente");
 let n=0;
 const check=(v)=>{n++;if(!v)throw Error("assertion "+n);};
 const imgs=new Map();
 for(const id of ["es-espectro","cl-espectro"])imgs.set("#"+id,{src:"",style:{display:"none"},removeAttribute(k){if(k==="src")delete this.src;}});
 const mostrar=new Function("$",app.slice(a,z)+"\nreturn mostrarEspectrograma;")(id=>imgs.get(id));
 for(const id of ["es-espectro","cl-espectro"]){
   const img=imgs.get("#"+id);
   for(let i=0;i<1000;i++){
     mostrar(id,"/cache/"+i+".png");check(img.src==="/cache/"+i+".png");check(img.style.display==="");
     mostrar(id,null);check(!("src" in img));check(img.style.display==="none");
   }
   for(const v of [undefined,"",false,{}, "  "]){
     mostrar(id,"/cache/novo.png");mostrar(id,v);check(!("src" in img));check(img.style.display==="none");
   }
 }
 return n;
}
console.log('Asserções aprovadas:',testar(fs.readFileSync(path.join(__dirname,'../app/web/app.js'),'utf8')));
