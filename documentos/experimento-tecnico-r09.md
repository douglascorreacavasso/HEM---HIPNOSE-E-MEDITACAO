# HEM---HIPNOSE-E-MEDITACAO — laboratório R09

Candidato estritamente **técnico**: erro de nível RMS digital em relação a alvo explícito e verificação do formato WAV. Não mede volume acústico real, não gera ou clona voz, não toca áudio, não interpreta roteiro, não infere estados psicológicos nem usa efeitos de indução. Os sinais são arrays NumPy sintéticos, sem pessoas, dispositivos ou arquivos pessoais. Não são recomendações de saúde ou níveis seguros de audição.

Usa somente as rotinas nativas de normalização/limite do estúdio e serialização WAV. O GEP oficial funciona em RAM, opt-in por instância, guarda resultados técnicos sintéticos por perfil de sinal. O alvo é limitado no contrato, o cálculo é feito em cópia e o ajuste sugerido só passa se reduzir objetivamente o erro e não saturar o PCM. Para repetir, entre em `PROGRAMA` e execute `python -m testes.bancada_nivel_r09` (Python 3.12, NumPy).

Treino com 24 sinais, reserva com 18 sinais de sementes, durações, ruído e alvos diferentes. As três famílias de sinal são as mesmas; não generaliza para áudio desconhecido. 96 episódios/12 arestas. MAE nativo **1,00293 dBFS**; candidato **0,86000 dBFS**; grade exaustiva também **0,86000 dBFS**. Na reserva, o candidato usou 24 passagens do cálculo de nível contra 72 da grade e 18 do nativo; o custo de treino não está incluído. Doze abstenções. Os 18 WAV PCM16, 44,1 kHz estéreo foram conferidos em memória, sem reprodução ou medição de latência. Não alterou sinal de entrada, conteúdos ou módulos de voz. Sem promoção.

[Resultados por caso](experimento-tecnico-r09.json). Execução da bancada passou; não foram reexecutadas as suítes completas nem homologadas UI, Windows ou instalação. Main preservada.
