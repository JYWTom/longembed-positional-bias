// Build positional_bias_talk.pptx (pptxgenjs). Numbers come from results/goldmoved/*,
// results/allmoved/summary.md, analysis/p0_diagnostics.txt, NextSteps.md.
// Visual system: see DESIGN_NOTES.md (palette, type, grid, highlighter motif).
//
// Run (from presentation/):  npm install && node build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./lib/apply_theme.js");  // copied from the pptx skill so the build is self-contained

const OUT = __dirname;
const CH = path.join(OUT, "charts");

// ---------------------------------------------------------------------------
// Slide 16 inputs. Another process fills these in once the fine-grained run is
// done: set FINE_CHART to a PNG file name inside charts/ (or an absolute path)
// and FINE_BULLETS to 2-3 short result strings. Missing inputs -> placeholder.
const FINE_CHART = "fig_fine_sweep.png";
const FINE_BULLETS = [
  "E5-Mistral: only the exact first and last sentence get the edge advantage (8k needle: 96% at P0, 2% at P5).",
  "E5-RoPE declines smoothly; E5-Base is irregular.",
  "Descriptive only; shared positions reproduce exactly.",
];
// ---------------------------------------------------------------------------

// ---------- palette ----------
const HEX = {
  ink: "18202B",        // body text, dark ink
  night: "17243A",      // dark slides (title, conclusion)
  slate: "24344F",      // panel on dark slides
  graphite: "55606E",   // secondary text (6.3:1 on white)
  rule: "D4D9DF",       // hairlines, track
  wash: "EEF1F4",       // the one quiet panel per slide
  white: "FFFFFF",
  mist: "B8C4D4",       // secondary text on dark
  marker: "FFD54A",     // highlighter: the target / the key number
  // model colours (Okabe-Ito, same as report figures and charts)
  base: "0072B2", rope: "009E73", mistral: "D55E00",
};
const MODEL = { base: HEX.base, rope: HEX.rope, mistral: HEX.mistral };
const BOOK = "Franklin Gothic Book";
const DEMI = "Franklin Gothic Demi";
const THEME = {
  name: "Positional Bias",
  headFontFace: DEMI,
  bodyFontFace: BOOK,
  colors: {
    dk1: HEX.ink, lt1: HEX.white, dk2: HEX.night, lt2: HEX.wash,
    accent1: HEX.mistral, accent2: HEX.base, accent3: HEX.marker, accent4: HEX.rope,
    accent5: HEX.graphite, accent6: HEX.slate, hlink: HEX.base, folHlink: HEX.graphite,
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Lost in the Middle of the Embedding? Position-Controlled Evaluation of Long-Context Embedding Models";
pres.author = "Karif Ng, Yuk Wan Jong, Darren Tan Zhi Jie";
const C = pres.SchemeColor;

// ---------- grid ----------
// 12.13" live width between 0.6" margins; content band y 1.8 -> 6.8; footer at 7.0.
const G = { x: 0.6, r: 12.733, w: 12.133, top: 1.8, bottom: 6.8 };

// ---------- layouts ----------
pres.defineSlideMaster({ title: "Dark", background: { color: HEX.night }, objects: [] });
pres.defineSlideMaster({
  title: "Content",
  background: { color: HEX.white },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: G.x, y: 0.42, w: G.w, h: 0.36, fontSize: 16, fontFace: BOOK, color: HEX.graphite, margin: 0, valign: "middle" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: G.x, y: 0.8, w: G.w, h: 0.75, fontSize: 32, fontFace: DEMI, color: HEX.ink, margin: 0, valign: "top", align: "left" }, text: "" } },
    { text: { text: "Lost in the Middle of the Embedding?  ·  COMP4221 NLP", options: { x: G.x, y: 7.0, w: 8, h: 0.3, fontSize: 12, fontFace: BOOK, color: HEX.graphite, margin: 0 } } },
  ],
  slideNumber: { x: 12.13, y: 7.0, w: 0.6, h: 0.3, fontSize: 12, fontFace: BOOK, color: HEX.graphite, align: "right", margin: 0 },
});

const notes = [];
let secTitle = "";
function section(t) { pres.addSection({ title: t }); secTitle = t; }
function content(kicker, title, note) {
  const s = pres.addSlide({ masterName: "Content", sectionTitle: secTitle });
  s.addText(kicker, { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  s.addNotes(note);
  notes.push({ title, note });
  return s;
}
// text box; demi:true switches to the heading face (no synthetic bold)
function txt(s, text, opts) {
  const o = Object.assign({ isTextBox: true, margin: 0, color: HEX.ink, fontSize: 17, fontFace: BOOK, valign: "top" }, opts);
  if (o.demi) { o.fontFace = DEMI; delete o.demi; }
  s.addText(text, o);
}
function rule(s, x, y, w, name, color) {
  s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: color || HEX.rule, width: 1 }, objectName: name || "rule" });
}
function vrule(s, x, y, h, name) {
  s.addShape(pres.shapes.LINE, { x, y, w: 0, h, line: { color: HEX.rule, width: 1 }, objectName: name || "vrule" });
}
function panel(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill || HEX.wash }, line: { type: "none" }, objectName: name || "panel" });
}
function swatch(s, x, y, col, name, d) {
  d = d || 0.22;
  s.addShape(pres.shapes.RECTANGLE, { x, y, w: d, h: d, fill: { color: col }, line: { type: "none" }, objectName: name || "swatch" });
}
// a run set in the highlighter: the deck's one emphasis device
function hl(text, size, extra) { return { text, options: Object.assign({ fontFace: DEMI, fontSize: size, color: HEX.ink, highlight: HEX.marker }, extra || {}) }; }
function chartPath(file) { return path.isAbsolute(file) ? file : path.join(CH, file); }
function pngRatio(file) { const b = fs.readFileSync(chartPath(file)); return b.readUInt32BE(16) / b.readUInt32BE(20); }
// place a chart inside box (x, y, w, maxH), keeping its aspect ratio
function img(s, file, x, y, w, maxH, alt) {
  const r = pngRatio(file); let iw = w, ih = w / r;
  if (ih > maxH) { ih = maxH; iw = maxH * r; }
  s.addImage({ path: chartPath(file), x, y, w: iw, h: ih, altText: alt });
  return { w: iw, h: ih };
}

