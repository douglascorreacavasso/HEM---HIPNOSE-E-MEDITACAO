'use strict';
(function(root){
const steps = Object.freeze([["painel","mapa-sessao","1. Entenda o painel","O mapa resume a sessão atual e suas etapas. Dê um nome à sessão na barra superior e confira a duração. O guia não cria nem substitui sessões."],["magica","mg-objetivo","2. Planeje uma prática","Descreva o objetivo, escolha a duração, a voz e o encerramento. Revise as opções antes de clicar em Criar minha sessão."],["frases","lista-frases","3. Escreva o roteiro","Adicione e organize frases, pausas e repetições. Confira a ordem e o encerramento antes de carregar ou substituir uma indução completa."],["voz","vz-conferir","4. Escolha e confira a voz","Escolha um perfil disponível, ajuste a velocidade e compare as amostras. A conferência de pronúncia requer o modelo local compatível; uma transcrição não garante qualidade auditiva."],["doses","dose-tipo","5. Explore as opções sonoras","Escolha os parâmetros da batida e ouça uma prévia em volume baixo, somente se desejar. Frequências não comprovam benefícios clínicos."],["paisagens","pais-presets","6. Ajuste o ambiente","Combine paisagens sonoras e experimente os ambientes prontos. Ajuste os níveis para que o fundo não encubra a voz."],["estudio","es-analisar","7. Confira a mixagem","Regule os canais, equalização, posição estéreo e fades. A análise mostra ondas e níveis; escute a prévia em volume confortável antes de exportar."],["clonar","cl-arquivo","8. Analise um áudio próprio","Importe um arquivo de sua autoria ou autorizado. A análise recria parâmetros do som; não equivale a copiar uma voz humana."],["telas","bt-diagnostico","9. Explore as mandalas 3D","Escolha modelo, paleta e movimento. O diagnóstico mostra duas vistas e os dados da geometria. Prefira movimento reduzido ou estático se sentir desconforto; evite pulsos de luz se tiver fotossensibilidade."],["desenho","ds-sim","10. Crie seu padrão","Ajuste os gomos, a simetria, as cores e a espessura. Use desfazer para corrigir o desenho. Salve o padrão somente quando estiver satisfeito."],["imagens","lista-geradores","11. Conheça os geradores","Explore os geradores visuais disponíveis. Escolha uma configuração, confira a imagem e salve quando quiser."],["biblioteca","lista-sessoes","12. Organize as sessões","Use Salvar na barra superior. Na biblioteca, abra ou duplique sessões. A lixeira permite recuperar arquivos de sessão compatíveis."],["sensib","sb-preparar","13. Experiência de sensibilidade opcional","Leia as instruções antes de iniciar. Interrompa se sentir desconforto. Este teste é uma autoavaliação, não um diagnóstico; o guia nunca o inicia por você."],["painel","bt-transe","14. Reproduza quando estiver pronto","Revise a sessão e o volume antes de iniciar. Use somente em ambiente seguro, sem dirigir ou operar máquinas. No player, use pausa ou sair (Esc)."],["exportar","ex-res","15. Exporte o resultado","Escolha áudio ou vídeo, formato, resolução e qualidade. Acompanhe o progresso e verifique o arquivo final. Exportação não começa pelo guia."],["aprendizado","ap-praticas-importar","16. Registre suas preferências","Avaliações voluntárias alimentam o aprendizado local. Importe o resumo das práticas breves se desejar. Preferências não comprovam eficácia clínica nem profundidade de transe."]].map(row=>Object.freeze({page:row[0],target:row[1],title:row[2],description:row[3]})));
function createGuide(ui){
 let index=-1;
 function current(){return index<0?null:steps[index];}
 function show(){ui.render(current(),index,steps.length);}
 function go(){
  if(index<0)return false;
  if(ui.busy()){close(false);return false;}
  ui.navigate(current().page);show();ui.highlight(current().target,true);return true;
 }
 function open(){
  if(ui.busy())return false;
  if(index>=0){show();return true;}
  index=0;return go();
 }
 function move(delta){
  if(index<0||!Number.isInteger(delta)||Math.abs(delta)!==1)return false;
  const next=index+delta;
  if(next<0||next>=steps.length)return false;
  index=next;return go();
 }
 function close(restore=true){
  if(index<0)return false;
  index=-1;ui.clear();show();if(restore)ui.restoreFocus();return true;
 }
 function onNavigate(page){
  if(index<0)return;
  ui.clear();
  if(page===current().page)ui.highlight(current().target,false);
 }
 return {open,move,close,go,onNavigate,current,index:()=>index};
}
const exported={steps,createGuide};
if(typeof module==='object'&&module.exports){module.exports=exported;return;}
root.HEMGuia=exported;
})(globalThis);
