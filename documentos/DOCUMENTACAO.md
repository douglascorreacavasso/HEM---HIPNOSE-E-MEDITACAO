# HEM - HIPNOSE E MEDITACAO — documentação

**Idealização e desenvolvimento:** Douglas Corrêa Cavasso
*Desenvolvido com apoio de ferramentas de inteligência artificial.*

## Apresentação

Programa de indução, hipnose e meditação, com roteiros, áudios e uma bancada de pesquisa sobre o que funciona em cada sessão.

## Recursos

- Roteiros de indução e meditação
- Sessões guiadas em áudio
- Bancada de pesquisa com material levantado
- Registro do que foi testado em cada sessão

## Estrutura do repositório

- `.gitattributes`
- `.gitignore`
- `DESENHO.md`
- `ESTADO.md`
- `ESTADO.md.antes_portatil_27nov`
- `HIPNOLAB_PESQUISA`
- `MATERIAL_BASE`
- `documentos`
- `fluxo_ideia.png`
- `index.html`

## Como executar

Ver README do repositório.

## Estado da documentação

Esta página foi montada a partir dos arquivos que já existiam no projeto
(README.md, readme.md, DESENHO.md, INDICE.md, ARQUITETURA.md, MANUAL.md, INSTALACAO.md, MANUAL_DO_PROTOTIPO.md). O que ainda falta para a entrega completa, segundo o protocolo:
instaladores compilados para Windows, Linux e macOS, testes de instalação em
ambiente limpo, relatório de homologação e capturas revisadas.


## 13/12/2026 — bancada web de preferências (experimental)

- Módulo `preferencias/`: mandala estática, orientação textual e pausa silenciosa, 30 segundos, interrupção manual e ao ocultar a página, avaliação de conforto, atenção e vontade de repetir (1–5). Não mede hipnotizabilidade ou transe; não é instrumento clínico. Duas avaliações por opção antes de comparar; desconforto exclui a opção da recomendação. Empates preservados.
- PT-BR/EN, exportação JSON voluntária, sem armazenamento persistente ou envio de respostas. Acessível pelo INDEX. Sem áudio automático ou luzes piscando.
- Homologação parcial: APROVADO — 3009 verificações de lógica JavaScript, sendo 9 casos dirigidos e 3.000 asserções em 1.000 cenários sintéticos (combinações repetidas); não são testes de navegador. NÃO TESTADO — interface real, dispositivos, exportação no navegador, integração desktop e instalação. Nenhum release de instalador publicado. O código desktop citado em DESENHO.md não está na árvore revisada; não foi substituído.


## 13/12/2026 — sincronização das correções de biblioteca no programa original

- Base: commit `c349dad08758f4f8aed5cc9e42c71c405cd6624d`, que trouxe o aplicativo original em `PROGRAMA/`. Foram mantidos os motores existentes e recuperado o uso do ícone original no INDEX.
- Salvamento atômico por arquivo temporário exclusivo e fsync; trava por processo, nomes únicos, edição de sessões homônimas, lixeira sem sobrescrita, restauração com validação de caminho e origem local. Interface com lixeira expansível e confirmação ao duplicar se houver alterações pendentes.
- Evidência: a suíte de 16 testes HTTP da consolidação local (incluindo 24 salvamentos concorrentes e 12 tentativas de restaurar o mesmo arquivo) foi reexecutada com sucesso no ambiente Linux antes da portabilidade. A versão publicada é um port incremental sobre o novo commit remoto; a suíte ainda precisa ser executada nesse checkout. Interface, concorrência entre processos e instaladores: NÃO TESTADO. MultiLab e demais lotes locais ainda não foram sincronizados integralmente.
- Regressão reproduzível: `python PROGRAMA/testes/test_biblioteca_http.py`, com dependências do programa instaladas. Usa pasta temporária, não a biblioteca real.


## 13/12/2026 — controle de ciclo do teste de sensibilidade

- Correção de reprodução após sair da tela: geração por teste invalida respostas atrasadas de preparação, quadro e análise. Cancelamento solicita interrupção do job de preparação quando seu ID é conhecido, sem prometer interromper trabalho já concluído. Interromper o teste não envia novas avaliações; uma análise já enviada pode concluir e gravar no servidor.
- Pausa e limpeza de mídia/URLs temporárias e teclas pressionadas; evita prévias concorrentes durante teste ou sessão principal. Mantém os motores e o desenho existentes.
- APROVADO: 100010 asserções de estado em 10.000 ciclos sintéticos e casos dirigidos, executadas sobre o módulo serializado; sintaxe do app.js verificada. Reproduzir com `node PROGRAMA/testes/test_ciclo_sensibilidade.js`.
- NÃO TESTADO: DOM real, áudio, webview, cancelamento HTTP efetivo, integração desktop e instaladores. O teste verifica a lógica de geração, não a execução de todos os fluxos da interface.


