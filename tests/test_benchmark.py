"""Benchmark (enunciado §15.1): roda em modo rápido numa pasta temporária."""

import csv

import pytest

from veridia.algoritmos.verificacao import primeira_violacao
from veridia.relatorios import benchmark as b


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def resultado(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("bench")
    return b.main(["--rapido", "--silencioso", "--saida", str(pasta)])


def test_arquivos_gerados(resultado):
    for caminho in resultado["arquivos"].values():
        assert caminho.exists() and caminho.stat().st_size > 0


def test_ordenacao_cobre_algoritmos_tamanhos_e_entradas(resultado):
    linhas = ler(resultado["arquivos"]["ordenacao"])
    combinacoes = {(l["algoritmo"], l["n"], l["entrada"]) for l in linhas}
    assert len(combinacoes) == 3 * 2 * 4 == len(linhas)


def test_contagens_coerentes_com_a_teoria(resultado):
    por = {(l["algoritmo"], l["n"], l["entrada"]): l for l in resultado["ordenacao"]}
    # Bubble em entrada ordenada: uma passada, n−1 comparações, nada movido
    assert por[("bubble", 500, "ordenada")]["comparacoes"] == 499
    assert por[("bubble", 500, "ordenada")]["movimentacoes"] == 0
    # Bubble aleatório ≈ n²/2 comparações; Merge ≤ n·log2 n
    assert por[("bubble", 500, "aleatoria")]["comp_por_n2"] > 0.4
    assert por[("merge", 500, "aleatoria")]["comp_por_nlog2n"] <= 1.0


def test_busca_e_avl(resultado):
    busca = ler(resultado["arquivos"]["busca"])
    assert len(busca) == 6 * 3
    sem = [l for l in busca if "sem solução" in l["cenario"]]
    assert all(l["encontrou"] == "False" for l in sem)
    for l in ler(resultado["arquivos"]["avl"]):
        assert float(l["altura"]) <= float(l["limite_1_44_log2"]) + 1e-9


def test_ambiente_registrado(resultado):
    amb = resultado["ambiente"]
    assert amb["seed"] == 42 and amb["repeticoes"] == 2 and amb["python"]
    texto = resultado["arquivos"]["resumo"].read_text(encoding="utf-8")
    assert "## Ordenação" in texto and "## Busca" in texto and "## AVL" in texto


def test_entradas_de_ordenacao():
    v, k = b.entrada_ordenacao(200, "ordenada", 1)
    assert primeira_violacao(v, k) is None
    v, k = b.entrada_ordenacao(200, "inversa", 1)
    assert primeira_violacao(v[::-1], k) is None
    v, k = b.entrada_ordenacao(200, "repetidos", 1)
    assert len({k(r) for r in v}) <= 5
    with pytest.raises(ValueError):
        b.entrada_ordenacao(10, "outra", 1)


def test_mediana():
    assert b.mediana([3, 1, 2]) == 2
    assert b.mediana([4, 1, 3, 2]) == 2.5
    with pytest.raises(ValueError):
        b.mediana([])


@pytest.mark.parametrize("args", [["--tamanhos", "0"], ["--tamanhos", "a,b"], ["--reps", "0"]])
def test_argumentos_invalidos(args):
    with pytest.raises(SystemExit):
        b.main(args + ["--silencioso"])
