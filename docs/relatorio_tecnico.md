# Relatório Técnico — Urna Lógica: O Enigma da Eleição de Verídia

**IPT · Mestrado Profissional em Computação Aplicada · Estruturas de Dados e Análise de Algoritmos**

| | |
|---|---|
| Autor | Lucas Torquato Gomes |
| Matrícula | 44462 |
| Professora | *(preencher)* |
| Data de entrega | *(preencher)* |
| Versão do código | 390 testes automatizados passando · Python 3.11 ou superior · sem dependências externas para jogar |

> **Rascunho.** O texto foi redigido com apoio de IAG (ver §9) a partir do código, dos testes e das medições do benchmark.
> Os números das tabelas foram copiados das saídas do próprio programa (`saida/benchmark_resumo.md`, `saida/relatorio_auditoria_Z03.txt`).
> Revisar, ajustar a redação e preencher os trechos marcados com *(preencher)* antes de exportar para PDF.
> Todos os nomes, locais, registros e códigos citados são fictícios.

---

## 1. Resumo do jogo e objetivo

*Urna Lógica* é um jogo de lógica e investigação, jogável no terminal ou no navegador. O jogador é Analista de Integridade de Dados da Comissão Independente de Verificação (CIV) de Verídia, uma cidade fictícia, em 2042. No fim do dia da eleição municipal, o sistema de auditoria travou durante a cópia de segurança: nenhum dado foi alterado, mas os registros ficaram fora de ordem e o histórico de por onde cada documento passou se perdeu. O jogador precisa responder à pergunta do enunciado: *é possível reconstruir uma trilha coerente entre os registros de origem, os locais de votação e o relatório final, respeitando todas as regras do cenário?*

O jogo tem cinco fases. Cada fase concede um selo de auditoria; com os cinco selos, o **Cofre de Verificação** se abre. Cada fase põe em uso um grupo de conteúdos da disciplina:

| Fase | Conteúdo principal |
|---|---|
| 1. O Arquivo Embaralhado | vetor de registros, aleatoriedade com seed, Bubble/Merge/Quick Sort, chave composta, estabilidade |
| 2. A Central de Triagem | fila, pilha e lista duplamente ligada; desfazer |
| 3. O Mapa das Seções | grafo, estados, BFS e DFS (iterativa e recursiva), árvore de busca |
| 4. O Cofre dos Estados | chave de estado, AVL como conjunto de visitados, rotações |
| 5. A Auditoria Final | integração de tudo: o solver e o modo manual produzem trilhas que um validador independente refaz pelas regras |

Desde o início, o objetivo técnico foi que **nenhuma resposta estivesse escrita no código**. As soluções são encontradas por busca ou calculadas pelas mesmas regras que julgam o jogador. Um relatório final refaz todas as verificações a partir dos dados brutos.

Para jogar: `python3 main.py` no terminal ou `python3 main.py --web` no navegador. As opções são `--seed N`, `--sem-cor` e `--cenario arquivo.json`; esta última troca os dados das Fases 1, 2 ou 3 por outro JSON validado. O arquivo `COMECE_AQUI.md` explica como executar e onde está cada entregável. O `docs/GUIA_INSPECAO_DOCENTE.md` traz um roteiro de inspeção para cada fase, e a `docs/matriz_inspecao_codigo.xlsx` liga cada algoritmo da disciplina ao arquivo, à linha e ao teste correspondentes.

### 1.1 Conceitos da disciplina e decisões de projeto

O quadro abaixo resume as escolhas técnicas do jogo. Para cada conceito da disciplina, ele mostra:
- a decisão tomada no jogo;
- a alternativa considerada e por que foi descartada;
- a evidência (teste ou medição) que sustenta a escolha.

As seções indicadas trazem os detalhes.

| Conceito da disciplina | Decisão no jogo | Alternativa descartada e por quê | Evidência |
|---|---|---|---|
| **Fila (FIFO):** o primeiro a entrar é o primeiro a sair. Encadeada, insere e remove em O(1). | Fila encadeada própria: guarda a chegada das evidências na Fase 2 e serve de fronteira da BFS. | `list` com `pop(0)` custa O(n) por remoção. `collections.deque` é biblioteca pronta, vetada pelo §6.2. | `test_fila.py`; §5 |
| **Pilha (LIFO):** desfaz primeiro a ação mais recente. | Pilha encadeada própria em quatro usos: a pilha da mesa (Fase 2), o histórico do `desfazer` (Fases 1–3), a DFS iterativa e a reconstrução do caminho. Cada ação guarda só o necessário para a operação inversa. | Guardar uma cópia do estado inteiro a cada ação: custa O(n) por ação e esconde o papel da pilha. | `test_desfazer_cada_tipo_de_acao`; §5, §10.1 |
| **Lista ligada simples × dupla:** na dupla, cada nó aponta também para o anterior. | Lista **duplamente ligada com sentinelas** para o livro de custódia e para o arquivo de descarte. O arquivo fica em ordem de id, então há inserção no meio. | Na lista simples, remover do fim (o que o desfazer faz) custa O(n). Sem sentinelas, a lista vazia e as pontas viram casos especiais. | `test_lista_ligada.py` (23 testes); `test_insercao_no_meio_do_arquivo`; §5 |
| **Chave composta:** tuplas comparam campo a campo (ordem lexicográfica). | O jogador digita o critério. A chave é a tupla `(zona, secao, horário em segundos)`. | Ordenar por um campo só não basta: o enunciado (§5.3) avisa, e o jogo recusa. Comparar o horário como texto `HH:MM:SS` seria mais caro. | `test_ordenar_so_pelo_primeiro_campo_nao_basta`; §3.1 |
| **Estabilidade:** um algoritmo estável mantém a ordem relativa dos elementos iguais. | O lote é aceito só pela chave pedida, sem desempate extra. O comando `comparar` mostra quais algoritmos são estáveis. | Usar o id como desempate na aceitação recusaria o Quick Sort (não estável) em ordens que o enunciado considera corretas. | `test_estrategia_por_passadas_falha_com_quick`; §2.2, §9 |
| **Pior caso do Quick Sort:** O(n²) quando o pivô divide mal. | Partição de Hoare, pivô mediana-de-três e recursão primeiro no lado menor. | Lomuto com o último elemento como pivô degenera em dados já ordenados e com muitas chaves repetidas. | `test_quick_sem_pior_caso_em_dados_ordenados`; §6.1, §8.3 |
| **Merge Sort:** O(n log n) garantido e estável, com O(n) de memória extra. | É o algoritmo usado nas etapas de apoio: relatório final, tabela de resultados e verificação de integridade (§9.3 do enunciado). | Bubble Sort, por ser O(n²). Quick Sort, por não ser estável: linhas empatadas poderiam trocar de lugar. | `test_resultados_ordenados_com_merge_e_csv`; §2.6 |
| **Grafo: lista × matriz de adjacência; dirigido × não dirigido.** | **Lista de adjacência**, com vizinhos em ordem de id. O grafo é **não dirigido**: os trajetos entre prédios valem nos dois sentidos, e as restrições ficam nas condições da aresta (pista, porta, custo), não na direção. | Matriz: ocupa O(V²) para um grafo esparso (12 arestas em 36 pares possíveis). Vizinhos fora de ordem: a ordem de visita deixaria de ser verificável em teste. | `test_grafo.py`; `test_bfs_ordem_e_caminho_no_prototipo`; §3.3 |
| **Estado e chave de estado:** dois estados são iguais só se tudo o que muda as ações possíveis for igual. | Estado = (posição, pistas, portas, energia). Pistas e portas entram ordenadas na chave, então `{AUT, SEQ}` e `{SEQ, AUT}` geram a mesma chave. | Só a posição: confunde estados com pistas diferentes (§8.2). Sem a energia: um estado com menos energia seria tratado como "já visitado", e o solver poderia declarar inalcançável um destino que existe. | `test_mesma_posicao_pistas_diferentes_chaves_diferentes`; §3.4, §10.1 |
| **AVL:** árvore de busca com altura garantida O(log n), mantida por rotações. | A AVL é o conjunto de visitados das três buscas e o cofre da Fase 4. Ela registra cada rotação e desenha altura e fator de balanceamento. | Árvore binária de busca comum: degenera para O(n), e as chaves da BFS chegam quase ordenadas. `set`/`dict` do Python: não é a estrutura pedida (§8.1) e não mostra rotações nem altura. | 100 000 chaves crescentes → altura 17 (§8.5); `test_altura_logaritmica` |
| **BFS × DFS:** a BFS (fila) acha o menor número de ações; a DFS (pilha) guarda menos fronteira, mas não garante o caminho mais curto. | **BFS** é o solver padrão (`resolver` na Fase 5 e conferência da custódia): o jogo quer a trilha com menos ações, e o espaço de estados é pequeno. A DFS fica disponível para comparação. | DFS como padrão: devolve rotas de 19 ações com energia 20. Para custo mínimo seria preciso busca de custo uniforme, registrada como melhoria. | Tabela do §6.3 (5 × 19 ações); `test_energia_20_bfs_menos_acoes_mas_nao_menor_custo` |
| **Momento de marcar "visitado".** | A BFS marca o estado ao **gerá-lo**, para que ele nunca entre duas vezes na fila. A DFS iterativa marca ao **desempilhar** e empilha os filhos em ordem inversa, para ter a mesma ordem de visita da recursiva. | Marcar ao desempilhar na BFS deixaria entrar estados repetidos na fila. Marcar ao empilhar na DFS mudaria a ordem de visita em relação à recursiva. | `test_dfs_iterativa_e_recursiva_visitam_na_mesma_ordem`; §6.2 |
| **Recursão:** caso-base, chamada recursiva e condição de retorno. | A DFS recursiva tem três casos-base explícitos: estado já visitado, objetivo alcançado e limite de profundidade (200). O limite de recursão do Python não é alterado. | Aumentar `sys.setrecursionlimit`: esconde o problema e pode derrubar o interpretador em mapas grandes. | `test_limite_de_profundidade_da_dfs`; §6.2 |
| **Solver que respeita as regras** (§13, Etapa 11). | Há um único motor de regras (`Problema`) para o jogador, o solver e o relatório. O validador refaz cada trilha passo a passo. | Um solver com regras próprias, ou uma sequência fixa no código, que o enunciado veta nos §6.3 e §9.1. | `test_integracao_manual_e_solver_mesmas_regras`; relatório com dados adulterados (§7); §4.1 |
| **Reprodutibilidade:** a mesma seed gera a mesma sequência. | O gerador de registros, o embaralhamento e os sorteios da Fase 4 usam um `random.Random(seed)` local. A seed padrão é 2042 e aparece na tela. | Usar o `random` global: qualquer outra chamada no programa mudaria a sequência. | `test_nao_depende_do_random_global`; §3.1 |

