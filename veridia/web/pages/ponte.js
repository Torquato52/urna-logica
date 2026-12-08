// Só na versão do GitHub Pages (montada por veridia/web/montar_site.py).
// Lá não existe servidor Python: esta ponte carrega o Pyodide (Python em
// WebAssembly), descompacta o pacote veridia/ e responde às mesmas rotas
// /api/... chamando Sessao.api() — as regras continuam só no Python.
(() => {
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/";
  let pronta = null;

  const PREPARO = `
import json, sys
sys.path.insert(0, "/home/pyodide/urna")
from veridia.web.servidor import Sessao

_sessao = Sessao()

def _api(caminho, corpo):
    try:
        r = _sessao.api(caminho, json.loads(corpo) if corpo else {})
    except Exception as e:
        r = _sessao.estado({"aceita": False, "mensagem": f"Erro interno: {e}"})
    return json.dumps(r, ensure_ascii=False)
`;

  function avisar(texto) {
    const app = document.getElementById("app");
    if (app) app.replaceChildren(Object.assign(document.createElement("p"), { className: "carregando", textContent: texto }));
  }

  function carregar() {
    if (!pronta) pronta = (async () => {
      avisar("Carregando o jogo… o Python roda no próprio navegador; na primeira vez leva alguns segundos.");
      await new Promise((ok, falha) => {
        const s = document.createElement("script");
        s.src = PYODIDE + "pyodide.js";
        s.onload = ok;
        s.onerror = () => falha(new Error("não foi possível baixar o Pyodide"));
        document.head.append(s);
      });
      const py = await loadPyodide({ indexURL: PYODIDE });
      const pacote = await fetch("veridia.zip").then(r => r.arrayBuffer());
      py.unpackArchive(pacote, "zip", { extractDir: "/home/pyodide/urna" });
      py.runPython(PREPARO);
      return py.globals.get("_api");
    })().catch(e => {
      avisar("Não foi possível carregar o jogo (" + e.message + "). Confira a conexão e recarregue a página.");
      throw e;
    });
    return pronta;
  }

  window.apiNavegador = async (caminho, corpo) => {
    if (caminho === "/api/sair") return { encerrado: true };
    const api = await carregar();
    return JSON.parse(api(caminho, corpo === undefined ? "" : JSON.stringify(corpo)));
  };
})();
