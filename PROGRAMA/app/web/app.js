/* HIPNO·LAB — interface (JS puro, offline). Conversa com app/servidor.py. */
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let CAT = null;          // catalogo do servidor
let S = null;            // sessao atual
let ARQ = null;          // arquivo da sessao (relativo)
let SUJO = false;
let sessaoGeracao = 0, sessaoRevisao = 0, salvandoSessao = false;
let STATUS = {};
const LS = {
  ler(k, d) { try { const v = localStorage.getItem("hipnolab." + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  gravar(k, v) { try { localStorage.setItem("hipnolab." + k, JSON.stringify(v)); } catch (e) { } },
};

// ------------------------------------------------------------------ API
// 07/12 (doug: "acrescenta um botão de processamento que mostra a porcentagem ... que vai até 100"): ESFERA DE PROGRESSO.
// Toda ação que demora mais de meio segundo mostra a esfera com a porcentagem. Nos trabalhos com etapas (exportar, player,
// clonar, YouTube, teste de sensibilidade...) a porcentagem é a real, vinda do motor. Nas ações de uma vez só é uma estimativa
// pelo tempo que aquela ação levou nas outras vezes (aprende sozinha): sobe até 95% e vai a 100% quando termina.
const ESF = {
  vivos: new Map(), n: 0,
  rapidas: ["/api/job", "/api/ping", "/api/status", "/api/grafo/pulso", "/api/grafo/preferencia", "/api/sensibilidade/marcar_sessao", "/api/sessao/salvar"],
  nomes: [["/api/clonar", "Processando o áudio"], ["/api/voz", "Preparando a voz"], ["/api/imagem/gerar", "Gerando a imagem"], ["/api/padroes", "Gerando o padrão"],
    ["/api/roteiro", "Montando o roteiro"], ["/api/sessao/magica", "Montando a sessão"], ["/api/audio", "Preparando o som"], ["/api/visual", "Desenhando"],
    ["/api/exportar", "Exportando"], ["/api/youtube", "Preparando o vídeo"], ["/api/player", "Preparando a sessão"], ["/api/sensibilidade", "Preparando o teste"]],
  rotulo(r) { const a = this.nomes.find(([k]) => r.startsWith(k)); return a ? a[1] : "Processando"; },
  el() {
    let e = document.getElementById("esfera-progresso");
    if (!e) {
      e = document.createElement("div"); e.id = "esfera-progresso";
      e.innerHTML = '<div class="esf-bola"><div class="esf-anel"></div><b class="esf-pct">0%</b></div><div class="esf-txt"><b class="esf-rot"></b><small class="esf-msg"></small></div>';
      document.body.appendChild(e);
    }
    return e;
  },
  desenhar() {
    const e = this.el(), vis = [...this.vivos.values()].filter((v) => v.vis);
    if (!vis.length) { e.classList.remove("on"); return; }
    const v = vis[vis.length - 1], p = Math.max(0, Math.min(100, Math.round(v.pct)));
    e.querySelector(".esf-pct").textContent = p + "%";
    e.querySelector(".esf-anel").style.setProperty("--p", p);
    e.querySelector(".esf-rot").textContent = v.rot + (vis.length > 1 ? ` (+${vis.length - 1})` : "");
    e.querySelector(".esf-msg").textContent = v.msg || (v.real ? "" : "estimativa pelo tempo das outras vezes");
    e.classList.add("on");
  },
  inicio(rota) {
    const id = "c" + (++this.n), est = Math.max(1.5, LS.ler("dur." + rota, 8)), t0 = performance.now();
    const v = { rot: this.rotulo(rota), pct: 0, msg: "", real: false, vis: false, rota, t0 };
    v.tick = setInterval(() => {
      const s = (performance.now() - t0) / 1000;
      if (s > 0.5) v.vis = true;
      if (!v.real) v.pct = 95 * (1 - Math.exp(-s / (est * 0.55)));
      if (v.vis) this.desenhar();
    }, 120);
    this.vivos.set(id, v);
    return id;
  },
  fim(id, aprender) {
    const v = this.vivos.get(id); if (!v) return;
    clearInterval(v.tick);
    if (aprender) { const s = (performance.now() - v.t0) / 1000, ant = LS.ler("dur." + v.rota, s); LS.gravar("dur." + v.rota, Math.round((ant * 0.6 + s * 0.4) * 10) / 10); }
    if (!v.vis) { this.vivos.delete(id); return; }
    v.pct = 100; v.msg = "pronto"; this.desenhar();
    setTimeout(() => { this.vivos.delete(id); this.desenhar(); }, 500);
  },
  real(chave, frac, msg) {                          // progresso real de um trabalho do motor (esperarJob)
    let v = this.vivos.get(chave);
    if (!v) { v = { rot: "Processando", pct: 0, msg: "", real: true, vis: true, t0: performance.now() }; this.vivos.set(chave, v); }
    v.real = true; v.vis = true; v.pct = 100 * (frac || 0); v.msg = msg || ""; this.desenhar();
  },
};

async function api(rota, corpo) {
  const op = corpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) };
  const base = rota.split("?")[0];
  if (base === "/api/grafo/praticas") op.headers = {...op.headers, "X-HEM-Action": "preferencias-pratica"};
  if (base === "/api/sessao/restaurar" && op.headers) op.headers["X-HEM-Action"] = "restaurar-sessao";
  const eid = corpo !== undefined && !ESF.rapidas.some((x) => base.startsWith(x)) ? ESF.inicio(base) : null;
  let ok = false;
  try { const j = await apiCru(rota, op); ok = true; return j; }
  finally { if (eid) ESF.fim(eid, ok); }
}
async function apiCru(rota, op) {
  let r;
  try { r = await fetch(rota, op); }
  catch (e) { motorCaiu(true); throw new Error("o motor do laboratório não respondeu (ele pode ter sido fechado)"); }
  motorCaiu(false);
  let j = null;
  try { j = await r.json(); } catch (e) { throw new Error("resposta inválida do servidor"); }
  if (!r.ok) throw new Error(j && j.erro ? j.erro : "erro " + r.status);
  return j;
}
let FALHAS_PING = 0;
function motorCaiu(caiu) {
  FALHAS_PING = caiu ? FALHAS_PING + 1 : 0;
  const b = $("#aviso-motor"); if (!b) return;
  b.style.display = FALHAS_PING >= 2 ? "" : "none";
}
async function esperarJob(id, aoProgresso, vigente = () => true) {
  const chave = "job" + id;
  try {
    for (;;) {
      if (!vigente()) return null;
      const j = await api("/api/job?id=" + id);
      if (!vigente()) return null;
      if (aoProgresso) aoProgresso(j);
      ESF.real(chave, j.progresso, j.msg);           // 07/12: a esfera mostra a porcentagem real do trabalho
      if (j.pronto) { if (j.erro) throw new Error(j.erro); return j.resultado; }
      await new Promise((r) => setTimeout(r, 650));
    }
  } finally { ESF.real(chave, 1, "pronto"); setTimeout(() => { ESF.vivos.delete(chave); ESF.desenhar(); }, 600); }
}

// ------------------------------------------------------------------ efeitos
let AC = null;
function blip(f = 660, d = 0.07, v = 0.05) {
  if (!$("#sons-ui").checked) return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    const o = AC.createOscillator(), g = AC.createGain();
    o.type = "sine"; o.frequency.setValueAtTime(f, AC.currentTime);
    o.frequency.exponentialRampToValueAtTime(f * 1.5, AC.currentTime + d);
    g.gain.setValueAtTime(v, AC.currentTime); g.gain.exponentialRampToValueAtTime(0.0001, AC.currentTime + d);
    o.connect(g).connect(AC.destination); o.start(); o.stop(AC.currentTime + d + 0.02);
  } catch (e) { }
}
function toast(msg, tipo = "") {
  const t = document.createElement("div");
  t.className = "toast " + tipo; t.innerHTML = msg;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.style.opacity = "0"; t.style.transition = ".4s"; }, 4200);
  setTimeout(() => t.remove(), 4700);
  if (tipo === "erro") blip(220, 0.18, 0.06); else blip(880, 0.06, 0.03);
}
function confete() {
  const c = $("#confete"), x = c.getContext("2d");
  c.width = innerWidth; c.height = innerHeight;
  const P = Array.from({ length: 160 }, () => ({ x: innerWidth / 2, y: innerHeight / 2, vx: (Math.random() - .5) * 16, vy: (Math.random() - .9) * 14,
    c: `hsl(${Math.random() * 360},100%,65%)`, r: 3 + Math.random() * 5, a: 1 }));
  let n = 0;
  (function q() {
    x.clearRect(0, 0, c.width, c.height);
    for (const p of P) { p.x += p.vx; p.y += p.vy; p.vy += 0.35; p.a -= 0.012; x.globalAlpha = Math.max(0, p.a); x.fillStyle = p.c; x.fillRect(p.x, p.y, p.r, p.r * 1.6); }
    if (++n < 110) requestAnimationFrame(q); else x.clearRect(0, 0, c.width, c.height);
  })();
  blip(523, .1, .05); setTimeout(() => blip(659, .1, .05), 110); setTimeout(() => blip(784, .16, .05), 220);
}
const debounce = (f, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => f(...a), ms); }; };
const fmt = (s) => { s = Math.max(0, Math.round(s)); const m = Math.floor(s / 60); return m >= 60 ? `${Math.floor(m / 60)}h${String(m % 60).padStart(2, "0")}` : `${m}:${String(s % 60).padStart(2, "0")}`; };
const fmtMB = (b) => b > 1e9 ? (b / 1e9).toFixed(2) + " GB" : (b / 1e6).toFixed(1) + " MB";

// ------------------------------------------------------------------ fundo cosmico
(function cosmos() {
  const c = $("#cosmos"), x = c.getContext("2d");
  let E = [];
  function tam() { c.width = innerWidth; c.height = innerHeight; E = Array.from({ length: 240 }, novo); }
  function novo() { return { a: Math.random() * 6.283, r: Math.random() * 40, v: .15 + Math.random() * .9, h: 180 + Math.random() * 140 }; }
  addEventListener("resize", tam); tam();
  (function q() {
    if (!document.hidden && !$("#player").classList.contains("on")) {
      x.fillStyle = "rgba(5,4,13,.35)"; x.fillRect(0, 0, c.width, c.height);
      const cx = c.width / 2, cy = c.height / 2, R = Math.hypot(cx, cy);
      for (const e of E) {
        e.r += e.v * (0.4 + e.r / R * 2.2);
        if (e.r > R) Object.assign(e, novo());
        const k = e.r / R;
        x.fillStyle = `hsla(${e.h},100%,75%,${Math.min(1, k * 1.6)})`;
        x.fillRect(cx + Math.cos(e.a) * e.r, cy + Math.sin(e.a) * e.r, 1 + k * 2, 1 + k * 2);
      }
    }
    requestAnimationFrame(q);
  })();
})();

// ------------------------------------------------------------------ caminhos no objeto
function pegar(o, cam) { return cam.split(".").reduce((a, k) => (a == null ? undefined : a[k]), o); }
function por(o, cam, v) {
  const ks = cam.split("."); let a = o;
  for (let i = 0; i < ks.length - 1; i++) { if (a[ks[i]] == null || typeof a[ks[i]] !== "object") a[ks[i]] = {}; a = a[ks[i]]; }
  a[ks[ks.length - 1]] = v;
}

// ------------------------------------------------------------------ binds
function lerBinds() {
  for (const el of $$("[data-bind]")) {
    const v = pegar(S, el.dataset.bind);
    if (el.type === "checkbox") el.checked = !!v;
    else if (v !== undefined && v !== null) el.value = v;
    else if (el.tagName === "SELECT") el.value = "";
  }
  mostrarValores();
}
function mostrarValores() {
  for (const el of $$("[data-mostra]")) {
    let v = pegar(S, el.dataset.mostra);
    if (typeof v === "number") v = Math.abs(v) >= 10 ? Math.round(v) : (+v).toFixed(2).replace(/\.?0+$/, "") || "0";
    el.textContent = v ?? "";
  }
}
document.addEventListener("input", (ev) => {
  const el = ev.target;
  if (!el.dataset || !el.dataset.bind || !S) return;
  let v = el.type === "checkbox" ? el.checked : el.value;
  if (el.dataset.tipo === "n") v = parseFloat(v);
  por(S, el.dataset.bind, v);
  mudou(el.dataset.bind);
});
document.addEventListener("change", (ev) => {
  const el = ev.target;
  if (el.dataset && el.dataset.bind && el.tagName === "SELECT") mudou(el.dataset.bind);
});

function mudou(cam) {
  sessaoRevisao++;
  SUJO = true;
  mostrarValores();
  atualizarChips();
  if (/^(visual|mandala|imagem)/.test(cam)) {
    agendarPrevia();
    if (cam === "visual.camada2" || cam === "visual.camada") $("#box-mandala").style.display = temMandala() ? "" : "none";
    if (cam === "visual.paleta") desenharCamadas();
  }
  if (cam === "visual.pulso_luz" && S.visual.pulso_luz > 0 && !LS.ler("aviso_pulso", false)) {
    LS.gravar("aviso_pulso", true);
    toast("⚠️ <b>Pulso de luz ligado.</b> Se você tem epilepsia ou sensibilidade à luz, volte para 0.", "erro");
  }
  if (/^frequencia/.test(cam)) desenharCurva();
  if (cam === "nome") document.title = "HIPNO·LAB — " + S.nome;
  if (/^voz/.test(cam)) desenharVozes();
  rascunho();
}
let rascunhoTimer = null;
function gravarRascunhoAgora() {
  if (rascunhoTimer !== null) clearTimeout(rascunhoTimer);
  rascunhoTimer = null;
  LS.gravar("rascunho", SUJO && S ? { S, ARQ, t: Date.now() } : null);
}
function rascunho() {
  if (rascunhoTimer !== null) clearTimeout(rascunhoTimer);
  const g = sessaoGeracao;
  rascunhoTimer = setTimeout(() => {
    rascunhoTimer = null;
    if (g === sessaoGeracao) gravarRascunhoAgora();
  }, 600);
}

// ------------------------------------------------------------------ duracao
function estimarFala(texto, ppm) {
  const limpo = String(texto).replace(/\[\s*pausa\s+[0-9.,]+\s*s?\s*\]/gi, " ");
  const pal = limpo.split(/\s+/).filter(Boolean).length;
  let p = (String(texto).match(/\.\.\.|…/g) || []).length * 1.2;
  for (const m of String(texto).matchAll(/\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)/gi)) p += parseFloat(m[1].replace(",", "."));
  return pal / Math.max(60, ppm) * 60 + p;
}
function duracao() {
  if (!S) return 0;
  const voz = S.voz || {}, ppm = (voz.velocidade || 110) - 7, extra = voz.ativa ? +voz.pausa_entre_frases || 0 : 0;
  let t = 0;
  for (const f of S.frases || []) {
    const fala = voz.ativa ? estimarFala(f.texto, ppm) + 0.4 : 0;
    t += (Math.max(+f.segundos || 0, fala) + (+f.pausa || 0) + extra) * Math.max(1, +f.repeticoes || 1);
  }
  return Math.max(8, t) + 3;
}
function atualizarChips() {
  if (!S) return;
  $("#chip-dur").textContent = "~" + fmt(duracao());
  $("#chip-frases").textContent = (S.frases || []).length + " frases";
  const fq = S.frequencia || {};
  $("#chip-dose").textContent = fq.tipo === "off" ? "🔇 sem batida" : "💊 " + (fq.dose || (fq.etapas ? "personalizada" : fq.faixa || fq.tipo));
  const c = $("#chip-salvo");
  c.textContent = SUJO ? "● não salvo" : (ARQ ? "✓ salvo" : "nova");
  c.classList.toggle("sujo", SUJO);
}

// ------------------------------------------------------------------ navegacao
let PAGINA = "painel";
const AO_ENTRAR = {};
function ir(pg, silencioso = false) {
  if (!$("#pg-" + pg)) return;
  if (PAGINA === "sensib" && pg !== "sensib") cancelarTeste();
  if (PAGINA === "telas" && pg !== "telas") PREVIA.deactivate();
  PAGINA = pg;
  $$(".pagina").forEach((p) => p.classList.toggle("ativa", p.id === "pg-" + pg));
  $$(".nav").forEach((b) => b.classList.toggle("ativo", b.dataset.ir === pg));
  $("#conteudo").scrollTo({ top: 0, behavior: "instant" });
  if (!silencioso) blip(520 + Math.random() * 200, .05, .025);
  if (AO_ENTRAR[pg]) AO_ENTRAR[pg]();
  LS.gravar("pagina", pg);
  window.HEMTutorial?.onNavigate(pg);
}
document.addEventListener("click", (ev) => {
  const b = ev.target.closest("[data-ir]");
  if (b) { ev.preventDefault(); ir(b.dataset.ir); }
});

function seg(el, valor, aoMudar) {
  for (const b of $$("button", el)) {
    b.classList.toggle("on", b.dataset.v === String(valor));
    b.onclick = () => { $$("button", el).forEach((x) => x.classList.toggle("on", x === b)); blip(700, .04, .02); aoMudar && aoMudar(b.dataset.v); };
  }
}
const ACENTOS = { Hipnotico: "Hipnótico", Hipnotica: "Hipnótica", Succao: "Sucção", Variacao: "Variação", Petalas: "Pétalas",
  Concentricas: "Concêntricas", Cosmico: "Cósmico", Pavao: "Pavão", PAVAO: "PAVÃO", Mistico: "Místico", Mistica: "Mística",
  Explosao: "Explosão", Lotus: "Lótus", Psicodelico: "Psicodélico", Agua: "Água", Classica: "Clássica", Vortice: "Vórtice",
  "Arco-Iris": "Arco-Íris", Fumaca: "Fumaça", Indigo: "Índigo", Eletrico: "Elétrico", Acido: "Ácido", "Por-do-Sol": "Pôr do Sol",
  Aneis: "Anéis", Constelacao: "Constelação", CALEIDOSCOPIO: "CALEIDOSCÓPIO", Coerencia: "Coerência", meditacao: "meditação",
  transformacao: "transformação", afinacao: "afinação", mudanca: "mudança", intuicao: "intuição", conexao: "conexão",
  relacoes: "relações", concentracao: "concentração", Sumidouro: "Sumidouro", isocronico: "isocrônico", off: "desligado" };
function rotulo(t) {
  return String(t).replace(/[A-Za-zÀ-ú-]+/g, (w) => ACENTOS[w] || w);
}
function opcoes(sel, lista, comVazio) {
  const ant = sel.value;   // revisao: nao perder a escolha ao recarregar a lista
  sel.innerHTML = (comVazio ? `<option value="">${esc(comVazio)}</option>` : "") +
    lista.map((o) => typeof o === "string" ? `<option value="${esc(o)}">${esc(rotulo(o))}</option>` : `<option value="${esc(o.v)}">${esc(o.t)}</option>`).join("");
  if (ant && $$("option", sel).some((x) => x.value === ant)) sel.value = ant;
}

// ------------------------------------------------------------------ sessao
function aplicarSessao(nova, arquivo = null, sujo = false) {
  sessaoGeracao++; sessaoRevisao = 0;
  S = nova; ARQ = arquivo; SUJO = sujo;
  S.frequencia = S.frequencia || {}; S.visual = S.visual || {}; S.mandala = S.mandala || {}; S.voz = S.voz || {};
  S.frequencia.paisagem = S.frequencia.paisagem || {};
  S.mixer = Object.assign({}, (CAT && CAT.mixer_padrao) || {}, S.mixer || {});
  document.title = "HIPNO·LAB — " + (S.nome || "");
  lerBinds(); atualizarChips();
  $("#box-mandala").style.display = temMandala() ? "" : "none";
  agendarPrevia();
  if (AO_ENTRAR[PAGINA]) AO_ENTRAR[PAGINA]();
  LS.gravar("arquivo", ARQ);
  gravarRascunhoAgora();
}
async function salvar() {
  if (!S) return false;
  if (salvandoSessao) {
    toast("Já existe um salvamento em andamento. Aguarde a confirmação antes de salvar novamente.");
    return false;
  }
  salvandoSessao = true;
  $("#bt-salvar").disabled = true;
  const geracao = sessaoGeracao, revisao = sessaoRevisao, arquivo = ARQ;
  try {
    const serial = JSON.stringify(S);
    const r = await api("/api/sessao/salvar", { sessao: JSON.parse(serial), arquivo });
    if (!r || typeof r.arquivo !== "string" || !r.arquivo || !r.sessao || typeof r.sessao !== "object" || Array.isArray(r.sessao)) {
      throw Error("Resposta de salvamento inválida");
    }
    if (geracao !== sessaoGeracao) {
      toast("Sessão anterior salva em <b>" + esc(r.arquivo) + "</b>. A sessão atual foi preservada.", "ok");
      return true;
    }
    ARQ = r.arquivo;
    const editada = revisao !== sessaoRevisao || serial !== JSON.stringify(S);
    if (!editada) { S = r.sessao; SUJO = false; lerBinds(); }
    else { SUJO = true; }
    atualizarChips();
    LS.gravar("arquivo", ARQ);
    gravarRascunhoAgora();
    if (editada) toast("Versão anterior salva. As novas alterações continuam no rascunho; salve novamente.");
    else toast("💾 Sessão salva em <b>" + esc(r.arquivo) + "</b>", "ok");
    return true;
  } catch (e) {
    if (geracao === sessaoGeracao && SUJO) gravarRascunhoAgora();
    toast("Não consegui salvar: " + esc(e.message), "erro");
    return false;
  } finally {
    salvandoSessao = false;
    $("#bt-salvar").disabled = false;
  }
}
$("#bt-salvar").onclick = salvar;
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); salvar(); }
  if (e.key === "Escape" && $("#player").classList.contains("on")) sairPlayer();
  if (e.key === " " && $("#player").classList.contains("on")) { e.preventDefault(); pausarPlayer(); }
});
$("#bt-nova").onclick = async () => {
  if (SUJO && !confirm("Descartar as mudanças não salvas?")) return;
  aplicarSessao(await api("/api/sessao/nova?nome=" + encodeURIComponent("Nova Sessão")));
  toast("Sessão em branco criada ✨");
};

// ------------------------------------------------------------------ PAINEL
AO_ENTRAR.painel = async () => {
  const h = new Date().getHours();
  $("#saudacao").innerHTML = (h < 12 ? "Bom dia" : h < 18 ? "Boa tarde" : "Boa noite") + ', pronto para <span class="gr">mergulhar</span>?';
  const fq = S.frequencia || {};
  const vazia = !(S.frases || []).length;
  const cam = CAT.camadas.find((c) => c.id === S.visual.camada);
  $("#resumo-numeros").innerHTML = [
    [vazia ? "—" : fmt(duracao()), vazia ? "sessão sem frases" : "duração estimada"], [(S.frases || []).length, "frases faladas"],
    [cam ? cam.nome.split(" ")[0] : "🌀", cam ? cam.nome.split(" ").slice(1).join(" ") : "tela de transe"],
    [Object.values(fq.paisagem || {}).filter((v) => v > 0).length, "camadas de som"],
  ].map(([n, t]) => `<div class="numero">${esc(n)}<small>${esc(t)}</small></div>`).join("") +
    (vazia ? `<div class="dica" style="grid-column:1/-1">Esta sessão ainda não tem frases. Use ✨ Sessão Mágica ou 📝 Roteiro e Frases.</div>` : "");
  try {
    const sd = await api("/api/saidas");
    const tudo = [...sd.videos.map((v) => ({ ...v, ic: "🎬" })), ...sd.audios.map((v) => ({ ...v, ic: "🎧" }))].sort((a, b) => b.data.localeCompare(a.data)).slice(0, 5);
    $("#painel-saidas").innerHTML = tudo.length ? tudo.map((v) => `<div class="saida"><span>${v.ic}</span><span class="n">${esc(v.nome)}</span><a class="bt mini" href="${v.url}" target="_blank">▶</a></div>`).join("") : "<span>nada ainda — vá em 🎬 Exportar</span>";
    const ap = await api("/api/aprendizado");
    if (ap.aviso) {
      $("#painel-sugestao").textContent = ap.aviso;
    } else if (ap.total > 0) {
      const top = (c) => (ap.por[c] || [])[0];
      $("#painel-sugestao").innerHTML = `Com ${ap.total} avaliações, o que mais funcionou: <br>💊 <b>${esc(top("dose")?.valor)}</b> · <b>${esc(nomeValor("camada", top("camada")?.valor))}</b> · <b>${esc(nomeValor("voz", top("voz")?.valor))}</b>`;
    } else {
      $("#painel-sugestao").textContent = "Ainda não há avaliações para fundamentar uma sugestão.";
    }
  } catch (e) { }
};

