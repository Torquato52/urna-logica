"""Menu principal e laço de jogo (RF01, RF02, RF11).

Único módulo (com interface/telas) autorizado a usar print/input.
`entrada`/`saida` são injetáveis para testes.

`cenarios` (vindo de `main.py --cenario`) troca o arquivo de dados de uma fase:
{"registros": caminho} → Fase 1, {"custodia": caminho} → Fase 2 e Resolver,
{"mapa": caminho} → Fase 3 e Resolver. As Fases 4 e 5 usam sempre o cenário
oficial, porque seus enigmas foram calibrados no mapa de Verídia.
"""

from __future__ import annotations

from typing import Callable

from veridia.dominio.progresso import Progresso, Selo
from veridia.fases.fase1_arquivo import FaseArquivo
from veridia.fases.fase2_triagem import FaseTriagem
from veridia.fases.fase3_mapa import FaseMapa
from veridia.fases.fase4_cofre import FaseCofre
from veridia.fases.fase5_auditoria import FaseAuditoria
from veridia.interface import cores, textos
from veridia.interface.telas.fase import jogar_fase
from veridia.interface.telas.instrucoes import tela_instrucoes
from veridia.interface.telas.resolver import tela_resolver, tela_resultados
from veridia.relatorios.resultados import HistoricoResultados

OPCOES = [
    ("1", "Jogar", "escolher fase 1–5"),
    ("2", "Resolver", "solver BFS / DFS"),
    ("3", "Instruções", ""),
    ("4", "Resultados", "métricas da sessão"),
    ("0", "Sair", ""),
]

# fases já jogáveis: número → fábrica (as demais entram conforme forem implementadas)
FASES_DISPONIVEIS: dict[int, Callable[[], object]] = {
    1: FaseArquivo,
    2: FaseTriagem,
    3: FaseMapa,
    4: FaseCofre,
    5: FaseAuditoria,
}

TITULOS_FASES = {
    1: "O Arquivo Embaralhado",
    2: "A Central de Triagem",
    3: "O Mapa das Seções",
    4: "O Cofre dos Estados",
    5: "A Auditoria Final",
}
SELO_DA_FASE = dict(zip(range(1, 6), Selo))
NOMES_TIPO = {"registros": "Fase 1 (registros)", "custodia": "Fase 2 e Resolver (custódia)",
              "mapa": "Fase 3 e Resolver (mapa)"}


def criar_fase(n: int, cenarios: dict[str, str] | None = None):
    """Instancia a fase n, trocando o arquivo de dados se o jogador passou --cenario."""
    cenarios = cenarios or {}
    if n == 1 and "registros" in cenarios:
        return FaseArquivo(arquivo=cenarios["registros"])
    if n == 2 and "custodia" in cenarios:
        return FaseTriagem(cenarios["custodia"])
    if n == 3 and "mapa" in cenarios:
        return FaseMapa(cenarios["mapa"], energia=None)      # energia_padrao do mapa
    return FASES_DISPONIVEIS[n]()


def barra_selos(p: Progresso) -> str:
    return " ".join(
        f"[{'■' if p.tem(s) else '□'} {s.value.removeprefix('Selo da ')}]" for s in Selo
    )


def menu_principal(p: Progresso) -> str:
    linhas = [cores.destaque(textos.TITULO), "Selos: " + barra_selos(p), ""]
    for cod, nome, desc in OPCOES:
        linhas.append(f"  {cod}. {nome:<11} {cores.fraco(desc)}")
    return "\n".join(linhas)


def menu_fases(p: Progresso) -> str:
    linhas = ["", "Escolha a fase:"]
    for n, titulo in TITULOS_FASES.items():
        selo = "■" if p.tem(SELO_DA_FASE[n]) else "□"
        aviso = "" if n in FASES_DISPONIVEIS else cores.fraco("  (em construção)")
        linhas.append(f"  {n}. {selo} {titulo}{aviso}")
    linhas.append("  0. Voltar")
    return "\n".join(linhas)


def escolher_fase(progresso: Progresso, seed: int | None,
                  entrada: Callable[[str], str], saida: Callable[[str], None],
                  cenarios: dict[str, str] | None = None) -> None:
    saida(menu_fases(progresso))
    op = entrada("\n> ").strip()
    if op in ("", "0"):
        return
    if not op.isdigit() or int(op) not in TITULOS_FASES:
        saida(cores.erro("Fase inválida. Digite um número de 1 a 5."))
        return
    n = int(op)
    if n not in FASES_DISPONIVEIS:
        saida(cores.fraco(textos.EM_CONSTRUCAO))
        return
    fase = criar_fase(n, cenarios)
    if seed is not None:
        fase.iniciar(seed)
    jogar_fase(fase, progresso, entrada, saida)


def executar(seed: int | None = None,
             entrada: Callable[[str], str] = input,
             saida: Callable[[str], None] = print,
             cenarios: dict[str, str] | None = None) -> Progresso:
    progresso = Progresso()
    historico = HistoricoResultados()
    saida(textos.INTRO + "\n")
    for tipo, caminho in (cenarios or {}).items():
        saida(cores.fraco(f"Cenário personalizado em uso — {NOMES_TIPO[tipo]}: {caminho}"))
    if cenarios:
        saida("")
    while True:
        saida(menu_principal(progresso))
        try:
            op = entrada("\n> ").strip()
            if op == "0":
                saida("Até a próxima auditoria.")
                return progresso
            if op == "1":
                escolher_fase(progresso, seed, entrada, saida, cenarios)
                saida("")
            elif op == "3":
                tela_instrucoes(saida)
            elif op == "2":
                tela_resolver(historico, entrada, saida, cenarios=cenarios)
                saida("")
            elif op == "4":
                tela_resultados(historico, entrada, saida)
                saida("")
            else:
                saida(cores.erro("Opção inválida. Digite 0, 1, 2, 3 ou 4.") + "\n")
        except (EOFError, KeyboardInterrupt):
            saida("")
            return progresso
