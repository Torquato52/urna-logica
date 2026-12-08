"""Bubble Sort, Merge Sort e Quick Sort (ARQUITETURA.md §6.1).

Contrato comum:
    f(v, chave, m=None) -> list
    - ordena uma CÓPIA de v (o original fica intacto) e devolve a cópia ordenada;
    - `chave(x)` define o critério (campo simples ou tupla = chave composta);
    - toda comparação passa por `m.menor(ka, kb)` e toda escrita no vetor por
      `m.mover(...)`, para que os três algoritmos sejam medidos do mesmo jeito;
    - `m.tempo_ms` recebe o tempo da ordenação (inclui o custo de contar).

Definições de contagem (iguais às do relatório):
    comparação   = uma chamada a m.menor
    movimentação = uma escrita de elemento em uma posição do vetor ordenado
                   (troca = 2; no merge, cada cópia do auxiliar de volta = 1)
"""

from __future__ import annotations

import time
from typing import Any, Callable, TypeVar

from veridia.algoritmos.metricas import ContadorOrdenacao

T = TypeVar("T")
Chave = Callable[[T], Any]


def _medir(f: Callable[[list, Chave, ContadorOrdenacao], None]):
    """Envolve um algoritmo in-place: copia, cria contador se preciso, mede tempo."""
    def ordenar(v: list[T], chave: Chave, m: ContadorOrdenacao | None = None) -> list[T]:
        m = m if m is not None else ContadorOrdenacao()
        w = list(v)
        t0 = time.perf_counter()
        f(w, chave, m)
        m.tempo_ms = (time.perf_counter() - t0) * 1000
        return w
    ordenar.__name__ = f.__name__.lstrip("_")
    ordenar.__doc__ = f.__doc__
    return ordenar


# ------------------------------------------------------------------ Bubble Sort
@_medir
def _bubble_sort(w: list, chave: Chave, m: ContadorOrdenacao) -> None:
    """Bubble Sort com parada antecipada. Estável.

    A cada passada, o maior elemento ainda fora do lugar "borbulha" até a
    posição `fim`. Se uma passada inteira não troca nada, o vetor já está
    ordenado e o algoritmo para.

    Pior caso / caso médio: O(n²) comparações e trocas.
    Melhor caso (já ordenado): uma passada → n−1 comparações, 0 movimentações.
    Estável porque só troca quando o da direita é ESTRITAMENTE menor.
    """
    for fim in range(len(w) - 1, 0, -1):
        trocou = False
        for i in range(fim):
            if m.menor(chave(w[i + 1]), chave(w[i])):
                w[i], w[i + 1] = w[i + 1], w[i]
                m.mover(2)
                trocou = True
        if not trocou:
            break


# ------------------------------------------------------------------ Merge Sort
@_medir
def _merge_sort(w: list, chave: Chave, m: ContadorOrdenacao) -> None:
    """Merge Sort recursivo (top-down) com vetor auxiliar. Estável.

    Divide [ini, fim) ao meio, ordena cada metade recursivamente e intercala.
    Caso-base: intervalo com 0 ou 1 elemento já está ordenado.

    Sempre O(n log n) comparações (≤ n·⌈log₂ n⌉); O(n) de memória extra.
    Profundidade de recursão ⌈log₂ n⌉.
    Estável porque, no empate, a intercalação pega primeiro da metade esquerda.
    """
    aux = list(w)

    def ordenar(ini: int, fim: int) -> None:
        if fim - ini <= 1:                       # caso-base
            return
        meio = (ini + fim) // 2
        ordenar(ini, meio)                       # chamadas recursivas
        ordenar(meio, fim)
        intercalar(ini, meio, fim)

    def intercalar(ini: int, meio: int, fim: int) -> None:
        i, j, k = ini, meio, ini
        while i < meio and j < fim:
            if m.menor(chave(w[j]), chave(w[i])):   # direita estritamente menor
                aux[k] = w[j]; j += 1
            else:                                   # empate → esquerda (estável)
                aux[k] = w[i]; i += 1
            k += 1
        while i < meio:
            aux[k] = w[i]; i += 1; k += 1
        while j < fim:
            aux[k] = w[j]; j += 1; k += 1
        for t in range(ini, fim):                  # copia de volta
            w[t] = aux[t]
        m.mover(fim - ini)

    ordenar(0, len(w))


# ------------------------------------------------------------------ Quick Sort
@_medir
def _quick_sort(w: list, chave: Chave, m: ContadorOrdenacao) -> None:
    """Quick Sort com partição de Hoare e pivô mediana-de-três. NÃO estável.

    - Mediana-de-três: ordena w[lo], w[meio], w[hi] e usa o do meio como pivô.
      Evita o pior caso O(n²) em vetores já ordenados ou invertidos.
    - Partição de Hoare: dois índices andam um contra o outro; lida bem com
      muitas chaves repetidas (ex.: ordenar só por zona, que tem ~5 valores).
    - Recursão só no lado MENOR e laço no maior → profundidade O(log n).

    Caso médio O(n log n); pior caso O(n²) (raro com mediana-de-três).
    Caso-base: intervalo com 0 ou 1 elemento (lo >= hi).
    """

    def trocar(a: int, b: int) -> None:
        w[a], w[b] = w[b], w[a]
        m.mover(2)

    def particionar(lo: int, hi: int) -> int:
        meio = (lo + hi) // 2
        # mediana-de-três: após isto, chave(w[lo]) ≤ chave(w[meio]) ≤ chave(w[hi])
        if m.menor(chave(w[meio]), chave(w[lo])):
            trocar(meio, lo)
        if m.menor(chave(w[hi]), chave(w[lo])):
            trocar(hi, lo)
        if m.menor(chave(w[hi]), chave(w[meio])):
            trocar(hi, meio)
        pivo = chave(w[meio])
        i, j = lo - 1, hi + 1
        while True:
            i += 1
            while m.menor(chave(w[i]), pivo):
                i += 1
            j -= 1
            while m.menor(pivo, chave(w[j])):
                j -= 1
            if i >= j:
                return j          # [lo..j] ≤ pivô ≤ [j+1..hi]
            trocar(i, j)

    def ordenar(lo: int, hi: int) -> None:
        while lo < hi:            # lo >= hi é o caso-base
            p = particionar(lo, hi)
            if p - lo < hi - p:
                ordenar(lo, p)    # recursão no lado menor
                lo = p + 1        # laço no lado maior
            else:
                ordenar(p + 1, hi)
                hi = p

    ordenar(0, len(w) - 1)


bubble_sort = _bubble_sort
merge_sort = _merge_sort
quick_sort = _quick_sort

ALGORITMOS: dict[str, Callable[..., list]] = {
    "bubble": bubble_sort,
    "merge": merge_sort,
    "quick": quick_sort,
}

ESTAVEIS = {"bubble", "merge"}