---

## 2. História, fases, regras e condições de vitória

### 2.1 Narrativa

**Decisão.** O enunciado já fixa o cenário: Verídia, a CIV, o Analista de Integridade de Dados, os cinco selos, o Cofre de Verificação, o nome de cada fase e a sua mensagem de abertura. O jogo mantém todos esses textos. O que acrescentei foi um **significado concreto** para cada elemento, tirado do trabalho real de uma auditoria de apuração. Uma primeira versão usava os termos do enunciado sem explicá-los ("pistas", "portas", "energia", "memória do sistema") e ficava abstrata: o jogador não entendia *por que* uma regra existia. O enunciado pede que "a narrativa ajude a entender as regras" (§13, Etapa 10). Por isso cada regra agora tem um motivo dentro da história.

**Premissa.** Fim do dia da eleição municipal. As seções já enviaram seus resultados. Às 19h12 o sistema de auditoria trava durante a cópia de segurança. Nada foi alterado, mas os registros ficaram fora de ordem e o histórico de por onde cada documento passou se perdeu. A CIV, apartidária, precisa dizer até a manhã seguinte se a apuração pode ser reconstruída de ponta a ponta.

**O que cada elemento é na história:**

| Elemento do enunciado | Na história | Por que a regra existe |
|---|---|---|
| Registro de votação | Uma linha do resultado de uma seção: zona, seção, opção (código fictício), horário de processamento e situação da conferência | — |
| Ordem zona → seção → horário (Fase 1) | A conferência é feita seção por seção, na ordem em que os dados chegaram | Um campo só não basta: há horários iguais em zonas diferentes |
| Evidências E1…E6 (Fase 2) | Documentos físicos de uma seção: boletim de urna, comprovante de transmissão, lacre, termo de encerramento, uma segunda via e uma anotação sem assinatura | A segunda via e a anotação não valem como prova e vão para o arquivo |
| Sequência E2 → E4 → E1 → E6 | O protocolo da CIV: resultado, prova de que foi transmitido, prova de que a urna estava lacrada, termo que encerra a seção | — |
| Fila / pilha / lista ligada | Documentos chegam por ordem de chegada; podem ser deixados de lado numa pilha sobre a mesa; os aceitos vão para o livro de custódia | Só se pega o da frente da fila e o de cima da pilha |
| Mapa e locais (Fase 3) | A equipe refaz em pessoa o percurso dos documentos pelos prédios da cidade | — |
| Energia | Horas que restam no plantão de 12 h; cada trajeto leva as horas indicadas | Limita desvios e diferencia "menos trajetos" de "menos horas" |
| Pista AUT / SEQ | Código de autenticação (cartório da Unidade Leste) / planilha de sequência dos lacres (cartório da Unidade Oeste) | O terminal exige o código; a portaria do Arquivo Oeste exige a planilha |
| Porta PV | Porta do Centro de Validação, liberada no terminal do Posto de Autenticação | Obriga a passar pela autenticação antes da validação (§7.5) |
| Estado / "o sistema" (Fase 4) | Uma situação da equipe (local, pistas, portas, horas) / o verificador automático da CIV | Sem índice, o verificador confere as mesmas situações milhares de vezes |
| Cofre dos estados | O índice das situações já conferidas, organizado como AVL | — |
| Solver | O verificador automático da CIV (BFS/DFS) | — |
| Selo | A assinatura da CIV em cada etapa comprovada | — |
| Cofre de Verificação | Onde ficam as mídias originais das urnas; só é aberto com os cinco selos | — |

**Como o texto chega ao jogador.** A abertura do jogo apresenta a premissa e deixa claro que nada ali é real ou partidário: *"o objetivo não é favorecer ninguém, é verificar se a apuração pode ser reconstruída"*. Cada fase mostra, nesta ordem: a mensagem de abertura do enunciado, sem alteração; um parágrafo com a situação concreta; e o objetivo, com as regras escritas em termos da história. O menu Instruções traz um glossário com os termos acima. O mapa diz o que cada código significa (campo opcional `glossario` do JSON), então as recusas explicam o motivo: *"A passagem C–G exige a pista SEQ (planilha de sequência dos lacres)."* Os nomes técnicos (pista, porta, energia, estado) continuam aparecendo, para que o modelo de estado do enunciado (§7.3) seja reconhecível. Em qualquer fase valem os comandos `ajuda`, `estado`, `desfazer`, `reiniciar` (só a fase atual) e `voltar`.

### 2.2 Fase 1 — O Arquivo Embaralhado (Selo da Ordem)

- **Situação:** 16 registros fictícios chegam embaralhados por Fisher–Yates com seed 2042. A seed é exibida na tela.
- **Pista do enunciado:** "Ordenar por zona, depois seção e, em caso de empate, por horário."
- **Comandos:**
  - `criterio <campo>[,<campo>…]` monta a chave. O jogador digita os campos, e transformar a pista numa chave composta é o próprio enigma.
  - `ordenar bubble|merge|quick`, `comparar`, `enviar` e `desfazer`.
- **Regra de vitória:** `enviar` só é aceito se:
  1. não houver nenhuma posição `i` com `chave(v[i]) > chave(v[i+1])` pela chave (zona, seção, horário);
  2. o vetor tiver exatamente os mesmos registros do original, nenhum perdido ou duplicado.
- **Feedback:** a recusa aponta a primeira posição onde a ordem quebra, os dois registros envolvidos e o campo responsável. Os dados do arquivo foram montados com empates propositais, por isso ordenar só por zona é recusado logo nas primeiras posições.
- **Ponto didático extra:** o jogador pode ordenar várias vezes seguidas, por exemplo horário → seção → zona. Essa estratégia por passadas só funciona com algoritmo estável: Merge e Bubble passam, Quick falha. O comando `comparar` mostra lado a lado comparações, movimentações, tempo e estabilidade dos três algoritmos.

### 2.3 Fase 2 — A Central de Triagem (Selo da Custódia)

Seis evidências E1…E6 chegam numa **fila**. É preciso montar, numa **lista ligada** de custódia, a sequência-alvo E2 → E4 → E1 → E6. O alvo é lido do arquivo `custodia_padrao.json`, não está no código.

