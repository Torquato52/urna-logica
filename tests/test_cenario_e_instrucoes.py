"""--cenario (main.py → CLI → fases e Resolver) e tela de Instruções com o registro de IAG."""

import json

import pytest

import main
from veridia.dados.carregador import (CenarioInvalidoError, carregar_cenario, ler_json,
                                      tipo_cenario)
from veridia.dominio.progresso import Selo
from veridia.fases.fase3_mapa import ENERGIA_JOGO
from veridia.interface import cli
from veridia.interface.telas.instrucoes import linhas_uso_iag, tela_instrucoes
from veridia.interface.telas.resolver import tela_resolver
from veridia.relatorios.resultados import HistoricoResultados


def gravar(tmp_path, nome, dados):
    caminho = tmp_path / nome
    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    return str(caminho)


@pytest.fixture
def custodia_curta(tmp_path):
    dados = ler_json("custodia_padrao.json")
    dados["nome"] = "Custódia curta"
    dados["entrada"] = dados["entrada"][:3]                 # E1, E2, E3
    dados["alvo"] = ["E1", "E2"]
    return gravar(tmp_path, "custodia_curta.json", dados)


@pytest.fixture
def registros_curtos(tmp_path):
    dados = ler_json("registros_base.json")
    dados["registros"] = dados["registros"][:4]
    return gravar(tmp_path, "registros_curtos.json", dados)


# ---- detecção e validação do tipo ------------------------------------------------------
@pytest.mark.parametrize("arquivo, tipo", [
    ("registros_base.json", "registros"),
    ("custodia_padrao.json", "custodia"),
    ("mapa_veridia.json", "mapa"),
    ("mapa_prototipo.json", "mapa"),
])
def test_tipo_detectado_pelo_conteudo(arquivo, tipo):
    assert tipo_cenario(ler_json(arquivo)) == tipo
    t, cenario = carregar_cenario(arquivo)
    assert t == tipo and cenario


@pytest.mark.parametrize("dados", [[], {"qualquer": 1}, "texto"])
def test_json_que_nao_e_cenario(dados):
    with pytest.raises(CenarioInvalidoError, match="não parece um cenário"):
        tipo_cenario(dados)


def test_cenario_com_erro_de_conteudo_e_recusado(tmp_path):
    dados = ler_json("custodia_padrao.json")
    dados["alvo"] = ["E9"]                                   # não está na entrada
    with pytest.raises(CenarioInvalidoError):
        carregar_cenario(gravar(tmp_path, "ruim.json", dados))


# ---- main.py ---------------------------------------------------------------------------
def test_main_repassa_cenarios_validados(monkeypatch, custodia_curta):
    chamadas = []
    monkeypatch.setattr(cli, "executar", lambda **kw: chamadas.append(kw))
    main.main(["--cenario", "mapa_prototipo.json", "--cenario", custodia_curta, "--seed", "7"])
    assert chamadas == [{"seed": 7, "cenarios": {"mapa": "mapa_prototipo.json",
                                                  "custodia": custodia_curta}}]


def test_main_sem_cenario_mantem_o_oficial(monkeypatch):
    chamadas = []
    monkeypatch.setattr(cli, "executar", lambda **kw: chamadas.append(kw))
    main.main([])
    assert chamadas == [{"seed": None, "cenarios": None}]


@pytest.mark.parametrize("args, trecho", [
    (["--cenario", "nao_existe.json"], "arquivo não encontrado"),
    (["--cenario", "mapa_veridia.json", "--cenario", "mapa_prototipo.json"], "já foi passado"),
])
def test_main_recusa_cenario_invalido_antes_de_jogar(monkeypatch, capsys, args, trecho):
    monkeypatch.setattr(cli, "executar", lambda **kw: pytest.fail("o jogo não deveria começar"))
    with pytest.raises(SystemExit) as e:
        main.main(args)
    assert e.value.code == 2
    assert trecho in capsys.readouterr().err


