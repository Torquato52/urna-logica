"""Benchmark de ordenação, busca e AVL (ARQUITETURA.md §10; enunciado §15.1).

Uso:
    python3 -m veridia.relatorios.benchmark                 # completo (~1 min)
    python3 -m veridia.relatorios.benchmark --rapido        # conferência rápida
    python3 -m veridia.relatorios.benchmark --seed 7 --reps 3 --tamanhos 100,1000,10000

Saída (pasta saida/, ou --saida):
    benchmark_ordenacao.csv   algoritmo × tamanho × tipo de entrada
    benchmark_busca.csv       algoritmo × cenário
    benchmark_avl.csv         altura e rotações da AVL × n × ordem das chaves
    benchmark_ambiente.txt    SO, Python, CPU, seed, repetições (§15.1)
    benchmark_resumo.md       tabelas prontas para o relatório técnico

Metodologia:
- Contagens (comparações, movimentações, estados) são determinísticas para a
  mesma entrada; o TEMPO varia, então cada medida é repetida `reps` vezes e
  registra-se a MEDIANA (menos sensível a picos do que a média).
- Os tempos incluem o custo de contar comparações — servem para comparar os
  algoritmos entre si na mesma máquina, não como tempo absoluto.
- Bubble Sort só roda até `max_bubble` (O(n²) fica proibitivo).

Este é o único módulo, além da interface, que usa print (ARQUITETURA.md §2).
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import platform
import random
import sys
import time
from datetime import datetime
from pathlib import Path

from veridia.algoritmos.chaves import chave_auditoria_total
from veridia.algoritmos.metricas import ContadorOrdenacao
from veridia.algoritmos.ordenacao import ALGORITMOS, merge_sort
from veridia.dados.carregador import carregar_mapa
from veridia.dados.gerador import embaralhar, gerar_registros
from veridia.estruturas.avl import AVL
from veridia.solver.busca import ALGORITMOS_BUSCA

PASTA_SAIDA = Path(__file__).resolve().parents[2] / "saida"

TAMANHOS_PADRAO = (100, 500, 1000, 2000, 5000, 10000, 50000)
TIPOS_ENTRADA = ("aleatoria", "ordenada", "inversa", "repetidos")

# cenários de busca: (nome, construtor do problema)
def _cenarios_busca():
    from veridia.fases.fase2_triagem import FaseTriagem, ProblemaTriagem
    from veridia.fases.fase3_mapa import ProblemaMapa
    prot = carregar_mapa("mapa_prototipo.json")
    ver = carregar_mapa("mapa_veridia.json")
    return [
        ("protótipo (6 locais)", lambda: ProblemaMapa.de_cenario(prot)),
        ("Verídia energia 20", lambda: ProblemaMapa.de_cenario(ver, 20)),
        ("Verídia energia 12", lambda: ProblemaMapa.de_cenario(ver, 12)),
        ("Verídia energia 8", lambda: ProblemaMapa.de_cenario(ver, 8)),
        ("Verídia energia 7 (sem solução)", lambda: ProblemaMapa.de_cenario(ver, 7)),
        ("custódia (Fase 2)", lambda: ProblemaTriagem(FaseTriagem().cenario)),
    ]


def mediana(xs: list[float]) -> float:
    """Mediana usando o Merge Sort próprio."""
    if not xs:
        raise ValueError("mediana de lista vazia")
    s = merge_sort(xs, lambda x: x)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def ambiente(seed: int, reps: int) -> dict:
    return {
        "data": datetime.now().isoformat(timespec="seconds"),
        "sistema": f"{platform.system()} {platform.release()}",
        "maquina": platform.machine(),
        "processador": platform.processor() or "não informado",
        "cpus": os.cpu_count(),
        "python": sys.version.split()[0],
        "implementacao": platform.python_implementation(),
        "seed": seed,
        "repeticoes": reps,
    }


# ============================================================================ ordenação
def entrada_ordenacao(n: int, tipo: str, seed: int) -> tuple[list, callable]:
    """(vetor, chave) para um tipo de entrada."""
    regs = gerar_registros(n, seed)
    if tipo == "repetidos":                 # poucas chaves distintas (5 zonas)
        return embaralhar(regs, seed), (lambda r: r.zona)
    chave = chave_auditoria_total           # chaves distintas
    if tipo == "aleatoria":
        return embaralhar(regs, seed), chave
    ordenado = merge_sort(regs, chave)
    if tipo == "ordenada":
        return ordenado, chave
    if tipo == "inversa":
        return ordenado[::-1], chave
    raise ValueError(f"tipo de entrada desconhecido: {tipo}")


def bench_ordenacao(tamanhos, reps: int, seed: int, max_bubble: int,
                    progresso=lambda _m: None) -> list[dict]:
    linhas = []
    for n in tamanhos:
        for tipo in TIPOS_ENTRADA:
            v, chave = entrada_ordenacao(n, tipo, seed)
            for nome, f in ALGORITMOS.items():
                if nome == "bubble" and n > max_bubble:
                    continue
                progresso(f"ordenação: {nome:<6} n={n:<6} {tipo}")
                tempos, m = [], None
                for _ in range(reps):
                    m = ContadorOrdenacao()
                    f(v, chave, m)
                    tempos.append(m.tempo_ms)
                nlogn = n * math.log2(n) if n > 1 else 1
                linhas.append({
                    "algoritmo": nome, "n": n, "entrada": tipo,
                    "comparacoes": m.comparacoes, "movimentacoes": m.movimentacoes,
                    "tempo_ms_mediana": round(mediana(tempos), 3),
                    "tempo_ms_min": round(merge_sort(tempos, lambda x: x)[0], 3),
                    "comp_por_nlog2n": round(m.comparacoes / nlogn, 3),
                    "comp_por_n2": round(m.comparacoes / (n * n), 5),
                })
    return linhas


# ============================================================================ busca
def bench_busca(reps: int, progresso=lambda _m: None) -> list[dict]:
    linhas = []
    for nome_cen, fabrica in _cenarios_busca():
        for nome_alg, f in ALGORITMOS_BUSCA.items():
            progresso(f"busca: {nome_alg:<7} {nome_cen}")
            tempos, r = [], None
            for _ in range(reps):
                r = f(fabrica())
                tempos.append(r.tempo_ms)
            linhas.append({
                "cenario": nome_cen, "algoritmo": r.algoritmo, "encontrou": r.encontrou,
                "acoes": r.num_acoes if r.encontrou else "", "custo": r.custo if r.encontrou else "",
                "expandidos": r.expandidos, "gerados": len(r.nos_gerados),
                "repetidos_descartados": r.repetidos_descartados, "fronteira_max": r.fronteira_max,
                "estados_avl": r.estados_distintos, "altura_avl": r.altura_avl,
                "rotacoes_avl": r.rotacoes_avl, "tempo_ms_mediana": round(mediana(tempos), 3),
            })
    return linhas


# ============================================================================ AVL
def bench_avl(tamanhos, seed: int, progresso=lambda _m: None) -> list[dict]:
    linhas = []
    for n in tamanhos:
        for ordem in ("crescente", "aleatoria"):
            progresso(f"AVL: n={n:<6} {ordem}")
            chaves = list(range(n))
            if ordem == "aleatoria":
                random.Random(seed).shuffle(chaves)
            a = AVL()
            t0 = time.perf_counter()
            for k in chaves:
                a.inserir(k)
            ms = (time.perf_counter() - t0) * 1000
            linhas.append({
                "n": n, "ordem": ordem, "altura": a.altura(),
                "log2_n": round(math.log2(n), 2),
                "limite_1_44_log2": round(1.4405 * math.log2(n + 2) - 0.3277, 2),
                "rotacoes": a.metricas.total_rotacoes,
                **{f"rot_{k}": v for k, v in a.metricas.rotacoes.items()},
                "comparacoes_por_insercao": round(a.metricas.comparacoes / n, 2),
                "tempo_ms": round(ms, 3),
            })
    return linhas


# ============================================================================ saída
def salvar_csv(linhas: list[dict], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as f:
        if linhas:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)
    return caminho


def _tabela_md(linhas: list[dict], colunas: list[str]) -> str:
    out = ["| " + " | ".join(colunas) + " |", "|" + "---|" * len(colunas)]
    for l in linhas:
        out.append("| " + " | ".join(str(l[c]) for c in colunas) + " |")
    return "\n".join(out)


def resumo_md(amb: dict, ordenacao: list[dict], busca: list[dict], avl: list[dict]) -> str:
    aleat = [l for l in ordenacao if l["entrada"] == "aleatoria"]
    partes = [
        "# Benchmark — Urna Lógica",
        "",
        "Ambiente: " + ", ".join(f"{k} = {v}" for k, v in amb.items()),
        "",
        "Tempos = mediana de várias repetições, incluindo o custo de contar comparações. "
        "Contagens são determinísticas.",
        "",
        "## Ordenação — entrada aleatória",
        _tabela_md(aleat, ["algoritmo", "n", "comparacoes", "movimentacoes", "tempo_ms_mediana",
                           "comp_por_nlog2n", "comp_por_n2"]),
        "",
        "## Ordenação — todas as entradas",
        _tabela_md(ordenacao, ["algoritmo", "n", "entrada", "comparacoes", "movimentacoes",
                               "tempo_ms_mediana"]),
        "",
        "## Busca",
        _tabela_md(busca, ["cenario", "algoritmo", "encontrou", "acoes", "custo", "expandidos",
                           "repetidos_descartados", "fronteira_max", "altura_avl", "tempo_ms_mediana"]),
        "",
        "## AVL",
        _tabela_md(avl, ["n", "ordem", "altura", "log2_n", "limite_1_44_log2", "rotacoes",
                         "comparacoes_por_insercao", "tempo_ms"]),
        "",
    ]
    return "\n".join(partes)


def executar(tamanhos=TAMANHOS_PADRAO, reps: int = 5, seed: int = 42, max_bubble: int = 2000,
             tamanhos_avl=(1000, 10000, 100000), pasta: Path | None = None,
             progresso=lambda _m: None) -> dict:
    pasta = Path(pasta) if pasta else PASTA_SAIDA
    amb = ambiente(seed, reps)
    ordenacao = bench_ordenacao(tamanhos, reps, seed, max_bubble, progresso)
    busca = bench_busca(reps, progresso)
    avl = bench_avl(tamanhos_avl, seed, progresso)
    arquivos = {
        "ordenacao": salvar_csv(ordenacao, pasta / "benchmark_ordenacao.csv"),
        "busca": salvar_csv(busca, pasta / "benchmark_busca.csv"),
        "avl": salvar_csv(avl, pasta / "benchmark_avl.csv"),
    }
    (pasta / "benchmark_ambiente.txt").write_text(
        "\n".join(f"{k}: {v}" for k, v in amb.items()) + "\n", encoding="utf-8")
    (pasta / "benchmark_resumo.md").write_text(resumo_md(amb, ordenacao, busca, avl), encoding="utf-8")
    arquivos["ambiente"] = pasta / "benchmark_ambiente.txt"
    arquivos["resumo"] = pasta / "benchmark_resumo.md"
    return {"ambiente": amb, "ordenacao": ordenacao, "busca": busca, "avl": avl, "arquivos": arquivos}


def _lista_int(txt: str) -> tuple[int, ...]:
    try:
        valores = tuple(int(x) for x in txt.split(",") if x.strip())
    except ValueError as e:
        raise argparse.ArgumentTypeError("use números separados por vírgula, ex.: 100,1000") from e
    if not valores or any(v < 1 for v in valores):
        raise argparse.ArgumentTypeError("tamanhos devem ser inteiros ≥ 1")
    return valores


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser(description="Benchmark de ordenação, busca e AVL — Urna Lógica")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--reps", type=int, default=5, help="repetições por medida (mediana)")
    p.add_argument("--tamanhos", type=_lista_int, default=TAMANHOS_PADRAO)
    p.add_argument("--max-bubble", type=int, default=2000, help="maior n para o Bubble Sort")
    p.add_argument("--saida", type=Path, default=None, help="pasta de saída (padrão: saida/)")
    p.add_argument("--rapido", action="store_true", help="tamanhos pequenos e 2 repetições")
    p.add_argument("--silencioso", action="store_true")
    a = p.parse_args(argv)
    if a.reps < 1:
        p.error("--reps deve ser ≥ 1")
    tamanhos, reps, tam_avl = a.tamanhos, a.reps, (1000, 10000, 100000)
    if a.rapido:
        tamanhos, reps, tam_avl = (100, 500), 2, (100, 1000)

    def progresso(msg: str) -> None:
        if not a.silencioso:
            print(f"\r  {msg:<60}", end="", flush=True)

    t0 = time.perf_counter()
    res = executar(tamanhos, reps, a.seed, a.max_bubble, tam_avl, a.saida, progresso)
    if not a.silencioso:
        print(f"\r{'':<64}\rBenchmark concluído em {time.perf_counter() - t0:.1f} s.")
        for nome, caminho in res["arquivos"].items():
            print(f"  {nome:<10} {caminho}")
    return res


if __name__ == "__main__":
    main()
