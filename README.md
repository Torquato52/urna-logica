# Urna Lógica — O Enigma da Eleição de Verídia

Jogo de lógica e investigação (EP de Estruturas de Dados e Análise de Algoritmos — IPT).
Cenário, locais, registros e códigos inteiramente fictícios.

**Autor:** Lucas Torquato Gomes · **Matrícula:** 44462

- **Jogar online:** https://torquato52.github.io/urna-logica/
- Enunciado: [`EP Urna Lógica.pdf`](EP%20Urna%20Lógica.pdf)
- Arquitetura: [`ARQUITETURA.md`](ARQUITETURA.md)
- Guia de inspeção docente: [`docs/GUIA_INSPECAO_DOCENTE.md`](docs/GUIA_INSPECAO_DOCENTE.md)
- Matriz de inspeção de código: [`docs/matriz_inspecao_codigo.xlsx`](docs/matriz_inspecao_codigo.xlsx)
- Relatório técnico: [`docs/relatorio_tecnico.pdf`](docs/relatorio_tecnico.pdf) (fonte em [`docs/relatorio_tecnico.md`](docs/relatorio_tecnico.md))
- Registro de uso de IAG: [`docs/uso_iag.md`](docs/uso_iag.md)

## Como o jogo funciona

Em Verídia (2042), ao fim da apuração municipal, uma falha durante a cópia de segurança embaralhou o arquivo de registros e fragmentou o histórico de circulação dos documentos físicos. Nenhum voto foi alterado, mas você — como Analista da **Comissão Independente de Verificação (CIV)** — precisa reconstruir e comprovar toda a cadeia de auditoria pelas regras formais.

O jogo é dividido em **5 fases**, cada uma associada a estruturas de dados e algoritmos implementados do zero. Concluir uma fase concede um **Selo de Auditoria**; ao conquistar os **5 selos**, o **Cofre de Verificação** é aberto.

### Princípio central: um único motor de regras

Não existem sequências de vitória fixas escondidas no código. Tanto o jogador manual (no terminal ou no navegador) quanto o verificador automático (**Solver**) e a auditoria final consultam as mesmas classes de regras (`Problema`):
- Toda ação válida atualiza as estruturas e pode ser revertida com `desfazer` (via **Pilha**).
- Toda ação inválida é recusada sem corromper o estado, exibindo o motivo exato da regra violada.
- Sem `--seed`, o jogo utiliza a **seed padrão `2042`**, garantindo partidas 100% reproduzíveis.

### As 5 fases da investigação

1. **Fase 1 — O Arquivo Embaralhado (`Selo da Ordem` · Vetor e Ordenação)**
   Os registros das seções chegam fora de ordem. O jogador monta o critério de ordenação (campo simples ou chave composta `zona,secao,horario`), ordena com **Bubble Sort**, **Merge Sort** ou **Quick Sort** (podendo rodar `comparar` para confrontar comparações, movimentações, tempo e estabilidade) e envia o lote à auditoria, que aponta a primeira quebra caso a ordem esteja incorreta.
2. **Fase 2 — A Central de Triagem (`Selo da Custódia` · Fila, Pilha e Lista Ligada)**
   Evidências físicas (`E1..E6`) chegam numa **Fila (FIFO)** e devem entrar no livro de custódia (**Lista Duplamente Ligada**) na ordem exata do protocolo da CIV. Documentos que chegaram cedo demais podem aguardar numa **Pilha (LIFO)** de capacidade limitada sobre a mesa (`guardar` / `retirar`), enquanto documentos fora da cadeia devem ir para o arquivo (**Lista Ligada** mantida em ordem crescente de ID com inserção no meio).
