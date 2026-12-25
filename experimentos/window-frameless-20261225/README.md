# Janela executável sem faixa Windows — 25/12/2026

Janela WinForms do pywebview/WebView2 em modo frameless, com região nativa arredondada, controle de borda e cantos para resize, máximo/restore na área útil, minimizar/fechar, controles integrados ao cabeçalho existente, foco e rótulos acessíveis e Alt+Espaço. A área de arraste tem binding próprio; não foi realizado arraste físico de mouse. A fixture sintética é intencionalmente genérica, não representa design nem dados reais do aplicativo.

12/12 verificações por candidato e 12/12 pelo entrypoint local instalado; fechamento por botão terminou exit 0. Verificados DOM e aria, binding drag, flags Win32 sem WS_CAPTION, região arredondada, seleção de borda/canto, cálculo de resize com tamanho mínimo, max/área útil, restore, tecla e min. Captura Win32 do fixture em fundo escuro e cantos arredondados. Não foi executado o motor funcional nem aberto conteúdo privado; aprovação visual do usuário e homologação funcional completa permanecem pendentes.

Alterações localizadas, backup SHA256 conferido, ensaio de restauração em cópia e readback. Nenhum processo original foi interrompido. Sem atualização de sistema ou navegador padrão. Para reverter, com o programa fechado, restaurar o arquivo original verificado no backup; não restaurar todo o diretório nem bases.
## HEM 0.1.1

Fonte principal instalada PROGRAMA/app/main.py era byte-exata com checkout 1b7cdadf24e6d06add81da387b05e60282840b3e (SHA d32700bc...). Alteração de janela e branch QA antes dos imports funcionais; novos auxiliares shell_window.py e qa_shell.py. HEM.exe preservado byte a byte (SHA adbdbb9d...), versão intacta, sem mudanças nos motores, tratamento, hipnose, áudio, dados ou preferências. O launcher real HEM.exe foi testado com variável HEM_WINDOW_QA apontando para saída isolada, evitando a inicialização funcional. R4 candidato 12/12 e entrada instalada final 12/12; negativos intermediários de conversão de handle 64-bit e ordem de shown/loaded foram preservados e corrigidos. Última alteração somente paleta da fixture (QA SHA 24cfa8d6e3eac5f3c362e9ac1cbdc0308ecbf84ecdad18de04aac890b010035c); não é alteração do programa real ou conteúdo.

Rollback: main.py original em backup byte-exato. Auxiliares podem permanecer inertes quando main.py original restaurado. Fonte candidata não modifica versão estável remota.