## 13/12/2026 — ciclo da reprodução principal e cinema

- Gerações independentes da sessão e do modo descartam preparações, renderizações e quadros atrasados; pedidos de cancelamento quando o ID chega após saída. A consulta periódica de job pode encerrar quando a geração deixa de ser vigente. Sem garantia de cancelamento de processamento já iniciado no servidor.
- Posição preservada entre modos, inclusive zero; avanço/retrocesso invalida quadros antigos; liberação de URLs e mídia no fechamento; confirmação de reprodução e retorno ao modo vivo em falha de cinema. Mantidos os dois pedidos de quadro em paralelo e o desenho original.
- APROVADO: 31 asserções em oito cenários do código real do player com DOM, mídia e HTTP simulados; sintaxe JavaScript. Reproduzir: `node PROGRAMA/testes/test_player.js`. Não é teste de navegador, áudio real, qualidade de vídeo ou instalação.


## 14/12/2026 — preferências por objetivo e recuperação de histórico

- Bancada web independente: geral, relaxamento, concentração e descanso; comparação e desconforto isolados por objetivo. Exportação JSON schema 2, leitura do schema 1 como histórico geral, validação integral antes de substituir mediante confirmação. Limites: 10.000 respostas e 2 MiB na interface. Não mistura preferência autorrelatada com profundidade de transe ou evidência clínica. Sem upload ou persistência automática.
- APROVADO: 60026 asserções em 10.000 cenários sintéticos e casos dirigidos; sintaxe JS verificada. Reproduzir: `node preferencias/test_engine.js`. NÃO TESTADO: interface em navegador, seletor de arquivos real e integração com grafo desktop. Nenhum motor desktop alterado.


## 14/12/2026 — importação de preferências no grafo GEP

- Aprendizado do desktop recebe, mediante confirmação, JSON das práticas breves v1/v2; o grafo guarda só contagens, somas e desconforto por objetivo e método, em nós `pratica.*`. Fotografias iguais (mesmo resumo, independentemente da ordem) são reutilizadas; históricos diferentes permanecem no grafo sem somar evidências entre fotografias. A última seleção é exibida. Não há envio externo, identificação pessoal nova ou alteração do pulso de transe.
- Transação SQLite única para nós, arestas, episódio e referência atual; validação integral antes da gravação. A rota nova exige contexto local, cabeçalho próprio e limite de 2 MiB. Não é proteção integral de todas as rotas antigas.
- Verificação nesta rodada: sintaxe JavaScript e ligação estática dos controles e rotas. Suíte Python adicionada (9 casos, incluindo rollback e validador GEP), ainda NÃO EXECUTADA neste ambiente: `python PROGRAMA/testes/test_preferencias_grafo.py`. Servidor, webview, SQLite real e instalação ainda precisam de homologação desta alteração.


## 14/12/2026 — isolamento e integridade dos lotes de voz

- Manifesto e pasta de trabalho únicos por lote OneCore, Piper e XTTS (inclusive segmentos internos XTTS). WAVs PCM são validados por cabeçalho e quantidade de amostras antes de publicar por substituição atômica. Em timeout ou falha parcial, só saídas válidas são retornadas. Arquivo anterior permanece intacto se a publicação falhar.
- Reserva pyttsx3 usa arquivo temporário próprio, trava dentro do processo e limpeza em finally; disponibilidade e descrição reconhecem os motores neurais mesmo sem voz do sistema. Chamadas sem destino explícito recebem pasta temporária exclusiva; quem recebe caminhos deve remover os arquivos/pastas quando não precisar mais deles. Mantidos perfis, ajustes, fluxo de reserva e assinaturas originais.
- APROVADO: 7/7 testes Python com workers simulados, arquivos WAV reais, 24 lotes concorrentes (48 WAVs com amostras conferidas), falhas parciais, truncamento e publicação interrompida. Sintaxe Python verificada. Reproduzir: `python PROGRAMA/testes/test_tts_isolamento.py`. Código de voz e suíte publicados conferidos com os hashes dos arquivos testados.
- NÃO TESTADO: subprocessos reais de síntese (execução indisponível no ambiente), qualidade de voz, modelos/GPU, Windows e instaladores. Dois chamadores que escolham explicitamente o mesmo destino continuam compartilhando esse destino; a última publicação válida vence. Não houve retreinamento.


## 14/12/2026 — dinâmica da mixagem estéreo

