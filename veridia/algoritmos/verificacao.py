"""Verificadores usados pela Fase 1 e pelos testes (ARQUITETURA.md §6.3)."""

from __future__ import annotations

from typing import Any, Callable, TypeVar

from veridia.algoritmos.ordenacao import merge_sort

T = TypeVar("T")


def primeira_violacao(v: list[T], chave: Callable[[T], Any]) -> int | None:
    """Menor i com chave(v[i+1]) < chave(v[i]); None se v está ordenado. O(n).

    O par quebrado é (v[i], v[i+1]). Empates não são violação.
    """
    for i in range(len(v) - 1):
        if chave(v[i + 1]) < chave(v[i]):
            return i
    return None


def diferencas(original: list[T], resultado: list[T],
               ident: Callable[[T], Any]) -> tuple[list[Any], list[Any]]:
    """(faltando, sobrando): identificadores que sumiram e que apareceram a mais.

    Ordena os identificadores das duas listas com o Merge Sort próprio e anda
    nas duas em paralelo (como na intercalação). O(n log n).
    Funciona também com identificadores repetidos (compara multiconjuntos).
    """
    a = merge_sort([ident(x) for x in original], lambda k: k)
    b = merge_sort([ident(x) for x in resultado], lambda k: k)
    faltando, sobrando = [], []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1; j += 1
        elif a[i] < b[j]:
            faltando.append(a[i]); i += 1
        else:
            sobrando.append(b[j]); j += 1
    faltando.extend(a[i:])
    sobrando.extend(b[j:])
    return faltando, sobrando


def mesmo_multiconjunto(original: list[T], resultado: list[T],
                        ident: Callable[[T], Any]) -> bool:
    """True se nada foi perdido nem duplicado."""
    faltando, sobrando = diferencas(original, resultado, ident)
    return not faltando and not sobrando
