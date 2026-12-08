"use strict";
// Interface web do Urna Lógica.
// As telas seguem o menu do RF01 (Jogar, Resolver, Instruções, Resultados, Sair).
// Os botões enviam ao servidor os mesmos comandos da CLI ("mover B", "ordenar merge"...):
// nenhuma regra do jogo mora aqui, este arquivo só desenha o estado recebido.

const app = document.getElementById("app");
let estado = null;     // última resposta do servidor
let tela = "menu";     // menu | fases | resolver | instrucoes | resultados | encerrado
let criterio = [];     // Fase 1: campos escolhidos para a chave (a ordem é a prioridade)
let aberturaAberta = true;  // a mensagem de abertura aparece ao entrar na fase
let jaAgiu = false;         // e se recolhe sozinha depois da primeira ação

// ------------------------------------------------------------------ utilitários
function h(tag, attrs = {}, ...filhos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const f of filhos.flat(Infinity)) {
    if (f != null && f !== false) el.append(f instanceof Node ? f : String(f));
  }
  return el;
}

function s(tag, attrs = {}, ...filhos) {          // mesmo que h(), para SVG
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const f of filhos.flat(Infinity)) if (f != null) el.append(f instanceof Node ? f : String(f));
  return el;
}

async function api(caminho, corpo) {
  // GitHub Pages: não há servidor; o mesmo Python roda no navegador (pages/ponte.js)
  if (window.apiNavegador) return window.apiNavegador(caminho, corpo);
  const opcoes = corpo === undefined ? {} :
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) };
  const r = await fetch(caminho, opcoes);
  return r.json();
}

// Os textos do jogo vêm quebrados em ~80 colunas para o terminal: aqui viram parágrafos.
const fluido = t => (t || "").replace(/(?<!\n)\n(?![•\n])[ \t]*/g, " ");

const botao = (rotulo, comando, classe = "") =>
  h("button", { class: "btn " + classe, onclick: () => enviar(comando) }, rotulo);

const caixa = (titulo, ...conteudo) =>
  h("section", { class: "caixa" }, titulo ? h("h2", {}, titulo) : null, ...conteudo);

// ------------------------------------------------------------------ comunicação
async function enviar(linha) {
  if (!jaAgiu) { jaAgiu = true; aberturaAberta = false; }
  estado = await api("/api/comando", { linha });
  const f = estado.fase;
  if (f && f.numero === 1 && f.estruturas.criterio) criterio = f.estruturas.criterio.split(",");
  desenhar();
}

async function abrirFase(n) {
  criterio = []; aberturaAberta = true; jaAgiu = false;
  estado = await api("/api/fase", { numero: n });
  if (estado.fase && estado.fase.estruturas.criterio) criterio = estado.fase.estruturas.criterio.split(",");
  desenhar();
  window.scrollTo(0, 0);
}

async function irPara(nome) {
  if (estado && estado.fase) estado = await api("/api/menu", {});
  tela = nome;
  desenhar();
  window.scrollTo(0, 0);
}

// ------------------------------------------------------------------ desenho geral
function desenhar() {
  if (!estado) return;
  desenharSelos();
  if (estado.fase) return app.replaceChildren(telaFase(estado.fase));
  const telas = { menu: telaMenu, fases: telaEscolherFase, resolver: telaResolver,
                  instrucoes: telaInstrucoes, resultados: telaResultados, encerrado: telaEncerrado };
  app.replaceChildren(telas[tela]());
}

function desenharSelos() {                       // progresso: os 5 selos e o Cofre
  const n = estado.selos.filter(x => x.tem).length;
  document.getElementById("selos").replaceChildren(
    "Selos: ",
    ...estado.selos.map(x => h("span", { class: "selo" + (x.tem ? " tem" : ""), title: x.nome },
      (x.tem ? "◆ " : "◇ ") + x.curto)),
    h("span", { class: "selo" + (estado.cofre_aberto ? " tem" : "") },
      estado.cofre_aberto ? "Cofre aberto" : `Cofre fechado (${n}/5)`));
}

// ------------------------------------------------------------------ menu (RF01)
function telaMenu() {
  return h("div", {},
    caixa("Menu principal",
      h("p", { class: "intro" }, estado.intro.split("\n\n")[0].replace(/\n/g, " ")),
      h("div", { class: "menu" },
        h("button", { class: "btn grande primario", onclick: () => irPara("fases") }, "1 · Jogar"),
        h("button", { class: "btn grande", onclick: () => irPara("resolver") }, "2 · Resolver (solver BFS / DFS)"),
        h("button", { class: "btn grande", onclick: () => irPara("instrucoes") }, "3 · Instruções"),
        h("button", { class: "btn grande", onclick: () => irPara("resultados") }, "4 · Resultados"),
        h("button", { class: "btn grande", onclick: sair }, "0 · Sair"))),
    estado.cofre_aberto ? caixa("Cofre de Verificação aberto",
      h("p", {}, fluido(estado.final.slice(2).join("\n")))) : null);
}

