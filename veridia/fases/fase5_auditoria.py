"""Fase 5 — A Auditoria Final (ARQUITETURA.md §7, Fase 5; enunciado §9).

Integra as fases anteriores numa trilha única, REUSANDO os mesmos motores:

    lote      o jogador escolhe um lote (Z01, Z02, Z03…); ele chega embaralhado (seed)
    ordenar   Bubble/Merge/Quick pela chave da auditoria (Fase 1)
    custodia  os primeiros registros CONFERIDOS do lote ordenado viram a
              sequência-alvo; as evidências do lote chegam numa fila
              embaralhada — FaseTriagem (Fase 2), manual ou `resolver`
    mapa      FaseMapa (Fase 3), manual ou `resolver bfs|dfs|dfs-rec`
    relatorio gerar_relatorio() refaz TODAS as verificações pelas regras e
              compara BFS × DFS; CONSISTENTE → Selo da Verificação

A fila da custódia é embaralhada com a seed e conferida pelo solver antes de
ser entregue: se não houver solução, re-embaralha com seed+1 (gerador de
enigma com verificador automático de solução — bônus §18).
"""

from __future__ import annotations

from pathlib import Path

from veridia.algoritmos.chaves import chave_auditoria
from veridia.algoritmos.metricas import ContadorOrdenacao
from veridia.algoritmos.ordenacao import ALGORITMOS, merge_sort
from veridia.dados.carregador import CenarioCustodia, carregar_registros
from veridia.dados.gerador import embaralhar
from veridia.dominio.acao import Acao, Feedback, TipoAcao
from veridia.dominio.evidencia import Evidencia
from veridia.dominio.progresso import Selo
from veridia.dominio.registro import Registro, StatusRegistro
from veridia.fases.base import Comando, Fase, VisaoFase
from veridia.fases.fase2_triagem import ACOES_TRIAGEM, FaseTriagem, ProblemaTriagem
from veridia.fases.fase3_mapa import ENERGIA_JOGO, FaseMapa
from veridia.relatorios import auditoria
from veridia.solver.busca import ALGORITMOS_BUSCA, bfs

SEED_PADRAO = 2042
ETAPAS = ("lote", "ordenar", "custodia", "mapa", "relatorio", "fim")
NOMES_ETAPAS = {"lote": "Lote", "ordenar": "Ordenação", "custodia": "Custódia",
                "mapa": "Mapa", "relatorio": "Relatório"}

OBJETIVO = (
    "Escolha o lote de uma zona e faça a auditoria completa: ordene os registros, lance no livro\n"
    "de custódia os que já foram conferidos, leve a equipe até o Centro de Validação e emita o\n"
    "parecer (relatório de encerramento). Em cada etapa você pode jogar ou pedir ao verificador\n"
    "automático ('resolver', com BFS ou DFS). O parecer não confia na tela: refaz todas as\n"
    "conferências pelas mesmas regras."
)


def entrada_soluvel(lote: list[Registro], alvo: list[str], capacidade: int,
                    seed: int, tentativas: int = 50) -> tuple[CenarioCustodia, int]:
    """Embaralha as evidências do lote e garante, pela BFS, que a custódia tem solução."""
    evid = [Evidencia(r.id_registro, str(r), r.id_registro) for r in lote]
    for k in range(tentativas):
        ordem = embaralhar(evid, seed + k)
        cen = CenarioCustodia(nome=f"custódia do lote", entrada=ordem, alvo=list(alvo),
                              capacidade_pilha=capacidade)
        if bfs(ProblemaTriagem(cen)).encontrou:
            return cen, seed + k
    raise RuntimeError("nenhuma ordem de chegada solúvel encontrada")   # não ocorre com cap ≥ 1


def _exigir(fb: Feedback) -> None:
    """A solução do solver é reaplicada pelo modo manual; uma recusa seria um bug."""
    if not fb.aceita:
        raise RuntimeError(f"solução do solver recusada pelas regras: {fb.mensagem}")


