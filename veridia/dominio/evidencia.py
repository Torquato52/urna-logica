"""Evidência movimentada na Central de Triagem (Fase 2)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Evidencia:
    id: str                       # ex.: "E1"
    descricao: str = ""
    id_registro: str | None = None  # vínculo com um Registro (Fase 5)

    def __str__(self) -> str:
        return self.id
