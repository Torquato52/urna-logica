"""Registro de votação fictício (Fase 1). ARQUITETURA.md §4.1."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class StatusRegistro(str, Enum):
    PENDENTE = "PENDENTE"
    CONFERIDO = "CONFERIDO"
    DIVERGENTE = "DIVERGENTE"


def hms_para_segundos(hms: str) -> int:
    """'18:42:10' → 67330."""
    h, m, s = (int(x) for x in hms.split(":"))
    if not (0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60):
        raise ValueError(f"horário inválido: {hms!r}")
    return h * 3600 + m * 60 + s


def segundos_para_hms(seg: int) -> str:
    return f"{seg // 3600:02d}:{seg % 3600 // 60:02d}:{seg % 60:02d}"


@dataclass(frozen=True, slots=True)
class Registro:
    id_registro: str          # único, ex.: "VR-0081"
    zona: int
    secao: int
    opcao: int                # código de opção fictício
    timestamp_s: int          # segundos desde 00:00:00
    status: StatusRegistro
    ordem_original: int       # extra: posição antes do embaralhamento
    lote: str = ""            # extra: agrupamento para a Fase 5

    @property
    def horario(self) -> str:
        return segundos_para_hms(self.timestamp_s)

    def __str__(self) -> str:
        return (f"{self.id_registro} z{self.zona:02d} s{self.secao:03d} "
                f"op{self.opcao:02d} {self.horario} {self.status.value}")
