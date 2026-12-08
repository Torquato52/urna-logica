"""Fase 4 — O Cofre dos Estados (ARQUITETURA.md §7, Fase 4; enunciado §8).

Três etapas, todas sobre estados REAIS do mapa, produzidos por uma execução
da BFS (nada de respostas fixas: o gabarito é calculado pela chave e pela AVL).

1. "O estado que parece igual" (§8.2) — o jogo mostra pares de configurações;
   o jogador responde `igual` ou `diferente`. Correto ⇔ chave(s1) == chave(s2).
2. Indexar no cofre — as chaves que a BFS tentou guardar, na ordem em que
   tentou. Para cada uma o jogador prevê `prever nova <rotação>` ou
   `prever repetida`, onde rotação ∈ {nenhuma, LL, RR, LR, RL}. O gabarito
   vem de inserir a chave numa CÓPIA da AVL. Acertou → insere de verdade.
   Errou → dica (o caminho de inserção); no 2º erro na mesma chave o jogo
   mostra a resposta e insere.
3. Prova do cofre — o jogo explora TODO o espaço de estados do mapa com a
   BFS, com e sem o controle de repetidos, e mostra quantas expansões o
   cofre evitou (energia 12: ~240 contra ~30 000). `abrir` conclui.
"""

from __future__ import annotations

import copy
import random

from veridia.dados.carregador import carregar_mapa
from veridia.dominio.acao import Acao, Feedback, TipoAcao
from veridia.dominio.estado_mapa import EstadoMapa, rotulo_chave
from veridia.dominio.progresso import Selo
from veridia.estruturas.avl import AVL
from veridia.fases.base import Comando, Fase, VisaoFase
from veridia.fases.fase3_mapa import ENERGIA_JOGO, ProblemaMapa
from veridia.solver.busca import bfs

SEED_PADRAO = 2042

# Por que um campo diferente faz outra situação (explicação concreta da Fase 4).
POR_QUE_DIFERE = {
    "local": "A equipe está em lugares diferentes, com vizinhos diferentes.",
    "pistas": "Com pistas diferentes a equipe pode passar por lugares diferentes: sem SEQ não entra "
              "no Arquivo Oeste, e sem AUT não consegue liberar a porta PV.",
    "portas": "Com a porta PV liberada a equipe pode entrar no Centro de Validação; sem ela, não.",
    "energia": "Com menos horas de plantão, alguns trajetos deixam de caber no tempo que resta.",
}
ROTACOES = ("nenhuma", "LL", "RR", "LR", "RL")
TIPOS_PAR = ("pistas", "igual", "energia", "portas")

OBJETIVO = (
    "Monte o índice de situações já conferidas pelo verificador (o cofre dos estados, uma AVL).\n"
    "Cada situação (estado) vira uma chave com quatro campos: local, pistas na mão, portas\n"
    "liberadas e energia (horas de plantão). Duas situações só são a mesma se os quatro campos\n"
    "forem iguais; a ordem em que as pistas aparecem não importa. No índice, as chaves são\n"
    "comparadas campo a campo: primeiro o local (A < B < …), depois pistas, portas e energia.\n"
    "• Etapa 1: diga se duas situações são a mesma.\n"
    "• Etapa 2: guarde as chaves no índice, prevendo o que a AVL faz em cada inserção.\n"
    "• Etapa 3: veja quanto trabalho o índice economiza e abra o cofre."
)


def formatar_config(pos: str, pistas: list[str], portas: list[str], energia: int,
                    nome_local: str = "") -> str:
    """Mostra a situação na ordem dada (para testar se o jogador se prende à ordem)."""
    def conjunto(xs: list[str]) -> str:
        return "{" + ", ".join(xs) + "}" if xs else "{} (nenhuma)"
    local = f"{pos} ({nome_local})" if nome_local else pos
    return f"local {local} · pistas {conjunto(pistas)} · portas {conjunto(portas)} · energia {energia} h"


class _ExplorarTudo:
    """Mesmo problema, mas sem objetivo: a busca percorre todo o espaço alcançável."""

    def __init__(self, problema: ProblemaMapa) -> None:
        self._p = problema

    def __getattr__(self, nome):
        return getattr(self._p, nome)

    def objetivo(self, s) -> bool:
        return False


