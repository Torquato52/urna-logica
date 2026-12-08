"""Lista duplamente ligada com sentinelas.

Escolha justificada em ARQUITETURA.md §5: o desfazer da custódia remove o
último item; com ponteiro `ant` isso é O(1) (numa lista simples seria O(n),
porque é preciso achar o penúltimo). Uso: lista de custódia e arquivo de
descartes (Fase 2).

Representação:

    [cabeça-sentinela] ⇄ n0 ⇄ n1 ⇄ … ⇄ n(k-1) ⇄ [cauda-sentinela]

As sentinelas nunca guardam dados. Com elas, toda inserção/remoção é
"ligar/desligar um nó entre dois vizinhos que sempre existem", sem casos
especiais para lista vazia, início ou fim.

Complexidade: pontas O(1); posição i O(min(i, n−i)) (anda pela ponta mais
próxima); busca O(n).
"""

from __future__ import annotations

from typing import Callable, Generic, Iterable, Iterator, TypeVar

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.no import NoDuplo

T = TypeVar("T")


class ListaLigada(Generic[T]):
    def __init__(self, itens: Iterable[T] = ()) -> None:
        self._cabeca = NoDuplo(None)   # sentinela antes do primeiro
        self._cauda = NoDuplo(None)    # sentinela depois do último
        self._cabeca.prox = self._cauda
        self._cauda.ant = self._cabeca
        self._tamanho = 0
        for x in itens:
            self.inserir_fim(x)

    # ---------------------------------------------------------------- internos
    def _ligar_entre(self, valor: T, antes: NoDuplo, depois: NoDuplo) -> None:
        no = NoDuplo(valor, antes, depois)
        antes.prox = no
        depois.ant = no
        self._tamanho += 1

    def _desligar(self, no: NoDuplo) -> T:
        no.ant.prox = no.prox
        no.prox.ant = no.ant
        no.ant = no.prox = None
        self._tamanho -= 1
        return no.valor

    def _no_em(self, indice: int) -> NoDuplo:
        """Nó de dados na posição `indice` (0 ≤ indice < len), pela ponta mais próxima."""
        if indice < self._tamanho // 2:
            no = self._cabeca.prox
            for _ in range(indice):
                no = no.prox
        else:
            no = self._cauda.ant
            for _ in range(self._tamanho - 1 - indice):
                no = no.ant
        return no

    def _exigir_nao_vazia(self, operacao: str) -> None:
        if self._tamanho == 0:
            raise EstruturaVaziaError(f"{operacao} em lista vazia")

    # --------------------------------------------------------------- inserção
    def inserir_inicio(self, valor: T) -> None:
        """O(1)."""
        self._ligar_entre(valor, self._cabeca, self._cabeca.prox)

    def inserir_fim(self, valor: T) -> None:
        """O(1)."""
        self._ligar_entre(valor, self._cauda.ant, self._cauda)

    def inserir_posicao(self, indice: int, valor: T) -> None:
        """Insere para que o novo item fique na posição `indice`.

        0 ≤ indice ≤ len (indice == len equivale a inserir no fim).
        Fora disso → IndexError.
        """
        if not 0 <= indice <= self._tamanho:
            raise IndexError(f"posição {indice} fora de 0..{self._tamanho}")
        depois = self._cauda if indice == self._tamanho else self._no_em(indice)
        self._ligar_entre(valor, depois.ant, depois)

    # ---------------------------------------------------------------- remoção
    def remover_inicio(self) -> T:
        """O(1). Vazia → EstruturaVaziaError."""
        self._exigir_nao_vazia("remover_inicio")
        return self._desligar(self._cabeca.prox)

    def remover_fim(self) -> T:
        """O(1). Vazia → EstruturaVaziaError."""
        self._exigir_nao_vazia("remover_fim")
        return self._desligar(self._cauda.ant)

    def remover_posicao(self, indice: int) -> T:
        """Vazia → EstruturaVaziaError; 0 ≤ indice < len, senão IndexError."""
        self._exigir_nao_vazia("remover_posicao")
        if not 0 <= indice < self._tamanho:
            raise IndexError(f"posição {indice} fora de 0..{self._tamanho - 1}")
        return self._desligar(self._no_em(indice))

    # --------------------------------------------------------------- consulta
    def obter(self, indice: int) -> T:
        """Valor na posição `indice`. Fora de 0..len−1 → IndexError."""
        if not 0 <= indice < self._tamanho:
            raise IndexError(f"posição {indice} fora de 0..{self._tamanho - 1}")
        return self._no_em(indice).valor

    def buscar(self, predicado: Callable[[T], bool]) -> int | None:
        """Índice do primeiro elemento que satisfaz o predicado, ou None. O(n)."""
        for i, valor in enumerate(self):
            if predicado(valor):
                return i
        return None

    def contem(self, valor: T) -> bool:
        return self.buscar(lambda x: x == valor) is not None

    def primeiro(self) -> T:
        """O(1). Vazia → EstruturaVaziaError."""
        self._exigir_nao_vazia("primeiro")
        return self._cabeca.prox.valor

    def ultimo(self) -> T:
        """O(1). Vazia → EstruturaVaziaError."""
        self._exigir_nao_vazia("ultimo")
        return self._cauda.ant.valor

    def is_empty(self) -> bool:
        return self._tamanho == 0

    def __len__(self) -> int:
        return self._tamanho

    def __iter__(self) -> Iterator[T]:
        """Percorre da cabeça à cauda."""
        no = self._cabeca.prox
        while no is not self._cauda:
            yield no.valor
            no = no.prox

    def reverso(self) -> Iterator[T]:
        """Percorre da cauda à cabeça (só é barato por ser duplamente ligada)."""
        no = self._cauda.ant
        while no is not self._cabeca:
            yield no.valor
            no = no.ant

    def para_lista(self) -> list[T]:
        return list(self)

    def __repr__(self) -> str:
        return f"ListaLigada({self.para_lista()})"
