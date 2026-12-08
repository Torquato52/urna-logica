"""Lista duplamente ligada — casos mínimos do enunciado §15."""

import pytest

from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.lista_ligada import ListaLigada


def coerente(lista: ListaLigada) -> bool:
    """Invariante: ida e volta têm os mesmos elementos e batem com len()."""
    ida = list(lista)
    volta = list(lista.reverso())
    return ida == volta[::-1] and len(ida) == len(lista)


# ---- lista vazia --------------------------------------------------------------
def test_vazia():
    l = ListaLigada()
    assert l.is_empty() and len(l) == 0 and list(l) == [] and list(l.reverso()) == []


@pytest.mark.parametrize("op", ["remover_inicio", "remover_fim", "primeiro", "ultimo"])
def test_operacoes_em_vazia_levantam_erro(op):
    l = ListaLigada()
    with pytest.raises(EstruturaVaziaError):
        getattr(l, op)()
    assert coerente(l) and l.is_empty()


def test_remover_posicao_em_vazia():
    with pytest.raises(EstruturaVaziaError):
        ListaLigada().remover_posicao(0)


# ---- inserção -----------------------------------------------------------------
def test_inserir_inicio():
    l = ListaLigada()
    l.inserir_inicio("b"); l.inserir_inicio("a")
    assert list(l) == ["a", "b"] and coerente(l)


def test_inserir_fim():
    l = ListaLigada()
    l.inserir_fim("a"); l.inserir_fim("b")
    assert list(l) == ["a", "b"] and coerente(l)


def test_inserir_meio():
    l = ListaLigada(["a", "c"])
    l.inserir_posicao(1, "b")
    assert list(l) == ["a", "b", "c"] and coerente(l)


def test_inserir_posicao_nas_pontas():
    l = ListaLigada(["b"])
    l.inserir_posicao(0, "a")
    l.inserir_posicao(len(l), "c")
    assert list(l) == ["a", "b", "c"] and coerente(l)


@pytest.mark.parametrize("i", [-1, 4])
def test_inserir_posicao_invalida_nao_altera(i):
    l = ListaLigada([1, 2, 3])
    with pytest.raises(IndexError):
        l.inserir_posicao(i, 99)
    assert list(l) == [1, 2, 3] and coerente(l)


# ---- remoção ------------------------------------------------------------------
def test_remover_inicio():
    l = ListaLigada([1, 2, 3])
    assert l.remover_inicio() == 1
    assert list(l) == [2, 3] and coerente(l)


def test_remover_fim():
    l = ListaLigada([1, 2, 3])
    assert l.remover_fim() == 3
    assert list(l) == [1, 2] and coerente(l)


def test_remover_meio():
    l = ListaLigada([1, 2, 3, 4, 5])
    assert l.remover_posicao(3) == 4     # caminha pela cauda
    assert l.remover_posicao(1) == 2     # caminha pela cabeça
    assert list(l) == [1, 3, 5] and coerente(l)


def test_remover_ate_esvaziar_e_reutilizar():
    l = ListaLigada([1])
    assert l.remover_fim() == 1
    assert l.is_empty() and coerente(l)
    l.inserir_inicio(2)
    assert l.primeiro() == l.ultimo() == 2


@pytest.mark.parametrize("i", [-1, 3])
def test_remover_posicao_invalida_nao_altera(i):
    l = ListaLigada([1, 2, 3])
    with pytest.raises(IndexError):
        l.remover_posicao(i)
    assert list(l) == [1, 2, 3] and coerente(l)


# ---- consulta -----------------------------------------------------------------
def test_buscar_existente_e_inexistente():
    l = ListaLigada(["E2", "E4", "E1"])
    assert l.buscar(lambda x: x == "E4") == 1
    assert l.buscar(lambda x: x == "E9") is None
    assert l.contem("E1") and not l.contem("E9")


def test_buscar_em_vazia():
    assert ListaLigada().buscar(lambda x: True) is None


def test_primeiro_ultimo_obter():
    l = ListaLigada(["a", "b", "c"])
    assert l.primeiro() == "a" and l.ultimo() == "c" and l.obter(1) == "b"
    with pytest.raises(IndexError):
        l.obter(3)


def test_percurso_nos_dois_sentidos():
    l = ListaLigada(range(6))
    assert list(l) == [0, 1, 2, 3, 4, 5]
    assert list(l.reverso()) == [5, 4, 3, 2, 1, 0]


def test_cenario_custodia_com_desfazer():
    """Uso da Fase 2: monta E2→E4→E1, desfaz o último (remover_fim O(1))."""
    custodia = ListaLigada()
    for e in ["E2", "E4", "E1"]:
        custodia.inserir_fim(e)
    assert custodia.remover_fim() == "E1"
    assert list(custodia) == ["E2", "E4"] and coerente(custodia)
