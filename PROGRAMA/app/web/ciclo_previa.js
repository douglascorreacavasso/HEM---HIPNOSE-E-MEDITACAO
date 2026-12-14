'use strict';
(function(root){
  function criarPrevia(ui){
    let ativa=false, pausada=false, versao=0, quadroVersao=0, id=null;
    let preparoTimer=null, quadroTimer=null, pedido=null;
    const vigente=v=>ativa&&v===versao;
    function pararQuadros(){
      quadroVersao++;
      if(quadroTimer!==null){ui.cancel(quadroTimer);quadroTimer=null;}
      if(pedido){pedido.abort();pedido=null;}
    }
    function pararPreparo(){
      if(preparoTimer!==null){ui.cancel(preparoTimer);preparoTimer=null;}
    }
    function programarQuadro(delay=0){
      if(!ativa||pausada||!id||pedido||quadroTimer!==null)return;
      const v=versao,q=quadroVersao;
      quadroTimer=ui.schedule(()=>{
        quadroTimer=null;
        if(vigente(v)&&q===quadroVersao&&!pausada)void quadro(v,q);
      },delay);
    }
    async function quadro(v,q){
      const ctl=ui.controller();
      pedido=ctl;
      const valido=()=>vigente(v)&&q===quadroVersao&&!pausada&&!ctl.signal.aborted;
      let delay=0;
      try{
        const r=await ui.frame(id,ctl.signal);
        if(!valido())return;
        if(r.status===410){refresh();return;}
        if(!r.ok)throw Error("quadro indisponível");
        const blob=await r.blob();
        if(valido())ui.show(blob);
      }catch(e){
        if(valido()){ui.status("Prévia indisponível; tentando novamente…");delay=500;}
      }finally{
        if(pedido===ctl)pedido=null;
        if(valido())programarQuadro(delay);
      }
    }
    function programarPreparo(v,delay){
      preparoTimer=ui.schedule(async()=>{
        preparoTimer=null;
        if(!vigente(v))return;
        try{
          const novo=await ui.prepare();
          if(!vigente(v))return;
          if(typeof novo!=="string"||!novo)throw Error("ID inválido");
          id=novo;
          ui.status(pausada?"Prévia pausada":"Prévia pronta");
          programarQuadro();
        }catch(e){
          if(vigente(v)){
            ui.status("Não consegui preparar a prévia; tentando novamente…");
            programarPreparo(v,1000);
          }
        }
      },delay);
    }
    function refresh(){
      if(!ativa)return;
      const v=++versao;
      pararPreparo();pararQuadros();id=null;
      ui.clear();ui.status("Preparando prévia…");
      programarPreparo(v,250);
    }
    function activate(){if(!ativa){ativa=true;refresh();}}
    function deactivate(){
      if(!ativa)return;
      ativa=false;++versao;pararPreparo();pararQuadros();id=null;
      ui.clear();
    }
    function togglePause(){
      pausada=!pausada;
      if(pausada){pararQuadros();ui.status("Prévia pausada");}
      else{ui.status(id?"Prévia retomada":"Preparando prévia…");programarQuadro();}
      return pausada;
    }
    return {activate,deactivate,refresh,togglePause,state:()=>({ativa,pausada,id,versao})};
  }
  const api={criarPrevia};
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.HEMPrevia=api;
})(globalThis);
