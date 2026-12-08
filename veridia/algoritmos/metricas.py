"""Contadores dos algoritmos de ordenação.

Definição (registrar no relatório, ARQUITETURA.md §6.1):
- comparação   = cada chamada a ContadorOrdenacao.menor()
- movimentação = cada escrita de elemento em uma posição do vetor
                 (troca = 2; no merge, cada cópia do auxiliar de volta = 1)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ContadorOrdenacao:
    comparacoes: int = 0
    movimentacoes: int = 0
    tempo_ms: float = 0.0

    def menor(self, ka: Any, kb: Any) -> bool:
        self.comparacoes += 1
        return ka < kb

    def mover(self, n: int = 1) -> None:
        self.movimentacoes += n