// ------------------------------------------------------------------ MAGICA
let MG = { tema: "relaxamento", aprof: "escada", final: "despertar", voz: "xtts_ana" };
AO_ENTRAR.magica = () => {
  $("#mg-temas").innerHTML = CAT.temas.map((t) => `<div class="carta ${t.id === MG.tema ? "on" : ""}" data-t="${t.id}"><span class="em">${t.icone}</span><b>${esc(t.nome)}</b></div>`).join("");
  $$("#mg-temas .carta").forEach((c) => c.onclick = () => { MG.tema = c.dataset.t; $$("#mg-temas .carta").forEach((x) => x.classList.toggle("on", x === c)); blip(760, .05, .03); });
  $("#mg-aprof").innerHTML = CAT.aprofundamentos.map((a) => `<button data-v="${a.id}">${esc(a.nome)}</button>`).join("");
  seg($("#mg-aprof"), MG.aprof, (v) => MG.aprof = v);
  seg($("#mg-final"), MG.final, (v) => MG.final = v);
  if (!CAT.vozes.some((v) => v.id === MG.voz)) MG.voz = "feminina_suave";
  $("#mg-voz").innerHTML = CAT.vozes.map((v) => `<button data-v="${v.id}">${esc(v.nome.split(" - ")[0])}</button>`).join("");
  seg($("#mg-voz"), MG.voz, (v) => MG.voz = v);
};
$("#mg-min").oninput = (e) => $("#mg-min-v").textContent = e.target.value + " min";
$("#mg-criar").onclick = async () => {
  if (SUJO && (S.frases || []).length && !confirm("A sessão atual tem mudanças não salvas. Criar uma nova mesmo assim?")) return;
  const b = $("#mg-criar"); b.disabled = true; b.textContent = "✨ criando…";
  try {
    const r = await api("/api/sessao/magica", { objetivo: $("#mg-objetivo").value, tema: MG.tema, minutos: +$("#mg-min").value,
      aprofundamento: MG.aprof, final: MG.final, voz: MG.voz, usar_aprendizado: $("#mg-aprender").checked, usar_perfil: $("#mg-perfil").checked });
    aplicarSessao(r.sessao, null, true);
    const mot = Object.entries(r.motivo || {}).map(([k, v]) => `${k}: ${v}`).join(" · ");
    $("#mg-resultado").innerHTML = `<div class="painel mt"><b>${esc(r.sessao.nome)}</b><br>${r.sessao.frases.length} frases · ~${fmt(duracao())} · 💊 ${esc(r.sessao.frequencia.dose)} · 🌀 ${esc(r.sessao.visual.camada)}${mot ? "<br>🧠 " + esc(mot) : ""}
      <div class="linha mt"><button class="bt neon" id="mg-ir-transe">▶ Entrar em transe</button><button class="bt" data-ir="frases">📝 ver roteiro</button><button class="bt" data-ir="exportar">🎬 exportar</button></div></div>`;
    $("#mg-ir-transe").onclick = abrirPlayer;
    confete();
  } catch (e) { toast("Falhou: " + esc(e.message), "erro"); }
  b.disabled = false; b.textContent = "✨ Criar minha sessão";
};

// ------------------------------------------------------------------ FRASES
AO_ENTRAR.frases = () => {
  opcoes($("#fr-tema"), CAT.temas.map((t) => ({ v: t.id, t: t.icone + " " + t.nome })));
  $("#fr-tema").value = S.tema || "livre";
  opcoes($("#fr-aprof"), CAT.aprofundamentos.map((a) => ({ v: a.id, t: "aprofundar: " + a.nome })));
  desenharFrases();
};
function desenharFrases() {
  const L = $("#lista-frases"), resp = CAT.respiracoes, chk = CAT.chakras;
  L.innerHTML = (S.frases || []).map((f, i) => `
    <div class="frase" data-i="${i}">
      <div class="num">${i + 1}</div>
      <div>
        <textarea data-c="texto" spellcheck="true">${esc(f.texto)}</textarea>
        <div class="det">
          <label>mín. s <input type="number" data-c="segundos" min="1" max="300" step="0.5" value="${f.segundos}"></label>
          <label>silêncio depois <input type="number" data-c="pausa" min="0" max="120" step="0.5" value="${f.pausa}"></label>
          <label>repetir <input type="number" data-c="repeticoes" min="1" max="20" value="${f.repeticoes}"></label>
          <label>respiração <select data-c="respiracao">${resp.map((r) => `<option ${r === f.respiracao ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>
          <label>mantra <select data-c="mantra"><option value=""></option>${["LAM", "VAM", "RAM", "YAM", "HAM", "OM", "AUM"].map((m) => `<option ${m === f.mantra ? "selected" : ""}>${m}</option>`).join("")}</select></label>
          <label>cantar × <input type="number" data-c="canto" min="0" max="9" value="${f.canto || 0}" style="width:56px"></label>
          <label>chakra <select data-c="chakra"><option value=""></option>${chk.map((r) => `<option ${r === f.chakra ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>
          <span class="dica">≈ ${estimarFala(f.texto, (S.voz.velocidade || 110) - 7).toFixed(1)} s de fala</span>
        </div>
      </div>
      <div class="ops">
        <button class="bt mini" data-a="ouvir" title="ouvir">🔊</button>
        <button class="bt mini" data-a="sobe" title="subir">▲</button>
        <button class="bt mini" data-a="desce" title="descer">▼</button>
        <button class="bt mini perigo" data-a="apaga" title="apagar">✖</button>
      </div>
    </div>`).join("") || `<div class="painel dica">Nenhuma frase ainda. Carregue a indução completa ou crie as suas.</div>`;
  $("#fr-info").textContent = `${(S.frases || []).length}/${CAT.limite_frases} frases · duração estimada ~${fmt(duracao())}`;
}
$("#lista-frases").addEventListener("input", (e) => {
  const box = e.target.closest(".frase"); if (!box) return;
  const f = S.frases[+box.dataset.i], c = e.target.dataset.c; if (!c) return;
  f[c] = e.target.type === "number" ? parseFloat(e.target.value || 0) : e.target.value;
  mudou("frases");
  $("#fr-info").textContent = `${S.frases.length}/${CAT.limite_frases} frases · duração estimada ~${fmt(duracao())}`;
});
$("#lista-frases").addEventListener("change", (e) => {
  const box = e.target.closest(".frase"); if (!box || e.target.tagName !== "SELECT") return;
  S.frases[+box.dataset.i][e.target.dataset.c] = e.target.value; mudou("frases");
});
$("#lista-frases").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-a]"); if (!b) return;
  const i = +b.closest(".frase").dataset.i, F = S.frases;
  if (b.dataset.a === "apaga") F.splice(i, 1);
  if (b.dataset.a === "sobe" && i > 0) [F[i - 1], F[i]] = [F[i], F[i - 1]];
  if (b.dataset.a === "desce" && i < F.length - 1) [F[i + 1], F[i]] = [F[i], F[i + 1]];
  if (b.dataset.a === "ouvir") { ouvirTexto(F[i].texto, b); return; }
  mudou("frases"); desenharFrases();
});
$("#fr-add").onclick = () => {
  if (S.frases.length >= CAT.limite_frases) return toast(`Limite de ${CAT.limite_frases} frases.`, "erro");
  S.frases.push({ texto: "Você se sente cada vez mais calmo...", segundos: 8, pausa: 2, repeticoes: 1, respiracao: "off", chakra: "", cor: "", freq: 0, mantra: "" });
  mudou("frases"); desenharFrases();
  setTimeout(() => { const t = $$("#lista-frases textarea").pop(); t && (t.focus(), t.select()); }, 30);
};
$("#fr-inducao").onclick = async () => {
  if (S.frases.length && !confirm("Substituir as frases atuais pela indução completa?")) return;
  S.tema = $("#fr-tema").value;
  S.frases = await api("/api/roteiro", { tema: S.tema, aprofundamento: $("#fr-aprof").value, final: $("#fr-final").value, objetivo: S.objetivo || "" });
  mudou("frases"); desenharFrases(); toast("🌀 Indução carregada: " + S.frases.length + " frases", "ok");
};
$("#fr-chakras").onclick = async () => {
  const novas = await api("/api/roteiro/chakras");
  if (S.frases.length + novas.length > CAT.limite_frases) return toast("Passaria do limite de frases.", "erro");
  S.frases.push(...novas); S.modo = "guiado"; mudou("frases"); desenharFrases(); toast("🕉 7 chakras adicionados");
};
$("#fr-chakras-canto").onclick = async () => {
  if (S.frases.length && !confirm("Substituir as frases pela meditação dos chakras com mantras cantados e tigelas?")) return;
  const r = await api("/api/roteiro/chakras/cantado?rep=3");
  S.frases = r.frases; S.modo = "guiado";
  for (const [sec, vals] of Object.entries(r.config)) Object.assign(S[sec] = S[sec] || {}, vals);
  delete S.frequencia.etapas;
  lerBinds(); mudou("frases"); desenharFrases();
  toast("🔔 Meditação dos chakras: voz calma + mantra cantado 3× em cada chakra, com tigelas tibetanas e drone", "ok");
};
$("#fr-limpar").onclick = () => { if (confirm("Apagar todas as frases?")) { S.frases = []; mudou("frases"); desenharFrases(); } };

// ------------------------------------------------------------------ VOZ (laboratório de voz, revisão 15/11)
const AMOSTRAS = ["Deixe os seus olhos se fecharem... devagar.", "Dez... [pausa 1.5] nove... [pausa 1.5] oito... mais fundo.",
  "Você está seguro... calmo... e em paz.", "E enquanto respira... você pode {soltar o corpo agora}.", "Cinco... abra os olhos... totalmente desperto."];
const VZ = { ultimo: null, ab: {}, dic: [], analiseT: 0 };
AO_ENTRAR.voz = () => {
  desenharVozes();
  $("#voz-amostras").innerHTML = AMOSTRAS.map((a, i) => `<button class="bt mini" data-am="${i}">${esc(a.slice(0, 24))}…</button>`).join("");
  $$("#voz-amostras [data-am]").forEach((b) => b.onclick = () => { $("#voz-texto").value = AMOSTRAS[+b.dataset.am]; analisarFala(); });
  opcoes($("#vz-a"), CAT.vozes.map((v) => ({ v: v.id, t: v.nome })));
  opcoes($("#vz-b"), CAT.vozes.map((v) => ({ v: v.id, t: v.nome })));
  $("#vz-a").value = S.voz.modelo;
  $("#vz-b").value = (CAT.vozes.find((v) => v.id !== S.voz.modelo && /xtts|masculina_hipnose/.test(v.id)) || CAT.vozes[0]).id;
  analisarFala(); desenharCurvaVoz(); carregarDicionario(); atualizarBanco(); carregarMinhaVoz();
  if (VZ.ultimo) desenharOndaVoz(VZ.ultimo.medida);
};
function desenharVozes() {
  const ic = { masculina_hipnose: "🧔", feminina: "👩", feminina_suave: "🌙", neural_faber: "🧪", neural_edresson: "🧪", xtts_ana: "🌸", xtts_tammy: "💫", xtts_damien: "🎙", xtts_craig: "🧠", xtts_sofia: "🌸", xtts_viktor: "🍃", xtts_nova: "⭐", xtts_zofija: "🌟", xtts_henriette: "🌙", xtts_asya: "🍃", xtts_aaron: "⭐", xtts_baldur: "🎙", xtts_luis: "🍃" };
  const de = { masculina_hipnose: "Voz do Windows: grave, lenta, firme.", feminina: "Voz do Windows: calma e clara.", feminina_suave: "Voz do Windows: mais lenta e baixa, quase um sussurro.",
    neural_faber: "Piper experimental: natural, mas troca palavras (21 de 29 na auditoria).", neural_edresson: "Piper experimental: troca palavras (25 de 29 na auditoria).",
    xtts_ana: "XTTS neural: feminina suave, a melhor pronúncia. Pesada: espera a trava de GPU.", xtts_tammy: "XTTS neural: feminina jovem e leve.",
    xtts_damien: "XTTS neural: masculina grave (85 Hz), a mais grave; 0 erros na audição.", xtts_craig: "XTTS neural: masculina firme.",
    xtts_sofia: "XTTS neural: feminina suave e quente; 0 palavras trocadas na audição de 14 vozes.", xtts_viktor: "XTTS neural: masculina SUAVE, tom médio (126 Hz); 0 erros na audição.",
    xtts_zofija: "Aprovada por você na rodada 3 e a melhor do beta tester Ti nas três versões.", xtts_nova: "A mais aprovada por você nos 100 áudios (média 0,93). Voz suave e natural.", xtts_henriette: "Serena; média 0,88 nas suas notas.", xtts_asya: "Calma; média 0,85 nas suas notas.", xtts_aaron: "A masculina mais aprovada por você na rodada 2 (1,0).", xtts_baldur: "Masculina; 0,95 nas suas notas da rodada 2.", xtts_luis: "Masculina; 0,85 nas suas notas da rodada 2.", xtts_damien: "Masculina grave; 0,30 nas suas notas da rodada 2.", xtts_craig: "Masculina firme; 0,00 nas suas notas da rodada 2 (reprovada)." };
  $("#voz-modelos").innerHTML = CAT.vozes.map((v) => `<div class="carta ${S.voz.modelo === v.id ? "on" : ""}" data-v="${v.id}"><span class="em">${ic[v.id] || "🗣"}</span><b>${esc(v.nome)}</b><small>${de[v.id] || ""}</small></div>`).join("");
  $$("#voz-modelos .carta").forEach((c) => c.onclick = () => { S.voz.modelo = c.dataset.v; mudou("voz.modelo"); atualizarBanco(); });
  if ($("#pg-voz").classList.contains("ativa")) { desenharCurvaVoz(); analisarFalaDepois(); }
}
$("#voz-suave").onclick = () => {
  const neural = ["xtts_zofija", "xtts_nova", "xtts_ana"].find((id) => CAT.vozes.some((v) => v.id === id)) || "";   // 07/12: Zofija, a aprovada nas rodadas
  Object.assign(S.voz, { modelo: neural || "feminina_suave", velocidade: 100, eco: 0.22, ativa: true });
  Object.assign(S.mixer, { ducking: 0.6, voz_dupla: 0.15, voz_graves: 2.5, voz_agudos: -3, voz: 1.0 });
  S.frequencia.vol = Math.min(S.frequencia.vol ?? 0.35, 0.28);
  lerBinds(); desenharVozes(); mudou("voz.modelo");
  toast(neural ? "🎙 Voz suave: " + ({ xtts_zofija: "Zofija (aprovada por você e pelo beta tester)", xtts_nova: "Nova" }[neural] || "Ana") + ", quente, em camadas e acima do fundo" : "🎙 Voz suave aplicada (a voz neural não está instalada)", "ok");
};

// --- ferramentas de texto
function inserirNoTexto(ins, envolver) {
  const t = $("#voz-texto"), a = t.selectionStart, b = t.selectionEnd, v = t.value;
  if (envolver) {
    const sel = v.slice(a, b).trim();
    if (!sel) return toast("Selecione as palavras do comando (ex.: <b>relaxe agora</b>) e clique de novo.", "erro");
    t.value = v.slice(0, a) + "{" + sel + "}" + v.slice(b);
  } else t.value = v.slice(0, a) + ins + v.slice(b);
  t.focus(); analisarFala();
}
$$(".vz-ferr [data-ins]").forEach((b) => b.onclick = () => inserirNoTexto(b.dataset.ins.replace("&#10;", "\n")));
$("#vz-cmd").onclick = () => inserirNoTexto("", true);
$("#voz-texto").addEventListener("input", () => analisarFalaDepois());
function analisarFalaDepois() { clearTimeout(VZ.analiseT); VZ.analiseT = setTimeout(analisarFala, 350); }
async function analisarFala() {
  let a;
  try { a = await api("/api/voz/analisar", { texto: $("#voz-texto").value, ppm: S.voz.velocidade }); } catch (e) { return; }
  // linha do tempo da frase: fala, pausa, comando
  const cv = $("#vz-linha"), x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 800, h = cv.height = 70;
  x.clearRect(0, 0, w, h);
  const tot = a.blocos.reduce((s, b) => s + b.s, 0) || 1; let px = 0;
  for (const b of a.blocos) {
    const bw = Math.max(2, b.s / tot * w);
    if (b.tipo === "pausa") { x.fillStyle = "rgba(167,163,214,.10)"; x.fillRect(px, 30, bw - 2, 14); x.fillStyle = "#6d69a0"; x.font = "18px Bahnschrift"; if (bw > 50) x.fillText(b.s.toFixed(1) + " s", px + 4, 24); }
    else {
      const g = x.createLinearGradient(px, 0, px + bw, 0);
      if (b.tipo === "comando") { g.addColorStop(0, "#ff3ec9"); g.addColorStop(1, "#8b5cf6"); } else { g.addColorStop(0, "#2ef2ff"); g.addColorStop(1, "#8b5cf6"); }
      x.fillStyle = g; x.fillRect(px, 18, bw - 2, 38);
      x.fillStyle = "#05040d"; x.font = "bold 18px Bahnschrift";
      const t = b.texto || ""; if (bw > 60) x.fillText(t.length * 9 > bw - 10 ? t.slice(0, Math.max(3, Math.floor((bw - 10) / 9))) + "…" : t, px + 6, 43);
    }
    px += bw;
  }
  const pedacos = [`<b>${a.palavras}</b> palavras`, `fala <b>${a.fala_s} s</b>`, `pausas <b>${a.pausas_s} s</b>`, `total <b>${a.total_s} s</b> a ${Math.round(a.ppm)} ppm`];
  if (a.comandos.length) pedacos.push(`🎯 ${a.comandos.length} comando${a.comandos.length > 1 ? "s" : ""} embutido${a.comandos.length > 1 ? "s" : ""}`);
  let html = `<div class="linha">${pedacos.map((p) => `<span class="chip">${p}</span>`).join("")}</div>`;
  if (a.trocas.length) html += `<div class="dica">📝 Dicionário: ${a.trocas.map((t) => `<b>${esc(t.escrito)}</b> → “${esc(t.falado)}”`).join(" · ")}</div>`;
  if (a.avisos.length) html += a.avisos.map((v) => `<div class="vz-aviso">⚠ <b>${esc(v.palavra)}</b>${v.vezes > 1 ? " (" + v.vezes + "×)" : ""}: ${esc(v.por_que)}</div>`).join("");
  if (a.ajudam.length) html += `<div class="dica">✨ Linguagem que ajuda o transe: ${a.ajudam.map(esc).join(", ")}</div>`;
  $("#vz-analise").innerHTML = html;
}


// --- ensinar a minha voz (16/11): microfone -> dados/minha_voz -> grafo
const MV = { rec: null, partes: [], n: -1 };
async function carregarMinhaVoz() {
  try {
    const l = await api("/api/minha_voz");
    $("#mv-info").textContent = `${l.filter((f) => f.gravacoes).length} de ${l.length} frases gravadas · ${l.reduce((a, f) => a + f.gravacoes, 0)} gravações`;
    $("#mv-lista").innerHTML = l.map((f) => `<div class="mv-f" data-n="${f.n}"><span class="mv-n">${f.n + 1}</span><span class="mv-t">${esc(f.texto)}</span>
      <button class="bt mini mv-g">● gravar</button>${f.ultima ? `<button class="bt mini mv-o" data-u="${f.ultima}">🔊</button>` : ""}<small>${f.gravacoes ? f.gravacoes + "×" : ""}</small></div>`).join("");
    $$("#mv-lista .mv-g").forEach((b) => b.onclick = () => gravarFrase(+b.closest(".mv-f").dataset.n, b));
    $$("#mv-lista .mv-o").forEach((b) => b.onclick = () => { const a = $("#voz-audio"); a.src = b.dataset.u; a.play().catch(() => { }); });
  } catch (e) { }
}
async function gravarFrase(n, bt) {
  if (MV.rec) { MV.rec.stop(); return; }
  let st;
  try { st = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }); }
  catch (e) { return toast("Não consegui abrir o microfone: " + esc(e.message), "erro"); }
  MV.partes = []; MV.n = n;
  MV.rec = new MediaRecorder(st);
  MV.rec.ondataavailable = (e) => { if (e.data.size) MV.partes.push(e.data); };
  MV.rec.onstop = async () => {
    st.getTracks().forEach((t) => t.stop());
    const blob = new Blob(MV.partes, { type: "audio/webm" }); MV.rec = null;
    bt.textContent = "enviando…";
    try {
      const r = await fetch("/api/minha_voz/enviar?n=" + n, { method: "POST", body: blob }).then((x) => x.json());
      if (r.erro) throw new Error(r.erro);
      toast(`🎤 Frase ${n + 1} gravada (${r.dur} s) e enviada ao grafo`, "ok");
      if (r.ouvido) {
        const o = $("#mv-ouvido"); o.hidden = false;
        o.innerHTML = `<b>O grafo ouviu a frase ${n + 1} (pelo som, sem texto)</b><div class="mv-fon">/${esc(r.ouvido.fonemas || "…")}/</div>` +
          (r.ouvido.entonacao || []).map((e) => `<div>🎵 entonação ${e.padrao}: ${esc(e.descricao)}</div>`).join("");
      }
    } catch (e) { toast("Gravação falhou: " + esc(e.message), "erro"); }
    carregarMinhaVoz();
  };
  MV.rec.start(); bt.textContent = "■ parar"; bt.classList.add("neon");
}

