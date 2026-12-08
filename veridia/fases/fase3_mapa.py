"""Fase 3 — O Mapa das Seções (ARQUITETURA.md §7, Fase 3; enunciado §7).

Este módulo contém o `ProblemaMapa`: as regras R1–R7 do mapa sobre o estado
(posição, pistas, portas, energia). É o MESMO problema usado pelo jogo manual
(FaseMapa, abaixo), pelo solver (BFS/DFS) e pelo validador de trilha.

Regras formais (enunciado §7.5 traduzido):
    R1  mover(v) exige aresta {pos, v} existente e ativa
    R2  se a aresta exige a pista p, p ∈ pistas      ("Arquivo Oeste só após a pista de sequência")
    R3  se a aresta exige a porta q, q ∈ portas
    R4  energia ≥ custo da aresta; ao mover, energia −= custo
    R5  ao entrar em v com pista p, pistas ∪= {p}   (automático; vale também no início)
    R6  ativar(q) exige: terminal de q em pos, pista de ativação (AUT) ∈ pistas,
        q ∉ portas, energia ≥ custo de ativação    ("passar por um ponto de autenticação")
    R7  objetivo: pos == destino (só alcançável depois de R6, por causa de R3)
"""

from __future__ import annotations

from veridia.dados.carregador import CenarioMapa, carregar_mapa
from veridia.dominio.acao import ACEITA, Acao, Feedback, TipoAcao, Validacao, recusa
from veridia.dominio.estado_mapa import ChaveEstado, EstadoMapa
from veridia.dominio.progresso import Selo
from veridia.estruturas.avl import AVL
from veridia.estruturas.grafo import Grafo
from veridia.estruturas.pilha import Pilha
from veridia.fases.base import Comando, Fase, VisaoFase
from veridia.solver.busca import bfs


