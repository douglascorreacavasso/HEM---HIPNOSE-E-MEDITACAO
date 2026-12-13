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
