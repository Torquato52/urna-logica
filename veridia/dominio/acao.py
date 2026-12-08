"""Ações do jogador/solver e o resultado de validá-las."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TipoAcao(str, Enum):
    # Fase 1
    ESCOLHER_CRITERIO = "criterio"
    ORDENAR = "ordenar"
    ENVIAR_LOTE = "enviar"
    COMPARAR = "comparar"
    # Fase 2
    ACEITAR = "aceitar"
    GUARDAR = "guardar"
    RETIRAR = "retirar"
    ARQUIVAR = "arquivar"
    # Fase 3
    MOVER = "mover"
    ATIVAR = "ativar"
    # Fase 4
    IGUAL = "igual"
    DIFERENTE = "diferente"
    PREVER = "prever"
    ABRIR = "abrir"
    # Fase 5
    LOTE = "lote"
    RESOLVER = "resolver"
    RELATORIO = "relatorio"
    # comuns
    DESFAZER = "desfazer"


@dataclass(frozen=True, slots=True)
class Acao:
    tipo: TipoAcao
    args: tuple[str, ...] = ()

    def __str__(self) -> str:
        return " ".join((self.tipo.name, *self.args))


@dataclass(frozen=True, slots=True)
class Validacao:
    ok: bool
    motivo: str = ""

    def __bool__(self) -> bool:
        return self.ok


ACEITA = Validacao(True)


def recusa(motivo: str) -> Validacao:
    return Validacao(False, motivo)


@dataclass(frozen=True, slots=True)
class Feedback:
    """O que a fase devolve à interface após uma tentativa."""

    aceita: bool
    mensagem: str
    mudou_estado: bool = False
