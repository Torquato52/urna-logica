"""Fase 2 — Central de Triagem: regras (enunciado §6.4, §15 "Regras do jogo") e CLI."""

import json
import random
from collections import deque  # só no oráculo de teste, nunca no código do jogo

import pytest

from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.progresso import Selo
from veridia.fases.fase2_triagem import (
    ACOES_TRIAGEM, EstadoTriagem, FaseTriagem, ProblemaTriagem, pode_aceitar, pode_arquivar,
    pode_guardar, pode_retirar, posicao_no_arquivo,
)
from veridia.interface import cli

ALVO = ("E2", "E4", "E1", "E6")


@pytest.fixture
def fase():
    return FaseTriagem()


def jogar(fase, *comandos):
    """Executa comandos 'aceitar', 'guardar E1' etc.; devolve o último Feedback."""
    fb = None
    for c in comandos:
        verbo, *args = c.split()
        fb = fase.tentar(Acao(T(verbo), tuple(args)))
    return fb


# ============================================================================ regras puras
class TestRegras:
    def test_aceitar(self):
        assert pode_aceitar("E2", 0, ALVO).ok
        v = pode_aceitar("E1", 0, ALVO)
        assert not v.ok and "próximo esperado é E2" in v.motivo
        assert not pode_aceitar(None, 0, ALVO).ok                      # fila vazia
        assert "completa" in pode_aceitar("E9", 4, ALVO).motivo        # custódia cheia

    def test_guardar(self):
        assert pode_guardar("E1", 0, 3).ok
        assert pode_guardar("E1", 2, 3).ok
        assert "cheia (3/3)" in pode_guardar("E1", 3, 3).motivo
        assert not pode_guardar(None, 0, 3).ok
        assert not pode_guardar("E1", 0, 0).ok                         # capacidade zero

    def test_retirar(self):
        assert pode_retirar("E2", 0, ALVO).ok
        assert "topo da pilha é E1" in pode_retirar("E1", 0, ALVO).motivo
        assert "vazia" in pode_retirar(None, 0, ALVO).motivo
        assert not pode_retirar("E1", 4, ALVO).ok

    def test_arquivar(self):
        assert pode_arquivar("E3", ALVO).ok
        assert "faz parte da sequência" in pode_arquivar("E1", ALVO).motivo
        assert not pode_arquivar(None, ALVO).ok

    def test_posicao_no_arquivo(self):
        assert posicao_no_arquivo((), "E5") == 0
        assert posicao_no_arquivo(("E3", "E7"), "E5") == 1               # meio
        assert posicao_no_arquivo(("E3", "E7"), "E1") == 0
        assert posicao_no_arquivo(("E3", "E7"), "E9") == 2


# ============================================================================ fase jogável
def test_estado_inicial(fase):
    s = fase.snapshot()
    assert s == EstadoTriagem(("E1", "E2", "E3", "E4", "E5", "E6"), (), (), ())
    assert not fase.concluida()


def test_partida_vencedora(fase):
    fb = jogar(fase, "guardar", "aceitar", "arquivar", "aceitar",
               "retirar", "arquivar", "aceitar")
    assert fb.aceita and fase.concluida() and fase.selo() is Selo.CUSTODIA
    assert fase.snapshot().custodia == ALVO
    assert fase.snapshot().arquivo == ("E3", "E5")


@pytest.mark.parametrize("comando", ["aceitar", "retirar", "arquivar"])
def test_jogada_invalida_nao_altera_nada(fase, comando):
    antes = fase.snapshot()
    fb = jogar(fase, comando)                       # E1 na frente: nenhuma dessas vale
    assert not fb.aceita and fb.mensagem
    assert fase.snapshot() == antes and fase.historico.is_empty()


def test_pilha_cheia_recusa(fase):
    assert jogar(fase, "guardar", "guardar", "guardar").aceita
    fb = jogar(fase, "guardar")
    assert not fb.aceita and "cheia" in fb.mensagem
    assert len(fase.pilha) == 3


def test_lifo_item_enterrado_nao_sai(fase):
    """E1 guardada, depois E2 por cima: E1 não pode sair antes de E2."""
    jogar(fase, "guardar", "guardar")
    assert fase.snapshot().topo == "E2"
    assert jogar(fase, "retirar").aceita            # E2 é o próximo: sai
    fb = jogar(fase, "retirar")                     # agora topo E1, mas esperado E4
    assert not fb.aceita and "topo da pilha é E1" in fb.mensagem


def test_nomear_evidencia(fase):
    assert not jogar(fase, "guardar E2").aceita     # a frente é E1
    assert jogar(fase, "guardar e1").aceita          # aceita minúscula
    assert not jogar(fase, "aceitar E2 E3").aceita


def test_desfazer_cada_tipo_de_acao(fase):
    jogar(fase, "guardar", "aceitar", "arquivar", "aceitar", "retirar")
    estados = []
    s = fase.snapshot()
    while not fase.historico.is_empty():
        estados.append(s)
        assert fase.desfazer().aceita
        s = fase.snapshot()
    assert s == fase.problema.estado_inicial()
    assert not fase.desfazer().aceita               # histórico vazio tratado


