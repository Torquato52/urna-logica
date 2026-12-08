"""Relatório de encerramento da Fase 5 (ARQUITETURA.md §7, Fase 5; enunciado §9).

O relatório NÃO confia no que a interface mostrou: ele refaz cada verificação
a partir dos dados brutos, usando as mesmas regras do jogo.

    1. Ordenação   primeira_violacao(lote, chave_auditoria) e diferencas()
    2. Custódia    o alvo bate com o lote ordenado? validar_trilha(ProblemaTriagem, ações)
    3. Mapa        validar_trilha(ProblemaMapa, ações)  (R1–R7, energia)
    4. Comparação  BFS × DFS × DFS recursiva em três cenários, linhas ordenadas
                   com o Merge Sort próprio por estados expandidos (§9.1, §9.3)

Veredito CONSISTENTE ⇔ as três verificações passam.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from veridia.algoritmos.chaves import chave_auditoria
from veridia.algoritmos.ordenacao import merge_sort
from veridia.algoritmos.verificacao import diferencas, primeira_violacao
from veridia.dados.carregador import carregar_mapa
from veridia.dominio.acao import Acao, TipoAcao
from veridia.dominio.registro import Registro, StatusRegistro
from veridia.solver.busca import ALGORITMOS_BUSCA
from veridia.solver.problema import Problema
from veridia.solver.resultado import ResultadoBusca
from veridia.solver.validador import validar_trilha

PASTA_SAIDA = Path(__file__).resolve().parents[2] / "saida"

# cenários da comparação BFS × DFS: (nome, arquivo do mapa, energia)
CENARIOS_COMPARACAO = (
    ("protótipo 6 locais", "mapa_prototipo.json", None),
    ("Verídia, energia 20", "mapa_veridia.json", 20),
    ("Verídia, energia 8", "mapa_veridia.json", 8),
)


def alvo_da_custodia(ordenado: list[Registro], max_alvo: int) -> list[str]:
    """Regra que liga a Fase 1 à Fase 2: os primeiros `max_alvo` registros
    CONFERIDOS do lote, na ordem da auditoria, formam a sequência de custódia."""
    return [r.id_registro for r in ordenado if r.status is StatusRegistro.CONFERIDO][:max_alvo]


@dataclass
class RelatorioAuditoria:
    lote: str
    seed: int | None
    n_registros: int = 0
    # 1. ordenação
    algoritmo_ordenacao: str = ""
    comparacoes: int = 0
    movimentacoes: int = 0
    ordem_ok: bool = False
    posicao_falha: int | None = None
    integridade_ok: bool = False
    # 2. custódia
    modo_custodia: str = ""
    alvo: list[str] = field(default_factory=list)
    acoes_custodia: int = 0
    custodia_ok: bool = False
    # 3. mapa
    modo_mapa: str = ""
    caminho: list[str] = field(default_factory=list)
    acoes_mapa: int = 0
    energia_consumida: int = 0
    estados_explorados: int | None = None
    tempo_busca_ms: float | None = None
    tempo_validacao_ms: float = 0.0
    mapa_ok: bool = False
    # 4. comparação
    comparacao: list[dict] = field(default_factory=list)
    motivos: list[str] = field(default_factory=list)

    @property
    def consistente(self) -> bool:
        return (self.ordem_ok and self.integridade_ok and self.custodia_ok
                and self.mapa_ok and not self.motivos)


def comparar_buscas(cenarios=CENARIOS_COMPARACAO) -> list[dict]:
    """Roda os três algoritmos em cada cenário. Linhas ordenadas (Merge Sort)
    por cenário e, dentro dele, por estados expandidos."""
    from veridia.fases.fase3_mapa import ProblemaMapa   # import local: evita ciclo de módulos
    linhas = []
    for ordem, (nome, arquivo, energia) in enumerate(cenarios):
        p = ProblemaMapa.de_cenario(carregar_mapa(arquivo), energia)
        for f in ALGORITMOS_BUSCA.values():
            r = f(p)
            linhas.append({
                "ordem": ordem, "cenario": nome, "algoritmo": r.algoritmo,
                "encontrou": r.encontrou, "acoes": r.num_acoes, "custo": r.custo,
                "expandidos": r.expandidos, "fronteira_max": r.fronteira_max,
                "tempo_ms": r.tempo_ms,
            })
    return merge_sort(linhas, lambda l: (l["ordem"], l["expandidos"]))


def gerar_relatorio(*, lote: str, seed: int | None, original: list[Registro],
                    ordenado: list[Registro], algoritmo_ordenacao: str,
                    comparacoes: int, movimentacoes: int, max_alvo: int,
                    problema_custodia: Problema, acoes_custodia: list[Acao], modo_custodia: str,
                    problema_mapa: Problema, acoes_mapa: list[Acao], modo_mapa: str,
                    busca_mapa: ResultadoBusca | None = None,
                    cenarios=CENARIOS_COMPARACAO) -> RelatorioAuditoria:
    rel = RelatorioAuditoria(lote=lote, seed=seed, n_registros=len(original),
                             algoritmo_ordenacao=algoritmo_ordenacao,
                             comparacoes=comparacoes, movimentacoes=movimentacoes,
                             modo_custodia=modo_custodia, modo_mapa=modo_mapa)

    # 1. ordenação e integridade
    rel.posicao_falha = primeira_violacao(ordenado, chave_auditoria)
    rel.ordem_ok = rel.posicao_falha is None
    if not rel.ordem_ok:
        rel.motivos.append(f"ordem quebrada entre as posições {rel.posicao_falha + 1} e {rel.posicao_falha + 2}")
    faltando, sobrando = diferencas(original, ordenado, lambda r: r.id_registro)
    rel.integridade_ok = not faltando and not sobrando
    if not rel.integridade_ok:
        rel.motivos.append(f"registros perdidos {faltando} ou duplicados {sobrando}")

    # 2. custódia: o alvo usado na triagem tem de ser o que o lote ordenado determina
    rel.alvo = list(problema_custodia.alvo)
    esperado = alvo_da_custodia(ordenado, max_alvo)
    if rel.alvo != esperado:
        rel.motivos.append(f"a custódia usou o alvo {rel.alvo}, mas o lote ordenado exige {esperado}")
    vc = validar_trilha(problema_custodia, acoes_custodia)
    rel.acoes_custodia = len(acoes_custodia)
    rel.custodia_ok = vc.valida and rel.alvo == esperado
    if not vc.valida:
        rel.motivos.append(f"custódia: {vc.motivo}")

    # 3. mapa
    t0 = time.perf_counter()
    vm = validar_trilha(problema_mapa, acoes_mapa)
    rel.tempo_validacao_ms = (time.perf_counter() - t0) * 1000
    rel.mapa_ok = vm.valida
    rel.acoes_mapa = len(acoes_mapa)
    rel.energia_consumida = vm.custo
    s = problema_mapa.estado_inicial()
    rel.caminho = [s.posicao]
    for a in acoes_mapa[: vm.passos_aceitos]:       # reexecuta para rotular cada passo
        novo = problema_mapa.resultado(s, a)
        if a.tipo is TipoAcao.MOVER:
            rel.caminho.append(novo.posicao)
        else:
            rel.caminho.append("[" + ",".join(sorted(novo.portas - s.portas)) + "]")
        s = novo
    if busca_mapa is not None:
        rel.estados_explorados = busca_mapa.expandidos
        rel.tempo_busca_ms = busca_mapa.tempo_ms
    if not vm.valida:
        rel.motivos.append(f"mapa: {vm.motivo}")

    # 4. comparação BFS × DFS
    rel.comparacao = comparar_buscas(cenarios)
    return rel


def _ok(b: bool) -> str:
    return "OK" if b else "FALHOU"


def formatar(rel: RelatorioAuditoria) -> str:
    l = [
        "RELATÓRIO DE ENCERRAMENTO — Auditoria de Verídia (dados fictícios)",
        f"Lote {rel.lote} · {rel.n_registros} registros · seed {rel.seed}",
        "",
        f"1. Ordenação ......... {_ok(rel.ordem_ok and rel.integridade_ok)}  "
        f"({rel.algoritmo_ordenacao}; {rel.comparacoes} comparações, {rel.movimentacoes} movimentações)",
        "   zona → seção → horário conferida; nenhum registro perdido ou duplicado"
        if rel.ordem_ok and rel.integridade_ok else "   ver motivos abaixo",
        f"2. Custódia .......... {_ok(rel.custodia_ok)}  ({rel.modo_custodia}; {rel.acoes_custodia} ações)",
        f"   {' → '.join(rel.alvo)}",
        "   revalidada pelas regras da Central de Triagem",
        f"3. Trilha no mapa .... {_ok(rel.mapa_ok)}  ({rel.modo_mapa}; {rel.acoes_mapa} ações, "
        f"energia consumida {rel.energia_consumida})",
        f"   {' → '.join(rel.caminho)}",
    ]
    if rel.estados_explorados is not None:
        l.append(f"   busca: {rel.estados_explorados} estados expandidos em {rel.tempo_busca_ms:.3f} ms")
    l.append(f"   revalidada pelas regras R1–R7 em {rel.tempo_validacao_ms:.3f} ms")
    l += ["", "4. Comparação BFS × DFS (por cenário, ordenada por estados expandidos — Merge Sort)",
          f"   {'cenário':<22} {'algoritmo':<8} {'ações':>5} {'custo':>5} {'expand.':>8} "
          f"{'fronteira':>9} {'ms':>8}"]
    for c in rel.comparacao:
        acoes = c["acoes"] if c["encontrou"] else "—"
        custo = c["custo"] if c["encontrou"] else "—"
        l.append(f"   {c['cenario']:<22} {c['algoritmo']:<8} {acoes:>5} {custo:>5} "
                 f"{c['expandidos']:>8} {c['fronteira_max']:>9} {c['tempo_ms']:>8.3f}")
    l += ["   BFS: menor número de ações. DFS: costuma explorar mais e achar rotas mais longas;",
          "   mais estados possíveis (energia maior) e mais condições (pistas, portas) mudam a árvore de busca."]
    l.append("")
    if rel.consistente:
        l.append("VEREDITO: CONSISTENTE — a trilha decorre das regras e foi revalidada passo a passo.")
    else:
        l.append("VEREDITO: INCONSISTENTE")
        l += [f"  - {m}" for m in rel.motivos]
    return "\n".join(l)


def salvar(rel: RelatorioAuditoria, pasta: Path | None = None) -> Path:
    pasta = Path(pasta) if pasta else PASTA_SAIDA
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"relatorio_auditoria_{rel.lote}.txt"
    caminho.write_text(formatar(rel) + "\n", encoding="utf-8")
    return caminho