// Position-track motif: a document as a line with the five positions P0..P100.
// `hi` = index or array of highlighted positions (the target, in the highlighter colour).
function track(s, x, y, w, hi, dark, name) {
  const n = name || "track";
  const off = dark ? "3A4D6E" : HEX.rule;
  s.addShape(pres.shapes.RECTANGLE, { x, y: y - 0.025, w, h: 0.05, fill: { color: off }, line: { type: "none" }, objectName: n + "-line" });
  [0, 0.25, 0.5, 0.75, 1].forEach((p, i) => {
    const on = hi === i || (Array.isArray(hi) && hi.includes(i));
    const d = on ? 0.36 : 0.24;
    s.addShape(pres.shapes.OVAL, {
      x: x + p * w - d / 2, y: y - d / 2, w: d, h: d,
      fill: { color: on ? HEX.marker : off },
      line: on && !dark ? { color: HEX.ink, width: 1.25 } : { type: "none" },
      objectName: n + "-dot" + i,
    });
  });
}

// Slide bodies. Order and claims follow report/main.tex.
// =========== 1 Title ===========
section("Introduction");
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: secTitle });
  txt(s, "COMP4221 NLP  ·  Track 3: Evaluation & Reliability", { x: 0.9, y: 0.75, w: 11.5, h: 0.4, fontSize: 18, color: HEX.mist });
  txt(s, [{ text: "Lost in the Middle", options: { breakLine: true } }, { text: "of the Embedding?" }], { x: 0.9, y: 1.3, w: 11.5, h: 1.9, fontSize: 60, demi: true, color: HEX.white, lineSpacingMultiple: 0.9 });
  txt(s, "Position-controlled evaluation of long-context embedding models", { x: 0.9, y: 3.3, w: 11.5, h: 0.55, fontSize: 26, color: HEX.mist });
  txt(s, "Same target, five positions: does retrieval still find it?", { x: 0.9, y: 4.35, w: 11.5, h: 0.4, fontSize: 18, italic: true, color: HEX.white });
  track(s, 1.1, 5.15, 11.1, [0, 1, 2, 3, 4], true, "title-track");
  ["P0", "P25", "P50", "P75", "P100"].forEach((p, i) => {
    txt(s, p, { x: 1.1 + i * 11.1 / 4 - 0.6, y: 5.42, w: 1.2, h: 0.32, fontSize: 15, color: HEX.mist, align: "center" });
  });
  txt(s, "Karif Ng   ·   Yuk Wan Jong (Tom)   ·   Darren Tan Zhi Jie", { x: 0.9, y: 6.2, w: 11.5, h: 0.4, fontSize: 20, color: HEX.white });
  txt(s, "The Hong Kong University of Science and Technology", { x: 0.9, y: 6.65, w: 11.5, h: 0.35, fontSize: 15, color: HEX.mist });
  const n = "Hi, we are Karif, Tom and Darren. Our Track 3 project is a position-controlled evaluation of long-context embedding models. The question is simple: if we take one target sentence and move it to the start, the middle or the end of a long document, does the retriever still find that document? The dots show the idea: same document, same target, five controlled positions.";
  s.addNotes(n); notes.push({ title: "Title", note: n });
}

// =========== 2 Motivation ===========
{
  const s = content("Motivation", "One averaged score can hide a strong position effect",
    "Embedding models now accept inputs of 4k to 32k tokens, through position interpolation with fine-tuning or training-free changes to rotary position encodings. LongEmbed measures how well they retrieve a long document from a short query. Its synthetic passkey and needle tasks hide one target sentence at a random position, and the benchmark reports accuracy averaged over positions and lengths. But an average over random positions can hide a strong position effect. So our question: does accuracy depend on where the target sits?");
  const items = [
    ["Long inputs are now normal", "Embedding models accept 4k–32k tokens via position interpolation, SelfExtend or NTK scaling."],
    ["LongEmbed averages over position", "Passkey and needle hide one target at a random position; one score per model and length."],
    ["Averages can mislead", "A model that is perfect at the start and fails in the middle can look merely ‘average’."],
  ];
  items.forEach(([h, b], i) => {
    const y = G.top + i * 1.65;
    if (i > 0) rule(s, G.x, y - 0.22, 7.0, "motiv-rule" + i);
    txt(s, h, { x: G.x, y, w: 7.0, h: 0.42, fontSize: 22, demi: true });
    txt(s, b, { x: G.x, y: y + 0.5, w: 7.0, h: 0.8, fontSize: 18, color: HEX.graphite });
  });
  panel(s, 8.3, G.top, 4.433, 5.0, HEX.night, "question-panel");
  txt(s, "Our question", { x: 8.7, y: 2.15, w: 3.7, h: 0.4, fontSize: 17, color: HEX.marker });
  txt(s, "Does retrieval accuracy depend on where the target sits in the document?", { x: 8.7, y: 2.65, w: 3.7, h: 2.6, fontSize: 28, demi: true, color: HEX.white });
  track(s, 8.95, 5.95, 3.2, 2, true, "q-track");
}

// =========== 3 Hypotheses ===========
{
  const s = content("Hypotheses", "Two hypotheses from our proposal",
    "We test two hypotheses from our proposal, with the metrics fixed before any test run. H1: accuracy is lower when the target is in the middle, 25 to 75 percent, than at the edges, 0 and 100 percent. The primary statistic is the Middle-vs-Edge Gap, MEG; we also report Primacy and Recency separately so we can tell a real U-shape from primacy alone. H2: within a model, longer documents increase the variation of accuracy across positions, measured by Positional Variance, PV, with a noise floor.");
  const cols = [
    { x: G.x, id: "H1", name: "Lost in the middle", body: "Accuracy is lower with the target in the middle (P25–P75) than at the edges (P0, P100)." },
    { x: 6.95, id: "H2", name: "Length makes it worse", body: "Within a model, longer documents increase the variation of accuracy across positions." },
  ];
  vrule(s, 6.67, G.top, 4.95, "h-divider");
  cols.forEach((c) => {
    txt(s, c.id, { x: c.x, y: G.top - 0.08, w: 1.4, h: 0.95, fontSize: 60, demi: true, valign: "middle" });
    txt(s, c.name, { x: c.x + 1.45, y: G.top - 0.08, w: 4.3, h: 0.95, fontSize: 26, demi: true, valign: "middle" });
    txt(s, c.body, { x: c.x, y: 2.95, w: 5.6, h: 0.9, fontSize: 19 });
  });
  // H1 sketch: U-shape over the five positions, middle band shaded
  const ux = 1.05, uy = 4.05, uw = 4.6;
  panel(s, ux + 0.125 * uw, uy - 0.05, 0.75 * uw, 1.25, HEX.wash, "u-band");
  [[0, 0], [0.25, 0.7], [0.5, 0.95], [0.75, 0.7], [1, 0]].forEach(([p, d], i) => {
    s.addShape(pres.shapes.OVAL, { x: ux + p * uw - 0.14, y: uy + d * 0.95, w: 0.28, h: 0.28, fill: { color: HEX.ink }, line: { type: "none" }, objectName: "u-dot" + i });
    txt(s, ["P0", "P25", "P50", "P75", "P100"][i], { x: ux + p * uw - 0.45, y: uy + 1.25, w: 0.9, h: 0.3, fontSize: 14, color: HEX.graphite, align: "center" });
  });
  txt(s, "MEG = mean(P0, P100) − mean(P25, P50, P75)", { x: G.x, y: 5.95, w: 5.8, h: 0.38, fontSize: 17, demi: true });
  txt(s, "Primacy = P0 − P50,  Recency = P100 − P50", { x: G.x, y: 6.35, w: 5.8, h: 0.35, fontSize: 16, color: HEX.graphite });
  // H2 sketch: spread grows with length
  [0.35, 0.6, 0.95, 1.4].forEach((h, i) => {
    s.addShape(pres.shapes.RECTANGLE, { x: 7.55 + i * 1.15, y: 5.45 - h, w: 0.62, h, fill: { color: i === 3 ? HEX.ink : HEX.graphite }, line: { type: "none" }, objectName: "h2-bar" + i });
    txt(s, ["1k", "2k", "4k", "16k"][i], { x: 7.46 + i * 1.15, y: 5.52, w: 0.8, h: 0.3, fontSize: 14, align: "center", color: HEX.graphite });
  });
  txt(s, "PV = SD of the five accuracies, with a noise floor", { x: 6.95, y: 5.95, w: 5.75, h: 0.38, fontSize: 17, demi: true });
}

