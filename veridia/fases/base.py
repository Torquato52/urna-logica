"""Contrato comum das fases (ARQUITETURA.md §7)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from veridia.dominio.acao import Acao, Feedback
from veridia.dominio.progresso import Selo


@dataclass(frozen=True)
class Comando:
    """Comando que a CLI oferece dentro de uma fase."""

    nome: str          # o que o jogador digita, ex.: "mover"
    uso: str           # ex.: "mover <vértice>"
    descricao: str


@dataclass
class VisaoFase:
    """Tudo o que a interface precisa para desenhar a fase (sem lógica)."""

    titulo: str
    objetivo: str
    estruturas: dict[str, Any] = field(default_factory=dict)
    mensagens: list[str] = field(default_factory=list)


class Fase(ABC):
    numero: int
    titulo: str
    abertura: str
    selo_concedido: Selo

    @abstractmethod
    def iniciar(self, seed: int | None = None) -> None: ...

    def reiniciar(self) -> None:
        """RF02: reinicia só esta fase, com a mesma seed."""
        self.iniciar(getattr(self, "seed", None))

    @abstractmethod
    def comandos_disponiveis(self) -> list[Comando]: ...

    @abstractmethod
    def tentar(self, acao: Acao) -> Feedback:
        """Aplica a ação se válida; senão explica. Nunca corrompe o estado."""

    @abstractmethod
    def desfazer(self) -> Feedback: ...

    @abstractmethod
    def estado_visivel(self) -> VisaoFase: ...

    @abstractmethod
    def concluida(self) -> bool: ...

    def selo(self) -> Selo:
        return self.selo_concedido
