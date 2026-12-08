"""Re-executa uma sequência de ações pelo MESMO Problema (Fase 5, enunciado §9.1).

É a prova de que uma trilha decorre das regras e não de resposta fixa:
cada ação é julgada por `problema.validar` no estado em que seria aplicada.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from veridia.dominio.acao import Acao
from veridia.solver.problema import Problema


@dataclass
class ResultadoValidacao:
    valida: bool
    estado_final: Any
    custo: int = 0
    passos_aceitos: int = 0
    passo_invalido: int | None = None   # índice (0-based) da 1ª ação recusada
    motivo: str = ""


def validar_trilha(problema: Problema, acoes: list[Acao]) -> ResultadoValidacao:
    """Válida ⇔ todas as ações são aceitas E o estado final é objetivo."""
    s = problema.estado_inicial()
    custo = 0
    for i, a in enumerate(acoes):
        v = problema.validar(s, a)
        if not v.ok:
            return ResultadoValidacao(False, s, custo, i, i, f"passo {i + 1} ({a}): {v.motivo}")
        custo += problema.custo(s, a)
        s = problema.resultado(s, a)
    if not problema.objetivo(s):
        return ResultadoValidacao(False, s, custo, len(acoes), None,
                                  "todas as ações são válidas, mas a trilha não chega ao objetivo")
    return ResultadoValidacao(True, s, custo, len(acoes))
