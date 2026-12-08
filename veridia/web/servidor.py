"""Interface web: servidor HTTP local, só com a biblioteca padrão.

O navegador manda os mesmos comandos que o jogador digitaria na CLI
("mover B", "ordenar merge"...). Eles passam pelo mesmo interpretador e pelas
mesmas fases: a web é só outra forma de desenhar o estado, sem regras próprias.
As telas seguem o menu do RF01: Jogar, Resolver, Instruções, Resultados e Sair.

    python main.py --web            (abre o navegador em http://127.0.0.1:8000)

As rotas /api/... ficam em Sessao.api(): o servidor só traduz HTTP para essa
chamada. A versão do GitHub Pages (veridia/web/montar_site.py) chama o mesmo
método dentro do navegador, pelo Pyodide.
"""

from __future__ import annotations

import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from veridia.dominio.acao import TipoAcao
from veridia.dominio.progresso import Progresso, Selo
from veridia.interface import textos
from veridia.interface.cli import SELO_DA_FASE, TITULOS_FASES, criar_fase
from veridia.interface.telas.fase import interpretar_comando
from veridia.interface.telas.instrucoes import linhas_uso_iag
from veridia.interface.telas.resolver import montar_problema, problemas_do_menu
from veridia.relatorios.resultados import PASTA_SAIDA, HistoricoResultados
from veridia.solver.arvore_busca import exportar_mermaid, exportar_texto
from veridia.solver.busca import ALGORITMOS_BUSCA
from veridia.web import serializar

ESTATICOS = Path(__file__).parent / "static"
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}


class Sessao:
    """Estado de um jogador: progresso (selos), histórico do solver e a fase aberta."""

    def __init__(self, seed: int | None = None, cenarios: dict[str, str] | None = None,
                 pasta_saida: Path = PASTA_SAIDA):
        self.seed = seed
        self.cenarios = cenarios
        self.pasta_saida = Path(pasta_saida)
        self.progresso = Progresso()
        self.historico = HistoricoResultados()
        self.fase = None
        self.trava = threading.Lock()

    # ------------------------------------------------------------ respostas
    def estado(self, feedback: dict | None = None, extra: dict | None = None) -> dict:
        out = {
            "titulo": textos.TITULO,
            "intro": textos.INTRO,
            "selos": [{"nome": s.value, "curto": s.value.removeprefix("Selo da "),
                       "tem": self.progresso.tem(s)} for s in Selo],
            "cofre_aberto": self.progresso.cofre_aberto(),
            "fases": [{"numero": n, "titulo": t, "selo": self.progresso.tem(SELO_DA_FASE[n]),
                       "abertura": textos.ABERTURAS[n], "situacao": textos.SITUACOES[n],
                       "resumo": textos.RESUMOS[n]} for n, t in TITULOS_FASES.items()],
            "glossario": textos.GLOSSARIO,
            "uso_iag": linhas_uso_iag(),             # RF12, como na tela Instruções da CLI
            "final": textos.FINAL_LINHAS,
            "fase": serializar.fase(self.fase) if self.fase else None,
            "feedback": feedback,
        }
        out.update(extra or {})
        return out

    # -------------------------------------------------------------- rotas
    def api(self, caminho: str, dados: dict | None = None) -> dict | None:
        """Responde a uma rota /api/...; None se a rota não existe."""
        dados = dados or {}
        if caminho == "/api/estado":
            return self.estado()
        if caminho == "/api/solver-opcoes":
            return self.opcoes_solver()
        if caminho == "/api/resultados":
            return self.resultados()
        if caminho == "/api/fase":
            return self.abrir_fase(int(dados.get("numero", 0)))
        if caminho == "/api/comando":
            return self.comando(str(dados.get("linha", "")))
        if caminho == "/api/menu":
            self.fase = None
            return self.estado()
        if caminho == "/api/resolver":
            ener = dados.get("energia")
            return self.resolver(str(dados.get("problema", "1")), str(dados.get("algoritmo", "todos")),
                                 None if ener in (None, "") else int(ener))
        return None

    # -------------------------------------------------------------- ações
    def abrir_fase(self, n: int) -> dict:
        if n not in TITULOS_FASES:
            return self.estado({"aceita": False, "mensagem": "Fase inválida."})
        self.fase = criar_fase(n, self.cenarios)
        if self.seed is not None:
            self.fase.iniciar(self.seed)
        return self.estado()

    def comando(self, linha: str) -> dict:
        if self.fase is None:
            return self.estado({"aceita": False, "mensagem": "Escolha uma fase primeiro."})
        try:
            cmd = interpretar_comando(linha)
        except ValueError as e:
            return self.estado({"aceita": False, "mensagem": f"{e}. Veja a lista de comandos."})
        if cmd is None or cmd in ("ajuda", "estado", "mapa"):
            return self.estado()
        if cmd == "voltar":
            self.fase = None
            return self.estado()
        if cmd == "reiniciar":
            self.fase.reiniciar()
            return self.estado({"aceita": True, "mensagem": "Fase reiniciada."})

        fb = self.fase.desfazer() if cmd.tipo is TipoAcao.DESFAZER else self.fase.tentar(cmd)
        feedback = {"aceita": fb.aceita, "mensagem": serializar.sem_ansi(fb.mensagem)}
        extra = {}
        if self.fase.concluida():
            selo = self.fase.selo()
            novo = not self.progresso.tem(selo)
            self.progresso.conceder(selo)
            # o texto final já vai em estado()["final"]; cofre_aberto diz quando mostrá-lo
            extra = {"selo_conquistado": selo.value, "selo_novo": novo}
        return self.estado(feedback, extra)

    # -------------------------------------------------------------- solver e resultados
    def opcoes_solver(self) -> dict:
        opcoes = problemas_do_menu(self.cenarios)
        return {
            "selecionado": "1",
            "problemas": [
                {"id": k, "nome": nome, "tem_energia": arq is not None}
                for k, (nome, arq) in opcoes.items()
            ],
        }

    def resolver(self, op: str, alg: str, energia: int | None = None) -> dict:
        opcoes = problemas_do_menu(self.cenarios)
        if op not in opcoes:
            raise ValueError("Desafio inválido.")
        chaves = ["bfs", "dfs", "dfs-rec"] if alg == "todos" else [alg]
        if any(c not in ALGORITMOS_BUSCA for c in chaves):
            raise ValueError("Algoritmo inválido.")
        if opcoes[op][1] is None:
            energia = None
        elif energia is not None and (not isinstance(energia, int) or energia < 0):
            raise ValueError("Energia deve ser um inteiro ≥ 0.")

        nome, problema = montar_problema(op, energia, self.cenarios)
        rot = getattr(problema, "rotulo", str)
        self.pasta_saida.mkdir(parents=True, exist_ok=True)
        execucoes = []
        for chave in chaves:
            r = ALGORITMOS_BUSCA[chave](problema)
            self.historico.registrar_busca(nome, r)
            base = self.pasta_saida / f"arvore_{chave}"
            base.with_suffix(".txt").write_text(
                exportar_texto(r.nos_gerados, rot, r.caminho, limite=5000), encoding="utf-8")
            base.with_suffix(".mmd").write_text(
                exportar_mermaid(r.nos_gerados[:300], rot, r.caminho), encoding="utf-8")
            execucoes.append({
                "algoritmo": r.algoritmo,
                "encontrou": r.encontrou,
                "acoes": r.num_acoes,
                "custo": r.custo,
                "expandidos": r.expandidos,
                "repetidos": r.repetidos_descartados,
                "fronteira_max": r.fronteira_max,
                "estados_distintos": r.estados_distintos,
                "altura_avl": r.altura_avl,
                "rotacoes_avl": r.rotacoes_avl,
                "tempo_ms": r.tempo_ms,
                "plano": [str(a) for a in r.acoes],
                "arvore_amostra": exportar_texto(r.nos_gerados, rot, r.caminho, limite=40),
            })
        return {"nome": nome, "execucoes": execucoes}

    def resultados(self) -> dict:
        linhas = self.historico.ordenadas()
        arq = str(self.historico.salvar_csv(self.pasta_saida / "resultados.csv")) if linhas else None
        return {"linhas": linhas, "arquivo": arq}


