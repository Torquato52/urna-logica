"""BFS, DFS iterativa e DFS recursiva — enunciado §7.2, §9, §15 ("Grafo", "BFS/DFS")."""

import pytest

from veridia.dados.carregador import carregar_mapa
from veridia.dominio.acao import ACEITA, Acao, TipoAcao, recusa
from veridia.estruturas.grafo import Aresta, Grafo, Vertice
from veridia.fases.fase2_triagem import FaseTriagem, ProblemaTriagem
from veridia.fases.fase3_mapa import ProblemaMapa
from veridia.solver.arvore_busca import caminho, exportar_mermaid, exportar_texto
from veridia.solver.busca import ALGORITMOS_BUSCA, bfs, dfs_iterativa, dfs_recursiva
from veridia.solver.validador import validar_trilha

TODOS = list(ALGORITMOS_BUSCA.items())


class ProblemaGrafo:
    """Problema mínimo: estado = vértice; objetivo = chegar em `destino`."""

    def __init__(self, vertices, arestas, inicio, destino):
        self.g = Grafo()
        for v in vertices:
            self.g.adicionar_vertice(Vertice(v, v))
        for u, w in arestas:
            self.g.adicionar_aresta(Aresta(u, w))
        self.inicio, self.destino = inicio, destino

    def estado_inicial(self): return self.inicio
    def candidatas(self, s): return [Acao(TipoAcao.MOVER, (a.outro_lado(s),)) for a in self.g.vizinhos(s)]
    def validar(self, s, a): return ACEITA if self.g.aresta(s, a.args[0]) else recusa("sem aresta")
    def resultado(self, s, a): return a.args[0]
    def custo(self, s, a): return 1
    def objetivo(self, s): return s == self.destino
    def chave(self, s): return s


# Protótipo do enunciado §7.1: A–B, A–C, B–D, C–D, C–E, D–F, E–F
PROTOTIPO = ("ABCDEF", [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("C", "E"),
                        ("D", "F"), ("E", "F")])


def prototipo(destino="F"):
    return ProblemaGrafo(*PROTOTIPO, "A", destino)


# ---- ordem de visita conhecida -------------------------------------------------------------
def test_bfs_ordem_e_caminho_no_prototipo():
    r = bfs(prototipo())
    assert r.ordem_visita == ["A", "B", "C", "D", "E", "F"]
    assert [n.estado for n in r.caminho] == ["A", "B", "D", "F"]
    assert r.num_acoes == 3


@pytest.mark.parametrize("dfs", [dfs_iterativa, dfs_recursiva])
def test_dfs_ordem_e_caminho_no_prototipo(dfs):
    r = dfs(prototipo())
    assert r.ordem_visita == ["A", "B", "D", "C", "E", "F"]
    assert [n.estado for n in r.caminho] == ["A", "B", "D", "C", "E", "F"]


def test_objetivo_no_inicio():
    for _, f in TODOS:
        r = f(prototipo(destino="A"))
        assert r.encontrou and r.num_acoes == 0 and r.expandidos == 1


@pytest.mark.parametrize("nome, f", TODOS)
def test_destino_inalcancavel_e_vertice_isolado(nome, f):
    p = ProblemaGrafo("ABCX", [("A", "B"), ("B", "C"), ("C", "A")], "A", "X")   # ciclo + isolado
    r = f(p)
    assert not r.encontrou and r.caminho == []
    assert sorted(r.ordem_visita) == ["A", "B", "C"]          # termina apesar do ciclo
    assert r.estados_distintos == 3


@pytest.mark.parametrize("nome, f", TODOS)
def test_estados_repetidos_nao_sao_expandidos(nome, f):
    """RF08: cada estado é expandido no máximo uma vez, mesmo com muitos ciclos."""
    vs = "ABCDEFGH"
    arestas = [(u, w) for i, u in enumerate(vs) for w in vs[i + 1:]]      # grafo completo
    r = f(ProblemaGrafo(vs, arestas, "A", "H"))
    assert len(r.ordem_visita) == len(set(r.ordem_visita))
    assert r.repetidos_descartados > 0


def test_dfs_iterativa_e_recursiva_visitam_na_mesma_ordem():
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=20)
    a, b = dfs_iterativa(p), dfs_recursiva(p)
    assert a.ordem_visita == b.ordem_visita and a.acoes == b.acoes


def test_limite_de_profundidade_da_dfs():
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=20)
    r = dfs_recursiva(p, limite_profundidade=3)
    assert not r.encontrou and r.cortes_profundidade > 0
    assert all(n.profundidade <= 3 for n in r.nos_gerados if n.ordem_visita is not None)


