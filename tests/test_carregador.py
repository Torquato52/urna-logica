"""Carregador de cenários: os JSON do projeto e arquivos inválidos."""

import json

import pytest

from veridia.dados.carregador import (
    CenarioInvalidoError, carregar_custodia, carregar_mapa, carregar_registros, salvar_registros,
)
from veridia.dados.gerador import gerar_registros
from veridia.dominio.registro import StatusRegistro


def escrever(tmp_path, dados, nome="c.json"):
    p = tmp_path / nome
    p.write_text(json.dumps(dados), encoding="utf-8")
    return p


# ---- cenários do projeto -------------------------------------------------------
def test_registros_base():
    regs = carregar_registros()
    assert len(regs) == 16
    assert regs[0].id_registro == "VR-0007" and regs[0].ordem_original == 0
    assert regs[0].horario == "18:40:02" and regs[0].status is StatusRegistro.CONFERIDO


def test_custodia_padrao():
    c = carregar_custodia()
    assert [e.id for e in c.entrada] == ["E1", "E2", "E3", "E4", "E5", "E6"]
    assert c.alvo == ["E2", "E4", "E1", "E6"] and c.capacidade_pilha == 3


def test_mapa_veridia():
    m = carregar_mapa()
    g = m.grafo
    assert g.num_vertices() == 9 and g.num_arestas() == 12      # ≥ 8 e ≥ 10 (§7.1)
    assert (m.inicio, m.destino, m.energia_padrao) == ("A", "F", 20)
    assert g.vertice("D").pista == "AUT" and g.vertice("H").terminal_porta == "PV"
    assert g.aresta("C", "G").requer_pista == "SEQ"
    assert g.aresta("F", "H").requer_porta == "PV" and g.aresta("F", "H").custo == 4
    assert set(m.nomes) == {"AUT", "SEQ", "PV"}                  # glossário da história


def test_glossario_e_opcional(tmp_path):
    assert carregar_mapa(escrever(tmp_path, MAPA)).nomes == {}
    m = carregar_mapa(escrever(tmp_path, {**MAPA, "glossario": {"P": "planilha"}}))
    assert m.nomes == {"P": "planilha"}


def test_mapa_prototipo():
    m = carregar_mapa("mapa_prototipo.json")
    assert m.grafo.num_vertices() == 6 and m.grafo.num_arestas() == 7


# ---- registros: ida e volta e erros ----------------------------------------------
def test_salvar_e_carregar_ida_e_volta(tmp_path):
    regs = gerar_registros(30, seed=42)
    p = salvar_registros(regs, tmp_path / "gerados.json", "seed 42")
    assert carregar_registros(p) == regs


def test_registro_vazio(tmp_path):
    assert carregar_registros(escrever(tmp_path, {"registros": []})) == []


BASE = {"id_registro": "VR-1", "zona": 1, "secao": 2, "opcao": 3,
        "timestamp": "10:00:00", "status": "PENDENTE"}


@pytest.mark.parametrize("estrago, trecho", [
    ({"zona": "01"}, "zona: esperado int"),
    ({"zona": True}, "zona: esperado int, veio bool"),
    ({"secao": -1}, "secao: deve ser ≥ 0"),
    ({"timestamp": "25:00:00"}, "timestamp"),
    ({"status": "APROVADO"}, "status"),
    ({"opcao": None}, "opcao: campo obrigatório"),
])
def test_registro_invalido(tmp_path, estrago, trecho):
    p = escrever(tmp_path, {"registros": [{**BASE, **estrago}]})
    with pytest.raises(CenarioInvalidoError, match=trecho):
        carregar_registros(p)


def test_registro_id_duplicado(tmp_path):
    p = escrever(tmp_path, {"registros": [BASE, {**BASE, "zona": 9}]})
    with pytest.raises(CenarioInvalidoError, match="duplicado"):
        carregar_registros(p)


def test_status_minusculo_aceito(tmp_path):
    [r] = carregar_registros(escrever(tmp_path, {"registros": [{**BASE, "status": "conferido"}]}))
    assert r.status is StatusRegistro.CONFERIDO


def test_json_malformado(tmp_path):
    p = tmp_path / "ruim.json"
    p.write_text("{ isto não é json", encoding="utf-8")
    with pytest.raises(CenarioInvalidoError, match="malformado"):
        carregar_registros(p)


# ---- custódia: erros ---------------------------------------------------------------
CUST = {"entrada": [{"id": "E1"}, {"id": "E2"}], "alvo": ["E2"], "capacidade_pilha": 1}


@pytest.mark.parametrize("estrago, trecho", [
    ({"alvo": ["E9"]}, "não está na entrada"),
    ({"alvo": ["E1", "E1"]}, "repetido"),
    ({"entrada": [{"id": "E1"}, {"id": "E1"}]}, "duplicada"),
    ({"capacidade_pilha": -1}, "capacidade_pilha"),
])
def test_custodia_invalida(tmp_path, estrago, trecho):
    with pytest.raises(CenarioInvalidoError, match=trecho):
        carregar_custodia(escrever(tmp_path, {**CUST, **estrago}))


# ---- mapa: erros -----------------------------------------------------------------
MAPA = {
    "inicio": "A", "destino": "B", "energia_padrao": 5,
    "vertices": [{"id": "A", "nome": "a"}, {"id": "B", "nome": "b", "pista": "P"}],
    "arestas": [{"origem": "A", "destino": "B"}],
}


@pytest.mark.parametrize("estrago, trecho", [
    ({"destino": "Z"}, "destino: vértice inexistente"),
    ({"arestas": [{"origem": "A", "destino": "Z"}]}, "vértice inexistente Z"),
    ({"arestas": [{"origem": "A", "destino": "B"}, {"origem": "B", "destino": "A"}]}, "repetida"),
    ({"arestas": [{"origem": "A", "destino": "B", "requer_pista": "X"}]}, "pista 'X'"),
    ({"arestas": [{"origem": "A", "destino": "B", "requer_porta": "PV"}]}, "porta 'PV'"),
    ({"vertices": [{"id": "A", "nome": "a"}, {"id": "A", "nome": "b"}]}, "vértice repetido"),
    ({"nao_dirigido": False}, "não dirigidos"),
    ({"energia_padrao": -1}, "energia_padrao"),
    ({"glossario": {"X": "algo"}}, "glossario.X: não é pista nem porta"),
    ({"glossario": {"P": 3}}, "glossario.P: esperado str"),
    ({"glossario": ["P"]}, "glossario: esperado dict"),
])
def test_mapa_invalido(tmp_path, estrago, trecho):
    with pytest.raises(CenarioInvalidoError, match=trecho):
        carregar_mapa(escrever(tmp_path, {**MAPA, **estrago}))


def test_mapa_minimo_valido(tmp_path):
    m = carregar_mapa(escrever(tmp_path, {**MAPA, "arestas": [
        {"origem": "A", "destino": "B", "requer_pista": "P", "ativa": False}]}))
    a = m.grafo.aresta("A", "B")
    assert a.requer_pista == "P" and a.ativa is False and a.custo == 1
