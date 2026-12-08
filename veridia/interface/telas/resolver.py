"""Menu 'Resolver' (RF01, RF07, RF10): roda BFS/DFS sobre os desafios do jogo.

O solver usa os MESMOS problemas (regras) do modo manual.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from veridia.dados.carregador import carregar_custodia, carregar_mapa
from veridia.fases.fase2_triagem import FaseTriagem, ProblemaTriagem
from veridia.fases.fase3_mapa import ProblemaMapa
from veridia.interface import cores
from veridia.relatorios.resultados import PASTA_SAIDA, HistoricoResultados
from veridia.solver.arvore_busca import exportar_mermaid, exportar_texto
from veridia.solver.busca import ALGORITMOS_BUSCA

PROBLEMAS = {
    "1": ("Mapa de Verídia", "mapa_veridia.json"),
    "2": ("Mapa protótipo", "mapa_prototipo.json"),
    "3": ("Custódia (Fase 2)", None),
}
ALGS = {"1": ["bfs"], "2": ["dfs"], "3": ["dfs-rec"], "4": ["bfs", "dfs", "dfs-rec"]}


def _perguntar(entrada, saida, texto: str, opcoes: dict) -> str | None:
    saida(texto)
    op = entrada("\n> ").strip()
    if op in ("", "0"):
        return None
    if op not in opcoes:
        saida(cores.erro("Opção inválida."))
        return None
    return op


def problemas_do_menu(cenarios: dict[str, str] | None = None) -> dict[str, tuple[str, str | None]]:
    """Opções do menu; um mapa ou custódia passado com --cenario substitui o oficial."""
    cenarios = cenarios or {}
    opcoes = dict(PROBLEMAS)
    if "mapa" in cenarios:
        opcoes["1"] = (carregar_mapa(cenarios["mapa"]).nome, cenarios["mapa"])
    if "custodia" in cenarios:
        opcoes["3"] = (carregar_custodia(cenarios["custodia"]).nome, None)
    return opcoes


def montar_problema(op: str, energia: int | None, cenarios: dict[str, str] | None = None):
    nome, arquivo = problemas_do_menu(cenarios)[op]
    if arquivo is None:
        custodia = (cenarios or {}).get("custodia", "custodia_padrao.json")
        return nome, ProblemaTriagem(carregar_custodia(custodia))
    cen = carregar_mapa(arquivo)
    p = ProblemaMapa.de_cenario(cen, energia)
    return f"{nome} (energia {p.energia_inicial})", p


def tela_resolver(historico: HistoricoResultados,
                  entrada: Callable[[str], str], saida: Callable[[str], None],
                  pasta_saida: Path = PASTA_SAIDA,
                  cenarios: dict[str, str] | None = None) -> None:
    opcoes = problemas_do_menu(cenarios)
    mapa = opcoes["1"][0] if cenarios and "mapa" in cenarios else "Mapa de Verídia"
    custodia = (opcoes["3"][0] if cenarios and "custodia" in cenarios
                else "Custódia de evidências")
    op = _perguntar(entrada, saida,
                    f"\nQual desafio resolver?\n  1. {mapa} (Fase 3)\n"
                    f"  2. Mapa protótipo (6 locais do enunciado)\n  3. {custodia} (Fase 2)\n"
                    "  0. Voltar", opcoes)
    if op is None:
        return
    energia = None
    if opcoes[op][1] is not None:
        txt = entrada("Energia inicial (Enter = padrão do mapa; tente 20, 9, 8 e 7): ").strip()
        if txt:
            if not txt.isdigit():
                saida(cores.erro("Energia deve ser um número inteiro ≥ 0."))
                return
            energia = int(txt)
    alg = _perguntar(entrada, saida,
                     "\nAlgoritmo:\n  1. BFS (fila)\n  2. DFS iterativa (pilha)\n"
                     "  3. DFS recursiva\n  4. Comparar os três\n  0. Voltar", ALGS)
    if alg is None:
        return
    nome, problema = montar_problema(op, energia, cenarios)

    for chave in ALGS[alg]:
        r = ALGORITMOS_BUSCA[chave](problema)
        historico.registrar_busca(nome, r)
        saida("\n" + cores.destaque(f"── {nome} · {r.algoritmo} ──"))
        saida(r.resumo())
        ordem = r.ordem_visita
        mostrar = ordem[:12]
        saida("  ordem de visita: " + " → ".join(mostrar) + (f" … (+{len(ordem) - 12})" if len(ordem) > 12 else ""))
        base = pasta_saida / f"arvore_{chave}"
        base.parent.mkdir(parents=True, exist_ok=True)
        rot = getattr(problema, "rotulo", str)
        base.with_suffix(".txt").write_text(
            exportar_texto(r.nos_gerados, rot, r.caminho, limite=5000), encoding="utf-8")
        base.with_suffix(".mmd").write_text(
            exportar_mermaid(r.nos_gerados[:300], rot, r.caminho), encoding="utf-8")
        saida(cores.fraco(f"  árvore de busca salva em {base.with_suffix('.txt')} e .mmd"))

    ver = entrada("\nMostrar a árvore de busca da última execução? (s/N) ").strip().lower()
    if ver == "s":
        saida(exportar_texto(r.nos_gerados, getattr(problema, "rotulo", str), r.caminho, limite=60))


def tela_resultados(historico: HistoricoResultados,
                    entrada: Callable[[str], str], saida: Callable[[str], None]) -> None:
    saida("\n" + historico.tabela())
    if historico.linhas:
        caminho = historico.salvar_csv()
        saida(cores.fraco(f"\nTabela salva em {caminho} (ordenada com Merge Sort)."))
