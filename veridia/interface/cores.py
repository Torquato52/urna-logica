"""Cores ANSI opcionais (desligadas com --sem-cor ou fora de um terminal)."""

from __future__ import annotations

import sys

ATIVAS = sys.stdout.isatty()


def desligar() -> None:
    global ATIVAS
    ATIVAS = False


def _c(cod: str, txt: str) -> str:
    return f"\033[{cod}m{txt}\033[0m" if ATIVAS else txt


def ok(txt: str) -> str:
    return _c("32", txt)


def erro(txt: str) -> str:
    return _c("31", txt)


def destaque(txt: str) -> str:
    return _c("1;36", txt)


def fraco(txt: str) -> str:
    return _c("2", txt)
