"""Testes da camada Web (Sessao, serializar, endpoints de Solver/Resultados e prompts contextuais)."""

from veridia.fases.fase4_cofre import FaseCofre
from veridia.interface import cli
from veridia.interface.telas.fase import prompt_contextual
from veridia.relatorios import auditoria
from veridia.web import servidor


def test_estaticos_existem_e_nao_estao_vazios():
    for nome in ("index.html", "style.css", "app.js"):
        arq = servidor.ESTATICOS / nome
        assert arq.is_file() and arq.stat().st_size > 500


def test_fase1_pelo_navegador_ate_o_selo(tmp_path):
    s = servidor.Sessao(seed=42, pasta_saida=tmp_path)
    est = s.abrir_fase(1)["fase"]["estruturas"]
    assert len(est["registros"]) == 16 and est["criterio"] is None
    s.comando("criterio zona,secao,horario")
    est2 = s.comando("ordenar merge")["fase"]["estruturas"]
    assert est2["ultima_ordenacao"]["comparacoes"] > 0
    fim = s.comando("enviar")
    assert fim["selo_conquistado"] == "Selo da Ordem" and fim["fase"]["concluida"] is True


def test_fase2_jogada_invalida_tem_motivo_e_nao_altera_estruturas(tmp_path):
    s = servidor.Sessao(seed=42, pasta_saida=tmp_path)
    antes = s.abrir_fase(2)["fase"]["estruturas"]
    r = s.comando("retirar")                      # pilha começa vazia
    assert r["feedback"]["aceita"] is False and r["feedback"]["mensagem"]
    depois = r["fase"]["estruturas"]
    assert depois["fila"] == antes["fila"] and depois["pilha_topo_base"] == []


def test_fase3_serializa_metadados_do_mapa(tmp_path):
    s = servidor.Sessao(seed=42, pasta_saida=tmp_path)
    est = s.abrir_fase(3)["fase"]["estruturas"]
    assert est["inicio"] == "A" and est["destino"] == "F"
    assert est["custo_ativacao"] == 1
    assert est["estado"] == {"posicao": "A", "pistas": [], "portas": [], "energia": est["energia_inicial"]}
    assert "AUT" in est["nomes"] and "PV" in est["nomes"]


def test_fase4_serializa_fator_de_balanceamento_na_avl(tmp_path):
    s = servidor.Sessao(seed=2042, pasta_saida=tmp_path)
    s.abrir_fase(4)
    f4: FaseCofre = s.fase
    while f4.etapa == "pares":
        p = f4.pares[f4.i_par]
        s.comando("igual" if p["s"].chave() == p["t"].chave() else "diferente")
    # Faz duas inserções na AVL para verificar serialização de altura e fb
    for _ in range(2):
        tp, rot = f4._gabarito(f4.sequencia[f4.i_chave])
        r = s.comando("prever repetida" if tp == "repetida" else f"prever nova {rot}")
    raiz = r["fase"]["estruturas"]["arvore_nos"]
    assert raiz is not None and "fb" in raiz and "altura" in raiz
    assert raiz["fb"] in (-1, 0, 1)


def test_fase5_pelo_navegador_com_solver_ate_o_relatorio(tmp_path, monkeypatch):
    monkeypatch.setattr(auditoria, "PASTA_SAIDA", tmp_path)
    s = servidor.Sessao(seed=42, pasta_saida=tmp_path)
    s.abrir_fase(5)
    s.comando("lote 1")
    s.comando("ordenar merge")
    est_cust = s.comando("resolver bfs")
    assert est_cust["fase"]["estruturas"]["etapa"] == "mapa"
    s.comando("resolver bfs")
    fim = s.comando("relatorio")
    assert "VEREDITO: CONSISTENTE" in fim["fase"]["estruturas"]["relatorio_texto"]


def test_solver_e_resultados_pela_sessao_web(tmp_path):
    s = servidor.Sessao(seed=42, pasta_saida=tmp_path)
    op = s.opcoes_solver()
    assert len(op["problemas"]) == 3
    res = s.resolver("2", "todos", None)  # mapa protótipo: BFS, DFS, DFS-rec
    assert len(res["execucoes"]) == 3
    assert res["execucoes"][0]["encontrou"] is True
    tab = s.resultados()
    assert len(tab["linhas"]) == 3
    assert (tmp_path / "resultados.csv").is_file()


def test_prompts_contextuais_cli():
    for n in range(1, 6):
        f = cli.criar_fase(n)
        p = prompt_contextual(f)
        assert f"Fase {n}" in p and p.endswith("]> ")