| Ação | Efeito | Regra (função pura testada isoladamente) |
|---|---|---|
| `aceitar` | frente da fila → fim da custódia | a frente é o próximo item do alvo |
| `guardar` | frente da fila → pilha temporária | a pilha tem menos de 3 itens |
| `retirar` | topo da pilha → fim da custódia | o topo é o próximo item do alvo |
| `arquivar` | frente da fila → arquivo de descarte, inserida na posição que mantém a ordem de id | a evidência não faz parte do alvo |
| `desfazer` | aplica a operação inversa da última ação | pilha de histórico, ordem LIFO |

- **Vitória:** a custódia é igual ao alvo, na ordem.
- **Recusas:** toda ação recusada explica o motivo e não altera nenhuma estrutura.
- **Beco sem saída:** se o jogador chegar a um estado sem nenhuma ação válida (por exemplo, pilha cheia com E1, E2, E3 e E4 na frente), o jogo avisa e sugere `desfazer` ou `reiniciar`.
- **Solução mínima:** 7 ações (guardar E1, aceitar E2, arquivar E3, aceitar E4, retirar E1, arquivar E5, aceitar E6). Ela foi encontrada pela BFS e não está escrita no código.

### 2.4 Fase 3 — O Mapa das Seções (Selo da Rota)

O mapa de Verídia é um **grafo não dirigido com 9 locais e 12 conexões**:

| Local | Nome | Papel |
|---|---|---|
| A | Central de Auditoria | sede da CIV; início |
| B | Arquivo Norte | registros recebidos da zona norte |
| C | Arquivo Sul | cópias de conferência dos boletins |
| D | Unidade Leste | cartório; ao entrar, a equipe recebe a pista **AUT** (código de autenticação) |
| E | Unidade Oeste | cartório; ao entrar, a equipe recebe a pista **SEQ** (planilha de sequência dos lacres) |
| G | Arquivo Oeste | depósito das urnas lacradas; a portaria exige SEQ |
| H | Posto de Autenticação | terminal que libera a porta **PV** (porta do Centro de Validação) |
| I | Depósito Central | almoxarifado; beco sem saída |
| F | Centro de Validação | onde a trilha é conferida; destino |

| Conexão | Custo | Condição |
|---|---|---|
| A–B, A–C, B–I, C–E, D–H | 1 | — |
| B–D, D–E | 2 | — |
| C–G, E–G, H–G | 1 | exige a pista SEQ |
| G–F | 1 | exige a porta PV ativa |
| H–F | 4 | exige a porta PV ativa |

**Regras formais** (cada uma tem teste próprio):

| ID | Regra |
|---|---|
| R1 | `mover v` exige uma conexão ativa entre o local atual e `v`. |
| R2 | Se a conexão exige a pista `p`, o jogador precisa já ter `p`. |
| R3 | Se a conexão exige a porta `q`, `q` precisa estar ativa. |
| R4 | É preciso ter energia ≥ custo da conexão; ao mover, a energia diminui pelo custo. Na história, energia são as horas que restam no plantão e o custo é a duração do trajeto. |
| R5 | Ao entrar num local com pista, a pista é coletada automaticamente. |
| R6 | `ativar` só funciona no terminal da porta, exige a pista AUT e custa 1 de energia. |
| R7 | Objetivo: chegar a F. Por R3 e R6, isso só é possível depois de autenticar em H. |

O caminho mais curto em número de conexões, A → C → G → F, é **inválido** porque viola R2 e R3. No modo manual o jogador começa com 12 de energia. A tela lista todas as ações possíveis a partir do local atual, com ✓/✗ e o motivo de cada bloqueio, e avisa quando o jogador volta a uma configuração que já tinha com energia igual ou maior ("este desvio só gastou energia"). Na vitória, o jogo compara a rota do jogador com a da BFS.

### 2.5 Fase 4 — O Cofre dos Estados (Selo da Memória)

Todo o material desta fase vem de uma execução real da BFS no mapa com energia 12. As respostas são **calculadas** pela chave de estado e pela AVL, nunca escritas no código. A fase tem três etapas:

1. **"O estado que parece igual" (§8.2 do enunciado).** Quatro pares de configurações. O primeiro é sempre o caso do enunciado: mesmo local, pistas diferentes. O jogador responde `igual` ou `diferente`, e a explicação aponta qual campo da chave difere.
2. **Indexar no cofre.** O jogador acompanha as chaves que a BFS tentou guardar, na ordem em que tentou. Para cada uma, prevê se ela é nova (e qual rotação vai causar: nenhuma, LL, RR, LR ou RL) ou repetida.
   - A resposta certa é obtida inserindo a chave numa cópia da AVL.
   - No primeiro erro, o jogo mostra o caminho de inserção como dica. No segundo, mostra a resposta.
3. **Prova do cofre.** O jogo explora todo o espaço de estados do mapa com a BFS, com e sem controle de repetidos. São **237 expansões contra 30 296**, uma redução de 128 vezes.

Erros não bloqueiam o avanço. Como a professora precisa conseguir terminar o jogo (§17), a fase é didática, não punitiva.

### 2.6 Fase 5 — A Auditoria Final (Selo da Verificação)

A fase encadeia as anteriores numa trilha única:

1. O jogador escolhe um lote (Z01, Z02 ou Z03), que chega embaralhado com a seed.
2. Ordena o lote pela chave da auditoria. Os 4 primeiros registros **CONFERIDOS** do lote ordenado viram o alvo da custódia. Assim, o resultado da Fase 1 alimenta a Fase 2.
3. Monta a custódia com o motor da Fase 2. A ordem de chegada é embaralhada e **conferida pela BFS antes de ser entregue**: se não houver solução, o jogo re-embaralha com a seed seguinte.
4. Leva a trilha de A até F com o motor da Fase 3.
5. Gera o **relatório de encerramento**.

Em cada etapa o jogador pode jogar manualmente ou digitar `resolver`. Nesse caso, a solução do solver é **reaplicada pelas mesmas regras do modo manual**. O relatório não confia no que a tela mostrou. Ele refaz tudo a partir dos dados brutos e só dá o veredito **CONSISTENTE** se as três verificações passarem:

1. **Ordenação:** ordem correta e nenhum registro perdido ou duplicado.
2. **Custódia:** o alvo é o que o lote exige, e a trilha de ações é revalidada.
3. **Mapa:** a trilha é revalidada pelas regras R1–R7, incluindo a energia.

Exemplo real, lote Z03 com seed 2042, resolvido pelo solver (`saida/relatorio_auditoria_Z03.txt`, trecho):

```text
1. Ordenação ......... OK  (Merge Sort; 15 comparações, 24 movimentações)
2. Custódia .......... OK  (solver BFS; 8 ações)
   VR-0073 → VR-0031 → VR-0097 → VR-0007
3. Trilha no mapa .... OK  (solver BFS; 5 ações, energia consumida 9)
   A → B → D → H → [PV] → F
   busca: 53 estados expandidos em 1.597 ms
   revalidada pelas regras R1–R7 em 0.020 ms
VEREDITO: CONSISTENTE — a trilha decorre das regras e foi revalidada passo a passo.
```

O relatório também traz a comparação BFS × DFS × DFS recursiva em três cenários, com as linhas ordenadas pelo Merge Sort do projeto (§9.3 do enunciado).

---

## 3. Modelagem dos dados, do grafo e dos estados

### 3.1 Registros (Fase 1)

`Registro` é uma `dataclass(frozen=True, slots=True)`. Por ser imutável, as ordenações movem referências e nunca alteram os dados.

| Campo | Tipo | Observação |
|---|---|---|
| `id_registro` | texto (`VR-0081`) | único; o carregador rejeita duplicados |
| `zona`, `secao`, `opcao` | inteiros | `opcao` é um código fictício |
| `timestamp_s` | inteiro | `HH:MM:SS` convertido em segundos, o que deixa a comparação numérica e barata |
| `status` | enum | `PENDENTE`, `CONFERIDO`, `DIVERGENTE` |
| `ordem_original` | inteiro | **extra:** posição antes do embaralhamento; serve para provar que nada se perdeu e para demonstrar estabilidade |
| `lote` | texto | **extra:** agrupa registros para a Fase 5 |

- **Chaves:** uma chave é uma função `registro → tupla`.
  - A tupla compara lexicograficamente, então `(zona, secao, timestamp_s)` implementa a pista "zona, depois seção, depois horário" sem nenhum código especial.
  - A regra de aceitação usa só esses três campos. Registros empatados nos três podem ficar em qualquer ordem, porque o enunciado não diz nada sobre eles.
  - Uma segunda chave, com o id como desempate, dá ordem total e é usada quando três algoritmos precisam produzir resultados idênticos (testes e relatórios).
