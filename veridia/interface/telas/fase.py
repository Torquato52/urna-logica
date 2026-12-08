"""Laço genérico de uma fase: lê comando, chama a fase, desenha o resultado.

`entrada` e `saida` são injetáveis para que o laço seja testado sem teclado.
"""

from __future__ import annotations

from typing import Callable

from veridia.dominio.acao import Acao, TipoAcao
from veridia.dominio.progresso import Progresso, Selo
from veridia.fases.base import Fase
from veridia.interface import cores, render, textos

META = {"ajuda", "estado", "reiniciar", "voltar", "sair", "mapa"}

APELIDOS_ACAO = {"critério": "criterio", "ordena": "ordenar", "envia": "enviar",
                 "desfaz": "desfazer", "compara": "comparar"}


def interpretar_comando(linha: str) -> str | Acao | None:
    """'ordenar merge' → Acao(ORDENAR, ('merge',)); 'ajuda' → 'ajuda'; vazio → None.

    Comando desconhecido → ValueError.
    """
    partes = linha.strip().split(maxsplit=1)
    if not partes:
        return None
    verbo = partes[0].lower()
    verbo = APELIDOS_ACAO.get(verbo, verbo)
    if verbo in META:
        return "voltar" if verbo == "sair" else verbo
    try:
        tipo = TipoAcao(verbo)
    except ValueError:
        raise ValueError(f"comando desconhecido: {partes[0]!r}") from None
    args = tuple(partes[1].split()) if len(partes) > 1 else ()
    return Acao(tipo, args)


def texto_ajuda(fase: Fase) -> str:
    linhas = ["Comandos desta fase:"]
    for c in fase.comandos_disponiveis():
        linhas.append(f"  {c.uso:<34} {cores.fraco(c.descricao)}")
    linhas += ["Comandos gerais:",
               f"  {'estado':<34} {cores.fraco('mostra o estado atual')}",
               f"  {'reiniciar':<34} {cores.fraco('recomeça só esta fase (mesma seed)')}",
               f"  {'ajuda':<34} {cores.fraco('mostra esta lista')}",
               f"  {'voltar':<34} {cores.fraco('volta ao menu principal')}"]
    return "\n".join(linhas)


def desenhar(fase: Fase, com_objetivo: bool = True) -> str:
    """Estado da fase; o objetivo só aparece na entrada e no comando 'estado'."""
    visao = fase.estado_visivel()
    corpo = render.RENDER_FASE[fase.numero](visao)
    if not com_objetivo:
        return "\n" + corpo
    return "\n".join([cores.destaque(visao.titulo), visao.objetivo, "", corpo])


def prompt_contextual(fase: Fase) -> str:
    """Resumo curto do estado no próprio prompt para orientar o jogador sem rolar a tela."""
    e = fase.estado_visivel().estruturas
    n = fase.numero
    if n == 1:
        crit = e.get("criterio") or "sem critério"
        return f"\n[Fase 1 · {crit}]> "
    if n == 2:
        prox = e.get("proximo") or "completa"
        frente = e["fila"][0] if e.get("fila") else "—"
        pilha = f"{len(e.get('pilha_topo_base', ( )))}/{e.get('capacidade', 0)}"
        return f"\n[Fase 2 · próx:{prox} · fila:{frente} · pilha:{pilha}]> "
    if n == 3 and "estado" in e:
        st = e["estado"]
        pistas = ",".join(sorted(st.pistas)) or "—"
        return f"\n[Fase 3 · {st.posicao} · {st.energia}/{e['energia_inicial']}h · pistas:{pistas}]> "
    if n == 4:
        etapa = e.get("etapa", "")
        det = (f" {e['par_num']}/{e['pares_total']}" if "par_num" in e
               else f" {e['chave_num']}/{e['chaves_total']}" if "chave_num" in e else "")
        return f"\n[Fase 4 · {etapa}{det} · ✓{e.get('acertos', 0)} ✕{e.get('erros', 0)}]> "
    if n == 5:
        lote = f" · {e['lote']}" if e.get("lote") else ""
        return f"\n[Fase 5 · {e.get('etapa', '')}{lote}]> "
    return f"\n[Fase {n}]> "


def jogar_fase(fase: Fase, progresso: Progresso,
               entrada: Callable[[str], str] = input,
               saida: Callable[[str], None] = print) -> None:
    saida("\n" + cores.destaque(f"═══ Fase {fase.numero} — {fase.titulo} ═══"))
    saida(cores.fraco(textos.ABERTURAS[fase.numero]) + "\n")
    saida(textos.SITUACOES[fase.numero] + "\n")
    saida(desenhar(fase))
    saida("\n" + cores.fraco("Digite 'ajuda' para ver os comandos."))
    while True:
        try:
            linha = entrada(prompt_contextual(fase))
        except (EOFError, KeyboardInterrupt):
            saida("")
            return
        try:
            cmd = interpretar_comando(linha)
        except ValueError as e:
            saida(cores.erro(f"{e}. Digite 'ajuda'."))
            continue
        if cmd is None:
            continue
        if cmd == "voltar":
            return
        if cmd == "ajuda":
            saida(texto_ajuda(fase))
            continue
        if cmd == "estado":
            saida(desenhar(fase))
            continue
        if cmd == "mapa":
            e = fase.estado_visivel().estruturas
            saida(render.render_grafo(e["grafo"], e.get("estado")) if "grafo" in e
                  else "Esta fase não tem mapa.")
            continue
        if cmd == "reiniciar":
            fase.reiniciar()
            saida(cores.ok("Fase reiniciada.") + "\n")
            saida(desenhar(fase))
            continue

        fb = fase.desfazer() if cmd.tipo is TipoAcao.DESFAZER else fase.tentar(cmd)
        if fb.mudou_estado:
            saida(desenhar(fase, com_objetivo=False))
        saida("\n" + (cores.ok(fb.mensagem) if fb.aceita else cores.erro(fb.mensagem)))
        if fase.concluida():
            progresso.conceder(fase.selo())
            saida("\n" + cores.destaque(f"■ {fase.selo().value} conquistado!"))
            if progresso.cofre_aberto():
                saida("\n" + cores.destaque(textos.FINAL))
            else:
                faltam = [s.value for s in Selo if not progresso.tem(s)]
                saida(cores.fraco(f"Selos que faltam para o Cofre de Verificação: {', '.join(faltam)}."))
            return
