"""Árvore AVL — enunciado §8.1, §8.3 e §15 ("Estados e AVL")."""

import math
import random

import pytest

from veridia.dominio.estado_mapa import EstadoMapa
from veridia.estruturas.avl import AVL, NoAVL


def forma(no: NoAVL | None):
    """Estrutura da árvore como tupla aninhada (chave, esq, dir) — fácil de comparar."""
    return None if no is None else (no.chave, forma(no.esq), forma(no.dir))


def verificar_invariantes(avl: AVL) -> None:
    """ABB em ordem, alturas corretas e |fb| ≤ 1 em TODOS os nós."""
    def checar(no, lo, hi):
        if no is None:
            return 0
        assert (lo is None or lo < no.chave) and (hi is None or no.chave < hi)
        he = checar(no.esq, lo, no.chave)
        hd = checar(no.dir, no.chave, hi)
        assert no.altura == 1 + max(he, hd), "altura armazenada errada"
        assert abs(he - hd) <= 1, f"desbalanceado em {no.chave}"
        return no.altura
    checar(avl.raiz, None, None)


def avl_com(*chaves):
    a = AVL()
    for k in chaves:
        a.inserir(k, f"v{k}")
    return a


# ---- os quatro casos de rotação (evidência §8.3) ------------------------------------
@pytest.mark.parametrize("seq, caso", [
    ((30, 20, 10), "LL"),     # entra à esquerda do filho esquerdo → rotação à direita
    ((10, 20, 30), "RR"),     # entra à direita do filho direito  → rotação à esquerda
    ((30, 10, 20), "LR"),     # dupla: esquerda no filho, direita no nó
    ((10, 30, 20), "RL"),     # dupla: direita no filho, esquerda no nó
])
def test_quatro_rotacoes(seq, caso):
    a = AVL()
    a.inserir(seq[0]); a.inserir(seq[1])
    antes = a.snapshot_texto()
    assert "fb=" in antes
    a.inserir(seq[2])
    assert a.ultima_insercao_rotacoes == [caso]
    assert a.metricas.rotacoes[caso] == 1 and a.metricas.total_rotacoes == 1
    assert forma(a.raiz) == (20, (10, None, None), (30, None, None))
    assert a.altura() == 2
    verificar_invariantes(a)


def test_rotacao_em_subarvore():
    """Rotação que acontece abaixo da raiz (o desbalanceio não é na raiz)."""
    a = avl_com(50, 30, 70, 20, 10)          # 10 desbalanceia o nó 30 (LL)
    assert a.ultima_insercao_rotacoes == ["LL"]
    assert forma(a.raiz) == (50, (20, (10, None, None), (30, None, None)), (70, None, None))
    verificar_invariantes(a)


def test_sem_rotacao_quando_balanceada():
    a = avl_com(20, 10, 30)
    assert a.metricas.total_rotacoes == 0 and a.ultima_insercao_rotacoes == []


# ---- busca ---------------------------------------------------------------------------
def test_busca_existente_e_inexistente():
    a = avl_com(*range(1, 16))
    assert a.buscar(7) == "v7" and 7 in a
    assert a.buscar(99) is None and 99 not in a
    assert a.buscar(0) is None


def test_arvore_vazia():
    a = AVL()
    assert len(a) == 0 and a.altura() == 0 and a.buscar(1) is None
    assert list(a.em_ordem()) == [] and a.snapshot_texto() == "(árvore vazia)"


def test_chave_duplicada_nao_altera():
    a = avl_com(1, 2, 3)
    antes = forma(a.raiz)
    assert a.inserir(2, "outro") is False
    assert len(a) == 3 and forma(a.raiz) == antes and a.buscar(2) == "v2"


# ---- balanceamento em massa ------------------------------------------------------------
@pytest.mark.parametrize("ordem", ["crescente", "decrescente", "aleatoria"])
def test_altura_logaritmica(ordem):
    n = 5000
    chaves = list(range(n))
    if ordem == "decrescente":
        chaves.reverse()
    elif ordem == "aleatoria":
        random.Random(1).shuffle(chaves)
    a = AVL()
    for k in chaves:
        assert a.inserir(k)
    verificar_invariantes(a)
    assert len(a) == n
    assert a.altura() <= 1.4405 * math.log2(n + 2)            # limite teórico da AVL
    assert [k for k, _ in a.em_ordem()] == list(range(n))


def test_busca_conta_comparacoes_logaritmicas():
    a = avl_com(*range(1024))
    a.metricas.comparacoes = 0
    a.buscar(1023)
    assert a.metricas.comparacoes <= a.altura()


# ---- chaves de estado (enunciado §8.2) ---------------------------------------------------
def test_estados_como_chaves():
    com = EstadoMapa("H", frozenset({"AUT"}), frozenset(), 5)
    sem = EstadoMapa("H", frozenset(), frozenset(), 5)
    a = AVL()
    assert a.inserir(com.chave(), com)
    assert a.inserir(sem.chave(), sem)                      # mesma posição, pistas diferentes
    igual = EstadoMapa("H", frozenset({"AUT"}), frozenset(), 5)
    assert not a.inserir(igual.chave(), igual)              # equivalente → repetido
    assert a.buscar(igual.chave()) is com


def test_snapshot_texto_mostra_altura_e_fb():
    a = avl_com(20, 10, 30, 5)
    txt = a.snapshot_texto()
    assert "20 (h=3, fb=+1)" in txt and "5 (h=1, fb=+0)" in txt
    assert txt.index("30") < txt.index("20") < txt.index("10")   # direita em cima
