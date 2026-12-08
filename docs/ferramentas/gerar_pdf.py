"""Exporta um Markdown do projeto para PDF, só com a biblioteca padrão.

    python docs/ferramentas/gerar_pdf.py                       → docs/relatorio_tecnico.pdf
    python docs/ferramentas/gerar_pdf.py docs/OUTRO.md          → docs/OUTRO.pdf

Converte o subconjunto de Markdown usado nos documentos (títulos, parágrafos,
listas aninhadas, tabelas, blocos de código, citações, negrito, itálico, código
e links) em HTML e imprime o HTML em PDF com o Chrome ou o Edge em modo headless.
Sem navegador instalado, grava o .html ao lado: abra-o e use "Imprimir → Salvar como PDF".
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PADRAO = RAIZ / "docs" / "relatorio_tecnico.md"

CSS = """
@page { size: A4; margin: 16mm 15mm 18mm 15mm;
        @bottom-center { content: counter(page); font: 9pt Arial, sans-serif; color: #666; } }
body { font: 10.5pt/1.45 "Segoe UI", Arial, sans-serif; color: #1b1b1b; }
h1 { font-size: 19pt; margin: 0 0 8pt; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; padding-bottom: 3pt; border-bottom: 1px solid #bbb; }
h3 { font-size: 11.5pt; margin: 14pt 0 5pt; }
h1, h2, h3 { break-after: avoid; color: #12355b; }
p { margin: 5pt 0; }
ul, ol { margin: 4pt 0 4pt 0; padding-left: 18pt; }
li { margin: 2pt 0; }
li > p { margin: 3pt 0; }
code { font: 9pt Consolas, "Courier New", monospace; background: #f1f3f5; padding: 0 2pt; border-radius: 2pt; }
pre { font: 8.5pt/1.3 Consolas, "Courier New", monospace; background: #f6f8fa; border: 1px solid #ddd;
      padding: 6pt 8pt; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 8pt; font-size: 8.6pt; line-height: 1.3; }
th, td { border: 1px solid #c8c8c8; padding: 3pt 4pt; vertical-align: top; text-align: left; }
th { background: #e6edf5; }
tr { break-inside: avoid; }
blockquote { margin: 6pt 0; padding: 4pt 10pt; border-left: 3pt solid #c9a227; background: #fbf7e9; }
hr { border: 0; border-top: 1px solid #ccc; margin: 12pt 0; }
a { color: #0b5cad; text-decoration: none; }
"""


# ------------------------------------------------------------------ inline
def inline(texto: str) -> str:
    """Código, negrito, itálico e links; o resto é escapado."""
    codigos: list[str] = []

    def guardar(m: re.Match) -> str:              # o código sai do caminho antes do negrito/itálico
        codigos.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codigos) - 1}\x00"

    p = re.sub(r"`([^`]*)`", guardar, texto)
    p = html.escape(p, quote=False).replace("\\|", "|")
    p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', p)
    p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
    p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", p)
    return re.sub("\x00(\\d+)\x00", lambda m: codigos[int(m.group(1))], p)


def slug(t: str) -> str:
    t = re.sub(r"[^\w\s-]", "", t.lower(), flags=re.UNICODE)
    return re.sub(r"\s+", "-", t.strip())


# ------------------------------------------------------------------ blocos
ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def celulas(linha: str) -> list[str]:
    linha = linha.strip()
    if linha.startswith("|"):
        linha = linha[1:]
    if linha.endswith("|") and not linha.endswith("\\|"):
        linha = linha[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", linha)]


def converter(md: str) -> str:
    linhas = md.splitlines()
    out: list[str] = []
    i, n = 0, len(linhas)

    def eh_tabela(k: int) -> bool:
        return (linhas[k].lstrip().startswith("|") and k + 1 < n
                and re.match(r"^\s*\|?\s*:?-{2,}", linhas[k + 1]) is not None)

    while i < n:
        l = linhas[i]
        if not l.strip():
            i += 1
            continue
        if l.lstrip().startswith("```"):                       # bloco de código
            i += 1
            corpo = []
            while i < n and not linhas[i].lstrip().startswith("```"):
                corpo.append(linhas[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(corpo))}</code></pre>")
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", l)
        if m:                                                   # título
            nivel, texto = len(m.group(1)), m.group(2).strip()
            out.append(f'<h{nivel} id="{slug(texto)}">{inline(texto)}</h{nivel}>')
            i += 1
            continue
        if re.match(r"^\s*-{3,}\s*$", l):                       # linha horizontal
            out.append("<hr>")
            i += 1
            continue
        if eh_tabela(i):                                        # tabela
            cab = celulas(l)
            i += 2
            corpo = []
            while i < n and linhas[i].lstrip().startswith("|"):
                corpo.append(celulas(linhas[i]))
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in cab)
            trs = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in corpo)
            out.append(f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>")
            continue
        if l.lstrip().startswith(">"):                          # citação
            corpo = []
            while i < n and linhas[i].lstrip().startswith(">"):
                corpo.append(linhas[i].lstrip()[1:].strip())
                i += 1
            out.append("<blockquote><p>" + "<br>".join(inline(c) for c in corpo) + "</p></blockquote>")
            continue
        if ITEM.match(l):                                       # lista
            i = lista(linhas, i, out)
            continue
        corpo = []                                              # parágrafo
        while (i < n and linhas[i].strip() and not ITEM.match(linhas[i])
               and not re.match(r"^(#{1,6})\s", linhas[i]) and not linhas[i].lstrip().startswith(("```", ">", "|"))):
            corpo.append(linhas[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(corpo))}</p>")
    return "\n".join(out)


def lista(linhas: list[str], i: int, out: list[str]) -> int:
    """Listas aninhadas por recuo, com parágrafos de continuação dentro do item."""
    pilha: list[tuple[int, str]] = []          # (recuo, "ul"/"ol")
    n = len(linhas)
    while i < n:
        l = linhas[i]
        if not l.strip():
            # a lista continua se a próxima linha não vazia estiver recuada ou for item
            k = i + 1
            while k < n and not linhas[k].strip():
                k += 1
            if k < n and (ITEM.match(linhas[k]) or linhas[k].startswith("  ")) and pilha:
                proximo = linhas[k]
                recuo = len(proximo) - len(proximo.lstrip())
                if ITEM.match(proximo) or recuo > pilha[0][0]:
                    i = k
                    continue
            break
        m = ITEM.match(l)
        if m:
            recuo, marca, texto = len(m.group(1)), m.group(2), m.group(3)
            tipo = "ol" if marca[0].isdigit() else "ul"
            if not pilha or recuo > pilha[-1][0]:
                out.append(f"<{tipo}>")
                pilha.append((recuo, tipo))
            else:
                while pilha and recuo < pilha[-1][0]:
                    out.append(f"</li></{pilha.pop()[1]}>")
                if pilha and pilha[-1][1] != tipo:
                    out.append(f"</li></{pilha.pop()[1]}><{tipo}>")
                    pilha.append((recuo, tipo))
                else:
                    out.append("</li>")
            out.append(f"<li>{inline(texto)}")
            i += 1
            continue
        recuo = len(l) - len(l.lstrip())
        if pilha and recuo > pilha[0][0]:                      # continuação do item
            while len(pilha) > 1 and recuo <= pilha[-1][0]:     # pertence a um item de fora
                out.append(f"</li></{pilha.pop()[1]}>")
            anterior_vazia = i > 0 and not linhas[i - 1].strip()
            out.append(("<p>" if anterior_vazia else " ") + inline(l.strip()) + ("</p>" if anterior_vazia else ""))
            i += 1
            continue
        break
    while pilha:
        out.append(f"</li></{pilha.pop()[1]}>")
    return i


# ------------------------------------------------------------------ PDF
def navegador() -> str | None:
    if os.environ.get("NAVEGADOR_PDF"):
        return os.environ["NAVEGADOR_PDF"]
    candidatos = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidatos:
        if Path(c).is_file():
            return c
    for nome in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        if shutil.which(nome):
            return shutil.which(nome)
    return None


def main(argv: list[str]) -> int:
    origem = Path(argv[0]).resolve() if argv else PADRAO
    destino = origem.with_suffix(".pdf")
    md = origem.read_text(encoding="utf-8")
    titulo = re.search(r"^#\s+(.*)$", md, re.M)
    pagina = (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
              f"<title>{html.escape(titulo.group(1) if titulo else origem.stem)}</title>"
              f"<style>{CSS}</style></head><body>{converter(md)}</body></html>")
    exe = navegador()
    if exe is None:
        saida_html = origem.with_suffix(".html")
        saida_html.write_text(pagina, encoding="utf-8")
        print(f"Chrome/Edge não encontrado. HTML gravado em {saida_html}: abra e imprima em PDF.")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "relatorio.html"
        arq.write_text(pagina, encoding="utf-8")
        cmd = [exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
               f"--user-data-dir={Path(tmp) / 'perfil'}", f"--print-to-pdf={destino}", arq.as_uri()]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    print(f"PDF gerado: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
