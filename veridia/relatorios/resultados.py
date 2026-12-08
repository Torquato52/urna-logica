"""Histórico de execuções da sessão (menu 'Resultados') → saida/resultados.csv.

A listagem é ordenada com o Merge Sort próprio (uso de ordenação na auditoria,
enunciado §9.3).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from veridia.algoritmos.ordenacao import merge_sort
from veridia.solver.resultado import ResultadoBusca

PASTA_SAIDA = Path(__file__).resolve().parents[2] / "saida"

COLUNAS = ("problema", "algoritmo", "encontrou", "acoes", "custo", "expandidos",
           "repetidos", "fronteira_max", "estados_avl", "altura_avl", "rotacoes_avl", "tempo_ms")


def linha_de(problema: str, r: ResultadoBusca) -> dict:
    return {
        "problema": problema, "algoritmo": r.algoritmo, "encontrou": r.encontrou,
        "acoes": r.num_acoes if r.encontrou else None, "custo": r.custo if r.encontrou else None,
        "expandidos": r.expandidos, "repetidos": r.repetidos_descartados,
        "fronteira_max": r.fronteira_max, "estados_avl": r.estados_distintos,
        "altura_avl": r.altura_avl, "rotacoes_avl": r.rotacoes_avl,
        "tempo_ms": round(r.tempo_ms, 3),
    }


@dataclass
class HistoricoResultados:
    linhas: list[dict] = field(default_factory=list)

    def registrar_busca(self, problema: str, r: ResultadoBusca) -> None:
        self.linhas.append(linha_de(problema, r))

    def ordenadas(self) -> list[dict]:
        """Por problema e, dentro dele, por estados expandidos (Merge Sort, estável)."""
        return merge_sort(self.linhas, lambda l: (l["problema"], l["expandidos"]))

    def tabela(self) -> str:
        if not self.linhas:
            return "Nenhuma execução nesta sessão. Use o menu 'Resolver'."
        cab = (f"{'problema':<28} {'algoritmo':<8} {'ações':>5} {'custo':>5} {'expand.':>8} "
               f"{'repet.':>7} {'front.':>6} {'AVL':>5} {'h':>3} {'rot.':>4} {'ms':>9}")
        out = [cab, "─" * len(cab)]
        for l in self.ordenadas():
            acoes = "—" if l["acoes"] is None else l["acoes"]
            custo = "—" if l["custo"] is None else l["custo"]
            out.append(f"{l['problema']:<28} {l['algoritmo']:<8} {acoes:>5} {custo:>5} "
                       f"{l['expandidos']:>8} {l['repetidos']:>7} {l['fronteira_max']:>6} "
                       f"{l['estados_avl']:>5} {l['altura_avl']:>3} {l['rotacoes_avl']:>4} "
                       f"{l['tempo_ms']:>9.3f}")
        return "\n".join(out)

    def salvar_csv(self, caminho: str | Path | None = None) -> Path:
        caminho = Path(caminho) if caminho else PASTA_SAIDA / "resultados.csv"
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with caminho.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUNAS)
            w.writeheader()
            w.writerows(self.ordenadas())
        return caminho
