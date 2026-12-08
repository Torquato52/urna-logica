"""Regras R1–R7 do mapa e validador de trilha — enunciado §7.5 e §15 ("Regras do jogo")."""

import json

import pytest

from veridia.dados.carregador import carregar_mapa
from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.estado_mapa import EstadoMapa
from veridia.fases.fase3_mapa import ProblemaMapa
from veridia.solver.validador import validar_trilha


def mover(v): return Acao(T.MOVER, (v,))
ATIVAR = Acao(T.ATIVAR, ("PV",))


@pytest.fixture
def p():
    return ProblemaMapa.de_cenario(carregar_mapa(), energia=20)


def est(pos, pistas=(), portas=(), energia=20):
    return EstadoMapa(pos, frozenset(pistas), frozenset(portas), energia)


def test_estado_inicial(p):
    assert p.estado_inicial() == est("A")


def test_candidatas(p):
    assert [str(a) for a in p.candidatas(est("A"))] == ["MOVER B", "MOVER C"]
    assert "ATIVAR PV" in [str(a) for a in p.candidatas(est("H"))]


# ---- R1 a R4 --------------------------------------------------------------------------------
def test_r1_sem_conexao(p):
    v = p.validar(est("A"), mover("F"))
    assert not v.ok and "Não há conexão" in v.motivo
    assert "Não existe o local" in p.validar(est("A"), mover("Z")).motivo


def test_r1_conexao_interrompida(tmp_path):
    mapa = {"inicio": "A", "destino": "B", "energia_padrao": 5,
            "vertices": [{"id": "A", "nome": "a"}, {"id": "B", "nome": "b"}],
            "arestas": [{"origem": "A", "destino": "B", "ativa": False}]}
    arq = tmp_path / "m.json"
    arq.write_text(json.dumps(mapa), encoding="utf-8")
    q = ProblemaMapa.de_cenario(carregar_mapa(arq))
    assert "interrompida" in q.validar(q.estado_inicial(), mover("B")).motivo


def test_r2_pista_exigida(p):
    v = p.validar(est("C"), mover("G"))
    assert not v.ok and "exige a pista SEQ" in v.motivo
    assert p.validar(est("C", {"SEQ"}), mover("G")).ok


def test_r3_porta_trancada(p):
    v = p.validar(est("H", {"AUT"}), mover("F"))
    assert not v.ok and "porta PV" in v.motivo
    assert p.validar(est("H", {"AUT"}, {"PV"}), mover("F")).ok


def test_r4_energia_insuficiente(p):
    v = p.validar(est("H", {"AUT"}, {"PV"}, energia=3), mover("F"))   # H–F custa 4
    assert not v.ok and "Energia insuficiente" in v.motivo
    assert p.validar(est("H", {"AUT"}, {"PV"}, energia=4), mover("F")).ok


def test_r4_energia_desconta(p):
    assert p.resultado(est("B"), mover("D")).energia == 18


# ---- R5 e R6 ---------------------------------------------------------------------------------
def test_r5_coleta_pista_ao_entrar(p):
    s = p.resultado(est("B"), mover("D"))
    assert s.pistas == frozenset({"AUT"})
    s = p.resultado(s, mover("E"))
    assert s.pistas == frozenset({"AUT", "SEQ"})


def test_r6_ativar(p):
    assert "Não há terminal" in p.validar(est("A", {"AUT"}), ATIVAR).motivo
    assert "exige a pista AUT" in p.validar(est("H"), ATIVAR).motivo
    assert "já está ativa" in p.validar(est("H", {"AUT"}, {"PV"}), ATIVAR).motivo
    assert "Energia insuficiente" in p.validar(est("H", {"AUT"}, energia=0), ATIVAR).motivo
    assert "porta PV, não XX" in p.validar(est("H", {"AUT"}), Acao(T.ATIVAR, ("XX",))).motivo
    ok = est("H", {"AUT"}, energia=5)
    assert p.validar(ok, ATIVAR).ok and p.validar(ok, Acao(T.ATIVAR)).ok   # porta implícita
    assert p.resultado(ok, ATIVAR) == est("H", {"AUT"}, {"PV"}, energia=4)


def test_acao_estranha(p):
    assert not p.validar(est("A"), Acao(T.ORDENAR, ("merge",))).ok
    assert not p.validar(est("A"), Acao(T.MOVER)).ok


def test_minusculas(p):
    assert p.validar(est("A"), mover("b")).ok
    assert p.resultado(est("A"), mover("b")).posicao == "B"


# ---- R7 e os cenários de rejeição do enunciado §7.5 -------------------------------------------
def test_r7_objetivo(p):
    assert p.objetivo(est("F")) and not p.objetivo(est("H"))


def test_cenario_1_caminho_mais_curto_viola_pista(p):
    """A→C→G→F é o menor em conexões, mas C–G exige a pista de sequência."""
    v = validar_trilha(p, [mover("C"), mover("G"), mover("F")])
    assert not v.valida and v.passo_invalido == 1 and "SEQ" in v.motivo


def test_cenario_2_sem_autenticar_a_porta_nao_abre(p):
    """A→B→D→H→F: passa pela pista AUT mas não ativa o terminal → porta PV fechada."""
    v = validar_trilha(p, [mover("B"), mover("D"), mover("H"), mover("F")])
    assert not v.valida and v.passo_invalido == 3 and "porta PV" in v.motivo


def test_cenario_3_energia_acaba(p):
    q = ProblemaMapa.de_cenario(carregar_mapa(), energia=8)
    v = validar_trilha(q, [mover("B"), mover("D"), mover("H"), ATIVAR, mover("F")])
    assert not v.valida and v.passo_invalido == 4 and "Energia insuficiente" in v.motivo


def test_trilha_valida_mas_incompleta(p):
    v = validar_trilha(p, [mover("B")])
    assert not v.valida and v.passo_invalido is None and "não chega ao objetivo" in v.motivo


def test_trilha_valida(p):
    v = validar_trilha(p, [mover("B"), mover("D"), mover("H"), ATIVAR, mover("F")])
    assert v.valida and v.custo == 9 and v.estado_final.posicao == "F"


# ---- enunciado §8.2: "o estado que parece igual" -------------------------------------------------
def test_mesmo_vertice_pistas_diferentes_permitem_acoes_diferentes(p):
    com, sem = est("H", {"AUT"}), est("H")
    assert com.chave() != sem.chave()
    assert p.validar(com, ATIVAR).ok and not p.validar(sem, ATIVAR).ok
