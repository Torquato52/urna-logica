"""Pilha — casos mínimos do enunciado §15."""

import pytest

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.pilha import Pilha


def test_vazia():
    p = Pilha()
    assert p.is_empty() and len(p) == 0 and list(p) == []


def test_pop_em_vazia_levanta_erro_e_nao_corrompe():
    p = Pilha()
    with pytest.raises(EstruturaVaziaError):
        p.pop()
    with pytest.raises(EstruturaVaziaError):
        p.peek()
    p.push(1)                       # continua utilizável depois do erro
    assert p.pop() == 1 and p.is_empty()


def test_um_elemento():
    p = Pilha()
    p.push("E1")
    assert not p.is_empty() and len(p) == 1
    assert p.peek() == "E1" and len(p) == 1   # peek não remove
    assert p.pop() == "E1"
    assert p.is_empty()


def test_varios_push_pop_ordem_lifo():
    p = Pilha()
    for x in range(5):
        p.push(x)
    assert len(p) == 5 and p.peek() == 4
    assert [p.pop() for _ in range(5)] == [4, 3, 2, 1, 0]
    assert p.is_empty()


def test_intercalado():
    p = Pilha()
    p.push("a"); p.push("b")
    assert p.pop() == "b"
    p.push("c")
    assert list(p) == ["c", "a"]    # iteração: topo → base
    assert p.pop() == "c" and p.pop() == "a"


def test_construtor_com_itens_e_iteracao_nao_altera():
    p = Pilha([1, 2, 3])
    assert p.peek() == 3
    assert list(p) == [3, 2, 1]
    assert len(p) == 3              # iterar não removeu nada