def test_main_explica_json_invalido(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(cli, "executar", lambda **kw: pytest.fail("o jogo não deveria começar"))
    with pytest.raises(SystemExit):
        main.main(["--cenario", gravar(tmp_path, "x.json", {"qualquer": 1})])
    assert "não parece um cenário" in capsys.readouterr().err


# ---- fases com cenário personalizado ---------------------------------------------------
def test_fase1_usa_os_registros_do_cenario(registros_curtos):
    fase = cli.criar_fase(1, {"registros": registros_curtos})
    assert len(fase.original) == 4


def test_fase3_no_mapa_prototipo_pela_cli(roteiro):
    saida = []
    progresso = cli.executar(
        entrada=roteiro("1", "3", "mover B", "mover D", "mover F", "0"),
        saida=saida.append, cenarios={"mapa": "mapa_prototipo.json"})
    texto = "\n".join(saida)
    assert "Cenário personalizado em uso — Fase 3 e Resolver (mapa): mapa_prototipo.json" in texto
    assert progresso.tem(Selo.ROTA)


def test_fase3_personalizada_usa_a_energia_do_mapa():
    assert cli.criar_fase(3, {"mapa": "mapa_prototipo.json"}).energia == 10
    assert cli.criar_fase(3).energia == ENERGIA_JOGO              # oficial continua com 12


def test_fase2_com_custodia_personalizada(roteiro, custodia_curta):
    progresso = cli.executar(entrada=roteiro("1", "2", "aceitar", "aceitar", "0"),
                             saida=lambda _: None, cenarios={"custodia": custodia_curta})
    assert progresso.tem(Selo.CUSTODIA)


def test_fases_4_e_5_ignoram_o_mapa_personalizado():
    cen = {"mapa": "mapa_prototipo.json"}
    assert type(cli.criar_fase(4, cen)) is cli.FASES_DISPONIVEIS[4]
    assert type(cli.criar_fase(5, cen)) is cli.FASES_DISPONIVEIS[5]


def test_resolver_usa_mapa_e_custodia_personalizados(roteiro, tmp_path, custodia_curta):
    h, saida = HistoricoResultados(), []
    cen = {"mapa": "mapa_prototipo.json", "custodia": custodia_curta}
    tela_resolver(h, roteiro("1", "", "1", "n"), saida.append, pasta_saida=tmp_path, cenarios=cen)
    tela_resolver(h, roteiro("3", "1", "n"), saida.append, pasta_saida=tmp_path, cenarios=cen)
    texto = "\n".join(saida)
    assert "1. Protótipo (enunciado §7.1) (Fase 3)" in texto
    assert "3. Custódia curta (Fase 2)" in texto
    assert "Protótipo (enunciado §7.1) (energia 10)" in texto
    assert "solução com 2 ações" in texto                         # aceitar, aceitar


# ---- Instruções + registro de IAG ------------------------------------------------------
def test_instrucoes_mostram_o_registro_de_iag():
    saida = []
    tela_instrucoes(saida.append)
    texto = "\n".join(saida)
    assert "Registro de uso de IAG (RF12)" in texto
    assert "Benchmark de ordenação, busca e AVL" in texto
    assert "uso_iag.md" in texto


def test_registro_tem_o_minimo_de_cinco_interacoes():
    linhas = linhas_uso_iag()
    assert len(linhas) >= 5                                       # enunciado §14.4
    assert all(quando and objetivo for quando, objetivo in linhas)
    assert not any(q.startswith("Ferramenta") for q, _ in linhas)  # cabeçalho ignorado


def test_registro_ausente(tmp_path):
    saida = []
    tela_instrucoes(saida.append, tmp_path / "nao_existe.md")
    assert "Registro não encontrado" in "\n".join(saida)


def test_menu_instrucoes_pela_cli(roteiro):
    saida = []
    cli.executar(entrada=roteiro("3", "0"), saida=saida.append)
    assert "Registro de uso de IAG (RF12)" in "\n".join(saida)
