"""BFS, DFS iterativa e DFS recursiva sobre qualquer Problema (ARQUITETURA.md §6.4).

Usam a Fila e a Pilha próprias e a AVL como conjunto de estados visitados
(RF07, RF08, RF09). A chave de cada estado vem de `problema.chave(s)`: dois
estados com a mesma chave são o mesmo estado e não são expandidos de novo.

Semântica comum:
- ações exploradas na ordem de `problema.candidatas` (determinística);
- teste de objetivo ao EXPANDIR o nó;
- `limite_expansoes` (opcional) interrompe buscas grandes demais.

BFS encontra o caminho com MENOR NÚMERO DE AÇÕES (todas valem 1 na fila).
Não garante menor CUSTO quando as ações têm custos diferentes.
DFS encontra *uma* solução, não necessariamente a mais curta nem a mais barata.
"""

from __future__ import annotations

import time
from typing import Any

from veridia.estruturas.avl import AVL
from veridia.estruturas.fila import Fila
from veridia.estruturas.pilha import Pilha
from veridia.solver.arvore_busca import NoBusca, caminho
from veridia.solver.problema import Problema, acoes
from veridia.solver.resultado import ResultadoBusca


def _rotulo(problema: Problema, estado: Any) -> str:
    f = getattr(problema, "rotulo", None)
    return f(estado) if f else str(estado)


def _filho(problema: Problema, no: NoBusca, a) -> NoBusca:
    return NoBusca(
        estado=problema.resultado(no.estado, a),
        acao=a,
        pai=no,
        profundidade=no.profundidade + 1,
        custo_acumulado=no.custo_acumulado + problema.custo(no.estado, a),
    )


def _expandir(r: ResultadoBusca, problema: Problema, no: NoBusca) -> None:
    no.ordem_visita = r.expandidos
    r.expandidos += 1
    r.ordem_visita.append(_rotulo(problema, no.estado))


def _finalizar(r: ResultadoBusca, visitados: AVL, t0: float, alvo: NoBusca | None) -> ResultadoBusca:
    r.tempo_ms = (time.perf_counter() - t0) * 1000
    r.estados_distintos = len(visitados)
    r.altura_avl = visitados.altura()
    r.rotacoes_avl = visitados.metricas.total_rotacoes
    if alvo is not None:
        r.encontrou = True
        r.caminho = caminho(alvo)
    return r


# ============================================================================ BFS
def bfs(problema: Problema, limite_expansoes: int | None = None,
        controlar_repetidos: bool = True) -> ResultadoBusca:
    """Busca em largura com Fila.

    O estado entra na AVL quando é GERADO; um filho cuja chave já está lá é
    descartado (contado em repetidos_descartados) e nunca entra na fila.

    `controlar_repetidos=False` existe só para a demonstração da Fase 4: a
    AVL continua registrando (para contar estados distintos), mas repetidos
    são enfileirados e expandidos de novo — a árvore de busca explode.
    `sequencia_chaves` guarda, em ordem, toda chave que tentou entrar na AVL.
    """
    t0 = time.perf_counter()
    r = ResultadoBusca("BFS")
    visitados = AVL()
    raiz = NoBusca(problema.estado_inicial())
    visitados.inserir(problema.chave(raiz.estado), raiz)
    r.sequencia_chaves.append(problema.chave(raiz.estado))
    r.nos_gerados.append(raiz)
    fila: Fila[NoBusca] = Fila([raiz])
    r.fronteira_max = 1

    while not fila.is_empty():
        if limite_expansoes is not None and r.expandidos >= limite_expansoes:
            r.interrompido = True
            break
        no = fila.dequeue()
        _expandir(r, problema, no)
        if problema.objetivo(no.estado):
            return _finalizar(r, visitados, t0, no)
        for a in acoes(problema, no.estado):
            filho = _filho(problema, no, a)
            k = problema.chave(filho.estado)
            r.sequencia_chaves.append(k)
            if not visitados.inserir(k, filho):
                r.repetidos_descartados += 1
                if controlar_repetidos:
                    continue
            r.nos_gerados.append(filho)
            fila.enqueue(filho)
        r.fronteira_max = max(r.fronteira_max, len(fila))

    return _finalizar(r, visitados, t0, None)


