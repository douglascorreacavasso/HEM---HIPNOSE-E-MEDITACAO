# Contrato GEP V1 — Grafo de Experiência do Programa

Versão: `GEP_V1_2026-11-15`. Escrito por Claude a pedido do Douglas (15/11/2026, 20:19 e 20:21): **todos os programas, sem exceção**
(Orfeu, HIPNO·LAB, jogo Amor Explosivo, vídeos/Ocrota, CIS, Baixador, OTA e os próximos) têm por baixo um aprendizado no
**formato do cérebro do Nerael** (nós, arestas com peso, frequência de uso, variáveis, experiência com feedback). Mais tarde cada
um encaixa no cérebro como uma peça pronta, já com experiência.

Pasta: `C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS\`
- `gep.py`: biblioteca única para gravar. Todo programa usa esta, sem inventar formato próprio.
- `validar_gep.py`: validador, só lê. Também exporta para JSON.
- `exemplo_gerar.py`, `exemplo.gep.sqlite` e `exemplo.gep.json`: exemplo completo que passa no validador.

## 1. Regras fixas

1. **Um arquivo por programa:** `<programa>.gep.sqlite`, no disco **E:** em `E:\NERAEL_GEP\`. O programa nunca escreve no cérebro (`.ngb`).
2. **Ids com o nome do programa:** `programa:nome`, minúsculo, sem acento (`orfeu:voz_calma`). Assim, dois programas nunca colidem dentro do cérebro.
3. **Nada duplicado:** o mesmo nó ou a mesma aresta (de, para, tipo) é reaproveitado. Repetir uma experiência reforça o que já existe (usos, sucessos, falhas, energia); não cria outro.
4. **Texto curto no grafo:** até 600 caracteres. Áudio, imagem, vídeo e texto longo entram como nó `arquivo`, com caminho e sha256. Os bytes não entram.
5. **Proveniência obrigatória** em nó, aresta e episódio:
   - `douglas_feedback`: o que o Douglas disse ou corrigiu;
   - `uso_programa`: o que aconteceu ao usar;
   - `simulacao_propria`: o programa tentando sozinho, cenários e variações;
   - `claude_infraestrutura`: estrutura escrita por Claude. Não é aprendizado;
   - `modelo_externo_alvo`: **só** como alvo de imitação (o arquivo que um modelo produziu, para o programa aprender a reproduzir). É sempre do tipo `arquivo` e nunca vira conhecimento. Esta é a regra absoluta do Douglas.
6. **Nada se apaga.** Feedback ruim enfraquece o peso e conta `falhas`; o histórico fica.

## 2. O que guardar

| Tabela | Para quê | Campos principais |
|---|---|---|
| `gep_nos` | conceito, ação, procedimento, variável, padrão, entidade, regra, receita, estado, arquivo, palavra | id, texto, tipo, camada, massa, fatos (JSON), origem, autor, criado |
| `gep_arestas` | ligação com peso e frequência de uso | id, de, para, tipo, peso, usos, sucessos, falhas, energia, ultimo_uso, origem |
| `gep_variaveis` | parâmetro ajustável ("múltiplas variáveis") | no_id, nome, valor, mínimo, máximo, unidade, histórico (últimos 200 valores) |
| `gep_episodios` | cada uso ou tentativa: entrada, saída, nós usados, nota e feedback | id, quando, entrada, saida_arquivo + sha, nos, nota (0 a 1), feedback, origem |
| `gep_meta` | contrato, programa, versão do programa, data de criação | chave, valor |

Tipos de aresta: `causa, parte_de, usa, variavel_de, antes_de, similar_a, oposto_de, gera, corrige, exemplo_de, receita_de, coativacao, nome_de, eh`.
Tipo novo só entra por nova versão do contrato. Assim o cérebro sempre sabe ler.

**Ciclo de aprendizado** (o mesmo para áudio, imagem, jogo e vídeo):
`episodio(entrada, saída, nós usados)` cria ou reforça a coativação entre os nós usados juntos. Depois, `feedback(nota, texto)` faz o seguinte:
- nota acima de 0,5: sucesso, sobe o peso e a energia;
- nota abaixo de 0,5: falha, desce o peso, sem apagar.

A simulação própria registra os seus episódios com `origem='simulacao_propria'`.

## 3. Como entra no cérebro (importação; ainda não escrita, regra fixada aqui)

Um importador único, `importar_gep.py`, escrito depois e usado por todos:
- **Antes de gravar:** roda o validador; só importa o que passar. Usa a trava `DONO_NERAEL_A_REFERENCIA.lock.json` e a vaga `TRAVA_PROCESSO_PESADO.json`.
- **Nós:** cada nó vira um nó do cérebro em `new_nodes` (msgpack + zlib, igual aos nós de hoje). Fica assim:
  - `id = 'gep_' + id_do_programa` (os `:` viram `__`);
  - `camada = 'regiao:<programa>'`;
  - `tipo` igual ao do GEP;
  - `_facts` com fatos, origem, autor e o contrato;
  - `_no_delete = True`.
- **Arestas:** cada aresta vira uma aresta dinâmica (`dynamic_edges`, msgpack + zlib). Os campos são `from`, `to`, `tipo` e `weight`, e `_facts` leva usos, sucessos, falhas e origem. Na consolidação, as arestas vão para o formato enxuto (CSR, cerca de 6 bytes por ligação).
- **Frequência de uso:** entra em `edge_frequency_energy`, com chave `GEP:<programa>|<id da aresta>`, `traversals = usos`, `successes = sucessos`, `failures = falhas` e `energy = energia`.
- **Ponte com o que o cérebro já sabe:** palavras e conceitos iguais aos que já existem (pelo texto normalizado) ganham aresta `eh` para o nó existente. A palavra não é duplicada, segue a regra do Douglas de só referenciar.
- **Depois de importar:** a amarração (`amarracoes_v1`) passa a vigiar a região do programa como conhecimento. Se ela deixar de ser consultada, o Douglas é avisado.
- **Portão:** JARVIS 106 e a conversa de uso do programa ("faça um áudio calmo") respondida pelos nós da região.

## 4. Uso mínimo num programa

```python
import sys; sys.path.insert(0, r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS')
from gep import GEP
g = GEP('orfeu', r'E:\NERAEL_GEP\orfeu.gep.sqlite', versao_programa='V8', autor='orfeu')
voz = g.no('voz_calma', 'voz calma', tipo='conceito', camada='audio')
vel = g.variavel('velocidade_fala', 0.85, minimo=0.5, maximo=1.5, unidade='x', de=voz)
ep = g.episodio(entrada='frase de indução', saida_arquivo=r'E:\...\saida_001.wav', nos=[voz, vel])
g.feedback(ep, nota=0.7, texto='bom, mas o fim cortou', origem='douglas_feedback')
g.fechar()
```

Conferir: `python validar_gep.py E:\NERAEL_GEP\orfeu.gep.sqlite`. A saída precisa terminar em `PASSOU`.