// --- ouvir, medir e conferir
async function ouvirTexto(texto, botao) {
  const ant = botao ? botao.innerHTML : "";
  if (botao) { botao.disabled = true; botao.textContent = "…"; }
  try {
    const r = await api("/api/voz/teste", { texto, voz: S.voz, mixer: { ...S.mixer, voz_8d: 0, voz_pan: 0 } });
    VZ.ultimo = { ...r, texto };
    if (r.medida) desenharOndaVoz(r.medida);
    $("#vz-conferencia").innerHTML = ""; $("#vz-conf-msg").textContent = "";
    const a = $("#voz-audio"); a.src = r.url;
    try { await a.play(); } catch (e) { /* tocar sem clique pode ser bloqueado; o player fica pronto */ }
  } catch (e) { toast("Voz falhou: " + esc(e.message), "erro"); }
  if (botao) { botao.disabled = false; botao.innerHTML = ant; }
}
function desenharOndaVoz(m) {
  const cv = $("#vz-onda"); if (!cv || !m) return;
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 800, h = cv.height = 110;
  x.clearRect(0, 0, w, h);
  for (const p of m.pausas || []) { x.fillStyle = "rgba(255,209,102,.12)"; x.fillRect(p.ini / m.dur * w, 0, Math.max(2, p.s / m.dur * w), h); }
  const env = m.envelope || [], g = x.createLinearGradient(0, 0, w, 0);
  g.addColorStop(0, "#2ef2ff"); g.addColorStop(.55, "#8b5cf6"); g.addColorStop(1, "#ff3ec9");
  x.fillStyle = g;
  env.forEach((v, i) => { const bx = i / env.length * w, bh = Math.max(1, v * (h - 16)); x.fillRect(bx, (h - bh) / 2, Math.max(1, w / env.length - 1), bh); });
  const alvo = S.voz.velocidade, med = m.ppm_medido, dif = med ? Math.round((med - alvo) / alvo * 100) : 0;
  const np = (m.pausas || []).length, vir = (v) => String(v).replace(".", ",");
  $("#vz-medida").innerHTML = `Medido na gravação: <b>${vir(m.dur)} s</b> no total · <b>${vir(m.voz_s)} s</b> de voz · <b>${np}</b> ${np === 1 ? "pausa real" : "pausas reais"}` +
    (med ? ` · ritmo <b>${vir(med)} ppm</b> (alvo ${alvo}${Math.abs(dif) > 8 ? `, <span style="color:var(--ouro)">${dif > 0 ? "mais rápido" : "mais lento"} ${Math.abs(dif)}%</span>` : ", no alvo"})` : "") +
    ` · pico ${vir(m.pico_db)} dB`;
}
$("#voz-testar").onclick = () => ouvirTexto($("#voz-texto").value, $("#voz-testar"));
$("#vz-conferir").onclick = async () => {
  const texto = $("#voz-texto").value;
  if (!VZ.ultimo || VZ.ultimo.texto !== texto) { await ouvirTexto(texto, $("#voz-testar")); if (!VZ.ultimo) return; }
  const bt = $("#vz-conferir"); bt.disabled = true;
  try {
    const id = (await api("/api/voz/conferir", { cru: VZ.ultimo.cru, texto, voz: S.voz.modelo })).job;
    const r = await esperarJob(id, (j) => { $("#vz-conf-msg").textContent = j.msg || "escutando…"; });
    $("#vz-conf-msg").textContent = r.erros.length ? `${r.erros.length} palavra(s) não reconhecida(s)` : "Pronúncia conferida: todas as palavras reconhecidas ✓";
    const fo = r.fonemas;
    $("#vz-conferencia").innerHTML = `<div class="vz-palavras">${r.palavras.map((p) => `<span class="${p.ok ? "ok" : "erro"}" title="${p.fonemas_esperados ? esc("esperado /" + p.fonemas_esperados + "/  ouvido /" + p.fonemas_ouvidos + "/") : ""}">${esc(p.palavra)}</span>`).join(" ")}</div>
      <div class="dica">O Whisper entendeu: “${esc(r.ouvido)}”</div>` +
      (fo ? `<div class="dica">Ouvido de fonemas: erro de ${Math.round(fo.per_total * 100)}% dos sons` +
        (fo.insercoes.length ? ` · sobras: ${fo.insercoes.map((x) => `/${esc(x.fonemas)}/ depois de “${esc(x.depois_de)}”${x.parece_ponto ? " (parece “ponto”)" : ""}`).join(", ")}` : " · sem sobras") +
        ` <span class="dica">(passe o mouse numa palavra para ver os fonemas)</span></div>` : "") +
      (r.erros.length ? `<div class="dica">Dica: ouça de novo (a voz neural varia a cada gravação) ou ensine a pronúncia no 📝 dicionário ao lado.
        <button class="bt mini" id="vz-erro-dic">+ pôr “${esc(r.erros[0])}” no dicionário</button></div>` : "");
    const bd = $("#vz-erro-dic"); if (bd) bd.onclick = () => { VZ.dic.push({ escrito: r.erros[0], falado: r.erros[0], nota: "corrigir" }); desenharDicionario(); toast("Escreva como a voz deve falar e salve o dicionário.", "ok"); };
  } catch (e) { $("#vz-conf-msg").textContent = ""; toast("Conferência falhou: " + esc(e.message), "erro"); }
  bt.disabled = false;
};

// --- curva de ritmo
function paramsFrase(k, n) {
  const c = S.voz.curva || {}, vel = +S.voz.velocidade || 110;
  if (!c.ativa || n <= 1) return [vel, 0];
  let f = k / (n - 1);
  if ((c.forma || "suave") === "suave") f = 0.5 - 0.5 * Math.cos(Math.PI * f); else if (c.forma === "vale") f = Math.sin(Math.PI * f);
  return [Math.round(((+c.vel_ini) + ((+c.vel_fim) - (+c.vel_ini)) * f) / 5) * 5, Math.round((+c.tom_fim || 0) * f)];
}
function desenharCurvaVoz() {
  const cv = $("#vz-curva"); if (!cv) return;
  S.voz.curva = Object.assign({ ativa: false, vel_ini: 115, vel_fim: 95, tom_fim: -6, vol_fim: 0.85, forma: "suave" }, S.voz.curva || {});
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 600, h = cv.height = (cv.clientHeight || 110) * 2;
  x.clearRect(0, 0, w, h);
  const n = Math.max(2, (S.frases || []).length), ps = [...Array(n)].map((_, k) => paramsFrase(k, n));
  const Y = (v) => (h - 22) - (v - 70) / 90 * (h - 44);
  x.strokeStyle = "rgba(167,163,214,.18)"; x.lineWidth = 1;
  for (const v of [80, 100, 120, 140]) { x.beginPath(); x.moveTo(0, Y(v)); x.lineTo(w, Y(v)); x.stroke(); x.fillStyle = "#6d69a0"; x.font = "20px Bahnschrift"; x.fillText(v + " ppm", 6, Y(v) - 5); }
  x.strokeStyle = "#2ef2ff"; x.lineWidth = 4; x.shadowBlur = 10; x.shadowColor = "#2ef2ff"; x.beginPath();
  ps.forEach(([v], k) => { const px = 90 + k / (n - 1) * (w - 110); k ? x.lineTo(px, Y(v)) : x.moveTo(px, Y(v)); }); x.stroke();
  x.strokeStyle = "#ff3ec9"; x.shadowColor = "#ff3ec9"; x.lineWidth = 3; x.setLineDash([8, 6]); x.beginPath();
  ps.forEach(([, t], k) => { const px = 90 + k / (n - 1) * (w - 110), py = 22 + (-t) / 20 * (h - 44); k ? x.lineTo(px, py) : x.moveTo(px, py); }); x.stroke();
  x.setLineDash([]); x.shadowBlur = 0;
  ps.forEach(([v], k) => { x.fillStyle = "#fff"; x.beginPath(); x.arc(90 + k / (n - 1) * (w - 110), Y(v), 4, 0, 7); x.fill(); });
  const c = S.voz.curva;
  $("#vz-curva-info").innerHTML = c.ativa ? `<span style="color:#2ef2ff">━ ritmo</span> de ${c.vel_ini} a ${c.vel_fim} ppm nas ${(S.frases || []).length} frases · <span style="color:#ff3ec9">┅ tom</span> até ${c.tom_fim}% · volume até ${c.vol_fim}. Frases com o mesmo ritmo são gravadas juntas.`
    : `Desligada: todas as frases a ${S.voz.velocidade} ppm. Ligada, a voz acompanha o aprofundamento (técnica clássica de indução).`;
}
document.addEventListener("input", (ev) => { if (ev.target.dataset && /^voz\./.test(ev.target.dataset.bind || "")) { desenharCurvaVoz(); if (ev.target.dataset.bind === "voz.velocidade") analisarFalaDepois(); } });

// --- comparar A/B
$("#vz-ab-gravar").onclick = async () => {
  const bt = $("#vz-ab-gravar"), texto = $("#voz-texto").value; bt.disabled = true;
  $("#vz-ab-info").textContent = "Gravando A e B (voz neural pode levar alguns segundos)…";
  try {
    for (const lado of ["a", "b"]) {
      const r = await api("/api/voz/teste", { texto, voz: { ...S.voz, modelo: $("#vz-" + lado).value }, mixer: { ...S.mixer, voz_8d: 0, voz_pan: 0 } });
      VZ.ab[lado] = r; $("#vz-ab-" + lado).disabled = false; $("#vz-ab-usar-" + lado).disabled = false;
    }
    const m = (r) => r.medida ? `${r.dur} s, ${r.medida.ppm_medido} ppm` : `${r.dur} s`;
    $("#vz-ab-info").innerHTML = `A: ${m(VZ.ab.a)} · B: ${m(VZ.ab.b)}. Ouça uma depois da outra e escolha.`;
  } catch (e) { toast("Comparação falhou: " + esc(e.message), "erro"); $("#vz-ab-info").textContent = ""; }
  bt.disabled = false;
};
for (const lado of ["a", "b"]) {
  $("#vz-ab-" + lado).onclick = () => { const r = VZ.ab[lado]; if (!r) return; const a = $("#voz-audio"); a.src = r.url; a.play(); if (r.medida) desenharOndaVoz(r.medida); };
  $("#vz-ab-usar-" + lado).onclick = () => { S.voz.modelo = $("#vz-" + lado).value; mudou("voz.modelo"); atualizarBanco();
    api("/api/grafo/preferencia", { fator: "voz", valor: S.voz.modelo, acao: "escolheu_no_ab" }).catch(() => { }); toast("Voz da sessão: <b>" + esc(($("#vz-" + lado).selectedOptions[0] || {}).textContent || "") + "</b>", "ok"); };
}

// --- dicionário de pronúncia
async function carregarDicionario() {
  try { const r = await api("/api/voz/dicionario"); VZ.dic = r.lista; VZ.temWhisper = r.tem_whisper; } catch (e) { VZ.dic = VZ.dic || []; }
  $("#vz-conferir").disabled = VZ.temWhisper === false;
  if (VZ.temWhisper === false) $("#vz-conf-msg").textContent = "conferidor (Whisper) não instalado neste computador";
  desenharDicionario();
}
function desenharDicionario() {
  $("#vz-dic").innerHTML = VZ.dic.map((d, i) => `<div class="vz-dic-l"><input type="text" value="${esc(d.escrito)}" data-i="${i}" data-c="escrito" placeholder="escrito"><span>→</span>
    <input type="text" value="${esc(d.falado)}" data-i="${i}" data-c="falado" placeholder="como falar"><button class="bt mini" data-ouvir="${i}" title="ouvir como fica">🔊</button><button class="bt mini perigo" data-tira="${i}">✖</button></div>`).join("")
    || `<span class="dica">Nenhuma palavra ainda.</span>`;
  $$("#vz-dic input").forEach((el) => el.oninput = () => { VZ.dic[+el.dataset.i][el.dataset.c] = el.value; });
  $$("#vz-dic [data-tira]").forEach((b) => b.onclick = () => { VZ.dic.splice(+b.dataset.tira, 1); desenharDicionario(); });
  $$("#vz-dic [data-ouvir]").forEach((b) => b.onclick = () => ouvirTexto(VZ.dic[+b.dataset.ouvir].falado, b));
}
$("#vz-dic-mais").onclick = () => { VZ.dic.push({ escrito: "", falado: "", nota: "" }); desenharDicionario(); const ins = $$("#vz-dic input"); ins[ins.length - 2] && ins[ins.length - 2].focus(); };
$("#vz-dic-salvar").onclick = async () => {
  try { const r = await api("/api/voz/dicionario", { lista: VZ.dic }); VZ.dic = r.lista; desenharDicionario(); $("#vz-dic-msg").textContent = `${r.lista.length} palavras salvas ✓`; analisarFala(); }
  catch (e) { toast("Não salvou: " + esc(e.message), "erro"); }
};

// --- banco de falas verificadas
async function atualizarBanco() {
  if (!$("#vz-banco-lista")) return;
  try {
    const b = await api("/api/voz/banco", { sessao: S });
    const pc = b.total ? Math.round(b.verificadas / b.total * 100) : 0;
    $("#vz-banco-resumo").innerHTML = b.total ? `<b>${b.verificadas}</b> de <b>${b.total}</b> frases verificadas com esta voz${b.com_erro ? ` · <span style="color:var(--ouro)">${b.com_erro} com palavra trocada</span>` : ""}` : "sessão sem frases";
    $("#vz-banco-barra").style.width = pc + "%";
    $("#vz-banco-lista").innerHTML = b.frases.map((f) => `<div class="vz-banco-l ${f.estado === "verificada" ? "ok" : f.estado.startsWith("errou") ? "erro" : ""}"><span class="n">${f.n}</span><span class="t">${esc(f.texto)}</span><span class="e">${f.estado === "verificada" ? "✓ verificada" : esc(f.estado)}</span></div>`).join("");
    $("#vz-banco-verificar").disabled = !b.tem_whisper || !b.total || b.verificadas === b.total;
  } catch (e) { $("#vz-banco-resumo").textContent = ""; }
}
$("#vz-banco-atualizar").onclick = atualizarBanco;
$("#vz-banco-verificar").onclick = async () => {
  const bt = $("#vz-banco-verificar"); bt.disabled = true;
  try {
    const id = (await api("/api/voz/verificar", { sessao: S, rodadas: 3 })).job;
    const r = await esperarJob(id, (j) => { $("#vz-banco-msg").textContent = j.msg || "verificando…"; });
    $("#vz-banco-msg").textContent = `${r.verificadas} de ${r.total} verificadas` + (r.com_erro ? ` · ${r.com_erro} ainda com erro depois de ${r.rodadas} rodadas` : " ✓");
    toast(`✅ Banco de falas: ${r.verificadas} de ${r.total} frases verificadas`, "ok");
  } catch (e) { $("#vz-banco-msg").textContent = ""; toast("Verificação falhou: " + esc(e.message), "erro"); }
  atualizarBanco();
};

// ------------------------------------------------------------------ DOSES
const FAIXAS_COR = [[0, 4, "#6366f1"], [4, 8, "#a78bfa"], [8, 13, "#22d3ee"], [13, 30, "#facc15"], [30, 45, "#34d399"]];
function curvaLocal(etapas, dur, n = 160) {
  const tot = etapas.reduce((a, e) => a + Math.max(0, +e[0]), 0) || 1;
  const T = [0], V = [+etapas[0][1]]; let t = 0;
  for (const [fr, a, b] of etapas) { const d = Math.max(0, +fr) / tot * dur; if (d <= 0) continue; if (Math.abs(V[V.length - 1] - a) > 1e-9) { T.push(t + 1e-3); V.push(+a); } t += d; T.push(t); V.push(+b); }
  const xs = [], ys = [];
  for (let i = 0; i < n; i++) { const x = dur * i / (n - 1); let k = 1; while (k < T.length - 1 && T[k] < x) k++; const f = T[k] === T[k - 1] ? 1 : (x - T[k - 1]) / (T[k] - T[k - 1]); xs.push(x); ys.push(V[k - 1] + (V[k] - V[k - 1]) * Math.min(1, Math.max(0, f))); }
  return [xs, ys];
}
function etapasAtuais() {
  const fq = S.frequencia;
  if (fq.etapas && fq.etapas.length) return fq.etapas;
  const d = CAT.doses.find((x) => x.nome === fq.dose);
  if (d) return d.etapas;
  const b = parseFloat(String(fq.faixa || "6").match(/[\d.]+/)) || 6;
  return [[1, b, b]];
}
function spark(cv, etapas, cor) {
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 300, h = cv.height = 76;
  const [, ys] = curvaLocal(etapas, 100, 80);
  const lo = Math.min(...ys), hi = Math.max(...ys), faixa = Math.max(1, hi - lo);
  x.strokeStyle = cor; x.lineWidth = 4; x.shadowBlur = 10; x.shadowColor = cor; x.beginPath();
  ys.forEach((y, i) => { const px = i / (ys.length - 1) * w, py = h - 8 - ((y - lo) / faixa) * (h - 36); i ? x.lineTo(px, py) : x.moveTo(px, py); });
  x.stroke(); x.shadowBlur = 0;
  x.fillStyle = "#cfcaff"; x.font = "20px Bahnschrift";
  x.fillText(`${ys[0].toFixed(1)} → ${ys[ys.length - 1].toFixed(1)} Hz`, 4, 20);
}
AO_ENTRAR.doses = () => {
  const fq = S.frequencia;
  $("#lista-doses").innerHTML = CAT.doses.map((d) => `<div class="carta ${fq.dose === d.nome && !(fq.etapas && fq.etapas.length) ? "on" : ""}" data-d="${esc(d.nome)}" style="--c:${d.cor}">
      <span class="em">${d.icone}</span><b>${esc(d.nome)}</b><small>${esc(d.descricao)}<br><span style="color:${d.cor}">${rotulo(d.tipo)} · portadora ${d.portadora} Hz</span></small><canvas class="spark"></canvas></div>`).join("");
  $$("#lista-doses .carta").forEach((c) => {
    const d = CAT.doses.find((x) => x.nome === c.dataset.d);
    spark($("canvas", c), d.etapas, d.cor);
    c.onclick = () => {
      fq.dose = d.nome; delete fq.etapas; fq.tipo = d.tipo; fq.portadora = d.portadora;
      $$("#lista-doses .carta").forEach((x) => x.classList.toggle("on", x === c)); lerBinds(); seg($("#dose-tipo"), fq.tipo, mudarTipo);
      mudou("frequencia.dose"); toast(d.icone + " Dose <b>" + esc(d.nome) + "</b> escolhida");
    };
  });
  $("#dose-tipo").innerHTML = ["binaural", "isocronico", "monaural", "tom", "off"].map((t) => `<button data-v="${t}">${{ binaural: "🎧 binaural", isocronico: "🔊 isocrônico", monaural: "〰 monaural", tom: "🎵 tom puro", off: "🔇 sem batida" }[t]}</button>`).join("");
  seg($("#dose-tipo"), fq.tipo || "binaural", mudarTipo);
  desenharEtapas(); desenharCurva(); desenharExtras();
};
function desenharExtras() {
  const L = S.frequencia.camadas_extras = S.frequencia.camadas_extras || [];
  const tipos = { binaural: "🎧 binaural", isocronico: "🔊 isocrônico", monaural: "〰 monaural" };
  $("#camadas-extras").innerHTML = L.map((c, i) => `<div class="extra" data-i="${i}">
      <select data-k="tipo">${Object.entries(tipos).map(([k, v]) => `<option value="${k}" ${c.tipo === k ? "selected" : ""}>${v}</option>`).join("")}</select>
      <label class="dica">portadora Hz <input type="number" data-k="portadora" min="40" max="1200" value="${c.portadora ?? 300}"></label>
      <select data-k="modo"><option value="segue" ${c.modo !== "fixa" ? "selected" : ""}>segue a dose ×</option><option value="fixa" ${c.modo === "fixa" ? "selected" : ""}>batida fixa Hz</option></select>
      <input type="number" data-k="${c.modo === "fixa" ? "batida" : "multiplica"}" step="0.1" min="0.1" max="45" value="${c.modo === "fixa" ? (c.batida ?? 10) : (c.multiplica ?? 2)}">
      <label class="dica">vol <input type="range" data-k="vol" min="0" max="0.6" step="0.01" value="${c.vol ?? 0.2}"></label>
      <button class="bt mini perigo" data-del="${i}">✖</button></div>`).join("") || `<div class="dica">Nenhuma camada extra.</div>`;
}
$("#camadas-extras").addEventListener("input", (e) => {
  const l = e.target.closest("[data-i]"); if (!l) return; const c = S.frequencia.camadas_extras[+l.dataset.i], k = e.target.dataset.k;
  c[k] = e.target.tagName === "SELECT" ? e.target.value : parseFloat(e.target.value);
  if (k === "modo") desenharExtras();
  mudou("frequencia.camadas_extras");
});
$("#camadas-extras").addEventListener("change", (e) => { if (e.target.tagName === "SELECT") { const l = e.target.closest("[data-i]"); S.frequencia.camadas_extras[+l.dataset.i][e.target.dataset.k] = e.target.value; desenharExtras(); mudou("frequencia.camadas_extras"); } });
$("#camadas-extras").addEventListener("click", (e) => { if (e.target.dataset.del !== undefined) { S.frequencia.camadas_extras.splice(+e.target.dataset.del, 1); desenharExtras(); mudou("frequencia.camadas_extras"); } });
$("#cx-add").onclick = () => {
  const L = S.frequencia.camadas_extras = S.frequencia.camadas_extras || [];
  if (L.length >= 4) return toast("Máximo de 4 camadas extras.", "erro");
  L.push({ tipo: "binaural", portadora: [300, 400, 150, 500][L.length], modo: "segue", multiplica: [2, 0.5, 1.5, 3][L.length], vol: 0.15 });
  desenharExtras(); mudou("frequencia.camadas_extras");
};
$("#cx-ouvir").onclick = async () => {
  const b = $("#cx-ouvir"); b.disabled = true;
  try { const r = await api("/api/audio/previa", { frequencia: { ...S.frequencia, paisagem: {} }, segundos: 15 }); const a = $("#dose-audio"); a.src = r.url; await a.play(); }
  catch (e) { toast(esc(e.message), "erro"); }
  b.disabled = false;
};
function mudarTipo(v) { S.frequencia.tipo = v; mudou("frequencia.tipo"); controlesDoTipo(); }
function controlesDoTipo() {
  const t = S.frequencia.tipo || "binaural";
  const liga = (sel, on) => { const el = $(sel); if (!el) return; const box = el.closest("label") || el; box.style.opacity = on ? 1 : 0.35; el.disabled = !on; };
  liga('[data-bind="frequencia.portadora"]', ["binaural", "isocronico", "monaural"].includes(t));
  liga('[data-bind="frequencia.vol"]', t !== "off");
  liga("#sel-solf", t === "tom");
  liga("#dose-ponto", ["binaural", "isocronico", "monaural"].includes(t));
}
function desenharCurva() {
  const cv = $("#graf-dose"); if (!cv || PAGINA !== "doses") return;
  const vazia = !(S.frases || []).length, dur = vazia ? 900 : duracao();
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2, h = cv.height = 440;
  x.clearRect(0, 0, w, h);
  const mx = 45, Y = (v) => h - 30 - (Math.log1p(v) / Math.log1p(mx)) * (h - 50);
  for (const [a, b, c] of FAIXAS_COR) { x.fillStyle = c + "22"; x.fillRect(0, Y(b), w, Y(a) - Y(b)); x.fillStyle = c; x.font = "22px Bahnschrift"; x.fillText(`${a}-${b} Hz`, 10, Y(b) + 24); }
  const [xs, ys] = curvaLocal(etapasAtuais(), dur, 300);
  const g = x.createLinearGradient(0, 0, w, 0); g.addColorStop(0, "#2ef2ff"); g.addColorStop(1, "#ff3ec9");
  x.strokeStyle = g; x.lineWidth = 6; x.shadowColor = "#2ef2ff"; x.shadowBlur = 18; x.beginPath();
  ys.forEach((y, i) => { const px = 60 + xs[i] / dur * (w - 80), py = Y(y); i ? x.lineTo(px, py) : x.moveTo(px, py); }); x.stroke(); x.shadowBlur = 0;
  x.fillStyle = "#a7a3d6"; x.font = "22px Bahnschrift";
  for (let k = 0; k <= 4; k++) x.fillText(fmt(dur * k / 4), 60 + k / 4 * (w - 80) - 20, h - 4);
  const p = +$("#dose-ponto").value / 100, bp = ys[Math.round(p * (ys.length - 1))];
  x.fillStyle = "#fff"; x.beginPath(); x.arc(60 + p * (w - 80), Y(bp), 9, 0, 7); x.fill();
  $("#dose-ponto-v").textContent = Math.round(p * 100) + "% → " + bp.toFixed(2) + " Hz";
  if (vazia) { x.fillStyle = "#ffd166"; x.font = "22px Bahnschrift"; x.fillText("sessão sem frases: mostrando 15 min de exemplo", w - 520, 30); }
  controlesDoTipo();
}
$("#dose-ponto").oninput = desenharCurva;
$("#dose-ouvir").onclick = async () => {
  const [, ys] = curvaLocal(etapasAtuais(), 100, 101), b = ys[Math.round(+$("#dose-ponto").value)];
  const bt = $("#dose-ouvir"); bt.disabled = true;
  try { const r = await api("/api/audio/previa", { frequencia: { ...S.frequencia, paisagem: {} }, segundos: 15, batida: b }); const a = $("#dose-audio"); a.src = r.url; await a.play(); toast("🎧 Use fones para o binaural (batida " + b.toFixed(2) + " Hz)"); }
  catch (e) { toast(esc(e.message), "erro"); }
  bt.disabled = false;
};
let ETAPAS = [[30, 10, 6], [50, 6, 4.5], [20, 4.5, 4.5]];
function desenharEtapas() {
  $("#etapas").innerHTML = `<div class="etapa cab"><span>#</span><span>tempo %</span><span>de Hz</span><span>até Hz</span><span></span></div>` +
    ETAPAS.map((e, i) => `<div class="etapa" data-i="${i}"><span class="dica">${i + 1}</span>
      <input type="number" value="${e[0]}" min="1" max="100" data-k="0">
      <input type="number" value="${e[1]}" min="0.5" max="45" step="0.1" data-k="1">
      <input type="number" value="${e[2]}" min="0.5" max="45" step="0.1" data-k="2">
      <button class="bt mini perigo" data-del="${i}" title="apagar etapa">✖</button></div>`).join("");
}
$("#etapas").addEventListener("input", (e) => { const l = e.target.closest("[data-i]"); if (l) ETAPAS[+l.dataset.i][+e.target.dataset.k] = Math.max(0.5, Math.min(100, parseFloat(e.target.value) || 1)); });
$("#etapas").addEventListener("click", (e) => { if (e.target.dataset.del !== undefined && ETAPAS.length > 1) { ETAPAS.splice(+e.target.dataset.del, 1); desenharEtapas(); } });
$("#et-add").onclick = () => { const u = ETAPAS[ETAPAS.length - 1]; ETAPAS.push([20, u[2], u[2]]); desenharEtapas(); };
$("#et-copiar").onclick = () => { ETAPAS = etapasAtuais().map((e) => [Math.round(e[0] * 100), e[1], e[2]]); desenharEtapas(); };
$("#et-usar").onclick = () => { S.frequencia.etapas = ETAPAS.map((e) => [e[0] / 100, Math.min(45, e[1]), Math.min(45, e[2])]); S.frequencia.dose = ""; $$("#lista-doses .carta").forEach((x) => x.classList.remove("on")); mudou("frequencia.etapas"); toast("🛠 Dose personalizada aplicada", "ok"); };