function telaEscolherFase() {
  return caixa("Jogar · escolha a fase",
    h("div", { class: "lista-fases" }, estado.fases.map(f =>
      h("button", { class: "btn fase-item", onclick: () => abrirFase(f.numero) },
        h("b", {}, `Fase ${f.numero} · ${f.titulo}`),
        h("span", {}, f.resumo),
        h("span", { class: f.selo ? "ok" : "fraco" }, f.selo ? "◆ selo conquistado" : "◇ selo pendente")))),
    h("p", {}, h("button", { class: "btn", onclick: () => irPara("menu") }, "← Menu")));
}

async function sair() {
  await api("/api/sair", {});
  tela = "encerrado";
  desenhar();
}

function telaEncerrado() {
  if (window.apiNavegador)
    return caixa("Jogo encerrado", h("p", {}, "Pode fechar esta aba. Para jogar de novo, recarregue a página."));
  return caixa("Jogo encerrado",
    h("p", {}, "O servidor foi desligado. Pode fechar esta aba."),
    h("p", {}, "Para jogar de novo, rode ", h("code", {}, "python main.py --web"), " no terminal."));
}

// ------------------------------------------------------------------ Instruções
function telaInstrucoes() {
  return h("div", {},
    caixa("Instruções",
      h("div", { class: "texto" }, estado.intro.split("\n\n").map(p => h("p", {}, p.replace(/\n/g, " ")))),
      h("h3", {}, "Como jogar"),
      h("ul", {},
        h("li", {}, "Em Jogar, escolha uma fase. Cada fase mostra a mensagem de abertura, o objetivo e as regras."),
        h("li", {}, "Use os botões da fase. Cada ação recebe um aviso: verde quando é aceita, vermelho com o motivo quando é recusada."),
        h("li", {}, "Desfazer volta a última ação (usa uma pilha). Reiniciar recomeça só a fase atual."),
        h("li", {}, "Cada fase concluída dá um selo. Com os cinco selos, o Cofre de Verificação abre."),
        h("li", {}, "Em Resolver, o solver procura a solução sozinho com BFS ou DFS, usando as mesmas regras."),
        h("li", {}, "Em Resultados, as execuções do solver aparecem ordenadas (Merge Sort)."))),
    caixa("Glossário",
      h("dl", { class: "glossario" }, estado.glossario.map(([t, d]) => [h("dt", {}, t), h("dd", {}, d)]))),
    window.apiNavegador ? null :                // a versão do GitHub Pages não leva o registro
    caixa("Registro de uso de IAG (docs/uso_iag.md)",
      estado.uso_iag.length
        ? h("ul", {}, estado.uso_iag.map(([quem, objetivo]) => h("li", {}, h("b", {}, quem), " — ", objetivo)))
        : h("p", {}, "Arquivo docs/uso_iag.md não encontrado.")),
    h("p", {}, h("button", { class: "btn", onclick: () => irPara("menu") }, "← Menu")));
}

// ------------------------------------------------------------------ Resolver (solver)
function telaResolver() {
  const corpo = h("div", {}, h("p", {}, "Carregando…"));
  api("/api/solver-opcoes").then(info => corpo.replaceChildren(formSolver(info)));
  return h("div", {},
    caixa("Resolver · o solver procura a solução sozinho", corpo),
    h("p", {}, h("button", { class: "btn", onclick: () => irPara("menu") }, "← Menu")));
}

