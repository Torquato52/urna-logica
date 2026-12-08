"""Desenho ASCII das estruturas (ARQUITETURA.md §8). Funções puras → str."""

from __future__ import annotations

from typing import Iterable


def render_fila(itens: Iterable) -> str:
    """frente → [E3] [E4] ← fim"""
    corpo = " ".join(f"[{x}]" for x in itens) or "(vazia)"
    return f"frente → {corpo} ← fim"


def render_pilha(itens_topo_para_base: Iterable) -> str:
    itens = list(itens_topo_para_base)
    if not itens:
        return "(vazia)"
    linhas = [f"| {itens[0]} |  ← topo"] + [f"| {x} |" for x in itens[1:]]
    return "\n".join(linhas)


def render_lista(itens: Iterable) -> str:
    return " ⇄ ".join(str(x) for x in itens) or "(vazia)"


def render_vetor(registros: list, limite: int = 30, destaque: int | None = None) -> str:
    """Tabela de registros. `destaque` marca o par (destaque, destaque+1) com ►."""
    cab = f"{'pos':>4}  {'id':<9} {'zona':>4} {'seção':>5} {'opção':>5}  {'horário':<8}  status"
    linhas = [cab, "─" * len(cab)]
    for i, r in enumerate(registros[:limite]):
        marca = "►" if destaque is not None and i in (destaque, destaque + 1) else " "
        linhas.append(f"{marca}{i + 1:>3}  {r.id_registro:<9} {r.zona:>4} {r.secao:>5} "
                      f"{r.opcao:>5}  {r.horario:<8}  {r.status.value}")
    if len(registros) > limite:
        linhas.append(f"  … mais {len(registros) - limite} registros")
    if not registros:
        linhas.append("  (vetor vazio)")
    return "\n".join(linhas)


def render_fase1(visao) -> str:
    e = visao.estruturas
    linhas = [render_vetor(e["registros"], destaque=e["violacao"]), ""]
    linhas.append(f"Fonte: {e['fonte']} · seed {e['seed']} · "
                  f"critério: {e['criterio'] or '(nenhum)'} · "
                  f"desfazer disponível: {e['desfazer_disponivel']}")
    u = e["ultima_ordenacao"]
    if u:
        linhas.append(f"Última ordenação: {u['algoritmo']} por {u['criterio']} — "
                      f"{u['comparacoes']} comparações, {u['movimentacoes']} movimentações, "
                      f"{u['tempo_ms']:.3f} ms")
    return "\n".join(linhas)


def render_fase2(visao) -> str:
    e = visao.estruturas
    alvo = " → ".join(
        f"[{x}]" if i < len(e["custodia"]) else x for i, x in enumerate(e["alvo"])
    )
    pilha = render_pilha(e["pilha_topo_base"]).split("\n")
    linhas = [
        f"Sequência-alvo:    {alvo}" + (f"   (próximo esperado: {e['proximo']})" if e["proximo"] else ""),
        "",
        f"Fila de entrada:   {render_fila(e['fila'])}",
        f"Pilha da mesa:     {pilha[0]}   ({len(e['pilha_topo_base'])}/{e['capacidade']})",
        *[f"                   {x}" for x in pilha[1:]],
        f"Livro de custódia: {render_lista(e['custodia'])}",
        f"Arquivo:           {render_lista(e['arquivo'])}",
        f"Histórico:         {e['historico']} ação(ões) — desfazer "
        + ("disponível" if e["historico"] else "indisponível"),
    ]
    if e["proximo"]:
        linhas.append(f"\nPróximo esperado: {e['proximo']} — {e['descricoes'].get(e['proximo'], '')}")
    if e["fila"]:
        f = e["fila"][0]
        linhas.append(f"{'' if e['proximo'] else chr(10)}Na frente da fila: {f} — {e['descricoes'].get(f, '')}")
    return "\n".join(linhas)



def render_grafo(grafo, estado=None) -> str:
    """Lista de adjacência legível; ★ marca a posição atual."""
    linhas = [f"Mapa ({grafo.num_vertices()} locais, {grafo.num_arestas()} conexões):"]
    for v in grafo.vertices():
        marca = "★" if estado is not None and estado.posicao == v.id else " "
        extras = []
        if v.pista:
            extras.append(f"entrega a pista {v.pista}")
        if v.terminal_porta:
            extras.append(f"libera a porta {v.terminal_porta}")
        nome = f"{v.id} {v.nome}" + (f" [{', '.join(extras)}]" if extras else "")
        viz = []
        for a in grafo.vizinhos(v.id):
            req = [f"{a.custo} h"]
            if a.requer_pista:
                req.append(f"exige pista {a.requer_pista}")
            if a.requer_porta:
                req.append(f"exige porta {a.requer_porta}")
            if not a.ativa:
                req.append("interrompida")
            viz.append(f"{a.outro_lado(v.id)}({', '.join(req)})")
        linhas.append(f" {marca} {nome:<42} → {'  '.join(viz)}")
    return "\n".join(linhas)


