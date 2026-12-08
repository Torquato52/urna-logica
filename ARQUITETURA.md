# Arquitetura — Urna Lógica: O Enigma da Eleição de Verídia

> Documento de arquitetura derivado do enunciado [`EP Urna Lógica.pdf`](EP%20Urna%20Lógica.pdf)
> (IPT · Mestrado Profissional em Computação Aplicada · Estruturas de Dados e Análise de Algoritmos).
> Todos os nomes, locais, registros e códigos são fictícios.

---

## 1. Decisões de base

| Decisão | Escolha | Por quê |
|---|---|---|
| Linguagem | **Python 3.11+** | Permitida pelo enunciado (§12); `dataclass(frozen=True)` dá estados imutáveis e comparáveis; roda em qualquer máquina da professora sem compilação. |
| Dependências do jogo | **Nenhuma** (só biblioteca padrão) | §3: não depender de serviços pagos; a professora precisa executar com `python main.py`. |
| Dependências de desenvolvimento | `pytest` | Testes curtos e legíveis. Não é necessário para jogar. |
| Interface | **CLI textual** (menus + desenho ASCII das estruturas) e, opcionalmente, **web local** (`python main.py --web`, pacote `veridia/web/`) | §3: interface gráfica é opcional, clareza é obrigatória. A web só desenha o estado e envia às fases os mesmos comandos da CLI; não tem regras próprias. |
| Dados de entrada | **Arquivos JSON** + gerador com `seed` | Reprodutibilidade (§3, RF03) e base para o bônus "editor de fases" (§18). |

### Princípio central: um único motor de regras

O enunciado insiste em três pontos (Etapa 11, §9.1, §14.3): o solver deve usar **as mesmas regras e estados** do modo manual,
não pode haver **sequência fixa escondida** e a solução deve ser **encontrada ou validada** pelo solver.

Por isso toda fase "jogável por busca" implementa a mesma interface `Problema`:

```text
            ┌────────────── Problema (regras da fase) ──────────────┐
            │ estado_inicial() · validar(s, a) · acoes(s)            │
            │ resultado(s, a) · custo(s, a) · objetivo(s) · chave(s) │
            └──────────────▲──────────────────────────▲─────────────┘
                           │                          │
          Modo manual (jogador escolhe a)     Solver (BFS/DFS escolhe a)
          validar() → feedback do motivo      acoes() = só as válidas
```

- `validar(s, a)` devolve `Validacao(ok: bool, motivo: str)` — é a **única** fonte de verdade sobre o que é permitido.
- `acoes(s)` = todas as ações candidatas filtradas por `validar`. O solver só usa `acoes`; o jogador pode tentar qualquer coisa e recebe o `motivo` quando é recusado.
- `ValidadorDeTrilha` **re-executa** uma sequência de ações pelo mesmo `Problema` — é assim que a Fase 5 prova que o resultado "decorre das regras".

---

## 2. Camadas e dependências

```mermaid
flowchart TB
    UI["interface/<br/>CLI, menus, renderização ASCII, narrativa"]
    FASES["fases/<br/>Fase 1..5: orquestram regras + estruturas"]
    SOLVER["solver/<br/>BFS, DFS iterativa, DFS recursiva, árvore de busca, métricas"]
    DOM["dominio/<br/>Registro, Evidência, Estado, Ação, Validação, Selos"]
    ALG["algoritmos/<br/>Bubble, Merge, Quick, verificadores de ordem"]
    ED["estruturas/<br/>Pilha, Fila, ListaLigada, AVL, Grafo"]
    DADOS["dados/<br/>gerador com seed, carregador JSON, cenários"]
    REL["relatorios/<br/>relatório de auditoria, benchmark"]

    UI --> FASES
    UI --> REL
    FASES --> SOLVER
    FASES --> DOM
    FASES --> ALG
    FASES --> DADOS
    SOLVER --> ED
    SOLVER --> DOM
    ALG --> DOM
    DOM --> ED
    REL --> ALG
    REL --> SOLVER
```

**Regras de dependência** (atendem ao RNF de separação, §12):

1. Setas só apontam para baixo. `estruturas/` não importa nada do projeto.
2. **Nenhum `print`/`input` fora de `interface/`** (exceto o script de benchmark). Fases e solver devolvem objetos de resultado → tudo é testável sem tela.
3. Fases não conhecem a CLI; a CLI não conhece detalhes de regras — só chama `fase.tentar(acao)` e desenha o retorno.
4. As estruturas exigidas (pilha, fila, lista ligada, AVL, grafo) são **implementação própria**. `list` do Python é aceita como o "vetor" da Fase 1 (§5.2 permite "estrutura equivalente de acesso indexado"); `dict`/`set` só como apoio onde o enunciado não exige estrutura própria (ex.: índice de vértices do grafo). **Proibido**: `collections.deque`, `heapq`, `queue`, `sorted()`/`list.sort()` no lugar dos algoritmos pedidos.

---

## 3. Estrutura de diretórios

