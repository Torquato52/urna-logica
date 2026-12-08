"""Fase 1 — O Arquivo Embaralhado (ARQUITETURA.md §7, Fase 1; enunciado §5).

O jogador recebe o vetor de registros embaralhado (seed reproduzível),
monta um critério (um campo ou chave composta), escolhe Bubble, Merge ou
Quick Sort e envia o lote. A auditoria só aceita o lote ordenado por
zona → seção → horário, sem nenhum registro perdido ou duplicado.

Pode-se ordenar várias vezes seguidas. Isso permite a estratégia "por
passadas" (horário, depois seção, depois zona) — que só funciona com
algoritmo ESTÁVEL. Com Quick Sort ela pode falhar: é o ponto didático.

Desfazer (Pilha): volta o vetor ao estado anterior à última ordenação.
"""

from __future__ import annotations

from veridia.algoritmos.chaves import (
    CAMPOS_AUDITORIA, chave_auditoria, interpretar_campos, montar_chave,
)
from veridia.algoritmos.metricas import ContadorOrdenacao
from veridia.algoritmos.ordenacao import ALGORITMOS, ESTAVEIS
from veridia.algoritmos.verificacao import diferencas, primeira_violacao
from veridia.dados.carregador import carregar_registros
from veridia.dados.gerador import embaralhar, gerar_registros
from veridia.dominio.acao import Acao, Feedback, TipoAcao
from veridia.dominio.progresso import Selo
from veridia.dominio.registro import Registro
from veridia.estruturas.pilha import Pilha
from veridia.fases.base import Comando, Fase, VisaoFase

SEED_PADRAO = 2042

OBJETIVO = (
    "A conferência é feita seção por seção, na ordem em que os dados chegaram. Por isso a\n"
    "auditoria só aceita o lote ordenado por zona, depois por seção e, dentro da mesma seção,\n"
    "por horário. Cuidado: há registros com o mesmo horário em zonas diferentes, então um\n"
    "campo só não basta. Monte o critério (chave composta), escolha um algoritmo e envie o lote."
)