- **Gerador:**
  - `gerar_registros(n, seed)` sorteia horários de um conjunto pequeno, cerca de n/4 valores, para forçar empates.
  - `embaralhar(v, seed)` é um Fisher–Yates próprio que usa um `random.Random(seed)` local, nunca o gerador global.
  - Mesma seed ⇒ mesma sequência. Isso é testado, assim como a uniformidade aproximada das permutações.

### 3.2 Estado da Central de Triagem (Fase 2)

`EstadoTriagem = (fila, pilha, custodia, arquivo)` é uma tupla imutável de tuplas. É o estado usado pelo solver. A fase jogável mantém as estruturas encadeadas de verdade (Fila, Pilha, ListaLigada). Antes de cada ação, ela tira um *snapshot* das estruturas e pergunta ao `ProblemaTriagem` se a ação é válida. Por isso o solver e o jogador são julgados pelas **mesmas** funções.

### 3.3 Grafo (Fase 3)

O mapa é representado por **lista de adjacência**: um dicionário de vértice para lista de arestas, com os vizinhos mantidos em ordem de id.

- **Por que não matriz:** o grafo é esparso (12 arestas em 36 pares possíveis de 9 vértices). A lista ocupa O(V + E) e percorre os vizinhos em O(grau); uma matriz ocuparia O(V²).
- **Por que vizinhos ordenados:** a ordem de visita da BFS e da DFS fica determinística, e os testes podem conferir ordens de visita exatas.
- **Arestas:** guardam custo, pista exigida, porta exigida e um campo `ativa` (conexões interrompidas).
- **Vértices:** guardam a pista que fornecem e a porta de que são terminal.
- **Carregamento:** o mapa vem de JSON validado (`mapa_veridia.json`), com mensagens de erro que indicam o ponto exato do problema. O grafo rejeita aresta duplicada, laço, custo negativo e vértice inexistente.

### 3.4 Estado do mapa e chave de estado (Fases 3–5)

`EstadoMapa = (posicao, pistas, portas, energia)`, exatamente o modelo mínimo do §7.3 do enunciado. A **chave canônica** é:

```text
(posicao, tuple(sorted(pistas)), tuple(sorted(portas)), energia)    ex.: ('H', ('AUT',), ('PV',), 5)
```

- **Conjuntos ordenados:** pistas e portas são conjuntos. Ordená-los na chave faz `{AUT, SEQ}` e `{SEQ, AUT}` gerarem a mesma chave, e a Fase 4 mostra isso ao jogador.
- **Mesmo local, chaves diferentes:** dois estados no mesmo local com pistas diferentes têm chaves diferentes, que é o enigma §8.2.
- **Energia na chave:** a energia entra na chave porque muda as ações possíveis. Um estado com menos energia pode ficar sem saída. O custo dessa decisão é um espaço de estados maior: a DFS chega a alternar A ↔ B, porque cada passagem é um estado diferente. O efeito foi medido (ver §6.3 e §8).
- **Uso na AVL:** a chave é uma tupla de textos e inteiros, totalmente comparável, e serve diretamente como chave da AVL.

### 3.5 Ações e validação

Toda ação é um `Acao(tipo, args)`, e toda regra devolve `Validacao(ok, motivo)`. O *motivo* é a mesma frase que o jogador lê quando uma tentativa é recusada, então a explicação do jogo e a regra são a mesma coisa.

---

## 4. Arquitetura do software e divisão dos módulos

### 4.1 Princípio central: um único motor de regras

Toda fase que pode ser resolvida por busca implementa a interface `Problema`:

```text
            ┌────────────── Problema (regras da fase) ──────────────┐
            │ estado_inicial() · candidatas(s) · validar(s, a)       │
            │ resultado(s, a) · custo(s, a) · objetivo(s) · chave(s) │
            └──────────────▲──────────────────────────▲─────────────┘
                           │                          │
          Modo manual (jogador escolhe a ação)   Solver (BFS/DFS escolhe a ação)
          validar() → motivo da recusa           acoes(s) = candidatas válidas
```

- **Uma única fonte de verdade:** `validar` diz o que é permitido. O solver só enxerga as ações que `validar` aceita. O jogador pode tentar qualquer ação e recebe o motivo quando ela é recusada.
- **Validador de trilha:** `validar_trilha(problema, ações)` reexecuta uma sequência pelo mesmo `Problema` e aponta a primeira ação inválida e a regra violada. É assim que a Fase 5 demonstra que o resultado decorre das regras.
- **Duas fases, um mecanismo:** o mesmo BFS/DFS resolve o mapa (Fase 3) e a custódia (Fase 2). É a segunda prova de que não há sequência fixa escondida.

### 4.2 Camadas

```text
interface/   CLI, menus, desenho ASCII das estruturas, textos       ← único lugar com print/input
web/         servidor local e página; manda às fases os mesmos comandos da CLI
    ↓
fases/       Fase 1..5: orquestram regras + estruturas               relatorios/  auditoria, resultados, benchmark
    ↓                                                                     ↓
solver/      Problema, BFS, DFS iterativa/recursiva, árvore de busca, validador
algoritmos/  Bubble, Merge, Quick, chaves, verificadores             dados/  gerador com seed, carregador JSON
dominio/     Registro, Evidência, Ação, Validação, EstadoMapa, Selos
    ↓
estruturas/  Pilha, Fila, ListaLigada, AVL, Grafo                   ← não importa nada do projeto
```

Regras de dependência adotadas:

1. As dependências só apontam para baixo.
2. Não há `print`/`input` fora de `interface/`. As exceções são o script de benchmark e as duas mensagens que o servidor web imprime no terminal, ao iniciar e ao encerrar. Fases e solver devolvem objetos de resultado, então tudo é testável sem tela.
3. As fases não conhecem a CLI nem a web. As duas interfaces só chamam `fase.tentar(acao)` e desenham o retorno.
4. As estruturas exigidas são implementação própria.
   - Não usamos `collections.deque`, `heapq` nem `queue`.
   - Registros, evidências e tabelas de resultado são ordenados sempre pelos algoritmos do projeto.
   - O `sorted()` do Python aparece no jogo só para pôr em ordem as pistas e portas de um estado (conjuntos de um ou dois códigos), na chave canônica e na tela. Nos testes, ele serve de oráculo para conferir as ordenações.
   - A `list` do Python é usada como o vetor da Fase 1, o que o §5.2 do enunciado permite ("estrutura equivalente de acesso indexado").

### 4.3 Módulos

| Pacote | Arquivos principais | Responsabilidade |
|---|---|---|
| `estruturas/` | `pilha.py`, `fila.py`, `lista_ligada.py`, `avl.py`, `grafo.py`, `no.py` | estruturas próprias com testes |
| `algoritmos/` | `ordenacao.py`, `metricas.py`, `chaves.py`, `verificacao.py` | ordenações instrumentadas, chaves, verificação de ordem e integridade |
| `dominio/` | `registro.py`, `evidencia.py`, `acao.py`, `estado_mapa.py`, `progresso.py` | entidades imutáveis do jogo |
| `dados/` | `gerador.py`, `carregador.py`, `cenarios/*.json` | dados reprodutíveis e cenários validados |
| `solver/` | `problema.py`, `busca.py`, `arvore_busca.py`, `resultado.py`, `validador.py` | busca genérica, métricas e revalidação |
| `fases/` | `base.py`, `fase1_arquivo.py` … `fase5_auditoria.py` | regras e estado de cada fase, desfazer |
| `relatorios/` | `auditoria.py`, `resultados.py`, `benchmark.py` | relatório de encerramento, histórico da sessão, medições |
| `interface/` | `cli.py`, `telas/`, `render.py`, `textos.py`, `cores.py` | menus, desenho das estruturas, narrativa |
| `web/` | `servidor.py`, `serializar.py`, `static/` | o mesmo jogo no navegador (`--web`), sem regras próprias e só com a biblioteca padrão |

Cada fase herda da classe abstrata `Fase` e implementa `iniciar`, `reiniciar`, `comandos_disponiveis`, `tentar`, `desfazer`, `estado_visivel`, `concluida` e `selo`. A CLI e a web tratam as cinco fases de forma uniforme por essa interface.

O código-fonte soma cerca de 5 300 linhas de Python, mais cerca de 750 da página web. Os testes somam cerca de 2 600 linhas. O documento `ARQUITETURA.md` detalha as decisões e a rastreabilidade de cada requisito (RF01–RF12) até os módulos e testes.

