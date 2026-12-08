"""Estruturas de dados de implementação própria (ARQUITETURA.md §5).

Não usar collections.deque, heapq, queue nem sorted()/list.sort() aqui.
"""


class EstruturaVaziaError(Exception):
    """Remoção/consulta em estrutura vazia (§5.1). As fases convertem em Validacao."""