class FaseCofre(Fase):
    numero = 4
    titulo = "O Cofre dos Estados"
    abertura = ""  # texto em veridia/interface/textos.py
    selo_concedido = Selo.MEMORIA

    def __init__(self, cenario: str = "mapa_veridia.json", energia: int = ENERGIA_JOGO,
                 n_pares: int = 4, min_insercoes: int = 7, max_insercoes: int = 12) -> None:
        self.nome_cenario = cenario
        self.energia = energia
        self.n_pares = n_pares
        self.min_insercoes = min_insercoes
        self.max_insercoes = max_insercoes
        self.iniciar()

    # ================================================================ preparação
    def iniciar(self, seed: int | None = None) -> None:
        self.seed = SEED_PADRAO if seed is None else seed
        rng = random.Random(self.seed)
        self.problema = ProblemaMapa.de_cenario(carregar_mapa(self.nome_cenario), self.energia)
        execucao = bfs(self.problema)
        estados = [n.estado for n in execucao.nos_gerados]

        self.pares = self._gerar_pares(rng, estados)
        self.sequencia = self._escolher_sequencia(execucao.sequencia_chaves)
        self.avl = AVL()
        self.etapa = "pares"           # pares → indexar → prova → aberto
        self.i_par = 0
        self.i_chave = 0
        self.erros_na_chave = 0
        self.acertos = 0
        self.erros = 0
        self.prova: dict | None = None

    def _gerar_pares(self, rng: random.Random, estados: list[EstadoMapa]) -> list[dict]:
        """Pares (s, t) a partir de estados alcançados. O primeiro é sempre o
        enigma do enunciado §8.2 (mesmo vértice, pistas diferentes)."""
        com_pistas = [s for s in estados if s.pistas]
        tipos = list(TIPOS_PAR)
        rng.shuffle(tipos)
        tipos.remove("pistas")
        tipos = ["pistas"] + tipos
        while len(tipos) < self.n_pares:
            tipos.append(rng.choice(TIPOS_PAR))
        pares = []
        for tipo in tipos[: self.n_pares]:
            s = rng.choice(com_pistas)
            pistas_t, portas_t, energia_t = set(s.pistas), set(s.portas), s.energia
            if tipo == "pistas":
                pistas_t.discard(rng.choice(sorted(s.pistas)))
            elif tipo == "energia":
                energia_t += rng.choice((-1, 1))
            elif tipo == "portas":
                portas_t ^= {"PV"}
            t = EstadoMapa(s.posicao, frozenset(pistas_t), frozenset(portas_t), energia_t)
            # a 2ª configuração lista os conjuntos em ordem inversa: ordem não importa
            pares.append({
                "s": s, "t": t,
                "texto_s": formatar_config(s.posicao, sorted(s.pistas), sorted(s.portas), s.energia,
                                           self.problema.grafo.vertice(s.posicao).nome),
                "texto_t": formatar_config(t.posicao, sorted(t.pistas, reverse=True),
                                           sorted(t.portas, reverse=True), t.energia,
                                           self.problema.grafo.vertice(t.posicao).nome),
            })
        return pares

    def _escolher_sequencia(self, chaves: list) -> list:
        """Menor prefixo das chaves da BFS (≥ min_insercoes) que contenha pelo
        menos uma repetida e uma rotação — para que as duas situações apareçam."""
        teste = AVL()
        viu_rep = viu_rot = False
        for i, k in enumerate(chaves[: self.max_insercoes]):
            if not teste.inserir(k):
                viu_rep = True
            if teste.ultima_insercao_rotacoes:
                viu_rot = True
            if i + 1 >= self.min_insercoes and viu_rep and viu_rot:
                return chaves[: i + 1]
        return chaves[: self.max_insercoes]

    # ================================================================ comandos
    def comandos_disponiveis(self) -> list[Comando]:
        return [
            Comando("igual", "igual", "etapa 1: as duas situações são o mesmo estado"),
            Comando("diferente", "diferente", "etapa 1: são estados diferentes"),
            Comando("prever", "prever nova <nenhuma|LL|RR|LR|RL>",
                    "etapa 2: a chave é nova e causa essa rotação"),
            Comando("prever", "prever repetida", "etapa 2: a chave já está no cofre (índice)"),
            Comando("abrir", "abrir", "etapa 3: abre o cofre"),
        ]

    def concluida(self) -> bool:
        return self.etapa == "aberto"

    def tentar(self, acao: Acao) -> Feedback:
        if acao.tipo is TipoAcao.DESFAZER:
            return self.desfazer()
        etapa_da_acao = {TipoAcao.IGUAL: "pares", TipoAcao.DIFERENTE: "pares",
                         TipoAcao.PREVER: "indexar", TipoAcao.ABRIR: "prova"}
        if acao.tipo not in etapa_da_acao:
            return Feedback(False, f"A ação '{acao.tipo.value}' não existe nesta fase. Digite 'ajuda'.")
        if self.etapa == "aberto":
            return Feedback(False, "O cofre já está aberto.")
        if etapa_da_acao[acao.tipo] != self.etapa:
            return Feedback(False, f"Agora é a etapa '{self.etapa}'. {self._instrucao()}")
        if acao.tipo is TipoAcao.ABRIR:
            self.etapa = "aberto"
            return Feedback(True, (f"O cofre se abre: a memória do sistema está organizada.\n"
                                   f"Com o índice, o verificador reconhece cada situação já conferida "
                                   f"e não refaz esse trabalho.\n"
                                   f"Previsões: {self.acertos} acertos, {self.erros} erros.\n"
                                   f"Você recuperou o {self.selo_concedido.value}."), True)
        if acao.tipo is TipoAcao.PREVER:
            return self._prever(acao.args)
        return self._responder_par(acao.tipo is TipoAcao.IGUAL)

    def desfazer(self) -> Feedback:
        return Feedback(False, "Nada a desfazer: o cofre só registra; use 'reiniciar' para recomeçar a fase.")

    def _instrucao(self) -> str:
        return {
            "pares": "Responda 'igual' ou 'diferente'.",
            "indexar": "Use 'prever nova <rotação>' ou 'prever repetida'.",
            "prova": "Digite 'abrir'.",
        }.get(self.etapa, "")

    # ---------------------------------------------------------------- etapa 1
    def _responder_par(self, disse_igual: bool) -> Feedback:
        par = self.pares[self.i_par]
        ks, kt = par["s"].chave(), par["t"].chave()
        iguais = ks == kt
        certo = disse_igual == iguais
        if certo:
            self.acertos += 1
        else:
            self.erros += 1
        if iguais:
            explic = (f"As chaves são idênticas: {rotulo_chave(ks)}. A ordem em que pistas ou portas "
                      f"aparecem não importa — a chave usa os conjuntos ordenados. É a mesma situação: "
                      f"o verificador só precisa conferi-la uma vez.")
        else:
            campo = next(n for n, a, b in zip(("local", "pistas", "portas", "energia"), ks, kt) if a != b)
            explic = (f"As chaves diferem em {campo}: {rotulo_chave(ks)} ≠ {rotulo_chave(kt)}. "
                      f"{POR_QUE_DIFERE[campo]} Por isso o verificador precisa conferir as duas.")
        msg = ("Correto! " if certo else "Não. ") + explic
        self.i_par += 1
        if self.i_par >= len(self.pares):
            self.etapa = "indexar"
            msg += ("\n\nEtapa 2: agora vamos guardar no cofre (AVL) as chaves das situações que o "
                    "verificador (BFS) encontrou, na ordem em que encontrou. Antes de cada inserção, "
                    "preveja o que acontece.")
        return Feedback(True, msg, True)

    # ---------------------------------------------------------------- etapa 2
    def _gabarito(self, chave) -> tuple[str, str]:
        """Insere numa cópia da AVL e observa: ('nova'|'repetida', rotação)."""
        copia = copy.deepcopy(self.avl)
        inseriu = copia.inserir(chave)
        rot = copia.ultima_insercao_rotacoes[0] if copia.ultima_insercao_rotacoes else "nenhuma"
        return ("nova" if inseriu else "repetida"), rot

    def _caminho_insercao(self, chave) -> str:
        partes = []
        no = self.avl.raiz
        while no is not None:
            if chave == no.chave:
                partes.append(f"{rotulo_chave(no.chave)} (é ela!)")
                break
            lado = "esquerda" if chave < no.chave else "direita"
            partes.append(f"{rotulo_chave(no.chave)} → {lado}")
            no = no.esq if lado == "esquerda" else no.dir
        return " · ".join(partes) or "árvore vazia: vira a raiz"

    def _prever(self, args: tuple[str, ...]) -> Feedback:
        uso = "Use: prever nova <nenhuma|LL|RR|LR|RL>  ou  prever repetida."
        if not args or args[0].lower() not in ("nova", "repetida"):
            return Feedback(False, uso)
        tipo = args[0].lower()
        if tipo == "repetida":
            if len(args) > 1 and args[1].lower() != "nenhuma":
                return Feedback(False, "Chave repetida não é inserida, então não há rotação. " + uso)
            rot = "nenhuma"
        else:
            if len(args) != 2:
                return Feedback(False, "Diga também a rotação (ou 'nenhuma'). " + uso)
            rot = args[1].upper() if args[1].lower() != "nenhuma" else "nenhuma"
            if rot not in ROTACOES:
                return Feedback(False, f"Rotação desconhecida '{args[1]}'. " + uso)

        chave = self.sequencia[self.i_chave]
        certo_tipo, certo_rot = self._gabarito(chave)
        if (tipo, rot) == (certo_tipo, certo_rot):
            self.acertos += 1
            return self._inserir_e_avancar(chave, "Correto! ")

        self.erros += 1
        self.erros_na_chave += 1
        if self.erros_na_chave >= 2:
            resposta = certo_tipo + ("" if certo_tipo == "repetida" else f" {certo_rot}")
            return self._inserir_e_avancar(chave, f"Ainda não. A resposta era '{resposta}'. ")
        if tipo != certo_tipo:
            dica = ("Ela já está no cofre — procure-a na árvore." if certo_tipo == "repetida"
                    else "Ela ainda não está no cofre.")
        else:
            dica = ("Insira mentalmente e recalcule os fatores de balanceamento de baixo para cima; "
                    "o primeiro nó com |fb| = 2 indica o caso.")
        return Feedback(False, f"Não é isso. {dica}\nCaminho de inserção: {self._caminho_insercao(chave)}")

    def _inserir_e_avancar(self, chave, prefixo: str) -> Feedback:
        nova = self.avl.inserir(chave, None)
        rot = self.avl.ultima_insercao_rotacoes
        if not nova:
            msg = (f"{prefixo}{rotulo_chave(chave)} já estava no cofre: o verificador (solver) "
                   f"NÃO expande este estado de novo.")
        elif rot:
            msg = f"{prefixo}{rotulo_chave(chave)} inserida com rotação {rot[0]}; a árvore voltou a ficar balanceada."
        else:
            msg = f"{prefixo}{rotulo_chave(chave)} inserida sem rotação."
        self.i_chave += 1
        self.erros_na_chave = 0
        if self.i_chave >= len(self.sequencia):
            self.etapa = "prova"
            self.prova = self._calcular_prova()
            msg += ("\n\nEtapa 3: veja quantas expansões o cofre economiza quando o verificador "
                    "explora todas as situações do mapa, e digite 'abrir'.")
        return Feedback(True, msg, True)

    # ---------------------------------------------------------------- etapa 3
    def _calcular_prova(self) -> dict:
        """Explora TODO o espaço alcançável (sem parar na 1ª solução), com e sem o cofre."""
        tudo = _ExplorarTudo(self.problema)
        com = bfs(tudo)
        sem = bfs(tudo, controlar_repetidos=False, limite_expansoes=500_000)
        return {"com": com, "sem": sem, "energia": self.energia}

    # ================================================================ visão
    def estado_visivel(self) -> VisaoFase:
        e: dict = {"etapa": self.etapa, "acertos": self.acertos, "erros": self.erros,
                   "instrucao": self._instrucao()}
        if self.etapa == "pares":
            par = self.pares[self.i_par]
            e.update(par_num=self.i_par + 1, pares_total=len(self.pares),
                     texto_s=par["texto_s"], texto_t=par["texto_t"])
        if self.etapa in ("indexar", "prova", "aberto"):
            e.update(arvore=self.avl.snapshot_texto(rotulo_chave), altura=self.avl.altura(),
                     tamanho=len(self.avl), rotacoes=dict(self.avl.metricas.rotacoes))
        if self.etapa == "indexar":
            e.update(chave_num=self.i_chave + 1, chaves_total=len(self.sequencia),
                     proxima=rotulo_chave(self.sequencia[self.i_chave]))
        if self.prova:
            e["prova"] = self.prova
        return VisaoFase(titulo=f"Fase {self.numero} — {self.titulo}", objetivo=OBJETIVO, estruturas=e)