```text
EP/
├── EP Urna Lógica.pdf          # enunciado
├── ARQUITETURA.md              # este documento
├── README.md                   # como instalar, jogar, rodar solver/testes/benchmark
├── main.py                     # python main.py  → menu principal (RF01)
├── pyproject.toml              # metadados + config do pytest
│
├── veridia/
│   ├── estruturas/
│   │   ├── no.py               # nós simples/duplos reutilizados
│   │   ├── pilha.py            # Pilha (LIFO) encadeada
│   │   ├── fila.py             # Fila (FIFO) encadeada com ponteiros início/fim
│   │   ├── lista_ligada.py     # Lista duplamente ligada
│   │   ├── avl.py              # Árvore AVL (mapa chave→valor) + métricas
│   │   └── grafo.py            # Grafo por lista de adjacência
│   │
│   ├── algoritmos/
│   │   ├── metricas.py         # ContadorOrdenacao (comparações, movimentações, tempo)
│   │   ├── ordenacao.py        # bubble_sort, merge_sort, quick_sort
│   │   ├── chaves.py           # chaves de comparação (simples e compostas)
│   │   └── verificacao.py      # primeira_violacao(), mesma_multiconjunto()
│   │
│   ├── dominio/
│   │   ├── registro.py         # Registro, StatusRegistro
│   │   ├── evidencia.py        # Evidencia
│   │   ├── acao.py             # Acao (tipo + argumentos), Validacao
│   │   ├── estado_mapa.py      # EstadoMapa imutável + chave canônica
│   │   └── progresso.py        # Selo, Progresso, CofreDeVerificacao
│   │
│   ├── fases/
│   │   ├── base.py             # Fase (ABC): iniciar, reiniciar, tentar, desfazer, concluida
│   │   ├── fase1_arquivo.py    # O Arquivo Embaralhado
│   │   ├── fase2_triagem.py    # A Central de Triagem
│   │   ├── fase3_mapa.py       # O Mapa das Seções
│   │   ├── fase4_cofre.py      # O Cofre dos Estados
│   │   └── fase5_auditoria.py  # A Auditoria Final
│   │
│   ├── solver/
│   │   ├── problema.py         # Protocol Problema
│   │   ├── arvore_busca.py     # NoBusca(estado, acao, pai, profundidade, custo) + exportação
│   │   ├── busca.py            # bfs(), dfs_iterativa(), dfs_recursiva()
│   │   ├── resultado.py        # ResultadoBusca (caminho, custo, métricas, árvore)
│   │   └── validador.py        # ValidadorDeTrilha: re-executa ações pelo Problema
│   │
│   ├── dados/
│   │   ├── gerador.py          # gerar_registros(n, seed), embaralhar(v, seed) (Fisher–Yates próprio)
│   │   ├── carregador.py       # JSON → objetos de domínio, com validação de esquema
│   │   └── cenarios/
│   │       ├── registros_base.json
│   │       ├── custodia_padrao.json
│   │       ├── mapa_prototipo.json   # 6 vértices do enunciado (§7.1)
│   │       └── mapa_veridia.json     # mapa final: 9 vértices, 12 arestas
│   │
│   ├── relatorios/
│   │   ├── auditoria.py        # relatório de encerramento (usa ordenação — §9.3)
│   │   ├── resultados.py       # histórico de execuções da sessão → saida/resultados.csv
│   │   └── benchmark.py        # python -m veridia.relatorios.benchmark
│   │
│   └── interface/
│       ├── cli.py              # laço de menus (RF01, RF02, RF11)
│       ├── telas/              # fase.py (todas as fases), resolver.py (Resolver e Resultados), instrucoes.py
│       ├── render.py           # desenho ASCII: vetor, fila, pilha, lista, grafo, AVL, árvore de busca
│       ├── textos.py           # narrativa, instruções, mensagens de feedback
│       └── cores.py            # ANSI opcional, desliga com --sem-cor
│
├── tests/                      # um arquivo por módulo (ver §9)
├── saida/                      # gerado: resultados.csv, arvore_busca.txt, benchmark.csv
└── docs/
    ├── relatorio_tecnico.md    # → exportado para PDF na entrega (§16.1)
    └── uso_iag.md              # tabela obrigatória de uso de IAG (§14.4, RF12)
```

---

## 4. Modelo de dados

```mermaid
classDiagram
    class Registro {
        +str id_registro
        +int zona
        +int secao
        +int opcao
        +int timestamp_s
        +StatusRegistro status
        +int ordem_original
        +str lote
    }
    class Evidencia {
        +str id
        +str descricao
        +str id_registro
    }
    class Acao {
        +TipoAcao tipo
        +tuple args
    }
    class Validacao {
        +bool ok
        +str motivo
    }
    class EstadoMapa {
        +str posicao
        +frozenset pistas
        +frozenset portas
        +int energia
        +chave() tuple
    }
    class Vertice {
        +str id
        +str nome
        +str pista
        +str terminal_porta
    }
    class Aresta {
        +str origem
        +str destino
        +int custo
        +str requer_pista
        +str requer_porta
        +bool ativa
    }
    class Progresso {
        +set selos
        +cofre_aberto() bool
    }
    Evidencia --> Registro
    Aresta --> Vertice
    EstadoMapa --> Vertice : posicao
```

### 4.1 Registro (Fase 1)

| Campo | Tipo | Observação |
|---|---|---|
| `id_registro` | `str` (`VR-0081`) | Único; o carregador rejeita duplicados. |
| `zona` | `int` | Exibido com 2 dígitos. |
| `secao` | `int` | Exibido com 3 dígitos. |
| `opcao` | `int` | Código de opção fictício. |
| `timestamp_s` | `int` | `HH:MM:SS` convertido para segundos → comparação numérica barata. |
| `status` | `Enum` | `PENDENTE`, `CONFERIDO`, `DIVERGENTE`. |
| `ordem_original` | `int` | **Campo extra**: posição antes do embaralhamento. Permite provar que nenhum registro foi perdido e demonstrar **estabilidade** dos algoritmos. |
| `lote` | `str` | **Campo extra**: agrupa registros para a Fase 5 ("selecionar um lote"). |

`Registro` é `@dataclass(frozen=True, slots=True)`: imutável, ordenações movem referências, nunca alteram o registro.

### 4.2 Estado do mapa (Fases 3–5)

`EstadoMapa = (posicao, pistas, portas, energia)` — exatamente o modelo mínimo do §7.3.

- **Chave canônica** (Fase 4): `(posicao, tuple(sorted(pistas)), tuple(sorted(portas)), energia)`.
  Tuplas de `str`/`int` são totalmente comparáveis → servem direto como chave da AVL.
- Dois estados na mesma posição com pistas diferentes geram chaves diferentes (enigma §8.2).
- A energia **entra na chave** porque muda as ações possíveis (um estado com menos energia pode ficar sem saída). Isso aumenta o espaço de estados — efeito que deve ser medido e discutido no relatório (§9.1). Otimização opcional: poda por dominância (mesma posição/pistas/portas com energia ≥ já visitada).

---

## 5. Estruturas de dados (módulo `estruturas/`)

