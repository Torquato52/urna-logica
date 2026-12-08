"""Menus 'Resolver' e 'Resultados' (RF01, RF07, RF10; enunciado §9.3)."""

from veridia.interface import cli
from veridia.interface.telas.resolver import tela_resolver, tela_resultados
from veridia.relatorios.resultados import HistoricoResultados
from veridia.solver.busca import bfs, dfs_iterativa
from veridia.fases.fase3_mapa import ProblemaMapa
from veridia.dados.carregador import carregar_mapa


def test_resolver_compara_tres_e_salva_arvores(tmp_path, roteiro):
    h = HistoricoResultados()
    saida = []
    tela_resolver(h, roteiro("1", "8", "4", "s"), saida.append, pasta_saida=tmp_path)
    texto = "\n".join(saida)
    assert len(h.linhas) == 3
    assert all(l["custo"] == 8 and l["acoes"] == 7 for l in h.linhas)
    assert "MOVER C → MOVER E" in texto and "★ A|-|-|8" in texto
    for alg in ("bfs", "dfs", "dfs-rec"):
        assert (tmp_path / f"arvore_{alg}.txt").exists() and (tmp_path / f"arvore_{alg}.mmd").exists()


def test_resolver_custodia(tmp_path, roteiro):
    h = HistoricoResultados()
    tela_resolver(h, roteiro("3", "1", "n"), lambda _: None, pasta_saida=tmp_path)
    assert h.linhas[0]["problema"] == "Custódia (Fase 2)" and h.linhas[0]["acoes"] == 7


def test_resolver_sem_solucao(tmp_path, roteiro):
    h = HistoricoResultados()
    saida = []
    tela_resolver(h, roteiro("1", "7", "1", "n"), saida.append, pasta_saida=tmp_path)
    assert h.linhas[0]["encontrou"] is False and "nenhuma solução" in "\n".join(saida)


def test_resolver_entradas_invalidas(tmp_path, roteiro):
    h = HistoricoResultados()
    saida = []
    tela_resolver(h, roteiro("9"), saida.append, pasta_saida=tmp_path)
    tela_resolver(h, roteiro("1", "abc"), saida.append, pasta_saida=tmp_path)
    tela_resolver(h, roteiro("0"), saida.append, pasta_saida=tmp_path)
    assert not h.linhas and "Opção inválida" in "\n".join(saida)


def test_resultados_ordenados_com_merge_e_csv(tmp_path):
    h = HistoricoResultados()
    p = ProblemaMapa.de_cenario(carregar_mapa(), 20)
    h.registrar_busca("mapa", dfs_iterativa(p))      # 105 expandidos
    h.registrar_busca("mapa", bfs(p))                # 53 expandidos
    h.registrar_busca("aaa", bfs(p))
    ordem = [(l["problema"], l["expandidos"]) for l in h.ordenadas()]
    assert ordem == [("aaa", 53), ("mapa", 53), ("mapa", 105)]
    csv = h.salvar_csv(tmp_path / "r.csv").read_text(encoding="utf-8").splitlines()
    assert csv[0].startswith("problema,algoritmo") and len(csv) == 4


def test_resultados_vazio():
    saida = []
    tela_resultados(HistoricoResultados(), None, saida.append)
    assert "Nenhuma execução" in saida[0]


def test_menu_principal_resolver(monkeypatch, tmp_path, roteiro):
    import veridia.interface.telas.resolver as r
    monkeypatch.setattr(r, "PASTA_SAIDA", tmp_path)
    monkeypatch.setattr(r.tela_resolver, "__defaults__", (tmp_path, None))   # (pasta_saida, cenarios)
    monkeypatch.setattr("veridia.relatorios.resultados.PASTA_SAIDA", tmp_path)
    saida = []
    cli.executar(entrada=roteiro("2", "2", "", "1", "n", "4", "0"), saida=saida.append)
    texto = "\n".join(saida)
    assert "Mapa protótipo" in texto and "solução com 3 ações" in texto
    assert (tmp_path / "resultados.csv").exists()