function formSolver(info, resultado = null, escolha = {}) {
  const selProb = h("select", {}, info.problemas.map(p =>
    h("option", { value: p.id, selected: (escolha.problema || info.selecionado) === p.id }, p.nome)));
  const selAlg = h("select", {}, [["todos", "BFS, DFS e DFS recursiva (comparar)"], ["bfs", "BFS (fila)"],
    ["dfs", "DFS iterativa (pilha)"], ["dfs-rec", "DFS recursiva"]].map(([v, r]) =>
    h("option", { value: v, selected: (escolha.algoritmo || "todos") === v }, r)));
  const inpEnergia = h("input", { type: "number", min: "0", max: "50", placeholder: "padrão do mapa",
                                  value: escolha.energia ?? "" });
  const ajustar = () => {
    const p = info.problemas.find(x => x.id === selProb.value);
    inpEnergia.disabled = !p || !p.tem_energia;
    if (inpEnergia.disabled) inpEnergia.value = "";
  };
  selProb.addEventListener("change", ajustar);
  ajustar();

  const form = h("form", { class: "form-solver", onsubmit: async ev => {
    ev.preventDefault();
    const nova = { problema: selProb.value, algoritmo: selAlg.value, energia: inpEnergia.value };
    const r = await api("/api/resolver", { ...nova, energia: nova.energia === "" ? null : Number(nova.energia) });
    form.parentElement.replaceChildren(formSolver(info, r, nova));
  } },
    h("label", {}, "Desafio ", selProb),
    h("label", {}, "Energia (h) ", inpEnergia),
    h("label", {}, "Algoritmo ", selAlg),
    h("button", { class: "btn primario", type: "submit" }, "Executar"));

  const blocos = [form];
  if (resultado && !resultado.execucoes && resultado.feedback) {
    blocos.push(h("p", { class: "aviso erro" }, resultado.feedback.mensagem));
  }
  if (resultado && resultado.execucoes) {
    blocos.push(
      h("table", {},
        h("thead", {}, h("tr", {}, ["Algoritmo", "Achou?", "Ações", "Custo (h)", "Estados expandidos",
          "Repetidos evitados", "Fronteira máx.", "AVL (estados / altura / rotações)", "Tempo (ms)"]
          .map(t => h("th", {}, t)))),
        h("tbody", {}, resultado.execucoes.map(x => h("tr", {},
          h("td", {}, x.algoritmo), h("td", {}, x.encontrou ? "sim" : "não"),
          h("td", {}, x.encontrou ? x.acoes : "—"), h("td", {}, x.encontrou ? x.custo : "—"),
          h("td", {}, x.expandidos), h("td", {}, x.repetidos), h("td", {}, x.fronteira_max),
          h("td", {}, `${x.estados_distintos} / ${x.altura_avl} / ${x.rotacoes_avl}`),
          h("td", {}, x.tempo_ms.toFixed(3)))))),
      ...resultado.execucoes.map(x => h("div", { class: "plano" },
        h("b", {}, `${x.algoritmo}: `),
        x.encontrou ? x.plano.join(" → ") : "nenhum caminho válido dentro da energia.",
        h("details", {}, h("summary", {}, "Árvore de busca (primeiros nós)"), h("pre", {}, x.arvore_amostra)))),
      h("p", { class: "fraco" }, "A árvore completa de cada algoritmo fica em saida/arvore_<algoritmo>.txt e .mmd."));
  }
  return h("div", {}, blocos);
}

// ------------------------------------------------------------------ Resultados
function telaResultados() {
  const corpo = h("div", {}, h("p", {}, "Carregando…"));
  api("/api/resultados").then(r => corpo.replaceChildren(
    !r.linhas.length
      ? h("p", {}, "Nenhuma execução do solver nesta sessão. Use Resolver primeiro.")
      : h("div", {},
          h("p", {}, "Execuções do solver, ordenadas por problema e estados expandidos com o Merge Sort do projeto. ",
            `Salvo em ${r.arquivo}.`),
          h("table", {},
            h("thead", {}, h("tr", {}, ["Problema", "Algoritmo", "Ações", "Custo", "Expandidos", "Repetidos",
              "AVL (n / h / rot.)", "Tempo (ms)"].map(t => h("th", {}, t)))),
            h("tbody", {}, r.linhas.map(l => h("tr", {},
              h("td", {}, l.problema), h("td", {}, l.algoritmo), h("td", {}, l.acoes ?? "—"),
              h("td", {}, l.custo ?? "—"), h("td", {}, l.expandidos), h("td", {}, l.repetidos),
              h("td", {}, `${l.estados_avl} / ${l.altura_avl} / ${l.rotacoes_avl}`),
              h("td", {}, Number(l.tempo_ms).toFixed(3)))))))));
  return h("div", {},
    caixa("Resultados da sessão", corpo),
    h("p", {}, h("button", { class: "btn", onclick: () => irPara("menu") }, "← Menu")));
}