- Corrigida a interpolação do limitador nos limites dos blocos; o ganho de cada canal permanece comum, sem modificar o balanço estéreo, e o pico amostral respeita o teto dentro da tolerância numérica. Validação de teto e tempos; lookahead limitado ao tamanho do sinal; solta zero tratada.
- Fades agora funcionam mesmo quando a duração solicitada supera metade da sessão. A duração é limitada ao comprimento do sinal e os fades podem se sobrepor, reduzindo o nível de sessões muito curtas. Sem mudança dos controles ou valores padrão.
- APROVADO: 7/7 testes Python/NumPy 2.3.5, incluindo 10.000 sinais estéreo sintéticos e 257 posições de pico, preservação de canais, sinais abaixo do teto, fades e parâmetros inválidos. Hashes Git dos arquivos publicados conferidos com os arquivos testados. Reproduzir: `python PROGRAMA/testes/test_audio_dinamica.py`.
- NÃO TESTADO: escuta humana, sessões completas, hardware, picos entre amostras (true peak), exportação final ou integração MultiLab. O teste usa arrays finitos float32 e não mede percepção auditiva. Nenhum motor removido.


## 14/12/2026 — emendas de música e medição de canais

- Substituída a soma de amostras nas emendas por crossfade de ganho complementar (até 0,5 s, limitado a metade da faixa). Preserva o estéreo, evita sobreposição tripla e limita o pico da emenda ao pico do material original por canal. A duração da sessão e o modo sem loop permanecem inalterados.
- FFmpeg decodifica apenas até a duração pedida, sem entrada interativa; valida tamanho de PCM e valores finitos. A análise usa todos os intervalos de cada canal, inclusive a última amostra, e RMS com todas as amostras em blocos.
- APROVADO: 7/7 testes Python, 5.000 variações sintéticas de loop, decodificação real FFmpeg de WAV estéreo com nome Unicode, teste de pico na cauda e RMS. Reproduzir: `python PROGRAMA/testes/test_audio_loop.py`. Hashes dos blobs conferidos com os arquivos testados localmente.
- NÃO TESTADO: avaliação auditiva, outros codecs, sessões longas completas e instaladores. Decodificação continua em memória; o crossfade altera a cadência da repetição, não constitui sincronização musical por BPM. Nenhuma mudança nos parâmetros de indução.


## 14/12/2026 — inicialização e diagnóstico sem reinstalação desnecessária

- Corrigidos os destinos de GOTO ausentes no INICIAR.bat. Seleção do Python 3.10+, verificação após instalação e retorno de erro quando não é possível iniciar. Mantida a janela nativa pelo pythonw quando presente. O inicializador Bash usa o mesmo fluxo, com caminhos entre aspas e conferência rápida antes de reparar.
- `instalar.py --verificar-inicio` importa somente dependências obrigatórias; não instala pacotes, cria atalhos ou grava relatório. `--so-conferir` não cria ambiente ausente nem grava o relatório do instalador. A instalação completa permanece disponível explicitamente; dependências opcionais ausentes não forçam reinstalação em toda abertura. Isso não é um diagnóstico de todos os motores.
- APROVADO: 6/6 testes Python, incluindo três execuções do Bash com intérprete simulado (ambiente pronto, reparo e falha) em caminho com espaços e exclamação; validação estática dos rótulos BAT, compilação sintática Python e bash -n. Reproduzir: `python PROGRAMA/testes/test_inicializadores.py`. Hashes dos quatro arquivos de código/teste coincidem com os testados.
- NÃO TESTADO: CMD real no Windows, macOS, instalação limpa de pacotes, reparação de um interpretador virtual que não executa, WebView2 e EXE. O lançador C# original não foi alterado nem recompilado; continua abrindo diretamente quando encontra pythonw. Não se trata de instalador binário homologado.


## 14/12/2026 — robustez da geometria das mandalas 3D

- O cálculo de normal conserva o método anterior quando válido; caso os três vértices escolhidos coincidam ou sejam colineares, usa o vetor de área do contorno completo. Contornos com área vetorial nula ou coordenadas não finitas são descartados e sinalizados no diagnóstico. Raio de esfera não finito também é sinalizado.
- Validação das quinze variações do catálogo antes de gerar a cena. As 28 receitas, 15 estratégias, paletas, iluminação e câmera foram mantidas. A validação não é um detector geral de autointerseção ou um Z-buffer; contornos não planos com cancelamento de área vetorial podem ser descartados.
- APROVADO: 6/6 testes do módulo geométrico em Python, incluindo 10.000 rotações determinísticas, 30.000 asserções nessas rotações, faces coincidentes/colineares, degeneradas e limites de variação. Reproduzir: `python PROGRAMA/testes/test_geometria_mandala.py`. Hashes do módulo e da suíte conferidos com os executados localmente.
- NÃO TESTADO: renderização das 43 cenas reais, desempenho por quadro, imagens antes/depois, interface e instalação. A ligação no motor foi revisada no código, não executada nesta rodada.


## 14/12/2026 — otimização e regressão visual do catálogo 3D

