# Guia de inspeção docente — Urna Lógica

Este guia leva direto a cada parte do jogo. Para cada uma, diz:
- como chegar até ela;
- o que digitar;
- o que observar na tela;
- onde está o código;
- qual teste comprova o comportamento.

Os roteiros foram conferidos com a **seed padrão (2042)**, isto é, rodando `python main.py` sem opções. Com essa seed, as mensagens e os números da tela são os mesmos deste guia e do relatório técnico.

**No navegador** (`python main.py --web`), cada comando abaixo é um botão com o mesmo nome. O aviso verde (aceito) ou vermelho (recusado) mostra a mesma mensagem do terminal.

**Comandos que valem em qualquer fase:**
- `ajuda`: lista os comandos da fase.
- `estado`: redesenha as estruturas.
- `desfazer`: desfaz a última ação, usando uma pilha.
- `reiniciar`: reinicia só esta fase; os selos já ganhos ficam.
- `voltar`: volta ao menu.

## Acesso rápido

| § | Parte | Como chegar | Tempo | O que comprova |
|---|---|---|---|---|
| [1](#1-fase-1--o-arquivo-embaralhado-selo-da-ordem) | Fase 1 · O Arquivo Embaralhado | menu `1` → `1` | 2 min | registros em vetor, seed, Bubble/Merge/Quick, chave composta |
| [2](#2-fase-2--a-central-de-triagem-selo-da-custódia) | Fase 2 · A Central de Triagem | menu `1` → `2` | 2 min | fila, pilha, lista ligada, regras de movimentação, desfazer |
| [3](#3-fase-3--o-mapa-das-seções-selo-da-rota) | Fase 3 · O Mapa das Seções | menu `1` → `3` | 3 min | grafo, estado, pistas, portas, energia, regras R1–R7 |
| [4](#4-fase-4--o-cofre-dos-estados-selo-da-memória) | Fase 4 · O Cofre dos Estados | menu `1` → `4` | 3 min | chave de estado, AVL, rotações, controle de repetidos |
| [5](#5-fase-5--a-auditoria-final-selo-da-verificação) | Fase 5 · A Auditoria Final | menu `1` → `5` | 2 min | integração, solver, relatório de consistência |
| [6](#6-resolver-o-solver) | Resolver (solver) | menu `2` | 2 min | BFS, DFS iterativa e recursiva, métricas, árvore de busca |
| [7](#7-resultados-e-instruções) | Resultados e Instruções | menu `4` e `3` | 1 min | métricas da sessão, glossário, registro de IAG |
| [8](#8-regras-gerais-do-3-do-enunciado) | Regras gerais (§3) | qualquer fase | — | reinício, desfazer, feedback, seed |
| [9](#9-testes-automatizados-15) | Testes (§15) | `python -m pytest` | 10 s | 390 testes |
| [10](#10-checklist-de-entrega-19--onde-conferir) | Checklist §19 | — | — | onde conferir cada item |
| [11](#11-demonstração-em-sala-10-minutos) | Demonstração em sala | — | 10 min | roteiro para o §16 |

Ao concluir uma fase, o jogo concede o selo e volta ao menu. Com os cinco selos, o Cofre de Verificação se abre e o texto final aparece.

---

## 1. Fase 1 — O Arquivo Embaralhado (Selo da Ordem)

**Como chegar:** `python main.py` → `1` (Jogar) → `1`.

**Objetivo:** ordenar os 16 registros por zona → seção → horário sem perder nenhum, e enviar o lote. O enunciado pede isso no §5.3.

| # | Digite | O que observar |
|---|---|---|
| 1 | *(só olhe)* | Tabela dos 16 registros embaralhados. O rodapé mostra `Fonte: arquivo · seed 2042`. |
| 2 | `criterio zona` | O critério passa a ser só a zona. |
| 3 | `ordenar quick` | A tabela é reordenada. Aparece a contagem de comparações, movimentações e o tempo em ms. |
| 4 | `enviar` | **Recusado:** *"a ordem quebra entre as posições 2 e 3"*. Aparecem os dois registros e o motivo (*"mesma zona 01, mas a seção 002 deveria vir antes da seção 005"*). Isso mostra que um campo só não basta. |
| 5 | `criterio zona,secao,horario` | *"Critério definido (chave composta): zona → secao → horario."* |
| 6 | `comparar` | Bubble, Merge e Quick lado a lado no mesmo vetor: comparações, movimentações, tempo e se o algoritmo é estável. O vetor não muda. |
| 7 | `ordenar merge` | A lista final aparece ordenada. |
| 8 | `enviar` | *"Lote aceito! … nenhum registro perdido."* O jogador ganha o **Selo da Ordem**. |

Depois de qualquer `ordenar`, o comando `desfazer` devolve o vetor anterior. As ordenações ficam guardadas numa pilha.

**Requisitos:** RF03, RF04, §5.2–§5.4.

**Código:**
- **Registro:** [`dominio/registro.py:28`](../veridia/dominio/registro.py#L28) (`Registro`).
- **Embaralhamento com seed:** [`dados/gerador.py:75`](../veridia/dados/gerador.py#L75) (`embaralhar`, Fisher–Yates).
- **Algoritmos de ordenação** (arquivo [`algoritmos/ordenacao.py`](../veridia/algoritmos/ordenacao.py)):
  - Bubble Sort: [linha 44](../veridia/algoritmos/ordenacao.py#L44);
  - Merge Sort: [linha 68](../veridia/algoritmos/ordenacao.py#L68);
  - Quick Sort: [linha 109](../veridia/algoritmos/ordenacao.py#L109).
- **Chave composta:** [`algoritmos/chaves.py:72`](../veridia/algoritmos/chaves.py#L72) (`montar_chave`).
- **Primeira quebra da ordem:** [`algoritmos/verificacao.py:12`](../veridia/algoritmos/verificacao.py#L12) (`primeira_violacao`).
- **Fase:** [`fases/fase1_arquivo.py:41`](../veridia/fases/fase1_arquivo.py#L41).

**Testes:**

```bash
python -m pytest tests/test_fase1.py tests/test_ordenacao.py tests/test_registro_gerador.py -v
```

---

## 2. Fase 2 — A Central de Triagem (Selo da Custódia)

**Como chegar:** menu `1` → `2`.

**Objetivo:** montar no livro de custódia, que é uma lista ligada, a sequência **E2 → E4 → E1 → E6**. As evidências chegam na fila na ordem E1…E6 (§6.3).

**Ações:**
- `aceitar`: tira a evidência da frente da fila e põe na custódia.
- `guardar`: tira a evidência da frente da fila e põe na pilha da mesa, que comporta até 3.
- `retirar`: tira a evidência do topo da pilha e põe na custódia.
- `arquivar`: tira a evidência da frente da fila e põe no arquivo de descarte.

| # | Digite | O que observar |
|---|---|---|
| 1 | `retirar` | **Recusado:** *"A pilha temporária está vazia."* É uma remoção em estrutura vazia, tratada sem erro e sem alterar nada. |
| 2 | `aceitar` | **Recusado:** *"E1 não pode entrar na custódia agora: o próximo esperado é E2."* |
| 3 | `guardar` | E1 vai para a pilha. A tela redesenha a fila, a pilha, o livro de custódia e o arquivo. |
| 4 | `aceitar` | E2 entra na custódia. |
| 5 | `desfazer` | *"Desfeito: aceitar E2."* E2 volta para a frente da fila. O histórico de ações é uma pilha (LIFO). |
| 6 | `aceitar` · `arquivar` · `aceitar` · `retirar` · `arquivar` · `aceitar` | A custódia fica E2 → E4 → E1 → E6. O jogador ganha o **Selo da Custódia**. |

Se o jogador ficar sem nenhuma jogada válida (por exemplo, com `guardar` três vezes seguidas), o jogo avisa e sugere `desfazer` ou `reiniciar`.

**Requisitos:** RF05, RF11, §6.2–§6.4.

**Código:**
- **Estruturas próprias:**
  - Fila: [`estruturas/fila.py:20`](../veridia/estruturas/fila.py#L20);
  - Pilha: [`estruturas/pilha.py:20`](../veridia/estruturas/pilha.py#L20);
  - Lista duplamente ligada: [`estruturas/lista_ligada.py:30`](../veridia/estruturas/lista_ligada.py#L30).
- **Regras como funções puras** (arquivo [`fases/fase2_triagem.py`](../veridia/fases/fase2_triagem.py)), que devolvem verdadeiro/falso e o motivo:
  - `pode_aceitar`: [linha 53](../veridia/fases/fase2_triagem.py#L53);
  - `pode_guardar`: [linha 65](../veridia/fases/fase2_triagem.py#L65);
  - `pode_retirar`: [linha 74](../veridia/fases/fase2_triagem.py#L74);
  - `pode_arquivar`: [linha 89](../veridia/fases/fase2_triagem.py#L89).
- **Desfazer:** [`fases/fase2_triagem.py:307`](../veridia/fases/fase2_triagem.py#L307).
- **Mesmas regras para o solver:** `ProblemaTriagem` em [`fases/fase2_triagem.py:129`](../veridia/fases/fase2_triagem.py#L129).

**Testes:**

```bash
python -m pytest tests/test_fase2.py tests/test_fila.py tests/test_pilha.py tests/test_lista_ligada.py -v
```

---

## 3. Fase 3 — O Mapa das Seções (Selo da Rota)

**Como chegar:** menu `1` → `3`.

**Objetivo:** levar a equipe de **A** (Central de Auditoria) até **F** (Centro de Validação) dentro das 12 h de plantão. No caminho, a equipe precisa pegar o código de autenticação (pista AUT) e liberar a porta PV.

A tela mostra:
- o estado: local, pistas, portas liberadas e energia;
- todas as ações possíveis, com ✓ (permitida) ou ✗ (bloqueada) e o motivo de cada bloqueio.

| # | Digite | O que observar |
|---|---|---|
| 1 | *(só olhe)* | `Energia (horas de plantão): 12/12 h   Pistas: —   Portas liberadas: —` |
| 2 | `mover C` | A equipe vai para o Arquivo Sul (−1 h). |
| 3 | `mover G` | **Recusado** pela regra R2: *"A passagem C–G exige a pista SEQ…"*. O caminho mais curto, A → C → G → F, é inválido (§7.5). |
| 4 | `desfazer` | A equipe volta para A e as horas do trajeto são devolvidas. |
| 5 | `mover B` · `mover D` | Ao entrar em D, a pista **AUT** é coletada automaticamente (R5). |
| 6 | `mover H` | A equipe chega ao Posto de Autenticação. |
| 7 | `mover F` | **Recusado** pela regra R3: *"A passagem H–F está trancada: a porta PV ainda não foi ativada…"*. |
| 8 | `ativar` | A porta PV é liberada (R6, custa 1 h). |
| 9 | `mover F` | A equipe chega ao destino. O jogo compara a rota do jogador com a da BFS. O jogador ganha o **Selo da Rota**. |

Em qualquer momento, `reiniciar` volta a equipe para A com 12 h.

**Requisitos:** RF06, RF11, §7.1–§7.5.

**Código:**
- **Grafo:** [`estruturas/grafo.py:44`](../veridia/estruturas/grafo.py#L44). É uma lista de adjacência; os vizinhos ficam em [linha 95](../veridia/estruturas/grafo.py#L95).
- **Dados do mapa:** [`dados/cenarios/mapa_veridia.json`](../veridia/dados/cenarios/mapa_veridia.json).
- **Estado e chave:** [`dominio/estado_mapa.py:14`](../veridia/dominio/estado_mapa.py#L14).
- **Regras** (arquivo [`fases/fase3_mapa.py`](../veridia/fases/fase3_mapa.py)):
  - R1–R4: [linha 83](../veridia/fases/fase3_mapa.py#L83);
  - R6: [linha 107](../veridia/fases/fase3_mapa.py#L107);
  - R5: [linha 126](../veridia/fases/fase3_mapa.py#L126);
  - R7: [linha 143](../veridia/fases/fase3_mapa.py#L143).

**Testes:**

```bash
python -m pytest tests/test_fase3.py tests/test_mapa_regras.py tests/test_grafo.py -v
```

---

## 4. Fase 4 — O Cofre dos Estados (Selo da Memória)

**Como chegar:** menu `1` → `4`.

**Objetivo:** organizar a "memória" do verificador. A fase tem três etapas.

| Etapa | Digite, nesta ordem (seed padrão) | O que observar |
|---|---|---|
| 1. A mesma situação? | `diferente` · `igual` · `diferente` · `diferente` | O **par 1** é o enigma do §8.2: mesmo local A, com e sem a pista AUT. A explicação aponta o campo da chave que difere. No **par 2**, as chaves são idênticas (`H\|AUT,SEQ\|-\|5`): a ordem das pistas não muda a chave. |
| 2. Indexar no cofre | `prever nova nenhuma` · `prever nova nenhuma` · `prever nova RR` · `prever nova nenhuma` · `prever nova nenhuma` · `prever nova RR` · `prever repetida` | Depois de cada inserção, a **árvore AVL** é desenhada com `h` e `fb` de cada nó, junto com o contador de rotações LL/RR/LR/RL. A última chave já está no cofre: é um estado repetido. |
| 3. Prova | `abrir` | A BFS explora todo o mapa. São **237 estados distintos**; sem controle de repetidos seriam **30 296 expansões** (o cofre evitou 30 059). O jogador ganha o **Selo da Memória**. |

**Erros não bloqueiam a fase:**
- Na etapa 1, uma resposta errada mostra a explicação e a fase avança.
- Na etapa 2, o primeiro erro mostra o caminho de inserção como dica e o segundo mostra a resposta.

Com outra seed, os pares mudam. Nesse caso, siga a tela.

**Requisitos:** RF08, RF09, §8.1–§8.3.

**Código:**
- **AVL** (arquivo [`estruturas/avl.py`](../veridia/estruturas/avl.py)):
  - classe `AVL`: [linha 53](../veridia/estruturas/avl.py#L53);
  - inserir: [linha 105](../veridia/estruturas/avl.py#L105);
  - rebalancear (casos LL/RR/LR/RL): [linha 129](../veridia/estruturas/avl.py#L129);
  - rotação à direita: [linha 165](../veridia/estruturas/avl.py#L165);
  - rotação à esquerda: [linha 180](../veridia/estruturas/avl.py#L180).
- **Chave de estado:** [`dominio/estado_mapa.py:20`](../veridia/dominio/estado_mapa.py#L20).
- **Resposta certa calculada numa cópia da AVL:** [`fases/fase4_cofre.py:234`](../veridia/fases/fase4_cofre.py#L234).
- **Prova com e sem controle de repetidos:** [`fases/fase4_cofre.py:308`](../veridia/fases/fase4_cofre.py#L308).

**Testes:**

```bash
python -m pytest tests/test_fase4.py tests/test_avl.py -v
```

---

## 5. Fase 5 — A Auditoria Final (Selo da Verificação)

**Como chegar:** menu `1` → `5`.

**Objetivo:** passar por todas as etapas anteriores numa trilha só: lote → ordenação → custódia → mapa → relatório.

| # | Digite | O que observar |
|---|---|---|
| 1 | `lote 3` | O lote Z03 chega embaralhado. |
| 2 | `ordenar merge` | O lote é ordenado. Os 4 primeiros registros CONFERIDOS viram o alvo da custódia, então a Fase 1 alimenta a Fase 2. |
| 3 | `resolver` | A BFS resolve a custódia em 8 ações. A solução é reaplicada pelas regras da Fase 2. |
| 4 | `resolver` | A BFS resolve o mapa: A → B → D → H → [PV] → F, com 5 ações e 9 h. |
| 5 | `relatorio` | Aparece o **relatório de encerramento**: Ordenação, Custódia e Trilha no mapa marcadas **OK**, comparação BFS × DFS em 3 cenários ordenada com Merge Sort e **VEREDITO: CONSISTENTE**. O relatório é salvo em `saida/relatorio_auditoria_Z03.txt`. |

**Modo manual:** nos passos 3 e 4, em vez de `resolver`, é possível jogar a custódia e o mapa à mão, com os mesmos comandos das Fases 2 e 3. Também são aceitos `resolver dfs` e `resolver dfs-rec`.

**Requisitos:** RF07, RF10, §9.1–§9.3.

**Código:**
- **Fase:** [`fases/fase5_auditoria.py:71`](../veridia/fases/fase5_auditoria.py#L71).
- **Relatório que refaz as verificações:** [`relatorios/auditoria.py:102`](../veridia/relatorios/auditoria.py#L102).
- **Validador de trilha:** [`solver/validador.py:26`](../veridia/solver/validador.py#L26).
- **Merge Sort na comparação:** [`relatorios/auditoria.py:99`](../veridia/relatorios/auditoria.py#L99).

**Testes:**

```bash
python -m pytest tests/test_fase5.py -v
```

Entre esses testes há casos com dados adulterados que o relatório precisa detectar.

---

## 6. Resolver (o solver)

**Como chegar:** menu `2` → `1` (Mapa de Verídia) → Enter (energia padrão 20) → `4` (comparar os três) → `n`.

| Algoritmo | Ações | Custo | Expandidos | O que mostra |
|---|---|---|---|---|
| BFS (fila) | **5** | 9 | 53 | menor número de ações, mas não necessariamente menor custo |
| DFS iterativa (pilha) | 19 | 20 | 105 | vai fundo no primeiro vizinho e "vaga" (A ↔ B) enquanto há energia |
| DFS recursiva | 19 | 20 | 105 | mesma ordem de visita da iterativa |

Para cada algoritmo aparecem:
- o caminho;
- os estados expandidos, gerados e repetidos descartados;
- a fronteira máxima;
- a altura e as rotações da AVL de visitados;
- o tempo;
- a ordem de visita.

A **árvore de busca** é salva em `saida/arvore_bfs.txt`, `arvore_dfs.txt` e `arvore_dfs-rec.txt`, além dos arquivos `.mmd` (Mermaid). Para ver a árvore na tela, responda `s` em vez de `n`.

**Outros cenários:**
- Energia **8**: BFS e DFS convergem para a mesma rota, com 7 ações e custo 8.
- Energia **7**: não há solução; os três algoritmos exploram os 78 estados alcançáveis.
- Opção `2`: o mapa protótipo do enunciado, um grafo pequeno com ordem de visita conhecida.
- Opção `3`: a custódia da Fase 2, resolvida pelo mesmo solver.

**Código** (arquivo [`solver/busca.py`](../veridia/solver/busca.py)):
- **BFS:** [linha 63](../veridia/solver/busca.py#L63).
- **DFS iterativa:** [linha 109](../veridia/solver/busca.py#L109).
- **DFS recursiva:** [linha 155](../veridia/solver/busca.py#L155). Os casos-base estão comentados na função `visitar`, [linha 176](../veridia/solver/busca.py#L176).
- **Árvore de busca:** [`solver/arvore_busca.py`](../veridia/solver/arvore_busca.py).

**Testes:**

```bash
python -m pytest tests/test_busca.py tests/test_resolver.py -v
```

---

## 7. Resultados e Instruções

- **Resultados** (menu `4`): mostra uma tabela com todas as execuções do solver nesta sessão, com ações, custo, expandidos, repetidos, fronteira, AVL e tempo. A tabela é ordenada com o Merge Sort do projeto e salva em `saida/resultados.csv`. Código: [`relatorios/resultados.py:34`](../veridia/relatorios/resultados.py#L34).
- **Instruções** (menu `3`): mostra a história, como jogar, o glossário dos termos (pista, porta, energia, estado…) e o registro de uso de IAG, lido de [`docs/uso_iag.md`](uso_iag.md) (RF12).

---

## 8. Regras gerais do §3 do enunciado

| Regra | Como verificar |
|---|---|
| Pelo menos 5 fases com objetivo, regras, condição de sucesso e feedback | Seções 1–5 deste guia. Toda jogada recusada mostra o motivo. |
| Reiniciar uma fase sem reiniciar o jogo | `reiniciar` dentro da fase. Os selos já ganhos continuam no topo da tela. |
| Histórico e desfazer com pilha | `desfazer` nas Fases 1, 2, 3 e 5 (seções 1–3). A pilha está em [`estruturas/pilha.py`](../veridia/estruturas/pilha.py). |
| Solver para pelo menos um desafio, com justificativa de BFS ou DFS | Seção 6; justificativa no §6.3 do relatório. |
| Dados reproduzíveis com seed | `python main.py --seed 42` duas vezes: mesma ordem dos registros. Teste: `test_mesma_seed_mesmos_dados`. |
| Interface clara | Terminal (`python main.py`) ou navegador (`python main.py --web`). |
| Sem serviços pagos ou APIs proprietárias | Só biblioteca padrão do Python (`pyproject.toml`: `dependencies = []`). |

---

## 9. Testes automatizados (§15)

```bash
python -m pip install pytest
python -m pytest
```

São **390 testes** e levam cerca de 10 s. A tabela abaixo diz onde está cada caso mínimo do §15. A matriz de inspeção ([`matriz_inspecao_codigo.xlsx`](matriz_inspecao_codigo.xlsx)) aponta o teste exato e a linha.

| Módulo do §15 | Arquivo |
|---|---|
| Registros e vetor | `tests/test_registro_gerador.py`, `tests/test_carregador.py` |
| Ordenação | `tests/test_ordenacao.py` |
| Pilha · Fila · Lista ligada | `tests/test_pilha.py` · `tests/test_fila.py` · `tests/test_lista_ligada.py` |
| Grafo | `tests/test_grafo.py` |
| BFS/DFS | `tests/test_busca.py` |
| Estados e AVL | `tests/test_avl.py`, `tests/test_esqueleto.py`, `tests/test_fase4.py` |
| Regras do jogo | `tests/test_mapa_regras.py`, `tests/test_fase1.py` … `tests/test_fase5.py` |
| Integração manual × solver | `tests/test_fase3.py::test_integracao_manual_e_solver_mesmas_regras`, `tests/test_fase5.py::test_partida_com_solver` |

**Benchmark (§15.1):** `python -m veridia.relatorios.benchmark` leva cerca de 40 s; com `--rapido`, poucos segundos. Os resultados vão para `saida/benchmark_*.csv` e `saida/benchmark_resumo.md` e estão analisados no §8 do relatório.

---

## 10. Checklist de entrega (§19) — onde conferir

| Item do §19 | Onde conferir |
|---|---|
| Narrativa fictícia e apartidária | menu `3` (Instruções); §2.1 do relatório |
| Pelo menos cinco fases integradas | seções 1–5; a Fase 5 usa os motores das Fases 1–3 |
| Modo manual com feedback | qualquer jogada recusada nas seções 1–5 |
| Solver resolve um desafio real explorando estados | seção 6; `resolver` na Fase 5 |
| Registros em estrutura própria, armazenados em vetor | `Registro` (seção 1); vetor = `list` (§5.2 permite) |
| Embaralhamento reproduzível por seed | seção 8, linha "Dados reproduzíveis" |
| Bubble, Merge e Quick implementados e testados | seção 1 (`comparar`); `tests/test_ordenacao.py` |
| Pilha, fila e lista ligada implementadas e usadas no jogo | seção 2 |
| Recursão implementada e explicada | DFS recursiva (seção 6); Merge e Quick Sort; inserção na AVL |
| Grafo modelado e documentado | seção 3; §3.3 do relatório |
| BFS e DFS implementadas e comparadas | seção 6; §6.3 do relatório |
| Árvore de busca apresentada | `saida/arvore_*.txt` (seção 6) |
| AVL para busca e inserção de estados | seção 4; também é o conjunto de visitados do solver |
| Estados distinguem posição, pistas, portas e energia | seção 4, etapa 1 |
| Testes com casos-limite e integração | seção 9 |
| Métricas e análise de complexidade | §8 do relatório; menu `4` |
| Uso de IAG documentado e validado | [`uso_iag.md`](uso_iag.md); §9 do relatório |
| A professora consegue executar e jogar | `COMECE_AQUI.md` e este guia |

---

## 11. Demonstração em sala (10 minutos)

Roteiro para o §16: uma partida manual e uma execução do solver.

1. **Partida manual (4 min):** `python main.py` → Fase 3 (seção 3). Mostre as duas recusas (C–G e H–F), o `desfazer` e a vitória.
2. **Solver (3 min):** menu `2` → mapa de Verídia → energia 20 → comparar os três (seção 6). Depois, repita com energia 7 para mostrar que não há solução.
3. **Integração (2 min):** Fase 5 com `resolver` e `relatorio` (seção 5). Mostre o veredito.
4. **Testes (1 min):** `python -m pytest`.