def criar_handler(sessao: Sessao):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):      # silencioso no terminal
            pass

        def _json(self, dados: dict, status=HTTPStatus.OK) -> None:
            corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def do_GET(self) -> None:
            caminho = self.path.split("?")[0]
            if caminho in ("/api/estado", "/api/solver-opcoes", "/api/resultados"):
                with sessao.trava:
                    return self._json(sessao.api(caminho))
            nome = "index.html" if caminho in ("/", "") else caminho.lstrip("/")
            arquivo = (ESTATICOS / nome).resolve()
            if ESTATICOS.resolve() not in arquivo.parents or not arquivo.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            corpo = arquivo.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", TIPOS.get(arquivo.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def do_POST(self) -> None:
            tamanho = int(self.headers.get("Content-Length") or 0)
            try:
                dados = json.loads(self.rfile.read(tamanho) or b"{}")
            except json.JSONDecodeError:
                return self._json({"erro": "JSON inválido"}, HTTPStatus.BAD_REQUEST)
            if self.path == "/api/sair":           # RF01: opção Sair encerra o servidor
                self._json({"encerrado": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            with sessao.trava:
                try:
                    resposta = sessao.api(self.path, dados)
                except Exception as e:  # noqa: BLE001 — o jogo não pode cair por um clique
                    resposta = sessao.estado({"aceita": False, "mensagem": f"Erro interno: {e}"})
            if resposta is None:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            self._json(resposta)

    return Handler


def executar(seed: int | None = None, cenarios: dict[str, str] | None = None,
             porta: int = 8000, abrir_navegador: bool = True) -> None:
    sessao = Sessao(seed, cenarios)
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), criar_handler(sessao))
    url = f"http://127.0.0.1:{servidor.server_address[1]}/"
    print(f"Urna Lógica rodando em {url}  (Ctrl+C para encerrar)")
    if abrir_navegador:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        servidor.serve_forever()              # volta quando o jogador escolhe "Sair"
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    print("\nAté a próxima auditoria.")