| Estrutura | Implementação | Operações | Complexidade | Usada em |
|---|---|---|---|---|
| Vetor | `list` do Python | acesso por índice, troca | O(1) | Fase 1 (registros) |
| **Pilha** | encadeada (nó com `prox`) | `push`, `pop`, `peek`, `is_empty`, `__len__` | O(1) | desfazer (Fases 2 e 3), pilha temporária da Fase 2, DFS iterativa |
| **Fila** | encadeada com ponteiros `inicio`/`fim` | `enqueue`, `dequeue`, `peek`, `is_empty`, `__len__` | O(1) | fila de entrada da Fase 2, BFS |
| **Lista ligada** | **duplamente ligada** com sentinela-cabeça e cauda | `inserir_inicio/fim/posicao`, `remover_inicio/fim/posicao`, `buscar`, `percorrer`, `primeiro`, `ultimo` | O(1) nas pontas; O(n) no meio/busca | lista de custódia e arquivo de descarte (Fase 2) |
| **AVL** | nós com `altura`; mapa chave→valor | `inserir`, `buscar`, `altura`, `em_ordem`, `fb(no)`; rotações LL, RR, LR, RL | O(log n) | conjunto de visitados do solver (Fases 4–5) |
| **Grafo** | lista de adjacência (`dict[str, list[Aresta]]`) | `adicionar_vertice/aresta`, `vizinhos`, `aresta(u,v)` | vizinhos O(grau) | mapa (Fase 3) |

**Justificativas a registrar no relatório:**

- *Lista duplamente ligada*: o "desfazer" remove o último item da custódia e o jogo também remove do meio (devolução de evidência). Com ponteiro `ant`, remover no fim é O(1) — numa lista simples seria O(n).
- *Lista de adjacência*: o mapa é **esparso** (12 arestas em 36 pares possíveis de 9 vértices). Lista ocupa O(V+E) e itera vizinhos em O(grau); matriz ocuparia O(V²).
- *AVL como visitados*: precisamos de busca por chave antes de cada expansão. A AVL garante altura ≤ ~1,44·log₂(n+2), então busca/inserção O(log n) **no pior caso**, ao contrário de uma ABB comum, que degenera para O(n) quando as chaves chegam em ordem (e as chaves do BFS chegam quase ordenadas por posição).
- Pilha e fila **encadeadas** evitam o `list.pop(0)` O(n) e deixam explícito o papel de cada estrutura.

### 5.1 Contrato de erros

Operações em estrutura vazia **não lançam exceção genérica**: `pop`/`dequeue`/`remover_*` em vazio lançam `EstruturaVaziaError` (exceção do projeto) que a fase converte em `Validacao(False, "A fila de entrada está vazia.")`. Uma tentativa inválida **nunca altera** a estrutura (§6.4) — testado explicitamente.

### 5.2 Métricas da AVL

`AVL` mantém contadores: `rotacoes = {LL, RR, LR, RL}`, `comparacoes`, e permite `snapshot_texto()` para desenhar a árvore com `altura` e `fb` de cada nó (evidência §8.3: antes/depois da rotação).

---

## 6. Algoritmos

### 6.1 Ordenação (`algoritmos/ordenacao.py`)

Assinatura única para os três:

```python
def merge_sort(v: list[T], chave: Callable[[T], K], m: ContadorOrdenacao | None = None) -> list[T]
```

- Ordenam **uma cópia** e devolvem a lista ordenada (o vetor original fica para comparação e para o teste "nenhum registro perdido").
- `chave` permite escolher o critério em tempo de execução (RF04, §5.4). Comparações passam por uma função `_menor(a, b)` que incrementa `m.comparacoes`.
- **Movimentação** = toda escrita de elemento numa posição do vetor (troca conta 2; no merge, cada cópia do auxiliar de volta conta 1). Definir isso no relatório — sem definição, os números não são comparáveis.
- *Bubble Sort*: com flag de parada antecipada (melhor caso O(n) em dados ordenados). Estável.
- *Merge Sort*: recursivo, top-down, vetor auxiliar. Estável. O(n log n) sempre; O(n) de memória extra.
- *Quick Sort*: recursivo, partição de **Hoare** (lida bem com muitas chaves repetidas, ex.: ordenar só por zona) com **pivô mediana-de-três** para não cair em O(n²) no caso "já ordenado" (testado). Não estável. Recursão no menor lado para limitar a profundidade da pilha.

### 6.2 Enigma da Fase 1 — chave composta

> "Ordenar por zona, depois seção e, em caso de empate, por horário."

```python
chave_auditoria       = lambda r: (r.zona, r.secao, r.timestamp_s)                 # regra de aceitação
chave_auditoria_total = lambda r: (r.zona, r.secao, r.timestamp_s, r.id_registro)  # ordem total
```

- O jogador **monta** o critério digitando campos: `criterio zona` (campo simples) ou `criterio zona,secao,horario` (chave composta → tupla). Não há opção pronta "composta": transformar a pista em chave composta é o próprio enigma.
- A tupla compara lexicograficamente → com a chave certa, **qualquer um dos três algoritmos** produz a ordem pedida.
- A aceitação usa só os três campos do enunciado: registros que empatam em zona, seção **e** horário podem ficar em qualquer ordem entre si (a regra não diz nada sobre eles). `chave_auditoria_total` (com o id) é para quando o resultado precisa ser idêntico em todos os algoritmos (testes, relatórios).
- O jogador pode ordenar várias vezes seguidas. A estratégia **por passadas** (horário → seção → zona) **só funciona com algoritmo estável**: Merge e Bubble passam, Quick falha (há teste para os dois casos). É o ponto didático sobre estabilidade.
- `comparar` roda os três algoritmos no vetor atual e mostra comparações, movimentações, tempo e estabilidade, sem alterar o vetor.

### 6.3 Verificadores (`algoritmos/verificacao.py`)

- `primeira_violacao(v, chave) -> int | None`: índice `i` tal que `chave(v[i]) > chave(v[i+1])` — vira a mensagem "a ordem quebra na posição i" (§5.4).
- `mesmo_multiconjunto(original, ordenado) -> bool`: ordena ambos por `id_registro` com Merge Sort próprio e compara item a item (nada perdido, nada duplicado).

### 6.4 Busca (`solver/busca.py`)

Os três algoritmos recebem um `Problema` (não um grafo) — funcionam igual para o mapa (Fase 3) e para a custódia (Fase 2).

```text
bfs(problema, visitados=AVL()):
    raiz = NoBusca(estado_inicial, pai=None)
    fila.enqueue(raiz); visitados.inserir(chave(raiz.estado), raiz)
    enquanto fila não vazia:
        no = fila.dequeue(); registra ordem de visita
        se objetivo(no.estado): devolve caminho(no)
        para a em acoes(no.estado):
            filho = resultado(no.estado, a); k = chave(filho)
            se visitados.buscar(k): repetidos += 1; continue   ← RF08
            visitados.inserir(k, novo NoBusca(filho, a, pai=no))
            fila.enqueue(...)
```