// ------------------------------------------------------------------ tela de uma fase
function telaFase(f) {
  const info = estado.fases.find(x => x.numero === f.numero);
  const e = f.estruturas;
  const fb = estado.feedback;
  // O relatório da Fase 5 já aparece inteiro logo abaixo: o aviso não precisa repeti-lo.
  const msg = fb && f.numero === 5 && e.relatorio_texto && fb.mensagem.startsWith("RELATÓRIO")
    ? "Relatório emitido: veja abaixo." : fb && fb.mensagem;
  const desenhos = { 1: fase1, 2: fase2, 3: fase3, 4: fase4, 5: fase5 };
  const nDesfazer = e.desfazer_disponivel ?? e.historico;

  return h("div", {},
    h("div", { class: "barra-fase" },
      h("h1", {}, f.titulo),
      h("div", { class: "botoes" },
        botao(nDesfazer != null ? `↶ Desfazer (${nDesfazer})` : "↶ Desfazer", "desfazer"),
        botao("⟲ Reiniciar fase", "reiniciar"),
        h("button", { class: "btn", onclick: () => irPara("fases") }, "← Fases"))),
    h("details", { class: "caixa abertura", open: aberturaAberta,
                   // o evento chega depois do desenho: ignora o de uma tela que já foi trocada
                   ontoggle: ev => { if (ev.target.isConnected) aberturaAberta = ev.target.open; } },
      h("summary", {}, "Mensagem de abertura e regras da fase"),
      h("p", { class: "citacao" }, info.abertura),
      h("p", {}, fluido(info.situacao)),
      h("div", { class: "objetivo" }, fluido(f.objetivo))),
    fb ? h("div", { class: "aviso " + (fb.aceita ? "ok" : "erro") + (msg.includes("   ") ? " mono" : "") },
      msg) : null,
    f.concluida ? avisoSelo(f) : null,
    desenhos[f.numero](e));
}

function avisoSelo(f) {
  const final = estado.cofre_aberto && f.numero === 5;
  const proxima = estado.fases.find(x => !x.selo);
  return h("div", { class: "aviso selo-ganho" },
    h("b", {}, final ? "Cofre de Verificação aberto!" : `◆ ${estado.selos[f.numero - 1].nome} conquistado.`),
    final ? h("p", {}, fluido(estado.final.slice(2).join("\n"))) : null,
    h("div", { class: "botoes" },
      proxima ? h("button", { class: "btn primario", onclick: () => abrirFase(proxima.numero) },
        `Ir para a Fase ${proxima.numero}`) : null,
      h("button", { class: "btn", onclick: () => irPara("menu") }, "Menu")));
}

// ------------------------------------------------------------------ Fase 1
const CAMPOS = [["zona", "Zona"], ["secao", "Seção"], ["horario", "Horário"],
                ["opcao", "Opção"], ["id", "ID"], ["status", "Status"]];

function tabelaRegistros(regs, violacao = null) {
  return h("table", {},
    h("thead", {}, h("tr", {}, ["#", "ID", "Zona", "Seção", "Opção", "Horário", "Status"].map(t => h("th", {}, t)))),
    h("tbody", {}, regs.map((r, i) =>
      h("tr", { class: violacao !== null && (i === violacao || i === violacao + 1) ? "violacao" : null },
        h("td", {}, i + 1), h("td", {}, r.id), h("td", {}, String(r.zona).padStart(2, "0")),
        h("td", {}, String(r.secao).padStart(3, "0")), h("td", {}, r.opcao), h("td", {}, r.horario),
        h("td", {}, r.status)))));
}

function alternarCampo(c) {
  criterio = criterio.includes(c) ? criterio.filter(x => x !== c) : [...criterio, c];
  if (criterio.length) enviar("criterio " + criterio.join(","));
  else desenhar();
}

function fase1(e) {
  const u = e.ultima_ordenacao;
  const temChave = criterio.length > 0 && e.criterio;
  return h("div", { class: "duas-colunas" },
    caixa(`Registros (${e.registros.length})` + (e.seed != null ? ` · seed ${e.seed}` : ""),
      tabelaRegistros(e.registros, e.violacao),
      u ? h("p", {}, `Última ordenação: ${u.algoritmo} · ${u.comparacoes} comparações · ` +
        `${u.movimentacoes} movimentações · ${u.tempo_ms.toFixed(3)} ms`) : null),
    h("div", {},
      caixa("1 · Critério de ordenação",
        h("p", {}, "Clique nos campos na ordem de prioridade:"),
        h("div", { class: "botoes" }, CAMPOS.map(([c, rot]) => {
          const i = criterio.indexOf(c);
          return h("button", { class: "btn" + (i >= 0 ? " ativo" : ""), onclick: () => alternarCampo(c) },
            i >= 0 ? `${i + 1}º ${rot}` : rot);
        })),
        h("p", {}, "Chave: ", h("b", {}, criterio.length ? criterio.join(" → ") : "(nenhuma)"))),
      caixa("2 · Algoritmo",
        h("div", { class: "botoes" },
          ["bubble", "merge", "quick"].map(a => h("button", {
            class: "btn", disabled: !temChave, onclick: () => enviar("ordenar " + a),
          }, { bubble: "Bubble Sort", merge: "Merge Sort", quick: "Quick Sort" }[a])),
          h("button", { class: "btn", disabled: !temChave, onclick: () => enviar("comparar") }, "Comparar os três"))),
      caixa("3 · Conferência",
        h("p", {}, "Envie o lote quando achar que está na ordem exigida pela auditoria."),
        botao("Enviar lote para auditoria", "enviar", "primario"))));
}

