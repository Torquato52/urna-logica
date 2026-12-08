"""Fase 5 — Auditoria Final e relatório de encerramento (enunciado §9, §15 "Integração")."""

import pytest

from veridia.algoritmos.chaves import chave_auditoria
from veridia.algoritmos.verificacao import primeira_violacao
from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.progresso import Selo
from veridia.fases.fase5_auditoria import FaseAuditoria, entrada_soluvel
from veridia.interface import cli
from veridia.relatorios import auditoria
from veridia.solver.busca import bfs
from veridia.fases.fase2_triagem import ProblemaTriagem


def a(tipo, *args):
    return Acao(tipo, tuple(args))


@pytest.fixture
def fase(tmp_path):
    return FaseAuditoria(pasta_saida=tmp_path)


def ate_custodia(fase, lote="Z03", alg="merge"):
    assert fase.tentar(a(T.LOTE, lote)).aceita
    assert fase.tentar(a(T.ORDENAR, alg)).aceita


# ---- etapas e ordem -----------------------------------------------------------------------
def test_lotes_e_etapa_inicial(fase):
    assert fase.lotes == ["Z01", "Z02", "Z03"] and fase.etapa == "lote"


@pytest.mark.parametrize("acao, trecho", [
    (a(T.ORDENAR, "merge"), "etapa é 'Lote'"),
    (a(T.ACEITAR), "etapa é 'Lote'"),
    (a(T.MOVER, "B"), "etapa é 'Lote'"),
    (a(T.RELATORIO), "etapa é 'Lote'"),
    (a(T.RESOLVER), "Não há o que resolver"),
    (a(T.LOTE, "Z99"), "Lote desconhecido"),
    (a(T.LOTE), "Use: lote"),
    (a(T.COMPARAR), "não existe nesta fase"),
])
def test_acoes_fora_de_ordem_recusadas(fase, acao, trecho):
    fb = fase.tentar(acao)
    assert not fb.aceita and trecho in fb.mensagem and fase.etapa == "lote"


def test_lote_por_numero_e_troca_antes_de_ordenar(fase):
    assert fase.tentar(a(T.LOTE, "1")).aceita and fase.lote == "Z01"
    assert fase.tentar(a(T.LOTE, "z02")).aceita and fase.lote == "Z02"
    fase.tentar(a(T.ORDENAR, "bubble"))
    assert not fase.tentar(a(T.LOTE, "Z03")).aceita              # depois de ordenar, não


def test_lote_chega_embaralhado_e_e_ordenado(fase):
    fase.tentar(a(T.LOTE, "Z03"))
    assert primeira_violacao(fase.lote_original, chave_auditoria) is not None
    assert not fase.tentar(a(T.ORDENAR, "heap")).aceita
    fase.tentar(a(T.ORDENAR, "quick"))
    assert primeira_violacao(fase.lote_ordenado, chave_auditoria) is None


def test_alvo_da_custodia_vem_do_lote_ordenado(fase):
    ate_custodia(fase)
    esperado = auditoria.alvo_da_custodia(fase.lote_ordenado, 4)
    assert list(fase.triagem.problema.alvo) == esperado
    assert esperado == ["VR-0073", "VR-0031", "VR-0097", "VR-0007"]


def test_entrada_da_custodia_sempre_soluvel(fase):
    ate_custodia(fase)
    for seed in range(20):
        cen, usada = entrada_soluvel(fase.lote_ordenado, list(fase.triagem.problema.alvo), 1, seed)
        assert bfs(ProblemaTriagem(cen)).encontrou and usada >= seed


# ---- jogo manual e solver ------------------------------------------------------------------
def jogar_custodia_manual(fase):
    """Usa a BFS só para descobrir uma solução e então a digita como um jogador faria."""
    for acao in bfs(fase.triagem.problema).acoes:
        fb = fase.tentar(acao)
        assert fb.aceita


def test_partida_manual_completa(fase):
    ate_custodia(fase, "Z01", "quick")
    jogar_custodia_manual(fase)
    assert fase.etapa == "mapa" and fase.modo_custodia == "manual"
    for p in ["B", "D", "H"]:
        fase.tentar(a(T.MOVER, p))
    fase.tentar(a(T.ATIVAR))
    fb = fase.tentar(a(T.MOVER, "F"))
    assert fb.aceita and fase.etapa == "relatorio" and fase.modo_mapa == "manual"
    fb = fase.tentar(a(T.RELATORIO))
    assert fb.aceita and fase.concluida() and fase.selo() is Selo.VERIFICACAO
    assert "VEREDITO: CONSISTENTE" in fb.mensagem
    assert fase.relatorio.caminho == ["A", "B", "D", "H", "[PV]", "F"]
    assert fase.arquivo_relatorio.exists()


@pytest.mark.parametrize("alg", ["bfs", "dfs", "dfs-rec"])
def test_partida_com_solver(fase, alg):
    ate_custodia(fase)
    assert fase.tentar(a(T.RESOLVER, alg)).aceita and fase.etapa == "mapa"
    assert fase.tentar(a(T.RESOLVER, alg)).aceita and fase.etapa == "relatorio"
    assert fase.tentar(a(T.RELATORIO)).aceita
    rel = fase.relatorio
    assert rel.consistente and rel.modo_mapa.startswith("solver")
    assert rel.estados_explorados == fase.busca_mapa.expandidos


def test_resolver_argumento_invalido(fase):
    ate_custodia(fase)
    assert not fase.tentar(a(T.RESOLVER, "astar")).aceita and fase.etapa == "custodia"


