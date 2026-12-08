"""Gera docs/matriz_inspecao_codigo.xlsx e confere cada referência (arquivo:linha e testes).

    python docs/ferramentas/gerar_matriz.py

Antes de gravar a planilha, confere que cada linha citada ainda contém o trecho
esperado e que cada teste citado existe; se algo saiu do lugar, lista o problema
e não grava. Precisa do openpyxl (só para gerar a planilha; o jogo não usa):
    python -m pip install openpyxl
"""
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RAIZ = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "docs" / "matriz_inspecao_codigo.xlsx"
V = "veridia/"

# (caminho relativo à raiz, linha, rótulo, trecho que precisa estar na linha)
def r(path, line, label, token=None):
    return (path, line, label, token if token is not None else label)

# --------------------------------------------------------------------------- matriz principal
# id, conteúdo (§10), item, onde aparece, refs, complexidade, como observar, testes, relatório
ALG = [
    ("A01", "Vetores e registros", "Registro: estrutura imutável com id, zona, seção, opção, horário e status", "Fase 1",
     [r(V+"dominio/registro.py", 28, "Registro", "class Registro")], "—",
     "Fase 1: tabela dos 16 registros", ["test_carregador.py::test_registros_base"], "§3.1"),
    ("A02", "Vetores e registros", "Vetor de registros (list do Python, acesso por índice; o §5.2 permite)", "Fase 1",
     [r(V+"fases/fase1_arquivo.py", 61, "FaseArquivo.iniciar: self.original", "self.original")], "acesso O(1)",
     "Fase 1: a tabela é o vetor; `ordenar` devolve um novo vetor",
     ["test_fase1.py::test_comeca_embaralhado_e_reproduzivel", "test_ordenacao.py::test_original_nao_alterado"], "§3.1, §5"),
    ("A03", "Vetores e registros", "Carga de registros fictícios de JSON, rejeitando id repetido", "Fase 1",
     [r(V+"dados/carregador.py", 92, "carregar_registros", "def carregar_registros")], "O(n)",
     "`python main.py --cenario arquivo.json` troca os registros",
     ["test_carregador.py::test_registros_base", "test_carregador.py::test_registro_id_duplicado"], "§3.1"),
    ("A04", "Aleatoriedade e embaralhamento", "Geração de registros com seed (random.Random local, nunca o global)", "Fase 1",
     [r(V+"dados/gerador.py", 35, "gerar_registros", "def gerar_registros")], "O(n)",
     "Rodapé da Fase 1: `Fonte · seed`",
     ["test_registro_gerador.py::test_mesma_seed_mesmos_dados", "test_registro_gerador.py::test_nao_depende_do_random_global"], "§3.1"),
    ("A05", "Aleatoriedade e embaralhamento", "Embaralhamento Fisher–Yates com seed reproduzível", "Fases 1 e 5",
     [r(V+"dados/gerador.py", 75, "embaralhar", "def embaralhar")], "O(n)",
     "`python main.py --seed 42` duas vezes: mesma ordem",
     ["test_registro_gerador.py::test_embaralhar_reproduzivel", "test_registro_gerador.py::test_embaralhar_uniforme_aproximadamente"], "§3.1"),
    ("A06", "Bubble Sort", "Bubble Sort com parada antecipada (estável)", "Fase 1",
     [r(V+"algoritmos/ordenacao.py", 44, "_bubble_sort", "def _bubble_sort")], "melhor O(n); médio e pior O(n²); memória O(1)",
     "Fase 1: `ordenar bubble`; `comparar`",
     ["test_ordenacao.py::test_casos_basicos", "test_ordenacao.py::test_bubble_melhor_caso", "test_ordenacao.py::test_bubble_pior_caso"], "§6.1, §8.3"),
    ("A07", "Merge Sort", "Merge Sort recursivo top-down com vetor auxiliar (estável)", "Fases 1 e 5; Resultados",
     [r(V+"algoritmos/ordenacao.py", 68, "_merge_sort", "def _merge_sort"),
      r(V+"algoritmos/ordenacao.py", 88, "intercalar", "def intercalar")], "O(n log n) em todos os casos; memória O(n)",
     "Fase 1: `ordenar merge`",
     ["test_ordenacao.py::test_casos_basicos", "test_ordenacao.py::test_merge_limite_n_log_n", "test_ordenacao.py::test_estaveis_preservam_ordem_dos_empates"], "§6.1, §8.3"),
    ("A08", "Quick Sort", "Quick Sort: partição de Hoare, pivô mediana-de-três, recursão no lado menor (não estável)", "Fase 1",
     [r(V+"algoritmos/ordenacao.py", 109, "_quick_sort", "def _quick_sort"),
      r(V+"algoritmos/ordenacao.py", 126, "particionar", "def particionar")], "médio O(n log n); pior O(n²), evitado em entrada ordenada/inversa; pilha O(log n)",
     "Fase 1: `ordenar quick`",
     ["test_ordenacao.py::test_casos_basicos", "test_ordenacao.py::test_quick_sem_pior_caso_em_dados_ordenados", "test_ordenacao.py::test_muitos_repetidos_quick_nao_degenera"], "§6.1, §8.3"),
    ("A09", "Bubble, Merge e Quick Sort", "Chave composta zona → seção → horário (tupla comparada lexicograficamente)", "Fases 1 e 5",
     [r(V+"algoritmos/chaves.py", 72, "montar_chave", "def montar_chave"),
      r(V+"algoritmos/chaves.py", 34, "chave_auditoria", "def chave_auditoria")], "O(k) por comparação (k campos)",
     "Fase 1: `criterio zona,secao,horario`",
     ["test_ordenacao.py::test_chave_composta_registros", "test_ordenacao.py::test_ordenar_so_pelo_primeiro_campo_nao_basta"], "§3.1"),
    ("A10", "Bubble, Merge e Quick Sort", "Contagem de comparações e movimentações e medição de tempo", "Fase 1; benchmark",
     [r(V+"algoritmos/metricas.py", 16, "ContadorOrdenacao", "class ContadorOrdenacao"),
      r(V+"algoritmos/ordenacao.py", 28, "_medir", "def _medir")], "—",
     "Fase 1: `comparar` (os três lado a lado)",
     ["test_ordenacao.py::test_contador_tempo_preenchido", "test_benchmark.py::test_contagens_coerentes_com_a_teoria"], "§6.1, §8.3"),
    ("A11", "Bubble, Merge e Quick Sort", "Verificação: primeira quebra da ordem e nenhum registro perdido ou duplicado", "Fases 1 e 5",
     [r(V+"algoritmos/verificacao.py", 12, "primeira_violacao", "def primeira_violacao"),
      r(V+"algoritmos/verificacao.py", 47, "mesmo_multiconjunto", "def mesmo_multiconjunto")], "O(n) / O(n log n)",
     "Fase 1: `enviar` com critério incompleto é recusado e aponta a posição",
     ["test_ordenacao.py::test_primeira_violacao", "test_fase1.py::test_enviar_desordenado_aponta_primeira_quebra"], "§2.2"),
    ("A12", "Bubble, Merge e Quick Sort", "Ordenação usada no relatório final e na tabela de resultados (§9.3)", "Fase 5; Resultados",
     [r(V+"relatorios/auditoria.py", 99, "comparar_buscas (merge_sort)", "merge_sort"),
      r(V+"relatorios/resultados.py", 42, "HistoricoResultados.ordenadas (merge_sort)", "merge_sort")], "O(n log n)",
     "Fase 5: `relatorio` (tabela BFS × DFS); menu 4 Resultados",
     ["test_fase5.py::test_comparacao_ordenada_por_cenario_e_expandidos", "test_resolver.py::test_resultados_ordenados_com_merge_e_csv"], "§2.6"),
    ("A13", "Recursão", "DFS recursiva: caso-base (visitado, objetivo, limite), chamada recursiva e retorno", "Fases 3 e 5; Resolver",
     [r(V+"solver/busca.py", 155, "dfs_recursiva", "def dfs_recursiva"),
      r(V+"solver/busca.py", 176, "visitar", "def visitar")], "O(S·A·log S); pilha de chamadas = profundidade",
     "Menu 2 Resolver → algoritmo 3; Fase 5: `resolver dfs-rec`",
     ["test_busca.py::test_dfs_iterativa_e_recursiva_visitam_na_mesma_ordem", "test_busca.py::test_limite_de_profundidade_da_dfs"], "§6.2"),
    ("A14", "Recursão", "Recursão no Merge Sort e no Quick Sort", "Fase 1",
     [r(V+"algoritmos/ordenacao.py", 80, "Merge: ordenar(ini, fim)", "def ordenar"),
      r(V+"algoritmos/ordenacao.py", 148, "Quick: ordenar(lo, hi)", "def ordenar")], "profundidade O(log n)",
     "Fase 1: `ordenar merge` / `ordenar quick`",
     ["test_ordenacao.py::test_casos_basicos", "test_ordenacao.py::test_aleatorios"], "§6.1"),
    ("A15", "Recursão", "Inserção recursiva na AVL", "Fase 4; solver",
     [r(V+"estruturas/avl.py", 113, "AVL._inserir", "def _inserir")], "O(log n)",
     "Fase 4, etapa 2",
     ["test_avl.py::test_quatro_rotacoes"], "§5"),
    ("A16", "Pilha (LIFO)", "Pilha encadeada própria: push, pop, peek, is_empty", "Fase 2 (pilha da mesa); desfazer; DFS",
     [r(V+"estruturas/pilha.py", 20, "Pilha", "class Pilha"),
      r(V+"estruturas/pilha.py", 28, "push", "def push"),
      r(V+"estruturas/pilha.py", 33, "pop", "def pop"),
      r(V+"estruturas/pilha.py", 43, "peek", "def peek")], "O(1) por operação",
     "Fase 2: `guardar` / `retirar`",
     ["test_pilha.py::test_varios_push_pop_ordem_lifo", "test_pilha.py::test_pop_em_vazia_levanta_erro_e_nao_corrompe"], "§5"),
    ("A17", "Pilha (LIFO)", "Histórico de ações e desfazer com pilha", "Fases 1, 2, 3 e 5",
     [r(V+"fases/fase2_triagem.py", 226, "FaseTriagem: self.historico = Pilha()", "Pilha()"),
      r(V+"fases/fase2_triagem.py", 307, "FaseTriagem.desfazer", "def desfazer"),
      r(V+"fases/fase1_arquivo.py", 64, "FaseArquivo: self.historico", "Pilha()"),
      r(V+"fases/fase3_mapa.py", 203, "FaseMapa: self.historico", "Pilha()")], "O(1) por desfazer",
     "Comando `desfazer` em qualquer fase",
     ["test_fase1.py::test_desfazer_volta_ordenacoes_em_ordem_lifo", "test_fase2.py::test_desfazer_cada_tipo_de_acao", "test_fase3.py::test_desfazer_devolve_energia_e_pista"], "§2.3, §5"),
    ("A18", "Pilha (LIFO)", "DFS iterativa usando a Pilha própria", "Fases 3 e 5; Resolver",
     [r(V+"solver/busca.py", 109, "dfs_iterativa", "def dfs_iterativa"),
      r(V+"solver/busca.py", 122, "pilha = Pilha([raiz])", "Pilha([raiz])")], "O(S·A·log S); fronteira O(profundidade·A)",
     "Menu 2 Resolver → algoritmo 2",
     ["test_busca.py::test_dfs_ordem_e_caminho_no_prototipo"], "§6.2"),
    ("A19", "Fila (FIFO)", "Fila encadeada própria: enqueue, dequeue, peek, is_empty", "Fase 2 (fila de entrada); BFS",
     [r(V+"estruturas/fila.py", 20, "Fila", "class Fila"),
      r(V+"estruturas/fila.py", 29, "enqueue", "def enqueue"),
      r(V+"estruturas/fila.py", 39, "dequeue", "def dequeue"),
      r(V+"estruturas/fila.py", 51, "peek", "def peek")], "O(1) por operação",
     "Fase 2: fila de entrada E1…E6",
     ["test_fila.py::test_varios_ordem_fifo", "test_fila.py::test_dequeue_em_vazia_levanta_erro_e_nao_corrompe"], "§5"),
    ("A20", "Fila (FIFO)", "BFS usando a Fila própria", "Fases 3 e 5; Resolver",
     [r(V+"solver/busca.py", 63, "bfs", "def bfs"),
      r(V+"solver/busca.py", 82, "fila = Fila([raiz])", "Fila([raiz])")], "O(S·A·log S); fronteira O(S)",
     "Menu 2 Resolver → algoritmo 1",
     ["test_busca.py::test_bfs_ordem_e_caminho_no_prototipo", "test_busca.py::test_bfs_minimo_de_acoes_no_prototipo_do_mapa"], "§6.2"),
    ("A21", "Lista ligada", "Lista duplamente ligada com sentinelas: inserir, remover, buscar, percorrer nos dois sentidos", "Fase 2 (livro de custódia e arquivo)",
     [r(V+"estruturas/lista_ligada.py", 30, "ListaLigada", "class ListaLigada"),
      r(V+"estruturas/lista_ligada.py", 79, "inserir_posicao", "def inserir_posicao"),
      r(V+"estruturas/lista_ligada.py", 101, "remover_posicao", "def remover_posicao"),
      r(V+"estruturas/lista_ligada.py", 115, "buscar", "def buscar"),
      r(V+"estruturas/lista_ligada.py", 148, "reverso", "def reverso")], "O(1) nas pontas; O(n) no meio",
     "Fase 2: livro de custódia e arquivo",
     ["test_lista_ligada.py::test_inserir_meio", "test_lista_ligada.py::test_remover_meio", "test_lista_ligada.py::test_percurso_nos_dois_sentidos"], "§5"),
    ("A22", "Lista ligada", "Arquivo de descarte mantido em ordem de id (inserção no meio da lista)", "Fase 2",
     [r(V+"fases/fase2_triagem.py", 302, "FaseTriagem._aplicar: inserir_posicao", "inserir_posicao"),
      r(V+"fases/fase2_triagem.py", 98, "posicao_no_arquivo", "def posicao_no_arquivo")], "O(n)",
     "Fase 2: `arquivar`",
     ["test_fase2.py::test_insercao_no_meio_do_arquivo"], "§2.3"),
    ("A23", "Fila, pilha e lista ligada", "Regras de movimentação como funções puras (devolvem ok/motivo)", "Fase 2",
     [r(V+"fases/fase2_triagem.py", 53, "pode_aceitar", "def pode_aceitar"),
      r(V+"fases/fase2_triagem.py", 65, "pode_guardar", "def pode_guardar"),
      r(V+"fases/fase2_triagem.py", 74, "pode_retirar", "def pode_retirar"),
      r(V+"fases/fase2_triagem.py", 89, "pode_arquivar", "def pode_arquivar")], "O(1)",
     "Fase 2: `retirar` com pilha vazia; `aceitar` fora de ordem",
     ["test_fase2.py::TestRegras", "test_fase2.py::test_jogada_invalida_nao_altera_nada"], "§2.3"),
    ("A24", "Grafos", "Grafo não dirigido por lista de adjacência, vizinhos em ordem de id", "Fase 3",
     [r(V+"estruturas/grafo.py", 44, "Grafo", "class Grafo"),
      r(V+"estruturas/grafo.py", 57, "adicionar_aresta", "def adicionar_aresta"),
      r(V+"estruturas/grafo.py", 95, "vizinhos", "def vizinhos")], "memória O(V+E); vizinhos O(grau)",
     "Fase 3: mapa de 9 locais e 12 conexões",
     ["test_grafo.py::test_vertice_isolado", "test_grafo.py::test_ciclo", "test_grafo.py::test_aresta_repetida_rejeitada_nos_dois_sentidos"], "§3.3"),
    ("A25", "Grafos", "Mapa carregado de JSON validado (vértices, arestas, pistas, portas, custos)", "Fase 3",
     [r(V+"dados/carregador.py", 194, "carregar_mapa", "def carregar_mapa")], "O(V+E)",
     "`python main.py --cenario mapa_prototipo.json`",
     ["test_carregador.py::test_mapa_veridia", "test_carregador.py::test_mapa_invalido"], "§3.3"),
    ("A26", "Grafos", "Geração de sucessores: ações candidatas e novo estado", "Fases 3 e 5",
     [r(V+"fases/fase3_mapa.py", 56, "ProblemaMapa.candidatas", "def candidatas"),
      r(V+"fases/fase3_mapa.py", 126, "ProblemaMapa.resultado", "def resultado")], "O(grau)",
     "Fase 3: lista de ações com ✓/✗",
     ["test_mapa_regras.py::test_candidatas"], "§3.4"),
    ("A27", "Grafos", "Estado (posição, pistas, portas, energia) e chave canônica", "Fases 3, 4 e 5",
     [r(V+"dominio/estado_mapa.py", 14, "EstadoMapa", "class EstadoMapa"),
      r(V+"dominio/estado_mapa.py", 20, "EstadoMapa.chave", "def chave")], "O(p log p) (ordena pistas e portas)",
     "Fase 4, etapa 1: `igual` / `diferente`",
     ["test_esqueleto.py::test_mesma_posicao_pistas_diferentes_chaves_diferentes", "test_mapa_regras.py::test_mesmo_vertice_pistas_diferentes_permitem_acoes_diferentes"], "§3.4"),
    ("A28", "Grafos", "Regras formais do mapa R1–R7 (§7.5)", "Fases 3 e 5",
     [r(V+"fases/fase3_mapa.py", 83, "_validar_mover (R1–R4)", "def _validar_mover"),
      r(V+"fases/fase3_mapa.py", 107, "_validar_ativar (R6)", "def _validar_ativar"),
      r(V+"fases/fase3_mapa.py", 143, "objetivo (R7)", "def objetivo")], "O(1) por ação",
     "Fase 3: `mover G` a partir de C; `mover F` antes de `ativar`",
     ["test_mapa_regras.py::test_cenario_1_caminho_mais_curto_viola_pista", "test_mapa_regras.py::test_cenario_2_sem_autenticar_a_porta_nao_abre", "test_mapa_regras.py::test_cenario_3_energia_acaba"], "§2.4"),
    ("A29", "BFS e DFS", "Comparação BFS × DFS em vários cenários (energia 20, 12, 8, 7)", "Fase 5; Resolver",
     [r(V+"relatorios/auditoria.py", 84, "comparar_buscas", "def comparar_buscas")], "—",
     "Menu 2 Resolver → algoritmo 4 (comparar os três)",
     ["test_busca.py::test_energia_20_bfs_menos_acoes_mas_nao_menor_custo", "test_busca.py::test_energia_20_dfs_vaga", "test_busca.py::test_energia_8_so_o_caminho_barato", "test_busca.py::test_energia_7_sem_solucao"], "§6.3"),
    ("A30", "Árvore de busca", "Nós da árvore (estado, ação, pai, profundidade, custo) e exportação em texto e Mermaid", "Fases 3 e 5; Resolver",
     [r(V+"solver/arvore_busca.py", 17, "NoBusca", "class NoBusca"),
      r(V+"solver/arvore_busca.py", 47, "exportar_texto", "def exportar_texto"),
      r(V+"solver/arvore_busca.py", 76, "exportar_mermaid", "def exportar_mermaid")], "O(nós gerados)",
     "Resolver: arquivos saida/arvore_bfs.txt, arvore_dfs.txt, arvore_dfs-rec.txt",
     ["test_busca.py::test_arvore_de_busca_coerente", "test_busca.py::test_exportacoes_da_arvore"], "§6.2"),
    ("A31", "Árvore de busca", "Reconstrução do caminho subindo pelos pais, com pilha", "Fases 3 e 5",
     [r(V+"solver/arvore_busca.py", 26, "caminho", "def caminho")], "O(profundidade)",
     "Resolver: linha `solução com N ações`",
     ["test_busca.py::test_bfs_ordem_e_caminho_no_prototipo"], "§6.2"),
    ("A32", "Árvore AVL", "AVL: inserção com rebalanceamento", "Fase 4; solver",
     [r(V+"estruturas/avl.py", 105, "AVL.inserir", "def inserir"),
      r(V+"estruturas/avl.py", 129, "_rebalancear", "def _rebalancear")], "O(log n)",
     "Fase 4, etapa 2: `prever nova …`",
     ["test_avl.py::test_altura_logaritmica", "test_avl.py::test_sem_rotacao_quando_balanceada"], "§5, §8.5"),
    ("A33", "Árvore AVL", "AVL: busca de chave existente e inexistente", "Fase 4; solver",
     [r(V+"estruturas/avl.py", 67, "AVL.buscar", "def buscar")], "O(log n)",
     "Fase 4, etapa 2: `prever repetida`",
     ["test_avl.py::test_busca_existente_e_inexistente", "test_avl.py::test_busca_conta_comparacoes_logaritmicas"], "§5"),
    ("A34", "Árvore AVL", "AVL: rotações simples (LL, RR) e duplas (LR, RL)", "Fase 4",
     [r(V+"estruturas/avl.py", 165, "_rotacao_direita", "def _rotacao_direita"),
      r(V+"estruturas/avl.py", 180, "_rotacao_esquerda", "def _rotacao_esquerda"),
      r(V+"estruturas/avl.py", 129, "_rebalancear (escolhe o caso)", "def _rebalancear")], "O(1) por rotação",
     "Fase 4: contador `rotações LL=… RR=… LR=… RL=…`",
     ["test_avl.py::test_quatro_rotacoes", "test_avl.py::test_rotacao_em_subarvore"], "§5"),
    ("A35", "Árvore AVL", "AVL: altura e fator de balanceamento de cada nó", "Fase 4",
     [r(V+"estruturas/avl.py", 159, "fator_balanceamento", "def fator_balanceamento"),
      r(V+"estruturas/avl.py", 196, "snapshot_texto", "def snapshot_texto")], "O(1) / O(n)",
     "Fase 4: árvore desenhada com (h=…, fb=…)",
     ["test_avl.py::test_snapshot_texto_mostra_altura_e_fb"], "§5"),
    ("A36", "Árvore AVL", "AVL como conjunto de estados visitados: repetido não é expandido de novo", "Fases 3, 4 e 5; Resolver",
     [r(V+"solver/busca.py", 77, "bfs: visitados = AVL()", "AVL()"),
      r(V+"solver/busca.py", 119, "dfs_iterativa: visitados = AVL()", "AVL()"),
      r(V+"solver/busca.py", 172, "dfs_recursiva: visitados = AVL()", "AVL()"),
      r(V+"fases/fase4_cofre.py", 308, "FaseCofre._calcular_prova", "def _calcular_prova")], "O(log S) por consulta",
     "Resolver: `repetidos descartados`; Fase 4: `abrir` (237 × 30 296)",
     ["test_busca.py::test_estados_repetidos_nao_sao_expandidos", "test_fase4.py::test_prova_e_abertura"], "§6.3"),
    ("A37", "Árvore AVL", "Chave duplicada não altera a árvore", "Fase 4; solver",
     [r(V+"estruturas/avl.py", 105, "AVL.inserir (devolve False)", "def inserir")], "O(log n)",
     "Fase 4: última chave da etapa 2 (`prever repetida`)",
     ["test_avl.py::test_chave_duplicada_nao_altera", "test_fase4.py::test_repetida_nao_e_reinserida"], "§5"),
    ("A38", "Testes e análise de complexidade", "Interface única Problema: o solver e o jogador usam as mesmas regras", "Fases 2, 3 e 5",
     [r(V+"solver/problema.py", 16, "Problema", "class Problema"),
      r(V+"solver/problema.py", 38, "acoes", "def acoes")], "—",
     "Fase 5: `resolver` reaplica a solução pelas regras do modo manual",
     ["test_fase3.py::test_integracao_manual_e_solver_mesmas_regras", "test_fase2.py::test_manual_e_problema_concordam_em_passeio_aleatorio"], "§4.1"),
    ("A39", "Testes e análise de complexidade", "Validador de trilha: reexecuta as ações e aponta a primeira inválida", "Fase 5",
     [r(V+"solver/validador.py", 26, "validar_trilha", "def validar_trilha")], "O(k) para k ações",
     "Fase 5: `relatorio` (`revalidada pelas regras R1–R7`)",
     ["test_busca.py::test_solucao_do_solver_passa_no_validador", "test_fase5.py::test_relatorio_detecta_trilha_que_viola_regras"], "§4.1"),
    ("A40", "Testes e análise de complexidade", "Métricas do solver: caminho, custo, expandidos, repetidos, fronteira, AVL, tempo", "Resolver; Resultados; Fase 5",
     [r(V+"solver/resultado.py", 12, "ResultadoBusca", "class ResultadoBusca")], "—",
     "Menu 2 Resolver e menu 4 Resultados",
     ["test_resolver.py::test_resolver_compara_tres_e_salva_arvores", "test_busca.py::test_resumo_legivel"], "§6.2"),
    ("A41", "Testes e análise de complexidade", "Relatório de encerramento que refaz as verificações a partir dos dados brutos", "Fase 5",
     [r(V+"relatorios/auditoria.py", 102, "gerar_relatorio", "def gerar_relatorio"),
      r(V+"relatorios/auditoria.py", 166, "formatar", "def formatar")], "—",
     "Fase 5: `relatorio` → VEREDITO",
     ["test_fase5.py::test_relatorio_consistente", "test_fase5.py::test_relatorio_detecta_lote_fora_de_ordem", "test_fase5.py::test_relatorio_detecta_registro_perdido"], "§2.6"),
    ("A42", "Testes e análise de complexidade", "Benchmark: ordenação (4 tipos de entrada), busca e AVL, com mediana de repetições", "fora do jogo",
     [r(V+"relatorios/benchmark.py", 230, "executar", "def executar"),
      r(V+"relatorios/benchmark.py", 108, "bench_ordenacao", "def bench_ordenacao"),
      r(V+"relatorios/benchmark.py", 157, "bench_avl", "def bench_avl")], "—",
     "`python -m veridia.relatorios.benchmark --rapido`",
     ["test_benchmark.py::test_contagens_coerentes_com_a_teoria", "test_benchmark.py::test_busca_e_avl"], "§8"),
    ("A43", "Modularização e interface", "Menu inicial: Jogar, Resolver, Instruções, Resultados, Sair (RF01)", "todas",
     [r(V+"interface/cli.py", 28, "OPCOES", "OPCOES"),
      r(V+"interface/cli.py", 112, "executar", "def executar")], "—",
     "`python main.py`",
     ["test_resolver.py::test_menu_principal_resolver", "test_cenario_e_instrucoes.py::test_menu_instrucoes_pela_cli"], "§4"),
    ("A44", "Modularização e interface", "Classe abstrata Fase: iniciar, reiniciar, tentar, desfazer, estado_visivel, concluida", "todas",
     [r(V+"fases/base.py", 32, "Fase", "class Fase"),
      r(V+"fases/base.py", 41, "reiniciar", "def reiniciar")], "—",
     "`reiniciar` em qualquer fase",
     ["test_fase2.py::test_reiniciar", "test_fase3.py::test_reiniciar"], "§4.3"),
    ("A45", "Modularização e interface", "Interface web: os botões enviam os mesmos comandos às mesmas fases", "todas",
     [r(V+"web/servidor.py", 41, "Sessao", "class Sessao"),
      r(V+"web/servidor.py", 106, "Sessao.comando", "def comando")], "—",
     "`python main.py --web`",
     ["test_web.py::test_fase1_pelo_navegador_ate_o_selo", "test_web.py::test_fase2_jogada_invalida_tem_motivo_e_nao_altera_estruturas"], "§4"),
]

