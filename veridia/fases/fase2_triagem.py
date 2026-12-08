"""Fase 2 — A Central de Triagem (ARQUITETURA.md §7, Fase 2; enunciado §6).

Enigma "a sequência de custódia": as evidências chegam numa FILA (E1..E6) e
o jogador deve montar a LISTA de custódia exatamente na sequência-alvo
(ex.: E2 → E4 → E1 → E6), usando uma PILHA temporária para segurar o que
chegou cedo demais e um ARQUIVO para o que não faz parte da custódia.

Estruturas (todas próprias):
    entrada    Fila         — só se mexe na frente (ordem de chegada)
    pilha      Pilha        — guarda temporária, capacidade limitada
    custodia   ListaLigada  — cresce sempre no fim, na ordem do alvo
    arquivo    ListaLigada  — mantido em ordem de id (inserção no MEIO)
    historico  Pilha        — ações válidas, para desfazer (LIFO)

Ações e regras (funções puras pode_*, abaixo):
    aceitar   frente da fila → fim da custódia   se for o próximo esperado
    guardar   frente da fila → topo da pilha     se a pilha não estiver cheia
    retirar   topo da pilha  → fim da custódia   se o topo for o próximo esperado
    arquivar  frente da fila → arquivo           se NÃO fizer parte do alvo

Um único motor de regras (ARQUITETURA.md §1): `ProblemaTriagem.validar` é a
fonte de verdade. O modo manual (FaseTriagem) valida pelo problema e só
então aplica nas estruturas mutáveis; o solver usa o mesmo problema sobre
estados imutáveis (EstadoTriagem). Não há sequência de solução no código.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from veridia.dados.carregador import CenarioCustodia, carregar_custodia
from veridia.dominio.acao import ACEITA, Acao, Feedback, TipoAcao, Validacao, recusa
from veridia.dominio.evidencia import Evidencia
from veridia.dominio.progresso import Selo
from veridia.estruturas import EstruturaVaziaError
from veridia.estruturas.fila import Fila
from veridia.estruturas.lista_ligada import ListaLigada
from veridia.estruturas.pilha import Pilha
from veridia.fases.base import Comando, Fase, VisaoFase

ACOES_TRIAGEM = (TipoAcao.ACEITAR, TipoAcao.GUARDAR, TipoAcao.RETIRAR, TipoAcao.ARQUIVAR)


# ============================================================================
# Regras — funções puras sobre valores simples (testadas isoladamente)
# ============================================================================
def proximo_esperado(n_custodia: int, alvo: Sequence[str]) -> str | None:
    """Id que a custódia espera agora, ou None se ela já está completa."""
    return alvo[n_custodia] if n_custodia < len(alvo) else None


def pode_aceitar(frente: str | None, n_custodia: int, alvo: Sequence[str]) -> Validacao:
    """Frente da fila → custódia: só se for exatamente o próximo esperado."""
    if frente is None:
        return recusa("A fila de entrada está vazia.")
    esperado = proximo_esperado(n_custodia, alvo)
    if esperado is None:
        return recusa("A custódia já está completa.")
    if frente != esperado:
        return recusa(f"{frente} não pode entrar na custódia agora: o próximo esperado é {esperado}.")
    return ACEITA


def pode_guardar(frente: str | None, tam_pilha: int, capacidade: int) -> Validacao:
    """Frente da fila → pilha temporária: só se houver espaço."""
    if frente is None:
        return recusa("A fila de entrada está vazia.")
    if tam_pilha >= capacidade:
        return recusa(f"A pilha temporária está cheia ({tam_pilha}/{capacidade}).")
    return ACEITA


def pode_retirar(topo: str | None, n_custodia: int, alvo: Sequence[str]) -> Validacao:
    """Topo da pilha → custódia: só se o topo for o próximo esperado.

    Só o TOPO pode sair (LIFO): um item enterrado na pilha precisa esperar.
    """
    if topo is None:
        return recusa("A pilha temporária está vazia.")
    esperado = proximo_esperado(n_custodia, alvo)
    if esperado is None:
        return recusa("A custódia já está completa.")
    if topo != esperado:
        return recusa(f"O topo da pilha é {topo}, mas o próximo esperado é {esperado}.")
    return ACEITA


def pode_arquivar(frente: str | None, alvo: Sequence[str]) -> Validacao:
    """Frente da fila → arquivo: proibido descartar evidência que a custódia exige."""
    if frente is None:
        return recusa("A fila de entrada está vazia.")
    if frente in alvo:
        return recusa(f"{frente} faz parte da sequência de custódia e não pode ser arquivada.")
    return ACEITA


def posicao_no_arquivo(arquivo: Sequence[str] | ListaLigada, item: str) -> int:
    """Posição que mantém o arquivo em ordem crescente de id."""
    for i, x in enumerate(arquivo):
        if item < x:
            return i
    return len(arquivo)


# ============================================================================
# Problema (estado imutável) — usado pelo solver e como juiz do modo manual
# ============================================================================
@dataclass(frozen=True, slots=True)
class EstadoTriagem:
    fila: tuple[str, ...]       # frente → fim
    pilha: tuple[str, ...]      # base → topo
    custodia: tuple[str, ...]
    arquivo: tuple[str, ...]    # em ordem de id

    def chave(self) -> tuple:
        """Os quatro conteúdos definem o estado; tuplas de str são comparáveis (AVL)."""
        return (self.fila, self.pilha, self.custodia, self.arquivo)

    @property
    def frente(self) -> str | None:
        return self.fila[0] if self.fila else None

    @property
    def topo(self) -> str | None:
        return self.pilha[-1] if self.pilha else None


class ProblemaTriagem:
    """Implementa solver.problema.Problema[EstadoTriagem]."""

    def __init__(self, cenario: CenarioCustodia) -> None:
        self.cenario = cenario
        self.alvo = tuple(cenario.alvo)
        self.capacidade = cenario.capacidade_pilha

    def estado_inicial(self) -> EstadoTriagem:
        return EstadoTriagem(tuple(e.id for e in self.cenario.entrada), (), (), ())

    def candidatas(self, s: EstadoTriagem) -> list[Acao]:
        return [Acao(t) for t in ACOES_TRIAGEM]

    def validar(self, s: EstadoTriagem, a: Acao) -> Validacao:
        n = len(s.custodia)
        if a.tipo is TipoAcao.ACEITAR:
            return pode_aceitar(s.frente, n, self.alvo)
        if a.tipo is TipoAcao.GUARDAR:
            return pode_guardar(s.frente, len(s.pilha), self.capacidade)
        if a.tipo is TipoAcao.RETIRAR:
            return pode_retirar(s.topo, n, self.alvo)
        if a.tipo is TipoAcao.ARQUIVAR:
            return pode_arquivar(s.frente, self.alvo)
        return recusa(f"A ação '{a.tipo.value}' não existe nesta fase.")

    def resultado(self, s: EstadoTriagem, a: Acao) -> EstadoTriagem:
        """Pré-condição: validar(s, a).ok."""
        if a.tipo is TipoAcao.ACEITAR:
            return EstadoTriagem(s.fila[1:], s.pilha, s.custodia + (s.fila[0],), s.arquivo)
        if a.tipo is TipoAcao.GUARDAR:
            return EstadoTriagem(s.fila[1:], s.pilha + (s.fila[0],), s.custodia, s.arquivo)
        if a.tipo is TipoAcao.RETIRAR:
            return EstadoTriagem(s.fila, s.pilha[:-1], s.custodia + (s.pilha[-1],), s.arquivo)
        if a.tipo is TipoAcao.ARQUIVAR:
            i = posicao_no_arquivo(s.arquivo, s.fila[0])
            return EstadoTriagem(s.fila[1:], s.pilha, s.custodia,
                                 s.arquivo[:i] + (s.fila[0],) + s.arquivo[i:])
        raise ValueError(f"ação inválida: {a}")

    def custo(self, s: EstadoTriagem, a: Acao) -> int:
        return 1

    def objetivo(self, s: EstadoTriagem) -> bool:
        return s.custodia == self.alvo

    def chave(self, s: EstadoTriagem) -> tuple:
        return s.chave()

    def rotulo(self, s: EstadoTriagem) -> str:
        """Forma compacta: fila|pilha(base→topo)|custódia|arquivo."""
        return "|".join(",".join(x) or "-" for x in s.chave())


# ============================================================================
# Fase jogável (estruturas mutáveis)
# ============================================================================
OBJETIVO = (
    "Lance no livro de custódia (lista ligada) os documentos exatamente na sequência-alvo.\n"
    "Os documentos chegam por ordem de chegada (fila): só dá para pegar o da FRENTE.\n"
    "Você pode deixar documentos de lado numa pilha sobre a mesa, até o limite dela;\n"
    "só o do TOPO pode ser retomado. Documentos que não fazem parte da sequência\n"
    "(cópias, anotações sem assinatura) vão para o arquivo."
)


@dataclass(frozen=True)
class _Registro:
    """Entrada da pilha de histórico: o que foi feito, com qual item, e onde."""

    tipo: TipoAcao
    item: Evidencia
    posicao_arquivo: int | None = None


class FaseTriagem(Fase):
    numero = 2
    titulo = "A Central de Triagem"
    abertura = ""  # texto em veridia/interface/textos.py
    selo_concedido = Selo.CUSTODIA

    def __init__(self, cenario: str | CenarioCustodia = "custodia_padrao.json") -> None:
        """`cenario` = nome do JSON em cenarios/ ou um CenarioCustodia pronto (Fase 5)."""
        self.nome_cenario = cenario
        self.iniciar()

    # ------------------------------------------------------------ ciclo de vida
    def iniciar(self, seed: int | None = None) -> None:
        """A entrada vem do JSON na ordem dada; a seed não é usada nesta fase."""
        self.seed = seed
        self.cenario = (self.nome_cenario if isinstance(self.nome_cenario, CenarioCustodia)
                        else carregar_custodia(self.nome_cenario))
        self.problema = ProblemaTriagem(self.cenario)
        self.entrada: Fila[Evidencia] = Fila(self.cenario.entrada)
        self.pilha: Pilha[Evidencia] = Pilha()
        self.custodia: ListaLigada[Evidencia] = ListaLigada()
        self.arquivo: ListaLigada[Evidencia] = ListaLigada()
        self.historico: Pilha[_Registro] = Pilha()

    def comandos_disponiveis(self) -> list[Comando]:
        return [
            Comando("aceitar", "aceitar", "frente da fila → fim da custódia"),
            Comando("guardar", "guardar", "frente da fila → topo da pilha temporária"),
            Comando("retirar", "retirar", "topo da pilha → fim da custódia"),
            Comando("arquivar", "arquivar", "frente da fila → arquivo (fora da custódia)"),
            Comando("desfazer", "desfazer", "desfaz a última ação válida"),
        ]

    def concluida(self) -> bool:
        return self.problema.objetivo(self.snapshot())

    def acoes_feitas(self) -> list[Acao]:
        """Ações válidas aplicadas até agora, na ordem (lidas da pilha de histórico)."""
        return [Acao(r.tipo) for r in self.historico][::-1]

    def snapshot(self) -> EstadoTriagem:
        """Fotografia imutável das estruturas (o que o Problema julga)."""
        return EstadoTriagem(
            fila=tuple(e.id for e in self.entrada),
            pilha=tuple(e.id for e in self.pilha)[::-1],   # Pilha itera topo→base
            custodia=tuple(e.id for e in self.custodia),
            arquivo=tuple(e.id for e in self.arquivo),
        )

    # ------------------------------------------------------------ ações
    def tentar(self, acao: Acao) -> Feedback:
        if acao.tipo is TipoAcao.DESFAZER:
            return self.desfazer()
        if acao.tipo not in ACOES_TRIAGEM:
            return Feedback(False, f"A ação '{acao.tipo.value}' não existe nesta fase. Digite 'ajuda'.")

        s = self.snapshot()
        movido = s.topo if acao.tipo is TipoAcao.RETIRAR else s.frente
        if acao.args:  # o jogador pode nomear a evidência: "aceitar E2"
            if len(acao.args) > 1:
                return Feedback(False, f"Use: {acao.tipo.value}  ou  {acao.tipo.value} <evidência>.")
            nomeado = acao.args[0].upper()
            if movido is not None and nomeado != movido:
                onde = "o topo da pilha" if acao.tipo is TipoAcao.RETIRAR else "a frente da fila"
                return Feedback(False, f"Agora só dá para mover {onde} ({movido}), não {nomeado}.")

        v = self.problema.validar(s, Acao(acao.tipo))
        if not v.ok:
            return Feedback(False, v.motivo + self._dica_sem_saida())

        msg = self._aplicar(acao.tipo)
        if self.concluida():
            msg += (f"\nCustódia completa: {' → '.join(self.problema.alvo)}."
                    f"\nVocê recuperou o {self.selo_concedido.value}.")
        else:
            msg += self._dica_sem_saida()
        return Feedback(True, msg, True)

    def _aplicar(self, tipo: TipoAcao) -> str:
        """Aplica uma ação JÁ VALIDADA nas estruturas e registra no histórico."""
        if tipo is TipoAcao.ACEITAR:
            e = self.entrada.dequeue()
            self.custodia.inserir_fim(e)
            self.historico.push(_Registro(tipo, e))
            return f"{e} aceita na custódia."
        if tipo is TipoAcao.GUARDAR:
            e = self.entrada.dequeue()
            self.pilha.push(e)
            self.historico.push(_Registro(tipo, e))
            return f"{e} guardada na pilha temporária."
        if tipo is TipoAcao.RETIRAR:
            e = self.pilha.pop()
            self.custodia.inserir_fim(e)
            self.historico.push(_Registro(tipo, e))
            return f"{e} retirada da pilha e aceita na custódia."
        if tipo is TipoAcao.ARQUIVAR:
            e = self.entrada.dequeue()
            i = posicao_no_arquivo([x.id for x in self.arquivo], e.id)
            self.arquivo.inserir_posicao(i, e)
            self.historico.push(_Registro(tipo, e, i))
            return f"{e} arquivada (posição {i + 1} do arquivo, em ordem de id)."
        raise AssertionError(tipo)

    def desfazer(self) -> Feedback:
        """Desfaz a ação válida mais recente aplicando a sua inversa (LIFO)."""
        try:
            r = self.historico.pop()
        except EstruturaVaziaError:
            return Feedback(False, "Nada para desfazer.")
        if r.tipo is TipoAcao.ACEITAR:
            self.entrada.devolver_frente(self.custodia.remover_fim())
        elif r.tipo is TipoAcao.GUARDAR:
            self.entrada.devolver_frente(self.pilha.pop())
        elif r.tipo is TipoAcao.RETIRAR:
            self.pilha.push(self.custodia.remover_fim())
        elif r.tipo is TipoAcao.ARQUIVAR:
            self.entrada.devolver_frente(self.arquivo.remover_posicao(r.posicao_arquivo))
        return Feedback(True, f"Desfeito: {r.tipo.value} {r.item}.", True)

    def _dica_sem_saida(self) -> str:
        """Se não resta nenhuma jogada válida (e não venceu), sugere desfazer."""
        s = self.snapshot()
        if self.problema.objetivo(s):
            return ""
        if any(self.problema.validar(s, a).ok for a in self.problema.candidatas(s)):
            return ""
        return "\nNenhuma jogada válida resta neste estado: use 'desfazer' ou 'reiniciar'."

    # ------------------------------------------------------------ visão
    def estado_visivel(self) -> VisaoFase:
        s = self.snapshot()
        return VisaoFase(
            titulo=f"Fase {self.numero} — {self.titulo}",
            objetivo=OBJETIVO,
            estruturas={
                "alvo": self.problema.alvo,
                "proximo": proximo_esperado(len(s.custodia), self.problema.alvo),
                "fila": s.fila,
                "pilha_topo_base": s.pilha[::-1],
                "capacidade": self.problema.capacidade,
                "custodia": s.custodia,
                "arquivo": s.arquivo,
                "historico": len(self.historico),
                "descricoes": {e.id: e.descricao for e in self.cenario.entrada},
            },
        )
