"""Monta a versão do jogo para o GitHub Pages (site estático, sem servidor).

    python -m veridia.web.montar_site _site

No GitHub Pages não dá para rodar `python main.py --web`. A pasta gerada tem a
mesma página da versão local (index.html, app.js, style.css), mais:

- veridia.zip: o pacote veridia/ (só .py e .json), que o navegador descompacta;
- ponte.js: carrega o Pyodide (Python compilado para WebAssembly) e faz a
  função api() do app.js chamar Sessao.api() no próprio navegador.

As regras continuam só no Python: o site roda exatamente o mesmo código. O
registro de uso de IAG (docs/uso_iag.md) não vai para o site; fica no repositório.
O workflow .github/workflows/pages.yml roda este script a cada push na main.
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

WEB = Path(__file__).resolve().parent
PACOTE = WEB.parent                      # veridia/
ESTATICOS = WEB / "static"


def montar(destino: Path) -> Path:
    destino = Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)

    for arq in ESTATICOS.iterdir():
        if arq.is_file() and arq.name != "index.html":
            shutil.copy2(arq, destino / arq.name)
    shutil.copy2(WEB / "pages" / "ponte.js", destino / "ponte.js")

    pagina = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    alvo = '<script src="app.js"></script>'
    if alvo not in pagina:
        raise RuntimeError("index.html sem a tag do app.js")
    pagina = pagina.replace(alvo, '<script src="ponte.js"></script>\n  ' + alvo, 1)
    (destino / "index.html").write_text(pagina, encoding="utf-8")

    with zipfile.ZipFile(destino / "veridia.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for arq in sorted(PACOTE.rglob("*")):
            if arq.is_file() and arq.suffix in (".py", ".json") and "__pycache__" not in arq.parts:
                z.write(arq, arq.relative_to(PACOTE.parent).as_posix())
    return destino


if __name__ == "__main__":
    saida = montar(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("_site"))
    print(f"Site montado em {saida}")