// =========== 4 Related work ===========
{
  const s = content("Related work", "Position bias is known for LLMs and short embeddings",
    "Three lines of work frame this. LongEmbed by Zhu and colleagues extends E5 and E5-Mistral to long inputs and is the benchmark and models we use; it reports aggregate scores over random target positions. Liu and colleagues found the lost-in-the-middle U-shape for generative language models. Lee and colleagues found that embedding models weight the beginning of the input more, on inputs of a few hundred tokens. We extend that question to 1k to 16k-token documents and measure it as retrieval accuracy rather than embedding change.");
  const refs = [
    ["LongEmbed", "Zhu et al., EMNLP 2024", "Long-context E5 / E5-Mistral via PI + tuning, SelfExtend, NTK. Aggregate scores over random target positions."],
    ["Lost in the Middle", "Liu et al., TACL 2024", "Generative LMs use the start and end of a long context better than the middle: a U-shape."],
    ["Positional bias in embeddings", "Lee et al., 2024", "Embedding models weight the beginning of the input more (inputs of a few hundred tokens)."],
  ];
  const cw = 3.75, gap = (G.w - 3 * cw) / 2;
  refs.forEach(([h, src, b], i) => {
    const x = G.x + i * (cw + gap);
    rule(s, x, G.top, cw, "rw-rule" + i, HEX.ink);
    txt(s, h, { x, y: G.top + 0.2, w: cw, h: 0.85, fontSize: 23, demi: true, valign: "top" });
    txt(s, src, { x, y: G.top + 1.1, w: cw, h: 0.35, fontSize: 16, italic: true, color: HEX.graphite });
    txt(s, b, { x, y: G.top + 1.6, w: cw, h: 1.7, fontSize: 17 });
  });
  panel(s, G.x, 5.6, G.w, 1.2, HEX.night, "gap-panel");
  txt(s, [
    { text: "Our step: ", options: { color: HEX.marker, fontFace: DEMI } },
    { text: "1k–16k-token documents, measured as retrieval accuracy, with the target moved under control", options: { color: HEX.white, fontFace: DEMI } },
  ], { x: 1.0, y: 5.6, w: 11.4, h: 1.2, fontSize: 21, valign: "middle" });
}

// =========== 5 Setup ===========
section("Method");
{
  const s = content("Data and models", "Two synthetic tasks, three long-context models",
    "We use LongEmbed's passkey and needle tasks. Passkey hides a name and a key in repeated filler sentences. Needle inserts one GPT-4-written fact into Paul Graham essays, and the query is a natural question about it. For every length there are 50 queries and a fixed pool of 100 candidate documents: 50 gold documents and 50 pure distractors. We evaluate three models with the LongEmbed configurations unchanged: two 110-million-parameter encoders extended to 4k, and the 7-billion-parameter E5-Mistral with NTK scaling up to 32k. Position conditions use 1k, 2k and 4k for all models, plus 8k and 16k for E5-Mistral.");
  txt(s, "Passkey", { x: G.x, y: G.top, w: 5.5, h: 0.42, fontSize: 22, demi: true });
  txt(s, [
    { text: "Filler  ", options: { fontFace: DEMI } }, { text: "“The grass is green. The sky is blue. …”", options: { breakLine: true } },
    { text: "Target  ", options: { fontFace: DEMI } }, { text: "“{Name}'s pass key is {N}. …”", options: { highlight: HEX.marker, breakLine: true } },
    { text: "Query  ", options: { fontFace: DEMI } }, { text: "“what is the passkey for {Name}?”" },
  ], { x: G.x, y: G.top + 0.52, w: 5.6, h: 1.35, fontSize: 17, paraSpaceAfter: 5 });
  rule(s, G.x, 3.85, 5.6, "task-rule");
  txt(s, "Needle", { x: G.x, y: 4.05, w: 5.5, h: 0.42, fontSize: 22, demi: true });
  txt(s, "One GPT-4-written fact inside Paul Graham essays; the query is a natural question about that fact.", { x: G.x, y: 4.55, w: 5.6, h: 0.9, fontSize: 17 });
  panel(s, G.x, 5.75, 5.6, 1.05, HEX.wash, "per-length");
  txt(s, "Per length: 50 queries, fixed pool of 100 docs (50 gold + 50 distractors), Acc@1", { x: G.x + 0.25, y: 5.75, w: 5.15, h: 1.05, fontSize: 17, demi: true, valign: "middle" });

  const tx = 6.7, tw = G.r - tx;
  const rows = [
    ["Model", "Params", "Extension", "Max ctx", "Lengths"],
    ["E5-Base + Tuning", "110M", "PI + tuning", "4k", "1k, 2k, 4k"],
    ["E5-RoPE + SelfExtend", "110M", "SelfExtend", "4k", "1k, 2k, 4k"],
    ["E5-Mistral + NTK", "7B", "NTK scaling", "32k", "1k – 16k"],
  ];
  const rowH = 0.58;
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: i === 0
    ? { fontFace: DEMI, color: HEX.graphite, fill: { color: HEX.white }, border: [{ type: "none" }, { type: "none" }, { pt: 1.25, color: HEX.ink }, { type: "none" }] }
    : { fontFace: j === 0 ? DEMI : BOOK, color: HEX.ink, fill: { color: HEX.white }, border: [{ type: "none" }, { type: "none" }, { pt: 0.75, color: HEX.rule }, { type: "none" }] } }))), {
    x: tx, y: G.top, w: tw, colW: [2.1, 0.85, 1.22, 0.8, 1.063], fontSize: 15, rowH, valign: "middle", margin: [0.03, 0.06, 0.03, 0],
  });
  [HEX.base, HEX.rope, HEX.mistral].forEach((c, i) => swatch(s, tx - 0.36, G.top + rowH * (i + 1) + rowH / 2 - 0.11, c, "model-swatch" + i));
  txt(s, [
    { text: "Position runs  ", options: { fontFace: DEMI } }, { text: "1k / 2k / 4k (+ 8k, 16k for Mistral)", options: { breakLine: true } },
    { text: "Development set  ", options: { fontFace: DEMI } }, { text: "512 tokens, not analysed", options: { breakLine: true } },
    { text: "Random baseline  ", options: { fontFace: DEMI } }, { text: "all 8 lengths, 256 – 32k" },
  ], { x: tx, y: 4.45, w: tw, h: 1.3, fontSize: 17, paraSpaceAfter: 6 });
  txt(s, "LongEmbed model configurations and prompts, unchanged", { x: tx, y: 6.35, w: tw, h: 0.4, fontSize: 16, color: HEX.graphite });
}