# ============================================================================ DFS iterativa
def dfs_iterativa(problema: Problema, limite_profundidade: int | None = None,
                  limite_expansoes: int | None = None) -> ResultadoBusca:
    """Busca em profundidade com Pilha; o estado entra na AVL ao ser DESEMPILHADO.

    Os filhos são empilhados em ordem inversa para que o primeiro candidato
    seja explorado primeiro — assim a ordem de visita é idêntica à da DFS
    recursiva (testado).
    """
    t0 = time.perf_counter()
    r = ResultadoBusca("DFS")
    visitados = AVL()
    raiz = NoBusca(problema.estado_inicial())
    r.nos_gerados.append(raiz)
    pilha: Pilha[NoBusca] = Pilha([raiz])
    r.fronteira_max = 1

    while not pilha.is_empty():
        if limite_expansoes is not None and r.expandidos >= limite_expansoes:
            r.interrompido = True
            break
        no = pilha.pop()
        if not visitados.inserir(problema.chave(no.estado), no):
            r.repetidos_descartados += 1       # já expandido por outro caminho
            continue
        _expandir(r, problema, no)
        if problema.objetivo(no.estado):
            return _finalizar(r, visitados, t0, no)
        if limite_profundidade is not None and no.profundidade >= limite_profundidade:
            r.cortes_profundidade += 1
            continue
        filhos = []
        for a in acoes(problema, no.estado):
            filho = _filho(problema, no, a)
            if problema.chave(filho.estado) in visitados:
                r.repetidos_descartados += 1
                continue
            filhos.append(filho)
        for filho in reversed(filhos):
            r.nos_gerados.append(filho)
            pilha.push(filho)
        r.fronteira_max = max(r.fronteira_max, len(pilha))

    return _finalizar(r, visitados, t0, None)


# ============================================================================ DFS recursiva
def dfs_recursiva(problema: Problema, limite_profundidade: int = 200,
                  limite_expansoes: int | None = None) -> ResultadoBusca:
    """Busca em profundidade recursiva (enunciado §9.2).

    visitar(nó):
      caso-base 1  estado já visitado            → None   (não expande de novo — RF08)
      caso-base 2  objetivo(estado)              → nó     (condição de retorno: achou)
      caso-base 3  profundidade ≥ limite         → None   (protege a pilha de chamadas)
      passo        para cada ação válida, r = visitar(filho); se r ≠ None, devolve r
                   (a primeira solução encontrada sobe pela cadeia de chamadas)
      ao final     → None (nenhum filho levou ao objetivo: retrocede)

    A "fronteira" aqui é a própria pilha de chamadas do Python; fronteira_max
    registra a profundidade máxima de recursão atingida.
    """
    t0 = time.perf_counter()
    r = ResultadoBusca("DFS-rec")
    visitados = AVL()
    raiz = NoBusca(problema.estado_inicial())
    r.nos_gerados.append(raiz)

    def visitar(no: NoBusca) -> NoBusca | None:
        if not visitados.inserir(problema.chave(no.estado), no):          # caso-base 1
            r.repetidos_descartados += 1
            return None
        if limite_expansoes is not None and r.expandidos >= limite_expansoes:
            r.interrompido = True
            return None
        _expandir(r, problema, no)
        r.fronteira_max = max(r.fronteira_max, no.profundidade + 1)
        if problema.objetivo(no.estado):                                   # caso-base 2
            return no
        if no.profundidade >= limite_profundidade:                         # caso-base 3
            r.cortes_profundidade += 1
            return None
        for a in acoes(problema, no.estado):                               # passo recursivo
            filho = _filho(problema, no, a)
            if problema.chave(filho.estado) in visitados:
                r.repetidos_descartados += 1
                continue
            r.nos_gerados.append(filho)
            achou = visitar(filho)
            if achou is not None:
                return achou
            if r.interrompido:
                return None
        return None

    return _finalizar(r, visitados, t0, visitar(raiz))


ALGORITMOS_BUSCA = {
    "bfs": bfs,
    "dfs": dfs_iterativa,
    "dfs-rec": dfs_recursiva,
}