# --------------------------------------------------------------------------- RF01–RF12
RF = [
    ("RF01", "Exibir menu inicial: Jogar, Resolver, Instruções, Resultados e Sair.", "interface/cli.py (OPCOES, executar); web/servidor.py",
     "`python main.py` ou `python main.py --web`", "test_resolver.py::test_menu_principal_resolver", "A43, A45"),
    ("RF02", "Permitir iniciar/reiniciar fase e consultar o estado atual.", "fases/base.py (reiniciar, estado_visivel)",
     "`reiniciar` e `estado` dentro de qualquer fase", "test_fase3.py::test_reiniciar", "A44"),
    ("RF03", "Carregar ou gerar registros fictícios reproduzíveis.", "dados/carregador.py; dados/gerador.py",
     "Fase 1: rodapé `seed`; `--seed N`", "test_registro_gerador.py::test_mesma_seed_mesmos_dados", "A03–A05"),
    ("RF04", "Executar Bubble Sort, Merge Sort e Quick Sort por escolha do usuário.", "algoritmos/ordenacao.py; fases/fase1_arquivo.py",
     "Fase 1: `ordenar bubble|merge|quick`", "test_fase1.py::test_fluxo_vencedor", "A06–A11"),
    ("RF05", "Manter fila, pilha e lista ligada com operações implementadas por você.", "estruturas/fila.py, pilha.py, lista_ligada.py",
     "Fase 2", "test_fase2.py::test_partida_vencedora", "A16–A23"),
    ("RF06", "Representar o mapa como grafo e permitir percorrer conexões válidas.", "estruturas/grafo.py; fases/fase3_mapa.py",
     "Fase 3: `mover X`", "test_fase3.py::test_movimento_valido_e_pista", "A24–A28"),
    ("RF07", "Executar BFS e DFS, registrando ordem de visita e caminho.", "solver/busca.py; solver/resultado.py",
     "Menu 2 Resolver: linha `ordem de visita`", "test_busca.py::test_bfs_ordem_e_caminho_no_prototipo", "A13, A18, A20, A29–A31"),
    ("RF08", "Representar estados completos e impedir expansão repetida de estados já visitados.", "dominio/estado_mapa.py (chave); solver/busca.py",
     "Resolver: `repetidos descartados`; Fase 4", "test_busca.py::test_estados_repetidos_nao_sao_expandidos", "A27, A36"),
    ("RF09", "Utilizar AVL para indexar estados ou evidências.", "estruturas/avl.py; fases/fase4_cofre.py; solver/busca.py",
     "Fase 4", "test_avl.py::test_estados_como_chaves", "A32–A37"),
    ("RF10", "Apresentar métricas do solver: tempo, estados visitados, caminho e custo.", "solver/resultado.py; relatorios/resultados.py",
     "Menu 2 Resolver e menu 4 Resultados", "test_resolver.py::test_resultados_ordenados_com_merge_e_csv", "A40"),
    ("RF11", "Permitir ao jogador executar ações manualmente e receber feedback.", "fases/*.py (tentar); interface/telas/fase.py",
     "Qualquer jogada recusada mostra o motivo", "test_fase2.py::test_jogada_invalida_nao_altera_nada", "A23, A28"),
    ("RF12", "Registrar relatório/log do uso de IAG.", "docs/uso_iag.md; interface/telas/instrucoes.py",
     "Menu 3 Instruções", "test_cenario_e_instrucoes.py::test_instrucoes_mostram_o_registro_de_iag", "—"),
]