def test_limite_de_expansoes():
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=20)
    for _, f in TODOS:
        r = f(p, limite_expansoes=10)
        assert r.interrompido and r.expandidos == 10 and not r.encontrou


# ---- mapa de Verídia: a tabela do ARQUITETURA.md §7 (Fase 3) --------------------------------
def acoes_txt(r):
    return [str(a) for a in r.acoes]


CURTO = ["MOVER B", "MOVER D", "MOVER H", "ATIVAR PV", "MOVER F"]
BARATO = ["MOVER C", "MOVER E", "MOVER D", "MOVER H", "ATIVAR PV", "MOVER G", "MOVER F"]


def test_energia_20_bfs_menos_acoes_mas_nao_menor_custo():
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=20)
    r = bfs(p)
    assert acoes_txt(r) == CURTO and r.custo == 9
    assert validar_trilha(p, [Acao(TipoAcao.MOVER, (x[-1],)) if x.startswith("MOVER")
                              else Acao(TipoAcao.ATIVAR, ("PV",)) for x in BARATO]).custo == 8


def test_energia_20_dfs_vaga():
    r = dfs_iterativa(ProblemaMapa.de_cenario(carregar_mapa(), energia=20))
    assert r.encontrou and r.num_acoes == 19 and r.custo == 20
    assert r.expandidos > bfs(ProblemaMapa.de_cenario(carregar_mapa(), energia=20)).expandidos


@pytest.mark.parametrize("nome, f", TODOS)
def test_energia_8_so_o_caminho_barato(nome, f):
    r = f(ProblemaMapa.de_cenario(carregar_mapa(), energia=8))
    assert acoes_txt(r) == BARATO and r.custo == 8


@pytest.mark.parametrize("nome, f", TODOS)
def test_energia_7_sem_solucao(nome, f):
    r = f(ProblemaMapa.de_cenario(carregar_mapa(), energia=7))
    assert not r.encontrou and r.expandidos == r.estados_distintos


@pytest.mark.parametrize("nome, f", TODOS)
@pytest.mark.parametrize("energia", [20, 9, 8])
def test_solucao_do_solver_passa_no_validador(nome, f, energia):
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=energia)
    r = f(p)
    v = validar_trilha(p, r.acoes)
    assert v.valida and v.custo == r.custo


def test_bfs_minimo_de_acoes_no_prototipo_do_mapa():
    m = carregar_mapa("mapa_prototipo.json")
    r = bfs(ProblemaMapa.de_cenario(m))
    assert acoes_txt(r) == ["MOVER B", "MOVER D", "MOVER F"]


# ---- o mesmo solver resolve a Fase 2 ---------------------------------------------------------
@pytest.mark.parametrize("nome, f", TODOS)
def test_solver_resolve_custodia(nome, f):
    p = ProblemaTriagem(FaseTriagem().cenario)
    r = f(p)
    assert r.encontrou and validar_trilha(p, r.acoes).valida
    if nome == "bfs":
        assert r.num_acoes == 7


# ---- árvore de busca ---------------------------------------------------------------------------
def test_arvore_de_busca_coerente():
    p = ProblemaMapa.de_cenario(carregar_mapa(), energia=8)
    r = bfs(p)
    raiz = r.nos_gerados[0]
    assert raiz.pai is None and raiz.profundidade == 0
    for n in r.nos_gerados[1:]:
        assert n.pai is not None and n.profundidade == n.pai.profundidade + 1
        assert n.custo_acumulado == n.pai.custo_acumulado + p.custo(n.pai.estado, n.acao)
    assert r.caminho[0] is raiz and caminho(r.caminho[-1]) == r.caminho
    expandidos = [n for n in r.nos_gerados if n.ordem_visita is not None]
    assert sorted(n.ordem_visita for n in expandidos) == list(range(r.expandidos))


def test_exportacoes_da_arvore():
    r = bfs(prototipo())
    txt = exportar_texto(r.nos_gerados, destacar=r.caminho)
    assert txt.splitlines()[0].startswith("★ A")
    assert "[MOVER B]" in txt and "#0" in txt
    md = exportar_mermaid(r.nos_gerados, destacar=r.caminho)
    assert md.startswith("flowchart TD") and '-->|"MOVER B"|' in md
    assert exportar_texto([]) == "(árvore vazia)"


def test_resumo_legivel():
    r = bfs(ProblemaMapa.de_cenario(carregar_mapa(), energia=7))
    assert "nenhuma solução" in r.resumo()
    r = bfs(prototipo())
    assert "3 ações" in r.resumo() and "AVL" in r.resumo()