---

## 5. Implementação das estruturas de dados

| Estrutura | Implementação | Operações | Complexidade | Onde é usada |
|---|---|---|---|---|
| Vetor | `list` do Python | acesso por índice, escrita | O(1) | Fase 1 |
| Pilha | encadeada (nó com `prox`) | `push`, `pop`, `peek`, `is_empty`, `len` | O(1) | desfazer (Fases 1–3), pilha temporária (Fase 2), DFS iterativa, reconstrução do caminho, percurso em ordem da AVL |
| Fila | encadeada com ponteiros `inicio`/`fim` | `enqueue`, `dequeue`, `peek`, `is_empty`, `len` | O(1) | fila de entrada (Fase 2), BFS |
| Lista ligada | **duplamente ligada** com sentinelas cabeça e cauda | inserir/remover no início, no fim e numa posição; `buscar`, `obter`, `primeiro`, `ultimo`, percurso nos dois sentidos | O(1) nas pontas; O(n) no meio | custódia e arquivo (Fase 2) |
| AVL | nós com altura; mapa chave → valor | `inserir`, `buscar`, `altura`, `em_ordem`, fator de balanceamento; rotações LL, RR, LR, RL | O(log n) no pior caso | visitados do solver (Fases 3–5), cofre (Fase 4) |
| Grafo | lista de adjacência | adicionar vértice/aresta, `vizinhos`, `aresta(u, v)` | vizinhos O(grau) | mapa (Fase 3) |

**Justificativas**

- **Pilha e fila encadeadas.** Com elas, o custo de cada operação é O(1) e explícito. Uma `list` usada como fila custaria O(n) em `pop(0)`.
- **Lista duplamente ligada com sentinelas.**
  - O desfazer remove o último item da custódia. Com o ponteiro `ant`, isso é O(1); numa lista simples seria O(n).
  - O arquivo de descarte é mantido em ordem de id, o que exige inserção e remoção no meio. Isso exercita as operações por posição.
  - As sentinelas eliminam os casos especiais de lista vazia e de extremidades.
  - `obter(i)` percorre a partir da ponta mais próxima.
- **AVL como conjunto de visitados.**
  - O solver consulta "já vi este estado?" antes de cada expansão. A AVL garante altura ≤ 1,44·log₂(n + 2), então busca e inserção são O(log n) no pior caso.
  - Uma árvore binária de busca comum degeneraria para O(n) com chaves chegando em ordem, e as chaves da BFS chegam quase ordenadas por posição.
  - A AVL registra o tipo de cada rotação e desenha a árvore com altura e fator de balanceamento de cada nó (§8.3 do enunciado).
- **Contrato de erros.**
  - Remover de uma estrutura vazia lança `EstruturaVaziaError`, uma exceção do projeto. A fase converte o erro numa mensagem ao jogador.
  - Um índice inválido lança `IndexError`.
  - Uma tentativa inválida **nunca altera** a estrutura, e isso é testado explicitamente.
- **Fila com `devolver_frente`.** O desfazer da Fase 2 precisa devolver uma evidência à frente da fila, o que viola o FIFO estrito de propósito. A operação existe só para o desfazer e está documentada na própria fila. A alternativa, restaurar um snapshot da fila, custaria O(n) por ação e esconderia o papel da pilha de histórico.

**Evidência de rotação (caso LR).** A sequência 30, 10, 20 desbalanceia a raiz para a esquerda, com o filho pendendo para a direita. Saída real de `AVL.snapshot_texto()`, com a árvore deitada, raiz à esquerda e fb = altura(esq) − altura(dir):

```text
antes de inserir 20:            depois (rotações registradas: ['LR']):
30 (h=2, fb=+1)                     ┌── 30 (h=1, fb=+0)
    └── 10 (h=1, fb=+0)         20 (h=2, fb=+0)
                                    └── 10 (h=1, fb=+0)
```

Os testes conferem a forma exata da árvore depois de cada um dos quatro casos de rotação. Também verificam, após 5 000 inserções em ordem crescente, decrescente e aleatória, que |fb| ≤ 1 em todos os nós e que a altura respeita o limite teórico.

---

## 6. Implementação e comparação dos algoritmos

### 6.1 Ordenação

Os três algoritmos têm a mesma assinatura: `algoritmo(v, chave, m) -> list`. Cada um ordena **uma cópia**, o que mantém o original disponível para a verificação de integridade, e conta suas operações num `ContadorOrdenacao`.

**Convenções de contagem.** Sem uma definição explícita, os números de algoritmos diferentes não seriam comparáveis. Adotamos:

- **comparação** = uma chamada a `menor(chave(a), chave(b))`;
- **movimentação** = uma escrita de elemento numa posição do vetor, incluindo o vetor auxiliar do Merge. Uma troca conta 2.

| Algoritmo | Implementação | Estável |
|---|---|---|
| Bubble Sort | passadas com parada antecipada: se uma passada não troca nada, termina, o que dá o melhor caso O(n) | sim |
| Merge Sort | recursivo, *top-down*, vetor auxiliar; em empate, a intercalação pega da metade esquerda | sim |
| Quick Sort | recursivo, **partição de Hoare** com **pivô mediana-de-três**; recursão primeiro no lado menor | não |

- **Partição de Hoare:** foi escolhida porque lida bem com muitas chaves repetidas, como acontece ao ordenar só por zona, sem degenerar.
- **Mediana-de-três:** evita o pior caso O(n²) em entradas já ordenadas ou invertidas. Isso é testado e também aparece no benchmark (§8).
- **Recursão no lado menor:** limita a profundidade da pilha de chamadas a O(log n).

**Na Fase 1** (16 registros do arquivo, embaralhados com seed 2042, chave zona → seção → horário):

| Algoritmo | Comparações | Movimentações | Aceito |
|---|---|---|---|
| Bubble | 114 | 130 | sim |
| Merge | 48 | 64 | sim |
| Quick | 136 | 52 | sim |

Com n = 16, o Quick faz mais comparações até que o Bubble. É o custo fixo da mediana-de-três e das varreduras de Hoare, que só se paga com n maior. Em compensação, o Quick já é o que menos move elementos. O benchmark (§8) mostra a inversão de comportamento conforme n cresce.

### 6.2 Busca: BFS, DFS iterativa e DFS recursiva

Os três algoritmos recebem um `Problema`, não um grafo. Por isso funcionam sem alteração para o mapa e para a custódia. Todos usam a **AVL como conjunto de visitados** e montam a **árvore de busca** com nós `NoBusca(estado, acao, pai, profundidade, custo_acumulado, ordem_visita)`.

- **BFS.** Usa a `Fila` própria e marca o estado como visitado **ao gerar**, de modo que um estado nunca entra duas vezes na fila. Encontra o caminho com o **menor número de ações**.
- **DFS iterativa.** Usa a `Pilha` própria e marca o estado como visitado **ao desempilhar**. Os vizinhos são empilhados em ordem inversa, para que o primeiro vizinho seja explorado primeiro. Com isso, a ordem de visita é **idêntica** à da versão recursiva, e há teste que confere isso.
- **DFS recursiva** (exigência de recursão, §9.2 do enunciado):
  - caso-base 1: o estado é objetivo, e a função devolve o nó;
  - caso-base 2: o estado já foi visitado, e a chamada termina sem resultado;
  - caso-base 3: a profundidade atingiu o limite (padrão 200), e a chamada é contada como corte;
  - chamada recursiva: para cada ação válida, explora o filho e, na primeira solução encontrada, devolve-a para cima.
  - O limite de recursão do Python não é alterado. O limite de profundidade é documentado como limitação (§10).
- **Caminho.** É reconstruído subindo pelos ponteiros `pai` e empilhando numa `Pilha` para inverter a ordem.
- **Árvore de busca.** Pode ser exportada em texto indentado, com ★ marcando o caminho da solução, e em Mermaid. O menu **Resolver** salva as duas versões em `saida/arvore_<alg>.txt` e `.mmd`.
- **Métricas** de cada execução (RF10): caminho, número de ações, custo, nós gerados, expandidos, repetidos descartados, cortes por profundidade, tamanho máximo da fronteira, estados distintos, altura e rotações da AVL, e tempo. Na DFS recursiva, a "fronteira" é a própria pilha de chamadas, medida pela profundidade máxima.

### 6.3 Comparação BFS × DFS

Medições no mapa de Verídia, com vizinhos visitados em ordem alfabética. "Expandidos" são os estados retirados da fronteira.