def test_desfazer_arquivamento():
    """Desfazer um arquivamento devolve a evidência para a frente da fila."""
    fase = FaseTriagem()
    jogar(fase, "guardar", "aceitar", "arquivar")   # arquivo: E3
    jogar(fase, "aceitar", "retirar", "arquivar")   # arquivo: E3, E5
    assert fase.snapshot().arquivo == ("E3", "E5")
    fase.desfazer()
    assert fase.snapshot().arquivo == ("E3",) and fase.snapshot().frente == "E5"


def test_insercao_no_meio_do_arquivo(tmp_path):
    cen = {"entrada": [{"id": "E9"}, {"id": "E1"}, {"id": "E5"}, {"id": "E2"}],
           "alvo": ["E2"], "capacidade_pilha": 1}
    p = tmp_path / "c.json"
    p.write_text(json.dumps(cen), encoding="utf-8")
    fase = FaseTriagem(str(p))
    jogar(fase, "arquivar", "arquivar", "arquivar")
    assert fase.snapshot().arquivo == ("E1", "E5", "E9")        # E5 entrou no meio
    fase.desfazer()
    assert fase.snapshot().arquivo == ("E1", "E9")              # removido do meio
    assert fase.snapshot().fila == ("E5", "E2")


def test_dica_quando_nao_ha_saida(fase):
    """E1, E2, E3 na pilha (cheia) e E4 na frente: nada é válido → sugere desfazer."""
    fb = jogar(fase, "guardar", "guardar", "guardar")
    assert "Nenhuma jogada válida" in fb.mensagem
    assert "Nenhuma jogada válida" in jogar(fase, "aceitar").mensagem


def test_reiniciar(fase):
    jogar(fase, "guardar", "aceitar")
    fase.reiniciar()
    assert fase.snapshot() == fase.problema.estado_inicial() and fase.historico.is_empty()


def test_acao_de_outra_fase(fase):
    assert not fase.tentar(Acao(T.ORDENAR, ("merge",))).aceita


# ============================================================================ motor único
def test_manual_e_problema_concordam_em_passeio_aleatorio():
    """Em 300 passos aleatórios (com desfazer), a fase mutável e o Problema imutável
    aceitam/recusam as mesmas ações e chegam ao mesmo estado."""
    rng = random.Random(2042)
    fase = FaseTriagem()
    prob = fase.problema
    for _ in range(300):
        s = fase.snapshot()
        if rng.random() < 0.2:
            fase.desfazer()
            continue
        a = Acao(rng.choice(ACOES_TRIAGEM))
        fb = fase.tentar(a)
        assert fb.aceita == prob.validar(s, a).ok
        esperado = prob.resultado(s, a) if fb.aceita else s
        assert fase.snapshot() == esperado
        if fase.concluida():
            fase.reiniciar()


def test_problema_tem_solucao_e_nao_ha_sequencia_fixa():
    """Oráculo de teste (BFS com deque/set): o enigma é solúvel a partir das regras.
    O solver de verdade (Fila/AVL próprias) entra em test_busca.py."""
    prob = ProblemaTriagem(FaseTriagem().cenario)
    ini = prob.estado_inicial()
    pai = {ini: None}
    q = deque([ini])
    fim = None
    while q:
        s = q.popleft()
        if prob.objetivo(s):
            fim = s
            break
        for a in prob.candidatas(s):
            if prob.validar(s, a).ok:
                t = prob.resultado(s, a)
                if t not in pai:
                    pai[t] = (s, a)
                    q.append(t)
    assert fim is not None
    passos = 0
    while pai[fim] is not None:
        fim, _ = pai[fim]
        passos += 1
    assert passos == 7          # 6 evidências saem da fila + 1 retirada da pilha


def test_chave_distingue_estados():
    a = EstadoTriagem(("E3",), ("E1",), ("E2",), ())
    b = EstadoTriagem(("E3",), (), ("E2", "E1"), ())
    assert a.chave() != b.chave()
    assert a.chave() == EstadoTriagem(("E3",), ("E1",), ("E2",), ()).chave()


# ============================================================================ CLI
def roteiro(*linhas):
    it = iter(linhas)

    def entrada(_prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None
    return entrada


def test_cli_partida_fase2():
    saida = []
    progresso = cli.executar(
        entrada=roteiro("1", "2", "aceitar", "guardar", "aceitar", "arquivar", "aceitar",
                        "desfazer", "aceitar", "retirar", "arquivar", "aceitar", "0"),
        saida=saida.append,
    )
    texto = "\n".join(saida)
    assert progresso.tem(Selo.CUSTODIA)
    assert "próximo esperado é E2" in texto and "Desfeito: aceitar E4" in texto
    assert "Selo da Custódia conquistado" in texto
