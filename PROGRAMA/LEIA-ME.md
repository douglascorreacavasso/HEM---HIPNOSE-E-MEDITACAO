# 🌀 Estúdio de Auto-Hipnose

Programa local (roda offline no seu PC) para criar sessões de **auto-hipnose e
auto-programação**: mandala hipnótica + frequências sonoras + voz guiada +
imagem de foco + frases/afirmações com timing detalhado. Exporta tudo em **MP4
longo com áudio**.

Motor visual reaproveitado do seu projeto Mega (`mandala_transe.py`): 46 estilos,
30 paletas, 31 fundos, glow, rastro e respiração.

---

## Como rodar (Windows)

1. Ponha esta pasta onde quiser (ex.: `C:\AutoHipnose`).
2. Dê **duplo clique em `INICIAR.bat`**.
   - Na 1ª vez ele cria o ambiente virtual e instala tudo (demora um pouco).
   - Nas próximas, abre direto.
3. Precisa ter **Python 3.10+** instalado com "Add Python to PATH" marcado.

---

## O que dá pra fazer

**Menu:** Criar nova · Importar · Biblioteca (lê todas as sessões da pasta).

**No editor, 5 seções:**

1. **Geral** — nome, modo (transe/guiado), objetivo (o que você quer vibrar,
   estilo "O Segredo"), imagem de foco de fundo + opacidade.
2. **Frases** — lista de afirmações/comandos. Cada frase tem duração, pausa,
   repetições, padrão de respiração e chakra opcional. Botão para carregar a
   **Abertura de Chakras** (7 frases com cor/frequência/mantra prontos).
3. **Mandala** — estilo, paleta, fundo, respiração, velocidade, rastro.
4. **Frequência** — binaural / isocrônico / tom puro / off, faixa cerebral
   (Delta→Gamma), portadora, solfeggio (432/528…), volume, ruído rosa.
5. **Voz** — 3 modelos, velocidade (lento = hipnótico), volume, pausa.

**Botões:** Salvar · Reproduzir (tela cheia ao vivo) · Exportar MP4.

---

## ⚠️ Verdades técnicas (sem enrolação)

- **Frequências são reais.** Geradas por síntese matemática (numpy). Binaural
  **exige fones de ouvido** (o efeito é a diferença entre os dois ouvidos).
  Isocrônico funciona em auto-falante. Isto é processamento de sinal, não é
  arquivo de internet.