class FaseAuditoria(Fase):
    numero = 5
    titulo = "A Auditoria Final"
    abertura = ""  # texto em veridia/interface/textos.py
    selo_concedido = Selo.VERIFICACAO

    def __init__(self, energia: int = ENERGIA_JOGO, max_alvo: int = 4,
                 capacidade_pilha: int = 3, pasta_saida: Path | None = None) -> None:
        self.energia = energia
        self.max_alvo = max_alvo
        self.capacidade = capacidade_pilha
        self.pasta_saida = pasta_saida
        self.iniciar()

    # ================================================================ ciclo de vida
    def iniciar(self, seed: int | None = None) -> None:
        self.seed = SEED_PADRAO if seed is None else seed
        self.registros = carregar_registros()
        nomes: list[str] = []
        for r in self.registros:
            if r.lote and r.lote not in nomes:
                nomes.append(r.lote)
        self.lotes = merge_sort(nomes, lambda x: x)
        self.etapa = "lote"
        self.lote: str | None = None
        self.lote_original: list[Registro] = []
        self.lote_ordenado: list[Registro] = []
        self.ordenacao: dict | None = None
        self.triagem: FaseTriagem | None = None
        self.seed_custodia: int | None = None
        self.modo_custodia = ""
        self.mapa: FaseMapa | None = None
        self.modo_mapa = ""
        self.busca_mapa = None
        self.relatorio: auditoria.RelatorioAuditoria | None = None
        self.arquivo_relatorio: Path | None = None

    def comandos_disponiveis(self) -> list[Comando]:
        return [
            Comando("lote", "lote <nome>", f"escolhe o lote ({', '.join(self.lotes)})"),
            Comando("ordenar", "ordenar <bubble|merge|quick>", "ordena o lote (zona → seção → horário)"),
            Comando("aceitar", "aceitar | guardar | retirar | arquivar", "custódia (como na Fase 2)"),
            Comando("mover", "mover <local> | ativar", "mapa (como na Fase 3)"),
            Comando("resolver", "resolver [bfs|dfs|dfs-rec]", "o solver faz a custódia ou o mapa por você"),
            Comando("relatorio", "relatorio", "gera e revalida o relatório de encerramento"),
            Comando("desfazer", "desfazer", "desfaz a última ação da custódia ou do mapa"),
        ]

    def concluida(self) -> bool:
        return self.etapa == "fim"

    # ================================================================ ações
    def tentar(self, acao: Acao) -> Feedback:
        t = acao.tipo
        if t is TipoAcao.DESFAZER:
            return self.desfazer()
        if self.etapa == "fim":
            return Feedback(False, "A auditoria já foi concluída.")
        if t is TipoAcao.LOTE:
            return self._escolher_lote(acao.args)
        if t is TipoAcao.ORDENAR:
            return self._ordenar(acao.args)
        if t in ACOES_TRIAGEM:
            return self._custodia(acao)
        if t in (TipoAcao.MOVER, TipoAcao.ATIVAR):
            return self._mapa(acao)
        if t is TipoAcao.RESOLVER:
            return self._resolver(acao.args)
        if t is TipoAcao.RELATORIO:
            return self._relatorio()
        return Feedback(False, f"A ação '{t.value}' não existe nesta fase. Digite 'ajuda'.")

    def _fora_de_etapa(self, esperada: str) -> Feedback | None:
        if self.etapa != esperada:
            return Feedback(False, f"Agora a etapa é '{NOMES_ETAPAS.get(self.etapa, self.etapa)}'. "
                                   f"{self._instrucao()}")
        return None

    def _instrucao(self) -> str:
        return {
            "lote": f"Escolha um lote: lote {self.lotes[0] if self.lotes else ''}",
            "ordenar": "Ordene o lote: ordenar merge (ou bubble/quick); 'lote <nome>' troca o lote.",
            "custodia": "Monte a custódia: aceitar/guardar/retirar/arquivar, ou 'resolver'.",
            "mapa": "Percorra o mapa: mover <local>/ativar, ou 'resolver'.",
            "relatorio": "Gere o relatório: relatorio",
        }.get(self.etapa, "")

    # ---------------------------------------------------------------- lote e ordenação
    def _escolher_lote(self, args: tuple[str, ...]) -> Feedback:
        if self.etapa not in ("lote", "ordenar"):
            return Feedback(False, "O lote só pode ser trocado antes da ordenação; use 'reiniciar'.")
        if len(args) != 1:
            return Feedback(False, f"Use: lote <nome>. Lotes: {', '.join(self.lotes)}.")
        nome = args[0].upper()
        if nome.isdigit():
            nome = f"Z{int(nome):02d}"
        if nome not in self.lotes:
            return Feedback(False, f"Lote desconhecido '{args[0]}'. Lotes: {', '.join(self.lotes)}.")
        do_lote = [r for r in self.registros if r.lote == nome]
        if not any(r.status is StatusRegistro.CONFERIDO for r in do_lote):
            return Feedback(False, f"O lote {nome} não tem registros conferidos para a custódia.")
        self.lote = nome
        self.lote_original = embaralhar(do_lote, self.seed)
        self.etapa = "ordenar"
        return Feedback(True, f"Lote {nome} selecionado: {len(do_lote)} registros, chegaram embaralhados.", True)

    def _ordenar(self, args: tuple[str, ...]) -> Feedback:
        if (f := self._fora_de_etapa("ordenar")) is not None:
            return f
        if len(args) != 1 or args[0].lower() not in ALGORITMOS:
            return Feedback(False, "Use: ordenar bubble | ordenar merge | ordenar quick.")
        nome = args[0].lower()
        m = ContadorOrdenacao()
        self.lote_ordenado = ALGORITMOS[nome](self.lote_original, chave_auditoria, m)
        self.ordenacao = {"algoritmo": f"{nome.capitalize()} Sort", "comparacoes": m.comparacoes,
                          "movimentacoes": m.movimentacoes, "tempo_ms": m.tempo_ms}
        alvo = auditoria.alvo_da_custodia(self.lote_ordenado, self.max_alvo)
        cen, self.seed_custodia = entrada_soluvel(self.lote_ordenado, alvo, self.capacidade, self.seed)
        self.triagem = FaseTriagem(cen)
        self.etapa = "custodia"
        return Feedback(True, (
            f"Lote ordenado com {nome.capitalize()} Sort ({m.comparacoes} comparações).\n"
            f"Os {len(alvo)} primeiros registros CONFERIDOS definem a custódia: {' → '.join(alvo)}.\n"
            f"As {len(cen.entrada)} evidências do lote chegaram à Central de Triagem."), True)

    # ---------------------------------------------------------------- custódia
    def _custodia(self, acao: Acao) -> Feedback:
        if (f := self._fora_de_etapa("custodia")) is not None:
            return f
        fb = self.triagem.tentar(acao)
        if self.triagem.concluida():
            self.modo_custodia = self.modo_custodia or "manual"
            return self._avancar_para_mapa(fb.mensagem.split("\nVocê recuperou")[0])
        return fb

    def _avancar_para_mapa(self, msg: str) -> Feedback:
        self.mapa = FaseMapa(energia=self.energia)
        self.etapa = "mapa"
        return Feedback(True, msg + "\nCustódia concluída. Agora leve a trilha até o Centro de Validação.", True)

    # ---------------------------------------------------------------- mapa
    def _mapa(self, acao: Acao) -> Feedback:
        if (f := self._fora_de_etapa("mapa")) is not None:
            return f
        fb = self.mapa.tentar(acao)
        if self.mapa.concluida():
            self.modo_mapa = self.modo_mapa or "manual"
            self.etapa = "relatorio"
            texto = fb.mensagem.split("\nVocê recuperou")[0]
            return Feedback(True, texto + "\nTrilha completa. Digite 'relatorio' para encerrar a auditoria.", True)
        return fb

    # ---------------------------------------------------------------- solver
    def _resolver(self, args: tuple[str, ...]) -> Feedback:
        nome = args[0].lower() if args else "bfs"
        if nome not in ALGORITMOS_BUSCA or len(args) > 1:
            return Feedback(False, "Use: resolver  ou  resolver bfs | dfs | dfs-rec.")
        busca = ALGORITMOS_BUSCA[nome]
        if self.etapa == "custodia":
            r = busca(self.triagem.problema)
            self.triagem.reiniciar()
            for a in r.acoes:                       # aplica pelas mesmas regras do jogo
                _exigir(self.triagem.tentar(a))
            self.modo_custodia = f"solver {r.algoritmo}"
            return self._avancar_para_mapa(
                f"{r.algoritmo} resolveu a custódia em {r.num_acoes} ações "
                f"({r.expandidos} estados expandidos): {' → '.join(str(a) for a in r.acoes)}.")
        if self.etapa == "mapa":
            r = busca(self.mapa.problema)
            if not r.encontrou:
                return Feedback(False, f"{r.algoritmo} não encontrou rota com {self.energia} h de plantão (energia {self.energia}).")
            self.mapa.reiniciar()
            for a in r.acoes:
                _exigir(self.mapa.tentar(a))
            self.modo_mapa = f"solver {r.algoritmo}"
            self.busca_mapa = r
            self.etapa = "relatorio"
            return Feedback(True, (
                f"{r.algoritmo} encontrou a rota: {' → '.join(str(a) for a in r.acoes)}\n"
                f"{r.num_acoes} ações, custo {r.custo}, {r.expandidos} estados expandidos, "
                f"{r.tempo_ms:.3f} ms.\nDigite 'relatorio' para encerrar a auditoria."), True)
        return Feedback(False, f"Não há o que resolver na etapa '{NOMES_ETAPAS.get(self.etapa)}'. "
                               f"{self._instrucao()}")

    # ---------------------------------------------------------------- relatório
    def _relatorio(self) -> Feedback:
        if (f := self._fora_de_etapa("relatorio")) is not None:
            return f
        self.relatorio = auditoria.gerar_relatorio(
            lote=self.lote, seed=self.seed, original=self.lote_original,
            ordenado=self.lote_ordenado, algoritmo_ordenacao=self.ordenacao["algoritmo"],
            comparacoes=self.ordenacao["comparacoes"], movimentacoes=self.ordenacao["movimentacoes"],
            max_alvo=self.max_alvo,
            problema_custodia=self.triagem.problema, acoes_custodia=self.triagem.acoes_feitas(),
            modo_custodia=self.modo_custodia,
            problema_mapa=self.mapa.problema, acoes_mapa=self.mapa.acoes_feitas(),
            modo_mapa=self.modo_mapa, busca_mapa=self.busca_mapa,
        )
        self.arquivo_relatorio = auditoria.salvar(self.relatorio, self.pasta_saida)
        texto = auditoria.formatar(self.relatorio) + f"\n\n(relatório salvo em {self.arquivo_relatorio})"
        if self.relatorio.consistente:
            self.etapa = "fim"
            return Feedback(True, texto + f"\nVocê recuperou o {self.selo_concedido.value}.", True)
        return Feedback(False, texto, True)

    # ---------------------------------------------------------------- desfazer
    def desfazer(self) -> Feedback:
        if self.etapa == "custodia":
            return self.triagem.desfazer()
        if self.etapa == "mapa":
            return self.mapa.desfazer()
        return Feedback(False, "Nada a desfazer nesta etapa; use 'reiniciar' para recomeçar a auditoria.")

    # ================================================================ visão
    def estado_visivel(self) -> VisaoFase:
        e: dict = {
            "etapa": self.etapa,
            "progresso": [(NOMES_ETAPAS[x], ETAPAS.index(self.etapa) > ETAPAS.index(x), x == self.etapa)
                          for x in ETAPAS[:-1]],
            "instrucao": self._instrucao(),
            "lotes": [(n, sum(r.lote == n for r in self.registros),
                       sum(r.lote == n and r.status is StatusRegistro.CONFERIDO for r in self.registros))
                      for n in self.lotes],
            "lote": self.lote, "seed": self.seed,
        }
        if self.etapa == "ordenar":
            e["registros"] = self.lote_original
        if self.etapa == "custodia":
            e["sub"] = (2, self.triagem.estado_visivel())
        if self.etapa == "mapa":
            v = self.mapa.estado_visivel()
            e["sub"] = (3, v)
            e["grafo"], e["estado"] = v.estruturas["grafo"], v.estruturas["estado"]
        if self.arquivo_relatorio is not None:
            e["arquivo_relatorio"] = str(self.arquivo_relatorio)
        return VisaoFase(titulo=f"Fase {self.numero} — {self.titulo}", objetivo=OBJETIVO, estruturas=e)
