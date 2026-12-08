"""Leitura e gravação dos cenários JSON, com validação de esquema.

Todo erro de conteúdo vira `CenarioInvalidoError` com uma mensagem que diz
O QUE está errado e ONDE (ex.: "registros[3].zona: esperado int, veio str").
Isso importa para o bônus "editor de fases": a professora poderá editar um
JSON e receber uma explicação clara em vez de um traceback.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from veridia.dominio.evidencia import Evidencia
from veridia.dominio.registro import Registro, StatusRegistro, hms_para_segundos, segundos_para_hms
from veridia.estruturas.grafo import Aresta, Grafo, Vertice

PASTA_CENARIOS = Path(__file__).parent / "cenarios"


class CenarioInvalidoError(ValueError):
    """JSON com campo ausente, tipo errado, id duplicado, referência inexistente etc."""


@dataclass(frozen=True)
class CenarioCustodia:
    nome: str
    entrada: list[Evidencia]      # ordem de chegada na fila
    alvo: list[str]               # sequência de ids exigida na custódia
    capacidade_pilha: int


@dataclass(frozen=True)
class CenarioMapa:
    nome: str
    grafo: Grafo
    inicio: str
    destino: str
    energia_padrao: int
    # opcional: o que cada código de pista/porta significa na história ({"AUT": "código de autenticação"})
    nomes: dict[str, str] = field(default_factory=dict)


# ------------------------------------------------------------------ auxiliares
def _caminho(nome: str | Path) -> Path:
    """Só um nome ("mapa.json") → procura em cenarios/; caminho → usa como está."""
    p = Path(nome)
    return p if p.is_absolute() or len(p.parts) > 1 else PASTA_CENARIOS / p


def ler_json(nome: str | Path) -> Any:
    """Lê um JSON pelo nome (procura em cenarios/) ou por caminho."""
    caminho = _caminho(nome)
    try:
        with caminho.open(encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise CenarioInvalidoError(f"{caminho.name}: JSON malformado ({e})") from e


def _campo(d: Any, campo: str, tipo: type | tuple[type, ...], onde: str,
           obrigatorio: bool = True, padrao: Any = None) -> Any:
    if not isinstance(d, dict):
        raise CenarioInvalidoError(f"{onde}: esperado objeto JSON")
    if campo not in d or d[campo] is None:
        if obrigatorio:
            raise CenarioInvalidoError(f"{onde}.{campo}: campo obrigatório ausente")
        return padrao
    valor = d[campo]
    # bool é subclasse de int em Python: não aceitar true/false onde se espera número
    if isinstance(valor, bool) and bool not in (tipo if isinstance(tipo, tuple) else (tipo,)):
        raise CenarioInvalidoError(f"{onde}.{campo}: esperado {_nome_tipo(tipo)}, veio bool")
    if not isinstance(valor, tipo):
        raise CenarioInvalidoError(
            f"{onde}.{campo}: esperado {_nome_tipo(tipo)}, veio {type(valor).__name__}")
    return valor


def _nome_tipo(tipo: type | tuple[type, ...]) -> str:
    if isinstance(tipo, tuple):
        return " ou ".join(t.__name__ for t in tipo)
    return tipo.__name__


def _lista(d: Any, campo: str, onde: str) -> list:
    return _campo(d, campo, list, onde)


# ------------------------------------------------------------------ registros
def carregar_registros(nome: str | Path = "registros_base.json") -> list[Registro]:
    """→ list[Registro] na ordem do arquivo.

    ordem_original = posição do registro no arquivo; timestamp "HH:MM:SS" → segundos.
    Rejeita id_registro duplicado, status desconhecido, horário inválido e
    zona/seção/opção negativas.
    """
    dados = ler_json(nome)
    itens = _lista(dados, "registros", "arquivo")
    registros: list[Registro] = []
    vistos: set[str] = set()
    for i, r in enumerate(itens):
        onde = f"registros[{i}]"
        rid = _campo(r, "id_registro", str, onde)
        if rid in vistos:
            raise CenarioInvalidoError(f"{onde}.id_registro: id duplicado {rid!r}")
        vistos.add(rid)
        nums = {c: _campo(r, c, int, onde) for c in ("zona", "secao", "opcao")}
        for c, v in nums.items():
            if v < 0:
                raise CenarioInvalidoError(f"{onde}.{c}: deve ser ≥ 0")
        try:
            ts = hms_para_segundos(_campo(r, "timestamp", str, onde))
        except ValueError as e:
            raise CenarioInvalidoError(f"{onde}.timestamp: {e}") from e
        st = _campo(r, "status", str, onde)
        try:
            status = StatusRegistro(st.upper())
        except ValueError as e:
            validos = ", ".join(s.value for s in StatusRegistro)
            raise CenarioInvalidoError(f"{onde}.status: {st!r} não é um de {validos}") from e
        registros.append(Registro(
            id_registro=rid, timestamp_s=ts, status=status, ordem_original=i,
            lote=_campo(r, "lote", str, onde, obrigatorio=False, padrao=""),
            **nums,
        ))
    return registros


def salvar_registros(registros: list[Registro], caminho: str | Path,
                     descricao: str = "") -> Path:
    """Grava registros no mesmo formato lido por `carregar_registros`.

    Uso: guardar um conjunto gerado por seed como arquivo de entrada (entregável §16).
    """
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    dados = {
        "descricao": descricao,
        "registros": [
            {"id_registro": r.id_registro, "zona": r.zona, "secao": r.secao,
             "opcao": r.opcao, "timestamp": segundos_para_hms(r.timestamp_s),
             "status": r.status.value, "lote": r.lote}
            for r in registros
        ],
    }
    with caminho.open("w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    return caminho


# ------------------------------------------------------------------ custódia
def carregar_custodia(nome: str | Path = "custodia_padrao.json") -> CenarioCustodia:
    """Valida: ids de evidência únicos; alvo sem repetição e contido na entrada;
    capacidade_pilha ≥ 0."""
    dados = ler_json(nome)
    entrada: list[Evidencia] = []
    ids: set[str] = set()
    for i, e in enumerate(_lista(dados, "entrada", "arquivo")):
        onde = f"entrada[{i}]"
        eid = _campo(e, "id", str, onde)
        if eid in ids:
            raise CenarioInvalidoError(f"{onde}.id: evidência duplicada {eid!r}")
        ids.add(eid)
        entrada.append(Evidencia(
            id=eid,
            descricao=_campo(e, "descricao", str, onde, obrigatorio=False, padrao=""),
            id_registro=_campo(e, "id_registro", str, onde, obrigatorio=False),
        ))

    alvo = _lista(dados, "alvo", "arquivo")
    vistos_alvo: set[str] = set()
    for i, a in enumerate(alvo):
        if not isinstance(a, str):
            raise CenarioInvalidoError(f"alvo[{i}]: esperado str")
        if a not in ids:
            raise CenarioInvalidoError(f"alvo[{i}]: {a!r} não está na entrada")
        if a in vistos_alvo:
            raise CenarioInvalidoError(f"alvo[{i}]: {a!r} repetido")
        vistos_alvo.add(a)

    cap = _campo(dados, "capacidade_pilha", int, "arquivo")
    if cap < 0:
        raise CenarioInvalidoError("arquivo.capacidade_pilha: deve ser ≥ 0")

    return CenarioCustodia(
        nome=_campo(dados, "nome", str, "arquivo", obrigatorio=False, padrao=str(nome)),
        entrada=entrada, alvo=list(alvo), capacidade_pilha=cap,
    )


# ------------------------------------------------------------------ mapa
def carregar_mapa(nome: str | Path = "mapa_veridia.json") -> CenarioMapa:
    """Monta o Grafo e valida a coerência do enigma:

    - vértices únicos; arestas entre vértices existentes, sem repetição;
    - inicio/destino existentes; energia_padrao ≥ 0;
    - toda `requer_pista` é oferecida por algum vértice (senão a porta nunca abre);
    - toda `requer_porta` tem um terminal que a ativa.
    """
    dados = ler_json(nome)
    if not _campo(dados, "nao_dirigido", bool, "arquivo", obrigatorio=False, padrao=True):
        raise CenarioInvalidoError("arquivo.nao_dirigido: só mapas não dirigidos são suportados")

    g = Grafo()
    for i, v in enumerate(_lista(dados, "vertices", "arquivo")):
        onde = f"vertices[{i}]"
        try:
            g.adicionar_vertice(Vertice(
                id=_campo(v, "id", str, onde),
                nome=_campo(v, "nome", str, onde),
                descricao=_campo(v, "descricao", str, onde, obrigatorio=False, padrao=""),
                pista=_campo(v, "pista", str, onde, obrigatorio=False),
                terminal_porta=_campo(v, "terminal_porta", str, onde, obrigatorio=False),
            ))
        except ValueError as e:
            if isinstance(e, CenarioInvalidoError):
                raise
            raise CenarioInvalidoError(f"{onde}: {e}") from e

    for i, a in enumerate(_lista(dados, "arestas", "arquivo")):
        onde = f"arestas[{i}]"
        aresta = Aresta(
            origem=_campo(a, "origem", str, onde),
            destino=_campo(a, "destino", str, onde),
            custo=_campo(a, "custo", int, onde, obrigatorio=False, padrao=1),
            requer_pista=_campo(a, "requer_pista", str, onde, obrigatorio=False),
            requer_porta=_campo(a, "requer_porta", str, onde, obrigatorio=False),
            ativa=_campo(a, "ativa", bool, onde, obrigatorio=False, padrao=True),
        )
        try:
            g.adicionar_aresta(aresta)
        except ValueError as e:
            raise CenarioInvalidoError(f"{onde}: {e}") from e

    inicio = _campo(dados, "inicio", str, "arquivo")
    destino = _campo(dados, "destino", str, "arquivo")
    for campo, vid in (("inicio", inicio), ("destino", destino)):
        if not g.tem_vertice(vid):
            raise CenarioInvalidoError(f"arquivo.{campo}: vértice inexistente {vid!r}")
    energia = _campo(dados, "energia_padrao", int, "arquivo")
    if energia < 0:
        raise CenarioInvalidoError("arquivo.energia_padrao: deve ser ≥ 0")

    pistas = {v.pista for v in g.vertices() if v.pista}
    portas = {v.terminal_porta for v in g.vertices() if v.terminal_porta}
    for v in g.vertices():
        for a in g.vizinhos(v.id):
            if a.requer_pista and a.requer_pista not in pistas:
                raise CenarioInvalidoError(
                    f"aresta {a.origem}–{a.destino}: pista {a.requer_pista!r} não existe em nenhum vértice")
            if a.requer_porta and a.requer_porta not in portas:
                raise CenarioInvalidoError(
                    f"aresta {a.origem}–{a.destino}: porta {a.requer_porta!r} não tem terminal")

    glossario = _campo(dados, "glossario", dict, "arquivo", obrigatorio=False, padrao={})
    for codigo, sentido in glossario.items():
        if not isinstance(sentido, str):
            raise CenarioInvalidoError(f"arquivo.glossario.{codigo}: esperado str, veio {type(sentido).__name__}")
        if codigo not in pistas | portas:
            raise CenarioInvalidoError(f"arquivo.glossario.{codigo}: não é pista nem porta deste mapa")

    return CenarioMapa(
        nome=_campo(dados, "nome", str, "arquivo", obrigatorio=False, padrao=str(nome)),
        grafo=g, inicio=inicio, destino=destino, energia_padrao=energia,
        nomes=dict(glossario),
    )


# ------------------------------------------------------------------ cenário escolhido pelo jogador
TIPOS_CENARIO = ("registros", "custodia", "mapa")


def tipo_cenario(dados: Any) -> str:
    """Descobre o tipo de um cenário pelo formato do JSON:
    "registros" (Fase 1), "vertices" (mapa, Fase 3) ou "entrada"/"alvo" (custódia, Fase 2)."""
    if isinstance(dados, dict):
        if "registros" in dados:
            return "registros"
        if "vertices" in dados:
            return "mapa"
        if "alvo" in dados or "entrada" in dados:
            return "custodia"
    raise CenarioInvalidoError(
        "arquivo: não parece um cenário do jogo — esperado 'registros' (Fase 1), "
        "'entrada' e 'alvo' (Fase 2) ou 'vertices' e 'arestas' (Fase 3)")


def carregar_cenario(nome: str | Path) -> tuple[str, list[Registro] | CenarioCustodia | CenarioMapa]:
    """Lê e VALIDA um cenário de qualquer tipo → (tipo, cenário carregado).

    Usado por `main.py --cenario`: o arquivo é conferido antes de o jogo começar,
    para que um JSON com erro gere uma mensagem clara e não um erro no meio da partida.
    """
    tipo = tipo_cenario(ler_json(nome))
    carregar = {"registros": carregar_registros, "custodia": carregar_custodia,
                "mapa": carregar_mapa}[tipo]
    return tipo, carregar(nome)