def test_desfazer_delega(fase):
    assert not fase.desfazer().aceita
    ate_custodia(fase)
    acao = bfs(fase.triagem.problema).acoes[0]
    fase.tentar(acao)
    assert fase.desfazer().aceita and fase.triagem.historico.is_empty()


def test_reiniciar_volta_ao_lote(fase):
    ate_custodia(fase)
    fase.reiniciar()
    assert fase.etapa == "lote" and fase.lote is None


def test_mapa_sem_energia_solver_avisa(tmp_path):
    f = FaseAuditoria(energia=7, pasta_saida=tmp_path)
    ate_custodia(f)
    f.tentar(a(T.RESOLVER))
    fb = f.tentar(a(T.RESOLVER))
    assert not fb.aceita and "não encontrou rota" in fb.mensagem and f.etapa == "mapa"


# ---- relatório: revalida tudo e detecta inconsistências ----------------------------------------
def dados_validos(fase):
    ate_custodia(fase)
    fase.tentar(a(T.RESOLVER))
    fase.tentar(a(T.RESOLVER))
    return dict(
        lote=fase.lote, seed=fase.seed, original=fase.lote_original, ordenado=fase.lote_ordenado,
        algoritmo_ordenacao="Merge Sort", comparacoes=1, movimentacoes=1, max_alvo=4,
        problema_custodia=fase.triagem.problema, acoes_custodia=fase.triagem.acoes_feitas(),
        modo_custodia="teste", problema_mapa=fase.mapa.problema, acoes_mapa=fase.mapa.acoes_feitas(),
        modo_mapa="teste", cenarios=auditoria.CENARIOS_COMPARACAO[:1])


def test_relatorio_consistente(fase):
    rel = auditoria.gerar_relatorio(**dados_validos(fase))
    assert rel.consistente and not rel.motivos


def test_relatorio_detecta_lote_fora_de_ordem(fase):
    d = dados_validos(fase)
    d["ordenado"] = list(reversed(d["ordenado"]))
    rel = auditoria.gerar_relatorio(**d)
    assert not rel.consistente and not rel.ordem_ok
    assert "INCONSISTENTE" in auditoria.formatar(rel)


def test_relatorio_detecta_registro_perdido(fase):
    d = dados_validos(fase)
    d["ordenado"] = d["ordenado"][:-1]
    rel = auditoria.gerar_relatorio(**d)
    assert not rel.integridade_ok and any("perdidos" in m for m in rel.motivos)


def test_relatorio_detecta_trilha_que_viola_regras(fase):
    d = dados_validos(fase)
    d["acoes_mapa"] = [a(T.MOVER, "C"), a(T.MOVER, "G"), a(T.MOVER, "F")]   # §7.5
    rel = auditoria.gerar_relatorio(**d)
    assert not rel.mapa_ok and any("SEQ" in m for m in rel.motivos)


def test_relatorio_detecta_custodia_incompleta(fase):
    d = dados_validos(fase)
    d["acoes_custodia"] = d["acoes_custodia"][:-1]
    rel = auditoria.gerar_relatorio(**d)
    assert not rel.custodia_ok and any("custódia" in m for m in rel.motivos)


def test_relatorio_detecta_alvo_que_nao_bate_com_o_lote(fase):
    d = dados_validos(fase)
    d["max_alvo"] = 2                       # o lote ordenado exigiria só 2 evidências
    rel = auditoria.gerar_relatorio(**d)
    assert not rel.custodia_ok and any("exige" in m for m in rel.motivos)


def test_comparacao_ordenada_por_cenario_e_expandidos():
    linhas = auditoria.comparar_buscas()
    chaves = [(l["ordem"], l["expandidos"]) for l in linhas]
    assert chaves == sorted(chaves) and len(linhas) == 9
    bfs20 = next(l for l in linhas if l["cenario"] == "Verídia, energia 20" and l["algoritmo"] == "BFS")
    assert (bfs20["acoes"], bfs20["custo"]) == (5, 9)


# ---- CLI: o jogo inteiro e a abertura do Cofre ----------------------------------------------------
def test_jogo_completo_abre_o_cofre(tmp_path, monkeypatch, roteiro):
    from veridia.fases.fase4_cofre import FaseCofre
    monkeypatch.setattr(auditoria, "PASTA_SAIDA", tmp_path)
    f4 = FaseCofre()
    linhas4 = []
    while f4.etapa == "pares":
        p = f4.pares[f4.i_par]
        r = "igual" if p["s"].chave() == p["t"].chave() else "diferente"
        linhas4.append(r); f4.tentar(Acao(T(r)))
    while f4.etapa == "indexar":
        t, rot = f4._gabarito(f4.sequencia[f4.i_chave])
        args = ("repetida",) if t == "repetida" else ("nova", rot)
        linhas4.append("prever " + " ".join(args)); f4.tentar(Acao(T.PREVER, args))
    saida = []
    progresso = cli.executar(entrada=roteiro(
        "1", "1", "criterio zona,secao,horario", "ordenar merge", "enviar",
        "1", "2", "guardar", "aceitar", "arquivar", "aceitar", "retirar", "arquivar", "aceitar",
        "1", "3", "mover B", "mover D", "mover H", "ativar", "mover F",
        "1", "4", *linhas4, "abrir",
        "1", "5", "lote 3", "ordenar merge", "resolver", "resolver dfs", "relatorio", "0",
    ), saida=saida.append)
    texto = "\n".join(saida)
    assert progresso.cofre_aberto()
    assert "O COFRE DE VERIFICAÇÃO SE ABRE" in texto
    assert (tmp_path / "relatorio_auditoria_Z03.txt").exists()