- **DFS iterativa**: idem com `Pilha`, marcando visitado ao **desempilhar**.
- **DFS recursiva** (§9.2, exigência de recursão):
  - *caso-base 1*: `objetivo(estado)` → devolve `[no]`;
  - *caso-base 2*: estado já visitado ou profundidade > limite → devolve `None`;
  - *chamada recursiva*: para cada ação válida, `r = dfs(filho)`; se `r` não é `None`, devolve `r` (condição de retorno — para na primeira solução).
  - `sys.setrecursionlimit` não é alterado; um `limite_profundidade` configurável protege contra estouro e é documentado como limitação.
- **Árvore de busca**: cada `NoBusca` guarda `pai`, `acao`, `profundidade`, `custo_acumulado`. A coleção de nós gerados **é** a árvore de busca; `arvore_busca.exportar_texto()` desenha a árvore indentada e `exportar_mermaid()` gera diagrama para o relatório.
- **Caminho**: reconstruído subindo pelos ponteiros `pai` e empilhando (Pilha) para inverter.

**Métricas coletadas (RF10, §15.1)** em `ResultadoBusca`: caminho, nº de ações, custo/energia consumida, nós expandidos, nós gerados, repetidos descartados, tamanho máximo da fronteira (fila/pilha), altura final da AVL, rotações AVL, tempo (`time.perf_counter_ns`, reportado em ms).

**O que afirmar sobre BFS:** encontra o caminho com **menor número de ações** porque todas as ações têm o mesmo "peso" na fila. Não garante menor custo de energia — o mapa abaixo foi desenhado para mostrar isso.

---

## 7. As cinco fases

Toda fase herda de `Fase` (base.py):

```python
class Fase(ABC):
    numero: int; titulo: str; abertura: str
    def iniciar(self, seed: int | None = None) -> None
    def reiniciar(self) -> None                   # RF02: reinicia só esta fase
    def comandos_disponiveis(self) -> list[Comando]
    def tentar(self, acao: Acao) -> Feedback      # aplica se válida; senão explica
    def desfazer(self) -> Feedback                # usa Pilha de histórico
    def estado_visivel(self) -> VisaoFase         # o que a CLI desenha
    def concluida(self) -> bool                   # condição de sucesso verificável
    def selo(self) -> Selo
```

`Feedback` = `(aceita: bool, mensagem: str, mudou_estado: bool)`. O `Progresso` guarda selos; reiniciar uma fase não toca nos selos das outras.

### Fase 1 — O Arquivo Embaralhado

| Item | Definição |
|---|---|
| Estruturas | vetor (`list[Registro]`) |
| Entrada | `registros_base.json` **ou** `gerar_registros(n, seed)`; depois `embaralhar(v, seed)` (Fisher–Yates próprio, `random.Random(seed)` local — nunca o `random` global). A seed é exibida e salva. |
| Ações | `criterio <campo>[,<campo>...]`, `ordenar <bubble \| merge \| quick>`, `comparar`, `enviar`, `desfazer` (Pilha: volta a última ordenação) |
| Regra de sucesso | `enviar` aceito ⇔ `primeira_violacao(v, chave_auditoria) is None` **e** `mesmo_multiconjunto(original, v)`; `chave_auditoria` = (zona, seção, horário) |
| Feedback inválido | "A ordem quebra na posição 17: VR-0042 (zona 03, seção 014, 18:42:10) vem antes de VR-0007 (zona 03, seção 014, 18:40:02)." |
| Tela | lista embaralhada → critério → algoritmo → lista ordenada + comparações/movimentações/tempo |
| Selo | **Selo da Ordem** |

O gerador cria propositalmente empates (mesmo horário em zonas diferentes; mesma zona/seção com horários diferentes) para que ordenar só pelo primeiro campo falhe.

### Fase 2 — A Central de Triagem (sequência de custódia)

| Item | Definição |
|---|---|
| Estruturas | `Fila` de entrada, `Pilha` temporária (capacidade 3), `ListaLigada` de custódia (cresce no fim), `ListaLigada` de arquivo (**mantida em ordem de id → inserção e remoção no meio**), `Pilha` de histórico |
| Entrada | `custodia_padrao.json`: `{"entrada": ["E1".."E6"], "alvo": ["E2","E4","E1","E6"], "capacidade_pilha": 3}` — o alvo vem do **dado**, não do código (§6.3). |
| Ações | `aceitar` (frente da fila → fim da custódia) · `guardar` (frente da fila → pilha) · `retirar` (topo da pilha → fim da custódia) · `arquivar` (frente da fila → arquivo, na posição que mantém a ordem de id) · `desfazer`. O jogador pode nomear a evidência (`aceitar E2`) e o jogo confere se é a que está na frente/topo. |
| Regras (funções puras sobre valores simples) | `pode_aceitar(frente, n_custodia, alvo)`: `frente == alvo[n_custodia]` · `pode_guardar(frente, tam_pilha, cap)`: `tam_pilha < cap` · `pode_retirar(topo, n_custodia, alvo)`: topo é o próximo do alvo · `pode_arquivar(frente, alvo)`: `frente ∉ alvo`. Todas tratam fila/pilha vazia e custódia completa com mensagem própria. |
| Motor único | `ProblemaTriagem` (estado imutável `EstadoTriagem(fila, pilha, custodia, arquivo)`) chama as `pode_*` e é o juiz: a fase tira um `snapshot()` das estruturas, pergunta ao problema e só então aplica. Um teste de passeio aleatório (300 passos com desfazer) garante que fase e problema concordam sempre. |
| Sucesso | custódia == alvo, na ordem |
| Desfazer | cada ação válida empilha `(tipo, evidência, posição no arquivo)`; a inversa é aplicada em ordem LIFO: `aceitar` → remover do fim da custódia e `devolver_frente` na fila; `guardar` → `pop` e `devolver_frente`; `retirar` → remover do fim da custódia e `push`; `arquivar` → `remover_posicao` no arquivo e `devolver_frente`. |
| Sem saída | quando nenhuma das 4 ações é válida (ex.: E1, E2, E3 na pilha cheia e E4 na frente), o jogo avisa e sugere `desfazer`/`reiniciar`. |
| Solução mínima (encontrada por busca em teste, não está no código) | 7 ações: guardar E1 → aceitar E2 → arquivar E3 → aceitar E4 → retirar E1 → arquivar E5 → aceitar E6 |
| Selo | **Selo da Custódia** |