// ------------------------------------------------------------------ Fase 2
function fichas(itens, descricoes, vazio) {
  return itens.length
    ? h("div", { class: "fichas" }, itens.map(x => h("span", { class: "ficha", title: descricoes[x] || "" }, x)))
    : h("p", { class: "fraco" }, vazio);
}

function fase2(e, extra = null) {
  const frente = e.fila[0];
  const topo = e.pilha_topo_base[0];
  const feitos = e.custodia.length;
  return h("div", {},
    caixa("Sequência exigida no livro de custódia",
      h("div", { class: "fichas" }, e.alvo.map((x, i) =>
        h("span", { class: "ficha" + (i < feitos ? " feita" : x === e.proximo ? " proxima" : ""),
                    title: e.descricoes[x] || "" }, x))),
      h("p", {}, e.proximo ? ["Próximo exigido: ", h("b", {}, e.proximo), ` — ${e.descricoes[e.proximo] || ""}`]
                           : "Custódia completa.")),
    h("div", { class: "tres-colunas" },
      caixa(`Fila de chegada (FIFO) · ${e.fila.length}`,
        h("p", { class: "fraco" }, "Só a frente da fila pode ser processada."),
        fichas(e.fila, e.descricoes, "(vazia)"),
        frente ? h("p", {}, "Na frente: ", h("b", {}, frente), ` — ${e.descricoes[frente] || ""}`) : null,
        h("div", { class: "botoes" },
          botao(`Aceitar ${frente || ""} → custódia`, "aceitar"),
          botao(`Guardar ${frente || ""} → pilha`, "guardar"),
          botao(`Arquivar ${frente || ""} → arquivo`, "arquivar"))),
      caixa(`Pilha temporária (LIFO) · ${e.pilha_topo_base.length}/${e.capacidade}`,
        h("p", { class: "fraco" }, "Só o topo pode sair (o último que entrou)."),
        e.pilha_topo_base.length
          ? h("ol", { class: "pilha" }, e.pilha_topo_base.map((x, i) =>
              h("li", { title: e.descricoes[x] || "" }, x, i === 0 ? "  ← topo" : "")))
          : h("p", { class: "fraco" }, "(vazia)"),
        h("div", { class: "botoes" }, botao(`Retirar ${topo || ""} → custódia`, "retirar"))),
      caixa("Listas ligadas",
        h("p", {}, h("b", {}, `Livro de custódia (${feitos}/${e.alvo.length})`), " — duplamente ligada, insere no fim"),
        fichas(e.custodia, e.descricoes, "(vazio)"),
        h("p", {}, h("b", {}, `Arquivo (${e.arquivo.length})`), " — fora da cadeia, em ordem de ID"),
        fichas(e.arquivo, e.descricoes, "(vazio)"))),
    extra);
}

// ------------------------------------------------------------------ Fase 3 (mapa)
function layoutMapa(g, inicio) {                 // camadas por distância (BFS) a partir do início
  const viz = {};
  g.vertices.forEach(v => { viz[v.id] = []; });
  g.arestas.forEach(a => { viz[a.origem].push(a.destino); viz[a.destino].push(a.origem); });
  const nivel = { [inicio]: 0 };
  const fila = [inicio];
  while (fila.length) {
    const u = fila.shift();
    for (const w of viz[u]) if (!(w in nivel)) { nivel[w] = nivel[u] + 1; fila.push(w); }
  }
  let max = Math.max(0, ...Object.values(nivel));
  g.vertices.forEach(v => { if (!(v.id in nivel)) nivel[v.id] = ++max; });
  const camadas = [];
  g.vertices.forEach(v => (camadas[nivel[v.id]] ||= []).push(v.id));
  const pos = {};
  const W = 840, H = Math.max(380, Math.max(...camadas.map(c => c.length)) * 130);
  camadas.forEach((cam, i) => {
    if (i > 0) {
      const media = id => {
        const ys = viz[id].filter(w => pos[w]).map(w => pos[w].y);
        return ys.length ? ys.reduce((a, b) => a + b) / ys.length : H / 2;
      };
      cam.sort((a, b) => media(a) - media(b));
    }
    const x = camadas.length === 1 ? W / 2 : 70 + i * (W - 140) / (camadas.length - 1);
    cam.forEach((id, j) => { pos[id] = { x, y: (j + 1) * H / (cam.length + 1) }; });
  });
  return { pos, W, H };
}