| Cenário | Algoritmo | Ações | Custo (energia) | Expandidos | Fronteira máx. |
|---|---|---|---|---|---|
| Energia 20 | BFS | **5** | 9 | 53 | 40 |
| | DFS | 19 | 20 | 105 | 30 |
| | DFS recursiva | 19 | 20 | 105 | 21 |
| Energia 12 (padrão do jogo) | BFS | **5** | 9 | 53 | 40 |
| | DFS | 11 | 12 | 97 | 18 |
| | DFS recursiva | 11 | 12 | 97 | 13 |
| Energia 8 | BFS | **7** | 8 | 92 | 30 |
| | DFS | 7 | 8 | 93 | 12 |
| | DFS recursiva | 7 | 8 | 93 | 9 |
| Energia 7 | os três | sem solução | — | 78 (todos os alcançáveis) | 22 / 11 / 8 |

**Interpretação**

- **A BFS sempre acha o menor número de ações.** A fila processa os estados por profundidade. Isso **não** significa menor custo: com energia 20 a BFS devolve A→B→D→H→ativar→F, com custo 9. Existe outro caminho de custo 8, que só aparece quando a energia é limitada a 8.
- **A DFS "vaga" quando há folga de energia.** Como a energia faz parte da chave, ir de A a B e voltar gera estados novos. A DFS segue o primeiro vizinho em profundidade e gasta a energia antes de achar o destino: 19 ações com energia 20.
- **Menos energia significa menos estados possíveis.** Com energia 8, o caminho curto deixa de ser viável e os dois algoritmos convergem para a mesma rota de 7 ações.
- **A DFS usa menos memória de fronteira** (12 contra 30 com energia 8), que é a vantagem clássica da busca em profundidade.
- **Sem solução, todos exploram tudo.** Com energia 7, os três algoritmos expandem exatamente os 78 estados alcançáveis antes de concluir que o destino é inalcançável.
- **Mais regras do mapa podam a busca.** Pistas e portas eliminam ramos inteiros da árvore de busca (§9.1 do enunciado).

**Controle de repetidos.** Na Fase 4, a exploração completa do espaço de estados do mapa (energia 12, sem parar no objetivo) expande **237** estados com a AVL e **30 296** sem controle de repetidos. Sem o controle, cada ciclo do grafo (A–B–A…) é reexplorado enquanto houver energia, e o número de caminhos cresce exponencialmente com a profundidade.

**Validação cruzada.** Trilhas do jogador e do solver passam pelo mesmo `validar_trilha`. Os testes confirmam três cenários de rejeição do §7.5 do enunciado:

1. A→C→G→F é recusada em `mover G` por R2 (falta a pista SEQ).
2. A→B→D→H→F sem `ativar` é recusada em `mover F` por R3 (porta PV inativa).
3. Com energia 7, o solver declara o destino inalcançável.

---

## 7. Estratégia e resultados dos testes

**Estratégia**

- Um arquivo de teste por módulo ou fase, com `pytest`. O pytest serve só para desenvolvimento; o jogo não depende dele.
- Testes de unidade cobrem cada estrutura e cada regra pura (`pode_*`, R1–R7).
- Testes de propriedade usam oráculos:
  - os três algoritmos de ordenação produzem o mesmo resultado que `sorted()` (permitido só no teste) em vetores aleatórios de vários tamanhos e com muitos valores repetidos;
  - nada é perdido ou duplicado;
  - a AVL mantém |fb| ≤ 1.
- Testes de integração:
  - jogar uma fase pelo mesmo caminho da CLI, com entradas roteirizadas;
  - verificar que o modo manual e o solver são aceitos pelo mesmo validador;
  - percorrer o jogo inteiro, do menu até o Cofre.
- Teste de concordância: um passeio aleatório de 300 passos, com desfazer, na Fase 2, compara a cada passo a decisão da fase jogável com a do `ProblemaTriagem`.
- Testes com dados adulterados: o relatório da Fase 5 é alimentado com um lote invertido, um registro perdido, a trilha A→C→G→F, uma custódia incompleta e um alvo errado. Cada caso precisa ser detectado.

**Resultado: 390 testes, todos passando** (`python -m pytest`, cerca de 10 s).

| Arquivo | Testes | O que cobre (casos mínimos do §15 do enunciado em destaque) |
|---|---|---|
| `test_pilha.py` | 6 | **vazia**, um elemento, ordem LIFO, `peek`, remoção em vazia |
| `test_fila.py` | 8 | **vazia**, ordem FIFO, `devolver_frente`, remoção em vazia |
| `test_lista_ligada.py` | 23 | **inserção e remoção no início, meio e fim**, **busca existente/inexistente**, percurso nos dois sentidos, índices inválidos |
| `test_registro_gerador.py` | 20 | **vetor vazio e com 1 registro**, **mesma seed ⇒ mesma sequência**, independência do `random` global, uniformidade do embaralhamento, conversão de horário, empates gerados |
| `test_carregador.py` | 32 | **carga válida** dos 4 cenários, **id duplicado**, registro inválido, JSON malformado, custódia e mapa inválidos (mensagens com o local do erro), salvar e recarregar |
| `test_ordenacao.py` | 60 | os 3 algoritmos parametrizados: **vazio, 1 elemento, já ordenado, inverso, repetidos, chave composta**; mesmo resultado; **estabilidade** de Bubble e Merge; **Quick sem O(n²)** em dados ordenados; contagens do melhor e pior caso do Bubble |
| `test_grafo.py` | 11 | **vértice isolado**, **destino inalcançável**, **ciclo**, aresta duplicada, laço, custo negativo |
| `test_avl.py` | 15 | **LL, RR, LR, RL com forma exata**, **busca existente/inexistente**, duplicata não cresce a árvore, altura ≤ 1,44·log₂(n + 2) com 5 000 chaves crescentes, decrescentes e aleatórias |
| `test_busca.py` | 37 | **ordem de visita conhecida** no protótipo; DFS iterativa = recursiva; BFS = menor número de ações; tabela de energia 20/9/8/7; **estado repetido não é reexpandido**; limites de profundidade e expansão; árvore de busca (pais, profundidades, exportação) |
| `test_mapa_regras.py` | 19 | R1–R7 isoladas: **porta bloqueada**, **pista coletada**, **energia insuficiente**, os 3 cenários de rejeição do §7.5 |
| `test_fase1.py` | 20 | critério digitado, recusa com posição e campo, desfazer, estratégia por passadas (estável passa, Quick falha) |
| `test_fase2.py` | 23 | cada regra válida/inválida, **tentativa inválida não altera nada**, **desfazer restaura exatamente**, passeio aleatório fase × problema |
| `test_fase3.py` | 16 | partida manual, jogada inválida não altera nada, **energia insuficiente**, aviso de desvio inútil, desfazer devolve energia e pista, **reinício**, vitória comparada com a BFS, manual × solver pelas mesmas regras |
| `test_fase4.py` | 18 | gabarito calculado pela chave e pela AVL, dicas, prova com e sem controle de repetidos |
| `test_fase5.py` | 29 | etapas, alvo derivado do lote, re-embaralhamento até haver solução, `resolver`, relatório com dados adulterados, jogo inteiro pela CLI até o Cofre |
| `test_resolver.py` | 7 | menus Resolver e Resultados: três algoritmos, arquivos da árvore, cenário sem solução, entradas inválidas, tabela ordenada com Merge e CSV |
| `test_benchmark.py` | 10 | benchmark rápido: contagens coerentes com a teoria, limite da AVL, mediana, ambiente registrado, arquivos gerados |
| `test_cenario_e_instrucoes.py` | 23 | `--cenario`: tipo detectado pelo conteúdo, **arquivo inválido recusado antes do jogo**, Fases 1–3 e Resolver com dados trocados, Fases 4–5 inalteradas; Instruções mostram o registro de IAG |
| `test_esqueleto.py` | 5 | todos os módulos importam; cenários atendem aos requisitos mínimos (ids únicos, alvo presente na entrada, mapa com condições) |
| `test_web.py` | 8 | interface web: Fases 1 e 5 jogadas até o fim pela sessão do navegador, jogada inválida com motivo e sem alterar as estruturas, dados do mapa, AVL com altura e fb, Resolver e Resultados |

**Teste com quem não programou o jogo (Etapa 12).** *(preencher: quem jogou, quanto tempo levou em cada fase, onde travou e o que foi ajustado nas instruções por causa disso.)*

---

## 8. Análise de complexidade e desempenho

