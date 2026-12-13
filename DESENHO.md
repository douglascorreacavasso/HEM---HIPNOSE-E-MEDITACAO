# 13 – hipnose e meditação

*Pasta criada pelo Claude em 13/11/2026. Texto do Douglas copiado do documento "LISTA DESENVOLVER DOMINGO" (v5) sem mudar palavras; o resto é organização e sugestão.*

**Estado:** já existe (desenho atual abaixo)

## Regras
- Vale o processo geral: ver `00 - LEIA-ME.md` na pasta de cima.
- Programa já existe: rever e retestar.
- Bancada própria: 10 atacantes por 100 mil ciclos, 1 milhão de cenários e 50 atacantes por 10 mil ciclos.
- Falta: detectar qual indução funciona melhor para a pessoa e o sistema de sons.

## Fluxo da ideia (sugestão)
![fluxo da ideia](fluxo_ideia.png)

## Desenho atual (o que existe hoje)

### Local: `D:\PROGRAMAS\MY_AI\02_MODELOS_MOTORES_E_GERACAO\AutoHipnose\AutoHipnose`
(não foi movido; só inventariado)

- Total (sem .venv, node_modules, backups): 42 arquivos, 22.1 MB
- Tipos: .py 28, .txt 3, .command 1, .bat 1, .sh 1, .md 1, .ps1 1, .css 1, .js 1, .html 1

| Item | Tipo | O que diz o próprio arquivo |
| --- | --- | --- |
| `app/` | pasta (54 arq.) |  |
| `midia/` | pasta (2 arq.) |  |
| `saida_audios/` | pasta (0 arq.) |  |
| `saida_videos/` | pasta (2 arq.) |  |
| `sessoes/` | pasta (1 arq.) |  |
| `INICIAR.bat` | arquivo |  |
| `instalar.py` | arquivo | instalar.py - INSTALADOR/VERIFICADOR do HIPNO-LAB (Windows 10+, Linux, macOS). |
| `LEIA-ME.md` | arquivo | 🌀 Estúdio de Auto-Hipnose |
| `requirements.txt` | arquivo |  |

## Descrição do Douglas

*[+] Descrição do Douglas*
Esse de hipnose é um programa que já existe e a gente já está trabalhando nele. Ele permite criar mandalas, meditação guiada, entrar em transes, induzir a transes, mexe com iDozer, que são sistema de indução a estados simulados através de vibrações, e ele permite fazer a mistura de todos eles para induzir em transes. Você pode direcionar qual que é o objetivo do transe, fazer variações e encontrar a melhor variação. Tem sistema de aprendizado de máquina tanto na criação quanto no melhor que induz ao transe. Falta adicionar sistema de identificação de qual o melhor que induz a pessoa ao transe. Também sistema de sons. Então ele vai fazer uma lista de questionário e analisar as respostas do usuário. Simples. Marcação simples e teste bem simples. Ele emite uma imagem e o usuário pergunta. E eu pergunto para o usuário. Uma série de listas de perguntas em questão de se isso está sendo agradável para ele e se ele sente vontade de ficar olhando para a tela com isso. Coisas do gênero. Faça uma longa pesquisa sobre os assuntos e sobre listas de perguntas justamente para estar identificando esses padrões do usuário, para melhor facilitar ele entrar no transe. Para estar acrescentando a esse programa. Tem que ser revisto e retestado esse programa. Depois que eles levantaram tudo isso aí e algumas novas telas, justamente essas daí de detecção do estado melhor do usuário, deve ser rodado uma mesa de 10 atacantes da ideia. E você deve defender a ideia por 100 mil ciclos e fazer os ajustes. Depois rodar mais uns 1000 cenários, não, 1 milhão de cenários diferentes, testando todas as ferramentas, melhorando, acrescentando ferramentas novas e funcionalidades novas nele. Depois vou dar mais uma bateria de uma mesa com 50 atacantes, focados cada um em pontos diferentes e ferramentas diferentes, por 10 mil ciclos, antes de finalizar.

## Pesquisas (internet e GitHub)

- [Escala Stanford (SHSS:C)](https://en.wikipedia.org/wiki/Hypnotic_susceptibility) – considerada a referência para medir o quanto a pessoa entra em transe; base para o questionário de detecção.
- [Escala Harvard (HGSHS:A) e versão curta](https://www.researchgate.net/publication/382757361_HGSHS-5G-First_results_with_the_short_version_of_the_test_for_the_Harvard_Group_Scale_of_Hypnotic_Susceptibility_and_a_comparison_with_the_full_version) – aplicada em grupo; a versão curta (5 itens) serve de molde para um teste rápido na tela.
- [Escala Elkins (EHS)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4503250/) – pontuação contínua e boa concordância com a Stanford (r = 0,82); a mais fácil de adaptar.
- [Hipnotizabilidade na clínica](https://pmc.ncbi.nlm.nih.gov/articles/PMC10584359/) – revisão de como as escalas são usadas na prática.
- [NeuralBeat](https://github.com/Aegean-E/NeuralBeat) – gerador em Python de batidas binaurais, monaurais e isocrônicas (AGPL).
- [TrueZen](https://github.com/ronininvestigator556/truezen) – estúdio de mesa com camadas de batidas e sessões prontas de meditação.
- [jeromeetienne/binaural_music](https://github.com/jeromeetienne/binaural_music) – gera tons binaurais e isocrônicos direto no navegador, sem servidor.
- [DeepWave](https://github.com/mandres747/DeepWave) – Android, offline, binaural + isocrônico + Solfeggio (GPL-3.0).
- [ArtBIT/html5-mandala](https://github.com/ArtBIT/html5-mandala) – mandala com simetria configurável a partir de imagem, com animação e exportação de vídeo (MIT).
- [supermattydomain/Mandala](https://github.com/supermattydomain/Mandala) – gerador interativo de mandalas em JavaScript (GPL-3.0).

## Próximos passos (processo geral)
1. Pesquisa completa (net + GitHub) e mimetismo das ferramentas.
2. Desenho da arquitetura detalhada nesta pasta.
3. Bancadas de ataque (50 mil/15 agentes; 1 milhão de cenários; 100 mil/30 agentes) ou as do projeto.
4. Revisão final e entrega para teste do Douglas.