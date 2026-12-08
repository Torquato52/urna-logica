"""Nós reutilizados pelas estruturas encadeadas."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class No:
    """Nó simplesmente encadeado (Pilha, Fila)."""

    valor: Any
    prox: No | None = None


@dataclass(slots=True)
class NoDuplo:
    """Nó duplamente encadeado (ListaLigada)."""

    valor: Any
    ant: NoDuplo | None = None
    prox: NoDuplo | None = None