// =========== 6 Position construction ===========
{
  const s = content("Position-controlled documents", "Remove the target, re-insert it at a controlled position",
    "For each released document we remove the target, asserting no copies remain, and re-insert it once at a sentence boundary so that the number of model tokens before it is closest to p times the haystack length, for p of 0, 25, 50, 75 and 100 percent. P0 makes the target the first sentence and P100 the last. We re-tokenize the final input and check that every target token is inside the window the model keeps: all 11,000 position-controlled inputs passed, nothing was truncated, and realised positions are within 0.011 of p. On the right, the pool design. In the needle task all documents share the same essay, so rebuilding every document, all-moved, leaves distractors that differ only in the fact and makes retrieval easier than the released task. Our primary design is gold-moved: only the query's own gold document moves; the other 99 candidates keep their released text and embeddings.");
  const steps = [
    ["Remove", "the target; assert zero copies remain"],
    ["Re-insert", "once, at a sentence boundary, at p ∈ {0, 25, 50, 75, 100}% of model tokens"],
    ["Retention check", "11,000 inputs: all targets kept, 0 truncation, |position − p| ≤ 0.011"],
    ["Embed + score", "same queries, pool and Acc@1 code for every condition"],
  ];
  // a sequence, so numbered; joined by a vertical line
  s.addShape(pres.shapes.LINE, { x: G.x + 0.27, y: G.top + 0.3, w: 0, h: 3 * 1.22, line: { color: HEX.rule, width: 2 }, objectName: "step-spine" });
  steps.forEach(([h, b], i) => {
    const y = G.top + i * 1.22;
    s.addShape(pres.shapes.OVAL, { x: G.x, y, w: 0.54, h: 0.54, fill: { color: HEX.ink }, line: { color: HEX.white, width: 3 }, objectName: "step-dot" + i });
    txt(s, String(i + 1), { x: G.x, y, w: 0.54, h: 0.54, fontSize: 18, demi: true, color: HEX.white, align: "center", valign: "middle" });
    txt(s, h, { x: 1.4, y: y - 0.02, w: 4.9, h: 0.4, fontSize: 20, demi: true });
    txt(s, b, { x: 1.4, y: y + 0.4, w: 4.9, h: 0.65, fontSize: 16, color: HEX.graphite });
  });
  // pool diagrams: each doc is a column; the band is its target sentence
  const dx = 6.85, dw = G.r - dx;
  const randP = [0.5, 0.15, 0.8, 0.35, 0.95, 0.6, 0.05, 0.7, 0.25, 0.9];
  function pool(y, title, desc, allMoved, nm) {
    txt(s, title, { x: dx, y, w: dw, h: 0.4, fontSize: 20, demi: true });
    txt(s, desc, { x: dx, y: y + 0.42, w: dw, h: 0.6, fontSize: 16, color: HEX.graphite });
    for (let i = 0; i < 10; i++) {
      const x = dx + i * 0.585, top = y + 1.12, h = 0.9, w = 0.44;
      s.addShape(pres.shapes.RECTANGLE, { x, y: top, w, h, fill: { color: HEX.wash }, line: i === 0 ? { color: HEX.ink, width: 1.5 } : { type: "none" }, objectName: `${nm}-doc${i}` });
      const p = (i === 0 || allMoved) ? 0.5 : randP[i];
      s.addShape(pres.shapes.RECTANGLE, { x: x + 0.04, y: top + 0.06 + p * (h - 0.22), w: w - 0.08, h: 0.1, fill: { color: i === 0 ? HEX.marker : (allMoved ? HEX.ink : "9AA4B0") }, line: i === 0 ? { color: HEX.ink, width: 0.75 } : { type: "none" }, objectName: `${nm}-tgt${i}` });
    }
    txt(s, "gold", { x: dx - 0.1, y: y + 2.05, w: 0.64, h: 0.3, fontSize: 14, color: HEX.ink, align: "center" });
  }
  pool(G.top, "Gold-moved (primary)", "Only the query's gold doc moves to p; the other 99 candidates stay as released", false, "A");
  rule(s, dx, 4.3, dw, "pool-rule");
  pool(4.45, "All-moved (secondary)", "All 100 docs rebuilt at p; needle distractors then differ only in the fact (easier)", true, "B");
}

