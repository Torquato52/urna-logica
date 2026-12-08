"""Árvore de busca: cada nó é um estado, cada aresta é a ação que o gerou.

A coleção de `NoBusca` gerados por uma execução É a árvore de busca
(enunciado §9.2): basta seguir os ponteiros `pai`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from veridia.dominio.acao import Acao
from veridia.estruturas.pilha import Pilha


@dataclass(slots=True, eq=False)
class NoBusca:
    estado: Any
    acao: Acao | None = None
    pai: NoBusca | None = None
    profundidade: int = 0
    custo_acumulado: int = 0
    ordem_visita: int | None = None   # preenchido quando o nó é expandido (0, 1, 2, …)


def caminho(no: NoBusca) -> list[NoBusca]:
    """Da raiz até `no`: sobe pelos ponteiros pai empilhando e desempilha (inverte)."""
    pilha: Pilha[NoBusca] = Pilha()
    atual: NoBusca | None = no
    while atual is not None:
        pilha.push(atual)
        atual = atual.pai
    resultado = []
    while not pilha.is_empty():
        resultado.append(pilha.pop())
    return resultado


def _filhos(nos: list[NoBusca]) -> dict[int, list[NoBusca]]:
    filhos: dict[int, list[NoBusca]] = {}
    for n in nos:
        if n.pai is not None:
            filhos.setdefault(id(n.pai), []).append(n)
    return filhos


def exportar_texto(nos: list[NoBusca], rotulo: Callable[[Any], str] = str,
                   destacar: list[NoBusca] | None = None, limite: int = 200) -> str:
    """Árvore indentada. Nós do caminho em `destacar` recebem ★; nós nunca
    expandidos (ficaram na fronteira ou eram repetidos) recebem ·."""
    if not nos:
        return "(árvore vazia)"
    filhos = _filhos(nos)
    no_caminho = {id(n) for n in (destacar or [])}
    linhas: list[str] = []

    def visitar(n: NoBusca, prefixo: str, ultimo: bool, raiz: bool) -> None:
        if len(linhas) >= limite:
            return
        marca = "★ " if id(n) in no_caminho else ("· " if n.ordem_visita is None else "")
        acao = "" if n.acao is None else f"[{n.acao}] "
        ordem = "" if n.ordem_visita is None else f"  #{n.ordem_visita}"
        ramo = "" if raiz else ("└── " if ultimo else "├── ")
        linhas.append(f"{prefixo}{ramo}{marca}{acao}{rotulo(n.estado)}{ordem}")
        fs = filhos.get(id(n), [])
        novo_prefixo = prefixo + ("" if raiz else ("    " if ultimo else "│   "))
        for i, f in enumerate(fs):
            visitar(f, novo_prefixo, i == len(fs) - 1, False)

    visitar(nos[0], "", True, True)
    if len(linhas) >= limite:
        linhas.append(f"… (árvore cortada em {limite} linhas de {len(nos)} nós)")
    return "\n".join(linhas)


def exportar_mermaid(nos: list[NoBusca], rotulo: Callable[[Any], str] = str,
                     destacar: list[NoBusca] | None = None) -> str:
    """Diagrama Mermaid (flowchart) para o relatório; caminho em destaque."""
    ids = {id(n): f"n{i}" for i, n in enumerate(nos)}
    linhas = ["flowchart TD"]
    for n in nos:
        texto = rotulo(n.estado).replace('"', "'")
        linhas.append(f'    {ids[id(n)]}["{texto}"]')
    for n in nos:
        if n.pai is not None and id(n.pai) in ids:
            linhas.append(f'    {ids[id(n.pai)]} -->|"{n.acao}"| {ids[id(n)]}')
    for n in destacar or []:
        if id(n) in ids:
            linhas.append(f"    style {ids[id(n)]} stroke-width:3px")
    return "\n".join(linhas)