# --------------------------------------------------------------------------- §15
T15 = [
    ("Registros e vetor", "Vetor vazio", "test_registro_gerador.py::test_gerar_vazio"),
    ("Registros e vetor", "Um registro", "test_registro_gerador.py::test_gerar_um"),
    ("Registros e vetor", "Identificadores repetidos (rejeitar)", "test_carregador.py::test_registro_id_duplicado"),
    ("Registros e vetor", "Carga válida", "test_carregador.py::test_registros_base"),
    ("Registros e vetor", "Seed reproduzível", "test_registro_gerador.py::test_mesma_seed_mesmos_dados"),
    ("Ordenação", "Vazio, um elemento, já ordenado, inversa, repetidos (nos 3 algoritmos)", "test_ordenacao.py::test_casos_basicos"),
    ("Ordenação", "Chave composta", "test_ordenacao.py::test_chave_composta_registros"),
    ("Ordenação", "Comparar o resultado dos três algoritmos", "test_ordenacao.py::test_tres_algoritmos_mesmo_resultado_com_chave_total"),
    ("Ordenação", "Nenhum registro perdido ou duplicado", "test_ordenacao.py::test_diferencas"),
    ("Pilha", "Vazia", "test_pilha.py::test_vazia"),
    ("Pilha", "Um elemento e consulta ao topo (peek)", "test_pilha.py::test_um_elemento"),
    ("Pilha", "Múltiplos push/pop (LIFO)", "test_pilha.py::test_varios_push_pop_ordem_lifo"),
    ("Pilha", "Pop em pilha vazia", "test_pilha.py::test_pop_em_vazia_levanta_erro_e_nao_corrompe"),
    ("Fila", "Vazia", "test_fila.py::test_vazia"),
    ("Fila", "Um elemento", "test_fila.py::test_um_elemento"),
    ("Fila", "Múltiplos enqueue/dequeue (FIFO)", "test_fila.py::test_varios_ordem_fifo"),
    ("Fila", "Dequeue em fila vazia", "test_fila.py::test_dequeue_em_vazia_levanta_erro_e_nao_corrompe"),
    ("Lista ligada", "Inserção no início / meio / fim", "test_lista_ligada.py::test_inserir_inicio · test_inserir_meio · test_inserir_fim"),
    ("Lista ligada", "Remoção no início / meio / fim", "test_lista_ligada.py::test_remover_inicio · test_remover_meio · test_remover_fim"),
    ("Lista ligada", "Busca de elemento existente e inexistente", "test_lista_ligada.py::test_buscar_existente_e_inexistente"),
    ("Lista ligada", "Lista vazia", "test_lista_ligada.py::test_vazia · test_operacoes_em_vazia_levantam_erro"),
    ("Grafo", "Vértice isolado", "test_grafo.py::test_vertice_isolado"),
    ("Grafo", "Destino inalcançável", "test_busca.py::test_destino_inalcancavel_e_vertice_isolado"),
    ("Grafo", "Ciclos", "test_grafo.py::test_ciclo"),
    ("Grafo", "Caminhos alternativos", "test_busca.py::test_energia_8_so_o_caminho_barato"),
    ("Grafo", "Vizinhos repetidos (aresta duplicada)", "test_grafo.py::test_aresta_repetida_rejeitada_nos_dois_sentidos"),
    ("BFS/DFS", "Grafo pequeno com ordem de visita conhecida (BFS)", "test_busca.py::test_bfs_ordem_e_caminho_no_prototipo"),
    ("BFS/DFS", "Grafo pequeno com ordem de visita conhecida (DFS)", "test_busca.py::test_dfs_ordem_e_caminho_no_prototipo"),
    ("BFS/DFS", "Estados visitados não são reexpandidos", "test_busca.py::test_estados_repetidos_nao_sao_expandidos"),
    ("Estados e AVL", "Mesma posição, pistas diferentes", "test_esqueleto.py::test_mesma_posicao_pistas_diferentes_chaves_diferentes"),
    ("Estados e AVL", "Chave duplicada", "test_avl.py::test_chave_duplicada_nao_altera"),
    ("Estados e AVL", "Busca existente e inexistente", "test_avl.py::test_busca_existente_e_inexistente"),
    ("Estados e AVL", "Inserções que provocam rotações (LL, RR, LR, RL)", "test_avl.py::test_quatro_rotacoes"),
    ("Regras do jogo", "Jogada válida", "test_fase3.py::test_movimento_valido_e_pista"),
    ("Regras do jogo", "Jogada inválida não altera o estado", "test_fase3.py::test_jogada_invalida_nao_altera"),
    ("Regras do jogo", "Porta bloqueada", "test_mapa_regras.py::test_r3_porta_trancada"),
    ("Regras do jogo", "Pista coletada", "test_mapa_regras.py::test_r5_coleta_pista_ao_entrar"),
    ("Regras do jogo", "Energia insuficiente", "test_mapa_regras.py::test_r4_energia_insuficiente"),
    ("Regras do jogo", "Reinício", "test_fase3.py::test_reiniciar"),
    ("Regras do jogo", "Conclusão (jogo inteiro até o Cofre)", "test_fase5.py::test_jogo_completo_abre_o_cofre"),
    ("Integração", "Fase jogada manualmente e resolvida pelo solver com as mesmas regras", "test_fase3.py::test_integracao_manual_e_solver_mesmas_regras"),
    ("Integração", "Fase 2: decisão da fase = decisão do problema em 300 passos aleatórios", "test_fase2.py::test_manual_e_problema_concordam_em_passeio_aleatorio"),
    ("§7.5 (dois cenários de rejeição)", "Caminho mais curto viola a pista SEQ", "test_mapa_regras.py::test_cenario_1_caminho_mais_curto_viola_pista"),
    ("§7.5 (dois cenários de rejeição)", "Sem autenticar, a porta PV não abre", "test_mapa_regras.py::test_cenario_2_sem_autenticar_a_porta_nao_abre"),
]


