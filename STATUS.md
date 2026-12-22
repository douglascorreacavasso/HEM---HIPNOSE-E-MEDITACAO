<!-- PLANO-MELHORIAS-2026-12-21 -->
# STATUS — HEM

**Status oficial:** ATIVO (manutenção)
**Atualizado em:** 21/12/2026 (plano de melhorias consolidado)

**Prioridade no plano:** Baixa

## Checklist (lista fechada — sem feature nova no meio)

- [ ] Usar `git bisect` para achar a regressão
- [ ] Congelar um clipe de referência curto para regressão visual
- [ ] Tirar WAV pesado do repo

## Por quê

Comparar sempre o mesmo trecho torna o diagnóstico reproduzível.

<!-- EXECUCAO-2026-12-21 -->
## Execução 21/12/2026

- Pronto para rodar: `_plano_melhorias_2026-12/hem_wav_para_lfs.py` (--status/--dry-run/--apply/--rollback): passa os 631 WAV (~331 MB) para Git LFS sem reescrever histórico, commit local. ATENÇÃO: cota grátis do LFS = 1 GB de download/mês (~3 clones completos).

---
Plano mestre: `DOCUMENTA-O-BASE/PLANO-MELHORIAS-2026-12.md`