A fase também implementa `Problema` (estado = tupla imutável `(fila, pilha, custodia, arquivo)`), então o solver resolve a custódia com as mesmas funções `pode_*` — segunda demonstração de que não há resposta fixa.

> Decisão: o desfazer usa `Fila.devolver_frente()`, que viola o FIFO estrito de propósito e só é chamado pelo desfazer (documentado na própria fila). A alternativa — restaurar um *snapshot* da fila — custaria O(n) por ação e esconderia o papel da pilha de histórico.

### Fase 3 — O Mapa das Seções

**Mapa final proposto (`mapa_veridia.json`)** — 9 vértices, 12 arestas, não dirigido:

```mermaid
flowchart LR
    A(("A · Central de Auditoria<br/>início"))
    B(("B · Arquivo Norte"))
    C(("C · Arquivo Sul"))
    D(("D · Unidade Leste<br/>pista AUT"))
    E(("E · Unidade Oeste<br/>pista SEQ"))
    G(("G · Arquivo Oeste"))
    H(("H · Posto de Autenticação<br/>terminal da porta PV"))
    I(("I · Depósito Central<br/>beco sem saída"))
    F(("F · Centro de Validação<br/>destino"))

    A ---|1| B
    A ---|1| C
    B ---|2| D
    B ---|1| I
    C ---|1| E
    C ---|"1 · requer SEQ"| G
    E ---|"1 · requer SEQ"| G
    H ---|"1 · requer SEQ"| G
    D ---|1| H
    D ---|2| E
    G ---|"1 · porta PV"| F
    H ---|"4 · porta PV"| F
```

**Regras formais** (cada uma é uma função testada isoladamente):

| ID | Regra |
|---|---|
| R1 | `MOVER(v)` exige aresta `{pos, v}` existente e `ativa`. |
| R2 | Se a aresta tem `requer_pista = p`, exige `p ∈ pistas`. ("Arquivo Oeste só depois da pista de sequência" — §7.5) |
| R3 | Se a aresta tem `requer_porta = q`, exige `q ∈ portas`. |
| R4 | Exige `energia ≥ custo(aresta)`; após mover, `energia -= custo`. |
| R5 | Ao entrar em `v` com `v.pista = p`, `pistas ∪= {p}` (automático). |
| R6 | `ATIVAR(q)` exige `pos.terminal_porta == q`, `AUT ∈ pistas`, `q ∉ portas`, `energia ≥ 1`; resultado `portas ∪= {q}`, `energia -= 1`. ("Passar por um ponto de autenticação antes do Centro de Validação" — §7.5) |
| R7 | Objetivo: `pos == F`. Por R3+R6, só é alcançável depois de autenticar em H. |

**Comportamento verificado** pelo solver do projeto (`solver/busca.py` + `ProblemaMapa`, testado em `tests/test_busca.py`). "Expandidos" = estados retirados da fronteira; "AVL" = estados distintos indexados.

| Energia inicial | BFS | DFS iterativa = DFS recursiva (vizinhos em ordem alfabética) |
|---|---|---|
| 20 | A→B→D→H→ATIVAR→F · **5 ações, custo 9** · 53 expandidos, 92 na AVL | 19 ações, custo 20 (fica alternando A↔B, que são estados *diferentes* porque a energia muda) · 105 expandidos |
| 9 | mesmo caminho · 53 expandidos, 84 na AVL | mesmo caminho · 101 expandidos (~2× a BFS) |
| 8 | A→C→E→D→H→ATIVAR→G→F · **7 ações, custo 8** (o caminho curto agora é inviável) · 92 expandidos | mesmo caminho · 93 expandidos |
| 7 | sem solução · todos os 78 estados alcançáveis expandidos | sem solução · 78 expandidos |

O que isso demonstra para o relatório:

- O caminho mais curto em arestas (A→C→G→F) é **inválido** (R2 e R3) — §7.5.
- BFS minimiza **número de ações**, não custo: com energia 20 ela devolve custo 9 enquanto existe um de custo 8.
- A restrição de energia muda qual solução existe (cenários de dificuldade diferentes para §9.1).
- Energia na chave infla o espaço de estados e faz a DFS vagar — discussão de complexidade.
- Testes "solver rejeita caminho que viola condição" (§7.5): (1) `ValidadorDeTrilha` recusa `[MOVER C, MOVER G, MOVER F]` em `MOVER G` por R2; (2) recusa `[MOVER B, MOVER D, MOVER H, MOVER F]` em `MOVER F` por R3; (3) energia 7 → solver devolve "inalcançável".

O `mapa_prototipo.json` (A–F do §7.1, 7 arestas) é usado para desenvolver BFS/DFS com ordem de visita conhecida antes de integrar o mapa final.

| Item | Definição |
|---|---|
| Modo manual | `FaseMapa` (energia 12 por padrão: folga para um ou dois desvios). Comandos `mover D`, `ativar`, `mapa`, `desfazer`. A tela lista as ações possíveis a partir do local atual com ✓/✗ e o motivo de cada bloqueio (calculado pelo próprio `ProblemaMapa`). Desfazer = desempilhar o estado anterior (estados são imutáveis; a energia volta). Uma AVL de estados explorados **sem a energia** avisa quando o jogador volta a uma configuração que já teve com energia igual ou maior ("este desvio só gastou energia" — §7.4). Na vitória, compara a rota do jogador com a da BFS. |
| Modo solver | menu **Resolver**: mapa de Verídia (energia escolhida), mapa protótipo ou custódia da Fase 2; BFS, DFS iterativa, DFS recursiva ou os três. Mostra resumo, ordem de visita e caminho; salva a árvore de busca em `saida/arvore_<alg>.txt` e `.mmd`; registra tudo no menu **Resultados** (tabela ordenada com Merge Sort → `saida/resultados.csv`). |
| Selo | **Selo da Rota** |

### Fase 4 — O Cofre dos Estados

Objetivo: mostrar que o sistema **reconhece estados já visitados** usando a AVL. Todo o material vem de uma execução real da BFS no mapa (energia 12), com seed; o gabarito é **calculado** (chave e AVL), nunca escrito no código.