- Reduzidas alocações e operações repetidas no cálculo das normais, mantendo a seleção histórica de três vértices e a validação da área do contorno. Nenhuma receita, paleta ou ajuste de câmera alterado.
- Executado com Python 3.13.5 e Pillow 12.3.0: 28 receitas + 15 variações, dois tempos (0 e 3 s), duas inclinações (0 e 55 graus), 240×240, Dourado Real. 86 cenas passaram no diagnóstico geométrico e 172 pares de imagens foram idênticos byte a byte. 125.374 peças desenhadas por versão ao todo. Suíte 2/2 aprovada, em 4,141 s. Reproduzir: `python PROGRAMA/testes/test_catalogo_mandala.py`.
- Medição exploratória local, com cenas pré-construídas, incluindo diagnóstico e desenho: 2,217 s na referência e 1,466 s na otimização (aprox. 34% menor tempo). Uma única medição por versão, não representa FPS ou desempenho do programa completo. Hashes do motor mandala3d.py reconstruído e do módulo de referência conferidos com o GitHub; arquivos novos conferidos antes da publicação.
- NÃO TESTADO: todas as 30 paletas, outras sementes e tempos, resolução alta, WebView2, GPU, sincronização audiovisual ou instalação. Não é detecção geral de interseções.


## 14/12/2026 — modo aula interativo no desktop

- Botão Modo aula na barra superior; 16 etapas com instruções, destaque de controles, progresso, voltar, avançar, mostrar a tela e fechar/ESC. O guia navega pelas telas existentes sem clicar nas ações, gerar sessões, iniciar testes, reproduzir mídia, salvar ou exportar. Navegação silenciosa do guia; fechamento automático ao iniciar reprodução, sensibilidade ou avaliação. Não guarda progresso nem dados pessoais.
- APROVADO: 5109 asserções executadas sobre o módulo de estado serializado, 1.000 ciclos de abertura/avanço/retorno/fechamento, todos os 16 IDs de destino e páginas existentes no HTML, limites de navegação e bloqueio durante operações. Sintaxe JS verificada. Reproduzir: `node PROGRAMA/testes/test_guia.js`.
- NÃO TESTADO: navegador ou WebView2 real, rolagem e posição visual do painel, acessibilidade por leitor de tela, integração gráfica e instaladores. A navegação usa os callbacks originais das páginas, que podem carregar dados ou gerar prévias visuais; não é um modo de sandbox. Nenhum motor removido.


## 14/12/2026 — ciclo da prévia visual

- A prévia somente prepara quadros na tela de edição visual, e é suspensa no player. Alterações invalidam imediatamente os pedidos e os quadros anteriores; debounce de 250 ms, geração por configuração e geração de quadro para pausa/retomada. AbortController cancela a leitura de quadros no cliente; respostas atrasadas são ignoradas, incluindo blobs. IDs expirados são renovados; falhas têm intervalo de nova tentativa. URLs de blobs são revogadas na troca e saída. QPS passa a ser calculado pelo intervalo real.
- APROVADO: 3050 asserções em oito cenários dirigidos (incluindo 1.000 ciclos de ativação/desativação), com temporizadores, rede, cancelamento e quadros simulados. Sintaxe JavaScript validada. Reproduzir: `node PROGRAMA/testes/test_ciclo_previa.js`. Nenhum motor geométrico ou configuração de sessão alterado.
- NÃO TESTADO: navegador/WebView2 real, servidor de quadros, memória medida ou desempenho visual. Abortar a leitura do cliente não garante interrupção de renderização no servidor; preparações HTTP já enviadas podem terminar, mas não reativam a prévia. Pausa mantém a última imagem até alteração da configuração ou saída da tela.

- Regressão adicional do player: 34 asserções aprovadas no código do player recuperado após o commit da prévia, com interface/mídia/HTTP simulados. Inclui suspensão e retomada da prévia ao abrir/fechar o player.


## 14/12/2026 — integridade do editor e rascunhos durante salvamento

- Um salvamento por vez na interface. Snapshot JSON independente, geração da sessão e revisão das alterações impedem que uma resposta tardia substitua o conteúdo atualmente editado. Quando a mesma sessão muda durante a gravação, mantém o novo conteúdo não salvo e atualiza apenas a referência ao arquivo confirmado pelo servidor. Uma resposta de outra sessão não altera a sessão atual. Falhas e respostas inválidas não descartam o rascunho.
- Rascunho local com debounce de 600 ms, invalidado na troca de sessão e atualizado imediatamente ao concluir salvamento, trocar sessão, ocultar ou fechar a página. Exclusão iniciada durante salvamento é bloqueada; exclusão do arquivo ativo mantém o conteúdo editável e o rascunho.
- APROVADO: 4040 asserções em oito cenários executando os trechos reais do editor (1.000 corridas de edição/salvamento), com DOM, storage, temporizadores e HTTP simulados. Sintaxe JS validada. Reproduzir: `node PROGRAMA/testes/test_salvamento_editor.js`.
- NÃO TESTADO: WebView2 real, persistência local em caso de falta de espaço/permissão, encerramento abrupto do processo e múltiplas janelas ou instâncias. O salvamento já enviado pode terminar após a troca de sessão; a proteção não cancela a gravação no servidor. Não há merge automático de arquivos reabertos durante um salvamento. O segundo pedido de salvamento durante a gravação é recusado, e o usuário pode salvar novamente após a confirmação. Sem mudança no motor ou formato de sessão.


