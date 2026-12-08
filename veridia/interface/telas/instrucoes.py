"""Tela 'Instruções' (RF01) com o registro de uso de IAG (RF12).

O registro vem de docs/uso_iag.md, o mesmo arquivo entregue com o relatório:
a tela só resume a tabela, para não haver duas versões do log.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from veridia.interface import cores, textos

CAMINHO_IAG = Path(__file__).resolve().parents[3] / "docs" / "uso_iag.md"


def linhas_uso_iag(caminho: Path = CAMINHO_IAG) -> list[tuple[str, str]]:
    """Lê a tabela Markdown do registro → [(ferramenta e data, objetivo do prompt)].

    Ignora o cabeçalho e a linha separadora (|---|---|). Arquivo ausente → lista vazia.
    """
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError:
        return []
    linhas = []
    cabecalho_visto = False
    for bruta in texto.splitlines():
        if not bruta.lstrip().startswith("|"):
            continue
        celulas = [c.strip() for c in bruta.strip().strip("|").split("|")]
        if len(celulas) < 2 or all(set(c) <= set("-: ") for c in celulas):
            continue                                   # separador
        if not cabecalho_visto:
            cabecalho_visto = True                     # primeira linha = cabeçalho
            continue
        linhas.append((celulas[0], celulas[1]))
    return linhas


def tela_instrucoes(saida: Callable[[str], None], caminho: Path = CAMINHO_IAG) -> None:
    saida("\n" + textos.INSTRUCOES + "\n")
    linhas = linhas_uso_iag(caminho)
    saida(cores.destaque("Registro de uso de IAG (RF12)"))
    if not linhas:
        saida(cores.fraco(f"  Registro não encontrado em {caminho}."))
        saida("")
        return
    for i, (quando, objetivo) in enumerate(linhas, 1):
        saida(f"  {i:>2}. {quando} — {objetivo}")
    saida(cores.fraco(f"  Tabela completa (o que foi aproveitado, alterado e como foi validado): {caminho}"))
    saida("")