// ------------------------------------------------------------------ PAISAGENS
const PRESETS_PAIS = {
  "🌲 Chuva na floresta": { chuva: .45, vento: .2, drone: .1 }, "🌌 Mar noturno": { ondas: .45, drone: .15, marrom: .1 },
  "🛕 Templo": { tigelas: .45, drone: .3 }, "🔥 Lareira": { fogueira: .45, chuva: .15 }, "🚀 Espaço profundo": { drone: .35, marrom: .2 },
  "💓 Útero calmo": { coracao: .4, marrom: .25 }, "🔕 Silêncio": {},
};
AO_ENTRAR.paisagens = () => {
  const P = S.frequencia.paisagem;
  $("#pais-presets").innerHTML = Object.keys(PRESETS_PAIS).map((k) => `<button class="bt" data-p="${esc(k)}">${esc(k)}</button>`).join("");
  $$("#pais-presets [data-p]").forEach((b) => b.onclick = () => { S.frequencia.paisagem = { ...PRESETS_PAIS[b.dataset.p] }; S.frequencia.ruido_rosa = false; mudou("frequencia.paisagem"); AO_ENTRAR.paisagens(); toast(b.dataset.p + " aplicado"); });
  $("#lista-paisagens").innerHTML = CAT.paisagens.map((c) => `<div class="carta ${(P[c.id] || 0) > 0 ? "on" : ""}" data-c="${c.id}"><span class="em">${c.icone}</span><b>${esc(c.nome)}</b>
      <label class="campo mt"><span class="rot">volume <em>${(P[c.id] || 0).toFixed(2)}</em></span><input type="range" min="0" max="0.8" step="0.01" value="${P[c.id] || 0}"></label></div>`).join("");
  $$("#lista-paisagens .carta").forEach((c) => {
    const r = $("input", c);
    r.oninput = () => { S.frequencia.paisagem[c.dataset.c] = +r.value; $("em", c).textContent = (+r.value).toFixed(2); c.classList.toggle("on", +r.value > 0); mudou("frequencia.paisagem"); };
    r.onclick = (e) => e.stopPropagation();
    c.onclick = (e) => {
      if (e.target.closest("label")) return;
      r.value = +r.value > 0 ? 0 : 0.3; r.oninput(); blip(+r.value > 0 ? 760 : 420, .05, .03);
    };
  });
};
$("#pais-ouvir").onclick = async () => {
  const b = $("#pais-ouvir"); b.disabled = true; b.textContent = "🎧 sintetizando…";
  try { const r = await api("/api/audio/previa", { frequencia: S.frequencia, segundos: 12 }); const a = $("#pais-audio"); a.src = r.url; await a.play(); }
  catch (e) { toast(esc(e.message), "erro"); }
  b.disabled = false; b.textContent = "🎧 Ouvir 12 s com a dose";
};

// ------------------------------------------------------------------ TELAS (previa ao vivo)
let PREVIA_T0 = performance.now(), previaUrl = null, previaCont = 0, previaMedida = performance.now();
const temMandala = () => S && (S.visual.camada === "mandala" || S.visual.camada2 === "mandala");
const PREVIA = HEMPrevia.criarPrevia({
  schedule: (fn,ms) => setTimeout(fn,ms), cancel: id => clearTimeout(id),
  controller: () => new AbortController(),
  prepare: async () => (await api("/api/visual/previa", {sessao:S})).id,
  frame: (id,signal) => {
    const t = (performance.now() - PREVIA_T0) / 1000;
    return fetch(`/api/quadro.jpg?id=${encodeURIComponent(id)}&t=${t.toFixed(3)}&w=640&h=360&texto=0`, {signal});
  },
  clear: () => {
    $("#previa-img").removeAttribute("src");
    if(previaUrl) URL.revokeObjectURL(previaUrl);
    previaUrl=null; previaCont=0; previaMedida=performance.now();
  },
  show: blob => {
    const u=URL.createObjectURL(blob);
    $("#previa-img").src=u;
    if(previaUrl)URL.revokeObjectURL(previaUrl);
    previaUrl=u; previaCont++;
    const agora=performance.now(), dt=agora-previaMedida;
    if(dt>=1000){
      $("#previa-fps").textContent=`prévia · ${(previaCont*1000/dt).toFixed(1)} qps · t=${fmt((agora-PREVIA_T0)/1000)}`;
      previaCont=0; previaMedida=agora;
    }
  },
  status: msg => { $("#previa-fps").textContent=msg; }
});
const agendarPrevia = () => PREVIA.refresh();
AO_ENTRAR.telas = async () => {
  if (!PL.on) PREVIA.activate();
  opcoes($("#sel-paleta"), CAT.paletas, "(paleta da mandala)");
  opcoes($("#sel-estilo"), CAT.estilos); opcoes($("#sel-fundo"), CAT.fundos); opcoes($("#sel-resp"), CAT.respiracoes);
  opcoes($("#sel-camada2"), [{ v: "off", t: "nenhuma" }, ...CAT.camadas.map((c) => ({ v: c.id, t: c.nome }))]);
  await listasMidia();
  if (PAGINA !== "telas") return;
  lerBinds(); desenharCamadas(); $("#box-mandala").style.display = temMandala() ? "" : "none";
  if (!$("#yt-titulo").value) $("#yt-titulo").placeholder = S.nome || "Sessão de transe";
  carregarGaleria(); ytEstimativa();
};
async function listasMidia() {
  try {
    const [im, pd] = await Promise.all([api("/api/imagens"), api("/api/padroes")]);
    opcoes($("#sel-foco"), im.map((i) => ({ v: i.arquivo, t: i.nome })), "(sem imagem de foco)");
    opcoes($("#sel-padrao"), pd.map((i) => ({ v: i.arquivo, t: i.nome })), "(padrão automático)");
    opcoes($("#im-padrao"), pd.map((i) => ({ v: i.arquivo, t: i.nome })), "(padrão automático)");
  } catch (e) { }
}
function desenharCamadas() {
  const pal = encodeURIComponent(S.visual.paleta || S.mandala.paleta || "");
  $("#lista-camadas").innerHTML = CAT.camadas.map((c) => `<div class="carta ${S.visual.camada === c.id ? "on" : ""}" data-c="${c.id}" style="padding:8px">
      <img class="mini" loading="lazy" src="/api/miniatura.jpg?camada=${c.id}&paleta=${pal}"><b style="font-size:12.5px">${esc(c.nome)}</b></div>`).join("");
  $$("#lista-camadas .carta").forEach((el) => el.onclick = () => { S.visual.camada = el.dataset.c; $$("#lista-camadas .carta").forEach((x) => x.classList.toggle("on", x === el)); mudou("visual.camada"); });
}
const PRESETS_EFX = {
  hipnose: { efeito_rotacao: .4, efeito_zoom: .5, efeito_ondulacao: 0, efeito_redemoinho: .5, efeito_cruzamento: 0, efeito_cor: 0, efeito_ritmo: "respiracao" },
  viagem: { efeito_rotacao: .6, efeito_zoom: .7, efeito_ondulacao: .4, efeito_redemoinho: .3, efeito_cruzamento: .6, efeito_cor: .4, efeito_ritmo: "batida" },
  suave: { efeito_rotacao: .2, efeito_zoom: .3, efeito_ondulacao: .25, efeito_redemoinho: 0, efeito_cruzamento: 0, efeito_cor: .15, efeito_ritmo: "respiracao" },
  zero: { efeito_rotacao: 0, efeito_zoom: 0, efeito_ondulacao: 0, efeito_redemoinho: 0, efeito_cruzamento: 0, efeito_cor: 0 },
};
$$("[data-efx]").forEach((b) => b.onclick = () => { Object.assign(S.visual, PRESETS_EFX[b.dataset.efx]); lerBinds(); mudou("visual.efeito_rotacao"); toast("✨ Efeitos: " + b.textContent); });
$("#previa-play").onclick = () => { const pausada=PREVIA.togglePause(); $("#previa-play").textContent=pausada ? "▶ continuar" : "⏸ pausar"; };
$("#bt-diagnostico").onclick = () => {   // 07/12 manual: modo diagnostico
  const u = `/api/mandala/diagnostico.jpg?estilo=${encodeURIComponent(S.mandala.estilo || "")}&paleta=${encodeURIComponent(palAtual())}`;
  let ov = document.getElementById("ov-diagnostico");
  if (!ov) {
    ov = document.createElement("div"); ov.id = "ov-diagnostico";
    ov.style.cssText = "position:fixed;inset:0;z-index:99999;background:rgba(8,7,12,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;cursor:pointer";
    ov.innerHTML = '<img style="max-width:94vw;max-height:84vh;border:1px solid #3a3440;border-radius:8px"><div style="color:#d8d0c0;font-size:14px">toque em qualquer lugar para fechar</div>';
    ov.onclick = () => ov.remove();
    document.body.appendChild(ov);
  }
  ov.querySelector("img").src = u + "&_=" + Date.now();
};
$("#tl-surpresa").onclick = () => {
  const r = (a) => a[Math.floor(Math.random() * a.length)];
  S.visual.camada = r(CAT.camadas).id; S.visual.camada2 = Math.random() < .5 ? "off" : r(CAT.camadas).id;
  S.visual.paleta = r(CAT.paletas); S.mandala.estilo = r(CAT.estilos); S.mandala.fundo = r(CAT.fundos.slice(1));
  S.visual.velocidade = +(0.6 + Math.random() * 1.2).toFixed(2); S.visual.mistura2 = +(0.25 + Math.random() * .5).toFixed(2);
  lerBinds(); desenharCamadas(); mudou("visual.camada"); confete();
};


// ------------------------------------------------------------------ GALERIA + GERADOR de padrões + YOUTUBE (revisão 15/11)
const TG = { aba: "estilos", grupo: "", cat: null, desenhos: [], base: null, modo: "variar", gerados: [], yt: { modo: "tela", res: "1080p", job: null } };
function palAtual() { return S.visual.paleta || S.mandala.paleta || ""; }
function miniUrl(id, tam = 200) { return `/api/padroes/mini.jpg?id=${encodeURIComponent(id)}&p=${encodeURIComponent(palAtual())}&f=${encodeURIComponent(S.mandala.fundo_cfg ? "" : ("f:" + (S.mandala.fundo || "")))}&tam=${tam}`; }
function idSelecionado() {
  if (S.mandala.estilo_cfg) return TG.base && TG.base.id && !TG.base.id.startsWith("e:") ? TG.base.id : null;
  return "e:" + (S.mandala.estilo || "");
}
async function carregarGaleria() {
  try { TG.cat = await api("/api/padroes/catalogo"); } catch (e) { return; }
  try { TG.desenhos = await api("/api/padroes"); } catch (e) { TG.desenhos = []; }
  $("#tl-abas [data-aba=salvos]").innerHTML = `⭐ Meus padrões (${TG.cat.salvos.length})`;
  $("#tl-abas [data-aba=desenhos]").innerHTML = `🖌 Meus desenhos (${TG.desenhos.length})`;
  $("#tl-abas [data-aba=estilos]").innerHTML = `🌸 Estilos (${TG.cat.estilos.length})`;
  $("#tl-abas [data-aba=fundos]").innerHTML = `🌀 Fundos (${TG.cat.fundos.length})`;
  opcoes($("#tl-outro"), [...TG.cat.salvos.map((x) => ({ v: x.id, t: "⭐ " + x.nome })), ...TG.cat.estilos.map((x) => ({ v: x.id, t: x.nome }))]);
  if ($("#tl-outro").options.length > 1) $("#tl-outro").selectedIndex = Math.min(5, $("#tl-outro").options.length - 1);
  if (!TG.base) TG.base = { id: "e:" + (S.mandala.estilo || TG.cat.estilos[3].nome.replace("Variação", "Variacao")), nome: S.mandala.estilo_nome || S.mandala.estilo || "" };
  desenharBase(); desenharGaleria();
}
function desenharGaleria() {
  if (!TG.cat) return;
  const sel = idSelecionado();
  let itens = [];
  if (TG.aba === "estilos") {
    const grupos = [...new Set(TG.cat.estilos.map((x) => x.grupo))];
    $("#tl-grupos").innerHTML = [`<button class="chip ${TG.grupo ? "" : "on"}" data-g="">todos</button>`, ...grupos.map((g) => `<button class="chip ${TG.grupo === g ? "on" : ""}" data-g="${esc(g)}">${esc(g)}</button>`)].join("");
    $$("#tl-grupos [data-g]").forEach((b) => b.onclick = () => { TG.grupo = b.dataset.g; desenharGaleria(); });
    itens = TG.cat.estilos.filter((x) => !TG.grupo || x.grupo === TG.grupo).map((x) => ({ id: x.id, nome: x.nome, img: miniUrl(x.id), on: x.id === sel }));
  } else {
    $("#tl-grupos").innerHTML = "";
    if (TG.aba === "fundos") itens = TG.cat.fundos.map((x) => ({ id: x.id, nome: x.nome, img: miniUrl(x.id), on: !S.mandala.fundo_cfg && x.id === "f:" + S.mandala.fundo }));
    if (TG.aba === "salvos") itens = TG.cat.salvos.map((x) => ({ id: x.id, nome: x.nome, img: miniUrl(x.id), on: x.id === sel, apagar: true }));
    if (TG.aba === "desenhos") itens = TG.desenhos.map((x) => ({ id: "d:" + x.arquivo, nome: x.nome.replace(/\.png$/i, ""), img: x.url, on: S.visual.camada === "caleidoscopio" && S.visual.padrao === x.arquivo }));
  }
  const vazio = { salvos: "Nenhum padrão salvo ainda. Gere padrões abaixo e clique em ⭐.", desenhos: "Nenhum desenho ainda. Faça um em 🖌 Desenho de Padrões e clique em salvar." }[TG.aba];
  $("#tl-galeria").innerHTML = itens.map((x) => `<div class="tl-item ${x.on ? "on" : ""}" data-id="${esc(x.id)}" title="${esc(x.nome)}">
      <img loading="lazy" src="${x.img}" alt=""><span>${esc(x.nome)}</span>${x.apagar ? `<button class="tl-x" data-apagar="${esc(x.id)}" title="apagar">✖</button>` : ""}</div>`).join("")
    || `<span class="dica">${vazio || ""}</span>`;
  $$("#tl-galeria .tl-item").forEach((el) => el.onclick = (e) => {
    if (e.target.closest("[data-apagar]")) return;
    usarPadrao(el.dataset.id, el.title); $$("#tl-galeria .tl-item").forEach((x) => x.classList.toggle("on", x === el));
  });
  $$("#tl-galeria [data-apagar]").forEach((b) => b.onclick = async () => {
    if (!confirm("Apagar este padrão salvo?")) return;
    try { await api("/api/padroes/apagar", { id: b.dataset.apagar }); toast("Padrão apagado"); carregarGaleria(); } catch (e) { toast(esc(e.message), "erro"); }
  });
}
async function usarPadrao(id, nome) {
  if (id.startsWith("d:")) {   // desenho do usuário -> caleidoscópio do padrão
    S.visual.camada = "caleidoscopio"; S.visual.padrao = id.slice(2);
    lerBinds(); desenharCamadas(); mudou("visual.camada");
    toast("🖌 Seu desenho virou a tela de transe (caleidoscópio)", "ok"); return;
  }
  const c = await api("/api/padroes/usar", { id });
  if (!temMandala()) S.visual.camada = "mandala";
  if (id.startsWith("f:")) { S.mandala.fundo = c.fundo; S.mandala.fundo_cfg = null; }
  else {
    if ("estilo" in c) S.mandala.estilo = c.estilo;
    S.mandala.estilo_cfg = c.estilo_cfg || null; S.mandala.estilo_nome = c.estilo_nome || nome;
    if (c.fundo_cfg) S.mandala.fundo_cfg = c.fundo_cfg;
    TG.base = { id, nome: c.estilo_nome || nome }; desenharBase();
  }
  lerBinds(); desenharCamadas(); $("#box-mandala").style.display = temMandala() ? "" : "none"; mudou("mandala.estilo");
}
function desenharBase() {
  if (!TG.base) return;
  $("#tl-base-img").src = miniUrl(TG.base.id, 160); $("#tl-base-nome").textContent = TG.base.nome || TG.base.id.replace(/^\w:/, "");
}
$$("#tl-abas [data-aba]").forEach((b) => b.onclick = () => { TG.aba = b.dataset.aba; $$("#tl-abas [data-aba]").forEach((x) => x.classList.toggle("on", x === b)); desenharGaleria(); });
$$("#tl-modos [data-modo]").forEach((b) => b.onclick = () => {
  TG.modo = b.dataset.modo; $$("#tl-modos [data-modo]").forEach((x) => x.classList.toggle("on", x === b));
  $("#tl-outro-box").style.display = TG.modo === "cruzar" ? "" : "none";
});
$("#tl-forca").oninput = () => { $("#tl-forca-v").textContent = (+$("#tl-forca").value).toFixed(2); };
$("#tl-gerar").onclick = async () => {
  const bt = $("#tl-gerar"); bt.disabled = true; $("#tl-ger-msg").textContent = "gerando…";
  try {
    TG.gerados = await api("/api/padroes/gerar", { base: TG.base && TG.base.id, modo: TG.modo, n: 8, outro: $("#tl-outro").value,
      variar_fundo: $("#tl-var-fundo").checked, fundo: S.mandala.fundo ? "f:" + S.mandala.fundo : null, forca: +$("#tl-forca").value });
    $("#tl-gerados").innerHTML = TG.gerados.map((g) => `<div class="tl-item" data-id="${g.id}" title="${esc(g.nome)}"><img src="${miniUrl(g.id)}" alt="">
        <span>${esc(g.nome)}</span><button class="tl-estrela" data-salvar="${g.id}" title="salvar este padrão">⭐</button></div>`).join("");
    $$("#tl-gerados .tl-item").forEach((el) => el.onclick = (e) => {
      if (e.target.closest("[data-salvar]")) return;
      usarPadrao(el.dataset.id, el.title); $$("#tl-gerados .tl-item").forEach((x) => x.classList.toggle("on", x === el));
    });
    $$("#tl-gerados [data-salvar]").forEach((b) => b.onclick = async () => {
      const g = TG.gerados.find((x) => x.id === b.dataset.salvar);
      const nome = prompt("Nome do novo padrão:", g.nome); if (nome === null) return;
      try { const r = await api("/api/padroes/salvar", { id: g.id, nome, paleta: palAtual() }); b.classList.add("salvo"); toast(`⭐ Padrão <b>${esc(r.nome)}</b> salvo em Meus padrões`, "ok"); carregarGaleria(); }
      catch (e) { toast(esc(e.message), "erro"); }
    });
    $("#tl-ger-msg").textContent = `${TG.gerados.length} padrões novos · clique para ver na prévia · ⭐ para salvar`;
  } catch (e) { $("#tl-ger-msg").textContent = ""; toast(esc(e.message), "erro"); }
  bt.disabled = false;
};
document.addEventListener("change", (ev) => {   // escolher na lista antiga desliga o padrão gerado
  const b = ev.target.dataset && ev.target.dataset.bind;
  if (b === "mandala.estilo") { S.mandala.estilo_cfg = null; S.mandala.estilo_nome = ""; TG.base = { id: "e:" + S.mandala.estilo, nome: S.mandala.estilo }; desenharBase(); desenharGaleria(); }
  if (b === "mandala.fundo") { S.mandala.fundo_cfg = null; desenharGaleria(); }
  if (b === "visual.paleta" && PAGINA === "telas") { desenharGaleria(); desenharBase(); }
});

