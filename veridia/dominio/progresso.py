"""Selos de auditoria e o Cofre de Verificação."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Selo(str, Enum):
    ORDEM = "Selo da Ordem"                # Fase 1
    CUSTODIA = "Selo da Custódia"          # Fase 2
    ROTA = "Selo da Rota"                  # Fase 3
    MEMORIA = "Selo da Memória"            # Fase 4
    VERIFICACAO = "Selo da Verificação"    # Fase 5


@dataclass
class Progresso:
    selos: set[Selo] = field(default_factory=set)

    def conceder(self, selo: Selo) -> None:
        self.selos.add(selo)

    def tem(self, selo: Selo) -> bool:
        return selo in self.selos

    def cofre_aberto(self) -> bool:
        return len(self.selos) == len(Selo)