class FaseArquivo(Fase):
    numero = 1
    titulo = "O Arquivo Embaralhado"
    abertura = ""  # texto em veridia/interface/textos.py
    selo_concedido = Selo.ORDEM

    def __init__(self, fonte: str = "arquivo", n: int = 16,
                 arquivo: str = "registros_base.json") -> None:
        """fonte = "arquivo" (registros de `arquivo`) ou "gerar" (n registros por seed)."""
        if fonte not in ("arquivo", "gerar"):
            raise ValueError("fonte deve ser 'arquivo' ou 'gerar'")
        self.fonte = fonte
        self.n = n
        self.arquivo = arquivo
        self.iniciar()

    # ------------------------------------------------------------ ciclo de vida
    def iniciar(self, seed: int | None = None) -> None:
        self.seed = SEED_PADRAO if seed is None else seed
        base = carregar_registros(self.arquivo) if self.fonte == "arquivo" else gerar_registros(self.n, self.seed)
        self.original: list[Registro] = embaralhar(base, self.seed)  # o lote como chegou
        self.atual: list[Registro] = list(self.original)
        self.campos: list[str] | None = None
        self.historico: Pilha[tuple[list[Registro], dict | None]] = Pilha()
        self.ultima_ordenacao: dict | None = None
        self.violacao: int | None = None
        self._concluida = False

    def comandos_disponiveis(self) -> list[Comando]:
        return [
            Comando("criterio", "criterio <campo>[,<campo>...]",
                    "define o critério; vários campos = chave composta (ex.: zona,secao)"),
            Comando("ordenar", "ordenar <bubble|merge|quick>", "ordena o vetor atual pelo critério"),
            Comando("comparar", "comparar", "roda os três algoritmos e compara (não altera o vetor)"),
            Comando("enviar", "enviar", "envia o lote para a auditoria"),
            Comando("desfazer", "desfazer", "desfaz a última ordenação"),
        ]

    def concluida(self) -> bool:
        return self._concluida

    # ------------------------------------------------------------ ações
    def tentar(self, acao: Acao) -> Feedback:
        tratadores = {
            TipoAcao.ESCOLHER_CRITERIO: self._criterio,
            TipoAcao.ORDENAR: self._ordenar,
            TipoAcao.COMPARAR: self._comparar,
            TipoAcao.ENVIAR_LOTE: self._enviar,
            TipoAcao.DESFAZER: lambda _a: self.desfazer(),
        }
        tratar = tratadores.get(acao.tipo)
        if tratar is None:
            return Feedback(False, f"A ação '{acao.tipo.value}' não existe nesta fase. Digite 'ajuda'.")
        return tratar(acao)

    def _criterio(self, acao: Acao) -> Feedback:
        texto = " ".join(acao.args).strip()
        if not texto:
            return Feedback(False, "Informe o critério. Exemplo: criterio zona  ou  criterio zona,secao")
        try:
            campos = interpretar_campos(texto)
        except ValueError as e:
            return Feedback(False, f"Critério recusado: {e}.")
        self.campos = campos
        tipo = "chave composta" if len(campos) > 1 else "campo simples"
        return Feedback(True, f"Critério definido ({tipo}): {' → '.join(campos)}.")

    def _ordenar(self, acao: Acao) -> Feedback:
        if self.campos is None:
            return Feedback(False, "Defina um critério antes de ordenar (ex.: criterio zona).")
        if len(acao.args) != 1 or acao.args[0].lower() not in ALGORITMOS:
            return Feedback(False, "Use: ordenar bubble | ordenar merge | ordenar quick.")
        nome = acao.args[0].lower()
        m = ContadorOrdenacao()
        ordenado = ALGORITMOS[nome](self.atual, montar_chave(self.campos), m)
        self.historico.push((self.atual, self.ultima_ordenacao))
        self.atual = ordenado
        self.violacao = None
        self.ultima_ordenacao = {
            "algoritmo": nome, "criterio": ",".join(self.campos), "n": len(ordenado),
            "comparacoes": m.comparacoes, "movimentacoes": m.movimentacoes, "tempo_ms": m.tempo_ms,
        }
        return Feedback(True, (
            f"{nome.capitalize()} Sort por {' → '.join(self.campos)}: "
            f"{m.comparacoes} comparações, {m.movimentacoes} movimentações, {m.tempo_ms:.3f} ms."
        ), True)

    def _comparar(self, _acao: Acao) -> Feedback:
        if self.campos is None:
            return Feedback(False, "Defina um critério antes de comparar.")
        chave = montar_chave(self.campos)
        linhas = [f"Comparação no vetor atual ({len(self.atual)} registros) por {','.join(self.campos)}:",
                  f"  {'algoritmo':<8} {'comparações':>12} {'movimentações':>14} {'tempo (ms)':>11}  estável"]
        for nome, f in ALGORITMOS.items():
            m = ContadorOrdenacao()
            f(self.atual, chave, m)
            linhas.append(f"  {nome:<8} {m.comparacoes:>12} {m.movimentacoes:>14} "
                          f"{m.tempo_ms:>11.3f}  {'sim' if nome in ESTAVEIS else 'não'}")
        return Feedback(True, "\n".join(linhas), False)

    def _enviar(self, _acao: Acao) -> Feedback:
        faltando, sobrando = diferencas(self.original, self.atual, lambda r: r.id_registro)
        if faltando or sobrando:  # não ocorre pelas ações do jogo; defesa contra bug
            return Feedback(False, f"Lote recusado: registros perdidos {faltando}, duplicados {sobrando}.")
        i = primeira_violacao(self.atual, chave_auditoria)
        if i is not None:
            self.violacao = i
            return Feedback(False, self._explicar_violacao(i), True)
        self.violacao = None
        self._concluida = True
        return Feedback(True, (
            "Lote aceito! Ordem zona → seção → horário conferida e nenhum registro perdido.\n"
            f"Você recuperou o {self.selo_concedido.value}."
        ), True)

    def _explicar_violacao(self, i: int) -> str:
        a, b = self.atual[i], self.atual[i + 1]
        ka, kb = chave_auditoria(a), chave_auditoria(b)
        campo = next(c for c, x, y in zip(CAMPOS_AUDITORIA, ka, kb) if x != y)
        if campo == "zona":
            motivo = f"a zona {b.zona:02d} deveria vir antes da zona {a.zona:02d}."
        elif campo == "secao":
            motivo = (f"mesma zona {a.zona:02d}, mas a seção {b.secao:03d} "
                      f"deveria vir antes da seção {a.secao:03d}.")
        else:
            motivo = (f"mesma zona e seção, mas o horário {b.horario} "
                      f"deveria vir antes de {a.horario}.")
        return (f"Lote recusado: a ordem quebra entre as posições {i + 1} e {i + 2}.\n"
                f"  {i + 1:>3}. {a}\n  {i + 2:>3}. {b}\n"
                f"Motivo: {motivo}")

    def desfazer(self) -> Feedback:
        if self.historico.is_empty():
            return Feedback(False, "Nada para desfazer: nenhuma ordenação foi feita.")
        self.atual, self.ultima_ordenacao = self.historico.pop()
        self.violacao = None
        return Feedback(True, "Última ordenação desfeita.", True)

    # ------------------------------------------------------------ visão
    def estado_visivel(self) -> VisaoFase:
        return VisaoFase(
            titulo=f"Fase {self.numero} — {self.titulo}",
            objetivo=OBJETIVO,
            estruturas={
                "registros": self.atual,
                "criterio": ",".join(self.campos) if self.campos else None,
                "seed": self.seed,
                "fonte": self.fonte,
                "ultima_ordenacao": self.ultima_ordenacao,
                "desfazer_disponivel": len(self.historico),
                "violacao": self.violacao,
            },
        )
