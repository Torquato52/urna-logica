"""Teste de fumaça do esqueleto: tudo importa e os cenários batem com a arquitetura.

Os testes de cada módulo (ARQUITETURA.md §9) entram em arquivos próprios.
"""

import importlib
import pkgutil

import veridia
from veridia.dados.carregador import ler_json
from veridia.dominio.estado_mapa import EstadoMapa


def test_todos_os_modulos_importam():
    for m in pkgutil.walk_packages(veridia.__path__, "veridia."):
        importlib.import_module(m.name)


def test_mapa_final_atende_requisitos_minimos():
    mapa = ler_json("mapa_veridia.json")
    ids = {v["id"] for v in mapa["vertices"]}
    assert len(ids) >= 8 and len(mapa["arestas"]) >= 10          # enunciado §7.1
    for a in mapa["arestas"]:
        assert a["origem"] in ids and a["destino"] in ids


def test_registros_base_tem_ids_unicos():
    regs = ler_json("registros_base.json")["registros"]
    ids = [r["id_registro"] for r in regs]
    assert len(ids) == len(set(ids))


def test_custodia_alvo_esta_na_entrada():
    c = ler_json("custodia_padrao.json")
    entrada = {e["id"] for e in c["entrada"]}
    assert set(c["alvo"]) <= entrada


def test_mesma_posicao_pistas_diferentes_chaves_diferentes():
    a = EstadoMapa("H", frozenset({"AUT"}), frozenset(), 5)
    b = EstadoMapa("H", frozenset(), frozenset(), 5)
    assert a.chave() != b.chave()                                   # enunciado §8.2
    assert a.chave() == EstadoMapa("H", frozenset({"AUT"}), frozenset(), 5).chave()