function distSegmento(pt, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy;
  const t = L ? Math.max(0, Math.min(1, ((pt.x - a.x) * dx + (pt.y - a.y) * dy) / L)) : 0;
  return Math.hypot(pt.x - (a.x + t * dx), pt.y - (a.y + t * dy));
}

function desenharMapa(e, mover) {
  const g = e.grafo, st = e.estado;
  const inicio = e.inicio || e.trilha[0];
  const { pos, W, H } = layoutMapa(g, inicio);
  const passos = e.trilha.filter(x => x !== "⚿");
  const naTrilha = new Set();
  for (let i = 1; i < passos.length; i++) naTrilha.add([passos[i - 1], passos[i]].sort().join("-"));

  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "mapa", role: "img", "aria-label": "Mapa das seções" });
  for (const a of g.arestas) {
    const p = pos[a.origem], q = pos[a.destino];
    const cls = "aresta" + (naTrilha.has([a.origem, a.destino].sort().join("-")) ? " trilha" : "") +
                (a.requer_pista || a.requer_porta ? " cond" : "") + (!a.ativa ? " inativa" : "");
    // Uma reta que passa por cima de outro local parece ligá-lo: nesse caso vira curva.
    const meio = g.vertices.find(v => v.id !== a.origem && v.id !== a.destino && distSegmento(pos[v.id], p, q) < 34);
    let mx = (p.x + q.x) / 2, my = (p.y + q.y) / 2;
    if (meio) {
      const dx = q.x - p.x, dy = q.y - p.y, len = Math.hypot(dx, dy) || 1, o = pos[meio.id];
      const lado = Math.sign(dx * (o.y - p.y) - dy * (o.x - p.x)) || 1;
      const cx = mx + (dy / len) * 120 * lado, cy = my - (dx / len) * 120 * lado;
      svg.append(s("path", { class: cls, d: `M ${p.x} ${p.y} Q ${cx} ${cy} ${q.x} ${q.y}` }));
      mx = (mx + cx) / 2; my = (my + cy) / 2;
    } else {
      svg.append(s("line", { class: cls, x1: p.x, y1: p.y, x2: q.x, y2: q.y }));
    }
    const req = [a.requer_pista ? "exige " + a.requer_pista : "", a.requer_porta ? "porta " + a.requer_porta : "",
                 !a.ativa ? "interrompida" : ""].filter(Boolean).join(", ");
    svg.append(s("text", { class: "rotulo-aresta", x: mx, y: my - 4 }, `${a.custo} h`));
    if (req) svg.append(s("text", { class: "rotulo-aresta req", x: mx, y: my + 11 }, req));
  }
  for (const v of g.vertices) {
    const p = pos[v.id], m = mover[v.id];
    const cls = "no" + (v.id === st.posicao ? " atual" : m ? (m.ok ? " pode" : " bloq") : "") +
                (v.id === e.destino ? " destino" : "");
    const dica = `${v.id} — ${v.nome}: ${v.descricao}` +
                 (m && !m.ok ? `\nBloqueado: ${m.motivo}` : m ? "\nClique para ir até aqui." : "");
    const extras = [v.pista ? "pista " + v.pista : "", v.terminal_porta ? "terminal " + v.terminal_porta : "",
                    v.id === inicio ? "início" : "", v.id === e.destino ? "destino" : ""].filter(Boolean).join(" · ");
    svg.append(s("g", { class: cls, onclick: v.id !== st.posicao ? () => enviar("mover " + v.id) : null },
      s("title", {}, dica),
      s("circle", { cx: p.x, cy: p.y, r: 24 }),
      s("text", { class: "id", x: p.x, y: p.y }, v.id),
      s("text", { class: "nome", x: p.x, y: p.y + 38 }, v.nome),
      extras ? s("text", { class: "extra", x: p.x, y: p.y - 32 }, extras) : null));
  }
  return svg;
}