## 14/12/2026 — integridade do histórico de avaliações

- Arquivo ausente inicia histórico vazio; arquivo ilegível, formato inválido, notas fora da faixa e constantes JSON não finitas não são confundidos com ausência. A gravação é recusada e o original preservado integralmente. Gravação com temporário exclusivo na mesma pasta, flush/fsync, substituição atômica e limpeza. Mantida a trava dentro do processo e o cálculo histórico de pontuação.
- Sugestões ficam indisponíveis sem avaliações válidas; opções vazias são ignoradas. Sessão Mágica mantém os padrões existentes quando não há sugestão e informa o motivo. Painel e aprendizado mostram o aviso. A resposta tardia do botão de sugestão não modifica uma sessão trocada/editada nem aplica resultado após sair da tela.
- APROVADO: 7/7 testes Python sobre a fonte de aprendizado de hash idêntico ao GitHub antes da alteração, incluindo 10 documentos inválidos preservados byte a byte, 80 avaliações concorrentes, falha simulada de substituição, permissão de leitura e 1.000 sementes de sugestões. Hashes dos arquivos publicados correspondem aos executados. 23 asserções JS com DOM/HTTP simulados no handler real. Sintaxe JS aprovada. Reproduzir: `python PROGRAMA/testes/test_aprendizado.py` e `node PROGRAMA/testes/test_sugestao_editor.js`.
- NÃO TESTADO: servidor completo, WebView2, múltiplos processos gravando o mesmo arquivo, interrupção elétrica, recuperação automática de arquivo corrompido. Optei por bloquear gravações em qualquer histórico inválido, sem excluir registros e sem tentar reparar automaticamente. O escore continua sendo autorrelato, não evidência clínica.


## 14/12/2026 — integridade da avaliação de sessão

- O player entrega a cópia da sessão reproduzida antes de liberar seus dados. O formulário mantém uma cópia independente e mostra o nome da sessão; avaliação manual captura a sessão do editor. Nota, profundidade e comentário são reiniciados apenas ao abrir uma nova avaliação. Envio único em andamento e bloqueio dos controles enquanto aguarda. Erros preservam os campos e exibem aviso para conferir o histórico antes de reenviar. A avaliação continua voluntária.
- Testes executados: 4032 asserções no trecho real da avaliação, incluindo 1.000 ciclos de abertura/envio/fechamento, falhas, tentativa de duplicação e alterações do editor; 38 asserções no trecho real do player com verificação do vínculo da sessão. DOM, rede e mídia simulados. Sintaxe JS validada. Reproduzir: `node PROGRAMA/testes/test_avaliacao_editor.js` e `node PROGRAMA/testes/test_player.js`.
- Limites: não há garantia de idempotência no servidor quando a gravação sucede mas a resposta se perde; não reenviar automaticamente. WebView2 real, encerramento do programa, persistência e execução do grafo não foram testados. Nenhum motor, fórmula de pontuação ou dados existentes alterados.


## 14/12/2026 — reenvio idempotente de avaliações

- A interface gera um identificador aleatório de 128 bits por pedido, mantém o conteúdo original enquanto não houver confirmação e permite repetir exatamente o mesmo pedido. Os campos ficam bloqueados durante a confirmação; fechar sem confirmação exige aviso. Não há reenvio automático.
- O histórico guarda identificador e impressão SHA-256 do conteúdo original, junto ao registro, na mesma gravação atômica. Sob a trava do processo, repetição com impressão igual devolve o registro existente sem nova avaliação; reutilização do identificador com conteúdo diferente é rejeitada. Clientes antigos sem identificador continuam funcionando. O servidor chama o aprendizado do grafo somente para um registro novo.
- Executadas 6034 asserções JS no formulário real com rede/DOM/gerador de IDs simulados, incluindo 1.000 ciclos, resposta perdida e reenvio idêntico. Sintaxe JS verificada. Adicionada suíte Python de sete testes (incluindo 100 chamadas concorrentes), **não executada**: ambiente de execução Python indisponível nesta rodada. Reproduzir: `python PROGRAMA/testes/test_avaliacao_idempotente.py` e `node PROGRAMA/testes/test_avaliacao_editor.js`.
- Limites: a trava protege um processo, não instâncias independentes. O identificador pendente fica na memória da janela; após fechá-la não existe recuperação automática desse pedido. Histórico JSON e grafo não compartilham transação: falha após persistir a avaliação pode deixar o reforço ausente, e o reenvio não o repete. Servidor real e WebView2 não homologados. Sem alterações de pontuação ou motores.


