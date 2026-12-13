/* HIPNO·LAB — conjunto proprio de icones (revisao 15/11, pedido do doug:
   "os icones nao estao de acordo com a paleta... aplicar sobre todos um estilo padrao").
   Todos os icones seguem o mesmo desenho: traco unico de 1,7 px numa grade 24x24,
   pontas redondas, degrade ciano -> violeta -> magenta e brilho neon.
   Os emojis continuam no codigo e nos catalogos do motor (Python); aqui eles sao
   trocados pelo desenho na hora de aparecer na tela (texto, botoes, cartoes, avisos,
   canvas). Lista de opcoes (<select>) nao aceita desenho: o emoji sai e fica so o nome. */
(function () {
  // ---- pecas de desenho (tudo vira um unico "d" de <path>, que serve no SVG e no canvas)
  const c = (x, y, r) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
  const r = (x, y, w, h, k = 2) => `M${x + k} ${y}h${w - 2 * k}a${k} ${k} 0 0 1 ${k} ${k}v${h - 2 * k}a${k} ${k} 0 0 1 ${-k} ${k}h${-(w - 2 * k)}a${k} ${k} 0 0 1 ${-k} ${-k}v${-(h - 2 * k)}a${k} ${k} 0 0 1 ${k} ${-k}z`;
  const pt = (x, y) => c(+x, +y, .55);   // ponto = bolinha (h.01 sumia no tamanho pequeno)
  const rosto = c(12, 12, 9);
  const girassol = (() => { let s = ""; for (let i = 1; i < 22; i++) { const a = i * 2.39996, rr = 1.8 * Math.sqrt(i); s += pt((12 + rr * Math.cos(a)).toFixed(2), (12 + rr * Math.sin(a)).toFixed(2)); } return s + c(12, 12, 9.4); })();
  const florVida = c(12, 12, 9.5) + [0, 60, 120, 180, 240, 300].map((g) => { const px = +(12 + 8 * Math.cos(g * Math.PI / 180)).toFixed(2), py = +(12 + 8 * Math.sin(g * Math.PI / 180)).toFixed(2); return `M12 12A6.2 6.2 0 0 1 ${px} ${py}A6.2 6.2 0 0 1 12 12`; }).join("");   // roseta de 6 petalas
  const petalas = c(12, 12, 2) + [0, 72, 144, 216, 288].map((g) => c(+(12 + 5 * Math.cos((g - 90) * Math.PI / 180)).toFixed(2), +(12 + 5 * Math.sin((g - 90) * Math.PI / 180)).toFixed(2), 2.8)).join("");
  const X = "M6 6l12 12M18 6L6 18";
  const alto = "M4 9h3l5-4v14l-5-4H4z";
  const lupa = c(10.5, 10.5, 6.5) + "M15.3 15.3L21 21";
  const sliders = "M6 4v16M12 4v16M18 4v16M3.5 15h5M9.5 8h5M15.5 13h5";
  const busto = c(12, 8, 4) + "M4.5 21a7.5 7.5 0 0 1 15 0";
  const seta_giro = "M20 11a8 8 0 0 0-14.5-4.6M4.5 3.5v3.8h3.8M4 13a8 8 0 0 0 14.5 4.6M19.5 20.5v-3.8h-3.8";
  const coracao = "M12 20s-8-4.6-8-10.2A4.3 4.3 0 0 1 12 7a4.3 4.3 0 0 1 8 2.8C20 15.4 12 20 12 20z";
  const olho_fechado = "M3 11c3 4.5 15 4.5 18 0M6.2 13.6l-1.5 2.2M12 14.8v2.6M17.8 13.6l1.5 2.2";

  const P = {
    // navegacao
    "🏠": "M3 11l9-7 9 7M5.5 9.5V20h4.5v-6h4v6h4.5V9.5",
    "✨": "M11 3l1.9 5.6L18.5 10.5l-5.6 1.9L11 18l-1.9-5.6L3.5 10.5l5.6-1.9zM18.5 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z",
    "🧪": "M9 3h6M10 3v6.5l-5.2 8.6A2 2 0 0 0 6.5 21h11a2 2 0 0 0 1.7-2.9L14 9.5V3M7.2 15h9.6",
    "📝": "M6 3h9l4 4v14H6zM15 3v4h4M9 11h7M9 14h7M9 17h4",
    "🗣": "M4 5h16v11H10l-4.5 4v-4H4zM8.5 9.5v2.5M11 8v5.5M13.5 9v3.5M16 10v1.5",
    "💊": "M2 12c1.25-4.5 3.25-4.5 4.5 0s3.25 4.5 4.5 0 3.25-4.5 4.5 0 3.25 4.5 4.5 0M2 6.5h4M18 17.5h4",
    "🌧": "M7 15a4 4 0 0 1-.6-7.95A5.5 5.5 0 0 1 17 7.5a3.5 3.5 0 0 1 .5 7.5zM8.5 18l-1 2.5M12.5 18l-1 2.5M16.5 18l-1 2.5",
    "🎚": sliders, "🎛": sliders,
    "🧬": "M7 3c0 5 10 4 10 9s-10 4-10 9M17 3c0 5-10 4-10 9s10 4 10 9M8.5 6h7M10 12h4M8.5 18h7",
    "🌀": "M11.2 12a1.6 1.6 0 0 1 3.2 0a3.2 3.2 0 0 1-6.4 0a4.8 4.8 0 0 1 9.6 0a6.4 6.4 0 0 1-12.8 0",
    "▶": "M7 4.5v15l12.5-7.5z",
    "🎨": "M12 3a9 9 0 1 0 0 18c1 0 1.6-.8 1.6-1.6 0-.6-.4-1-.4-1.6 0-.8.6-1.4 1.4-1.4H17a4 4 0 0 0 4-4C21 7.4 17 3 12 3z" + pt(7.5, 11.5) + pt(9.5, 7.3) + pt(14, 6.8) + pt(17, 10),
    "🖼": r(3, 4, 18, 16) + "M3 16l5-5 4 4 3-3 6 6" + c(15.5, 8.5, 1.5),
    "🎬": r(3, 5, 18, 14) + "M10 9l5 3-5 3z",
    "📚": r(4, 4, 4, 16, 1) + r(10, 4, 4, 16, 1) + "M16.2 5.2l3.4-.9 3 15.4-3.4.9z",
    "🧠": "M12 5v14M12 5a3 3 0 0 0-5 1.5A3 3 0 0 0 5 11a3 3 0 0 0 1 4.5A3 3 0 0 0 9 19.5a3 3 0 0 0 3-.5M12 5a3 3 0 0 1 5 1.5A3 3 0 0 1 19 11a3 3 0 0 1-1 4.5 3 3 0 0 1-3 4 3 3 0 0 1-3-.5M8.5 10.5h3.5M12 14h3.5",
    // acoes
    "🎧": "M4 15v-3a8 8 0 0 1 16 0v3M4 14h3v6H5.2A1.2 1.2 0 0 1 4 18.8zM20 14h-3v6h1.8a1.2 1.2 0 0 0 1.2-1.2z",
    "🔊": alto + "M15.5 9a4 4 0 0 1 0 6M18.3 6.3a8 8 0 0 1 0 11.4",
    "🔇": alto + "M16 9.5l5 5M21 9.5l-5 5", "🔕": alto + "M16 9.5l5 5M21 9.5l-5 5",
    "✖": X, "✕": X, "❌": X,
    "✓": "M5 12.5l4.5 4.5L19 7.5", "✅": "M5 12.5l4.5 4.5L19 7.5",
    "⏸": "M8.5 5v14M15.5 5v14", "⏹": r(6, 6, 12, 12, 2.5),
    "💾": "M5 3h11l3 3v15H5zM8 3v5h7V3M8 21v-7h8v7",
    "📂": "M3 7a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z",
    "📥": "M12 3v11M7.5 9.5L12 14l4.5-4.5M4 16.5V20h16v-3.5",
    "🔄": seta_giro, "🔁": seta_giro,
    "↩": "M9 14L4 9l5-5M4 9h10.5a5.5 5.5 0 0 1 0 11H11", "↺": seta_giro,
    "✎": "M4 20l1-5L16 4l4 4L9 19zM14 6l4 4", "🖌": "M18.5 3.5l2 2-8.5 8.5-2-2zM10 12.5c-2.2 0-3.6 1.5-3.6 3.5 0 1.4-1 2.5-2.4 3 3.5 1 7.6 0 8-4.4",
    "🧽": "M8 20l-4.4-4.4a1.4 1.4 0 0 1 0-2L13 4.2a1.4 1.4 0 0 1 2 0l5.4 5.4a1.4 1.4 0 0 1 0 2L12 20zM8 20h12M8.5 8.7l6.8 6.8",
    "⌨": r(2.5, 6, 19, 12, 2.5) + pt(6.5, 9.8) + pt(10, 9.8) + pt(13.5, 9.8) + pt(17, 9.8) + "M7.5 14.5h9",
    "🎲": r(4, 4, 16, 16, 3.5) + pt(8.5, 8.5) + pt(15.5, 8.5) + pt(12, 12) + pt(8.5, 15.5) + pt(15.5, 15.5),
    "⛶": "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
    "🔍": lupa, "🔎": lupa + "M8 12.5v-2M10.5 12.5V8.5M13 12.5V10", "🔬": lupa + "M8 12.5v-2M10.5 12.5V8.5M13 12.5V10",
    "⭐": "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
    "⚡": "M13 2L4.5 14h6.5l-1 8 8.5-12H12z",
    "🛠": "M14.7 3.6a4.6 4.6 0 0 0-4 6.3L3.8 16.8a1.9 1.9 0 0 0 2.7 2.7l6.9-6.9a4.6 4.6 0 0 0 6.3-4l-2.8 1.3-2.4-.6-.6-2.4z",
    "🎯": c(12, 12, 8.5) + c(12, 12, 4.5) + pt(12, 12) + "M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3",
    "⚠": "M12 3.5l9.5 16.5h-19zM12 10v4.5" + pt(12, 17.3), "⚠️": "M12 3.5l9.5 16.5h-19zM12 10v4.5" + pt(12, 17.3),
    "📊": "M3 3v18h18M7 17v-5M11.5 17V7M16 17v-8M20.5 17v-3",
    "📈": "M3 3v18h18M7 15l4-4 3 3 6-7M16 7h4v4",
    "🗺": "M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14",
    "⏱": c(12, 13.5, 7.5) + "M12 13.5V9.5M9.5 2.5h5M12 2.5V6M18 6.5l1.5-1.5",
    "🧭": c(12, 12, 9) + "M15.5 8.5l-2.2 4.8-4.8 2.2 2.2-4.8z",
    "💽": c(12, 12, 9) + c(12, 12, 2.5) + "M12 5.5a6.5 6.5 0 0 1 6.5 6.5",
    // voz e pessoas
    "🎙": r(9, 2.5, 6, 11.5, 3) + "M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M9 21h6",
    "🧔": busto + "M9 12.5c1 1.5 5 1.5 6 0",
    "👩": busto + "M8 8c0 5.5-1.5 7.5-3 8.5M16 8c0 5.5 1.5 7.5 3 8.5",
    "👥": c(9, 8, 3.2) + "M3 20a6 6 0 0 1 12 0" + c(16.5, 9, 2.7) + "M15.2 14.3a5.5 5.5 0 0 1 6.3 5.7",
    "🤫": olho_fechado + "M9 7.5h6",
    "😴": olho_fechado + "M14 3.5h4l-4 4h4",
    "💫": "M3 15c4 6.5 14 6 18-2.5" + "M15.5 3.5l.9 2.3 2.3.9-2.3.9-.9 2.3-.9-2.3-2.3-.9 2.3-.9z" + pt(6, 9),
    "🌙": "M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z",
    "☀️": c(12, 12, 4) + "M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8",
    "🚀": c(12, 12, 3) + "M2.3 15.6c1.1 2.6 7.4 1.9 13.6-1.6s9.4-8.3 7.8-10.6M18.6 5.6" + pt(20.8, 7.4),
    "🕉": "M12 20c-2.6-3-2.6-8.5 0-12.5 2.6 4 2.6 9.5 0 12.5zM12 20c-3.2-1-6-5-5.4-9.8 2.8 1.2 4.8 4.4 5.4 9.8zM12 20c3.2-1 6-5 5.4-9.8-2.8 1.2-4.8 4.4-5.4 9.8zM12 20c-4.2 0-8-1.8-9-5.5 3.2 0 6.2 1.4 9 5.5zM12 20c4.2 0 8-1.8 9-5.5-3.2 0-6.2 1.4-9 5.5z" + pt(12, 4.5),
    "🔔": "M3 11h18c0 5-4 8.5-9 8.5S3 16 3 11zM8 21h8M7.5 7c1.2-1.5 3.3-1.5 4.5 0s3.3 1.5 4.5 0",
    "🔮": c(12, 10, 7) + "M7.5 21h9l-1.8-3.6M9.3 17.4L7.5 21M9 8a3.5 3.5 0 0 1 3-2.5",
    "❄": "M12 2.5v19M3.8 7.2l16.4 9.6M3.8 16.8l16.4-9.6M9.6 4.3L12 6.6l2.4-2.3M9.6 19.7l2.4-2.3 2.4 2.3M4.2 10.6l3.2-.6-1-3.1M19.8 13.4l-3.2.6 1 3.1M6.4 17.7l1-3.1-3.2-.6M17.6 6.3l-1 3.1 3.2.6",
    "🌈": "M4.5 13c-.6-4.5 2.8-8 7-7.2 2.2.4 3.3 2.4 5.6 2.2 3-.3 4.7 3.3 2.6 6.2-1.9 2.6-4.7 4.3-8.2 4.1-3.4-.2-6.5-1.8-7-5.3zM8.5 12.5c1-1.8 2.8-1.8 3.8 0s2.8 1.8 3.8 0",
    "🌌": c(12, 12, 9) + c(12.8, 11.4, 6) + c(13.4, 10.9, 3.4) + c(13.8, 10.6, 1.1),
    // natureza / paisagens
    "🌊": "M2 8.5c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 13.5c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 18.5c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2",
    "🌸": petalas, "🌼": florVida, "🌻": girassol,
    "🍃": "M5 19C5 10 10 5 20 4c0 10-5 15-14 15zM5 19l8.5-8.5",
    "🍂": "M2 13.5c3-6 6-6 10 0s7 6 10 0M2 18.5c3-3.5 6-3.5 10 0s7 3.5 10 0",
    "🌱": "M12 21v-9M12 12c0-4 3-7 8-7 0 4-3 7-8 7zM12 14.5c0-3-2.5-5.5-7-5.5 0 3 2.5 5.5 7 5.5z",
    "🌲": "M12 3l6 8h-3l4 6H5l4-6H6zM12 17v4",
    "🌬": "M3 8h11a3 3 0 1 0-3-3M3 12.5h16a3 3 0 1 1-3 3M3 17h8",
    "🔥": "M12 21c-4 0-7-2.6-7-6.5 0-3.5 3-5.5 3-9 2.5 1.5 4 4 4 6 1-1 1.6-2.1 1.6-3.6 2.6 2 5.4 4.6 5.4 6.6 0 3.9-3 6.5-7 6.5z",
    "💓": coracao + "M6.5 12h2.8l1.4-2.4 2 4.8 1.4-2.4h3.4", "💖": coracao + "M14.5 9.5a2 2 0 0 1 2 2",
    "🛕": "M3.5 21h17M6 21v-8.5M10 21v-8.5M14 21v-8.5M18 21v-8.5M3 12.5h18L12 4zM12 4V2",
    "🎼": "M9 3v7a3 3 0 0 0 6 0V3M12 13v8M18.5 7.5a4.5 4.5 0 0 1 0 6M5.5 7.5a4.5 4.5 0 0 0 0 6",
    "⚪": "M4 8h2M9 8h1M13 8h3M19 8h1M5 12h1M8 12h3M14 12h1M17 12h3M4 16h3M10 16h1M13 16h2M18 16h2",
    "🎵": "M9 18V5l11-2v13" + c(6.5, 18, 2.5) + c(17.5, 16, 2.5),
    "🐚": c(10, 12, 5.5) + c(17.8, 12, 2.2) + c(10, 4.8, 1.3) + c(10, 19.2, 1.3) + c(4, 12, .9),
    "💠": "M12 2l3 5.2h6L18 12l3 4.8h-6L12 22l-3-5.2H3L6 12 3 7.2h6z" + c(12, 12, 2.6),
    "💎": "M6 3.5h12l4 5.5-10 12L2 9zM2 9h20M12 21L8.2 9l2-5.5M12 21l3.8-12-2-5.5",
    "🌍": c(12, 12, 9) + "M3 12h18M12 3c3.2 3 3.2 15 0 18M12 3c-3.2 3-3.2 15 0 18",
    "🧘": c(12, 5, 2) + "M12 8.5v5M6.5 11.5l5.5 2 5.5-2M4 18.5c3-2.2 5-2.2 8-1 3-1.2 5-1.2 8 1M8 21h8",
    // temas das sessoes
    "🦁": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    "💰": c(12, 12, 8.5) + "M14.6 9.2A2.6 2 0 0 0 12 7.9c-1.6 0-2.6.8-2.6 1.9 0 2.6 5.3 1.4 5.3 4.2 0 1.1-1.1 2-2.7 2-1.3 0-2.3-.6-2.7-1.4M12 6v1.9M12 16v2",
    // sensibilidade
    "😌": rosto + "M7.5 10c1 1 2 1 3 0M13.5 10c1 1 2 1 3 0M8.5 14.5c2 2 5 2 7 0",
    "😣": rosto + "M7.5 8.8l2.5 1.5-2.5 1.5M16.5 8.8L14 10.3l2.5 1.5M8.5 16.5c2-1.6 5-1.6 7 0",
    "👁": "M2 12s3.5-6.5 10-6.5S22 12 22 12s-3.5 6.5-10 6.5S2 12 2 12z" + c(12, 12, 3),
    "😵": rosto + "M7 8.5l3 3M10 8.5l-3 3M14 8.5l3 3M17 8.5l-3 3M9 16.2h6",
  };
  const COR = { "⚠": "ouro", "⚠️": "ouro", "❌": "perigo", "✖": "", "🔥": "", "💰": "" };
  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const CHAVES = Object.keys(P).sort((a, b) => b.length - a.length);
  const RE = new RegExp("(" + CHAVES.map(escRe).join("|") + ")️?", "gu");
  // qualquer emoji (para limpar listas de opcoes e o canvas)
  const RE_QUALQUER = /(?:\p{Extended_Pictographic}|[☀-➿])️?(?:‍(?:\p{Extended_Pictographic})️?)*/gu;
  const NAO = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "CODE", "PRE", "svg", "SVG"]);
  const DESCONHECIDOS = new Set();
  window.HL_ICONES = P;
  window.HL_DESCONHECIDOS = DESCONHECIDOS;

  function icone(k) {
    const el = document.createElement("span");   // <span>: o CSS usa <i> para as chaves liga/desliga
    el.className = "hl-i" + (COR[k] ? " " + COR[k] : "");
    el.setAttribute("aria-hidden", "true");
    el.innerHTML = `<svg viewBox="0 0 24 24"><path d="${P[k]}"/></svg>`;
    return el;
  }
  window.hlIcone = (k) => (P[k] ? icone(k).outerHTML : "");

  function trocarTexto(no) {
    const t = no.nodeValue;
    RE.lastIndex = 0;
    if (!RE.test(t)) {
      RE_QUALQUER.lastIndex = 0;
      const m = t.match(RE_QUALQUER);
      if (m) m.forEach((e) => DESCONHECIDOS.add(e));
      return;
    }
    RE.lastIndex = 0;
    // tudo num <span> so: em caixas flex o texto continua sendo UM item (nao separa icone e texto)
    const frag = document.createElement("span");
    frag.className = "hl-t";
    let i = 0, m;
    while ((m = RE.exec(t))) {
      if (m.index > i) frag.appendChild(document.createTextNode(t.slice(i, m.index)));
      frag.appendChild(icone(m[1]));
      i = m.index + m[0].length;
    }
    // espaco duplo depois do icone vira um so
    if (i < t.length) frag.appendChild(document.createTextNode(t.slice(i)));
    no.parentNode.replaceChild(frag, no);
  }

  function limparOpcoes(raiz) {
    const ops = raiz.tagName === "OPTION" ? [raiz] : raiz.querySelectorAll ? raiz.querySelectorAll("option, optgroup") : [];
    ops.forEach((o) => {
      if (o.tagName === "OPTGROUP") { if (RE_QUALQUER.test(o.label)) o.label = o.label.replace(RE_QUALQUER, "").trim(); RE_QUALQUER.lastIndex = 0; return; }
      const t = o.textContent; RE_QUALQUER.lastIndex = 0;
      if (RE_QUALQUER.test(t)) o.textContent = t.replace(RE_QUALQUER, "").replace(/\s{2,}/g, " ").trim();
      RE_QUALQUER.lastIndex = 0;
    });
  }

  function iconizar(raiz) {
    if (!raiz) return;
    if (raiz.nodeType === 3) { const p = raiz.parentNode; if (p && p.nodeType === 1 && !NAO.has(p.tagName) && p.tagName !== "OPTION" && !p.closest(".hl-i")) trocarTexto(raiz); return; }
    if (raiz.nodeType !== 1 || NAO.has(raiz.tagName)) return;
    limparOpcoes(raiz);
    const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, {
      acceptNode(n) {
        const p = n.parentNode;
        if (!p || NAO.has(p.tagName) || p.tagName === "OPTION" || p.closest("svg,textarea,.hl-i")) return NodeFilter.FILTER_REJECT;
        return /[←-⯿\uD83C-\uD83E]/.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      },
    });
    const lista = []; while (w.nextNode()) lista.push(w.currentNode);
    lista.forEach(trocarTexto);
  }
  window.hlIconizar = iconizar;

  // canvas: desenha o icone do mesmo jeito (traco + degrade) e devolve o texto sem emoji
  window.hlCanvasIcone = function (x, k, px, py, tam) {
    k = String(k || "").replace(/️/g, "");
    if (!P[k] || typeof Path2D === "undefined") return false;
    x.save(); x.translate(px, py); x.scale(tam / 24, tam / 24);
    const g = x.createLinearGradient(0, 0, 24, 24); g.addColorStop(0, "#2ef2ff"); g.addColorStop(.55, "#8b5cf6"); g.addColorStop(1, "#ff3ec9");
    x.strokeStyle = g; x.lineWidth = 1.8; x.lineCap = "round"; x.lineJoin = "round"; x.shadowColor = "rgba(46,242,255,.6)"; x.shadowBlur = 6;
    x.stroke(new Path2D(P[k])); x.restore(); return true;
  };
  window.hlSemEmoji = (s) => String(s || "").replace(RE_QUALQUER, "").replace(/\s{2,}/g, " ").trim();

  function iniciar() {
    // degrade unico usado por todos os icones (coordenadas da grade 24x24)
    if (!document.getElementById("hl-defs")) {
      const d = document.createElement("div");
      d.id = "hl-defs"; d.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
      d.innerHTML = `<svg width="0" height="0"><defs><linearGradient id="hlg" gradientUnits="userSpaceOnUse" x1="2" y1="2" x2="22" y2="22"><stop offset="0" stop-color="#2ef2ff"/><stop offset=".55" stop-color="#8b5cf6"/><stop offset="1" stop-color="#ff3ec9"/></linearGradient></defs></svg>`;
      document.body.prepend(d);
    }
    iconizar(document.body);
    let fila = new Set(), marcado = false;
    new MutationObserver((ms) => {
      for (const m of ms) {
        if (m.type === "characterData") fila.add(m.target);
        else m.addedNodes.forEach((n) => fila.add(n));
      }
      if (!marcado) {
        marcado = true;
        queueMicrotask(() => { marcado = false; const f = fila; fila = new Set(); f.forEach((n) => { if (n.isConnected) iconizar(n); }); });
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
