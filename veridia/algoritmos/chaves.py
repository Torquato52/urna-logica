"""Critérios de ordenação de registros (Fase 1).

O jogador monta o critério digitando um campo ("zona") ou vários separados
por vírgula ("zona,secao,horario"). Vários campos viram uma CHAVE COMPOSTA:
uma tupla, que o Python compara lexicograficamente — primeiro campo; se
empatar, o segundo; e assim por diante. É exatamente o que o enigma §5.3 pede.
"""

from __future__ import annotations

from typing import Any, Callable

from veridia.dominio.registro import Registro

Chave = Callable[[Registro], Any]

CAMPOS: dict[str, Callable[[Registro], Any]] = {
    "id": lambda r: r.id_registro,
    "zona": lambda r: r.zona,
    "secao": lambda r: r.secao,
    "opcao": lambda r: r.opcao,
    "horario": lambda r: r.timestamp_s,
    "status": lambda r: r.status.value,
}

# apelidos aceitos na digitação (sem acento, singular/plural comuns)
APELIDOS = {"seção": "secao", "opção": "opcao", "horário": "horario",
            "hora": "horario", "timestamp": "horario", "id_registro": "id"}

# Regra de aceitação do lote (enunciado §5.3): zona → seção → horário.
CAMPOS_AUDITORIA = ("zona", "secao", "horario")


def chave_auditoria(r: Registro) -> tuple:
    """Chave que a auditoria usa para aceitar o lote: (zona, seção, horário).

    Registros que empatam nos três campos podem aparecer em qualquer ordem
    entre si — a regra do enunciado não diz nada sobre eles.
    """
    return (r.zona, r.secao, r.timestamp_s)


def chave_auditoria_total(r: Registro) -> tuple:
    """(zona, seção, horário, id): ordem TOTAL e determinística.

    Usada quando o resultado precisa ser idêntico em qualquer algoritmo
    (relatórios, testes comparando Bubble × Merge × Quick).
    """
    return (r.zona, r.secao, r.timestamp_s, r.id_registro)


def interpretar_campos(texto: str) -> list[str]:
    """'Zona, seção ,horario' → ['zona', 'secao', 'horario'].

    Campo desconhecido, vazio ou repetido → ValueError com explicação.
    """
    campos = []
    for parte in texto.split(","):
        nome = parte.strip().lower()
        nome = APELIDOS.get(nome, nome)
        if not nome:
            raise ValueError("critério vazio; exemplo: zona ou zona,secao")
        if nome not in CAMPOS:
            raise ValueError(f"campo desconhecido {parte.strip()!r}; "
                             f"campos: {', '.join(CAMPOS)}")
        if nome in campos:
            raise ValueError(f"campo {nome!r} repetido no critério")
        campos.append(nome)
    return campos


def montar_chave(campos: list[str]) -> Chave:
    """Um campo → valor simples; vários → tupla (chave composta)."""
    if not campos:
        raise ValueError("critério sem campos")
    fs = [CAMPOS[c] for c in campos]
    if len(fs) == 1:
        return fs[0]
    return lambda r: tuple(f(r) for f in fs)