### 8.1 Complexidade teórica

| Operação | Melhor caso | Caso médio | Pior caso | Memória extra |
|---|---|---|---|---|
| Bubble Sort (com parada antecipada) | O(n) | O(n²) | O(n²) | O(1) |
| Merge Sort | O(n log n) | O(n log n) | O(n log n) | O(n) |
| Quick Sort (Hoare + mediana-de-três) | O(n log n) | O(n log n) | O(n²), mas não ocorre com entrada ordenada ou inversa | O(log n) de pilha |
| Pilha / Fila: inserir, remover, consultar | O(1) | O(1) | O(1) | — |
| Lista dupla: pontas / posição i / busca | O(1) / O(min(i, n−i)) / O(n) | | | — |
| AVL: buscar, inserir | O(1) | O(log n) | O(log n) | O(n) |
| BFS / DFS em S estados alcançáveis com A ações por estado | | O(S·A·log S) (cada estado gerado consulta a AVL) | | O(S) visitados; fronteira O(S) na BFS, O(profundidade·A) na DFS |

No mapa, o número de estados alcançáveis S é limitado por |V| · 2^|pistas| · 2^|portas| · (E + 1) = 9 · 4 · 2 · 21 = 1 512 para energia E = 20. Na prática a BFS expande muito menos (237 estados na exploração completa com energia 12), porque a maior parte das combinações é inalcançável.

### 8.2 Ambiente e metodologia

- **Comando:** `python3 -m veridia.relatorios.benchmark`, com seed 42 e 5 repetições; a execução completa leva cerca de 40 s.
- **Ambiente:** Linux 7.0 x86_64, 8 núcleos, CPython 3.12.3.
- **Contagens:** comparações e movimentações são determinísticas para a mesma entrada.
- **Tempo:** é a **mediana** das 5 execuções, menos sensível a picos do sistema operacional. Inclui o custo de contar as operações, então serve para comparar os algoritmos entre si na mesma máquina, não como tempo absoluto.
- **Entradas:**
  - aleatória;
  - já ordenada;
  - inversa;
  - "repetidos", com só 5 chaves distintas.
- **Tamanhos:** n vai de 100 a 50 000. O Bubble foi limitado a n = 2 000, porque com 50 000 levaria vários minutos.
- **Arquivos de saída:** as tabelas completas estão em `saida/benchmark_*.csv` e `saida/benchmark_resumo.md`.

### 8.3 Ordenação — resultados

**Entrada aleatória.** As colunas de razão mostram qual curva teórica cada algoritmo segue.

| Algoritmo | n | Comparações | Movimentações | Tempo (ms) | comp / n·log₂n | comp / n² |
|---|---|---|---|---|---|---|
| Bubble | 100 | 4 935 | 5 170 | 2,26 | 7,43 | **0,494** |
| Bubble | 1 000 | 499 310 | 485 724 | 237,3 | 50,10 | **0,499** |
| Bubble | 2 000 | 1 997 775 | 1 981 108 | 931,0 | 91,09 | **0,499** |
| Merge | 100 | 537 | 672 | 0,29 | **0,81** | 0,054 |
| Merge | 1 000 | 8 691 | 9 976 | 4,80 | **0,87** | 0,009 |
| Merge | 10 000 | 120 419 | 133 616 | 68,3 | **0,91** | 0,001 |
| Merge | 50 000 | 718 273 | 784 464 | 452,5 | **0,92** | 0,0003 |
| Quick | 100 | 1 122 | 390 | 0,38 | **1,69** | 0,112 |
| Quick | 1 000 | 15 347 | 5 408 | 5,38 | **1,54** | 0,015 |
| Quick | 10 000 | 193 249 | 69 194 | 70,1 | **1,45** | 0,002 |
| Quick | 50 000 | 1 117 017 | 398 280 | 433,5 | **1,43** | 0,0004 |

- **Bubble:** `comp / n²` fica em 0,50 em todos os tamanhos, que é a curva n(n−1)/2 prevista. Dobrar n de 1 000 para 2 000 quadruplica o tempo (237 → 931 ms).
- **Merge:** `comp / n·log₂n` fica estável entre 0,81 e 0,92, ou seja, cresce como n log n. A constante abaixo de 1 é esperada, porque cada intercalação termina antes quando uma das metades acaba.
- **Quick:** também segue n log n, com constante entre 1,4 e 1,7, maior que a do Merge: a partição de Hoare compara cada elemento com o pivô e ainda refaz comparações nos cruzamentos dos índices. Faz cerca de **55–60% mais comparações** que o Merge, mas **metade das movimentações**: a partição de Hoare só troca elementos que estão do lado errado. Com 50 000 elementos, os tempos praticamente empatam (433 ms contra 452 ms). Em Python, onde cada comparação passa pela função de chave, as duas economias se compensam.

**Efeito do tipo de entrada** (n = 2 000 para o Bubble, 50 000 para os outros):

| Algoritmo | Entrada | Comparações | Movimentações | Tempo (ms) | Leitura |
|---|---|---|---|---|---|
| Bubble | ordenada | 1 999 | 0 | 0,7 | melhor caso O(n): uma passada sem trocas e parada |
| Bubble | inversa | 1 999 000 | 3 998 000 | 1 116,9 | pior caso: n(n−1)/2 comparações, todas viram troca |
| Bubble | repetidos | 1 913 095 | 1 583 638 | 587,4 | menos trocas, porque elementos iguais não são trocados |
| Merge | ordenada | 382 512 | 784 464 | 290,9 | cerca de metade das comparações da aleatória (cada intercalação esgota uma metade cedo); movimentações iguais em todas as entradas |
| Merge | inversa | 401 952 | 784 464 | 299,4 | idem: o Merge é insensível à ordem de entrada |
| Quick | ordenada | 984 460 | **0** | 341,3 | a mediana-de-três escolhe o pivô ideal e nada sai do lugar; sem pior caso |
| Quick | inversa | 984 461 | 50 004 | 363,5 | ≈ n movimentações: a primeira partição desfaz o espelhamento; continua n log n |
| Quick | repetidos | 1 042 330 | 703 546 | 330,3 | Hoare troca iguais ao pivô, o que divide ao meio e evita O(n²) |

### 8.4 Busca — resultados

Os números de ações, custo e expandidos estão na tabela do §6.3. Os tempos medidos ficaram entre 0,25 e 2,5 ms. Mesmo a exploração de todos os 78 estados com energia 7 leva cerca de 2 ms, porque o espaço é pequeno; a diferença relevante entre os algoritmos está nos **contadores**, não no tempo.

Na custódia da Fase 2, a BFS expande 29 estados e a DFS 17. Os dois acham a solução mínima de 7 ações. Para a BFS isso é garantido. Para a DFS, depende da ordem em que as ações candidatas são testadas: existem soluções mais longas, por exemplo guardar e retirar uma evidência sem necessidade, e a DFS não tem garantia de evitá-las.

### 8.5 AVL — resultados

| n | Ordem de inserção | Altura | log₂n | Limite 1,44·log₂(n + 2) | Rotações | Comparações por inserção | Tempo (ms) |
|---|---|---|---|---|---|---|---|
| 1 000 | crescente | 10 | 9,97 | 14,03 | 990 | 8,98 | 8,7 |
| 1 000 | aleatória | 12 | 9,97 | 14,03 | 459 | 8,70 | 7,6 |
| 10 000 | crescente | 14 | 13,29 | 18,81 | 9 986 | 12,36 | 117,4 |
| 10 000 | aleatória | 16 | 13,29 | 18,81 | 4 681 | 12,09 | 115,3 |
| 100 000 | crescente | 17 | 16,61 | 23,60 | 99 983 | 15,69 | 1 428,1 |
| 100 000 | aleatória | 20 | 16,61 | 23,60 | 46 610 | 15,47 | 1 577,1 |

- **Altura:** fica sempre entre log₂n e o limite teórico.
- **Chaves crescentes:** são o pior caso para uma árvore binária de busca comum, que teria altura 100 000. Na AVL produzem a árvore **mais baixa** (17, quase perfeita), à custa de quase uma rotação por inserção.
- **Chaves aleatórias:** precisam de menos rotações (cerca de uma a cada duas inserções) e dão uma árvore um pouco mais alta.
- **Comparações:** acompanham log₂n (15,5 para n = 100 000), o que confirma O(log n) por operação.

---

## 9. Uso de IAG e curadoria humana

**Ferramenta:** Claude (Claude Code, modelo Claude Opus), de 05 a 08/12/2026. O registro completo, com uma linha por interação, está em `docs/uso_iag.md` (RF12, §14.4 do enunciado).

