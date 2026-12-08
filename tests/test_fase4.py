"""Fase 4 — O Cofre dos Estados (enunciado §8; §15 "Estados e AVL")."""

import pytest

from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.progresso import Selo
from veridia.estruturas.avl import AVL
from veridia.fases.fase4_cofre import FaseCofre
from veridia.interface import cli


def resposta_certa_par(fase):
    par = fase.pares[fase.i_par]
    return T.IGUAL if par["s"].chave() == par["t"].chave() else T.DIFERENTE


def previsao_certa(fase):
    tipo, rot = fase._gabarito(fase.sequencia[fase.i_chave])
    return ("repetida",) if tipo == "repetida" else ("nova", rot)


def passar_pares(fase):
    while fase.etapa == "pares":
        assert fase.tentar(Acao(resposta_certa_par(fase))).aceita


def passar_indexacao(fase):
    while fase.etapa == "indexar":
        assert fase.tentar(Acao(T.PREVER, previsao_certa(fase))).aceita


@pytest.fixture
def fase():
    return FaseCofre()


# ---- preparação ---------------------------------------------------------------------------
def test_pares_contem_o_enigma_do_enunciado(fase):
    """§8.2: mesmo vértice, um com a pista e outro sem."""
    p = fase.pares[0]
    assert p["s"].posicao == p["t"].posicao and p["s"].pistas != p["t"].pistas
    assert p["s"].chave() != p["t"].chave()


def test_pares_tem_igual_e_diferente(fase):
    iguais = [p["s"].chave() == p["t"].chave() for p in fase.pares]
    assert True in iguais and False in iguais


def test_sequencia_tem_repetida_e_rotacao(fase):
    a = AVL()
    repetidas = sum(not a.inserir(k) for k in fase.sequencia)
    assert repetidas >= 1 and a.metricas.total_rotacoes >= 1
    assert len(fase.sequencia) >= 7


def test_reproduzivel_por_seed():
    a, b = FaseCofre(), FaseCofre()
    assert [p["texto_t"] for p in a.pares] == [p["texto_t"] for p in b.pares]
    c = FaseCofre(); c.iniciar(seed=7)
    assert [p["texto_t"] for p in c.pares] != [p["texto_t"] for p in a.pares]


# ---- etapa 1 ------------------------------------------------------------------------------
def test_resposta_errada_conta_erro_e_explica(fase):
    certa = resposta_certa_par(fase)
    errada = T.IGUAL if certa is T.DIFERENTE else T.DIFERENTE
    fb = fase.tentar(Acao(errada))
    assert fb.aceita and fb.mensagem.startswith("Não.") and fase.erros == 1 and fase.i_par == 1


def test_comando_fora_de_etapa(fase):
    fb = fase.tentar(Acao(T.ABRIR))
    assert not fb.aceita and "etapa 'pares'" in fb.mensagem
    assert not fase.tentar(Acao(T.MOVER, ("B",))).aceita


# ---- etapa 2 ------------------------------------------------------------------------------
def test_previsao_correta_insere_no_cofre(fase):
    passar_pares(fase)
    fb = fase.tentar(Acao(T.PREVER, previsao_certa(fase)))
    assert fb.aceita and len(fase.avl) == 1 and fase.i_chave == 1


@pytest.mark.parametrize("args", [(), ("talvez",), ("nova",), ("nova", "XY"), ("repetida", "LL")])
def test_previsao_mal_formada(fase, args):
    passar_pares(fase)
    fb = fase.tentar(Acao(T.PREVER, args))
    assert not fb.aceita and "prever" in fb.mensagem and len(fase.avl) == 0


def test_erro_da_dica_e_segundo_erro_revela(fase):
    passar_pares(fase)
    certa = previsao_certa(fase)
    errada = ("nova", "LL") if certa != ("nova", "LL") else ("nova", "RR")
    fb = fase.tentar(Acao(T.PREVER, errada))
    assert not fb.aceita and "Caminho de inserção" in fb.mensagem and len(fase.avl) == 0
    fb = fase.tentar(Acao(T.PREVER, errada))
    assert fb.aceita and "A resposta era" in fb.mensagem and len(fase.avl) == 1


def test_gabarito_nao_altera_a_avl(fase):
    passar_pares(fase)
    antes = fase.avl.snapshot_texto()
    fase._gabarito(fase.sequencia[0])
    assert fase.avl.snapshot_texto() == antes and len(fase.avl) == 0


def test_repetida_nao_e_reinserida(fase):
    passar_pares(fase)
    passar_indexacao(fase)
    distintas = len(set(fase.sequencia))
    assert len(fase.avl) == distintas < len(fase.sequencia)


# ---- etapa 3 ------------------------------------------------------------------------------
def test_prova_e_abertura(fase):
    passar_pares(fase)
    passar_indexacao(fase)
    assert fase.etapa == "prova"
    com, sem = fase.prova["com"], fase.prova["sem"]
    assert com.expandidos == com.estados_distintos          # cada estado expandido 1 vez
    assert sem.expandidos > 10 * com.expandidos             # sem o cofre, explode
    fb = fase.tentar(Acao(T.ABRIR))
    assert fb.aceita and fase.concluida() and fase.selo() is Selo.MEMORIA
    assert not fase.tentar(Acao(T.ABRIR)).aceita


def test_desfazer_explica(fase):
    assert not fase.desfazer().aceita


def test_cli_fase4(roteiro):
    f = FaseCofre()
    linhas = []
    for p in f.pares:
        linhas.append("igual" if p["s"].chave() == p["t"].chave() else "diferente")
    passar_pares(f)
    while f.etapa == "indexar":
        prev = previsao_certa(f)
        linhas.append("prever " + " ".join(prev))
        f.tentar(Acao(T.PREVER, prev))
    saida = []
    progresso = cli.executar(entrada=roteiro("1", "4", *linhas, "abrir", "0"), saida=saida.append)
    texto = "\n".join(saida)
    assert progresso.tem(Selo.MEMORIA)
    assert "Cofre (AVL)" in texto and "o cofre evitou" in texto
