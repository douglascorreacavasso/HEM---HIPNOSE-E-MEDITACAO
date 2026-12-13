'use strict';
// Controle de geração: resultados atrasados não reativam um teste cancelado.
(function(root){const criarCiclo=function criarCiclo(){
 let atual=0,estado="idle";
 return {iniciar(){if(estado!=="idle")return null;estado="preparing";return ++atual;}, vigente(id){return id===atual&&estado!=="idle";}, ativar(id){if(id!==atual||estado!=="preparing")return false;estado="active";return true;}, analisar(id){if(id!==atual||estado!=="active")return false;estado="analyzing";return true;}, cancelar(){++atual;estado="idle";}, finalizar(id){if(id!==atual||estado==="idle")return false;estado="idle";return true;}, estado(){return estado;}, id(){return atual;}};
};if(typeof module==='object'&&module.exports)module.exports=criarCiclo;else root.criarCicloSensibilidade=criarCiclo;})(globalThis);
