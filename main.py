"""Ponto de entrada: python main.py [--seed N] [--sem-cor] [--cenario ARQUIVO.json ...]"""

from __future__ import annotations

import argparse
from pathlib import Path

from veridia.dados.carregador import CenarioInvalidoError, carregar_cenario
from veridia.interface import cli, cores


def resolver_caminho(nome: str) -> str:
    """Arquivo que existe a partir da pasta atual → caminho absoluto;
    senão o nome segue como está e o carregador procura em veridia/dados/cenarios/."""
    p = Path(nome)
    return str(p.resolve()) if p.is_file() else nome


def ler_cenarios(nomes: list[str], erro) -> dict[str, str]:
    """Valida cada --cenario antes de o jogo começar → {tipo: caminho}."""
    cenarios: dict[str, str] = {}
    for nome in nomes:
        caminho = resolver_caminho(nome)
        try:
            tipo, _ = carregar_cenario(caminho)
        except FileNotFoundError:
            erro(f"--cenario {nome}: arquivo não encontrado")
        except CenarioInvalidoError as e:
            erro(f"--cenario {nome}: {e}")
        if tipo in cenarios:
            erro(f"--cenario {nome}: já foi passado um cenário do tipo '{tipo}'")
        cenarios[tipo] = caminho
    return cenarios


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Urna Lógica — O Enigma de Verídia")
    p.add_argument("--seed", type=int, default=None, help="seed para dados reproduzíveis")
    p.add_argument("--sem-cor", action="store_true", help="desliga cores ANSI")
    p.add_argument("--cenario", action="append", default=[], metavar="ARQUIVO.json",
                   help="troca os dados de uma fase: registros (Fase 1), custódia (Fase 2) "
                        "ou mapa (Fase 3); o tipo é detectado pelo conteúdo. Pode repetir.")
    p.add_argument("--web", action="store_true", help="abre o jogo no navegador em vez do terminal")
    p.add_argument("--porta", type=int, default=8000, help="porta do servidor web (com --web)")
    args = p.parse_args(argv)
    cenarios = ler_cenarios(args.cenario, p.error)
    if args.web:
        from veridia.web import servidor
        servidor.executar(seed=args.seed, cenarios=cenarios or None, porta=args.porta)
        return
    if args.sem_cor:
        cores.desligar()
    cli.executar(seed=args.seed, cenarios=cenarios or None)


if __name__ == "__main__":
    main()