class ProblemaMapa:
    """Implementa solver.problema.Problema[EstadoMapa] para o mapa."""

    def __init__(self, grafo: Grafo, inicio: str, destino: str,
                 energia_inicial: int, pista_ativacao: str = "AUT",
                 custo_ativacao: int = 1, nomes: dict[str, str] | None = None) -> None:
        self.grafo = grafo
        self.nomes = dict(nomes or {})   # código de pista/porta → o que ele é na história
        self.inicio = inicio
        self.destino = destino
        self.energia_inicial = energia_inicial
        self.pista_ativacao = pista_ativacao
        self.custo_ativacao = custo_ativacao

    @classmethod
    def de_cenario(cls, c: CenarioMapa, energia: int | None = None) -> ProblemaMapa:
        return cls(c.grafo, c.inicio, c.destino,
                   c.energia_padrao if energia is None else energia, nomes=c.nomes)

    # ------------------------------------------------------------ Problema
    def estado_inicial(self) -> EstadoMapa:
        pista = self.grafo.vertice(self.inicio).pista            # R5 no ponto de partida
        return EstadoMapa(self.inicio, frozenset({pista} if pista else ()),
                          frozenset(), self.energia_inicial)

    def candidatas(self, s: EstadoMapa) -> list[Acao]:
        """Mover para cada vizinho (em ordem de id) e, se houver terminal, ativá-lo."""
        cands = [Acao(TipoAcao.MOVER, (a.outro_lado(s.posicao),))
                 for a in self.grafo.vizinhos(s.posicao)]
        porta = self.grafo.vertice(s.posicao).terminal_porta
        if porta:
            cands.append(Acao(TipoAcao.ATIVAR, (porta,)))
        return cands

    def validar(self, s: EstadoMapa, a: Acao) -> Validacao:
        if a.tipo is TipoAcao.MOVER:
            return self._validar_mover(s, a)
        if a.tipo is TipoAcao.ATIVAR:
            return self._validar_ativar(s, a)
        return recusa(f"A ação '{a.tipo.value}' não existe nesta fase.")

    def _nome(self, vid: str) -> str:
        return f"{vid} ({self.grafo.vertice(vid).nome})" if self.grafo.tem_vertice(vid) else vid

    def descrever(self, codigo: str) -> str:
        """'AUT' → 'AUT (código de autenticação)', se o mapa diz o que o código é."""
        return f"{codigo} ({self.nomes[codigo]})" if codigo in self.nomes else codigo

    def terminal_de(self, porta: str) -> str | None:
        """Id do local onde a porta é liberada."""
        return next((v.id for v in self.grafo.vertices() if v.terminal_porta == porta), None)

    def _validar_mover(self, s: EstadoMapa, a: Acao) -> Validacao:
        if len(a.args) != 1:
            return recusa("Use: mover <vértice>.")
        v = a.args[0].upper()
        if not self.grafo.tem_vertice(v):
            return recusa(f"Não existe o local {v} no mapa.")
        ar = self.grafo.aresta(s.posicao, v)
        if ar is None:                                                         # R1
            return recusa(f"Não há conexão entre {self._nome(s.posicao)} e {self._nome(v)}.")
        if not ar.ativa:                                                       # R1
            return recusa(f"A conexão {s.posicao}–{v} está interrompida.")
        if ar.requer_pista and ar.requer_pista not in s.pistas:               # R2
            return recusa(f"A passagem {s.posicao}–{v} exige a pista {self.descrever(ar.requer_pista)}.")
        if ar.requer_porta and ar.requer_porta not in s.portas:               # R3
            t = self.terminal_de(ar.requer_porta)
            onde = (f"; ela é liberada no terminal de {t} — {self.grafo.vertice(t).nome}"
                    if t else "")
            return recusa(f"A passagem {s.posicao}–{v} está trancada: "
                          f"a porta {ar.requer_porta} ainda não foi ativada{onde}.")
        if s.energia < ar.custo:                                               # R4
            return recusa(f"Energia insuficiente: o trajeto {s.posicao}–{v} leva "
                          f"{ar.custo} h e restam {s.energia} h de plantão.")
        return ACEITA

    def _validar_ativar(self, s: EstadoMapa, a: Acao) -> Validacao:
        terminal = self.grafo.vertice(s.posicao).terminal_porta
        q = a.args[0].upper() if a.args else terminal
        if len(a.args) > 1:
            return recusa("Use: ativar  ou  ativar <porta>.")
        if not terminal:                                                       # R6
            return recusa(f"Não há terminal de porta em {self._nome(s.posicao)}: "
                          f"aqui não há nada para liberar.")
        if q != terminal:                                                      # R6
            return recusa(f"O terminal em {self._nome(s.posicao)} é da porta {terminal}, não {q}.")
        if self.pista_ativacao not in s.pistas:                                # R6
            return recusa(f"O terminal da porta {q} exige a pista {self.descrever(self.pista_ativacao)}.")
        if q in s.portas:                                                      # R6
            return recusa(f"A porta {q} já está ativa.")
        if s.energia < self.custo_ativacao:                                    # R6
            return recusa(f"Energia insuficiente para ativar a porta {q} "
                          f"(leva {self.custo_ativacao} h, restam {s.energia} h de plantão).")
        return ACEITA

    def resultado(self, s: EstadoMapa, a: Acao) -> EstadoMapa:
        """Pré-condição: validar(s, a).ok."""
        if a.tipo is TipoAcao.MOVER:
            v = a.args[0].upper()
            pista = self.grafo.vertice(v).pista                                # R5
            return EstadoMapa(v, s.pistas | ({pista} if pista else frozenset()),
                              s.portas, s.energia - self.grafo.aresta(s.posicao, v).custo)
        if a.tipo is TipoAcao.ATIVAR:
            q = self.grafo.vertice(s.posicao).terminal_porta
            return EstadoMapa(s.posicao, s.pistas, s.portas | {q}, s.energia - self.custo_ativacao)
        raise ValueError(f"ação inválida: {a}")

    def custo(self, s: EstadoMapa, a: Acao) -> int:
        if a.tipo is TipoAcao.MOVER:
            return self.grafo.aresta(s.posicao, a.args[0].upper()).custo
        return self.custo_ativacao

    def objetivo(self, s: EstadoMapa) -> bool:                                 # R7
        return s.posicao == self.destino

    def chave(self, s: EstadoMapa) -> ChaveEstado:
        return s.chave()

    def rotulo(self, s: EstadoMapa) -> str:
        """Forma compacta 'H|AUT,SEQ|PV|5' (posição|pistas|portas|energia)."""
        return s.rotulo_chave()