// --- YouTube
function ytEstimativa() {
  const fr = Math.round((TG.yt.modo === "tela" ? +$("#yt-dur").value * 60 : duracao()) * 30);
  const q = (STATUS.qps_1080 || 16) * ({ "720p": 2.2, "1080p": 1, "4k": 0.25 }[TG.yt.res] || 1);
  const mb = fr / 30 * ({ "720p": 0.8, "1080p": 1.25, "4k": 5 }[TG.yt.res] || 1.25);
  $("#yt-estimativa").innerHTML = `≈ ${fr} quadros · render estimado <b>${fmt(fr / q + 20)}</b> · arquivo ≈ <b>${mb > 1000 ? (mb / 1000).toFixed(1) + " GB" : Math.round(mb) + " MB"}</b> · livre: ${STATUS.livre_programa_gb ?? "?"} GB`;
}
$("#yt-dur").oninput = () => { $("#yt-dur-v").textContent = $("#yt-dur").value + " min"; ytEstimativa(); };
$$("#yt-modo [data-yt]").forEach((b) => b.onclick = () => { TG.yt.modo = b.dataset.yt; $$("#yt-modo [data-yt]").forEach((x) => x.classList.toggle("on", x === b)); $("#yt-dur-box").style.display = TG.yt.modo === "tela" ? "" : "none"; ytEstimativa(); });
$$("#yt-res [data-res]").forEach((b) => b.onclick = () => { TG.yt.res = b.dataset.res; $$("#yt-res [data-res]").forEach((x) => x.classList.toggle("on", x === b)); ytEstimativa(); });
$("#yt-gravar").onclick = async () => {
  if (TG.yt.modo === "sessao" && !(S.frases || []).length) return toast("A sessão não tem frases: use “Só tela + frequência” ou crie o roteiro.", "erro");
  const bt = $("#yt-gravar"); bt.disabled = true; $("#yt-cancelar").style.display = "";
  try {
    const r0 = await api("/api/youtube/exportar", { sessao: S, so_tela: TG.yt.modo === "tela", duracao_min: +$("#yt-dur").value, resolucao: TG.yt.res, fps: 30, qualidade: "alta",
      titulo: $("#yt-titulo").value || S.nome });
    TG.yt.job = r0.job;
    const r = await esperarJob(r0.job, (j) => { $("#yt-barra").style.width = Math.round((j.progresso || 0) * 100) + "%"; $("#yt-msg").textContent = j.msg || ""; });
    $("#yt-capa").src = r.capa; $("#yt-desc").value = r.descricao;
    $("#yt-msg").innerHTML = `Pronto: <b>${esc(r.arquivo)}</b> (${(r.tamanho / 1e6).toFixed(1)} MB, ${fmt(r.segundos)})`;
    $("#yt-links").innerHTML = `<a class="bt mini" href="${r.url}" target="_blank">▶ ver o vídeo</a><a class="bt mini" href="${r.capa}" target="_blank">🖼 capa</a><button class="bt mini" id="yt-copiar">📝 copiar descrição</button>`;
    $("#yt-copiar").onclick = () => { $("#yt-desc").select(); try { navigator.clipboard.writeText($("#yt-desc").value); } catch (e) { document.execCommand("copy"); } toast("Descrição copiada", "ok"); };
    toast("🎬 Vídeo para o YouTube pronto, com capa e descrição", "ok");
  } catch (e) { $("#yt-msg").textContent = ""; toast("Vídeo falhou: " + esc(e.message), "erro"); }
  bt.disabled = false; $("#yt-cancelar").style.display = "none"; TG.yt.job = null;
};
$("#yt-cancelar").onclick = async () => { if (TG.yt.job) { try { await api("/api/job/cancelar", { id: TG.yt.job }); } catch (e) { } } };

// ------------------------------------------------------------------ DESENHO
const DS = { cv: $("#tela-desenho"), ctx: null, cor: "#2ef2ff", borracha: false, pilha: [], ultimo: null, hue: 0 };
DS.ctx = DS.cv.getContext("2d");
const CORES_DS = ["#2ef2ff", "#ff3ec9", "#8b5cf6", "#a3ff5c", "#ffd166", "#ff6b35", "#ffffff", "#38bdf8", "#f472b6", "#34d399"];
function dsFundo() { const x = DS.ctx; x.fillStyle = "#05040d"; x.fillRect(0, 0, 900, 900); }
dsFundo();
$("#ds-cores").innerHTML = CORES_DS.map((c) => `<button style="background:${c};color:${c}" data-c="${c}"></button>`).join("");
$$("#ds-cores button").forEach((b) => b.onclick = () => { DS.cor = b.dataset.c; DS.borracha = false; $("#ds-cor").value = b.dataset.c; $$("#ds-cores button").forEach((x) => x.classList.toggle("on", x === b)); });
$("#ds-cor").oninput = (e) => { DS.cor = e.target.value; DS.borracha = false; };
$("#ds-sim").oninput = (e) => $("#ds-sim-v").textContent = e.target.value;
$("#ds-esp").oninput = (e) => $("#ds-esp-v").textContent = e.target.value;
$("#ds-borracha").onclick = () => { DS.borracha = !DS.borracha; toast(DS.borracha ? "🧽 borracha ligada" : "🖌 pincel"); };
function dsPos(e) { const r = DS.cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * 900, (e.clientY - r.top) / r.height * 900]; }
function dsTraco(a, b) {
  const x = DS.ctx, n = +$("#ds-sim").value, esp = $("#ds-espelho").checked, c = 450;
  let cor = DS.borracha ? "#05040d" : DS.cor;
  if ($("#ds-arco").checked && !DS.borracha) { DS.hue = (DS.hue + 3) % 360; cor = `hsl(${DS.hue},100%,62%)`; }
  x.lineCap = "round"; x.lineJoin = "round"; x.lineWidth = +$("#ds-esp").value; x.strokeStyle = cor;
  x.shadowBlur = $("#ds-brilho").checked && !DS.borracha ? x.lineWidth * 2.2 : 0; x.shadowColor = cor;
  for (let k = 0; k < n; k++) {
    for (const m of esp ? [1, -1] : [1]) {
      x.save(); x.translate(c, c); x.rotate(k * 2 * Math.PI / n); x.scale(1, m);
      x.beginPath(); x.moveTo(a[0] - c, a[1] - c); x.lineTo(b[0] - c, b[1] - c); x.stroke(); x.restore();
    }
  }
}
DS.cv.addEventListener("pointerdown", (e) => {
  DS.cv.setPointerCapture(e.pointerId);
  DS.pilha.push(DS.ctx.getImageData(0, 0, 900, 900)); if (DS.pilha.length > 25) DS.pilha.shift();
  DS.ultimo = dsPos(e); dsTraco(DS.ultimo, DS.ultimo);
});
DS.cv.addEventListener("pointermove", (e) => { if (!DS.ultimo) return; const p = dsPos(e); dsTraco(DS.ultimo, p); DS.ultimo = p; });
["pointerup", "pointercancel", "pointerleave"].forEach((ev) => DS.cv.addEventListener(ev, () => DS.ultimo = null));
$("#ds-desfazer").onclick = () => { const s = DS.pilha.pop(); if (s) DS.ctx.putImageData(s, 0, 0); };
$("#ds-limpar").onclick = () => { DS.pilha.push(DS.ctx.getImageData(0, 0, 900, 900)); dsFundo(); };
$("#ds-aleatorio").onclick = () => {
  DS.pilha.push(DS.ctx.getImageData(0, 0, 900, 900));
  const ant = DS.cor;
  for (let s = 0; s < 7; s++) {
    DS.cor = CORES_DS[Math.floor(Math.random() * CORES_DS.length)];
    let p = [450 + Math.random() * 380 - 190, 450 + Math.random() * 380 - 190], a = Math.random() * 6.28;
    for (let k = 0; k < 40; k++) { a += (Math.random() - .5) * 1.1; const q = [p[0] + Math.cos(a) * 14, p[1] + Math.sin(a) * 14]; dsTraco(p, q); p = q; }
  }
  DS.cor = ant; blip(900, .08, .03);
};
$("#ds-salvar").onclick = async () => {
  try {
    const r = await api("/api/padrao/salvar", { png: DS.cv.toDataURL("image/png"), nome: $("#ds-nome").value || "padrao" });
    S.visual.padrao = r.arquivo; S.visual.camada = "caleidoscopio"; mudou("visual.camada");
    toast("🎨 Padrão salvo e aplicado ao caleidoscópio! Veja em 🌀 Telas de Transe.", "ok"); confete(); galeriaPadroes();
  } catch (e) { toast(esc(e.message), "erro"); }
};
AO_ENTRAR.desenho = () => galeriaPadroes();
async function galeriaPadroes() {
  const pd = await api("/api/padroes");
  $("#gal-padroes").innerHTML = pd.map((p) => `<div class="item-gal"><img src="${p.url}" loading="lazy"><div class="acoes">
      <button class="bt mini" data-usar="${esc(p.arquivo)}">usar</button><button class="bt mini" data-carregar="${esc(p.url)}">editar</button><button class="bt mini perigo" data-apagar="${esc(p.arquivo)}">✖</button></div></div>`).join("") || `<span class="dica">Nenhum padrão salvo ainda.</span>`;
}
$("#gal-padroes").addEventListener("click", async (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.usar) { S.visual.padrao = b.dataset.usar; S.visual.camada = "caleidoscopio"; mudou("visual.camada"); toast("Padrão aplicado ao caleidoscópio"); }
  if (b.dataset.carregar) { const im = new Image(); im.onload = () => { DS.pilha.push(DS.ctx.getImageData(0, 0, 900, 900)); dsFundo(); DS.ctx.drawImage(im, 0, 0, 900, 900); }; im.src = b.dataset.carregar; }
  if (b.dataset.apagar && confirm("Apagar este padrão do disco?")) { await api("/api/arquivo/apagar", { arquivo: b.dataset.apagar }); galeriaPadroes(); }
});

// ------------------------------------------------------------------ IMAGENS
let IM = { gerador: "julia", ultimo: null };
AO_ENTRAR.imagens = async () => {
  $("#lista-geradores").innerHTML = CAT.geradores.map((g) => `<div class="carta ${g.id === IM.gerador ? "on" : ""}" data-g="${g.id}"><span class="em">${g.nome.split(" ")[0]}</span><b>${esc(g.nome.split(" ").slice(1).join(" "))}</b></div>`).join("");
  $$("#lista-geradores .carta").forEach((c) => c.onclick = () => { IM.gerador = c.dataset.g; $$("#lista-geradores .carta").forEach((x) => x.classList.toggle("on", x === c)); });
  if (!$("#im-paleta").options.length) { opcoes($("#im-paleta"), CAT.paletas); $("#im-paleta").value = "Neon Tokyo"; opcoes($("#im-res"), CAT.resolucoes_imagem); $("#im-res").value = "Full HD 1920x1080"; }
  await listasMidia(); galeriaImagens();
};
$("#im-comp").oninput = (e) => $("#im-comp-v").textContent = e.target.value;
$("#im-dado").onclick = () => { $("#im-semente").value = Math.floor(Math.random() * 99999); blip(990, .05, .03); };
$("#im-gerar").onclick = async () => {
  const b = $("#im-gerar"); b.disabled = true; b.textContent = "🎨 pintando pixels…";
  const t0 = performance.now();
  try {
    const r = await api("/api/imagem/gerar", { gerador: IM.gerador, paleta: $("#im-paleta").value, semente: +$("#im-semente").value || 1,
      complexidade: +$("#im-comp").value, resolucao: $("#im-res").value, padrao: $("#im-padrao").value, simetria: S.visual.simetria || 8 });
    IM.ultimo = r; $("#im-resultado").src = r.url + "&v=" + Date.now(); $("#im-info").textContent = `${r.w}×${r.h} · ${((performance.now() - t0) / 1000).toFixed(1)} s`;
    $("#im-usar").disabled = false; galeriaImagens(); listasMidia();
  } catch (e) { toast(esc(e.message), "erro"); }
  b.disabled = false; b.textContent = "✨ Gerar imagem";
};
$("#im-usar").onclick = () => { if (!IM.ultimo) return; S.imagem_foco = IM.ultimo.arquivo; if (!(S.imagem_opacidade > 0)) S.imagem_opacidade = 0.35; mudou("imagem_foco"); toast("🎯 Agora é a imagem de foco da sessão", "ok"); };
async function galeriaImagens() {
  const im = await api("/api/imagens");
  $("#gal-imagens").innerHTML = im.map((p) => `<div class="item-gal"><img src="${p.url}" loading="lazy"><div class="acoes">
      <button class="bt mini" data-foco="${esc(p.arquivo)}">🎯 foco</button><a class="bt mini" href="${p.url}" target="_blank">abrir</a><button class="bt mini perigo" data-apagar="${esc(p.arquivo)}">✖</button></div></div>`).join("") || `<span class="dica">Nenhuma imagem ainda.</span>`;
}
$("#gal-imagens").addEventListener("click", async (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.foco) { S.imagem_foco = b.dataset.foco; if (!(S.imagem_opacidade > 0)) S.imagem_opacidade = 0.35; mudou("imagem_foco"); toast("🎯 Imagem de foco escolhida"); }
  if (b.dataset.apagar && confirm("Apagar esta imagem do disco?")) { try { await api("/api/arquivo/apagar", { arquivo: b.dataset.apagar }); } catch (er) { toast(esc(er.message), "erro"); } galeriaImagens(); }
});

// ------------------------------------------------------------------ EXPORTAR
let EX = { fmt: "mp3", res: "1080p", fps: "30", qual: "alta", job: null };
AO_ENTRAR.exportar = () => {
  seg($("#ex-fmt"), EX.fmt, (v) => EX.fmt = v);
  seg($("#ex-res"), EX.res, (v) => { EX.res = v; estimativa(); });
  seg($("#ex-fps"), EX.fps, (v) => { EX.fps = v; estimativa(); });
  seg($("#ex-qual"), EX.qual, (v) => EX.qual = v);
  estimativa(); listarSaidas();
};
function estimativa() {
  const q = (STATUS.qps_1080 || 16) * ({ "720p": 2.2, "1080p": 1, vertical: 1, "4k": 0.25 }[EX.res] || 1);
  const qd = duracao() * +EX.fps;
  $("#ex-estimativa").innerHTML = `≈ ${Math.round(qd)} quadros · tempo de render estimado <b>${fmt(qd / q + 20)}</b> · espaço livre na pasta: <b>${STATUS.livre_programa_gb ?? "?"} GB</b>`;
}
async function exportar(tipo) {
  if (EX.job) return toast("Já tem uma exportação rodando.", "erro");
  if (!(S.frases || []).length && !confirm("A sessão não tem frases (sem voz). Exportar só o som/visual?")) return;
  const corpo = { sessao: S, tipo, formato: EX.fmt, resolucao: EX.res, fps: +EX.fps, qualidade: EX.qual };
  $("#ex-job").style.display = ""; $("#ex-job-tit").textContent = tipo === "audio" ? "🎧 Gerando o áudio…" : "🎬 Renderizando o vídeo…";
  $("#ex-barra").style.width = "2%"; $("#ex-msg").textContent = "começando";
  try {
    EX.job = (await api("/api/exportar", corpo)).job;
    const r = await esperarJob(EX.job, (j) => { $("#ex-barra").style.width = Math.max(2, j.progresso * 100) + "%"; $("#ex-msg").textContent = j.msg; });
    $("#ex-job-tit").textContent = "✅ Pronto!"; $("#ex-msg").innerHTML = `salvo em <b>${esc(r.arquivo)}</b> (${fmtMB(r.tamanho)})${r.segundos ? " em " + fmt(r.segundos) : ""}`;
    confete(); listarSaidas();
  } catch (e) { $("#ex-job-tit").textContent = "❌ " + e.message; toast(esc(e.message), "erro"); }
  EX.job = null;
}
$("#ex-audio").onclick = () => exportar("audio");
$("#ex-video").onclick = () => exportar("video");
$("#ex-cancelar").onclick = async () => { if (EX.job) await api("/api/job/cancelar", { id: EX.job }); };
async function listarSaidas() {
  const sd = await api("/api/saidas");
  const lin = (v, tipo) => `<div class="saida"><span>${tipo === "v" ? "🎬" : "🎧"}</span><span class="n" title="${esc(v.arquivo)}">${esc(v.nome)}<br><span class="dica">${fmtMB(v.tamanho)} · ${v.data.replace("T", " ")}</span></span>
      ${tipo === "a" ? `<audio controls preload="none" src="${v.url}"></audio>` : `<a class="bt mini" href="${v.url}" target="_blank">▶ ver</a>`}
      <button class="bt mini perigo" data-apagar="${esc(v.arquivo)}">✖</button></div>`;
  $("#ex-videos").innerHTML = sd.videos.map((v) => lin(v, "v")).join("") || `<span class="dica">nenhum vídeo</span>`;
  $("#ex-audios").innerHTML = sd.audios.map((v) => lin(v, "a")).join("") || `<span class="dica">nenhum áudio</span>`;
}
$("#pg-exportar").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-apagar]"); if (!b) return;
  if (confirm("Apagar este arquivo do disco? Não dá para desfazer.")) { await api("/api/arquivo/apagar", { arquivo: b.dataset.apagar }); listarSaidas(); }
});

// ------------------------------------------------------------------ BIBLIOTECA
let bibliotecaVersao = 0;
AO_ENTRAR.biblioteca = async () => {
  const versao = ++bibliotecaVersao;
  const L = await api("/api/sessoes");
  if (versao !== bibliotecaVersao) return;
  $("#lista-sessoes").innerHTML = L.map((s) => `<div class="carta ${s.arquivo === ARQ ? "on" : ""}"><span class="em">${s.modo === "guiado" ? "🕉" : "🌀"}</span><b>${esc(s.nome)}</b>
      <small>${s.n_frases} frases · ${esc((s.salva_em || "").replace("T", " "))}</small>
      <div class="linha mt"><button class="bt mini" data-abrir="${esc(s.arquivo)}">abrir</button><button class="bt mini" data-dup="${esc(s.arquivo)}">duplicar</button><button class="bt mini perigo" data-apagar="${esc(s.arquivo)}">lixeira</button></div></div>`).join("") || `<div class="painel dica">Nenhuma sessão salva ainda.</div>`;
  try {
    const T = await api("/api/sessoes/lixeira");
    if (versao !== bibliotecaVersao) return;
    const lista = $("#lista-lixeira");
    lista.replaceChildren();
    for (const s of T) {
      const card = document.createElement("div"); card.className = "carta";
      const nome = document.createElement("b"); nome.textContent = s.nome;
      const arquivo = document.createElement("small"); arquivo.textContent = s.arquivo.split("/").pop();
      card.append(nome, arquivo);
      if (s.valido) {
        const bt = document.createElement("button"); bt.className = "bt mini";
        bt.type = "button"; bt.dataset.restaurar = s.arquivo;
        bt.textContent = "restaurar"; bt.title = "Recuperar sem sobrescrever";
        card.append(bt);
      } else {
        const aviso = document.createElement("small"); aviso.textContent = "Arquivo inválido — preservado";
        card.append(aviso);
      }
      lista.append(card);
    }
    if (!T.length) lista.textContent = "Lixeira vazia.";
  } catch (er) {
    if (versao === bibliotecaVersao) $("#lista-lixeira").textContent = "Não foi possível listar a lixeira: " + er.message;
  }
};
$("#lista-lixeira").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-restaurar]");
  if (!b || b.disabled) return;
  b.disabled = true;
  try {
    await api("/api/sessao/restaurar", {arquivo: b.dataset.restaurar});
    toast("Sessão restaurada");
    await AO_ENTRAR.biblioteca();
  } catch (er) { toast(esc(er.message), "erro"); }
  finally { b.disabled = false; }
});
$("#lista-sessoes").addEventListener("click", async (e) => {
  const b = e.target.closest("button"); if (!b) return;
  try {
    if (b.dataset.abrir) { if (SUJO && !confirm("Descartar as mudanças não salvas?")) return; aplicarSessao(await api("/api/sessao?arquivo=" + encodeURIComponent(b.dataset.abrir)), b.dataset.abrir); toast("📂 Sessão aberta"); ir("painel"); }
    if (b.dataset.dup) { if (SUJO && !confirm("Descartar as mudanças não salvas?")) return; const s = await api("/api/sessao?arquivo=" + encodeURIComponent(b.dataset.dup)); s.nome += " (cópia)"; aplicarSessao(s, null, true); await salvar(); AO_ENTRAR.biblioteca(); }
    if (b.dataset.apagar) {
      if (salvandoSessao) { toast("Conclua o salvamento antes de excluir uma sessão.", "erro"); return; }
      if (!confirm("Mandar esta sessão para a lixeira?")) return;
      await api("/api/sessao/apagar", { arquivo: b.dataset.apagar });
      if (b.dataset.apagar === ARQ) { ARQ = null; SUJO = true; sessaoRevisao++; LS.gravar("arquivo", null); atualizarChips(); gravarRascunhoAgora(); }
      AO_ENTRAR.biblioteca();
    }
  } catch (er) { toast(esc(er.message), "erro"); }
});

