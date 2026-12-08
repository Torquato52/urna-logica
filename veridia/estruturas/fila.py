"""Fila (FIFO) encadeada com ponteiros de início e fim.

Usos: fila de entrada da Fase 2, BFS.

Representação: nós ligados do início (mais antigo) para o fim (mais recente).
enqueue liga no `_fim`, dequeue retira do `_inicio` → ambas O(1).
(Um `list.pop(0)` do Python seria O(n), por isso a fila é encadeada.)
"""

from __future__ import annotations

from typing import Generic, Iterable, Iterator, TypeVar

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.no import No

T = TypeVar("T")


class Fila(Generic[T]):
    def __init__(self, itens: Iterable[T] = ()) -> None:
        """Cria a fila; `itens` entram na ordem dada (o primeiro fica na frente)."""
        self._inicio: No | None = None
        self._fim: No | None = None
        self._tamanho = 0
        for x in itens:
            self.enqueue(x)

    def enqueue(self, valor: T) -> None:
        """Insere no fim. O(1)."""
        no = No(valor)
        if self._fim is None:          # fila vazia: início e fim são o mesmo nó
            self._inicio = no
        else:
            self._fim.prox = no
        self._fim = no
        self._tamanho += 1

    def dequeue(self) -> T:
        """Remove e devolve o primeiro. O(1). Vazia → EstruturaVaziaError."""
        if self._inicio is None:
            raise EstruturaVaziaError("dequeue em fila vazia")
        no = self._inicio
        self._inicio = no.prox
        if self._inicio is None:       # ficou vazia: o fim também deixa de existir
            self._fim = None
        no.prox = None
        self._tamanho -= 1
        return no.valor

    def peek(self) -> T:
        """Consulta o primeiro sem remover. O(1). Vazia → EstruturaVaziaError."""
        if self._inicio is None:
            raise EstruturaVaziaError("peek em fila vazia")
        return self._inicio.valor

    def devolver_frente(self, valor: T) -> None:
        """Recoloca um item na frente. O(1).

        Uso EXCLUSIVO do desfazer da Fase 2 (inverso de um dequeue).
        Quebra o FIFO de propósito; decisão documentada em ARQUITETURA.md §7, Fase 2.
        """
        self._inicio = No(valor, self._inicio)
        if self._fim is None:
            self._fim = self._inicio
        self._tamanho += 1

    def is_empty(self) -> bool:
        return self._tamanho == 0

    def __len__(self) -> int:
        return self._tamanho

    def __iter__(self) -> Iterator[T]:
        """Percorre do início para o fim. Não altera a fila."""
        no = self._inicio
        while no is not None:
            yield no.valor
            no = no.prox

    def __repr__(self) -> str:
        return f"Fila(frente→{list(self)})"
