"""Árvore AVL usada como mapa chave → valor (conjunto de estados visitados).

ARQUITETURA.md §5 e §5.2; enunciado §8.

Uma AVL é uma árvore binária de busca em que, para TODO nó,
    fb(nó) = altura(esquerda) − altura(direita) ∈ {−1, 0, +1}.
Isso garante altura ≤ ~1,44·log₂(n+2), logo busca e inserção O(log n) no
pior caso — inclusive quando as chaves chegam em ordem, situação em que uma
ABB comum degenera numa "lista" de altura n.

Depois de inserir, voltamos pelo caminho até a raiz recalculando alturas; o
primeiro nó com |fb| = 2 é rebalanceado por um dos quatro casos:

    caso   onde entrou o novo nó             correção
    LL     esquerda do filho esquerdo        rotação simples à direita
    RR     direita do filho direito          rotação simples à esquerda
    LR     direita do filho esquerdo         rotação à esquerda no filho + à direita no nó
    RL     esquerda do filho direito         rotação à direita no filho + à esquerda no nó

Chaves podem ser de qualquer tipo totalmente comparável (int, str, tuplas
dessas — como a chave canônica dos estados).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator

from veridia.estruturas.pilha import Pilha


@dataclass(slots=True)
class NoAVL:
    chave: Any
    valor: Any
    altura: int = 1
    esq: NoAVL | None = None
    dir: NoAVL | None = None


@dataclass
class MetricasAVL:
    comparacoes: int = 0
    rotacoes: dict[str, int] = field(
        default_factory=lambda: {"LL": 0, "RR": 0, "LR": 0, "RL": 0}
    )

    @property
    def total_rotacoes(self) -> int:
        return sum(self.rotacoes.values())


class AVL:
    def __init__(self) -> None:
        self.raiz: NoAVL | None = None
        self.metricas = MetricasAVL()
        self._tamanho = 0
        # casos de rebalanceamento disparados pela última inserção (Fase 4 usa)
        self.ultima_insercao_rotacoes: list[str] = []

    # ================================================================ consulta
    def _comparar(self, a: Any, b: Any) -> int:
        """−1, 0 ou +1. Conta UMA comparação por nó visitado."""
        self.metricas.comparacoes += 1
        return -1 if a < b else (1 if b < a else 0)

    def buscar(self, chave: Any) -> Any | None:
        """Valor associado à chave, ou None se inexistente. O(log n), iterativa."""
        no = self.raiz
        while no is not None:
            c = self._comparar(chave, no.chave)
            if c == 0:
                return no.valor
            no = no.esq if c < 0 else no.dir
        return None

    def __contains__(self, chave: Any) -> bool:
        no = self.raiz
        while no is not None:
            c = self._comparar(chave, no.chave)
            if c == 0:
                return True
            no = no.esq if c < 0 else no.dir
        return False

    def __len__(self) -> int:
        return self._tamanho

    def altura(self) -> int:
        return self._altura(self.raiz)

    def em_ordem(self) -> Iterator[tuple[Any, Any]]:
        """Pares (chave, valor) em ordem crescente — percurso iterativo com Pilha."""
        pilha: Pilha[NoAVL] = Pilha()
        no = self.raiz
        while no is not None or not pilha.is_empty():
            while no is not None:
                pilha.push(no)
                no = no.esq
            no = pilha.pop()
            yield no.chave, no.valor
            no = no.dir

    # ================================================================ inserção
    def inserir(self, chave: Any, valor: Any = None) -> bool:
        """Insere. Devolve False se a chave já existia (a árvore não muda)."""
        self.ultima_insercao_rotacoes = []
        self.raiz, inseriu = self._inserir(self.raiz, chave, valor)
        if inseriu:
            self._tamanho += 1
        return inseriu

    def _inserir(self, no: NoAVL | None, chave: Any, valor: Any) -> tuple[NoAVL, bool]:
        """Insere recursivamente na subárvore `no`; devolve (nova raiz da subárvore, inseriu?)."""
        if no is None:                                   # caso-base: lugar vazio
            return NoAVL(chave, valor), True
        c = self._comparar(chave, no.chave)
        if c == 0:                                       # caso-base: chave repetida
            return no, False
        if c < 0:
            no.esq, inseriu = self._inserir(no.esq, chave, valor)
        else:
            no.dir, inseriu = self._inserir(no.dir, chave, valor)
        if not inseriu:
            return no, False
        self._atualizar_altura(no)
        return self._rebalancear(no), True

    def _rebalancear(self, no: NoAVL) -> NoAVL:
        fb = self.fator_balanceamento(no)
        if fb > 1:                                       # pesado à esquerda
            if self.fator_balanceamento(no.esq) >= 0:
                self._registrar("LL")
            else:
                self._registrar("LR")
                no.esq = self._rotacao_esquerda(no.esq)
            return self._rotacao_direita(no)
        if fb < -1:                                      # pesado à direita
            if self.fator_balanceamento(no.dir) <= 0:
                self._registrar("RR")
            else:
                self._registrar("RL")
                no.dir = self._rotacao_direita(no.dir)
            return self._rotacao_esquerda(no)
        return no

    def _registrar(self, caso: str) -> None:
        self.metricas.rotacoes[caso] += 1
        self.ultima_insercao_rotacoes.append(caso)

    # ================================================================ auxiliares
    @staticmethod
    def _altura(no: NoAVL | None) -> int:
        return no.altura if no else 0

    def _atualizar_altura(self, no: NoAVL) -> None:
        no.altura = 1 + max(self._altura(no.esq), self._altura(no.dir))

    def fator_balanceamento(self, no: NoAVL | None) -> int:
        """altura(esq) − altura(dir); deve ficar em {-1, 0, 1}."""
        if no is None:
            return 0
        return self._altura(no.esq) - self._altura(no.dir)

    def _rotacao_direita(self, y: NoAVL) -> NoAVL:
        """
                y                x
               / \\             / \\
              x   C    →      A   y
             / \\                 / \\
            A   B               B   C
        """
        x = y.esq
        y.esq = x.dir
        x.dir = y
        self._atualizar_altura(y)
        self._atualizar_altura(x)
        return x

    def _rotacao_esquerda(self, x: NoAVL) -> NoAVL:
        """
              x                    y
             / \\                  / \\
            A   y        →       x   C
               / \\              / \\
              B   C            A   B
        """
        y = x.dir
        x.dir = y.esq
        y.esq = x
        self._atualizar_altura(x)
        self._atualizar_altura(y)
        return y

    # ================================================================ visualização
    def snapshot_texto(self, rotulo=str) -> str:
        """Árvore "deitada" (raiz à esquerda, direita em cima) com altura e fb.

        Evidência §8.3: desenhar antes e depois de uma rotação.
        """
        if self.raiz is None:
            return "(árvore vazia)"
        linhas: list[str] = []

        def desenhar(no: NoAVL | None, prefixo: str, ramo: str) -> None:
            if no is None:
                return
            desenhar(no.dir, prefixo + ("    " if ramo in ("┌── ", "") else "│   "), "┌── ")
            linhas.append(f"{prefixo}{ramo}{rotulo(no.chave)} "
                          f"(h={no.altura}, fb={self.fator_balanceamento(no):+d})")
            desenhar(no.esq, prefixo + ("    " if ramo in ("└── ", "") else "│   "), "└── ")

        desenhar(self.raiz, "", "")
        return "\n".join(linhas)