def render_avl(avl, rotulo=str) -> str:
    return avl.snapshot_texto(rotulo)


def render_arvore_busca(nos, rotulo=str, destacar=None, limite=60) -> str:
    from veridia.solver.arvore_busca import exportar_texto
    return exportar_texto(nos, rotulo, destacar, limite)


def _conjunto(xs) -> str:
    return ", ".join(sorted(xs)) or "—"


def render_fase3(visao) -> str:
    e = visao.estruturas
    s, g = e["estado"], e["grafo"]
    v = g.vertice(s.posicao)
    linhas = [
        f"Você está em: {v.id} — {v.nome}. {v.descricao}",
        f"Energia (horas de plantão): {s.energia}/{e['energia_inicial']} h   "
        f"Pistas: {_conjunto(s.pistas)}   Portas liberadas: {_conjunto(s.portas)}",
        f"Trilha: {' → '.join(e['trilha'])}",
        "",
        "Ações possíveis daqui:",
    ]
    for acao, val in e["saidas"]:
        if acao.tipo.value == "mover":
            w = g.vertice(acao.args[0])
            custo = g.aresta(s.posicao, w.id).custo
            rot = f"mover {w.id:<2} {w.nome:<24} {custo} h"
        else:
            rot = f"ativar     porta {acao.args[0]:<18} 1 h"
        situacao = "livre" if val.ok else f"bloqueado: {val.motivo}"
        linhas.append(f"  {'✓' if val.ok else '✗'} {rot}  {situacao}")
    linhas.append(f"\nHistórico: {e['historico']} ação(ões) — 'mapa' mostra o mapa inteiro.")
    return "\n".join(linhas)


def render_fase4(visao) -> str:
    e = visao.estruturas
    linhas = [f"Etapa: {e['etapa']} · acertos {e['acertos']} · erros {e['erros']}", ""]
    if e["etapa"] == "pares":
        linhas += [f"Par {e['par_num']}/{e['pares_total']}:",
                   f"  Situação 1: {e['texto_s']}",
                   f"  Situação 2: {e['texto_t']}",
                   "", "É a mesma situação (o mesmo estado)? Responda 'igual' ou 'diferente'."]
    if "arvore" in e:
        linhas += [f"Cofre (AVL): {e['tamanho']} chaves, altura {e['altura']}, rotações "
                   + ", ".join(f"{k}={v}" for k, v in e["rotacoes"].items()),
                   e["arvore"], ""]
    if e["etapa"] == "indexar":
        linhas += [f"Chave {e['chave_num']}/{e['chaves_total']} a guardar: {e['proxima']}",
                   "Preveja: 'prever nova <nenhuma|LL|RR|LR|RL>' ou 'prever repetida'."]
    if "prova" in e:
        com, sem = e["prova"]["com"], e["prova"]["sem"]
        linhas += [f"O verificador (BFS) explorando TODAS as situações do mapa "
                   f"com {e['prova']['energia']} h de plantão:",
                   f"  com o cofre (AVL):  {com.expandidos:>7} expansões · {com.tempo_ms:8.1f} ms",
                   f"  sem o cofre:        {sem.expandidos:>7} expansões · {sem.tempo_ms:8.1f} ms",
                   f"  estados distintos:  {com.estados_distintos:>7} · o cofre evitou "
                   f"{sem.expandidos - com.expandidos} expansões repetidas."]
        if e["etapa"] == "prova":
            linhas.append("\nDigite 'abrir' para abrir o cofre.")
    return "\n".join(linhas)


def render_fase5(visao) -> str:
    e = visao.estruturas
    passos = []
    for nome, feito, atual in e["progresso"]:
        passos.append(f"[{nome}]" if atual else (f"{nome} ✓" if feito else nome))
    linhas = ["Etapas: " + " → ".join(passos), ""]
    if e["etapa"] == "lote":
        linhas.append("Lotes disponíveis:")
        for nome, n, conf in e["lotes"]:
            linhas.append(f"  {nome}: {n} registros, {conf} conferidos")
    if "registros" in e:
        linhas += [f"Lote {e['lote']} como chegou (seed {e['seed']}):", render_vetor(e["registros"])]
    if "sub" in e:
        num, sub = e["sub"]
        linhas.append(RENDER_FASE[num](sub))
    if "arquivo_relatorio" in e:
        linhas.append(f"Último relatório: {e['arquivo_relatorio']}")
    linhas += ["", e["instrucao"]] if e["instrucao"] else []
    return "\n".join(linhas)


RENDER_FASE = {1: render_fase1, 2: render_fase2, 3: render_fase3, 4: render_fase4, 5: render_fase5}