| Etapa | O que o jogador faz | Regra verificável |
|---|---|---|
| 1. "O estado que parece igual" (§8.2) | Quatro pares de configurações; o primeiro é sempre o do enunciado (mesmo vértice, pistas diferentes). Os conjuntos da 2ª configuração aparecem em ordem inversa, para mostrar que a ordem não importa. Jogador responde `igual` ou `diferente`. | Correto ⇔ `chave(s1) == chave(s2)`. A explicação diz qual campo da chave difere. |
| 2. Indexar no cofre | As chaves que a BFS tentou guardar, na ordem em que tentou (menor trecho com ≥ 7 chaves, ≥ 1 repetida e ≥ 1 rotação). Para cada uma: `prever nova <nenhuma\|LL\|RR\|LR\|RL>` ou `prever repetida`. | Gabarito = inserir a chave numa **cópia** da AVL e observar. Acerto → insere de verdade. 1º erro → dica (o caminho de inserção, sem a resposta). 2º erro → mostra a resposta e insere. |
| 3. Prova do cofre | Só observa e digita `abrir`. | O jogo explora **todo** o espaço de estados do mapa com a BFS, com e sem controle de repetidos: 237 contra ~30 000 expansões (energia 12). |

- A tela mostra a AVL desenhada com `altura` e `fb` de cada nó e as rotações por tipo (RF09, §8.1, §8.3).
- Selo: **Selo da Memória**, ao `abrir`. Acertos e erros são exibidos, mas não bloqueiam (a professora precisa conseguir terminar — §17).

### Fase 5 — A Auditoria Final

Integra as quatro fases numa trilha única e verificável:

```mermaid
sequenceDiagram
    actor J as Jogador
    participant F1 as Fase 1 (ordenação)
    participant F2 as Fase 2 (custódia)
    participant F3 as Fase 3 (mapa + solver)
    participant V as ValidadorDeTrilha
    participant R as Relatório
    J->>F1: escolhe lote (ex.: lote Z03)
    F1-->>J: lote ordenado pela chave composta
    Note over F1,F2: os 4 primeiros registros CONFERIDOS viram o alvo da custódia
    J->>F2: monta a custódia (manual ou solver)
    J->>F3: percorre o mapa (manual) ou pede o solver (BFS/DFS)
    F3->>V: sequência de ações
    V->>V: re-executa cada ação pelo mesmo Problema
    V-->>R: válido / primeira ação inválida + regra
    R-->>J: relatório de encerramento
```

| Etapa | Comandos | O que acontece |
|---|---|---|
| Lote | `lote Z03` (ou `lote 3`) | O lote chega embaralhado com a seed. Pode ser trocado até a ordenação. |
| Ordenação | `ordenar merge\|bubble\|quick` | Ordena pela chave da auditoria (zona → seção → horário). Os primeiros 4 registros **CONFERIDOS** viram o alvo da custódia (`alvo_da_custodia`). |
| Custódia | `aceitar`, `guardar`, `retirar`, `arquivar`, `desfazer` ou `resolver [bfs\|dfs\|dfs-rec]` | Uma `FaseTriagem` (mesmo motor da Fase 2) com as evidências do lote. A ordem de chegada é embaralhada com a seed e **conferida pela BFS antes de ser entregue**: sem solução → re-embaralha com seed+1 (gerador de enigma com verificador — bônus §18). `resolver` reaplica a solução do solver pelas regras do modo manual. |
| Mapa | `mover`, `ativar`, `mapa`, `desfazer` ou `resolver [...]` | Uma `FaseMapa` (mesmo motor da Fase 3), energia 12. |
| Relatório | `relatorio` | `gerar_relatorio` refaz tudo a partir dos dados brutos e salva `saida/relatorio_auditoria_<lote>.txt`. |

**Relatório de encerramento** (`relatorios/auditoria.py`) — não confia no que a tela mostrou:

1. **Ordenação**: `primeira_violacao` (chave da auditoria) e `diferencas` (nada perdido/duplicado).
2. **Custódia**: o alvo usado é o que o lote ordenado exige? `validar_trilha(ProblemaTriagem, ações)`.
3. **Mapa**: `validar_trilha(ProblemaMapa, ações)` (R1–R7, energia); caminho, energia consumida, estados expandidos e tempo da busca (se foi o solver) e tempo da revalidação.
4. **Comparação BFS × DFS × DFS recursiva** em três cenários (§9.1): protótipo de 6 locais, Verídia com energia 20 e com energia 8. As linhas são ordenadas com o **Merge Sort próprio** por cenário e estados expandidos (§9.3).

Veredito **CONSISTENTE** ⇔ as três verificações passam; senão **INCONSISTENTE** com os motivos. Os testes alimentam o relatório com dados adulterados (lote invertido, registro perdido, trilha A→C→G→F, custódia incompleta, alvo errado) e conferem que cada um é detectado.

- Selo: **Selo da Verificação** quando o veredito é CONSISTENTE. Com os 5 selos, o Cofre de Verificação abre (tela final); sem eles, o jogo diz quais faltam.

---

## 8. Interface (CLI)

```text
╔══════════════════════════════════════════╗
║  URNA LÓGICA · O Enigma de Verídia       ║
║  Selos: [■ Ordem] [■ Custódia] [□ Rota] [□ Memória] [□ Verificação]
╠══════════════════════════════════════════╣
║ 1. Jogar        (escolher fase 1–5)      ║   RF01
║ 2. Resolver     (solver BFS / DFS)       ║
║ 3. Instruções                            ║
║ 4. Resultados   (métricas da sessão)     ║
║ 0. Sair                                  ║
╚══════════════════════════════════════════╝
```

- Dentro de cada fase, comandos comuns: `ajuda`, `estado`, `desfazer`, `reiniciar`, `voltar` (RF02).
- Após cada ação importante, `render.py` redesenha as estruturas (§6.2):

```text
Fila de entrada:   frente → [E3] [E4] [E5] [E6] ← fim
Pilha temporária:  | E1 |  ← topo
Custódia:          E2 ⇄ (próximo esperado: E4)
Histórico:         2 ações (desfazer disponível)
```