// =========== 7 Baseline reproduction + statistics ===========
section("Results");
{
  const s = content("Baseline reproduction", "Our pipeline reproduces the paper within 2 points",
    "Before any position run, we pushed the original released documents through our own pipeline at all eight lengths and required the length-averaged accuracy to be within two points of LongEmbed's Table 2. Five of six match to within 0.5 points, and E5-Mistral passkey is 1.8 points lower. One more thing this showed: the 4k models lose the target in 8k to 32k documents simply because the encoder truncates the input, only 9 to 55 of 100 targets survive, which explains most of their aggregate loss. On the right, our statistics: 10,000 paired bootstrap resamples over queries, MEG as the primary test, Holm-corrected over all 22 cells, an exact McNemar test of P0 versus P50, and a permutation noise floor for PV.");
  const rows = [["", "Passkey", "Needle"], ["Model", "ours", "paper", "ours", "paper"],
    ["E5-Base + Tuning", "67.2", "67.3", "41.5", "41.5"],
    ["E5-RoPE + SelfExtend", "73.5", "73.5", "53.5", "53.5"],
    ["E5-Mistral + NTK", "92.0", "93.8", "67.2", "66.8"]];
  const NONE = { type: "none" };
  const tx = 0.95;
  s.addTable(rows.map((r, i) => r.map((c, j) => {
    const head = i <= 1;
    const o = { align: j >= 1 ? "center" : "left", fontFace: (head || j === 0 || j === 1 || j === 3) ? DEMI : BOOK, color: head ? HEX.graphite : (j === 2 || j === 4 ? HEX.graphite : HEX.ink), fill: { color: (!head && (j === 1 || j === 3)) ? HEX.wash : HEX.white } };
    if (i === 0 && j > 0) o.colspan = 2;
    o.border = [NONE, NONE, i === 1 ? { pt: 1.25, color: HEX.ink } : (i === 0 ? NONE : { pt: 0.75, color: HEX.rule }), NONE];
    return { text: c, options: o };
  })), { x: tx, y: G.top, w: 6.55, colW: [2.75, 0.95, 0.95, 0.95, 0.95], fontSize: 18, rowH: 0.56, valign: "middle", margin: [0.03, 0.06, 0.03, 0.06] });
  [HEX.base, HEX.rope, HEX.mistral].forEach((c, i) => swatch(s, G.x, G.top + 0.56 * (i + 2) + 0.28 - 0.11, c, "model-swatch" + i));
  txt(s, "Random (released) documents, Acc@1 averaged over 8 lengths, vs LongEmbed Table 2.", { x: G.x, y: 4.75, w: 6.65, h: 0.6, fontSize: 16, color: HEX.graphite });
  panel(s, G.x, 5.6, 6.65, 1.2, HEX.wash, "trunc-panel");
  txt(s, "4k models at 8k–32k: only 9–55 of 100 targets survive encoder truncation.", { x: G.x + 0.25, y: 5.6, w: 6.2, h: 1.2, fontSize: 19, demi: true, valign: "middle" });
  vrule(s, 7.65, G.top, 5.0, "stat-divider");
  txt(s, "Statistics", { x: 8.0, y: G.top, w: 4.7, h: 0.4, fontSize: 16, color: HEX.graphite });
  const pts = [
    ["10k", "paired bootstrap resamples; all positions of a query kept together"],
    ["Holm", "correction of the primary MEG test over all 22 (model, task, length) cells"],
    ["McNemar", "exact test, P0 vs P50"],
    ["Noise floor", "for PV: permute position labels within each query"],
  ];
  pts.forEach(([h, b], i) => {
    const y = 2.35 + i * 1.12;
    if (i > 0) rule(s, 8.0, y - 0.12, 4.73, "stat-rule" + i);
    txt(s, h, { x: 8.0, y, w: 1.85, h: 0.9, fontSize: 24, demi: true, valign: "middle" });
    txt(s, b, { x: 9.9, y, w: 2.83, h: 0.9, fontSize: 15, valign: "middle" });
  });
}

// =========== 8 H1: E5-Mistral needle ===========
{
  const s = content("H1 · E5-Mistral, needle", "A lost-in-the-middle U-shape that widens with length",
    "Now H1. Each panel is one length for E5-Mistral on needle; the x-axis is where we put the target, the dashed line is the released random-position accuracy. Accuracy recovers at the end, 88 to 100 percent at P100, so this is a true U-shape: MEG is positive with Holm-corrected p below 0.001 at all five lengths, and both Primacy and Recency are positive. And it widens with length: MEG goes from 13.3 at 1k to 19.0, 31.3, 52.7 and 51.7 at 16k. At 16k the middle collapses: P50 and P75 fall to 24 and 6 percent while P0 and P100 stay at 82 and 88.");
  img(s, "fig_mistral_needle.png", G.x, 1.65, G.w, 3.85, "E5-Mistral needle Acc@1 by target position at 1k, 2k, 4k, 8k and 16k tokens, with 95% CIs and the Random baseline.");
  rule(s, G.x, 5.62, G.w, "stats-rule");
  // dominant number
  txt(s, [hl("13.3 → 52.7", 44)], { x: G.x, y: 5.75, w: 4.6, h: 0.72 });
  txt(s, "MEG, 1k → 8k (51.7 at 16k)", { x: G.x, y: 6.45, w: 4.6, h: 0.35, fontSize: 16 });
  [["88–100%", "Acc@1 at P100: recency"], ["p < 0.001", "Holm, all 5 lengths"], ["6%", "P75 at 16k (P0 82%)"]].forEach(([v, l], i) => {
    const x = 5.6 + i * 2.42;
    txt(s, v, { x, y: 5.8, w: 2.35, h: 0.62, fontSize: 30, demi: true, color: HEX.mistral });
    txt(s, l, { x, y: 6.45, w: 2.35, h: 0.35, fontSize: 16 });
  });
}

// =========== 9 H1: 110M models ===========
{
  const s = content("H1 · 110M encoders, needle", "Strong primacy, but no recency",
    "The clearest effect overall is primacy: with the target as the first sentence, Acc@1 is 100 percent in 20 of our 22 cells, and 82 and 96 percent in the other two, E5-Mistral needle at 16k and 8k. But the two 110-million-parameter encoders do not recover at the end. On needle, P100 is 8 to 30 percent for E5-Base and 16 to 26 percent for E5-RoPE, the worst or near-worst position. So MEG supports H1 only for E5-Base at 2k and 4k, and is significantly negative for E5-RoPE at 1k and 2k. MEG alone understates the effect here: PV is 22 to 31 points, about three times its noise floor.");
  img(s, "fig_small_needle.png", G.x, 1.7, 8.2, 5.1, "Needle Acc@1 by target position for E5-Base and E5-RoPE at 1k, 2k, 4k.");
  const x = 9.2, w = G.r - x;
  txt(s, [hl("20 / 22", 54)], { x, y: G.top - 0.05, w, h: 0.9 });
  txt(s, "cells with P0 = 100% (all models; 82% / 96% in the other two)", { x, y: 2.7, w, h: 0.8, fontSize: 16 });
  rule(s, x, 3.65, w, "r1");
  txt(s, "8–30%", { x, y: 3.8, w, h: 0.6, fontSize: 34, demi: true, color: HEX.base });
  txt(s, "E5-Base needle at P100", { x, y: 4.42, w, h: 0.35, fontSize: 16 });
  txt(s, "16–26%", { x, y: 4.9, w, h: 0.6, fontSize: 34, demi: true, color: HEX.rope });
  txt(s, "E5-RoPE needle at P100", { x, y: 5.52, w, h: 0.35, fontSize: 16 });
  rule(s, x, 6.05, w, "r2");
  txt(s, "MEG < 0 for E5-RoPE at 1k, 2k", { x, y: 6.2, w, h: 0.5, fontSize: 18, demi: true });
}