3. **Fase 3 — O Mapa das Seções (`Selo da Rota` · Grafo e Espaço de Estados)**
   O mapa da cidade é um **Grafo** por lista de adjacência. A equipe sai da Central de Auditoria (`A`) e precisa alcançar o Centro de Validação (`F`) antes que acabem as horas de plantão (**energia**). Pelo caminho, alguns locais entregam **pistas** (`AUT`, `SEQ`) exigidas em conexões restritas ou necessárias para `ativar` terminais que liberam **portas** trancadas (`PV`), seguindo as regras `R1–R7`.
4. **Fase 4 — O Cofre dos Estados (`Selo da Memória` · Chave Canônica e Árvore AVL)**
   Demonstra como o verificador evita explorar repetidamente a mesma situação `(local, pistas, portas, energia)`. Em três etapas, o jogador: (1) julga se pares de configurações representam o mesmo estado; (2) indexa as chaves visitadas pela BFS prevendo se cada chave é repetida ou qual rotação (**`LL`, `RR`, `LR`, `RL`** ou nenhuma) a **Árvore AVL** executa; e (3) visualiza na prática quantas milhares de expansões repetidas o índice AVL economiza antes de abrir o cofre.
5. **Fase 5 — A Auditoria Final (`Selo da Verificação` · Integração, Solver e Validador)**
   Conecta todas as etapas num fluxo único sobre um lote eleitoral (`Z01`, `Z02` ou `Z03`): escolha do lote → ordenação → custódia das evidências conferidas do lote → percurso no mapa → emissão do **Relatório de Encerramento**. Nas etapas de custódia e mapa, o jogador pode agir manualmente ou acionar `resolver` (**BFS**, **DFS iterativa** ou **DFS recursiva**). Ao final, um validador independente refaz todas as conferências a partir dos dados brutos, compara `BFS × DFS` ordenada com Merge Sort e emite o veredito (`CONSISTENTE`).

### Menus e comandos gerais

No menu principal (terminal ou navegador):
- **1. Jogar**: escolhe livremente entre as fases 1 a 5.
- **2. Resolver**: executa `BFS`, `DFS iterativa` e `DFS recursiva` sobre os desafios de mapa e custódia, exibindo métricas e salvando a árvore de busca em `saida/` (`.txt` e `.mmd`).
- **3. Instruções**: apresenta regras gerais, glossário narrativo e o resumo lido de `docs/uso_iag.md`.
- **4. Resultados**: exibe e exporta (`saida/resultados.csv`) a tabela comparativa das buscas executadas na sessão, ordenada com Merge Sort próprio.
- **0. Sair**: encerra a sessão.

Dentro de qualquer fase funcionam os comandos `ajuda` (comandos da fase), `estado` (redesenha as estruturas), `desfazer` (desfaz a última jogada), `reiniciar` (recomeça apenas a fase atual mantendo os selos conquistados) e `voltar` (retorna ao menu).

## Requisitos

- Python 3.11 ou superior. O jogo usa **só a biblioteca padrão**.
- Para os testes: `pytest`.

## Jogar

```bash
python3 main.py
```

### Jogar no navegador

```bash
python3 main.py --web
```

Abre o jogo em `http://127.0.0.1:8000/` com o mesmo menu da CLI (RF01): **Jogar**, **Resolver**, **Instruções**, **Resultados** e **Sair**. Cada fase mostra a mensagem de abertura e as regras, o estado das estruturas (registros, fila, pilha, listas ligadas, mapa, árvore AVL), botões para as ações, o aviso de jogada aceita ou recusada (com o motivo), **Desfazer** e **Reiniciar fase**. Continua sem dependências: o servidor usa só `http.server`. Os botões enviam os mesmos comandos da CLI, que passam pelas mesmas fases (`veridia/web/`), então nenhuma regra é duplicada. Use `--porta N` para trocar a porta. As abas abertas compartilham a mesma partida.

**Versão online (GitHub Pages):** https://torquato52.github.io/urna-logica/. É a mesma página, mas sem servidor: o navegador baixa o Pyodide (Python em WebAssembly) e roda o próprio pacote `veridia/`. O workflow `.github/workflows/pages.yml` publica o site a cada push na `main` (`python -m veridia.web.montar_site _site`). Cada aba tem a sua partida.

