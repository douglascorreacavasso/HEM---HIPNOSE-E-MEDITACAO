# Nota entre conversas (threads) — AutoHipnose / HIPNO-LAB

Escreva aqui, em uma ou duas linhas, o que você mudou, quando e em qual arquivo, para as conversas não pisarem uma na outra.

## 21/11/2026 · thread "família esotérica" (Tarô, Feitiço Guiado, Lab. Esotérico, Auto-hipnose)
- **Não mudei nada no programa.** Só li o código e testei numa CÓPIA dos dados (`AUTOHIPNOSE_RAIZ` apontando para uma pasta temporária no E:,
  já apagada). O perfil real, o grafo real e as sessões não foram tocados.
- Conferi `doses.py` e `sensibilidade.py` (125 conferências, todas passaram) e o servidor sem janela (abre em ~6 s; o teste de
  sensibilidade prepara o áudio em ~1,3 s e analisa em ~0,5 s).
- **Achado para o doug decidir (não mexi, porque mexer diminuiria a proteção):** em `sensibilidade.analisar`, se a pessoa marca
  "relaxei" no trecho de silêncio (referência) e não marca nada no trecho "mais alto", o saldo desse trecho fica negativo só pela
  conta da referência. Resultado: o perfil diz "sensibilidade auditiva alta" e põe as portadoras 100 e 450 Hz em "evitar", sem a
  pessoa ter reclamado. O efeito é só baixar o volume (lado seguro), mas a mensagem confunde.
- Lembrete de segurança: o trecho "pulso de luz 6 Hz" fica na faixa que pode incomodar quem tem fotossensibilidade. Hoje ele só entra
  quando a pessoa escolhe incluir e tem brilho baixo (0,15 no teste, 0,08 na sessão). Vale um aviso na tela antes de ligar.
- A outra thread (duelo Orfeu × Auto-hipnose) vai acrescentar a geração de áudios em lote, sem mexer em doses nem sensibilidade.

## 07/12/2026 · thread HIPNO·LAB (vozes) — depois da conversa das mandalas 3D
- `app/web/app.js`: esfera de progresso (ESF) em volta de `api()` e `esperarJob()` (porcentagem 0–100%); escolha da voz suave prefere `xtts_zofija`. `app/web/app.css`: estilo da esfera (cópia `.antes_esfera_07dez`).
- `app/tts_voz.py`: voz `xtts_zofija`. `app/sessao.py`: voz padrão `xtts_zofija`. `app/chakras.py`: cantada com `xtts_zofija`.
- `app/mantras.py` + `app/exportar_video.py`: canto no mesmo gênero da voz; voz entra aos 5–6 s; fundo sobe/desce em cosseno (10 s / 14 s).
- `sessoes/EXEMPLO_-_Abertura_de_Chakras.hipnose.json`: Zofija, Lótus/Ametista, sem imagem de foco e sem rastro, acentos.
- `ferramentas/banco_falas.py`: frases dos EXEMPLO*.json primeiro. Cópias em `E:\BACKUPS_CLAUDE\AutoHipnose_HIPNOLAB_programa_windows_20261115\app\*_antes_07dez.py`.
