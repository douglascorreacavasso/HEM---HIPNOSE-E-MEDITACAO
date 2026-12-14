'use strict';
const fs=require('node:fs');
const path=require('node:path');
const app=fs.readFileSync(path.join(__dirname,'../app/web/app.js'),'utf8');
const start=app.indexOf('const PL = {'),end=app.indexOf('// ------------------------------------------------------------------ ESTUDIO DE AUDIO',start);
if(start<0||end<=start)throw Error('Player não encontrado');

async function testar(source) {
  let assertions=0;
  const check=(ok,label)=>{assertions++;if(!ok)throw Error(label);};
  const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};};
  const flush=async()=>{for(let i=0;i<25;i++)await Promise.resolve();};
  function ambiente(){
    const nodes=new Map(),calls=[],jobs=new Map(),requests=[],raf=[],frames=[],revoked=[];
    const $=key=>{
      if(!nodes.has(key)){
        const el={style:{},dataset:{},paused:true,ended:false,currentTime:0,src:"",plays:0,
          classList:{add(){},remove(){}},pause(){this.paused=true;},play(){this.plays++;this.paused=false;return Promise.resolve();},
          removeAttribute(k){if(k==="src")this.src="";},load(){this.currentTime=0;this.ended=false;},addEventListener(){}};
        nodes.set(key,el);
      }return nodes.get(key);
    };
    const api=(path,payload)=>{
      calls.push({path,payload});
      if(path==="/api/job/cancelar")return Promise.resolve({});
      const q=deferred();requests.push({path,q});return q.promise;
    };
    const esperarJob=(id,cb,valid)=>{const q=deferred();jobs.set(id,{q,cb,valid});return q.promise;};
    const fetch=()=>{const q=deferred();frames.push(q);return q.promise;};
    const preview=[], avaliacoes=[];
    const deps={$,api,esperarJob,fetch,PAGINA:"telas",PREVIA:{activate:()=>preview.push("activate"),deactivate:()=>preview.push("deactivate")},window:{addEventListener(){}},document:{documentElement:{requestFullscreen:async()=>{}},fullscreenElement:null},S:{visual:{}},cancelarTeste(){},carregarSensacoes:async()=>{},seg(){},toast(){},esc:String,fmt:String,abrirAvaliacao(s){avaliacoes.push(s);},requestAnimationFrame:fn=>raf.push(fn),URL:{createObjectURL:b=>"blob:"+b,revokeObjectURL:u=>revoked.push(u)},performance:{now:()=>0},setTimeout:()=>0};
    const build=new Function(...Object.keys(deps),source+"\nreturn {PL,abrirPlayer,sairPlayer,trocarModo,pausarPlayer};");
    return {...build(...Object.values(deps)),$,calls,jobs,requests,raf,frames,revoked,preview,avaliacoes};
  }
  const dados=(name)=>({audio:name+".wav",previa:name,dur:100,segs:[]});
  const abrir=async(e,n)=>{const p=e.abrirPlayer();await flush();const req=e.requests.at(-1);check(req.path==="/api/player/preparar","preparação");req.q.resolve({job:n});await flush();e.jobs.get(n).q.resolve(dados(n));await p;return e;};
  // 1. Fechar antes de receber ID; resposta antiga não deve abrir áudio nem substituir o job novo.
  {const e=ambiente();const p=e.abrirPlayer();await flush();const antiga=e.requests[0];e.sairPlayer(false);const novo=e.abrirPlayer();await flush();e.requests[1].q.resolve({job:"novo"});await flush();antiga.q.resolve({job:"antigo"});await p;check(e.calls.some(c=>c.path==="/api/job/cancelar"&&c.payload.id==="antigo"),"cancelar ID atrasado");check(e.PL.job==="novo","preservar job novo");e.jobs.get("novo").q.resolve(dados("novo"));await novo;check(e.PL.dados.previa==="novo","dados novos");check(e.$("#pl-audio").src==="novo.wav","áudio novo");e.sairPlayer(false);}
  // 2. Fechar durante espera, reabrir e entregar resultado antigo primeiro.
  {const e=ambiente();const p=e.abrirPlayer();await flush();e.requests[0].q.resolve({job:"velho"});await flush();e.sairPlayer(false);const novo=e.abrirPlayer();await flush();e.requests[1].q.resolve({job:"atual"});await flush();e.jobs.get("velho").q.resolve(dados("velho"));await p;check(e.PL.dados===null,"resultado velho descartado");e.jobs.get("atual").q.resolve(dados("atual"));await novo;check(e.PL.dados.previa==="atual","resultado atual");e.sairPlayer(false);}
  // 3. Troca cinema/vivo/cinema, incluindo solicitação repetida antes do ID.
  {const e=await abrir(ambiente(),"base");e.$("#pl-audio").currentTime=42;const c1=e.trocarModo("cinema");await flush();const n=e.requests.length;await e.trocarModo("cinema");check(e.requests.length===n,"cinema duplicado");await e.trocarModo("vivo");check(e.$("#pl-audio").currentTime===42,"posição preservada");const c2=e.trocarModo("cinema");await flush();e.requests.at(-1).q.resolve({job:"filme2"});await flush();e.requests[n-1].q.resolve({job:"filme1"});await c1;check(e.calls.some(c=>c.path==="/api/job/cancelar"&&c.payload.id==="filme1"),"filme atrasado cancelado");e.jobs.get("filme2").q.resolve({url:"novo.mp4"});await c2;check(e.PL.ativo==="cinema"&&e.$("#pl-video").src==="novo.mp4","filme atual");check(e.$("#pl-video").currentTime===42,"posição cinema");check(e.$("#pl-audio").paused,"sem áudio concorrente");e.$("#pl-video").currentTime=0;await e.trocarModo("vivo");check(e.$("#pl-audio").currentTime===0,"posição zero");check(e.$("#pl-video").paused&&e.$("#pl-video").src==="","limpeza vídeo");e.sairPlayer(false);}
  // 4. Cancelar exportação conhecida e descartar resultado que chega após sair.
  {const e=await abrir(ambiente(),"b");const p=e.trocarModo("cinema");await flush();e.requests.at(-1).q.resolve({job:"filme"});await flush();e.sairPlayer(false);e.jobs.get("filme").q.resolve({url:"atrasado.mp4"});await p;check(e.$("#pl-video").src==="","sem vídeo atrasado");check(e.calls.some(c=>c.path==="/api/job/cancelar"&&c.payload.id==="filme"),"cancelar render");}
  // 5. Renderizações antigas não passam após retrocesso; nova geração aceita tempos menores.
  {const e=await abrir(ambiente(),"seek");check(e.frames.length===2,"dois pedidos");const [old1,old2]=e.frames;e.$("#pl-audio").currentTime=50;e.$("#pl-barra").onclick({clientX:10,currentTarget:{getBoundingClientRect:()=>({left:0,width:100})}});check(e.$("#pl-audio").currentTime===10,"retrocesso");old1.resolve({ok:true,blob:async()=>"antigo"});await flush();check(e.$("#pl-img").src==="","quadro antigo descartado");const fresh=e.frames[2];fresh.resolve({ok:true,blob:async()=>"novo"});await flush();check(e.$("#pl-img").src==="blob:novo","quadro novo aceito");old2.resolve({ok:true,blob:async()=>"velho"});await flush();check(e.$("#pl-img").src==="blob:novo","quadro velho não sobrescreve");e.sairPlayer(false);check(e.revoked.includes("blob:novo"),"URL liberada");check(e.$("#pl-img").src==="","imagem limpa");}
  // 6. Erro de exportação só altera o modo da geração vigente.
  {const e=await abrir(ambiente(),"erro");const p=e.trocarModo("cinema");await flush();e.requests.at(-1).q.reject(Error("simulado"));await p;check(e.PL.ativo==="vivo"&&!e.$("#pl-audio").paused,"fallback ao vivo");e.sairPlayer(false);}
  // 7. Fechamento durante pedido de quadro não recria URL.
  {const e=await abrir(ambiente(),"fechar");const q=e.frames[0];e.sairPlayer(false);q.resolve({ok:true,blob:async()=>"tarde"});await flush();check(e.$("#pl-img").src==="","não recriar após fechar");}
  // 8. Pausa sem mídia ativa durante preparação não inicia áudio.
  {const e=ambiente();const p=e.abrirPlayer();await flush();e.pausarPlayer();check(e.$("#pl-audio").plays===0,"sem tocar durante preparo");e.sairPlayer(false);e.requests[0].q.resolve({job:"cancel"});await p;}
  {const e=await abrir(ambiente(),"previa");check(e.preview.join() === "deactivate", "suspender prévia ao abrir");e.sairPlayer(false);check(e.preview.join() === "deactivate,activate", "retomar prévia ao sair");}
  {const e=await abrir(ambiente(),"avaliada");e.PL.sessao.nome="Sessão reproduzida";e.PL.inicio=Date.now()-46000;e.sairPlayer();check(e.avaliacoes.length===1,"avaliação oferecida");check(e.avaliacoes[0].nome==="Sessão reproduzida","avaliação recebe snapshot reproduzido");check(e.PL.sessao===null,"player liberado");}
  return assertions;
}

testar(app.slice(start,end)).then(n=>console.log('Asserções aprovadas:',n)).catch(e=>{console.error(e);process.exitCode=1;});
