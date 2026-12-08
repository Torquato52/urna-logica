"""Interface única de regras, usada pelo modo manual E pelo solver.

ARQUITETURA.md §1 ("um único motor de regras"). `validar` é a única fonte de
verdade sobre o que é permitido; `acoes` filtra as candidatas por `validar`.
"""

from __future__ import annotations

from typing import Any, Hashable, Iterable, Protocol, TypeVar

from veridia.dominio.acao import Acao, Validacao

S = TypeVar("S")


class Problema(Protocol[S]):
    def estado_inicial(self) -> S: ...

    def candidatas(self, s: S) -> Iterable[Acao]:
        """Todas as ações que fazem sentido oferecer (válidas ou não)."""
        ...

    def validar(self, s: S, a: Acao) -> Validacao: ...

    def resultado(self, s: S, a: Acao) -> S:
        """Pré-condição: validar(s, a).ok."""
        ...

    def custo(self, s: S, a: Acao) -> int: ...

    def objetivo(self, s: S) -> bool: ...

    def chave(self, s: S) -> Hashable | Any:
        """Chave canônica e comparável (vai para a AVL)."""
        ...


def acoes(p: Problema[S], s: S) -> list[Acao]:
    """Ações válidas em s — o que o solver expande."""
    return [a for a in p.candidatas(s) if p.validar(s, a).ok]