| # | Objetivo do pedido | O que foi aproveitado | Como foi validado |
|---|---|---|---|
| 1 | Propor a arquitetura a partir do enunciado | camadas; interface `Problema` única; mapa de 9 vértices; regras R1–R7 e da Fase 2 | mapa conferido por BFS/DFS (tabela do §6.3) |
| 2 | Esqueleto do projeto | pastas, assinaturas, cenários JSON, menu | menu abre; teste de fumaça |
| 3 | Pilha, fila, lista ligada | estruturas encadeadas, sentinelas, `devolver_frente` | 42 testes |
| 4 | Gerador, embaralhamento, grafo, carregador | empates forçados, Fisher–Yates com seed local, validação de JSON | testes de reprodutibilidade, uniformidade e JSON inválido |
| 5 | Ordenações e Fase 1 | Hoare + mediana-de-três, contagem uniforme, critério digitado | testes de pior/melhor caso, estabilidade, partida pela CLI |
| 6 | Fase 2 | regras puras, motor único, desfazer por inversas | passeio aleatório fase × problema |
| 7 | AVL e buscas | registro de rotações, marcação de visitados, DFS recursiva com casos-base | forma exata das rotações, ordem de visita conhecida |
| 8 | Fases 3 e 4, menus | ações com motivo, desvio inútil, gabarito numa cópia da AVL | integração manual × solver |
| 9 | Fase 5 e relatório | alvo derivado do lote, verificação de solubilidade, relatório que revalida tudo | relatório com dados adulterados; jogo inteiro até o Cofre |
| 10 | Benchmark | 4 tipos de entrada, mediana, razões teoria × medida | contagens teóricas conferidas em teste |
| 11 | Rascunho deste relatório | estrutura e texto a partir do código e das medições | números conferidos contra as saídas do programa; *(revisão do autor)* |
| 12 | Conferir tudo contra o enunciado | opção `--cenario`; registro de IAG no menu Instruções | 378 testes; jogo inteiro pela CLI |
| 13 | Interface web | servidor só com a biblioteca padrão; os botões enviam os comandos da CLI às mesmas fases | testes da camada web; as cinco fases jogadas no navegador |
| 14 | Narrativa menos abstrata | significado concreto para energia, pistas, porta PV e estado; glossário | *(revisão do autor: a história ajuda quem não programou o jogo?)* |
| 15 | Enxugar a interface web | só o que o enunciado pede: menu do RF01, estruturas, ações, feedback, desfazer e reiniciar | 390 testes; telas conferidas no navegador |
| 16 | Entregáveis de inspeção | `COMECE_AQUI.md`, guia de inspeção, matriz de código e o quadro do §1.1 | as 94 referências de código e os 149 testes citados na matriz foram conferidos automaticamente; roteiros do guia executados na CLI |

**Correções que surgiram na validação.** Algumas propostas iniciais estavam erradas e foram corrigidas antes de entrar no código. Isso mostra por que nada foi aceito sem teste:

- **Atalho no mapa.** A primeira versão do mapa permitia chegar a F sem passar pela pista SEQ, pela conexão G–H. A BFS de conferência achou o atalho, e a conexão passou a exigir SEQ.
- **Chave de aceitação da Fase 1.** A chave incluía o id como desempate. O teste com registros totalmente empatados mostrou que o Quick Sort, que não é estável, era recusado numa ordem que o enunciado considera correta. A aceitação voltou a usar só zona, seção e horário.
- **Prova da Fase 4.** A primeira versão comparava 53 contra 80 estados, uma diferença pequena demais para convencer. Ela foi trocada pela exploração completa do espaço de estados: 237 contra 30 296.
- **`assert` em código de produção.** Um `assert` foi usado para garantir que a solução do solver era aceita. Ele seria desligado com `python -O`, então foi substituído por uma verificação que sempre lança erro.

**Curadoria humana.** *(preencher — é a parte avaliada no critério "Relatório e curadoria de IAG")*

- *O que revisei linha a linha e o que mudei.*
- *Decisões que tomei de forma diferente da sugestão da IAG, e por quê.*
- *Como explico a AVL, a BFS/DFS e a chave de estado sem consultar o código.*
- *Coluna "Alterações feitas por você" de `docs/uso_iag.md` preenchida.*

---

## 10. Dificuldades, limitações, melhorias e conclusão

### 10.1 Dificuldades e decisões

- **Desenhar um mapa que ensine.** O mapa precisava ser pequeno o bastante para a professora jogar e, ao mesmo tempo, mostrar quatro fenômenos:
  1. um caminho curto inválido;
  2. a BFS não minimizando custo;
  3. a energia mudando qual solução existe;
  4. a DFS vagando.

  Cada versão foi conferida rodando o solver, até a tabela do §6.3 sair como planejado.
- **Energia na chave de estado.** Com a energia na chave, o espaço de estados aumenta e a DFS fica mais longa. Sem ela, um estado com pouca energia seria considerado "já visitado" e o solver poderia declarar inalcançável um destino que existe. Mantive a decisão correta e medi o custo dela.
- **Mesma ordem de visita nas duas DFS.** Para que a DFS iterativa e a recursiva visitassem os estados na mesma ordem, a versão iterativa precisou marcar visitado ao desempilhar (não ao empilhar) e empilhar os vizinhos em ordem inversa.
- **Desfazer sem copiar tudo.** Na Fase 2, cada ação guarda só o necessário para a operação inversa. Isso exigiu a operação `devolver_frente` na fila (§5).
- **Fase 5 sempre solúvel.** A ordem de chegada das evidências é aleatória. Algumas ordens não têm solução com a pilha de capacidade 3. A solução foi conferir com a BFS antes de entregar e re-embaralhar quando necessário.
- *(acrescentar dificuldades encontradas: organização do desenvolvimento individual, entendimento do enunciado, testes com usuários…)*

### 10.2 Limitações

- **Custo mínimo:** a BFS minimiza o número de ações, não o custo de energia. O jogo deixa isso explícito em vez de esconder.
- **Estados equivalentes não são podados:** o mesmo local, pistas e portas com mais energia "domina" o estado com menos, mas não é feita poda por dominância. Por isso a DFS explora estados redundantes.
- **Limite da DFS recursiva:** a profundidade padrão é 200. O mapa atual não chega perto disso, mas mapas grandes exigiriam aumentar o limite ou usar a versão iterativa.
- **Tempos medidos:** incluem o custo da instrumentação e dependem do interpretador Python. Valem para comparação relativa, não como desempenho absoluto.
- **Interface:** no terminal, os desenhos das estruturas são ASCII e exigem UTF-8; `--sem-cor` desliga as cores ANSI. A versão no navegador (`--web`) roda só na máquina local (127.0.0.1) e mantém uma partida por vez: abas abertas compartilham o mesmo jogo.
- **Vetor da Fase 1:** usa a `list` do Python, como o enunciado permite. As demais estruturas são próprias.
- **Fila com exceção ao FIFO:** `devolver_frente` viola o FIFO estrito, mas é usada apenas pelo desfazer.

### 10.3 Melhorias possíveis (bônus §18 do enunciado)

- **Custo mínimo:** busca de custo uniforme ou A* com uma fila de prioridade própria (heap). A interface `Problema` já tem `custo()`.
- **Poda por dominância de energia:** reduziria o espaço de estados da DFS.
- **Editor de fases:** mapas e custódias já são JSON validados, então bastaria uma tela de edição.
- **Mapas gerados com seed:** com verificação de solubilidade pelo solver, como já é feito com a custódia da Fase 5.

### 10.4 Conclusão

O jogo implementa todas as estruturas e algoritmos pedidos e os coloca em situações em que a escolha faz diferença:

- a estabilidade decide se a estratégia por passadas funciona;
- a fila e a pilha definem a diferença entre BFS e DFS;
- a chave de estado e a AVL reduzem a exploração de 30 296 para 237 estados.

A decisão de arquitetura mais importante foi ter **um único motor de regras** para o jogador, o solver e o relatório. É ela que permite afirmar, e testar, que as soluções decorrem das regras e não de respostas gravadas no código. As medições confirmaram as complexidades teóricas: n²/2 para o Bubble, n·log n com constantes de 0,8–0,9 para o Merge e 1,4–1,7 para o Quick, e altura logarítmica para a AVL mesmo no pior caso de inserção ordenada.

*(preencher: conclusão sobre o aprendizado individual e sobre o uso de IAG no projeto.)*