// ------------------------------------------------------------------ APRENDIZADO
const NOMES_CAR = { dose: "💊 Dose", camada: "🌀 Tela", voz: "🗣 Voz", velocidade: "⏱ Ritmo da voz", paisagem: "🌧 Paisagem", tema: "✨ Tema", estilo: "🌸 Estilo de mandala" };
function nomeValor(c, v) {
  const l = c === "voz" ? CAT.vozes : c === "camada" ? CAT.camadas : c === "tema" ? CAT.temas : null;
  const a = l && l.find((x) => x.id === v);
  return a ? (a.icone ? a.icone + " " : "") + a.nome : v;
}
// --- grafo de aprendizado (revisão 15/11)
const GR = { d: null, ang: 0, raf: 0 };
const COR_NO = { variavel: "#2ef2ff", sensacao: "#ff3ec9", resultado: "#ffd166", sessao: "#8b5cf6", padrao: "#a3ff5c", palavra: "#6d69a0", usuario: "#ffffff" };
async function carregarGrafo() {
  try {
    const [st, d] = await Promise.all([api("/api/grafo"), api("/api/grafo/desenho?max=350")]);
    GR.d = d;
    $("#gr-info").innerHTML = `<b>${st.total_nos}</b> nós · <b>${st.total_arestas}</b> arestas · ${Object.values(st.eventos).reduce((a, b) => a + b, 0)} eventos de uso`;
    const nomeRel = { provoca: "provoca", resulta_em: "resulta em", combina_com: "combina com" };
    $("#gr-top").innerHTML = st.principais.slice(0, 16).map((a) => `<div class="gr-ar ${a.peso >= 0 ? "pos" : "neg"}"><span>${esc(a.de.replace(/^var:/, ""))}</span><em>${nomeRel[a.relacao] || a.relacao}</em><span>${esc(a.para.replace(/^(sens|var):/, ""))}</span><b>${a.peso > 0 ? "+" : ""}${a.peso}</b><small>${a.acertos}✓ ${a.falhas}✗</small></div>`).join("")
      || `<span class="dica">Ainda vazio: faça o teste de sensibilidade, aperte as teclas durante um transe ou avalie uma sessão.</span>`;
    if (!GR.raf) girarGrafo();
  } catch (e) { $("#gr-info").textContent = "grafo indisponível"; }
}
function girarGrafo() {
  const cv = $("#gr-cv"); if (!cv || PAGINA !== "aprendizado") { GR.raf = 0; return; }
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 800, h = cv.height = cv.clientHeight * 2 || 520;
  x.clearRect(0, 0, w, h);
  const d = GR.d; GR.ang += 0.004;
  if (d && d.nos.length) {
    const ca = Math.cos(GR.ang), sa = Math.sin(GR.ang), P = {};
    for (const n of d.nos) {
      const X = n.x * ca - n.y * sa, Y = n.x * sa + n.y * ca, Z = n.z, e = 1 / (1 + Y * 0.35);
      P[n.id] = [w / 2 + X * w * 0.36 * e, h * 0.52 - Z * h * 0.22 * e + Y * 18, e, n];
    }
    for (const a of d.arestas) {
      const p = P[a.de], q = P[a.para]; if (!p || !q) continue;
      const al = 0.08 + Math.min(0.6, Math.abs(a.peso));
      x.strokeStyle = a.peso >= 0 ? `rgba(46,242,255,${al})` : `rgba(255,92,122,${al})`;
      x.lineWidth = 1 + Math.min(4, Math.abs(a.peso) * 4); x.beginPath(); x.moveTo(p[0], p[1]); x.lineTo(q[0], q[1]); x.stroke();
    }
    for (const id in P) {
      const [px, py, e, n] = P[id];
      x.fillStyle = COR_NO[n.tipo] || "#fff"; x.shadowBlur = 12; x.shadowColor = x.fillStyle;
      x.beginPath(); x.arc(px, py, (n.tipo === "variavel" ? 6 : 8) * e, 0, 7); x.fill();
    }
    x.shadowBlur = 0;
  } else { x.fillStyle = "#6d69a0"; x.font = "26px Bahnschrift"; x.fillText("O grafo aparece aqui conforme você usa o programa.", 30, h / 2); }
  GR.raf = requestAnimationFrame(girarGrafo);
}
$("#gr-pulso").onclick = async () => {
  try {
    const r = await api("/api/grafo/pulso", {});
    const nomes = { faixa: "Faixa", dose: "Dose", portadora: "Portadora", tipo: "Tipo", tela: "Tela", voz: "Voz", ritmo: "Ritmo", tema: "Tema", estilo: "Estilo", padrao: "Padrão" };
    const rastroTxt = (v) => v.rastro.map((t) => t.aresta + " (peso " + t.peso + ")").join(" | ");
    const linhas = Object.entries(r).filter(([f]) => !f.startsWith("paisagem") && !f.startsWith("efeito")).map(([f, l]) =>
      `<div class="gr-s"><span>${esc(nomes[f] || f)}</span>${l.slice(0, 3).map((v, i) => `<b class="${v.score >= 0 ? "pos" : "neg"}" title="${esc(rastroTxt(v))}">${i ? "" : "→ "}${esc(v.valor)} <small>${v.score > 0 ? "+" : ""}${v.score}</small></b>`).join("")}</div>`);
    const extras = Object.entries(r).filter(([f]) => f.startsWith("paisagem") || f.startsWith("efeito")).map(([f, l]) => ({ f, s: l[0].score })).sort((a, b) => b.s - a.s);
    $("#gr-sug").innerHTML = (linhas.join("") || `<span class="dica">Sem experiência suficiente ainda.</span>`) +
      (extras.length ? `<div class="gr-s"><span>Camadas</span>${extras.slice(0, 4).map((e) => `<b class="${e.s >= 0 ? "pos" : "neg"}">${esc(e.f.split(":")[1])} <small>${e.s > 0 ? "+" : ""}${e.s.toFixed(2)}</small></b>`).join("")}</div>` : "") +
      `<p class="dica">Passe o mouse sobre um valor para ver o rastro: as arestas e os pesos que levaram a ele.</p>`;
  } catch (e) { toast(esc(e.message), "erro"); }
};

const NOMES_PRATICA = {general:"Geral",relax:"Relaxamento",focus:"Concentração",rest:"Descanso",visual:"Mandala estática",text:"Orientação textual",quiet:"Pausa silenciosa"};
let praticaImportando = false, praticaConsulta = 0;
function mostrarPraticas(data) {
  const box = $("#ap-praticas-result");
  box.replaceChildren();
  const add = (tag, text, parent = box) => {
    const el = document.createElement(tag); el.textContent = text; parent.append(el); return el;
  };
  if (!data) { add("p", "Nenhum histórico de prática importado."); return; }
  add("p", data.total + " avaliações na fotografia atual. Históricos anteriores não são somados.");
  for (const g of data.groups) {
    if (!g.methods.some(m => m.n)) continue;
    const section = add("div", "");
    add("h3", NOMES_PRATICA[g.goal], section);
    for (const m of g.methods) {
      const media = m.n ? (m.total / (3*m.n)).toFixed(2) + "/5" : "—";
      add("p", NOMES_PRATICA[m.method] + " · " + m.n + " avaliações · " + media + " · desconforto: " + m.low, section);
    }
    add("b", g.preferred.length ? "Preferência observada: " + g.preferred.map(m => NOMES_PRATICA[m]).join(" / ") : "Sem preferência calculada.", section);
  }
}
async function carregarPraticas() {
  const id = ++praticaConsulta;
  try {
    const data = await api("/api/grafo/praticas");
    if (id === praticaConsulta) mostrarPraticas(data);
  } catch (e) {
    if (id === praticaConsulta) $("#ap-praticas-result").textContent = "Não foi possível ler as preferências: " + e.message;
  }
}
$("#ap-praticas-importar").onclick = () => { if (!praticaImportando) $("#ap-praticas-file").click(); };
$("#ap-praticas-file").onchange = async () => {
  const input = $("#ap-praticas-file"), file = input.files[0]; input.value = "";
  if (!file || praticaImportando) return;
  praticaImportando = true; $("#ap-praticas-importar").disabled = true;
  try {
    if (file.size > 2 * 1024 * 1024) throw Error("Arquivo acima de 2 MiB.");
    const doc = JSON.parse((await file.text()).replace(/^\uFEFF/,""));
    if (!confirm("Guardar no grafo local somente o resumo deste histórico de preferências? Ele será a fotografia atual, sem somar as antigas. Não será enviado à internet nem usado para alterar sessões automaticamente.")) return;
    const data = await api("/api/grafo/praticas", doc);
    ++praticaConsulta; mostrarPraticas(data);
    toast(data.reutilizado ? "Histórico já conhecido; fotografia selecionada." : "Resumo incorporado ao grafo local.", "ok");
    carregarGrafo();
  } catch (e) { toast(esc(e.message), "erro"); }
  finally { praticaImportando = false; $("#ap-praticas-importar").disabled = false; }
};
AO_ENTRAR.aprendizado = async () => {
  carregarPraticas();
  carregarGrafo();
  const ap = await api("/api/aprendizado");
  $("#ap-sugerir").disabled = Boolean(ap.aviso || !ap.total);
  $("#ap-total").innerHTML = `${ap.aviso ? "—" : ap.total}<small>sessões avaliadas</small>`;
  if (ap.aviso) {
    $("#ap-sug").textContent = ap.aviso;
    $("#ap-media").textContent = "—";
    $("#ap-rankings").textContent = ap.aviso;
    return;
  }
  $("#ap-sug").textContent = ap.total ? "" : "Ainda não há avaliações para fundamentar uma sugestão.";
  $("#ap-media").innerHTML = `${ap.media ?? "–"}<small>pontuação média (0-100)</small>`;
  $("#ap-rankings").innerHTML = Object.entries(ap.por || {}).map(([c, lst]) => `<div class="painel"><h2>${NOMES_CAR[c] || c}</h2>${lst.slice(0, 6).map((x) =>
      `<div class="rank"><span>${esc(nomeValor(c, x.valor))}</span><div class="trilho"><div class="bar" style="width:${Math.max(4, x.pontos)}%"></div></div><span class="dica">${x.pontos} pts · ${x.n}x</span></div>`).join("")}</div>`).join("") ||
    `<div class="painel dica">Ainda sem notas. Entre em transe e avalie no final, ou clique em “Avaliar agora”.</div>`;
};
$("#ap-sugerir").onclick = async () => {
  const b = $("#ap-sugerir"), g = sessaoGeracao, rev = sessaoRevisao;
  if (b.disabled) return;
  b.disabled = true;
  let indisponivel = false;
  try {
    const r = await api("/api/sugestao", {});
    if (g !== sessaoGeracao || rev !== sessaoRevisao || PAGINA !== "aprendizado") return;
    const s = r.sugestao || {};
    if (r.aviso || !r.total || !Object.keys(s).length) {
      indisponivel = Boolean(r.aviso || !r.total);
      $("#ap-sug").textContent = r.aviso || "Não há sugestão disponível.";
      return;
    }
    if ("dose" in s) { S.frequencia.dose = s.dose; delete S.frequencia.etapas; }
    if ("camada" in s) S.visual.camada = s.camada;
    if ("voz" in s) S.voz.modelo = s.voz;
    if ("tema" in s) S.tema = s.tema;
    mudou("visual.camada"); mudou("frequencia.dose");
    $("#ap-sug").innerHTML = (r.explorando ? "🧭 Desta vez vou explorar algo novo.<br>" : "") + Object.entries(r.motivo || {}).map(([k,v]) => `${esc(NOMES_CAR[k] || k)}: <b>${esc(s[k])}</b> <span class="dica">(${esc(v)})</span>`).join("<br>") + ("tema" in s ? `<br>Para o tema, use ✨ Sessão Mágica com <b>${esc(s.tema)}</b>.` : "");
    toast("🔮 Sugestão aplicada na sessão atual", "ok");
  } catch(e) { toast(esc(e.message), "erro"); }
  finally { b.disabled = indisponivel; }
};
let AV = { nota: 4, sessao: null, enviando: false, pedido: null };
function controlesAvaliacao(bloquear) {
  for (const id of ["av-enviar", "av-fechar"]) $("#" + id).disabled = bloquear;
  for (const id of ["av-prof", "av-coment"]) $("#" + id).disabled = bloquear || Boolean(AV.pedido);
  $$("#av-estrelas button").forEach(b => b.disabled = bloquear || Boolean(AV.pedido));
}
function abrirAvaliacao(sessao = S) {
  if (!sessao || AV.sessao || AV.enviando) return false;
  AV.sessao = JSON.parse(JSON.stringify(sessao));
  window.HEMTutorial?.close(false);
  AV.nota = 4; AV.pedido = null;
  $("#av-enviar").textContent = "Enviar nota";
  $("#av-prof").value = "5"; $("#av-prof-v").textContent = "5";
  $("#av-coment").value = "";
  $("#av-sessao").textContent = AV.sessao.nome || "Sessão sem nome";
  $("#av-status").textContent = "";
  $("#av-estrelas").innerHTML = [1, 2, 3, 4, 5].map(n => `<button type="button" data-n="${n}" aria-label="Nota ${n} de 5">⭐</button>`).join("");
  const pinta = () => $$("#av-estrelas button").forEach(b => {
    b.classList.toggle("on", +b.dataset.n <= AV.nota);
    b.setAttribute("aria-pressed", String(+b.dataset.n === AV.nota));
  });
  $$("#av-estrelas button").forEach(b => b.onclick = () => {
    if (AV.enviando || AV.pedido) return;
    AV.nota = +b.dataset.n; pinta(); blip(500 + AV.nota * 90, .06, .03);
  });
  pinta(); controlesAvaliacao(false);
  $("#modal-avaliar").classList.add("on");
  return true;
}
function fecharAvaliacao() {
  if (AV.enviando) return false;
  AV.sessao = null; AV.pedido = null;
  $("#modal-avaliar").classList.remove("on");
  $("#av-coment").value = "";
  $("#av-status").textContent = "";
  return true;
}
$("#av-prof").oninput = e => $("#av-prof-v").textContent = e.target.value;
$("#av-fechar").onclick = () => {
  if (AV.pedido && !AV.enviando && !confirm("A avaliação pode já ter sido registrada. Fechar sem confirmar o resultado?")) return;
  fecharAvaliacao();
};
$("#av-enviar").onclick = async () => {
  if (!AV.sessao || AV.enviando) return false;
  AV.enviando = true;
  try {
    if (!AV.pedido) {
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      const id = Array.from(bytes, x => x.toString(16).padStart(2, "0")).join("");
      AV.pedido = { id_avaliacao: id, sessao: AV.sessao, nota: AV.nota,
                    profundidade: +$("#av-prof").value, comentario: $("#av-coment").value };
    }
    controlesAvaliacao(true);
    $("#av-status").textContent = "Registrando avaliação…";
    await api("/api/avaliar", AV.pedido);
  } catch (e) {
    $("#av-enviar").textContent = AV.pedido ? "Confirmar novamente" : "Enviar nota";
    $("#av-status").textContent = AV.pedido
      ? "Não foi possível confirmar a gravação: " + e.message + ". Confira o histórico ou confirme novamente o mesmo pedido."
      : "Não foi possível preparar a avaliação: " + e.message;
    return false;
  } finally {
    AV.enviando = false; controlesAvaliacao(false);
  }
  fecharAvaliacao();
  toast("🧠 Avaliação registrada.", "ok");
  if (PAGINA === "aprendizado") {
    Promise.resolve(AO_ENTRAR.aprendizado()).catch(e => toast(esc(e.message), "erro"));
  }
  return true;
};
$("#ap-avaliar").onclick = () => abrirAvaliacao(S);

// ------------------------------------------------------------------ PLAYER
const PL = { on: false, dados: null, modo: "vivo", ativo: null, job: null, modoJob: null, pendente: null, url: null, inicio: 0, w: 768, h: 432, run: 0, rev: 0, seek: 0, sessao: null, pos: 0 };
function playerVigente(run, rev) { return PL.on && PL.run === run && (rev === undefined || PL.rev === rev); }
function cancelarJobPlayer(id) { if (id) api("/api/job/cancelar", {id}).catch(() => {}); }
function liberarQuadroPlayer() {
  if (PL.url) { URL.revokeObjectURL(PL.url); PL.url = null; }
  $("#pl-img").removeAttribute("src");
}
function limparMidiaPlayer(el) { el.pause(); el.removeAttribute("src"); el.load(); }
function posicaoPlayer() {
  const el = PL.ativo === "cinema" ? $("#pl-video") : PL.ativo === "vivo" ? $("#pl-audio") : null;
  return el && Number.isFinite(el.currentTime) ? el.currentTime : PL.pos;
}
async function tocarPlayer(el, run, rev) {
  if (!playerVigente(run, rev)) return false;
  try {
    await el.play();
    if (!playerVigente(run, rev)) return false;
    if (!PL.inicio) PL.inicio = Date.now();
    $("#pl-carregando").style.display = "none";
    $("#pl-pausa").textContent = "⏸";
    return true;
  } catch (e) {
    if (!playerVigente(run, rev)) return false;
    $("#pl-carregando").style.display = "";
    $("#pl-msg").innerHTML = '<button class="bt neon grande" id="pl-comecar">▶ Começar</button>';
    $("#pl-comecar").onclick = () => tocarPlayer(el, run, rev);
    $("#pl-pausa").textContent = "▶";
    return false;
  }
}
async function abrirPlayer() {
  if (PL.on) return;
  window.HEMTutorial?.close(false);
  PREVIA.deactivate();
  cancelarTeste();
  const run = ++PL.run;
  PL.on = true; PL.inicio = 0; PL.dados = null; PL.ativo = null; PL.job = null; PL.modoJob = null; PL.pendente = null; PL.pos = 0;
  PL.sessao = JSON.parse(JSON.stringify(S));
  PL.w = 768; PL.h = 432; PL.seek++;
  carregarSensacoes().catch(() => {});
  $("#player").classList.add("on");
  $("#pl-carregando").style.display = ""; $("#pl-msg").textContent = "Preparando a voz e o som…";
  $("#pl-progresso i").style.width = "0%";
  $("#pl-video").style.display = "none"; $("#pl-img").style.display = ""; $("#pl-frase").style.opacity = 0;
  $("#pl-pausa").textContent = "▶";
  try { await document.documentElement.requestFullscreen(); } catch (e) {}
  if (!playerVigente(run)) return;
  seg($("#pl-modo"), PL.modo, trocarModo);
  try {
    const job = (await api("/api/player/preparar", {sessao: PL.sessao})).job;
    if (!playerVigente(run)) { cancelarJobPlayer(job); return; }
    PL.job = job;
    const dados = await esperarJob(job, (j) => {
      if (!playerVigente(run)) return;
      $("#pl-msg").textContent = j.msg || "preparando…";
      $("#pl-progresso i").style.width = Math.max(3, j.progresso * 100) + "%";
    }, () => playerVigente(run));
    if (!playerVigente(run)) return;
    PL.job = null; PL.dados = dados;
    $("#pl-audio").src = dados.audio;
    await trocarModo(PL.modo);
  } catch (e) {
    if (playerVigente(run)) { toast("Não consegui preparar: " + esc(e.message), "erro"); sairPlayer(false); }
  }
}
async function loopPlayer(run, rev) {
  // Dois pedidos em paralelo; ordem por sequência de pedido e geração de seek, não por tempo.
  const a = $("#pl-audio"), img = $("#pl-img"), dados = PL.dados;
  let seq = 0, ultimo = -1, lento = 0, seekAtual = PL.seek;
  const vivo = () => playerVigente(run, rev) && PL.ativo === "vivo";
  const trab = async () => {
    while (vivo()) {
      if (a.ended) { sairPlayer(); return; }
      if (a.paused) {
        fraseViva(a.currentTime || 0); tempoViva(a.currentTime || 0);
        await new Promise(r => setTimeout(r, 150)); continue;
      }
      if (seekAtual !== PL.seek) { seekAtual = PL.seek; ultimo = -1; }
      const pedido = ++seq, seek = PL.seek, t = (a.currentTime || 0) + 0.06, t0 = performance.now();
      try {
        const r = await fetch('/api/quadro.jpg?id='+encodeURIComponent(dados.previa)+'&t='+t.toFixed(3)+'&w='+PL.w+'&h='+PL.h+'&texto=0&q=80');
        if (!vivo()) return;
        if (r.ok) {
          const blob = await r.blob();
          if (!vivo()) return;
          if (seek === PL.seek && pedido > ultimo) {
            ultimo = pedido;
            const u = URL.createObjectURL(blob);
            if (PL.url) URL.revokeObjectURL(PL.url);
            PL.url = u; img.src = u;
          }
        }
      } catch (e) { await new Promise(r => setTimeout(r, 300)); }
      if (!vivo()) return;
      if (performance.now() - t0 > 160 && ++lento > 10 && PL.w > 640) { PL.w = 640; PL.h = 360; lento = 0; }
      fraseViva(a.currentTime || 0); tempoViva(a.currentTime || 0);
    }
  };
  await Promise.all([trab(), trab()]);
}
function fraseViva(t) {
  const segs = PL.dados?.segs || [], f = segs.find(s => s.ini <= t && t < s.ini + s.dur);
  const el = $("#pl-frase");
  if (PL.sessao?.visual?.texto_estilo === "off") { el.style.opacity = 0; return; }
  if (f) { if (el.dataset.t !== f.texto) { el.textContent = f.texto; el.dataset.t = f.texto; } el.style.opacity = 1; } else el.style.opacity = 0;
}
function tempoViva(t) {
  const d = PL.dados?.dur || 1;
  $("#pl-tempo").textContent = fmt(t) + " / " + fmt(d);
  $("#pl-barra i").style.width = Math.min(100, Math.max(0, t / d * 100)) + "%";
}
async function trocarModo(v) {
  if (!PL.on || !["vivo", "cinema"].includes(v)) return;
  if (!PL.dados) { PL.modo = v; return; }
  if (PL.ativo === v || PL.pendente === v) return;
  const run = PL.run, rev = ++PL.rev;
  const pos = posicaoPlayer(), a = $("#pl-audio"), vid = $("#pl-video");
  PL.pos = pos; PL.modo = v; PL.ativo = null; PL.pendente = v; PL.seek++;
  cancelarJobPlayer(PL.modoJob); PL.modoJob = null;
  a.pause(); limparMidiaPlayer(vid); vid.style.display = "none"; liberarQuadroPlayer();
  const vigente = () => playerVigente(run, rev);
  if (v === "cinema") {
    $("#pl-carregando").style.display = ""; $("#pl-msg").textContent = "Renderizando o modo cinema (vídeo 480p)…";
    try {
      const job = (await api("/api/exportar", {sessao: PL.sessao, tipo: "video", resolucao: "previa", fps: 24, qualidade: "boa", cache: true})).job;
      if (!vigente()) { cancelarJobPlayer(job); return; }
      PL.modoJob = job;
      const r = await esperarJob(job, j => {
        if (vigente()) $("#pl-msg").textContent = 'Modo cinema: '+Math.round(j.progresso*100)+'% — '+j.msg;
      }, vigente);
      if (!vigente()) return;
      PL.modoJob = null;
      $("#pl-img").style.display = "none"; vid.style.display = ""; $("#pl-frase").style.opacity = 0;
      vid.src = r.url; vid.currentTime = pos; PL.ativo = "cinema"; PL.pendente = null;
      await tocarPlayer(vid, run, rev);
      if (!vigente()) return;
      (function q() {
        if (vigente() && PL.ativo === "cinema") {
          tempoViva(vid.currentTime);
          if (vid.ended) sairPlayer(); else requestAnimationFrame(q);
        }
      })();
    } catch (e) {
      if (!vigente()) return;
      toast(esc(e.message), "erro");
      PL.modoJob = null; PL.ativo = null; PL.pendente = null;
      seg($("#pl-modo"), "vivo", trocarModo);
      await trocarModo("vivo");
    }
  } else {
    $("#pl-img").style.display = ""; $("#pl-carregando").style.display = "none";
    a.currentTime = pos; PL.ativo = "vivo"; PL.pendente = null;
    await tocarPlayer(a, run, rev);
    if (vigente()) loopPlayer(run, rev);
  }
}
function pausarPlayer() {
  if (!PL.on || !PL.ativo) return;
  const a = PL.ativo === "cinema" ? $("#pl-video") : $("#pl-audio");
  if (a.paused) tocarPlayer(a, PL.run, PL.rev);
  else { a.pause(); $("#pl-pausa").textContent = "▶"; }
}
function sairPlayer(avaliar = true) {
  if (!PL.on) return;
  const duracao = PL.inicio ? (Date.now() - PL.inicio) / 1000 : 0;
  const sessaoAvaliada = PL.sessao;
  PL.on = false; PL.run++; PL.rev++; PL.seek++; PL.ativo = null;
  limparMidiaPlayer($("#pl-audio")); limparMidiaPlayer($("#pl-video")); liberarQuadroPlayer();
  cancelarJobPlayer(PL.job); cancelarJobPlayer(PL.modoJob);
  PL.job = null; PL.modoJob = null; PL.pendente = null; PL.dados = null; PL.sessao = null; PL.inicio = 0;
  $("#player").classList.remove("on");
  if (PAGINA === "telas") PREVIA.activate();
  try { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); } catch (e) {}
  if (avaliar !== false && duracao > 45 && sessaoAvaliada) abrirAvaliacao(sessaoAvaliada);
}
$("#pl-sair").onclick = sairPlayer;
$("#pl-pausa").onclick = pausarPlayer;
$("#pl-tela").onclick = () => { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); };
$("#pl-barra").onclick = e => {
  if (!PL.on || !PL.ativo || !PL.dados) return;
  const r = e.currentTarget.getBoundingClientRect();
  if (!(r.width > 0)) return;
  const d = PL.dados.dur, f = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
  if (!Number.isFinite(d) || d <= 0 || !Number.isFinite(f)) return;
  PL.seek++;
  const el = PL.ativo === "cinema" ? $("#pl-video") : $("#pl-audio");
  el.currentTime = f * d; PL.pos = el.currentTime;
  if (PL.ativo === "vivo") { liberarQuadroPlayer(); fraseViva(el.currentTime); }
  tempoViva(el.currentTime);
};
$("#pl-audio").addEventListener("seeking", () => { PL.seek++; });
window.addEventListener("pagehide", () => { sairPlayer(false); PREVIA.deactivate(); });
$("#bt-transe").onclick = abrirPlayer;
$("#bt-transe2").onclick = abrirPlayer;

