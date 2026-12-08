"""Grafo — casos do enunciado §15 que dependem só da estrutura.

(Destino inalcançável e caminhos alternativos via busca entram em test_busca.py.)
"""

import pytest

from veridia.estruturas.grafo import Aresta, Grafo, Vertice


def grafo(vertices, arestas):
    g = Grafo()
    for v in vertices:
        g.adicionar_vertice(Vertice(v, v))
    for u, w in arestas:
        g.adicionar_aresta(Aresta(u, w))
    return g


def ids_vizinhos(g, v):
    return [a.outro_lado(v) for a in g.vizinhos(v)]


def test_vertice_isolado():
    g = grafo("ABX", [("A", "B")])
    assert g.vizinhos("X") == []


def test_nao_dirigido_dois_sentidos():
    g = grafo("AB", [("A", "B")])
    assert ids_vizinhos(g, "A") == ["B"] and ids_vizinhos(g, "B") == ["A"]
    assert g.aresta("A", "B") is g.aresta("B", "A")
    assert g.num_arestas() == 1


def test_vizinhos_em_ordem_de_id():
    g = grafo("ADCB", [("A", "D"), ("A", "B"), ("A", "C")])
    assert ids_vizinhos(g, "A") == ["B", "C", "D"]


def test_ciclo():
    g = grafo("ABC", [("A", "B"), ("B", "C"), ("C", "A")])
    assert all(len(g.vizinhos(v)) == 2 for v in "ABC")


def test_aresta_repetida_rejeitada_nos_dois_sentidos():
    g = grafo("AB", [("A", "B")])
    with pytest.raises(ValueError):
        g.adicionar_aresta(Aresta("A", "B"))
    with pytest.raises(ValueError):
        g.adicionar_aresta(Aresta("B", "A"))
    assert g.num_arestas() == 1 and len(g.vizinhos("A")) == 1


def test_vertice_repetido_rejeitado():
    g = grafo("A", [])
    with pytest.raises(ValueError):
        g.adicionar_vertice(Vertice("A", "outro"))


def test_aresta_para_vertice_inexistente():
    g = grafo("A", [])
    with pytest.raises(ValueError):
        g.adicionar_aresta(Aresta("A", "Z"))
    assert g.vizinhos("A") == []


def test_laco_e_custo_negativo_rejeitados():
    g = grafo("AB", [])
    with pytest.raises(ValueError):
        g.adicionar_aresta(Aresta("A", "A"))
    with pytest.raises(ValueError):
        g.adicionar_aresta(Aresta("A", "B", custo=-1))


def test_aresta_inexistente_e_none():
    g = grafo("ABC", [("A", "B")])
    assert g.aresta("A", "C") is None
    assert g.aresta("Z", "A") is None


def test_vizinhos_devolve_copia():
    g = grafo("AB", [("A", "B")])
    g.vizinhos("A").clear()
    assert len(g.vizinhos("A")) == 1


def test_outro_lado_de_vertice_estranho():
    with pytest.raises(ValueError):
        Aresta("A", "B").outro_lado("C")