Opções: `--seed 42` (dados reproduzíveis) · `--sem-cor` (sem cores ANSI) · `--cenario arquivo.json` (troca os dados de uma fase).

`--cenario` aceita um JSON no mesmo formato dos arquivos de `veridia/dados/cenarios/`. O tipo é reconhecido pelo conteúdo: registros (Fase 1), custódia (Fase 2) ou mapa (Fase 3); a custódia e o mapa também passam a ser os do menu Resolver. Pode ser repetido, um arquivo de cada tipo. Um arquivo com erro é recusado antes de o jogo abrir, com a explicação do problema. Exemplo, jogando a Fase 3 no mapa protótipo do enunciado:

```bash
python3 main.py --cenario mapa_prototipo.json
```

## Roteiro rápido (para quem nunca jogou)

No menu principal: **1. Jogar** → escolha a fase. Em qualquer fase, `ajuda` lista os comandos.

| Fase | O que fazer | Uma solução possível |
|---|---|---|
| 1. O Arquivo Embaralhado | Ordenar os registros por zona → seção → horário e enviar o lote | `criterio zona,secao,horario` · `ordenar merge` · `enviar` |
| 2. A Central de Triagem | Lançar no livro de custódia: boletim (E2) → comprovante (E4) → lacre (E1) → termo (E6) | `guardar` · `aceitar` · `arquivar` · `aceitar` · `retirar` · `arquivar` · `aceitar` |
| 3. O Mapa das Seções | Levar a equipe de A até F dentro do plantão, pegando o código AUT e liberando a porta PV | `mover B` · `mover D` · `mover H` · `ativar` · `mover F` |
| 4. O Cofre dos Estados | Dizer se duas situações são a mesma e prever o que a AVL faz no índice | siga as instruções da tela; erros dão dica |
| 5. A Auditoria Final | Lote → ordenação → custódia → mapa → relatório | `lote 3` · `ordenar merge` · `resolver` · `resolver` · `relatorio` |

## Testes

```bash
python3 -m pip install pytest
python3 -m pytest
```

## Benchmark

```bash
python3 -m veridia.relatorios.benchmark
```

Leva cerca de 40 s. Use `--rapido` para uma conferência de segundos. Gera em `saida/` os CSVs de ordenação, busca e AVL, o ambiente de execução e `benchmark_resumo.md` com as tabelas para o relatório.

## Estrutura

```text
main.py          ponto de entrada (terminal ou --web)
veridia/
  estruturas/    Pilha, Fila, ListaLigada, AVL, Grafo (implementação própria)
  algoritmos/    Bubble/Merge/Quick Sort, chaves, verificadores
  dominio/       Registro, Evidência, Ação, EstadoMapa, Progresso
  solver/        Problema, BFS/DFS, árvore de busca, validador de trilha
  fases/         Fases 1–5
  dados/         gerador com seed, carregador, cenarios/*.json
  relatorios/    relatório de auditoria, resultados, benchmark
  interface/     CLI (único lugar com print/input)
  web/           servidor local e página (usa as mesmas fases)
tests/           testes por módulo
docs/            relatório técnico, guia docente, matriz e registro de uso de IAG
  ferramentas/   gerar_pdf.py e gerar_matriz.py
```

## Estado atual

As cinco fases, o solver, os menus e o relatório de encerramento estão implementados e testados (`python3 -m pytest`). O benchmark também está pronto. O relatório técnico está em rascunho em `docs/relatorio_tecnico.md`: falta revisar, preencher os trechos marcados *(preencher)* (teste com quem não programou o jogo, curadoria de IAG, conclusão) e gerar o PDF de novo com `python docs/ferramentas/gerar_pdf.py`. Se o código mudar, `python docs/ferramentas/gerar_matriz.py` confere as linhas citadas e refaz a planilha (precisa do `openpyxl`).