// ------------------------------------------------------------------ ESTUDIO DE AUDIO
const PRESETS_VOZ = {
  hipnotizador: { voz_tom_extra: -8, voz_graves: 5, voz_agudos: -2, voz_pan: 0, voz_8d: 0, voz_dupla: 0.1 },
  sussurro: { voz_tom_extra: -3, voz_graves: -2, voz_agudos: 3, voz_pan: -0.35, voz_8d: 0, voz_dupla: 0.35 },
  viagem: { voz_tom_extra: -5, voz_graves: 3, voz_agudos: 0, voz_pan: 0, voz_8d: 4, voz_dupla: 0.2 },
  limpo: { voz_tom_extra: 0, voz_graves: 0, voz_agudos: 0, voz_pan: 0, voz_8d: 0, voz_dupla: 0 },
};
AO_ENTRAR.estudio = async () => {
  S.mixer = Object.assign({}, CAT.mixer_padrao, S.mixer || {});
  await listarMusicas(); lerBinds();
};
async function listarMusicas() {
  try {
    const m = await api("/api/musicas");
    opcoes($("#sel-musica"), m.map((i) => ({ v: i.arquivo, t: `${i.nome} (${fmtMB(i.tamanho)})` })), "(sem música)");
    $("#sel-musica").value = S.mixer?.musica_arquivo || "";
    const it = m.find((i) => i.arquivo === S.mixer?.musica_arquivo);
    $("#es-musica-audio").src = it ? it.url : "";
  } catch (e) { }
}
$$("[data-preset-voz]").forEach((b) => b.onclick = () => { Object.assign(S.mixer, PRESETS_VOZ[b.dataset.presetVoz]); lerBinds(); mudou("mixer"); toast("🎚 Efeito de voz: " + b.textContent); });
$("#es-testar-voz").onclick = async () => {
  const b = $("#es-testar-voz"); b.disabled = true; b.textContent = "🔊 processando…";
  try { const r = await api("/api/voz/teste", { texto: "Deixe os seus olhos se fecharem... [pausa 1] e sinta a minha voz... envolvendo você... de um lado... e do outro.", voz: S.voz, mixer: S.mixer }); const a = $("#voz-audio"); a.src = r.url; await a.play(); }
  catch (e) { toast(esc(e.message), "erro"); }
  b.disabled = false; b.textContent = "🔊 Testar a voz com os efeitos";
};
$("#es-arquivo").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  if (f.size > 300e6) return toast("Arquivo grande demais (máx. 300 MB).", "erro");
  toast("🎵 Enviando " + esc(f.name) + "…");
  try {
    const r = await fetch("/api/musica/enviar?nome=" + encodeURIComponent(f.name), { method: "POST", body: f });
    const j = await r.json(); if (!r.ok) throw new Error(j.erro || "falhou");
    S.mixer.musica_arquivo = j.arquivo; mudou("mixer.musica_arquivo"); await listarMusicas();
    toast(`🎵 Música pronta: ${esc(f.name)} (${fmt(j.duracao)})`, "ok");
  } catch (er) { toast("Não consegui usar essa música: " + esc(er.message), "erro"); }
  e.target.value = "";
};
$("#sel-musica").addEventListener("change", listarMusicas);
function mostrarEspectrograma(id, url) {
  const img = $("#" + id);
  if (typeof url === "string" && url.trim()) {
    img.src = url;
    img.style.display = "";
  } else {
    img.removeAttribute("src");
    img.style.display = "none";
  }
}
$("#es-analisar").onclick = async () => {
  const b = $("#es-analisar"); b.disabled = true; $("#es-barra").style.display = "";
  try {
    const job = (await api("/api/audio/analisar", { sessao: S })).job;
    const r = await esperarJob(job, (j) => { $("#es-barra i").style.width = Math.max(3, j.progresso * 100) + "%"; $("#es-msg").textContent = j.msg; });
    desenharOnda(r);
    mostrarEspectrograma("es-espectro", r.espectrograma);
    const NM = { voz: "🗣 voz", batida_paisagem: "💊🌧 batida + paisagens", musica: "🎵 música", subliminar: "🤫 subliminar", total: "🎧 total" };
    $("#es-niveis").innerHTML = Object.entries(r.niveis).map(([k, v]) => `<div class="nivel"><b>${NM[k] || k}</b><span>${v.rms_db} dB</span> <span class="dica">RMS · pico ${v.pico_db} dB</span></div>`).join("");
    $("#es-audio").src = r.url; $("#es-audio").style.display = "";
    $("#es-msg").innerHTML = `Mixagem de <b>${fmt(r.duracao)}</b> analisada. A voz deve ficar uns 8 a 12 dB acima do fundo para ser entendida sem esforço.`;
    blip(880, .08, .04);
  } catch (e) { toast(esc(e.message), "erro"); $("#es-msg").textContent = e.message; }
  b.disabled = false; $("#es-barra").style.display = "none";
};
function desenharOnda(r) {
  const cv = $("#es-onda"), x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2, h = cv.height = 440;
  x.clearRect(0, 0, w, h);
  const cores = { total: "rgba(255,255,255,.35)", batida_paisagem: "#8b5cf6", musica: "#ffd166", subliminar: "#a3ff5c", voz: "#2ef2ff" };
  const ordem = ["total", "batida_paisagem", "musica", "subliminar", "voz"];
  for (const k of ordem) {
    const o = r.onda[k]; if (!o) continue;
    x.strokeStyle = cores[k]; x.lineWidth = k === "voz" ? 3 : 2; x.beginPath();
    o.forEach((v, i) => { const px = i / (o.length - 1) * w, py = h / 2 - v * h * 0.48; i ? x.lineTo(px, py) : x.moveTo(px, py); });
    o.forEach((v, i) => { const px = (o.length - 1 - i) / (o.length - 1) * w, py = h / 2 + o[o.length - 1 - i] * h * 0.48; x.lineTo(px, py); });
    x.stroke();
  }
  $("#es-legenda").innerHTML = ordem.filter((k) => r.onda[k]).map((k) => `<span style="color:${cores[k]}">■ ${k.replace("_", " + ")}</span>`).join(" &nbsp; ");
}

// ------------------------------------------------------------------ CLONAR E MELHORAR
const CL = { arquivo: null, analise: null, fmt: "mp3" };
["ini", "fim", "chiado", "vel", "graves", "agudos", "eco", "nivel", "fin", "fout"].forEach((k) => {
  const el = $("#cl-" + k); el.oninput = () => $("#cl-" + k + "-v").textContent = el.value;
});
AO_ENTRAR.clonar = async () => { seg($("#cl-fmt"), CL.fmt, (v) => CL.fmt = v); await listarImportados(); };
async function listarImportados(sel) {
  const L = await api("/api/importados");
  opcoes($("#cl-lista"), L.map((i) => ({ v: i.arquivo, t: `${i.nome} (${fmtMB(i.tamanho)})` })), "(escolha um áudio)");
  if (sel) $("#cl-lista").value = sel;
  CL.arquivo = $("#cl-lista").value || null;
  const it = L.find((i) => i.arquivo === CL.arquivo); $("#cl-ouvir").src = it ? it.url : "";
}
$("#cl-lista").onchange = () => listarImportados($("#cl-lista").value);
$("#cl-arquivo").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  if (f.size > 300e6) return toast("Arquivo grande demais (máx. 300 MB).", "erro");
  toast("📥 Enviando " + esc(f.name) + "…");
  try {
    const r = await fetch("/api/importar/enviar?nome=" + encodeURIComponent(f.name), { method: "POST", body: f });
    const j = await r.json(); if (!r.ok) throw new Error(j.erro || "falhou");
    await listarImportados(j.arquivo); toast(`📥 ${esc(f.name)} pronto (${fmt(j.duracao)})`, "ok");
    $("#cl-fim").max = Math.ceil(j.duracao || 7200); $("#cl-ini").max = Math.ceil(j.duracao || 600);
  } catch (er) { toast("Não consegui ler esse áudio: " + esc(er.message), "erro"); }
  e.target.value = "";
};
$("#cl-analisar").onclick = async () => {
  if (!CL.arquivo) return toast("Escolha ou envie um áudio primeiro.", "erro");
  const b = $("#cl-analisar"); b.disabled = true; $("#cl-barra").style.display = "";
  try {
    const job = (await api("/api/clonar/analisar", { arquivo: CL.arquivo })).job;
    const r = await esperarJob(job, (j) => { $("#cl-barra i").style.width = Math.max(3, j.progresso * 100) + "%"; $("#cl-msg").textContent = j.msg; });
    CL.analise = r; mostrarClone(r);
    $("#cl-msg").innerHTML = r.etapas.length ? `✅ Clonado: ${r.janelas_com_batida} de ${r.janelas} janelas tinham batida.` : "⚠️ Não achei batida binaural/isocrônica nesse áudio. Ainda dá para melhorar o arquivo.";
    $("#cl-fim").max = Math.ceil(r.duracao); $("#cl-ini").max = Math.ceil(r.duracao);
    confete();
  } catch (e) { toast(esc(e.message), "erro"); $("#cl-msg").textContent = e.message; }
  b.disabled = false; $("#cl-barra").style.display = "none";
};
function mostrarClone(r) {
  const tipoN = { binaural: "🎧 binaural", isocronico: "🔊 isocrônico", monaural: "〰 monaural", tom: "🎵 tom puro", nenhum: "— nenhum" };
  $("#cl-numeros").innerHTML = [[tipoN[r.tipo] || r.tipo, "tipo de batida"], [r.batida_media != null ? r.batida_media + " Hz" : "—", "batida média"],
    [r.portadora ? r.portadora + " Hz" : "—", "portadora"], [fmt(r.duracao), "duração"], [r.ruido.cor, "ruído de fundo"],
    [r.fala_provavel ? "🗣 sim" : "não", "tem fala?"], [r.rms_db + " dB", "nível RMS"], [r.pico_db + " dB", "pico"], [r.etapas.length, "etapas da dose"]]
    .map(([n, t]) => `<div class="numero" style="font-size:19px">${esc(n)}<small>${esc(t)}</small></div>`).join("");
  const cv = $("#cl-curva"), x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2, h = cv.height = 340;
  x.clearRect(0, 0, w, h);
  const mx = 45, Y = (v) => h - 24 - Math.log1p(v) / Math.log1p(mx) * (h - 40), X = (t) => 20 + t / r.duracao * (w - 40);
  for (const [a, b, c] of FAIXAS_COR) { x.fillStyle = c + "22"; x.fillRect(0, Y(b), w, Y(a) - Y(b)); }
  x.fillStyle = "#ffffff99"; for (const [t, b] of r.curva) { x.beginPath(); x.arc(X(t), Y(b), 4, 0, 7); x.fill(); }
  if (r.etapas.length) {
    const [xs, ys] = curvaLocal(r.etapas, r.duracao, 200);
    x.strokeStyle = "#ff3ec9"; x.lineWidth = 5; x.shadowBlur = 12; x.shadowColor = "#ff3ec9"; x.beginPath();
    ys.forEach((y, i) => { const px = X(xs[i]), py = Y(y); i ? x.lineTo(px, py) : x.moveTo(px, py); }); x.stroke(); x.shadowBlur = 0;
  }
  x.fillStyle = "#a7a3d6"; x.font = "20px Bahnschrift"; x.fillText("pontos = medido · linha = dose clonada", 24, 26);
  mostrarEspectrograma("cl-espectro", r.espectrograma);
  $("#cl-aplicar").disabled = $("#cl-nova").disabled = !r.etapas.length;
}
function aplicarClone() {
  const r = CL.analise; if (!r || !r.etapas.length) return;
  S.frequencia.etapas = r.etapas; S.frequencia.dose = "";
  if (["binaural", "isocronico", "monaural"].includes(r.tipo)) S.frequencia.tipo = r.tipo;
  if (r.portadora) S.frequencia.portadora = Math.round(r.portadora);
  if (["branco", "rosa", "marrom"].includes(r.ruido.cor)) { S.frequencia.paisagem = S.frequencia.paisagem || {}; S.frequencia.paisagem[r.ruido.cor] = Math.max(S.frequencia.paisagem[r.ruido.cor] || 0, 0.25); }
  ETAPAS = r.etapas.map((e) => [Math.round(e[0] * 100), e[1], e[2]]);
  mudou("frequencia.etapas"); lerBinds();
}
$("#cl-aplicar").onclick = () => { aplicarClone(); toast("💊 Dose clonada aplicada à sessão atual. Veja em Doses Binaurais.", "ok"); };
$("#cl-nova").onclick = async () => {
  if (SUJO && !confirm("Descartar as mudanças não salvas da sessão atual?")) return;
  const s = await api("/api/sessao/nova?nome=" + encodeURIComponent("Clone de " + (CL.arquivo || "").split("/").pop().replace(/\.[^.]+$/, "")));
  aplicarSessao(s, null, true); aplicarClone(); toast("✨ Sessão nova criada com a dose clonada", "ok"); ir("doses");
};
$("#cl-melhorar").onclick = async () => {
  if (!CL.arquivo) return toast("Escolha ou envie um áudio primeiro.", "erro");
  if ($("#cl-mono").checked && CL.analise?.tipo === "binaural" && !confirm("Mono apaga o efeito binaural. Continuar?")) return;
  const op = { inicio: +$("#cl-ini").value, fim: +$("#cl-fim").value, chiado: +$("#cl-chiado").value, velocidade: +$("#cl-vel").value,
    graves: +$("#cl-graves").value, agudos: +$("#cl-agudos").value, eco: +$("#cl-eco").value, nivel: +$("#cl-nivel").value,
    fade_in: +$("#cl-fin").value, fade_out: +$("#cl-fout").value, limitador: $("#cl-limit").checked, mono: $("#cl-mono").checked };
  const b = $("#cl-melhorar"); b.disabled = true;
  try {
    const job = (await api("/api/clonar/melhorar", { arquivo: CL.arquivo, op, formato: CL.fmt })).job;
    const r = await esperarJob(job, (j) => $("#cl-melhor-msg").textContent = `${Math.round(j.progresso * 100)}% — ${j.msg}`);
    $("#cl-melhor-msg").innerHTML = `✅ Salvo em <b>${esc(r.arquivo)}</b> (${fmtMB(r.tamanho)}, ${fmt(r.duracao)}). Também aparece em 🎬 Exportar.`;
    const a = $("#cl-melhor-audio"); a.src = r.url; a.style.display = ""; confete();
  } catch (e) { toast(esc(e.message), "erro"); $("#cl-melhor-msg").textContent = e.message; }
  b.disabled = false;
};