## 14/12/2026 — concorrência entre instâncias do histórico

- A gravação do histórico usa a trava existente de threads e uma trava de arquivo do sistema operacional, em `aprendizado.json.lock`, mantida durante leitura, deduplicação e substituição atômica. Implementações POSIX (flock) e Windows (msvcrt). Aguarda até dez segundos por outra instância; timeout preserva o histórico. O arquivo de trava permanece para evitar corridas entre descritores abertos; não é um indicador de bloqueio ativo.
- APROVADO em Linux com Python 3.13.5: 3/3 testes de processos reais (oito escritores, 320 chamadas concorrentes: 160 IDs distintos e 160 reenvios de um ID comum, mais um registro legado; resultado 162 registros, sem perda ou duplicação), timeout, encerramento forçado do detentor da trava e liberação após exceção. Também executados os 7/7 testes de idempotência do lote anterior, incluindo 100 chamadas em threads. A suíte de idempotência e o motor base conferidos por hash Git; motor novo e teste de processos conferidos com os arquivos testados antes de publicar. Reproduzir: `python PROGRAMA/testes/test_aprendizado_processos.py` e `python PROGRAMA/testes/test_avaliacao_idempotente.py`.
- Limites: Windows e macOS ainda não executados; bloqueio cooperativo para instâncias atualizadas que acessam o mesmo arquivo local, não protege contra editores externos, versões antigas ou sistemas de arquivos remotos sem semântica equivalente. Grafo GEP não integra a transação do JSON. Nenhuma avaliação real de usuário usada nos testes; nenhum motor removido.


## 14/12/2026 — integridade do cache de voz na exportação

- Banco de falas verificadas e cache só são reutilizados se contiverem WAV PCM16 mono/estéreo completo. Arquivo inválido do banco é preservado, mas não utilizado; cache inválido é regenerado quando a síntese consegue produzir áudio compatível. O mixer também confere a quantidade de amostras e usa PCM little-endian com escala 32768. A cópia temporária é validada antes de substituir o cache atomicamente. A pasta do lote de síntese é limpa mesmo se houver exceção. WAV ilegível é informado no progresso.
- APROVADO: 7/7 testes Python com arquivos WAV reais e processamento NumPy, síntese simulada (regeneração, prioridade do banco, reutilização, formatos inválidos/truncados, falhas de publicação e limpeza). Código base conferido com o hash remoto; arquivos publicados conferidos com os hashes testados. Reproduzir: `python PROGRAMA/testes/test_cache_voz.py`.
- Limites: dependências de apoio usadas nos testes vieram do pacote consolidado local; não foi executado um checkout integral atualizado. Sem teste de modelos neurais reais, Windows ou exportação MP4 completa. A identidade do motor efetivamente utilizado em fallback continua sem distinção na chave de cache; não foi alterada a política de seleção de voz. Validação de formato não comprova pronúncia nem conteúdo da fala. Nenhum motor removido.


## 14/12/2026 — origem do motor de voz e cache v2

- A síntese em lote mantém a API de caminhos WAV e aceita lista opcional de motores realmente acionados por frase. O retorno de lote parcial é tratado sem deslocar índices. Cache novo separado por motor esperado; somente gravações desse motor são reutilizadas. Voz de reserva continua disponível no áudio corrente, sem ocupar a chave neural. Arquivos antigos não são apagados, mas não são reutilizados pelo novo cache. O banco de falas verificadas mantém sua prioridade e formato.
- Áudio gerado é decodificado antes de publicar o cache, permitindo continuar quando a gravação em disco falha. Aviso registra motor de reserva ou cache indisponível. Identificação refere-se ao ramo XTTS/Piper/OneCore/SAPI5, não certifica o locutor efetivo nem a pronúncia.
- APROVADO: 6/6 testes Python (0,039 s), trabalhadores simulados e WAV/NumPy reais, lote misto/parcial, perfil neural ausente, cache antigo, recuperação do motor neural e falha de publicação. Hash do trecho alterado de TTS, arquivo de exportação integral e nova suíte conferidos com os executados. O restante de TTS e dependências de apoio no teste veio do pacote consolidado anterior. Suíte anterior do cache adaptada à assinatura e ao caminho v2, ainda não reexecutada nesta rodada. Reproduzir: `python PROGRAMA/testes/test_origem_voz.py`.
- Limites: sem execução real dos modelos, WebView2, Windows ou exportação completa. Não há validação da identidade do falante dentro do próprio motor nem da origem dos arquivos históricos do banco verificado. Cache legado pode consumir espaço até limpeza normal. A escolha de não reutilizar fallback aumenta o custo de síntese enquanto o motor desejado estiver indisponível. Nenhum motor removido.