# --------------------------------------------------------------------------- conferência
def conferir() -> list[str]:
    erros = []
    for linha in ALG:
        for path, n, label, token in linha[4]:
            txt = (RAIZ / path).read_text(encoding="utf-8").splitlines()
            if n > len(txt) or token not in txt[n - 1]:
                erros.append(f"{linha[0]}: {path}:{n} não contém {token!r} → {txt[n-1] if n <= len(txt) else 'EOF'}")
    testes = [t for l in ALG for t in l[7]] + [l[4] for l in RF] + [l[2] for l in T15]
    for t in testes:
        arq, nomes = t.split("::")
        corpo = (RAIZ / "tests" / arq).read_text(encoding="utf-8")
        for nome in [x.strip() for x in nomes.split("·")]:
            if not re.search(rf"^\s*(def|class) {re.escape(nome)}\b", corpo, re.M):
                erros.append(f"teste inexistente: {arq}::{nome}")
    return erros


def linha_de_teste(t: str) -> str:
    """'arq::a · b' → 'tests/arq::a (l. N) · b (l. M)'."""
    arq, nomes = t.split("::")
    corpo = (RAIZ / "tests" / arq).read_text(encoding="utf-8").splitlines()
    partes = []
    for nome in [x.strip() for x in nomes.split("·")]:
        n = next(i for i, l in enumerate(corpo, 1) if re.match(rf"\s*(def|class) {re.escape(nome)}\b", l))
        partes.append(f"{nome} (l. {n})")
    return f"tests/{arq}::" + " · ".join(partes)


