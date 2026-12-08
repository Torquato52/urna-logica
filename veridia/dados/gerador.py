"""Geração e embaralhamento reproduzíveis (RF03, enunciado §5.2).

Sempre usar random.Random(seed) LOCAL — nunca o módulo `random` global —
para que a mesma seed gere sempre os mesmos dados, independentemente do que
o resto do programa fizer com números aleatórios.
"""

from __future__ import annotations

import random
from typing import TypeVar

from veridia.dominio.registro import Registro, StatusRegistro

T = TypeVar("T")

INICIO_S = 7 * 3600        # 07:00:00 — abertura fictícia
FIM_S = 19 * 3600 + 59 * 60 + 59  # 19:59:59
OPCOES = (11, 17, 24, 31, 45, 52)  # códigos de opção fictícios
PESOS_STATUS = ((StatusRegistro.CONFERIDO, 6),
                (StatusRegistro.PENDENTE, 3),
                (StatusRegistro.DIVERGENTE, 1))


def _sortear_status(rng: random.Random) -> StatusRegistro:
    total = sum(p for _, p in PESOS_STATUS)
    r = rng.randrange(total)
    for status, peso in PESOS_STATUS:
        if r < peso:
            return status
        r -= peso
    raise AssertionError("inalcançável")


def gerar_registros(n: int, seed: int, zonas: int = 5,
                    secoes_por_zona: int = 4) -> list[Registro]:
    """Gera n registros fictícios, na "ordem original" (ordem_original = 0..n−1).

    - ids únicos e sequenciais: VR-0001, VR-0002, … (largura mínima 4).
    - cada zona tem seu próprio conjunto de `secoes_por_zona` seções.
    - **empates propositais** (enigma §5.3): os horários são sorteados de um
      conjunto pequeno (≈ n/4 valores), então vários registros compartilham o
      mesmo horário, inclusive em zonas diferentes. Ordenar só por um campo falha.
    - lote = "Z<zona>" (usado na Fase 5).
    """
    if n < 0:
        raise ValueError("n deve ser ≥ 0")
    if zonas < 1 or secoes_por_zona < 1:
        raise ValueError("zonas e secoes_por_zona devem ser ≥ 1")

    rng = random.Random(seed)
    largura = max(4, len(str(n)))

    # seções de cada zona: números distintos de 1..999
    secoes = {z: rng.sample(range(1, 1000), secoes_por_zona) for z in range(1, zonas + 1)}
    # conjunto pequeno de horários → garante repetição quando n > 1
    horarios = [rng.randint(INICIO_S, FIM_S) for _ in range(max(1, n // 4))]

    registros = []
    for i in range(n):
        zona = rng.randint(1, zonas)
        registros.append(Registro(
            id_registro=f"VR-{i + 1:0{largura}d}",
            zona=zona,
            secao=rng.choice(secoes[zona]),
            opcao=rng.choice(OPCOES),
            timestamp_s=rng.choice(horarios),
            status=_sortear_status(rng),
            ordem_original=i,
            lote=f"Z{zona:02d}",
        ))
    return registros


def embaralhar(v: list[T], seed: int) -> list[T]:
    """Fisher–Yates próprio sobre uma CÓPIA; o vetor original não é alterado.

    Para i de n−1 até 1: sorteia j ∈ [0, i] e troca v[i] ↔ v[j].
    Cada uma das n! permutações tem a mesma probabilidade. O(n).
    """
    rng = random.Random(seed)
    w = list(v)
    for i in range(len(w) - 1, 0, -1):
        j = rng.randint(0, i)
        w[i], w[j] = w[j], w[i]
    return w
