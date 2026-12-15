# HEM - HIPNOSE E MEDITACAO

## Contexto e histórico (22/11/2026)

*Escrito pelo Claude em 22/11/2026 (pedido do doug: cada trabalho na pasta do seu projeto, com contexto e histórico nela). Infraestrutura minha, não aprendizado do Nerael.*

- **Item da lista de domingo:** 13
- **Estado em 21/11 (levantamento):** feito (HIPNO·LAB). 16/11 (AUTOHIPNOSE_LAB_INDUCAO_20261110).
- **Programa:** `D:\PROGRAMAS\MY_AI\02_MODELOS_MOTORES_E_GERACAO\AutoHipnose\AutoHipnose`
- **Trabalhos do executor ligados a este projeto:** `minerar_receitas_orfeu_hipnolab` (esperando a próxima rodada)
- **Relatórios:** `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` (pastas com a data e o nome do projeto).

### Histórico (mais novo em cima)
- 15/12: teste de funcionamento do ZIP extraído antes de publicar cada artefato, com servidor real, recursos web, biblioteca e mandala.
- 15/12: matriz do lote 31 aprovada nos três sistemas; geração automatizada de ZIPs de teste condicionada à regressão aprovada.
- 15/12: matriz anterior aprovada nos três sistemas; lançador Windows com conferência e compilação protegida.
- 15/12: primeira regressão multiplataforma: Linux/macOS aprovados; corrigidos dois pontos encontrados no Windows, nova execução pendente.
- 15/12: executor isolado de regressão e automação multiplataforma.
- 14/12: homologação numérica do espectrograma e preservação de picos entre pixels logarítmicos; FFT de janelas repetidas eliminada.
- 14/12: espectrograma estéreo por energia, escala absoluta e suporte a trechos curtos; regressão numérica pendente.
- 14/12: cache de voz v2 separado por motor, registro do motor por fala e preservação do áudio em falhas de cache.
- 14/12: validação PCM do cache de voz e publicação atômica para player/exportação.
- 14/12: proteção do histórico entre processos cooperantes e homologação dos testes de idempotência pendentes.
- 14/12: identificador persistente por avaliação e reenvio do mesmo pedido; repetição não reforça o grafo.
- 14/12: avaliação vinculada à sessão reproduzida, bloqueio de envio duplicado e preservação do formulário em falhas.
- 14/12: histórico de avaliações protegido contra corrupção e perda; sugestões bloqueadas sem histórico válido, com testes de concorrência e falhas.
- 14/12: salvamento de sessões protegido contra respostas atrasadas, duplicação de pedidos e perda do rascunho ao fechar.
- 14/12: prévia das mandalas com gerações, cancelamento de quadros, pausa real e recuperação de ID expirado.
- 14/12: modo aula interativo com 16 etapas, destaque de controles, navegação, retorno e encerramento livre.
- 14/12: otimização das normais, homologação do catálogo 3D (43 modelos, 172 pares de quadros idênticos).
- 14/12: normal de faces das mandalas 3D com recuperação de vértices coincidentes, diagnóstico geométrico e limites de variações.
- 14/12: correção dos inicializadores Windows/Linux/macOS, conferência rápida das dependências e diagnóstico sem instalação.
- 14/12: transições de música em loop por ganho complementar, decodificação limitada à sessão e análise completa de picos/RMS; testes NumPy e FFmpeg.
- 14/12: correção do limitador estéreo e dos fades em sessões curtas; sete testes de dinâmica com NumPy.
- 14/12: isolamento dos lotes TTS OneCore/Piper/XTTS e reserva pyttsx3, validação PCM e publicação atômica dos WAVs; sete testes de regressão.
- 14/12: importação voluntária do resumo de práticas breves ao GEP do desktop, sem duplicar fotografias nem interferir no pulso de transe.
- 14/12: bancada web com objetivos separados, importação validada de histórico, compatibilidade com JSON antigo e testes de regressão.
- 13/12: reprodução principal e cinema com gerações independentes, cancelamento, proteção contra resultados atrasados e correção do retrocesso; teste automatizado do player.
- 13/12: correção do ciclo do teste de sensibilidade, interrupção explícita, rejeição de respostas atrasadas e exclusão de prévias concorrentes; testes sintéticos reproduzíveis.
- 13/12: sincronização da biblioteca de sessões do programa original em PROGRAMA, com salvamento atômico, restauração da lixeira e ícone original no INDEX. Ver documentos/DOCUMENTACAO.md.
- 13/12: bancada web experimental de preferências (visual, texto, pausa), avaliação voluntária, comparação conservadora e exportação JSON; INDEX corrigido e README criado. Homologação parcial registrada em documentos/DOCUMENTACAO.md.
- 06/12: avaliação do beta tester Ti (rodadas 2 e 3) importada no grafo; rodada 4 refeita com as correções (16 vozes x 10 tons, melhor de 3 por pedaço pela escuta, pausa na vírgula, menos forçada). A de 30/11 ficou em vozes_100_rodada4\_rodada4_antes_Ti_06dez. Ficha do executor hipnolab_vozes_rodada4_corrigida_06dez.
- 30/11: RODADA 4 das vozes (thread HIPNO·LAB): notas da rodada 3 lidas em Feedbacks\_NOTAS (8 aprovados, 11 revisar, 2 reprovados; etiquetas pronúncia, chiado, robótica) e da rodada 2 no celular (masculinas com toque robótico). `HIPNOLAB_PESQUISA\vozes_100_rodada4\gerar_rodada4.py`: 20 vozes × 10 tons (ASMR, sussurro no ouvido, sussurrado devagar, concentrado, comando, animado, triste, calma, entonação definida, natural) = 200 áudios, 200 frases diferentes (dormir, acordar, foco, ânimo, acolhimento); sussurros por LPC em numpy; limpeza de chiado; volume igualado; conferência por faster-whisper. Página `OUVIR_VOZES_4.html` (pagina_rodada4.py): play pausa os outros, notas dentro do HTML, feedback padrão que salva sozinho. Na fila do executor: ficha `hipnolab_vozes_rodada4_30nov` (prioridade 2, vaga pesada, GPU 4 GB).
- 27/11: PACOTE PORTÁTIL das vozes (rodadas 2 e 3) para o beta tester: `PROGRAMA\ferramentas\pacote_beta_vozes.py` (gera; páginas com MP3 embutido, abre em qualquer PC e celular) e `PROGRAMA\ferramentas\importar_avaliacao_beta.py` (traz a avaliação de volta ao `hipnolab.gep.sqlite` com o nome do avaliador; `--teste` grava numa cópia). Zips em `C:\Users\Douglas\Downloads\Feedbacks\03 - HIPNO-LAB (vozes de hipnose)\PARA_BETA_TESTER`; testes em `HIPNOLAB_PESQUISA\pacote_beta_tester`. Relatório: `27NOV_hipnolab_portatil\RELATORIO.md`.
- 22/11: caminhos das fichas do executor atualizados para `E:\PROJETOS\...` depois da reorganização do E: de 21/11.
- 21/11: levantamento da lista de domingo (`21NOV_levantamento_lista_domingo\HISTORICO_DESTA_CONVERSA.md`).

Quem mexer neste projeto: acrescente uma linha no histórico acima (data + o que fez + onde ficou).
