"""Ordenação e verificadores — casos do enunciado §15 (linha "Ordenação") e Etapa 6."""

import math
import random

import pytest

from veridia.algoritmos.chaves import (
    chave_auditoria, chave_auditoria_total, interpretar_campos, montar_chave,
)
from veridia.algoritmos.metricas import ContadorOrdenacao
from veridia.algoritmos.ordenacao import ALGORITMOS, ESTAVEIS, bubble_sort, merge_sort, quick_sort
from veridia.algoritmos.verificacao import diferencas, mesmo_multiconjunto, primeira_violacao
from veridia.dados.carregador import carregar_registros
from veridia.dados.gerador import embaralhar, gerar_registros

TODOS = list(ALGORITMOS.items())
ident = lambda x: x  # noqa: E731


def aleatorios(n, seed=1, faixa=1000):
    rng = random.Random(seed)
    return [rng.randrange(faixa) for _ in range(n)]


# ---- casos do enunciado, nos três algoritmos ------------------------------------
@pytest.mark.parametrize("nome, ordenar", TODOS)
@pytest.mark.parametrize("entrada", [
    [],                                   # vetor vazio
    [7],                                  # um elemento
    [1, 2, 3, 4, 5, 6],                   # já ordenado
    [6, 5, 4, 3, 2, 1],                   # ordem inversa
    [3, 1, 3, 2, 1, 3, 2],                # repetidos
    [5, 5, 5, 5],                         # todos iguais
    [2, 1],                               # dois elementos
])
def test_casos_basicos(nome, ordenar, entrada):
    assert ordenar(entrada, ident) == sorted(entrada)   # sorted() só como oráculo do teste


@pytest.mark.parametrize("nome, ordenar", TODOS)
@pytest.mark.parametrize("n", [10, 101, 1000])
def test_aleatorios(nome, ordenar, n):
    v = aleatorios(n, seed=n)
    assert ordenar(v, ident) == sorted(v)


@pytest.mark.parametrize("nome, ordenar", TODOS)
def test_muitos_repetidos_quick_nao_degenera(nome, ordenar):
    """Ordenar só por 'zona' = poucas chaves distintas e muitos empates."""
    v = aleatorios(2000, seed=3, faixa=5)
    assert ordenar(v, ident) == sorted(v)


@pytest.mark.parametrize("nome, ordenar", TODOS)
def test_original_nao_alterado(nome, ordenar):
    v = [3, 1, 2]
    ordenar(v, ident)
    assert v == [3, 1, 2]


# ---- chave composta (enigma §5.3) --------------------------------------------------
@pytest.mark.parametrize("nome, ordenar", TODOS)
def test_chave_composta_registros(nome, ordenar):
    regs = embaralhar(carregar_registros(), seed=2042)
    r = ordenar(regs, chave_auditoria)
    assert primeira_violacao(r, chave_auditoria) is None
    assert mesmo_multiconjunto(regs, r, lambda x: x.id_registro)


def test_tres_algoritmos_mesmo_resultado_com_chave_total():
    regs = embaralhar(gerar_registros(300, seed=8), seed=8)
    resultados = [f(regs, chave_auditoria_total) for f in ALGORITMOS.values()]
    assert resultados[0] == resultados[1] == resultados[2]


def test_ordenar_so_pelo_primeiro_campo_nao_basta():
    regs = embaralhar(carregar_registros(), seed=2042)
    so_zona = merge_sort(regs, lambda r: r.zona)
    assert primeira_violacao(so_zona, chave_auditoria) is not None


# ---- estabilidade --------------------------------------------------------------------
@pytest.mark.parametrize("nome", sorted(ESTAVEIS))
def test_estaveis_preservam_ordem_dos_empates(nome):
    pares = [(k, i) for i, k in enumerate(aleatorios(500, seed=4, faixa=10))]
    r = ALGORITMOS[nome](pares, lambda p: p[0])
    assert r == sorted(pares, key=lambda p: p[0])     # sorted do Python é estável