// =========== 10 H1: passkey ===========
{
  const s = content("H1 · Passkey", "Passkey is near ceiling; losses appear at the end",
    "Passkey is close to ceiling for E5-RoPE and E5-Mistral at most lengths, so it shows little positional variation. E5-RoPE is at 100 percent everywhere except P100 at 4k, 88 percent; E5-Mistral only drops at the very end of 16k documents, to 80 percent. E5-Base shows the clearest effect, losing up to 44 points at P100 at 2k. The target sentence stands out from repetitive filler, so position matters less, and what is left is an end-of-document weakness rather than a middle one.");
  img(s, "fig_passkey.png", G.x, 1.65, G.w, 3.95, "Passkey Acc@1 by target position for all three models and lengths.");
  rule(s, G.x, 5.72, G.w, "pk-rule");
  const t = [
    ["E5-Base", [hl("−44 pts", 30), { text: " at P100, 2k (56%)", options: { fontSize: 18 } }], HEX.base],
    ["E5-RoPE", [{ text: "100% except P100 at 4k (88%)", options: { fontSize: 18 } }], HEX.rope],
    ["E5-Mistral", [{ text: "P100 = 80% at 16k", options: { fontSize: 18 } }], HEX.mistral],
  ];
  const cw = G.w / 3;
  t.forEach(([m, runs, c], i) => {
    const x = G.x + i * cw;
    swatch(s, x, 5.95, c, "pk-key" + i);
    txt(s, m, { x: x + 0.35, y: 5.86, w: cw - 0.5, h: 0.4, fontSize: 19, demi: true, color: c });
    txt(s, runs, { x, y: 6.3, w: cw - 0.2, h: 0.5, valign: "middle" });
  });
}

// =========== 11 H2 ===========
{
  const s = content("H2 · Length trend within each model", "Position effects grow with length for E5-Mistral",
    "For H2 we compare lengths within one model on needle; lengths have different queries, so each is bootstrapped independently. Left: Positional Variance with its noise floor dotted; right: MEG. Within E5-Mistral, PV rises from 7.6 at 1k to 24.5 at 4k, 28.6 at 8k and 32.9 at 16k; the increase from 1k to 16k is 25.3 points, confidence interval 19.2 to 31.2, and MEG grows by 38.3 points. For the 110M models the evidence is mixed: E5-Base PV increases from 1k to 2k and 4k, by 8.6 and 8.9, but E5-RoPE shows no significant change. So H2 is supported for the largest model on the task that is not at ceiling, but not in general.");
  img(s, "fig_h2.png", G.x, 1.7, 8.2, 5.1, "Positional variance and MEG versus document length for each model, needle task.");
  const x = 9.2, w = G.r - x;
  txt(s, "ΔPV, needle (95% CI)", { x, y: G.top, w, h: 0.38, fontSize: 16, color: HEX.graphite });
  txt(s, "E5-Mistral 1k→16k", { x, y: 2.3, w, h: 0.38, fontSize: 18, demi: true, color: HEX.mistral });
  txt(s, [hl("+25.3", 54)], { x, y: 2.7, w: 2.2, h: 0.9 });
  txt(s, "[19.2, 31.2]", { x: x + 2.25, y: 2.95, w: w - 2.25, h: 0.5, fontSize: 16, color: HEX.graphite, valign: "middle" });
  rule(s, x, 3.85, w, "h2r1");
  [["E5-Base 1k→4k", "+8.9", "[4.0, 13.9]", HEX.base], ["E5-RoPE 1k→4k", "+0.6", "[−5.8, 7.1]", HEX.rope]].forEach(([m, v, c, col], i) => {
    const y = 4.0 + i * 1.0;
    txt(s, m, { x, y, w: 2.2, h: 0.35, fontSize: 17, demi: true, color: col });
    txt(s, v, { x, y: y + 0.35, w: 2.0, h: 0.55, fontSize: 28, demi: true, color: col });
    txt(s, c, { x: x + 2.25, y: y + 0.4, w: w - 2.25, h: 0.45, fontSize: 16, color: HEX.graphite, valign: "middle" });
  });
  rule(s, x, 6.05, w, "h2r2");
  txt(s, "Supported for E5-Mistral; mixed for the 110M models", { x, y: 6.15, w, h: 0.65, fontSize: 17, demi: true });
}

// =========== 12 Is P0 = 100% an artefact? ===========
{
  const s = content("Control", "Is P0 = 100% an artefact? No",
    "A perfect score in almost every P0 cell called for checks. All embeddings have unit norm, query embeddings are bit-identical across conditions, the candidate order is identical, every rebuilt document has the same haystack and target as the released one, and recomputing the gold-moved scores from the cache reproduces the reported numbers. Most importantly, the effect is visible without any re-insertion. We grouped the untouched released documents by where the dataset generator happened to put the target. E5-Base needle accuracy is 91.7 percent when the target is in the first 10 percent of tokens, versus 44 to 48 percent after 40 percent. E5-RoPE drops from 100 to 43.5 percent in the last 10 percent, and E5-Mistral shows the same U-shape: 87.0 first, 61.5 to 71.7 in the middle, 82.1 last.");
  const checks = ["All embeddings unit-norm", "Query embeddings bit-identical across conditions", "Candidate order identical", "Haystack and target equal the released docs", "Recomputing from cache reproduces results"];
  checks.forEach((c, i) => {
    const y = G.top + i * 0.6;
    txt(s, "✓", { x: G.x, y, w: 0.35, h: 0.45, fontSize: 18, color: HEX.rope, fontFace: "Arial Unicode MS", valign: "middle" });
    txt(s, c, { x: G.x + 0.45, y, w: 4.6, h: 0.45, fontSize: 16, valign: "middle" });
  });
  rule(s, G.x, 4.95, 4.95, "nat-rule");
  txt(s, "Released docs, E5-Base needle:", { x: G.x, y: 5.1, w: 4.95, h: 0.35, fontSize: 16, color: HEX.graphite });
  txt(s, [
    hl("91.7%", 38), { text: " with target in first 10%", options: { fontSize: 17, breakLine: true } },
    { text: "vs ", options: { fontSize: 17 } }, { text: "44–48%", options: { fontSize: 26, fontFace: DEMI, color: HEX.base } }, { text: " after 40%", options: { fontSize: 17 } },
  ], { x: G.x, y: 5.5, w: 4.95, h: 1.3, paraSpaceAfter: 2 });
  txt(s, "Untouched released documents, grouped by where the dataset put the target", { x: 5.95, y: G.top, w: 6.78, h: 0.7, fontSize: 16, demi: true, color: HEX.graphite });
  img(s, "fig_natural_control.png", 5.95, 2.6, 6.78, 4.2, "Needle Acc@1 on untouched released documents, grouped by released target position.");
}

