"""Registros, gerador e embaralhamento — casos do enunciado §15 (linha "Registros e vetor")."""

import pytest

from veridia.dados.gerador import embaralhar, gerar_registros
from veridia.dominio.registro import Registro, hms_para_segundos, segundos_para_hms


# ---- conversão de horário ------------------------------------------------------
def test_horario_ida_e_volta():
    assert hms_para_segundos("18:42:10") == 18 * 3600 + 42 * 60 + 10
    assert segundos_para_hms(hms_para_segundos("07:05:09")) == "07:05:09"


@pytest.mark.parametrize("ruim", ["24:00:00", "12:60:00", "12:00:60", "-1:00:00"])
def test_horario_invalido(ruim):
    with pytest.raises(ValueError):
        hms_para_segundos(ruim)


# ---- gerador -------------------------------------------------------------------
def test_gerar_vazio():
    assert gerar_registros(0, seed=1) == []


def test_gerar_um():
    [r] = gerar_registros(1, seed=1)
    assert isinstance(r, Registro) and r.id_registro == "VR-0001" and r.ordem_original == 0


def test_gerar_n_negativo():
    with pytest.raises(ValueError):
        gerar_registros(-1, seed=1)


def test_ids_unicos_e_ordem_original():
    regs = gerar_registros(500, seed=7)
    assert len({r.id_registro for r in regs}) == 500
    assert [r.ordem_original for r in regs] == list(range(500))


def test_ids_com_largura_maior_quando_n_grande():
    regs = gerar_registros(12000, seed=1)
    assert regs[-1].id_registro == "VR-12000"
    assert len({r.id_registro for r in regs}) == 12000


def test_mesma_seed_mesmos_dados():
    assert gerar_registros(200, seed=42) == gerar_registros(200, seed=42)


def test_seeds_diferentes_dados_diferentes():
    assert gerar_registros(200, seed=42) != gerar_registros(200, seed=43)


def test_nao_depende_do_random_global():
    import random
    a = gerar_registros(50, seed=42)
    random.seed(999); random.random()
    assert gerar_registros(50, seed=42) == a


def test_campos_dentro_dos_limites():
    for r in gerar_registros(300, seed=3, zonas=4, secoes_por_zona=3):
        assert 1 <= r.zona <= 4
        assert 7 * 3600 <= r.timestamp_s < 20 * 3600
        assert r.lote == f"Z{r.zona:02d}"


def test_secoes_pertencem_a_zona():
    regs = gerar_registros(400, seed=5, zonas=3, secoes_por_zona=2)
    for z in (1, 2, 3):
        assert len({r.secao for r in regs if r.zona == z}) <= 2


def test_gera_empates_de_horario_em_zonas_diferentes():
    """Necessário para o enigma §5.3: ordenar só por um campo não pode bastar."""
    regs = gerar_registros(100, seed=42)
    zonas_por_horario: dict[int, set[int]] = {}
    for r in regs:
        zonas_por_horario.setdefault(r.timestamp_s, set()).add(r.zona)
    assert any(len(z) > 1 for z in zonas_por_horario.values())


# ---- embaralhamento ------------------------------------------------------------
def test_embaralhar_vazio_e_um():
    assert embaralhar([], seed=1) == []
    assert embaralhar(["x"], seed=1) == ["x"]


def test_embaralhar_e_permutacao_e_nao_altera_original():
    v = list(range(100))
    w = embaralhar(v, seed=42)
    assert v == list(range(100))          # original intacto
    assert w != v                         # mudou a ordem
    assert sorted(w) == v                 # nada perdido nem duplicado (sorted só no teste)


def test_embaralhar_reproduzivel():
    v = list(range(50))
    assert embaralhar(v, seed=9) == embaralhar(v, seed=9)
    assert embaralhar(v, seed=9) != embaralhar(v, seed=10)


def test_embaralhar_uniforme_aproximadamente():
    """3 elementos → 6 permutações; cada uma deve aparecer ~1/6 das vezes."""
    contagem: dict[tuple, int] = {}
    for s in range(6000):
        p = tuple(embaralhar([1, 2, 3], seed=s))
        contagem[p] = contagem.get(p, 0) + 1
    assert len(contagem) == 6
    assert all(800 < c < 1200 for c in contagem.values())