# --------------------------------------------------------------------------- planilha
FONTE = "Arial"
CAB_FILL = PatternFill("solid", fgColor="1F4E78")
CAB_FONT = Font(name=FONTE, bold=True, color="FFFFFF", size=10)
GRUPO_FILL = PatternFill("solid", fgColor="DDEBF7")
NORMAL = Font(name=FONTE, size=10)
LINK = Font(name=FONTE, size=10, color="0563C1", underline="single")
FINO = Side(style="thin", color="BFBFBF")
BORDA = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
QUEBRA = Alignment(wrap_text=True, vertical="top")


def tabela(ws, linha0, cabecalho, linhas, larguras, links=None):
    for j, (c, w) in enumerate(zip(cabecalho, larguras), 1):
        cel = ws.cell(row=linha0, column=j, value=c)
        cel.font, cel.fill, cel.alignment, cel.border = CAB_FONT, CAB_FILL, Alignment(wrap_text=True, vertical="center"), BORDA
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, valores in enumerate(linhas, linha0 + 1):
        for j, v in enumerate(valores, 1):
            cel = ws.cell(row=i, column=j, value=v)
            cel.font, cel.alignment, cel.border = NORMAL, QUEBRA, BORDA
            if links and j in links and links[j](i - linha0 - 1):
                cel.hyperlink = links[j](i - linha0 - 1)
                cel.font = LINK
    ws.freeze_panes = ws.cell(row=linha0 + 1, column=3)
    ws.auto_filter.ref = f"A{linha0}:{get_column_letter(len(cabecalho))}{linha0 + len(linhas)}"