// =========== 13 Qualitative failures ===========
{
  const s = content("Qualitative failures", "Failures are near misses against a similar fact",
    "What do the failures look like? They are near misses against a distractor with a similar fact. For E5-Mistral at 8k, the question about the volume of a cone retrieves its gold document at P0 with cosine 0.716, rank 1. At P25 the gold falls to rank 4, 0.616, behind the document about the volume of a rectangular prism. For E5-Base at 4k, the American Civil War question ranks the gold first at P0, but fifth at P100, 0.719, a thousandth behind a document about the Battle of Waterloo. Moving the target lowers the gold score only slightly, but topical distractors are so close that ranks change a lot.");
  const ex = [
    { hdr: "E5-Mistral + NTK · needle 8k", q: "What is the formula for calculating the volume of a cone?",
      rows: [["P0", "rank 1", "0.716"], ["P25", "rank 4", "0.616"]], d: "Top-1 at P25: volume of a rectangular prism", ds: "0.654", col: HEX.mistral },
    { hdr: "E5-Base + Tuning · needle 4k", q: "When was the American Civil War fought?",
      rows: [["P0", "rank 1", "0.735"], ["P100", "rank 5", "0.719"]], d: "Top-1 at P100: the Battle of Waterloo", ds: "0.720", col: HEX.base },
  ];
  vrule(s, 6.67, G.top, 4.3, "fail-divider");
  ex.forEach((e, i) => {
    const x = i === 0 ? G.x : 6.95, w = 5.75;
    swatch(s, x, G.top + 0.08, e.col, "fail-key" + i);
    txt(s, e.hdr, { x: x + 0.35, y: G.top, w: w - 0.35, h: 0.38, fontSize: 17, demi: true, color: e.col });
    txt(s, "“" + e.q + "”", { x, y: 2.35, w, h: 0.95, fontSize: 21, italic: true });
    e.rows.forEach(([p, r, sc], j) => {
      const y = 3.45 + j * 0.72;
      const bad = j === 1;
      s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.95, h: 0.52, fill: { color: bad ? HEX.marker : HEX.white }, line: { color: HEX.ink, width: 1.25 }, objectName: `pos${i}${j}` });
      txt(s, p, { x, y, w: 0.95, h: 0.52, fontSize: 17, demi: true, align: "center", valign: "middle" });
      txt(s, [{ text: "gold ", options: { fontSize: 17 } }, { text: r, options: { fontSize: 24, fontFace: DEMI } }, { text: ", cosine " + sc, options: { fontSize: 17 } }], { x: x + 1.2, y: y - 0.06, w: w - 1.2, h: 0.62, valign: "middle" });
    });
    txt(s, [{ text: e.d, options: { breakLine: true } }, { text: "cosine " + e.ds, options: { fontFace: DEMI } }], { x, y: 5.05, w, h: 0.9, fontSize: 17, color: HEX.graphite });
  });
  panel(s, G.x, 6.18, G.w, 0.62, HEX.wash, "fail-take");
  txt(s, "The gold score moves only slightly; topical distractors are close, so the rank changes a lot.", { x: G.x + 0.25, y: 6.18, w: G.w - 0.5, h: 0.62, fontSize: 18, demi: true, valign: "middle" });
}

// =========== 14 Limitations ===========
section("Conclusion");
{
  const s = content("Discussion and limitations", "What these results do and do not show",
    "Four limits. First, our claims are within-model: the three models differ in size, architecture and extension method at once, so we describe the recency difference but do not attribute it; one plausible factor is that E5-Mistral's last-token pooling sees the end of the text directly. Second, scale: 50 queries per cell, so one query is two points and intervals are often plus or minus 10 to 15 points. Third, both tasks are synthetic with one short, clearly delimited target, and MEG is coarse: it can be negative for a strongly position-dependent model, so read it with Primacy and Recency. Fourth, data terms: LongEmbed states no license, and the needle haystacks are copyrighted essays, so we release generation code and seeds, not modified documents.");
  const L = [
    ["Within- vs cross-model", "Models differ in size, architecture and extension method; the recency difference is described, not attributed (last-token pooling is one candidate)."],
    ["Scale", "50 queries per cell: one query = 2 points; CIs often ±10–15 points."],
    ["Synthetic tasks, coarse MEG", "One short target per doc; MEG can be negative for a position-dependent model, so read it with Primacy and Recency."],
    ["Data terms", "LongEmbed states no license; needle essays are copyrighted, so we release code and seeds, not documents."],
  ];
  vrule(s, 6.67, G.top, 4.95, "lim-v");
  rule(s, G.x, 4.3, G.w, "lim-h");
  L.forEach(([h, b], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = col ? 6.95 : G.x, y = row ? 4.55 : G.top;
    txt(s, h, { x, y, w: 5.75, h: 0.45, fontSize: 23, demi: true });
    txt(s, b, { x, y: y + 0.6, w: 5.75, h: 1.6, fontSize: 18 });
  });
}

// =========== 15 Conclusion ===========
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: secTitle });
  txt(s, "Conclusion", { x: 0.9, y: 0.55, w: 11.5, h: 0.4, fontSize: 18, color: HEX.marker });
  txt(s, [
    { text: "Target position changes accuracy by up to ", options: { color: HEX.white } },
    { text: "92 points", options: { color: HEX.ink, highlight: HEX.marker } },
  ], { x: 0.9, y: 1.0, w: 11.8, h: 0.85, fontSize: 34, demi: true });
  const pts = [
    "All three models retrieve almost perfectly when the target comes first (P0 = 100% in 20 of 22 cells).",
    "E5-Mistral also favours the end: a lost-in-the-middle gap of about 50 points at 8k–16k.",
    "The 110M encoders lose most targets placed at the end (primacy without recency).",
    "H2 holds for E5-Mistral needle; mixed for the 110M models.",
    "Aggregate random-position scores hide this: report position-resolved accuracy.",
  ];
  txt(s, pts.map((p, i) => ({ text: p, options: { bullet: { indent: 18 }, breakLine: i < pts.length - 1, fontFace: i === pts.length - 1 ? DEMI : BOOK, color: i === pts.length - 1 ? HEX.marker : HEX.white } })), { x: 0.9, y: 2.15, w: 7.2, h: 4.3, fontSize: 19, paraSpaceAfter: 12 });
  panel(s, 8.55, 2.15, 3.95, 4.3, HEX.slate, "contrib-panel");
  txt(s, "Author contributions", { x: 8.85, y: 2.35, w: 3.4, h: 0.45, fontSize: 20, demi: true, color: HEX.white });
  txt(s, [
    { text: "Yuk Wan Jong (Tom)", options: { fontFace: DEMI, breakLine: true } }, { text: "design, position code, baseline, GPU pipeline and runs, sanity checks", options: { color: HEX.mist, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Darren Tan Zhi Jie", options: { fontFace: DEMI, breakLine: true } }, { text: "GPU booking, runtime estimates, test runs, embedding cache", options: { color: HEX.mist, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Karif Ng", options: { fontFace: DEMI, breakLine: true } }, { text: "metrics and statistics, plots, failure cases, citations", options: { color: HEX.mist } },
  ], { x: 8.85, y: 2.9, w: 3.4, h: 3.0, fontSize: 15, color: HEX.white });
  txt(s, "Draft: team to confirm", { x: 8.85, y: 5.95, w: 3.4, h: 0.35, fontSize: 14, italic: true, color: HEX.mist });
  txt(s, "Thank you", { x: 0.9, y: 6.6, w: 6, h: 0.5, fontSize: 24, demi: true, color: HEX.white });
  const n = "To conclude: moving one target sentence within its document changes retrieval accuracy by up to 92 points. All three LongEmbed models retrieve almost perfectly when the target comes first. The 7B E5-Mistral also favours the end and develops a lost-in-the-middle gap of about 50 points at 8k to 16k, while the 110M encoders lose most targets placed at the end. H2 holds for E5-Mistral on needle and is mixed for the smaller models. Aggregate random-position scores hide all of this, so we recommend that long-context retrieval benchmarks report position-resolved accuracy. Contributions are listed on the right; this is a draft for the team to confirm. Thank you.";
  s.addNotes(n); notes.push({ title: "Conclusion", note: n });
}