## 14/12/2026 — análise espectral estéreo

- FFT independente por canal e média das potências, sem cancelamento por soma de sinais em oposição de fase. Escala absoluta de −80 a 0 dBFS de amplitude de senoide, janela de Hann com normalização, faixa de 30 Hz a 16 kHz logarítmica. Trechos curtos têm preenchimento por zeros até 4096 amostras; não aumenta a resolução física do trecho. Silêncio fica no nível mínimo. FFT em grupos de até 32 colunas, sem matriz de todos os quadros estéreo simultaneamente. Mantida a paleta original.
- O servidor não publica PNG vazio e as duas telas ocultam a imagem quando não houver espectro. Legenda da escala incluída. 8020 asserções JS executadas na função real de apresentação, com DOM simulado e 1.000 ciclos por tela. Sintaxe JS validada. Suíte Python com seis casos adicionada, **não executada nesta rodada**: ambiente Python/container indisponível. Reproduzir: `python PROGRAMA/testes/test_espectrograma.py` e `node PROGRAMA/testes/test_espectrograma_ui.js`.
- Limites: não houve renderização PNG real nem medição de memória, tempo, exatidão numérica, execução do servidor ou homologação WebView2. O espectro usa janelas amostradas, podendo omitir eventos breves entre janelas; não é medição de loudness ou diagnóstico clínico. Nenhum processamento da mixagem ou áudio exportado foi alterado.


## 14/12/2026 — homologação numérica e resolução espectral

- Executados os seis testes Python pendentes do lote 27 na implementação anterior; todos aprovados. Em seguida, identificados tons estreitos nos agudos que desapareciam entre pontos da escala logarítmica. O novo cálculo mantém a interpolação central e registra o pico de cada faixa logarítmica, sem somar canais. Valida finitude em todo o áudio, inclusive entre janelas amostradas. Reutiliza a FFT de posições repetidas, mantendo o tamanho da imagem. Legenda esclarece o pico por faixa da energia média dos canais.
- Python 3.13.5, NumPy 2.3.5 e Pillow 12.3.0: 10/10 testes na implementação atual (0,844 s), incluindo 1.484 tons alinhados a bins de 30 Hz–16 kHz, com amplitude 0,5, picos a −6,0206 dBFS dentro da tolerância de 0,001 dB. Tons nos bins 1300 e 1468 antes apareciam no piso de −80 dBFS e agora são visíveis a −6,0206 dBFS. PNGs reais decodificados, silêncio, oposição de fase, trechos curtos, entradas inválidas e altura unitária verificados. Testes originais e atualizados conferidos por hash, assim como os trechos integrais de análise/PNG antes e depois. A execução isolou essas funções com NumPy e SR=44100, sem executar o restante do aplicativo.
- Medição exploratória: áudio estéreo de 4096 amostras e 900×256, mediana de cinco chamadas, 96,54 ms antes e 0,66 ms depois; de 900 janelas idênticas calculadas para uma. Não representa ganho em sessões longas ou no programa inteiro. Reproduzir: `python PROGRAMA/testes/test_espectrograma.py`.
- Limites: picos por faixa não são energia integrada de toda a banda; a FFT e a amostragem temporal continuam limitando resolução, e eventos entre janelas podem não aparecer. Sem teste do servidor completo, WebView2, dispositivos, exportação integral ou instaladores. Nenhuma alteração no áudio de saída.


## 15/12/2026 — central de regressão multiplataforma

- Executor local: `node PROGRAMA/testes/executar_testes.js`. Descobre suítes Python e JavaScript próprias e preferências web; não executa MATERIAL_BASE. Subprocesso, raiz/cache/grafo temporários por suíte e timeout de 180 s. Continua após falhas, retorna código não zero quando necessário e gera relatório JSON opcional via HEM_TEST_RELATORIO. HEM_TEST_PYTHON permite escolher Python. Requer Node e dependências do núcleo.
- Workflow Windows/Linux/macOS com Python 3.12, Node 22, relatório por sistema, sem baixar modelos de voz. Permissão de leitura. 43 asserções do executor aprovadas em V8 com filesystem/subprocessos simulados. Execução nativa e resultados do workflow pendentes; ambiente local indisponível. Não é sandbox: caminhos absolutos legados de modelos e ferramentas podem ser consultados pelo programa. Não homologa GUI, WebView2, vozes reais ou instaladores.


## 15/12/2026 — correção da primeira regressão multiplataforma