function fase3(e, extra = null) {
  const st = e.estado, g = e.grafo;
  const nome = c => (e.nomes || {})[c] ? `${c} (${e.nomes[c]})` : c;
  const mover = {};
  let ativar = null;
  for (const [acao, val] of e.saidas) {
    if (acao.tipo === "mover") mover[acao.args[0].toUpperCase()] = val;
    else if (acao.tipo === "ativar") ativar = { porta: acao.args[0], val };
  }
  const aqui = g.vertices.find(v => v.id === st.posicao);
  const custoDe = id => (g.arestas.find(a => (a.origem === st.posicao && a.destino === id) ||
                                             (a.destino === st.posicao && a.origem === id)) || {}).custo;
  const portaAberta = ativar && st.portas.includes(ativar.porta);

  return h("div", {},
    caixa("Estado atual = (posição, pistas, portas, energia)",
      h("ul", { class: "estado" },
        h("li", {}, h("b", {}, "Posição: "), `${aqui.id} — ${aqui.nome}`),
        h("li", {}, h("b", {}, "Pistas coletadas: "), st.pistas.length ? st.pistas.map(nome).join(", ") : "nenhuma"),
        h("li", {}, h("b", {}, "Portas liberadas: "), st.portas.length ? st.portas.map(nome).join(", ") : "nenhuma"),
        h("li", {}, h("b", {}, "Energia: "), `${st.energia} de ${e.energia_inicial} h`)),
      h("p", {}, h("b", {}, "Trilha: "), e.trilha.map(x => x === "⚿" ? "(ativou porta)" : x).join(" → "))),
    h("div", { class: "duas-colunas mapa-colunas" },
      caixa("Mapa (clique num local vizinho para ir até ele)",
        desenharMapa(e, mover),
        h("p", { class: "fraco" }, "Azul: posição atual · verde: dá para ir · vermelho: bloqueado · " +
          "tracejado: passagem com condição · linha grossa: trilha percorrida.")),
      caixa(`Ações a partir de ${aqui.id}`,
        h("div", { class: "acoes" },
          Object.entries(mover).map(([id, val]) => h("button", {
            class: "btn" + (val.ok ? "" : " bloqueado"), title: val.motivo || "",
            onclick: () => enviar("mover " + id),
          }, val.ok ? `Ir para ${id} (${custoDe(id)} h)` : `${id}: bloqueado`)),
          ativar && !portaAberta ? h("button", { class: "btn primario", onclick: () => enviar("ativar") },
            `Ativar porta ${ativar.porta} (${e.custo_ativacao || 1} h)`) : null,
          portaAberta ? h("p", {}, `Porta ${ativar.porta} já liberada.`) : null),
        Object.values(mover).some(v => !v.ok)
          ? h("ul", { class: "fraco" }, Object.entries(mover).filter(([, v]) => !v.ok)
              .map(([id, v]) => h("li", {}, `${id}: ${v.motivo}`)))
          : null)),
    extra);
}

// ------------------------------------------------------------------ Fase 4 (AVL)
function desenharAVL(raiz) {
  if (!raiz) return h("p", { class: "fraco" }, "A árvore ainda está vazia.");
  const nos = []; let i = 0, prof = 0;
  (function visita(n, d) {                       // em ordem: x = posição, y = profundidade
    if (!n) return;
    visita(n.esq, d + 1);
    n._x = i++; n._d = d; prof = Math.max(prof, d); nos.push(n);
    visita(n.dir, d + 1);
  })(raiz, 0);
  const DX = 120, DY = 70, W = Math.max(i * DX, 300), H = (prof + 1) * DY + 20;
  const X = n => n._x * DX + DX / 2 + (W - i * DX) / 2, Y = n => n._d * DY + 30;
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "avl" });
  nos.forEach(n => [n.esq, n.dir].forEach(c => c && svg.append(s("line", { x1: X(n), y1: Y(n), x2: X(c), y2: Y(c) }))));
  nos.forEach(n => svg.append(s("g", {},
    s("rect", { x: X(n) - 56, y: Y(n) - 18, width: 112, height: 36, rx: 6 }),
    s("text", { x: X(n), y: Y(n) - 4 }, n.rotulo),
    s("text", { class: "fb", x: X(n), y: Y(n) + 11 }, `h=${n.altura} fb=${n.fb > 0 ? "+" : ""}${n.fb}`))));
  return svg;
}

