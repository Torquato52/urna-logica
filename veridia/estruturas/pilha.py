"""Pilha (LIFO) encadeada.

Usos: desfazer (Fases 2 e 3), pilha temporária da Fase 2, DFS iterativa,
inversão do caminho reconstruído.

Representação: cada nó aponta para o nó de baixo; `_topo` é o último inserido.
push/pop/peek mexem só no topo → todas O(1), sem realocação de vetor.
"""

from __future__ import annotations

from typing import Generic, Iterable, Iterator, TypeVar

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.no import No

T = TypeVar("T")


class Pilha(Generic[T]):
    def __init__(self, itens: Iterable[T] = ()) -> None:
        """Cria a pilha; `itens` são empilhados na ordem dada (o último fica no topo)."""
        self._topo: No | None = None
        self._tamanho = 0
        for x in itens:
            self.push(x)

    def push(self, valor: T) -> None:
        """Empilha. O(1)."""
        self._topo = No(valor, self._topo)
        self._tamanho += 1

    def pop(self) -> T:
        """Remove e devolve o topo. O(1). Vazia → EstruturaVaziaError."""
        if self._topo is None:
            raise EstruturaVaziaError("pop em pilha vazia")
        no = self._topo
        self._topo = no.prox
        no.prox = None  # desliga o nó removido
        self._tamanho -= 1
        return no.valor

    def peek(self) -> T:
        """Devolve o topo sem remover. O(1). Vazia → EstruturaVaziaError."""
        if self._topo is None:
            raise EstruturaVaziaError("peek em pilha vazia")
        return self._topo.valor

    def is_empty(self) -> bool:
        return self._tamanho == 0

    def __len__(self) -> int:
        return self._tamanho

    def __iter__(self) -> Iterator[T]:
        """Percorre do topo para a base (usado pelo render). Não altera a pilha."""
        no = self._topo
        while no is not None:
            yield no.valor
            no = no.prox

    def __repr__(self) -> str:
        return f"Pilha(topo→{list(self)})"