- Execução GitHub Actions 49461414492 do commit a13f9300: Linux e macOS passaram; Windows 22/24 suítes. Logs apontaram três erros no cenário Bash (iniciador destinado a POSIX, executado no Windows) e quatro erros de limpeza de SQLite com WinError 32. As outras 22 suítes do Windows passaram, incluindo áudio, cache, concorrência e geometria. Não houve falha de asserção matemática nos dois grupos com erros.
- O validador GEP agora fecha explicitamente a conexão SQLite mesmo em exceção, usa URI de leitura escapada e lê tabelas numa única transação. Os testes do importador fecham explicitamente suas conexões, preservando commits/rollbacks, e incluem remoção do banco após leitura bem-sucedida e após erro, com nome contendo caracteres reservados de URI.
- O teste POSIX permanece ativo em Linux/macOS. Windows recebe teste do BAT real, em venv sem pip, com scripts de instalação e aplicação simulados, cobrindo pronto/reparar/falhar em caminho com espaço, acento e exclamação. Não executa pythonw ou GUI, nem instala dependências. Nenhum inicializador de produção removido ou alterado.
- Alterações publicadas para nova execução da matriz. Resultado da nova versão depende dos logs do GitHub Actions; não declarar homologação antes de confirmar. Sem mudança no esquema GEP nem em dados pessoais.


## 15/12/2026 — lançador Windows e compilação protegida

- GitHub Actions 49462094891, commit 83646ca2: execução concluída com sucesso nos três sistemas (24 suítes por sistema). Correções de SQLite e inicializador Windows confirmadas na matriz anterior.
- HIPNO-LAB.exe passa a chamar conferência local de dependências antes de iniciar pythonw, em processo sem console, com limite de 60 s. Se o ambiente falhar, chama INICIAR.bat para diagnóstico/reparação. O novo atalho sem EXE aponta para BAT. Atalhos preexistentes permanecem até refazer.
- Compilação procura csc Framework64/Framework, gera saída temporária na pasta do aplicativo, verifica retorno e assinatura mínima MZ e só então substitui o EXE. Falha mantém o EXE anterior, sem retornar esse caminho como build atualizado. O teste de timestamp permanece para reutilização. Não é verificação completa de integridade PE.
- Nova suíte: quatro testes de publicação simulada e um teste de compilação C# real no Windows. Resultado da nova matriz pendente; nenhum binário publicado neste commit. A janela WebView2 e o lançamento real do EXE continuam pendentes. Não foi alterado o design, motor de áudio ou geometria.


## 15/12/2026 — distribuição automatizada de teste

- Matriz 49469078051 (e1061c58) concluída com sucesso nos três sistemas, inclusive compilação C# Windows. Novo empacotador usa arquivos versionados permitidos, inclui motores e ferramentas de código, exemplo de sessão e ícones, exclui históricos, índices de falas, dados de usuário, ambientes virtuais, backups e material de pesquisa. Windows exige compilação nativa do lançador; Linux/macOS mantêm scripts de inicialização com permissão de execução no ZIP.
- ZIP com manifesto de tamanhos e SHA-256 por arquivo, CRC, verificação antes de substituição e checksum externo. Workflow só monta os três pacotes se toda a matriz de regressão passar, em main (não PR). Artefatos com retenção de 30 dias; página e README apontam para Actions, sem afirmar disponibilidade de binário ainda não confirmado.
- Quatro testes novos sobre seleção, três formatos de pacote, falha sem sobrescrita e detecção de adulteração. Nova execução da matriz necessária para validar código e geração dos artefatos. Pacotes dependem de Python e instalação inicial de bibliotecas, não são instaladores autônomos, assinados ou homologados em GUI. Modelos de voz e MultiLab V4 externos não incluídos. Não houve remoção de arquivos no repositório.


## 15/12/2026 — teste integrado do pacote extraído

- Nova etapa de distribuição: valida manifesto do ZIP, extrai em pasta temporária, executa app/main.py sem janela em porta dinâmica de loopback e verifica ping, status, HTML e recursos CSS/JS/ícone, catálogos, sessão de exemplo, salvamento/reabertura/lixeira/restauração de sessão sintética e geração/decodificação de JPEG de uma mandala 3D. Usa dados/grafo/cache temporários e finaliza o processo ao concluir ou falhar. Relatório smoke.json acompanha artefato somente se o teste passar. A verificação executa o Python do ambiente de CI, não o lançador gráfico ou a instalação inicial.
- Estado ao preparar esta revisão: execução do lote anterior 49470040663 ainda em andamento; Linux e Windows passaram na regressão, macOS ainda não concluído. Novos testes integrados ainda não executados. Não afirmar publicação dos ZIPs sem confirmar a execução e artefatos.
- Limites: não é teste de WebView2, playback, dispositivos, vozes reais, exportação integral ou instalação autônoma. Processo de teste é encerrado explicitamente; não homologa fechamento normal da janela. Nenhum motor ou dado original alterado.