function fase4(e) {
  const rot = e.rotacoes ? Object.entries(e.rotacoes).map(([k, v]) => `${k}=${v}`).join(" ") : "";
  const partes = [h("p", {}, `Acertos: ${e.acertos} · Erros: ${e.erros}`)];

  if (e.etapa === "pares") {
    const linhas = t => h("ul", {}, t.split(" · ").map(x => h("li", {}, x)));
    partes.push(caixa(`Etapa 1 · Par ${e.par_num} de ${e.pares_total}: as duas situações são o mesmo estado?`,
      h("div", { class: "duas-colunas" },
        h("div", {}, h("b", {}, "Situação A"), linhas(e.texto_s)),
        h("div", {}, h("b", {}, "Situação B"), linhas(e.texto_t))),
      h("div", { class: "botoes" }, botao("Igual (mesma chave)", "igual"), botao("Diferente", "diferente"))));
  }
  if (e.etapa === "indexar") {
    partes.push(caixa(`Etapa 2 · Inserção ${e.chave_num} de ${e.chaves_total} na AVL`,
      h("p", {}, "Chave a inserir (local | pistas | portas | horas): ", h("code", {}, e.proxima)),
      h("p", {}, "O que acontece ao inserir esta chave?"),
      h("div", { class: "botoes" },
        botao("Nova, sem rotação", "prever nova nenhuma"),
        botao("Nova, rotação LL", "prever nova LL"), botao("Nova, rotação RR", "prever nova RR"),
        botao("Nova, rotação LR", "prever nova LR"), botao("Nova, rotação RL", "prever nova RL"),
        botao("Repetida (já está na árvore)", "prever repetida"))));
  }
  if (e.prova) {
    const p = e.prova;
    partes.push(caixa(`Etapa 3 · BFS explorando todo o mapa com ${p.energia} h`,
      h("table", {},
        h("thead", {}, h("tr", {}, ["", "Estados expandidos", "Tempo (ms)"].map(t => h("th", {}, t)))),
        h("tbody", {},
          h("tr", {}, h("td", {}, "Com a AVL de visitados"), h("td", {}, p.com.expandidos), h("td", {}, p.com.tempo_ms.toFixed(1))),
          h("tr", {}, h("td", {}, "Sem memória de visitados"), h("td", {}, p.sem.expandidos), h("td", {}, p.sem.tempo_ms.toFixed(1))))),
      e.etapa === "prova" ? h("div", { class: "botoes" }, botao("Abrir o cofre", "abrir", "primario")) : null));
  }
  if ("arvore" in e) {
    partes.push(caixa(`Árvore AVL · ${e.tamanho} chaves · altura ${e.altura} · rotações ${rot}`,
      desenharAVL(e.arvore_nos),
      h("p", { class: "fraco" }, "Em cada nó: a chave, a altura (h) e o fator de balanceamento fb = h(esq) − h(dir).")));
  }
  return h("div", {}, partes);
}

// ------------------------------------------------------------------ Fase 5
function fase5(e) {
  const resolver = h("div", { class: "botoes" },
    h("span", {}, "Ou deixe o solver fazer esta etapa: "),
    botao("Resolver com BFS", "resolver bfs"), botao("com DFS", "resolver dfs"),
    botao("com DFS recursiva", "resolver dfs-rec"));
  const partes = [h("p", {}, h("b", {}, "Etapas: "),
    e.progresso.map(([nome, feito, atual]) => (feito ? "✓ " : atual ? "▶ " : "") + nome).join(" → "),
    e.instrucao ? `  ·  ${e.instrucao}` : "")];

  if (e.etapa === "lote") {
    partes.push(caixa("Etapa 1 · Escolha o lote (uma zona eleitoral)",
      h("div", { class: "botoes" }, e.lotes.map(([nome, n, conf]) =>
        botao(`Lote ${nome} (${n} registros, ${conf} conferidos)`, "lote " + nome)))));
  }
  if (e.etapa === "ordenar") {
    partes.push(caixa(`Etapa 2 · Ordene o lote ${e.lote} (zona → seção → horário)`,
      h("div", { class: "botoes" }, botao("Merge Sort", "ordenar merge"), botao("Bubble Sort", "ordenar bubble"),
        botao("Quick Sort", "ordenar quick")),
      tabelaRegistros(e.registros)));
  }
  if (e.sub) {
    const [n, sub] = e.sub;
    partes.push(n === 2 ? fase2(sub.estruturas, resolver) : fase3(sub.estruturas, resolver));
  }
  if (e.etapa === "relatorio") {
    partes.push(caixa("Etapa 5 · Relatório de encerramento",
      h("p", {}, "O validador refaz do zero a ordenação, a custódia, as regras do mapa e a comparação BFS × DFS."),
      botao("Emitir relatório", "relatorio", "primario")));
  }
  if (e.relatorio_texto) {
    partes.push(caixa("Relatório de encerramento",
      h("pre", {}, e.relatorio_texto),
      e.arquivo_relatorio ? h("p", { class: "fraco" }, `Salvo em ${e.arquivo_relatorio}`) : null));
  }
  return h("div", {}, partes);
}

// ------------------------------------------------------------------ início
document.getElementById("btn-menu").addEventListener("click", () => irPara("menu"));
api("/api/estado").then(r => { estado = r; desenhar(); });