@pytest.mark.parametrize("nome", sorted(ESTAVEIS))
def test_estrategia_por_passadas_funciona_com_estavel(nome):
    """horário → seção → zona, cada passada com algoritmo estável = chave composta."""
    regs = embaralhar(gerar_registros(400, seed=11), seed=11)
    f = ALGORITMOS[nome]
    for campo in ("horario", "secao", "zona"):
        regs = f(regs, montar_chave([campo]))
    assert primeira_violacao(regs, chave_auditoria) is None


def test_estrategia_por_passadas_falha_com_quick():
    """Quick Sort não é estável: a última passada embaralha os empates de zona."""
    regs = embaralhar(gerar_registros(400, seed=11), seed=11)
    for campo in ("horario", "secao", "zona"):
        regs = quick_sort(regs, montar_chave([campo]))
    assert primeira_violacao(regs, chave_auditoria) is not None


# ---- métricas ------------------------------------------------------------------------
def test_bubble_melhor_caso():
    m = ContadorOrdenacao()
    bubble_sort(list(range(100)), ident, m)
    assert m.comparacoes == 99 and m.movimentacoes == 0     # parada antecipada


def test_bubble_pior_caso():
    m = ContadorOrdenacao()
    n = 50
    bubble_sort(list(range(n, 0, -1)), ident, m)
    assert m.comparacoes == n * (n - 1) // 2
    assert m.movimentacoes == 2 * n * (n - 1) // 2          # toda comparação troca


def test_merge_limite_n_log_n():
    n = 1024
    m = ContadorOrdenacao()
    merge_sort(aleatorios(n), ident, m)
    assert m.comparacoes <= n * math.ceil(math.log2(n))
    assert m.movimentacoes == n * int(math.log2(n))          # n cópias por nível


@pytest.mark.parametrize("entrada", ["ordenada", "inversa"])
def test_quick_sem_pior_caso_em_dados_ordenados(entrada):
    n = 2000
    v = list(range(n)) if entrada == "ordenada" else list(range(n, 0, -1))
    m = ContadorOrdenacao()
    quick_sort(v, ident, m)
    assert m.comparacoes < 3 * n * math.log2(n)               # longe de n²/2 = 2 000 000


def test_contador_tempo_preenchido():
    m = ContadorOrdenacao()
    merge_sort(aleatorios(200), ident, m)
    assert m.tempo_ms > 0


# ---- verificadores -------------------------------------------------------------------
def test_primeira_violacao():
    assert primeira_violacao([], ident) is None
    assert primeira_violacao([1], ident) is None
    assert primeira_violacao([1, 1, 2], ident) is None       # empate não é violação
    assert primeira_violacao([1, 3, 2, 0], ident) == 1


def test_diferencas():
    assert diferencas([1, 2, 3], [3, 2, 1], ident) == ([], [])
    assert diferencas([1, 2, 3], [1, 3], ident) == ([2], [])
    assert diferencas([1, 2], [1, 2, 2], ident) == ([], [2])   # duplicado
    assert diferencas([1, 2], [1, 9], ident) == ([2], [9])
    assert mesmo_multiconjunto([], [], ident)
    assert not mesmo_multiconjunto([1], [], ident)


# ---- critérios digitados -------------------------------------------------------------
def test_interpretar_campos():
    assert interpretar_campos(" Zona, seção ,horário") == ["zona", "secao", "horario"]


@pytest.mark.parametrize("ruim", ["", "zona,", "zonas", "zona,zona"])
def test_interpretar_campos_invalidos(ruim):
    with pytest.raises(ValueError):
        interpretar_campos(ruim)


def test_montar_chave_simples_e_composta():
    [r] = gerar_registros(1, seed=1)
    assert montar_chave(["zona"])(r) == r.zona
    assert montar_chave(["zona", "secao", "horario"])(r) == chave_auditoria(r)