// =========== 16 Appendix E: fine-grained position sweep ===========
// slide16(fineChartPath, bullets)
//   fineChartPath: PNG in charts/ (or absolute path); bullets: 2-3 short strings.
//   If the chart file is missing, the chart area shows a dashed placeholder; if
//   bullets is empty, the results column shows placeholder lines. Layout:
//   chart area x 0.6..8.55, y 3.35..6.8; results column x 8.95..12.73.
function slide16(fineChartPath, bullets) {
  section("Appendix");
  const s = content("Appendix E · Extension", "Fine-grained position sweep (exploratory)",
    "After the main analysis we added six positions: 2, 5, 10, 90, 95 and 98 percent. The chart shows E5-Mistral on needle. The advantage of the start is only the very first sentence: at 8k tokens accuracy is 96 percent at P0 but drops to 2 percent at P5, lower than the middle, and then climbs back towards the end. The scores explain it: the gold document's similarity dips just below the best distractor. For the 110M models, E5-RoPE declines smoothly and E5-Base is irregular. The five positions we share with the main grid reproduce exactly, but this sweep was not pre-registered, so we treat it as descriptive. Details are in Appendix E of the report.");
  txt(s, "Six extra positions (2, 5, 10, 90, 95, 98%) show how far the edge advantage reaches.", { x: G.x, y: G.top - 0.05, w: G.w, h: 0.75, fontSize: 19 });
  // 5 main positions + 15 finer ones
  const tx = 1.0, tw = 11.33, ty = 2.95;
  // ink = the five positions measured so far; highlighter = the denser grid
  s.addShape(pres.shapes.RECTANGLE, { x: tx, y: ty - 0.025, w: tw, h: 0.05, fill: { color: HEX.rule }, line: { type: "none" }, objectName: "fine-track-line" });
  // the 11 positions actually measured: 5 from the main grid (ink) + 6 added (highlighter)
  [0, 2, 5, 10, 25, 50, 75, 90, 95, 98, 100].forEach((p, i) => {
    const main = p % 25 === 0, d = main ? 0.3 : 0.18;
    s.addShape(pres.shapes.OVAL, { x: tx + p / 100 * tw - d / 2, y: ty - d / 2, w: d, h: d, fill: { color: main ? HEX.ink : HEX.marker }, line: main ? { type: "none" } : { color: HEX.ink, width: 0.75 }, objectName: (main ? "main-dot" : "fine-dot") + i });
  });
  const area = { x: G.x, y: 3.35, w: 7.95, h: 3.45 };
  const hasChart = !!fineChartPath && fs.existsSync(chartPath(fineChartPath));
  if (hasChart) {
    img(s, fineChartPath, area.x, area.y, area.w, area.h, "Fine-grained position sweep: Acc@1 by target position.");
  } else {
    s.addShape(pres.shapes.RECTANGLE, { x: area.x, y: area.y, w: area.w, h: area.h, fill: { color: HEX.wash }, line: { color: HEX.graphite, width: 1.25, dashType: "dash" }, objectName: "fine-chart-placeholder" });
    txt(s, "Results pending: filled in later", { x: area.x + 0.4, y: area.y + 1.05, w: area.w - 0.8, h: 0.6, fontSize: 28, demi: true, align: "center" });
    txt(s, "A separate exploratory run is in progress. No numbers are shown until it finishes.", { x: area.x + 0.4, y: area.y + 1.75, w: area.w - 0.8, h: 0.7, fontSize: 17, color: HEX.graphite, align: "center" });
  }
  const bx = 8.95, bw = G.r - bx;
  txt(s, "Results", { x: bx, y: area.y, w: bw, h: 0.4, fontSize: 18, demi: true });
  const list = (bullets || []).filter(Boolean).slice(0, 3);
  if (list.length) {
    txt(s, list.map((b, i) => ({ text: b, options: { bullet: { indent: 16 }, breakLine: i < list.length - 1 } })), { x: bx, y: area.y + 0.55, w: bw, h: area.h - 0.55, fontSize: 17, paraSpaceAfter: 10 });
  } else {
    for (let i = 0; i < 3; i++) {
      const y = area.y + 0.65 + i * 0.95;
      rule(s, bx, y - 0.1, bw, "fine-bullet-rule" + i);
      txt(s, "Result pending", { x: bx, y, w: bw, h: 0.4, fontSize: 16, italic: true, color: HEX.graphite, objectName: "fine-bullet-placeholder" + i });
    }
  }
  return s;
}
slide16(FINE_CHART, FINE_BULLETS);

(async () => {
  const f = path.join(OUT, "positional_bias_talk.pptx");
  await pres.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  let md = "# Speaker notes: Lost in the Middle of the Embedding? Position-Controlled Evaluation of Long-Context Embedding Models\n\nTarget length: about 8–10 minutes (roughly 35–45 s per slide). Slide order, terminology and numbers follow the report draft (report/main.tex); sources: results/goldmoved/*, analysis/tables/*, analysis/p0_diagnostics.txt.\n\n";
  notes.forEach((n, i) => { md += `## Slide ${i + 1}: ${n.title}\n\n${n.note}\n\n`; });
  fs.writeFileSync(path.join(OUT, "speaker_notes.md"), md);
  console.log("ok", f, notes.length);
})();
