"""Fila — casos mínimos do enunciado §15."""

import pytest

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.fila import Fila


def test_vazia():
    f = Fila()
    assert f.is_empty() and len(f) == 0 and list(f) == []


def test_dequeue_em_vazia_levanta_erro_e_nao_corrompe():
    f = Fila()
    with pytest.raises(EstruturaVaziaError):
        f.dequeue()
    with pytest.raises(EstruturaVaziaError):
        f.peek()
    f.enqueue(1)
    assert f.dequeue() == 1 and f.is_empty()


def test_um_elemento():
    f = Fila()
    f.enqueue("E1")
    assert f.peek() == "E1" and len(f) == 1
    assert f.dequeue() == "E1"
    assert f.is_empty()


def test_varios_ordem_fifo():
    f = Fila()
    for x in ["E1", "E2", "E3", "E4"]:
        f.enqueue(x)
    assert f.peek() == "E1"
    assert [f.dequeue() for _ in range(4)] == ["E1", "E2", "E3", "E4"]


def test_esvaziar_e_reutilizar():
    """Após esvaziar, o ponteiro de fim tem de ser zerado; senão o próximo enqueue se perde."""
    f = Fila(["a"])
    f.dequeue()
    f.enqueue("b"); f.enqueue("c")
    assert list(f) == ["b", "c"] and len(f) == 2


def test_intercalado():
    f = Fila([1, 2])
    assert f.dequeue() == 1
    f.enqueue(3)
    assert list(f) == [2, 3]


def test_devolver_frente_desfaz_dequeue():
    f = Fila(["E1", "E2", "E3"])
    x = f.dequeue()
    f.devolver_frente(x)
    assert list(f) == ["E1", "E2", "E3"] and len(f) == 3


def test_devolver_frente_em_fila_vazia():
    f = Fila(["E1"])
    f.devolver_frente(f.dequeue())
    f.enqueue("E2")                 # fim continua correto
    assert list(f) == ["E1", "E2"]