// ------------------------------------------------------------------ TESTE DE SENSIBILIDADE (teclas fixas, revisão 15/11)
// Mão esquerda A S D F = ajuda · mão direita J K L Ç = atrapalha · Enter = nada mudou
// Grau = tempo segurando (toque 3, 1 s ~6, 2 s+ 10) · 1..5 = nota do trecho · ⌫ desfaz · Espaço pausa
const SB = { dados: null, marcas: [], notas: {}, sensacoes: null, on: false, url: null, segurando: {}, ultimaNota: -1, pedindo: -1 };
const cicloSB = criarCicloSensibilidade();
let sbJob = null;
function soltarTeclasTeste() {
  for (const [tipo, s] of Object.entries(SB.segurando)) {
    cancelAnimationFrame(s.raf); acender(tipo, false);
  }
  SB.segurando = {}; mostrarForca(0);
}
function pararMidiaTeste() {
  SB.on = false;
  const a = $("#sb-audio"); a.pause(); a.removeAttribute("src"); a.load();
  if (SB.url) { URL.revokeObjectURL(SB.url); SB.url = null; }
  $("#sb-img").removeAttribute("src");
  $("#sb-nota").classList.remove("on");
  soltarTeclasTeste();
}
function cancelarJobTeste(id) {
  if (id) api("/api/job/cancelar", {id}).catch(() => {});
}
function cancelarTeste() {
  if (cicloSB.estado() === "idle") { soltarTeclasTeste(); return; }
  cicloSB.cancelar(); cancelarJobTeste(sbJob); sbJob = null;
  pararMidiaTeste(); SB.dados = null;
  $("#sb-preparar").disabled = false; $("#sb-fim").disabled = false;
  $("#sb-barra").style.display = "none";
  $("#sb-palco").style.display = "none";
  $("#sb-inicio").style.display = "";
  $("#sb-msg").textContent = "Teste interrompido. Nenhuma nova análise solicitada.";
}
window.addEventListener("blur", soltarTeclasTeste);
window.addEventListener("pagehide", cancelarTeste);
let COR_SENS = {};
const TECLA_SENS = {};   // "a" -> "relaxei"
function grauPorSegurar(s) { return Math.max(1, Math.min(10, Math.round(3 + s * 3.5))); }
async function carregarSensacoes() {
  if (SB.sensacoes) return;
  SB.sensacoes = await api("/api/sensibilidade/sensacoes");
  for (const [k, v] of Object.entries(SB.sensacoes)) {
    COR_SENS[k] = v.cor || "#a7a3d6";
    if (v.tecla && v.tecla.length === 1) TECLA_SENS[v.tecla.toLowerCase()] = k;
  }
  TECLA_SENS[";"] = TECLA_SENS["ç"];   // teclado americano: a tecla do Ç é o ;
}
function desenharTeclado(alvo) {
  const lado = (pos) => Object.entries(SB.sensacoes).filter(([, v]) => v.tecla && v.tecla.length === 1 && (pos ? v.peso > 0 : v.peso < 0));
  const tecla = ([k, v]) => `<div class="sb-tecla ${v.peso > 0 ? "bom" : "ruim"}" data-k="${k}" style="--c:${v.cor}"><kbd>${v.tecla}</kbd><span class="em">${v.icone}</span><b>${esc(v.nome)}</b><small>${esc(v.dimensao)}</small><i class="sb-anel"></i></div>`;
  $(alvo).innerHTML = `<div class="sb-mao"><span class="dica">mão esquerda · ajuda</span><div class="sb-linha-t">${lado(true).map(tecla).join("")}</div></div>
    <div class="sb-mao"><span class="dica">mão direita · atrapalha</span><div class="sb-linha-t">${lado(false).map(tecla).join("")}</div></div>`;
}
AO_ENTRAR.sensib = async () => {
  await carregarSensacoes();
  desenharTeclado("#sb-teclado"); desenharTeclado("#sb-teclado2");
  if (!SB.on) { const pf = await api("/api/sensibilidade/perfil"); if (pf && pf.preferencias) mostrarPerfil(pf, true); }
};
function acender(k, on, grau) {
  $$(`.sb-tecla[data-k="${k}"]`).forEach((el) => { el.classList.toggle("ativa", on); if (grau) el.style.setProperty("--g", grau / 10); });
}
function mostrarForca(grau, cor) {
  for (const [b, v] of [["#sb-forca", "#sb-forca-v"], ["#sb-forca2", "#sb-forca2-v"]]) {
    const el = $(b); if (!el) continue; el.style.width = grau * 10 + "%"; el.style.background = cor || ""; $(v).textContent = grau ? grau + "/10" : "—";
  }
}
function tempoTeste() { return $("#sb-audio").currentTime || 0; }
function trechoEm(t) { return SB.dados ? Math.min(SB.dados.segs.length - 1, Math.floor(t / SB.dados.duracao_trecho)) : 0; }
function marcar(tipo, grau, t) {
  if (!SB.on) return;
  SB.marcas.push({ t, tipo, grau });
  blip(tipo === "neutro" ? 440 : 500 + grau * 60, .06, .04);
  const s = SB.sensacoes[tipo], f = $("#sb-flash");
  f.innerHTML = `<span style="color:${s.cor}">${s.icone}</span> ${esc(s.nome)}${tipo === "neutro" ? "" : " · " + grau}`; f.classList.remove("on"); void f.offsetWidth; f.classList.add("on");
  desenharMarcas();
}
function darNota(n) {
  if (!SB.on) return;
  const t = tempoTeste(), k = trechoEm(t), dentro = t - k * SB.dados.duracao_trecho;
  const alvo = SB.pedindo >= 0 ? SB.pedindo : (dentro < 5 && k > 0 ? k - 1 : k);   // começo do trecho: a nota vale para o anterior
  SB.notas[alvo] = n; SB.pedindo = -1; $("#sb-nota").classList.remove("on");
  blip(380 + n * 90, .08, .04);
  const f = $("#sb-flash"); f.innerHTML = `nota ${n} · trecho ${alvo + 1}`; f.classList.remove("on"); void f.offsetWidth; f.classList.add("on");
  desenharMarcas();
}
function desenharMarcas() {
  const L = SB.marcas.map((m, i) => ({ ...m, i })).reverse();
  const notas = Object.entries(SB.notas).map(([k, n]) => `<span class="chip">trecho ${+k + 1}: nota ${n}</span>`).join("");
  $("#sb-marcas").innerHTML = (notas ? `<div class="linha" style="gap:6px">${notas}</div>` : "") + (L.map((m) => `<div class="saida"><span style="color:${COR_SENS[m.tipo]}">${SB.sensacoes[m.tipo].icone}</span><span class="n">${esc(SB.sensacoes[m.tipo].nome)}${m.tipo === "neutro" ? "" : " · grau " + m.grau}</span><span class="dica">${fmt(m.t)} · trecho ${trechoEm(Math.max(0, m.t - 2)) + 1}</span><button class="bt mini perigo" data-apaga="${m.i}">✖</button></div>`).join("") || `<span class="dica">Nenhuma tecla ainda.</span>`);
  desenharLinha();
}
$("#sb-marcas").addEventListener("click", (e) => { const b = e.target.closest("[data-apaga]"); if (b) { SB.marcas.splice(+b.dataset.apaga, 1); desenharMarcas(); } });
function desenharLinha() {
  const cv = $("#sb-linha"); if (!cv || !SB.dados) return;
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2, h = cv.height = 180, d = SB.dados.dur;
  x.clearRect(0, 0, w, h);
  for (const g of SB.dados.segs) {
    x.fillStyle = g.grupo === "visual" ? "rgba(255,62,201,.18)" : g.grupo === "referencia" ? "rgba(255,255,255,.08)" : "rgba(46,242,255,.16)";
    x.fillRect(g.ini / d * w + 1, 60, g.dur / d * w - 2, 70);
    x.fillStyle = "#a7a3d6"; x.font = "20px Bahnschrift"; x.fillText(String(g.i + 1), g.ini / d * w + 6, 82);
    const n = SB.notas[g.i];
    if (n) { x.fillStyle = ["", "#ef4444", "#fb923c", "#a7a3d6", "#34d399", "#2ef2ff"][n]; x.fillRect(g.ini / d * w + 1, 134, g.dur / d * w - 2, 10); x.font = "bold 20px Bahnschrift"; x.fillText("nota " + n, g.ini / d * w + 6, 170); }
  }
  for (const m of SB.marcas) { x.fillStyle = COR_SENS[m.tipo]; x.beginPath(); x.arc(m.t / d * w, 30, 4 + m.grau * 1.6, 0, 7); x.fill(); }
  const t = tempoTeste();
  x.fillStyle = "#fff"; x.fillRect(t / d * w - 2, 50, 4, 90);
}
$("#sb-linha").onclick = (e) => { if (!SB.dados) return; const r = e.currentTarget.getBoundingClientRect(); $("#sb-audio").currentTime = (e.clientX - r.left) / r.width * SB.dados.dur; };
$("#sb-preparar").onclick = async () => {
  window.HEMTutorial?.close(false);
  if (PL.on) { toast("Encerre a sessão principal antes de iniciar o teste.", "erro"); return; }
  const id = cicloSB.iniciar(); if (id === null) return;
  const b = $("#sb-preparar"); b.disabled = true; $("#sb-barra").style.display = "";
  const incluirPulso = $("#sb-pulso").checked;
  try {
    const job = (await api("/api/sensibilidade/preparar", {incluir_pulso: incluirPulso})).job;
    if (!cicloSB.vigente(id)) { cancelarJobTeste(job); return; }
    sbJob = job;
    const dados = await esperarJob(job, (j) => {
      if (!cicloSB.vigente(id)) return;
      $("#sb-barra i").style.width = Math.max(4, j.progresso * 100) + "%";
      $("#sb-msg").textContent = j.msg;
    });
    if (!cicloSB.ativar(id)) return;
    sbJob = null; SB.dados = dados; SB.incluirPulso = incluirPulso;
    SB.marcas = []; SB.notas = {}; SB.on = true; SB.ultimaNota = -1; SB.pedindo = -1;
    $("#sb-inicio").style.display = "none"; $("#sb-palco").style.display = ""; $("#sb-resultado").style.display = "none";
    $("#sb-pausa").textContent = "⏸ pausar";
    const a = $("#sb-audio"); a.src = dados.audio;
    try { await a.play(); } catch (e) {
      if (cicloSB.vigente(id)) { $("#sb-pausa").textContent = "▶ continuar"; toast("Clique em ▶ para começar", ""); }
    }
    if (!cicloSB.vigente(id)) return;
    desenharMarcas(); loopTeste(id);
  } catch (e) {
    if (cicloSB.vigente(id)) { cancelarTeste(); toast(esc(e.message), "erro"); }
  } finally {
    if (cicloSB.vigente(id)) { $("#sb-barra").style.display = "none"; }
  }
};
function pausarTeste() {
  if (!SB.on || cicloSB.estado() !== "active") return;
  const a = $("#sb-audio"), id = cicloSB.id();
  if (a.paused) {
    a.play().then(() => { if (cicloSB.vigente(id)) $("#sb-pausa").textContent = "⏸ pausar"; })
      .catch(() => { if (cicloSB.vigente(id)) toast("Não foi possível reproduzir o áudio.", "erro"); });
  } else { a.pause(); $("#sb-pausa").textContent = "▶ continuar"; }
}
$("#sb-pausa").onclick = pausarTeste;
$("#sb-cancelar").onclick = cancelarTeste;
$("#sb-cancelar-preparo").onclick = cancelarTeste;
async function loopTeste(id) {
  const a = $("#sb-audio"), img = $("#sb-img");
  while (cicloSB.vigente(id) && SB.on && PAGINA === "sensib") {
    const t = a.currentTime || 0, k = trechoEm(t), dentro = t - k * SB.dados.duracao_trecho;
    try {
      const r = await fetch(`/api/sensibilidade/quadro.jpg?id=${SB.dados.id}&t=${t.toFixed(2)}&w=768&h=432`);
      if (!cicloSB.vigente(id) || !SB.on) return;
      if (r.ok) {
        const blob = await r.blob();
        if (!cicloSB.vigente(id) || !SB.on) return;
        const u = URL.createObjectURL(blob); img.src = u;
        if (SB.url) URL.revokeObjectURL(SB.url); SB.url = u;
      }
    } catch (e) { await new Promise((r) => setTimeout(r, 300)); }
    if (!cicloSB.vigente(id) || !SB.on) return;
    const rot = $("#sb-cego").checked ? "" : " · " + (SB.dados.rotulos ? SB.dados.rotulos[k] : "");
    $("#sb-trecho").textContent = `trecho ${k + 1} de ${SB.dados.segs.length}${rot}`;
    $("#sb-tempo").textContent = fmt(t) + " / " + fmt(SB.dados.dur);
    if ($("#sb-pedir-nota").checked) {
      const alvo = dentro > SB.dados.duracao_trecho - 4 ? k : (dentro < 1.5 && k > 0 ? k - 1 : -1);
      if (alvo >= 0 && SB.notas[alvo] === undefined) {
        if (SB.pedindo !== alvo) { SB.pedindo = alvo; $("#sb-nota-n").textContent = alvo + 1; $("#sb-nota").classList.add("on"); }
      } else if (SB.pedindo >= 0) { SB.pedindo = -1; $("#sb-nota").classList.remove("on"); }
    }
    desenharLinha();
    if (a.ended) { analisarTeste(); break; }
    if (a.paused) await new Promise((r) => setTimeout(r, 150));
  }
}
// teclado: funciona no teste e também ANTES (treino, sem gravar)
document.addEventListener("keydown", (e) => {
  if (PAGINA !== "sensib" || e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.ctrlKey || e.metaKey || e.altKey) return;
  const tecla = e.key.toLowerCase(), tipo = TECLA_SENS[tecla];
  if (tipo) {
    e.preventDefault();
    if (e.repeat || SB.segurando[tipo]) return;
    SB.segurando[tipo] = { ini: performance.now(), t: SB.on ? tempoTeste() : 0 };
    acender(tipo, true, 3);
    const passo = () => {
      const s = SB.segurando[tipo]; if (!s) return;
      const g = grauPorSegurar((performance.now() - s.ini) / 1000); acender(tipo, true, g); mostrarForca(g, COR_SENS[tipo]);
      s.raf = requestAnimationFrame(passo);
    };
    passo(); return;
  }
  if (e.key === "Enter") { e.preventDefault(); acender("neutro", true); if (SB.on) marcar("neutro", 3, tempoTeste()); else blip(440, .06, .04); setTimeout(() => acender("neutro", false), 200); return; }
  if (/^[1-5]$/.test(e.key)) { e.preventDefault(); if (SB.on) darNota(+e.key); else blip(380 + e.key * 90, .08, .04); return; }
  if (e.key === "Backspace" && SB.on) { e.preventDefault(); SB.marcas.pop(); desenharMarcas(); return; }
  if (e.key === " " && SB.on) { e.preventDefault(); pausarTeste(); }
});
document.addEventListener("keyup", (e) => {
  const tipo = TECLA_SENS[e.key.toLowerCase()], s = tipo && SB.segurando[tipo];
  if (!s) return;
  cancelAnimationFrame(s.raf); delete SB.segurando[tipo];
  const g = grauPorSegurar((performance.now() - s.ini) / 1000);
  acender(tipo, false); mostrarForca(g, COR_SENS[tipo]);
  if (SB.on) marcar(tipo, g, s.t); else blip(500 + g * 60, .06, .04);
});
$("#sb-fim").onclick = () => analisarTeste();
async function analisarTeste() {
  const id = cicloSB.id();
  if (!SB.dados || !cicloSB.analisar(id)) return;
  const payload = { id: SB.dados.id, marcas: SB.marcas.slice(), notas: {...SB.notas}, incluir_pulso: SB.incluirPulso };
  pararMidiaTeste();
  $("#sb-fim").disabled = true;
  $("#sb-palco").style.display = "none"; $("#sb-inicio").style.display = "";
  $("#sb-msg").textContent = "Analisando respostas…";
  try {
    const pf = await api("/api/sensibilidade/analisar", payload);
    if (cicloSB.vigente(id)) { mostrarPerfil(pf, false); confete(); }
  } catch (e) { if (cicloSB.vigente(id)) toast(esc(e.message), "erro"); }
  finally {
    if (cicloSB.finalizar(id)) { $("#sb-fim").disabled = false; SB.dados = null; $("#sb-preparar").disabled = false; $("#sb-msg").textContent = ""; }
  }
}
const NOME_FATOR = { faixa: "Faixa da batida", portadora: "Portadora", tipo: "Tipo de batida", ruido: "Ruído", paisagem: "Paisagem", volume: "Volume", visual: "Tela / efeito" };
function mostrarPerfil(pf, antigo) {
  const R = $("#sb-resultado"); R.style.display = "";
  const mx = Math.max(1, ...pf.trechos.map((t) => Math.max(t.positivo, t.negativo)));
  const apr = Object.values(pf.aprendido || {}).sort((a, b) => (a.fator > b.fator ? 1 : a.fator < b.fator ? -1 : b.score - a.score));
  const smx = Math.max(0.5, ...apr.map((a) => Math.abs(a.score)));
  R.innerHTML = `<h2>🧠 ${antigo ? "Seu perfil" : "Seu perfil de sensibilidade"} <span class="dica">${esc((pf.data || "").replace("T", " "))} · ${pf.total_marcas} teclas${pf.total_notas !== undefined ? " · " + pf.total_notas + " notas" : ""}</span></h2>
    <ul>${(pf.resumo || []).map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
    ${apr.length ? `<h3>📊 Variáveis aprendidas <span class="dica">(juntam todos os testes e as teclas apertadas durante as sessões)</span></h3>
    <div class="sb-vars">${apr.map((a) => `<div class="sb-var"><span>${esc(NOME_FATOR[a.fator] || a.fator)}</span><b>${esc(String(a.valor))}</b>
      <div class="sb-eixo"><i class="${a.score >= 0 ? "pos" : "neg"}" style="width:${Math.abs(a.score) / smx * 50}%"></i></div>
      <span class="dica">${a.score > 0 ? "+" : ""}${a.score.toFixed(2)} · ${a.evidencias} evid. · ${a.testes} ${a.testes > 1 ? "vezes" : "vez"}</span></div>`).join("")}</div>` : ""}
    <h3>Trecho a trecho</h3>
    <div class="col">${pf.trechos.map((t, i) => `<div class="rank" style="grid-template-columns:minmax(180px,1.4fr) 1fr 1fr 60px 70px">
      <span>${i + 1}. ${esc(t.rotulo)}</span>
      <div class="trilho"><div class="bar" style="width:${t.positivo / mx * 100}%;background:#34d399"></div></div>
      <div class="trilho"><div class="bar" style="width:${t.negativo / mx * 100}%;background:#f87171"></div></div>
      <span class="dica">${t.nota ? "nota " + t.nota : ""}</span>
      <span class="dica">${t.respondido === false || (!t.marcas.length && !t.nota) ? "—" : (t.saldo > 0 ? "+" : "") + t.saldo}</span></div>`).join("")}</div>
    <p class="dica">Verde = ajudou (A S D F e notas 4–5). Vermelho = atrapalhou (J K L Ç e notas 1–2). “—” = trecho sem resposta (não conta).</p>
    <div class="linha"><button class="bt neon" id="sb-aplicar">✨ Aplicar na sessão atual</button><button class="bt" id="sb-magica">✨ Criar Sessão Mágica com este perfil</button><button class="bt" id="sb-refazer">🔁 Fazer de novo (o aprendizado soma)</button></div>`;
  $("#sb-aplicar").onclick = async () => {
    try { const r = await api("/api/sensibilidade/aplicar", { sessao: S }); aplicarSessao(r.sessao, ARQ, true); toast("✨ Perfil aplicado: " + esc(r.mudou.join(", ")), "ok"); }
    catch (e) { toast(esc(e.message), "erro"); }
  };
  $("#sb-magica").onclick = () => { $("#mg-perfil").checked = true; ir("magica"); toast("Escolha o tema e clique em Criar: o perfil entra junto."); };
  $("#sb-refazer").onclick = () => { R.style.display = "none"; $("#sb-inicio").scrollIntoView(); };
}


// --- feedback AO VIVO durante a sessão (mesmas teclas do teste de sensibilidade) - revisão 15/11
const PLF = { seg: {}, n: 0 };
function tempoPlayer() { const v = $("#pl-video"); return (v.style.display !== "none" && !v.paused ? v : $("#pl-audio")).currentTime || 0; }
document.addEventListener("keydown", (e) => {
  if (!$("#player").classList.contains("on") || e.ctrlKey || e.metaKey || e.altKey) return;
  const tipo = TECLA_SENS[e.key.toLowerCase()];
  if (!tipo || e.repeat || PLF.seg[tipo]) return;
  e.preventDefault();
  PLF.seg[tipo] = { ini: performance.now(), t: tempoPlayer() };
});
document.addEventListener("keyup", async (e) => {
  const tipo = TECLA_SENS[e.key.toLowerCase()], s = tipo && PLF.seg[tipo];
  if (!s || !$("#player").classList.contains("on")) return;
  delete PLF.seg[tipo];
  const grau = grauPorSegurar((performance.now() - s.ini) / 1000), sens = SB.sensacoes[tipo];
  const f = $("#pl-feedback"); f.innerHTML = `<span style="color:${sens.cor}">${sens.icone}</span> ${esc(sens.nome)} · ${grau}`; f.classList.remove("on"); void f.offsetWidth; f.classList.add("on");
  try { await api("/api/sensibilidade/marcar_sessao", { sessao: S, t: s.t, tipo, grau }); PLF.n++; $("#pl-fb-n").textContent = PLF.n; } catch (err) { }
});

// ------------------------------------------------------------------ mapa da sessao (painel)
function desenharMapa() {
  const cv = $("#mapa-sessao"); if (!cv || !S) return;
  const nPais = Object.values(S.frequencia.paisagem || {}).filter((v) => v > 0).length;
  const x = cv.getContext("2d"), w = cv.width = cv.clientWidth * 2 || 1800, h = cv.height = 270 + nPais * 30, dur = duracao();
  cv.style.height = (h / 2) + "px";
  x.clearRect(0, 0, w, h);
  const voz = S.voz || {}, ppm = (voz.velocidade || 110) - 7, extra = voz.ativa ? +voz.pausa_entre_frases || 0 : 0;
  let t = 0, fala = 0, palavras = 0;
  const X = (s) => 20 + s / dur * (w - 40);
  for (const f of S.frases || []) {
    const fl = voz.ativa ? estimarFala(f.texto, ppm) + 0.4 : 0;
    const d = Math.max(+f.segundos || 0, fl);
    for (let r = 0; r < Math.max(1, +f.repeticoes || 1); r++) {
      const g = x.createLinearGradient(X(t), 0, X(t + d), 0); g.addColorStop(0, "#2ef2ff"); g.addColorStop(1, "#8b5cf6");
      x.fillStyle = g; x.fillRect(X(t), 150, Math.max(2, X(t + d) - X(t) - 2), 60);
      fala += fl; t += d + (+f.pausa || 0) + extra;
    }
    palavras += String(f.texto).replace(/\[[^\]]*\]/g, " ").split(/\s+/).filter(Boolean).length;
  }
  const [xs, ys] = curvaLocal(etapasAtuais(), dur, 200);
  // revisao 15/11: escala pela propria curva (antes 0-45 Hz fixa: descer de 10 para 5 parecia reto)
  const lo = Math.max(0, Math.min(...ys) - 1), hi = Math.max(...ys) + 1;
  x.strokeStyle = "#ff3ec9"; x.lineWidth = 4; x.shadowBlur = 12; x.shadowColor = "#ff3ec9"; x.beginPath();
  ys.forEach((y, i) => { const px = X(xs[i]), py = 118 - (y - lo) / (hi - lo) * 80; i ? x.lineTo(px, py) : x.moveTo(px, py); }); x.stroke(); x.shadowBlur = 0;
  const pais = Object.entries(S.frequencia.paisagem || {}).filter(([, v]) => v > 0);
  const nomeP = (k) => (CAT.paisagens.find((c) => c.id === k) || { nome: k, icone: "" });
  pais.forEach(([k, v], i) => { x.fillStyle = `hsla(${200 + i * 40},80%,60%,${0.18 + v * 0.6})`; x.fillRect(20, 228 + i * 30, w - 40, 24);
    x.fillStyle = "#fff"; x.font = "22px Bahnschrift"; const comIc = window.hlCanvasIcone && hlCanvasIcone(x, nomeP(k).icone, 30, 229 + i * 30, 20);
    x.fillStyle = "#fff"; x.fillText(`${comIc ? "" : nomeP(k).icone + " "}${nomeP(k).nome} · ${Math.round(v * 100)}%`, comIc ? 58 : 30, 247 + i * 30); });
  if (!(S.frases || []).length) { x.fillStyle = "#ffd166"; x.font = "26px Bahnschrift"; x.fillText("Sessão sem frases ainda: o mapa aparece quando houver roteiro.", 60, 190); }
  x.fillStyle = "#a7a3d6"; x.font = "22px Bahnschrift";
  for (let k = 0; k <= 6; k++) x.fillText(fmt(dur * k / 6), X(dur * k / 6) - 18, h - 6);
  x.fillText("batida (Hz)", 24, 24); x.fillText("falas", 24, 144);
  const silencio = Math.max(0, dur - fala);
  $("#mapa-info").textContent = `${(S.frases || []).length} frases · ${pais.length} camadas de som`;
  $("#mapa-numeros").innerHTML = [[palavras, "palavras faladas"], [fmt(fala), "tempo de fala"], [fmt(silencio), "silêncio para aprofundar"],
    // revisao 15/11: dose que desce e volta (10 -> 5 -> 10) aparecia como "10 -> 10"
    (() => { const ini = ys[0], fim = ys[ys.length - 1], fundo = Math.min(...ys);
      return fundo < Math.min(ini, fim) - 0.2
        ? [`${ini.toFixed(1)} → ${fundo.toFixed(1)} → ${fim.toFixed(1)} Hz`, "batida início → mais fundo → fim"]
        : [`${ini.toFixed(1)} → ${fim.toFixed(1)} Hz`, "batida início → fim"]; })()].map(([n, t]) => `<div class="numero" style="font-size:22px">${esc(n)}<small>${esc(t)}</small></div>`).join("");
}
const _painelAntigo = AO_ENTRAR.painel;
AO_ENTRAR.painel = async () => { desenharMapa(); await _painelAntigo(); };

// ------------------------------------------------------------------ uma previa de som por vez
const NOMES_AUDIO = { "voz-audio": "🗣 teste da voz", "dose-audio": "💊 prévia da dose", "pais-audio": "🌧 prévia das paisagens",
  "es-audio": "🎚 mixagem analisada", "es-musica-audio": "🎵 sua música", "cl-ouvir": "🧬 áudio importado", "cl-melhor-audio": "✨ versão melhorada" };
let TOCANDO = null;
document.addEventListener("play", (e) => {
  const el = e.target;
  if (!(el instanceof HTMLMediaElement)) return;
  const principal = ["pl-audio", "pl-video", "sb-audio"].includes(el.id);
  if (principal) {
    for (const o of $$("audio, video")) if (o !== el && !["pl-audio", "pl-video", "sb-audio"].includes(o.id) && !o.paused) o.pause();
    return;
  }
  if (PL.on || SB.on) { el.pause(); return; }
  for (const o of $$("audio, video")) if (o !== el && !["pl-audio", "pl-video", "sb-audio"].includes(o.id) && !o.paused) o.pause();
  TOCANDO = el;
  $("#tocando-nome").textContent = NOMES_AUDIO[el.id] || "🔊 prévia";
  $("#tocando").style.display = "";
}, true);
["pause", "ended"].forEach((ev) => document.addEventListener(ev, (e) => {
  if (e.target === TOCANDO && TOCANDO.paused) $("#tocando").style.display = "none";
}, true));
$("#tocando-parar").onclick = () => { if (TOCANDO) { TOCANDO.pause(); TOCANDO.currentTime = 0; } $("#tocando").style.display = "none"; };

// ------------------------------------------------------------------ guias de simetria no desenho
function desenharGuias() {
  const g = $("#guias-desenho"); if (!g) return;
  const x = g.getContext("2d"), n = +$("#ds-sim").value;
  x.clearRect(0, 0, 900, 900);
  if (!$("#ds-guias").checked) return;
  x.strokeStyle = "rgba(160,150,255,.22)"; x.lineWidth = 1.5; x.setLineDash([6, 8]);
  for (let k = 0; k < n; k++) { const a = k * 2 * Math.PI / n; x.beginPath(); x.moveTo(450, 450); x.lineTo(450 + Math.cos(a) * 640, 450 + Math.sin(a) * 640); x.stroke(); }
}
$("#ds-sim").addEventListener("input", desenharGuias);
$("#ds-guias").addEventListener("change", desenharGuias);
desenharGuias();

// ------------------------------------------------------------------ botoes de arquivo no estilo do app
for (const inp of $$('input[type=file]')) {
  inp.style.display = "none";
  const b = document.createElement("button"); b.className = "bt"; b.type = "button"; b.textContent = "📂 Escolher arquivo de áudio…";
  const nome = document.createElement("span"); nome.className = "dica"; nome.textContent = "nenhum arquivo escolhido";
  const box = document.createElement("div"); box.className = "linha"; box.append(b, nome);
  inp.after(box); b.onclick = () => inp.click();
  inp.addEventListener("change", () => { nome.textContent = inp.files[0] ? inp.files[0].name : "nenhum arquivo escolhido"; });
}

// ------------------------------------------------------------------ inicio
async function atualizarStatus() {
  try {
    STATUS = await api("/api/status");
    $("#st-voz").textContent = "🗣 " + (STATUS.tem_voz ? STATUS.voz.replace("OneCore: ", "") : "sem voz");
    $("#st-disco").textContent = `💽 ${STATUS.livre_programa_gb} GB livres · ${STATUS.nucleos} núcleos`;
  } catch (e) { }
}
setInterval(() => fetch("/api/ping").then(() => motorCaiu(false)).catch(() => motorCaiu(true)), 5000);
// revisao 15/11: no programa de Windows (janela nativa) o aviso "sair do site?" travava o
// fechar no X. O rascunho ja fica guardado sozinho e volta ao abrir; so avisa no navegador.
window.addEventListener("beforeunload", gravarRascunhoAgora);
window.addEventListener("pagehide", gravarRascunhoAgora);
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") gravarRascunhoAgora(); });

(async function iniciar() {
  const t0abertura = performance.now();
  const fecharAbertura = () => setTimeout(() => { const ab = $("#abertura"); if (ab) { ab.classList.add("sai"); setTimeout(() => ab.remove(), 700); } },
    Math.max(0, 1300 - (performance.now() - t0abertura)));
  try {
    CAT = await api("/api/catalogo");
    await atualizarStatus();
    opcoes($("#sel-solf"), CAT.solfeggio);
    const rasc = LS.ler("rascunho", null), arq = LS.ler("arquivo", null);
    let ok = false;
    if (rasc && rasc.S && Date.now() - rasc.t < 7 * 864e5) { aplicarSessao(rasc.S, rasc.ARQ, true); ok = true; toast("↩ Recuperei o seu rascunho não salvo"); }
    if (!ok && arq) { try { aplicarSessao(await api("/api/sessao?arquivo=" + encodeURIComponent(arq)), arq); ok = true; } catch (e) { } }
    if (!ok) aplicarSessao(await api("/api/sessao/nova?nome=" + encodeURIComponent("Minha Primeira Viagem")));
    const url = new URLSearchParams(location.search);   // ?pagina=doses&sessao=sessoes/x.hipnose.json
    if (url.get("sessao")) { try { aplicarSessao(await api("/api/sessao?arquivo=" + encodeURIComponent(url.get("sessao"))), url.get("sessao")); } catch (e) { } }
    ir(url.get("pagina") || LS.ler("pagina", "painel"));
    fecharAbertura();
  } catch (e) {
    fecharAbertura();
    document.body.insertAdjacentHTML("beforeend", `<div class="toast erro" style="position:fixed;left:20px;top:20px">Falha ao iniciar: ${esc(e.message)}</div>`);
  }
})();
