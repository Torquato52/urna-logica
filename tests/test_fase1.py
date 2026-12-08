"""Fase 1 — regras do jogo (enunciado §15, linha "Regras do jogo") e integração com a CLI."""

import pytest

from veridia.algoritmos.chaves import chave_auditoria
from veridia.algoritmos.verificacao import primeira_violacao
from veridia.dominio.acao import Acao, TipoAcao as T
from veridia.dominio.progresso import Selo
from veridia.fases.fase1_arquivo import FaseArquivo
from veridia.interface import cli
from veridia.interface.telas.fase import interpretar_comando


def acao(tipo, *args):
    return Acao(tipo, tuple(args))


@pytest.fixture
def fase():
    return FaseArquivo()


def ids(fase):
    return [r.id_registro for r in fase.atual]


def test_comeca_embaralhado_e_reproduzivel(fase):
    assert primeira_violacao(fase.atual, chave_auditoria) is not None
    assert ids(FaseArquivo()) == ids(fase)
    outra = FaseArquivo(); outra.iniciar(seed=7)
    assert ids(outra) != ids(fase)


def test_fluxo_vencedor(fase):
    assert fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona,secao,horario")).aceita
    assert fase.tentar(acao(T.ORDENAR, "quick")).aceita
    fb = fase.tentar(acao(T.ENVIAR_LOTE))
    assert fb.aceita and fase.concluida() and fase.selo() is Selo.ORDEM


def test_ordenar_sem_criterio_recusado_e_nao_altera(fase):
    antes = ids(fase)
    fb = fase.tentar(acao(T.ORDENAR, "merge"))
    assert not fb.aceita and "critério" in fb.mensagem
    assert ids(fase) == antes and len(fase.historico) == 0


@pytest.mark.parametrize("args", [(), ("heap",), ("merge", "quick")])
def test_algoritmo_invalido(fase, args):
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona"))
    antes = ids(fase)
    assert not fase.tentar(acao(T.ORDENAR, *args)).aceita
    assert ids(fase) == antes


@pytest.mark.parametrize("texto", ["", "zonas", "zona,zona"])
def test_criterio_invalido_mantem_anterior(fase, texto):
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "secao"))
    args = (texto,) if texto else ()
    assert not fase.tentar(acao(T.ESCOLHER_CRITERIO, *args)).aceita
    assert fase.campos == ["secao"]


def test_enviar_desordenado_aponta_primeira_quebra(fase):
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona"))
    fase.tentar(acao(T.ORDENAR, "merge"))
    fb = fase.tentar(acao(T.ENVIAR_LOTE))
    i = primeira_violacao(fase.atual, chave_auditoria)
    assert not fb.aceita and not fase.concluida()
    assert f"posições {i + 1} e {i + 2}" in fb.mensagem and "Motivo:" in fb.mensagem
    assert fase.violacao == i


def test_passadas_estaveis_vencem(fase):
    for campo in ("horario", "secao", "zona"):
        fase.tentar(acao(T.ESCOLHER_CRITERIO, campo))
        fase.tentar(acao(T.ORDENAR, "merge"))
    assert fase.tentar(acao(T.ENVIAR_LOTE)).aceita


def test_desfazer_volta_ordenacoes_em_ordem_lifo(fase):
    v0 = ids(fase)
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona"))
    fase.tentar(acao(T.ORDENAR, "bubble"))
    v1 = ids(fase)
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "horario"))
    fase.tentar(acao(T.ORDENAR, "merge"))
    assert fase.desfazer().aceita and ids(fase) == v1
    assert fase.desfazer().aceita and ids(fase) == v0
    fb = fase.desfazer()
    assert not fb.aceita and ids(fase) == v0           # pilha vazia tratada


def test_reiniciar_volta_ao_inicio_com_mesma_seed(fase):
    v0 = ids(fase)
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona"))
    fase.tentar(acao(T.ORDENAR, "quick"))
    fase.reiniciar()
    assert ids(fase) == v0 and fase.campos is None and fase.historico.is_empty()


def test_comparar_nao_altera_vetor(fase):
    fase.tentar(acao(T.ESCOLHER_CRITERIO, "zona,secao,horario"))
    antes = ids(fase)
    fb = fase.tentar(acao(T.COMPARAR))
    assert fb.aceita and not fb.mudou_estado and ids(fase) == antes
    assert all(n in fb.mensagem for n in ("bubble", "merge", "quick"))


def test_acao_de_outra_fase_recusada(fase):
    assert not fase.tentar(acao(T.MOVER, "B")).aceita


def test_fonte_gerada():
    f = FaseArquivo(fonte="gerar", n=200)
    assert len(f.atual) == 200
    f.tentar(acao(T.ESCOLHER_CRITERIO, "zona,secao,horario"))
    f.tentar(acao(T.ORDENAR, "merge"))
    assert f.tentar(acao(T.ENVIAR_LOTE)).aceita


# ---- interpretação de comandos e CLI ----------------------------------------------------
def test_interpretar_comando():
    assert interpretar_comando("  ") is None
    assert interpretar_comando("AJUDA") == "ajuda"
    assert interpretar_comando("sair") == "voltar"
    assert interpretar_comando("ordenar Merge") == Acao(T.ORDENAR, ("Merge",))
    assert interpretar_comando("critério zona, secao") == Acao(T.ESCOLHER_CRITERIO, ("zona,", "secao"))
    with pytest.raises(ValueError):
        interpretar_comando("voar")


def test_criterio_com_espacos_apos_virgula(fase):
    fb = fase.tentar(interpretar_comando("criterio zona, secao, horario"))
    assert fb.aceita and fase.campos == ["zona", "secao", "horario"]


def roteiro(*linhas):
    """Simula o teclado; quando as linhas acabam, comporta-se como Ctrl+D (EOF)."""
    it = iter(linhas)

    def entrada(_prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None
    return entrada


def test_cli_partida_completa_concede_selo():
    saida = []
    progresso = cli.executar(
        entrada=roteiro("1", "1", "ajuda", "voar", "ordenar merge",
                        "criterio zona,secao,horario", "ordenar merge", "enviar", "0"),
        saida=saida.append,
    )
    texto = "\n".join(saida)
    assert progresso.tem(Selo.ORDEM)
    assert "comando desconhecido" in texto and "Defina um critério" in texto
    assert "Selo da Ordem conquistado" in texto


def test_cli_fase_em_construcao_e_fim_de_entrada():
    saida = []
    progresso = cli.executar(entrada=roteiro("1", "6", "9"), saida=saida.append)  # depois: EOF
    texto = "\n".join(saida)
    assert not progresso.selos
    assert "Fase inválida" in texto
    assert "Opção inválida" in texto
