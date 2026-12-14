'use strict';
const fs=require('node:fs');
const path=require('node:path');
const guide=require('../app/web/guia.js');
function testGuia(guiaModule,html){
 let n=0;
 const check=(ok,msg)=>{n++;if(!ok)throw Error(msg||"assertion "+n);};
 const {steps,createGuide}=guiaModule;
 check(steps.length===16);
 for(const s of steps){
   check(html.includes('id="pg-'+s.page+'"'),"Página ausente: "+s.page);
   check(html.includes('id="'+s.target+'"'),"Alvo ausente: "+s.target);
 }
 let busy=false,rendered=null,marked=null,nav=[],restored=0,clears=0;
 const guide=createGuide({busy:()=>busy,navigate:pg=>nav.push(pg),render:s=>{rendered=s;},highlight:id=>{marked=id;},clear:()=>{marked=null;clears++;},restoreFocus:()=>restored++});
 check(guide.index()===-1);check(!guide.move(1));check(!guide.go());check(!guide.close());
 busy=true;check(!guide.open());check(nav.length===0);busy=false;
 check(guide.open());check(guide.index()===0);check(rendered===steps[0]);check(marked===steps[0].target);
 check(!guide.move(-1));check(!guide.move(2));check(!guide.move(0));check(!guide.move(.5));
 for(let i=1;i<steps.length;i++){check(guide.move(1));check(guide.current()===steps[i]);check(marked===steps[i].target);}
 check(!guide.move(1));check(guide.move(-1));check(guide.current()===steps[14]);
 guide.onNavigate("painel");check(marked===null);
 guide.onNavigate(steps[14].page);check(marked===steps[14].target);
 check(guide.go());check(guide.close());check(rendered===null);check(marked===null);check(restored===1);
 check(guide.open());check(guide.index()===0);busy=true;check(!guide.move(1));check(guide.current()===null);check(restored===1);busy=false;
 for(let i=0;i<1000;i++){check(guide.open());check(guide.move(1));check(guide.move(-1));check(guide.close(false));check(guide.current()===null);}
 check(clears>=1000);check(restored===1);
 return n;
}
console.log('Asserções aprovadas:',testGuia(guide,fs.readFileSync(path.join(__dirname,'../app/web/index.html'),'utf8')));
