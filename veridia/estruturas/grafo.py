"""Grafo não dirigido por lista de adjacência (mapa da Fase 3).

Escolha justificada em ARQUITETURA.md §5: o mapa é esparso (12 arestas em
81 pares possíveis) → lista de adjacência usa O(V+E) de memória e percorre os
vizinhos de v em O(grau(v)); uma matriz usaria O(V²).

Não dirigido: cada aresta é guardada nas listas dos DOIS extremos (o mesmo
objeto `Aresta`). As listas são mantidas em ordem crescente de id do vizinho,
para que BFS/DFS explorem sempre na mesma ordem (testes reproduzíveis).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Vertice:
    id: str
    nome: str
    descricao: str = ""
    pista: str | None = None           # pista coletada ao entrar (R5)
    terminal_porta: str | None = None  # porta que pode ser ativada aqui (R6)


@dataclass(frozen=True, slots=True)
class Aresta:
    origem: str
    destino: str
    custo: int = 1
    requer_pista: str | None = None  # R2
    requer_porta: str | None = None  # R3
    ativa: bool = True               # R1 (conexão interrompida = False)

    def outro_lado(self, v: str) -> str:
        """Extremo oposto a v (a aresta é não dirigida)."""
        if v == self.origem:
            return self.destino
        if v == self.destino:
            return self.origem
        raise ValueError(f"{v} não é extremo da aresta {self.origem}–{self.destino}")


class Grafo:
    def __init__(self) -> None:
        self._vertices: dict[str, Vertice] = {}
        self._adj: dict[str, list[Aresta]] = {}
        self._num_arestas = 0

    def adicionar_vertice(self, v: Vertice) -> None:
        """Id repetido → ValueError."""
        if v.id in self._vertices:
            raise ValueError(f"vértice repetido: {v.id}")
        self._vertices[v.id] = v
        self._adj[v.id] = []

    def adicionar_aresta(self, a: Aresta) -> None:
        """Adiciona nas listas dos dois extremos, mantendo a ordem por vizinho.

        Erros (ValueError): extremo inexistente, laço (u–u), aresta repetida
        (u–v já existe em qualquer sentido), custo < 0.
        """
        for x in (a.origem, a.destino):
            if x not in self._vertices:
                raise ValueError(f"aresta {a.origem}–{a.destino}: vértice inexistente {x}")
        if a.origem == a.destino:
            raise ValueError(f"laço não permitido: {a.origem}–{a.destino}")
        if a.custo < 0:
            raise ValueError(f"custo negativo na aresta {a.origem}–{a.destino}")
        if self.aresta(a.origem, a.destino) is not None:
            raise ValueError(f"aresta repetida: {a.origem}–{a.destino}")
        self._inserir_ordenado(a.origem, a)
        self._inserir_ordenado(a.destino, a)
        self._num_arestas += 1

    def _inserir_ordenado(self, v: str, a: Aresta) -> None:
        """Inserção por varredura linear: O(grau(v)); graus são pequenos."""
        lista = self._adj[v]
        viz = a.outro_lado(v)
        i = 0
        while i < len(lista) and lista[i].outro_lado(v) < viz:
            i += 1
        lista.insert(i, a)

    def vertice(self, vid: str) -> Vertice:
        """Vértice pelo id. Inexistente → KeyError."""
        return self._vertices[vid]

    def tem_vertice(self, vid: str) -> bool:
        return vid in self._vertices

    def vertices(self) -> list[Vertice]:
        return list(self._vertices.values())

    def vizinhos(self, vid: str) -> list[Aresta]:
        """Arestas incidentes em vid, em ordem crescente do id do vizinho.

        Inclui arestas inativas: quem decide se pode passar é a regra R1
        (assim o jogo consegue dizer "conexão interrompida" em vez de "não existe").
        Devolve uma cópia — quem chama não consegue corromper o grafo.
        """
        return list(self._adj[vid])

    def aresta(self, u: str, v: str) -> Aresta | None:
        """Aresta u–v (qualquer sentido) ou None. O(grau(u))."""
        for a in self._adj.get(u, ()):
            if a.outro_lado(u) == v:
                return a
        return None

    def num_vertices(self) -> int:
        return len(self._vertices)

    def num_arestas(self) -> int:
        return self._num_arestas
