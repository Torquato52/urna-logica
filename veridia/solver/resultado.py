"""Resultado e métricas de uma execução do solver (RF10, enunciado §15.1)."""

from __future__ import annotations

from dataclasses import dataclass, field

from veridia.dominio.acao import Acao
from veridia.solver.arvore_busca import NoBusca


@dataclass
class ResultadoBusca:
    algoritmo: str
    encontrou: bool = False
    caminho: list[NoBusca] = field(default_factory=list)   # raiz → objetivo
    ordem_visita: list[str] = field(default_factory=list)  # rótulos na ordem de expansão
    nos_gerados: list[NoBusca] = field(default_factory=list)  # = árvore de busca
    expandidos: int = 0
    repetidos_descartados: int = 0
    cortes_profundidade: int = 0
    fronteira_max: int = 0
    estados_distintos: int = 0
    altura_avl: int = 0
    rotacoes_avl: int = 0
    tempo_ms: float = 0.0
    interrompido: bool = False   # parou por limite de expansões
    sequencia_chaves: list = field(default_factory=list)  # BFS: chaves na ordem em que tentaram entrar na AVL

    @property
    def acoes(self) -> list[Acao]:
        return [n.acao for n in self.caminho[1:]]

    @property
    def num_acoes(self) -> int:
        return max(len(self.caminho) - 1, 0)

    @property
    def custo(self) -> int:
        return self.caminho[-1].custo_acumulado if self.caminho else 0

    def resumo(self) -> str:
        if self.encontrou:
            r = (f"{self.algoritmo}: solução com {self.num_acoes} ações, custo {self.custo}: "
                 f"{' → '.join(str(a) for a in self.acoes)}")
        else:
            r = f"{self.algoritmo}: nenhuma solução" + (" (interrompido)" if self.interrompido else "")
        return (r + f"\n  expandidos {self.expandidos} · gerados {len(self.nos_gerados)} · "
                f"repetidos descartados {self.repetidos_descartados} · fronteira máx. {self.fronteira_max}"
                f"\n  AVL: {self.estados_distintos} estados, altura {self.altura_avl}, "
                f"{self.rotacoes_avl} rotações · tempo {self.tempo_ms:.3f} ms")