def gerar():
    wb = Workbook()

    # ---- Leia-me
    ws = wb.active
    ws.title = "Leia-me"
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 100
    textos = [
        ("Matriz de inspeção de código — Urna Lógica", None),
        ("", None),
        ("Para que serve", "Liga cada conteúdo da disciplina (checklist do §10 do enunciado) ao arquivo, à função e à linha em que está implementado, ao lugar do jogo onde aparece e ao teste automatizado que comprova o comportamento."),
        ("Abas", "Algoritmos da aula: uma linha por algoritmo ou estrutura (A01–A45).\nRequisitos RF01–RF12: cada requisito funcional do §11 → código, onde verificar, teste e linhas da matriz.\nTestes §15: cada caso mínimo de teste do §15 → teste exato, com a linha no arquivo."),
        ("Como usar", "1) Filtre a coluna \"Conteúdo da aula\" pelo item do §10 que quer conferir.\n2) Clique no arquivo (link relativo à pasta docs/) e vá à linha indicada.\n3) Veja o comportamento no jogo pela coluna \"Como observar no jogo\" (o roteiro completo está em docs/GUIA_INSPECAO_DOCENTE.md).\n4) Rode o teste: python -m pytest \"tests/arquivo.py::nome_do_teste\" -v"),
        ("Caminhos", "Os caminhos de arquivo são relativos à pasta veridia/ do projeto (ex.: estruturas/avl.py = veridia/estruturas/avl.py). Os testes ficam em tests/."),
        ("Versão", "Linhas conferidas automaticamente contra o código em 08/12/2026 (390 testes passando). Se o código mudar, as linhas podem se deslocar; os nomes de função continuam valendo para busca (Ctrl+F)."),
        ("Estruturas próprias", "Fila, pilha, lista ligada, AVL e grafo são implementação própria: o código não usa collections.deque, heapq nem queue. Registros, evidências e tabelas de resultado são ordenados sempre pelo Bubble, Merge ou Quick Sort do projeto. O sorted() do Python aparece no jogo só para pôr em ordem as pistas e portas de um estado (conjuntos de 1 ou 2 códigos), na chave canônica e na tela; nos testes, ele serve de oráculo para conferir as ordenações."),
    ]
    for i, (a, b) in enumerate(textos, 1):
        ca, cb = ws.cell(row=i, column=1, value=a), ws.cell(row=i, column=2, value=b)
        ca.font = Font(name=FONTE, bold=True, size=14 if i == 1 else 10)
        cb.font = NORMAL
        ca.alignment = cb.alignment = QUEBRA

    # ---- Algoritmos da aula
    ws = wb.create_sheet("Algoritmos da aula")
    cab = ["ID", "Conteúdo da aula (§10)", "O que é", "Onde aparece no jogo", "Arquivo",
           "Classe / função (linha)", "Linha", "Complexidade", "Como observar no jogo",
           "Teste que comprova", "Relatório"]
    linhas, alvos = [], []
    for (i, cont, item, onde, refs, comp, obs, testes, rel) in ALG:
        principal = refs[0][0]
        funcs = []
        for path, n, label, _ in refs:
            pref = "" if path == principal else path.removeprefix(V) + ": "
            funcs.append(f"{pref}{label} — l. {n}")
        linhas.append([i, cont, item, onde, principal.removeprefix(V), "\n".join(funcs), refs[0][1],
                       comp, obs, "\n".join(linha_de_teste(t) for t in testes), rel])
        alvos.append("../" + principal)
    tabela(ws, 1, cab, linhas, [6, 20, 42, 20, 24, 40, 7, 24, 34, 56, 10],
           links={5: lambda k: alvos[k]})
    # faixa de cor por conteúdo, para separar os grupos
    anterior, cor = None, False
    for k, l in enumerate(linhas, 2):
        if l[1] != anterior:
            cor, anterior = not cor, l[1]
        if cor:
            for j in (1, 2):
                ws.cell(row=k, column=j).fill = GRUPO_FILL

    # ---- RF
    ws = wb.create_sheet("Requisitos RF01–RF12")
    tabela(ws, 1, ["RF", "Requisito (§11 do enunciado)", "Onde está no código (veridia/)", "Como verificar no jogo",
                   "Teste principal", "Linhas da matriz"],
           [[a, b, c, d, linha_de_teste(e), f] for a, b, c, d, e, f in RF], [7, 44, 40, 36, 56, 16])

    # ---- §15
    ws = wb.create_sheet("Testes §15")
    tabela(ws, 1, ["Módulo (§15)", "Caso mínimo", "Teste que cobre (arquivo::função, linha)"],
           [[a, b, linha_de_teste(c)] for a, b, c in T15], [26, 52, 90])

    for w in wb.worksheets:
        w.sheet_view.zoomScale = 100
    wb.save(SAIDA)
    return SAIDA


if __name__ == "__main__":
    erros = conferir()
    if erros:
        print("\n".join(erros))
        sys.exit(1)
    print("referências OK:", sum(len(l[4]) for l in ALG), "linhas de código,",
          len([t for l in ALG for t in l[7]]) + len(RF) + len(T15), "testes")
    print("gerado:", gerar())