- **As "3 vozes AI" usam o TTS do Windows (SAPI5), offline.** Voz de AI nível
  ElevenLabs **não roda offline de graça** — ou é API paga/online, ou é modelo
  neural pesado pra baixar. O que roda sem download é o SAPI5 (voz David/Zira do
  Windows). Os 3 modelos são: masculina grave lenta (hipnose), feminina calma, e
  feminina suave (mais lenta + baixa). **Se quiser voz neural de verdade offline,
  há um gancho pronto em `app/tts_voz.py` (`sintetizar_piper`) pra plugar o
  [Piper TTS](https://github.com/rhasspy/piper) depois.** É o caminho honesto pra
  qualidade de estúdio.

- **Se a voz não aparecer:** rode `pip install pyttsx3` (o INICIAR.bat já faz).
  Sem ela, o programa roda normal só sem narração.

- **Aviso de bem-estar:** isto é uma ferramenta de relaxamento/meditação/
  auto-sugestão. Não substitui tratamento médico ou psicológico. Não use dirigindo
  ou operando máquinas. Se tiver epilepsia fotossensível, cuidado com padrões
  piscantes; reduza velocidade/rastro.

---

## Estrutura

```
AutoHipnose/
  INICIAR.bat              -> cria venv, instala, roda
  requirements.txt
  LEIA-ME.md
  app/
    main.py                -> menu principal
    tela_editor.py         -> editor da sessão
    tela_player.py         -> player ao vivo (tela cheia)
    tela_biblioteca.py     -> lista todas as sessões
    engine_mandala.py      -> motor visual (do seu mandala_transe.py)
    audio_freq.py          -> síntese de frequências (binaural/isocrônico/solfeggio)
    tts_voz.py             -> 3 vozes offline (+ gancho Piper/API)
    player_audio.py        -> tocador de áudio ao vivo
    exportar_video.py      -> render + mux -> MP4 com áudio
    chakras.py             -> tabela dos 7 chakras
    sessao.py              -> modelo/salvar/carregar/listar sessões
  sessoes/                 -> seus arquivos .hipnose.json (o "doc" salvo/importado)
  midia/                   -> imagens de foco
  saida_videos/            -> MP4 exportados
```

Cada sessão salva é um `.hipnose.json` na pasta `sessoes/` — é o documento que
você importa e que a Biblioteca lê automaticamente.

---

## 🆕 10/11/2026 — laboratório de áudio de indução

- **Voz masculina de verdade:** antes as 3 vozes saíam iguais (a busca por "male"
  achava "female", e o SAPI5 deste PC só tem Maria e Zira). Agora a fala usa as
  vozes **OneCore do Windows** (Microsoft **Daniel** e **Maria**, pt-BR, já
  instaladas, offline) via `app/onecore_tts.ps1`, com SSML: ritmo, tom mais grave e
  **pausas reais**. Se o OneCore falhar, cai no SAPI5 como antes.
- **Pausas no texto da frase:** `...` = 1,2 s · `[pausa 3]` = 3 s. A tela não mostra
  as marcas.
- **Velocidade em palavras/min de verdade** (medido): 110 ≈ ritmo de hipnose.
- **Eco (sala)**: reverb suave na voz (0 = seco).
- **Voz por cima do fundo:** a fala é normalizada e o binaural/ruído entram por
  baixo (antes a voz ficava enterrada no zumbido).
- **🌀 Carregar INDUÇÃO HIPNÓTICA** (seção Frases): roteiro completo — respiração,
  relaxamento progressivo, escada 10→1, lugar seguro, sugestões montadas do
  **Objetivo**, âncora e final **despertando (1→5)** ou **deixando dormir**.
- **🎧 EXPORTAR ÁUDIO** (topo): só o áudio, em MP3/WAV/M4A, na pasta `saida_audios/`.
- A voz não atropela mais a frase seguinte: o tempo da frase cresce se a fala for
  mais longa.
- Ruído rosa e senos agora são vetorizados (30 min de ruído: ~11 s, antes minutos).
- Backup do estado anterior: `E:\BACKUPS_CLAUDE\AutoHipnose_antes_de_mexer_20261110`.

---

## 🚀 10/11/2026 (noite) — HIPNO·LAB: interface nova, futurista

`INICIAR.bat` agora abre o **HIPNO·LAB** numa janela própria (Edge em modo
aplicativo). Por trás roda um servidor só local (`127.0.0.1`) que usa o mesmo
motor Python. Fechou a janela, ele desliga sozinho em ~90 s (se não houver vídeo
sendo exportado). A interface antiga continua em `python app/main_classico.py`.

**Ferramentas (menu lateral):**
| | |
|---|---|
| 🏠 Painel | resumo da sessão, sugestão do aprendizado, últimas exportações |
| ✨ Sessão Mágica | objetivo + tema (10) + duração → roteiro, dose, paisagem e tela prontos |
| 📝 Roteiro e Frases | editar frases, ouvir cada uma, indução completa (10 temas × 3 aprofundamentos × despertar/dormir), chakras |
| 🗣 Voz de Indução | Daniel / Maria / Maria suave, velocidade em palavras/min, eco, silêncio |
| 💊 Doses Binaurais | 12 programas que mudam a batida no tempo, gráfico das ondas cerebrais, dose personalizada, binaural/isocrônico/monaural/tom |
| 🌧 Paisagens Sonoras | 10 camadas sintetizadas (chuva, ondas, vento, fogueira, drone, tigelas, coração, ruídos) + 7 ambientes prontos |
| 🌀 Telas de Transe | 8 camadas visuais + 2ª camada, 30 paletas, 46 mandalas, guia de respiração, imagem de foco, pulso de luz (⚠) |
| 🎨 Desenho de Padrões | prancheta com simetria radial, neon, arco-íris → vira caleidoscópio vivo |
| 🖼 Criar Imagens | 9 geradores (fractais, Flor da Vida, Fibonacci…) até 4K |
| 🎬 Exportar | áudio MP3/M4A/WAV; vídeo 720p/1080p/vertical/4K em vários núcleos |
| 📚 Biblioteca | abrir, duplicar, mandar para a lixeira |
| 🧠 Aprendizado | notas depois do transe → ranking do que funciona para você → sugestões |
| ▶ Entrar em transe | tela cheia com voz, som e visual ao vivo, ou modo cinema |

Arquivos novos em `app/`: `servidor.py`, `web/` (interface), `doses.py`,
`paisagens.py`, `telas_transe.py`, `geradores_imagem.py`, `aprendizado.py`,
`render_worker.py`. Dados novos: `midia/imagens`, `midia/padroes`, `dados/`.

## Mandalas 3D (07/12/2026, pelo manual técnico de reconstrução)

Feito pelo Claude a partir do "Manual técnico — Reconstrução do gerador tridimensional de mandalas".

- **Motor novo** em `app/mandala3d.py`. Os 28 estilos com nome (Estrelas Concêntricas até Portal Dimensional) têm cada um a sua fórmula: girassol com filotaxia de 137,508°, labirinto de verdade com caminho conferido, floco com 6 braços, yantra com 9 triângulos (4 para cima, 5 para baixo), engrenagens que giram na proporção dos dentes, e assim por diante. As peças são 3D de verdade (faces, fios e esferas com altura), com luz difusa, brilho de metal e sombra de profundidade.
- **Geometria separada da cor.** Trocar a paleta só pinta: o desenho fica idêntico. As 30 paletas têm as 5 cores do manual e a regra de distribuição de cada uma. As de duas famílias (Ciano-Ouro, Esmeralda-Rubi, Cobre-Turquesa, Magenta-Ciano, Lava, Neon Tokyo, Vinho-Ouro, Ferro & Brasa) pintam a estrutura com uma família e os detalhes com a outra.
- **Dourado Real** só tem ouro, bronze e creme (matiz entre 32° e 52°). **Pôr-do-Sol** ficou dourado, sem roxo e sem magenta, como o doug pediu em 06/12.
- **Variação 01 a 15** são as 15 estratégias do manual (multiplicar ou reduzir a simetria, sobrepor, torcer, espelhar, juntar dois modelos, setores alternados, fractal, relevo, ondulação, fragmentar, trançar, crescimento orgânico, anéis de várias fontes e síntese). Cada uma tem genoma: fontes, estratégias e semente, sempre o mesmo resultado para a mesma semente.
- **Os 3 especiais HTML** (Pulse Spiral Flow, Caleidoscópio Fractal, Pavão 65 Camadas) continuam com o desenho deles, agora com as cores da paleta escolhida. O Pavão tem 65 camadas em seis grupos: 5, 10, 15, 20, 10 e 5.
- **Na tela Telas de Transe:** "Profundidade 3D (inclinação)" deita a mandala de 0° (de frente) até 60°; "Movimento da mandala" tem normal, reduzido (mais lento) e parado; o botão "🔬 Diagnóstico do estilo" mostra a vista de frente, a vista inclinada, as 5 cores e as medidas do estilo.
- **Paleta da tela vale para a mandala:** antes a paleta escolhida em Telas de Transe não mudava a mandala clássica (ela ficava com a paleta guardada na sessão). Agora muda.
- **Testes:** `ferramentas/testar_mandalas.py` roda as 1.380 combinações (46 estilos × 30 paletas) e confere erro, imagem vazia, Dourado Real, geometria igual em toda paleta, modelos diferentes entre si, variações reproduzíveis e as regras de forma. `--ciclos 100000` é o teste de resistência (rodar pelo executor).
- **Cópias de antes:** `*.antes_manual3d_07dez` ao lado de cada arquivo mudado.