# ============================================================================
# Fase jogável
# ============================================================================
ENERGIA_JOGO = 12   # folga para um ou dois desvios; com 8 só existe uma rota (modo difícil)

OBJETIVO = (
    "Leve a equipe da Central de Auditoria (A) até o Centro de Validação (F).\n"
    "• Energia = horas que restam no plantão. Cada trajeto gasta as horas marcadas no mapa.\n"
    "• O Centro de Validação tem uma porta trancada (PV). Ela é liberada no terminal do\n"
    "  Posto de Autenticação (H), e o terminal exige o código de autenticação (pista AUT),\n"
    "  que a equipe recebe no cartório da Unidade Leste (D).\n"
    "• O Arquivo Oeste (G) só deixa passar quem traz a planilha de lacres (pista SEQ),\n"
    "  entregue no cartório da Unidade Oeste (E).\n"
    "• O caminho com menos trajetos nem sempre é permitido, nem é o que gasta menos horas."
)


def _sem_energia(s: EstadoMapa) -> tuple:
    """(posição, pistas, portas) — o estado SEM a energia, para detectar desvios inúteis."""
    return s.chave()[:3]


class FaseMapa(Fase):
    """Modo manual da Fase 3. As regras são as do ProblemaMapa (motor único).

    Estruturas: Pilha de (estado anterior, ação) para desfazer; AVL de estados
    explorados (sem a energia) para avisar quando o jogador volta a uma
    configuração que já teve — com energia igual ou maior (desvio inútil).
    """

    numero = 3
    titulo = "O Mapa das Seções"
    abertura = ""  # texto em veridia/interface/textos.py
    selo_concedido = Selo.ROTA

    def __init__(self, cenario: str = "mapa_veridia.json", energia: int | None = ENERGIA_JOGO) -> None:
        """energia=None usa a energia_padrao do próprio mapa (mapas trazidos com --cenario)."""
        self.nome_cenario = cenario
        self.energia = energia
        self.iniciar()

    def iniciar(self, seed: int | None = None) -> None:
        """O mapa vem do JSON; a seed não é usada nesta fase."""
        self.seed = seed
        self.cenario = carregar_mapa(self.nome_cenario)
        if self.energia is None:
            self.energia = self.cenario.energia_padrao
        self.problema = ProblemaMapa.de_cenario(self.cenario, self.energia)
        self.estado = self.problema.estado_inicial()
        self.historico: Pilha[tuple[EstadoMapa, Acao]] = Pilha()
        self.explorados = AVL()
        self._registrar_exploracao(self.estado)

    def comandos_disponiveis(self) -> list[Comando]:
        return [
            Comando("mover", "mover <local>", "a equipe vai até um local vizinho (ex.: mover B)"),
            Comando("ativar", "ativar", "usa o terminal do local atual para liberar a porta"),
            Comando("mapa", "mapa", "mostra o mapa inteiro com as exigências"),
            Comando("desfazer", "desfazer", "volta ao estado anterior (devolve as horas)"),
        ]

    def concluida(self) -> bool:
        return self.problema.objetivo(self.estado)

    def acoes_feitas(self) -> list[Acao]:
        return [a for _, a in self.historico][::-1]          # Pilha itera topo→base

    def _registrar_exploracao(self, s: EstadoMapa) -> str:
        """Guarda o estado na AVL (sem energia). Devolve aviso se já foi explorado."""
        k = _sem_energia(s)
        melhor = self.explorados.buscar(k)
        if melhor is None:
            self.explorados.inserir(k, [s.energia])
            return ""
        if melhor[0] >= s.energia:
            return (f"\nAtenção: você já esteve em {s.posicao} com as mesmas pistas e portas, "
                    f"e com {melhor[0]} h de plantão. Este desvio só gastou tempo.")
        melhor[0] = s.energia
        return ""

    def tentar(self, acao: Acao) -> Feedback:
        if acao.tipo is TipoAcao.DESFAZER:
            return self.desfazer()
        if acao.tipo not in (TipoAcao.MOVER, TipoAcao.ATIVAR):
            return Feedback(False, f"A ação '{acao.tipo.value}' não existe nesta fase. Digite 'ajuda'.")
        if self.concluida():
            return Feedback(False, "A trilha já chegou ao Centro de Validação.")
        v = self.problema.validar(self.estado, acao)
        if not v.ok:
            return Feedback(False, v.motivo + self._dica_sem_saida())

        antes = self.estado
        custo = self.problema.custo(antes, acao)
        self.estado = self.problema.resultado(antes, acao)
        self.historico.push((antes, acao))
        g = self.problema.grafo
        if acao.tipo is TipoAcao.MOVER:
            v_ = g.vertice(self.estado.posicao)
            msg = (f"Você foi para {v_.id} — {v_.nome} "
                   f"(trajeto de {custo} h; restam {self.estado.energia} h).")
            novas = self.estado.pistas - antes.pistas
            for p in sorted(novas):
                msg += f"\nPista coletada: {self.problema.descrever(p)}."
        else:
            q = g.vertice(self.estado.posicao).terminal_porta
            msg = (f"Porta {self.problema.descrever(q)} ativada: o acesso está liberado "
                   f"({custo} h; restam {self.estado.energia} h).")
        msg += self._registrar_exploracao(self.estado)

        if self.concluida():
            msg += self._mensagem_vitoria()
        else:
            msg += self._dica_sem_saida()
        return Feedback(True, msg, True)

    def _mensagem_vitoria(self) -> str:
        acoes = self.acoes_feitas()
        gasto = self.energia - self.estado.energia
        ref = bfs(self.problema)
        return (f"\nA equipe chegou ao {self.problema.grafo.vertice(self.problema.destino).nome}. "
                f"Trilha reconstruída: {len(acoes)} ações, {gasto} h de plantão gastas."
                f"\nPara comparar: a BFS acha uma rota com {ref.num_acoes} ações e custo {ref.custo} h "
                f"(menor número de ações, não necessariamente menor custo)."
                f"\nVocê recuperou o {self.selo_concedido.value}.")

    def _dica_sem_saida(self) -> str:
        s = self.estado
        if self.problema.objetivo(s):
            return ""
        if any(self.problema.validar(s, a).ok for a in self.problema.candidatas(s)):
            return ""
        return (f"\nNenhum movimento possível daqui (restam {s.energia} h de plantão): "
                f"use 'desfazer' ou 'reiniciar'.")

    def desfazer(self) -> Feedback:
        if self.historico.is_empty():
            return Feedback(False, "Nada para desfazer: a equipe ainda está no ponto de partida.")
        anterior, acao = self.historico.pop()
        self.estado = anterior
        return Feedback(True, f"Desfeito: {acao}. As horas do trajeto foram devolvidas.", True)

    def estado_visivel(self) -> VisaoFase:
        return VisaoFase(
            titulo=f"Fase {self.numero} — {self.titulo}",
            objetivo=OBJETIVO,
            estruturas={
                "grafo": self.problema.grafo,
                "estado": self.estado,
                "problema": self.problema,
                "energia_inicial": self.energia,
                "trilha": [self.problema.inicio] + [
                    a.args[0].upper() if a.tipo is TipoAcao.MOVER else "⚿" for a in self.acoes_feitas()
                ],
                "historico": len(self.historico),
                "saidas": [
                    (a, self.problema.validar(self.estado, a))
                    for a in self.problema.candidatas(self.estado)
                ],
            },
        )
