"""Converte o estado das fases (VisaoFase) em JSON para a interface web.

Só lê o estado: nenhuma regra mora aqui. As estruturas próprias (Grafo, AVL,
EstadoMapa, Registro) viram dicionários simples que o navegador sabe desenhar.
"""

from __future__ import annotations

import re
from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any

from veridia.dominio.acao import Acao, Validacao
from veridia.dominio.estado_mapa import EstadoMapa, rotulo_chave
from veridia.dominio.registro import Registro
from veridia.estruturas.avl import NoAVL
from veridia.estruturas.grafo import Grafo
from veridia.fases.base import VisaoFase
from veridia.relatorios import auditoria

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def sem_ansi(texto: str) -> str:
    return _ANSI.sub("", texto)


def registro(r: Registro) -> dict:
    return {"id": r.id_registro, "zona": r.zona, "secao": r.secao, "opcao": r.opcao,
            "horario": r.horario, "status": r.status.value, "lote": r.lote}


def grafo(g: Grafo) -> dict:
    arestas, vistas = [], set()
    for v in g.vertices():
        for a in g.vizinhos(v.id):
            par = frozenset((a.origem, a.destino))
            if par in vistas:
                continue
            vistas.add(par)
            arestas.append({"origem": a.origem, "destino": a.destino, "custo": a.custo,
                            "requer_pista": a.requer_pista, "requer_porta": a.requer_porta,
                            "ativa": a.ativa})
    return {
        "vertices": [{"id": v.id, "nome": v.nome, "descricao": v.descricao,
                      "pista": v.pista, "terminal_porta": v.terminal_porta}
                     for v in g.vertices()],
        "arestas": arestas,
    }


def estado_mapa(s: EstadoMapa) -> dict:
    return {"posicao": s.posicao, "pistas": sorted(s.pistas), "portas": sorted(s.portas),
            "energia": s.energia}


def arvore_avl(no: NoAVL | None, rotulo) -> dict | None:
    """Nó da AVL com altura e fator de balanceamento (seção 8.1 do enunciado)."""
    if no is None:
        return None
    fb = (no.esq.altura if no.esq else 0) - (no.dir.altura if no.dir else 0)
    return {"rotulo": rotulo(no.chave), "altura": no.altura, "fb": fb,
            "esq": arvore_avl(no.esq, rotulo), "dir": arvore_avl(no.dir, rotulo)}


def valor(x: Any) -> Any:
    """Conversão genérica e recursiva para tipos JSON."""
    if x is None or isinstance(x, (bool, int, float, str)):
        return x
    if isinstance(x, Enum):
        return x.value
    if isinstance(x, Registro):
        return registro(x)
    if isinstance(x, Grafo):
        return grafo(x)
    if isinstance(x, EstadoMapa):
        return estado_mapa(x)
    if isinstance(x, Acao):
        return {"tipo": x.tipo.value, "args": list(x.args)}
    if isinstance(x, Validacao):
        return {"ok": x.ok, "motivo": x.motivo}
    if isinstance(x, VisaoFase):
        return visao(x)
    if isinstance(x, dict):
        return {str(k): valor(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [valor(v) for v in x]
    if is_dataclass(x):
        # ResultadoBusca e afins: só os campos escalares (as árvores de busca são grandes)
        return {f.name: valor(getattr(x, f.name)) for f in fields(x)
                if isinstance(getattr(x, f.name), (bool, int, float, str, type(None)))}
    return str(x)


def visao(v: VisaoFase) -> dict:
    e = dict(v.estruturas)
    problema = e.pop("problema", None)   # regras da fase: só o início e o destino interessam
    if problema is not None and hasattr(problema, "destino"):
        e["inicio"], e["destino"] = problema.inicio, problema.destino
        e["nomes"] = dict(getattr(problema, "nomes", {}))      # AUT → "código de autenticação"
        e["custo_ativacao"] = getattr(problema, "custo_ativacao", 1)
    return {"titulo": v.titulo, "objetivo": v.objetivo, "estruturas": valor(e),
            "mensagens": [sem_ansi(m) for m in v.mensagens]}


def fase(f) -> dict:
    """Estado completo de uma fase, pronto para o navegador."""
    out = visao(f.estado_visivel())
    est = out["estruturas"]
    if f.numero == 4 and getattr(f, "avl", None) is not None:
        est["arvore_nos"] = arvore_avl(f.avl.raiz, rotulo_chave)
    if f.numero == 5 and getattr(f, "relatorio", None) is not None:
        est["relatorio_texto"] = auditoria.formatar(f.relatorio)
    out["numero"] = f.numero
    out["concluida"] = f.concluida()
    return out
