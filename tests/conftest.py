"""Utilitários compartilhados pelos testes."""

import pytest


def _roteiro(*linhas):
    """Simula o teclado; quando as linhas acabam, comporta-se como Ctrl+D (EOF)."""
    it = iter(linhas)

    def entrada(_prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None
    return entrada


@pytest.fixture
def roteiro():
    return _roteiro
