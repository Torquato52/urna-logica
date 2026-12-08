"""Fase 3 jogável — enunciado §7.4 (mecânicas) e §15 ("Regras do jogo", "Integração")."""

import pytest

from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.progresso import Selo
from veridia.fases.fase3_mapa import FaseMapa
from veridia.interface import cli
from veridia.solver.busca import ALGORITMOS_BUSCA
from veridia.solver.validador import validar_trilha


def mover(v): return Acao(T.MOVER, (v,))
ATIVAR = Acao(T.ATIVAR)


def jogar(fase, *passos):
    fb = None
    for p in passos:
        fb = fase.tentar(ATIVAR if p == "ativar" else mover(p))
    return fb


@pytest.fixture
def fase():
    return FaseMapa()


def test_inicio(fase):
    assert fase.estado.posicao == "A" and fase.estado.energia == 12
    assert fase.historico.is_empty() and not fase.concluida()


def test_movimento_valido_e_pista(fase):
    fb = jogar(fase, "C", "E")
    assert fb.aceita and "Pista coletada: SEQ" in fb.mensagem
    assert fase.estado.pistas == {"SEQ"} and fase.estado.energia == 10


@pytest.mark.parametrize("passos, trecho", [
    (["F"], "Não há conexão"),
    (["C", "G"], "exige a pista SEQ"),
    (["B", "D", "H", "F"], "porta PV ainda não foi ativada"),
    (["ativar"], "Não há terminal"),
])
def test_jogada_invalida_nao_altera(fase, passos, trecho):
    jogar(fase, *passos[:-1])
    antes, n = fase.estado, len(fase.historico)
    fb = jogar(fase, passos[-1])
    assert not fb.aceita and trecho in fb.mensagem
    assert fase.estado == antes and len(fase.historico) == n


def test_energia_insuficiente_e_sem_saida():
    f = FaseMapa(energia=3)
    fb = jogar(f, "B", "D")            # 1 + 2 = 3 → energia 0
    assert fb.aceita and "Nenhum movimento possível" in fb.mensagem
    fb = jogar(f, "H")
    assert not fb.aceita and "Energia insuficiente" in fb.mensagem


def test_desfazer_devolve_energia_e_pista(fase):
    jogar(fase, "C", "E")
    assert fase.desfazer().aceita
    assert fase.estado.posicao == "C" and fase.estado.pistas == frozenset() and fase.estado.energia == 11
    fase.desfazer()
    assert not fase.desfazer().aceita                          # pilha vazia tratada


def test_aviso_de_estado_ja_explorado(fase):
    """Voltar a A sem nada novo: mesmo (posição, pistas, portas) com menos energia."""
    fb = jogar(fase, "B", "A")
    assert "já esteve em A" in fb.mensagem
    fase.desfazer(); fase.desfazer()
    fb = jogar(fase, "B")                                      # mesmo estado de antes do desfazer
    assert "já esteve em B" in fb.mensagem


def test_vitoria_compara_com_bfs(fase):
    fb = jogar(fase, "C", "E", "D", "H", "ativar", "G", "F")
    assert fb.aceita and fase.concluida() and fase.selo() is Selo.ROTA
    assert "7 ações, 8 h de plantão gastas" in fb.mensagem and "BFS acha uma rota com 5 ações" in fb.mensagem
    assert not jogar(fase, "G").aceita                          # depois de concluir


def test_reiniciar(fase):
    jogar(fase, "B", "D")
    fase.reiniciar()
    assert fase.estado == fase.problema.estado_inicial() and fase.historico.is_empty()


def test_saidas_mostram_bloqueios(fase):
    jogar(fase, "C")
    saidas = {str(a): v for a, v in fase.estado_visivel().estruturas["saidas"]}
    assert saidas["MOVER E"].ok and not saidas["MOVER G"].ok


@pytest.mark.parametrize("nome", list(ALGORITMOS_BUSCA))
def test_integracao_manual_e_solver_mesmas_regras(nome):
    """Jogar manualmente e resolver com o solver: ambos aceitos pelo mesmo validador."""
    f = FaseMapa()
    jogar(f, "B", "D", "H", "ativar", "F")
    assert f.concluida()
    manual = validar_trilha(f.problema, f.acoes_feitas())
    solver = ALGORITMOS_BUSCA[nome](f.problema)
    assert manual.valida and validar_trilha(f.problema, solver.acoes).valida


def test_cli_fase3(roteiro):
    saida = []
    progresso = cli.executar(
        entrada=roteiro("1", "3", "mover F", "mapa", "mover B", "mover D", "mover H",
                        "ativar", "mover F", "0"),
        saida=saida.append)
    texto = "\n".join(saida)
    assert progresso.tem(Selo.ROTA)
    assert "Mapa (9 locais, 12 conexões)" in texto and "★ A" in texto
    assert "Selo da Rota conquistado" in texto