- `main.py --seed 42`, `--sem-cor`, `--cenario arquivo.json` para reprodutibilidade e demonstração em sala.
  - `--cenario` troca os dados de uma fase por outro JSON. O tipo é detectado pelo conteúdo: `registros` → Fase 1; `entrada`/`alvo` → Fase 2 e opção "Custódia" do Resolver; `vertices`/`arestas` → Fase 3 e opção "Mapa" do Resolver (com a `energia_padrao` do próprio mapa). Pode ser repetido, um arquivo por tipo.
  - O arquivo é validado pelo `carregador` **antes** de o jogo começar; um JSON com erro encerra com a mensagem que diz o que e onde está errado.
  - As Fases 4 e 5 continuam com o cenário oficial: os enigmas da Fase 4 e a ligação lote → custódia → mapa da Fase 5 foram calibrados nele.
  - Limitação: a ativação de portas exige a pista `AUT`, então um mapa novo com portas precisa oferecer essa pista em algum local.
- O menu **Instruções** também resume o registro de uso de IAG (RF12), lido de `docs/uso_iag.md`: o jogo e a entrega mostram o mesmo log.
- Instruções escritas para quem nunca jogou (Etapa 12): cada tela diz o objetivo, os comandos e um exemplo.

---

## 9. Estratégia de testes

Um arquivo por módulo ou fase em `tests/`, cobrindo os casos mínimos do §15 (390 testes; `python -m pytest`, ~10 s):

| Arquivo | Casos |
|---|---|
| `test_pilha.py` / `test_fila.py` | vazia, 1 elemento, ordem LIFO/FIFO, `peek`, uso intercalado, remoção em vazia → `EstruturaVaziaError` sem corromper; `devolver_frente` |
| `test_lista_ligada.py` | inserção início/meio/fim, remoção início/meio/fim, busca existente/inexistente, lista vazia, percurso nos dois sentidos, índices inválidos |
| `test_registro_gerador.py` | vetor vazio, 1 registro, **mesma seed ⇒ mesma sequência**, seeds diferentes ⇒ sequências diferentes, independência do `random` global, uniformidade do embaralhamento, empates gerados |
| `test_carregador.py` | carga válida dos 4 cenários, id duplicado, registro inválido, JSON malformado, custódia e mapa inválidos (mensagem com o local do erro), salvar e recarregar |
| `test_ordenacao.py` | parametrizado nos 3 algoritmos: vazio, 1 elemento, já ordenado, inverso, repetidos, chave composta; **os 3 produzem o mesmo resultado**; estabilidade de Bubble e Merge; estratégia por passadas; pior/melhor caso do Bubble; Quick sem O(n²) |
| `test_grafo.py` | vértice isolado, ciclo, não dirigido, vizinhos em ordem, aresta/vértice duplicados, laço, custo negativo |
| `test_avl.py` | LL, RR, LR, RL com forma exata; busca existente/inexistente; duplicata não altera; altura ≤ 1,44·log₂(n+2) com 5 000 chaves; tuplas de estado como chave |
| `test_busca.py` | **ordem de visita conhecida** no protótipo; DFS iterativa = recursiva; BFS = menor nº de ações; estado repetido não é reexpandido; energia 20/8/7; limites; árvore de busca; solução do solver passa no validador |
| `test_mapa_regras.py` | R1–R7 isoladas: porta bloqueada, pista coletada, energia insuficiente; os 3 cenários de rejeição do §7.5 |
| `test_fase1.py` … `test_fase5.py` | regras de cada fase, tentativa inválida não altera nada, desfazer, reinício, integração manual × solver pelo mesmo validador, relatório com dados adulterados, jogo inteiro pela CLI até o Cofre |
| `test_resolver.py` | menus Resolver e Resultados |
| `test_benchmark.py` | contagens coerentes com a teoria, limite da AVL, arquivos gerados |
| `test_cenario_e_instrucoes.py` | `--cenario`: detecção do tipo, recusa de arquivo inválido antes do jogo, Fases 1–3 e Resolver com dados trocados; Instruções com o registro de IAG |
| `test_esqueleto.py` | todos os módulos importam; cenários oficiais atendem aos requisitos mínimos; mesma posição com pistas diferentes ⇒ chaves diferentes |
| `test_web.py` | interface web: Fases 1 e 5 até o fim pela sessão do navegador, jogada inválida sem alterar as estruturas, AVL com altura e fb, Resolver e Resultados |

Executar: `python -m pytest`.

---

## 10. Benchmark e métricas

`python3 -m veridia.relatorios.benchmark` (≈ 40 s; `--rapido` para conferência, `--seed`, `--reps`, `--tamanhos`, `--max-bubble`, `--saida`) gera em `saida/`:

| Arquivo | Conteúdo |
|---|---|
| `benchmark_ordenacao.csv` | Bubble/Merge/Quick × n ∈ {100, 500, 1 000, 2 000, 5 000, 10 000, 50 000} × entrada aleatória/ordenada/inversa/repetidos (só 5 chaves distintas). Bubble só até n = 2 000. Comparações, movimentações, tempo (mediana e mínimo) e as razões `comparações / n·log₂n` e `comparações / n²`, que mostram qual curva teórica os dados seguem. |
| `benchmark_busca.csv` | BFS × DFS × DFS recursiva em 6 cenários: protótipo, Verídia com energia 20/12/8/7 (sem solução) e a custódia da Fase 2. Ações, custo, expandidos, gerados, repetidos, fronteira máxima, estados/altura/rotações da AVL, tempo. |
| `benchmark_avl.csv` | n ∈ {1 000, 10 000, 100 000} chaves em ordem crescente e aleatória: altura × log₂n × limite 1,44·log₂(n+2), rotações por tipo, comparações por inserção. |
| `benchmark_ambiente.txt` | data, SO, CPU, nº de núcleos, versão do Python, seed, repetições (§15.1). |
| `benchmark_resumo.md` | as tabelas acima em Markdown, prontas para o relatório técnico. |

Metodologia: contagens são determinísticas para a mesma entrada; o tempo é a **mediana** de `reps` execuções (menos sensível a picos) e inclui o custo de contar — serve para comparar algoritmos na mesma máquina, não como tempo absoluto. A mediana é calculada com o Merge Sort próprio.

Primeira execução (seed 42, 5 repetições, CPython 3.12, Linux x86_64) — leituras para o relatório:

