"""Estado do mapa (Fases 3–5). ARQUITETURA.md §4.2.

Estado = (posicao, pistas, portas, energia) — modelo mínimo do enunciado §7.3.
"""

from __future__ import annotations

from dataclasses import dataclass

ChaveEstado = tuple[str, tuple[str, ...], tuple[str, ...], int]


@dataclass(frozen=True, slots=True)
class EstadoMapa:
    posicao: str
    pistas: frozenset[str] = frozenset()
    portas: frozenset[str] = frozenset()
    energia: int = 0

    def chave(self) -> ChaveEstado:
        """Chave canônica e comparável (usada na AVL).

        Inclui TODOS os elementos que tornam o estado distinto; conjuntos são
        ordenados para que a mesma configuração gere sempre a mesma chave.
        """
        return (self.posicao, tuple(sorted(self.pistas)),
                tuple(sorted(self.portas)), self.energia)

    def rotulo_chave(self) -> str:
        return rotulo_chave(self.chave())

    def __str__(self) -> str:
        p = ",".join(sorted(self.pistas)) or "-"
        q = ",".join(sorted(self.portas)) or "-"
        return f"({self.posicao}; pistas={p}; portas={q}; energia={self.energia})"


def rotulo_chave(k: ChaveEstado) -> str:
    """Forma compacta da chave para desenhar a AVL: 'H|AUT|PV|5' ('-' = vazio)."""
    pos, pistas, portas, energia = k
    return f"{pos}|{','.join(pistas) or '-'}|{','.join(portas) or '-'}|{energia}"