- Bubble aleatório: `comparações / n²` ≈ 0,50 em todos os n (curva n²/2). Merge: `comparações / n·log₂n` entre 0,81 e 0,92. Quick: entre 1,43 e 1,69 — mais comparações que o Merge, mas cerca de metade das movimentações; em n = 50 000 os tempos empatam (~440 ms).
- Entrada já ordenada: Bubble para numa passada (n−1 comparações, 0 movimentações); Quick com mediana-de-três faz 0 movimentações e continua n·log n (sem pior caso).
- Busca: BFS acha sempre o menor número de ações; com energia 12 a DFS acha 11 ações/custo 12 contra 5 ações/custo 9 da BFS. A DFS mantém a fronteira menor (12 contra 30 com energia 8). Sem solução (energia 7), os três expandem exatamente os 78 estados alcançáveis.
- AVL: com 100 000 chaves crescentes a altura é 17 (log₂n = 16,6; limite 23,6); aleatórias, 20. ~15,5 comparações por inserção.

---

## 11. Rastreabilidade

### 11.1 Requisitos funcionais

| RF | Onde |
|---|---|
| RF01 menu inicial | `interface/cli.py`, `interface/telas/resolver.py` (Resolver e Resultados) |
| RF02 iniciar/reiniciar fase, ver estado | `fases/base.py` (`reiniciar`, `estado_visivel`) + comandos da CLI |
| RF03 registros reproduzíveis | `dados/gerador.py`, `dados/carregador.py` |
| RF04 Bubble/Merge/Quick à escolha | `algoritmos/ordenacao.py`, `fases/fase1_arquivo.py` |
| RF05 fila, pilha, lista ligada próprias | `estruturas/` |
| RF06 mapa como grafo | `estruturas/grafo.py`, `fases/fase3_mapa.py`, `cenarios/mapa_veridia.json` |
| RF07 BFS/DFS com ordem de visita e caminho | `solver/busca.py`, `solver/resultado.py` |
| RF08 estados completos, sem expansão repetida | `dominio/estado_mapa.py` (`chave`), `solver/busca.py` |
| RF09 AVL para estados | `estruturas/avl.py`, `fases/fase4_cofre.py` |
| RF10 métricas do solver | `solver/resultado.py`, `relatorios/resultados.py`, menus "Resolver" e "Resultados" |
| RF11 jogo manual com feedback | `fases/*.tentar()` + `interface/telas/` |
| RF12 log de IAG | `docs/uso_iag.md` (também acessível em "Instruções") |

### 11.2 Checklist de conteúdos (§10)

| Conteúdo | Módulo | Teste |
|---|---|---|
| Vetor/registros | `dominio/registro.py`, Fase 1 | `test_registro_gerador.py` |
| Aleatoriedade com seed | `dados/gerador.py` | `test_registro_gerador.py` |
| Bubble / Merge / Quick | `algoritmos/ordenacao.py` | `test_ordenacao.py` |
| Recursão | Merge, Quick, `dfs_recursiva` | `test_busca.py` |
| Pilha | `estruturas/pilha.py` (desfazer, DFS) | `test_pilha.py` |
| Fila | `estruturas/fila.py` (triagem, BFS) | `test_fila.py` |
| Lista ligada | `estruturas/lista_ligada.py` (custódia) | `test_lista_ligada.py` |
| Grafo | `estruturas/grafo.py` | `test_grafo.py` |
| BFS / DFS | `solver/busca.py` | `test_busca.py`, `test_integracao.py` |
| Árvore de busca | `solver/arvore_busca.py` | `test_busca.py` (pais e profundidades) |
| AVL | `estruturas/avl.py` | `test_avl.py` |
| Testes e complexidade | `tests/`, `relatorios/benchmark.py` | — |
| Modularização e interface | estrutura de pastas + `interface/` | `test_integracao.py` |

### 11.3 Extensões (bônus §18) que a arquitetura já facilita

- **Editor de fases**: mapas e custódia já são JSON validados pelo `carregador` → basta uma tela que edite/salve o JSON.
- **Geração procedural com seed**: `gerador.py` pode gerar mapas; o solver verifica que existe solução antes de liberar (gerador de enigmas com verificador).
- **Heurística / custo mínimo**: implementar `FilaPrioridade` (heap próprio) e acrescentar `ucs()`/`a_estrela()` em `busca.py` — a interface `Problema` já tem `custo()`.
- **Visualização animada**: `render.py` já produz quadros; uma interface web só precisa consumir `VisaoFase`.

---

## 12. Roteiro de implementação

Segue o §13 do enunciado, em incrementos testáveis:

1. **Esqueleto**: pastas, `main.py`, `pyproject.toml`, `README.md`, `docs/uso_iag.md`.
2. **Estruturas** (`pilha`, `fila`, `lista_ligada`) + testes.
3. **Registro, gerador com seed, carregador** + testes.
4. **Ordenações + verificadores + métricas** + testes → **Fase 1 jogável** na CLI (protótipo mínimo, Etapa 4).
5. **Fase 2** (regras `pode_*`, comandos com desfazer) + testes.
6. **Grafo + EstadoMapa + Problema do mapa** sobre `mapa_prototipo.json`.
7. **BFS/DFS** (iterativa e recursiva) + árvore de busca, primeiro no protótipo, depois no mapa final.
8. **AVL** isolada + testes de rotação → plugar como conjunto de visitados.
9. **Fase 3 manual + solver**, **Fase 4**.
10. **Fase 5**, `ValidadorDeTrilha`, relatório de encerramento.
11. **Benchmark**, narrativa/textos, teste com alguém que não programou o jogo (Etapa 12).
12. **Relatório técnico** (`docs/relatorio_tecnico.md` → PDF) seguindo §16.1.

---

## 13. Registro de uso de IAG (primeira entrada para `docs/uso_iag.md`)

| Ferramenta e data | Objetivo do prompt | Trecho/ideia aproveitada | Alterações feitas por você | Como foi validado |
|---|---|---|---|---|
| Claude (Claude Code), 05/12/2026 | Propor arquitetura a partir do enunciado do EP | Camadas, interface `Problema` única para manual e solver, mapa de 9 vértices, regras R1–R7, regras da Fase 2 | *(preencher)* | Mapa conferido por script BFS/DFS (tabela do §7, Fase 3); *(completar com a revisão do autor)* |
