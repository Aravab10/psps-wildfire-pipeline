const pptxgen = require("pptxgenjs");
const path = require("path");
const FIG = (n) => path.resolve(__dirname, "..", "figures", n);

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";            // 13.3 x 7.5
p.author = "Arav Bhanushali";
p.title = "PSPS & Wildfire Ignitions — Research Progress";

// palette (tied to the figure colors)
const DARK = "16213E", RED = "C0392B", NAVY = "1F3B73", GOLD = "E1B12C",
      GREEN = "1E8449", GREY = "5B6472", INK = "1B1B2F", SOFT = "EEF2F8",
      WHITE = "FFFFFF", MIST = "9AA4B2";
const HEAD = "Georgia", BODY = "Calibri";
const sh = () => ({ type: "outer", color: "000000", blur: 7, offset: 3, angle: 135, opacity: 0.16 });
const W = 13.3, H = 7.5;

function kicker(s, txt, color = GOLD, x = 0.6, y = 0.5) {
  s.addText(txt, { x, y, w: 8, h: 0.3, fontFace: BODY, fontSize: 12, bold: true,
    color, charSpacing: 3, margin: 0 });
}
function fitImg(s, file, ratio, x, y, maxW, maxH) {
  let w = maxW, h = w / ratio;
  if (h > maxH) { h = maxH; w = h * ratio; }
  s.addImage({ path: file, x: x + (maxW - w) / 2, y: y + (maxH - h) / 2, w, h });
  return { w, h };
}

/* ---------------- Slide 1 — Title ---------------- */
let s = p.addSlide(); s.background = { color: DARK };
// data-motif: three small bars
s.addShape(p.shapes.RECTANGLE, { x: 11.3, y: 1.05, w: 0.34, h: 1.5, fill: { color: NAVY } });
s.addShape(p.shapes.RECTANGLE, { x: 11.74, y: 0.7, w: 0.34, h: 1.85, fill: { color: GOLD } });
s.addShape(p.shapes.RECTANGLE, { x: 12.18, y: 1.45, w: 0.34, h: 1.1, fill: { color: RED } });
kicker(s, "RESEARCH PROGRESS REVIEW", GOLD, 0.7, 1.05);
s.addText("Public Safety Power Shutoffs\n& Wildfire Ignitions", {
  x: 0.7, y: 1.5, w: 10.5, h: 2.1, fontFace: HEAD, fontSize: 40, bold: true,
  color: WHITE, lineSpacingMultiple: 1.02 });
s.addText("A causal pipeline — what's built, what it shows, and where it can go", {
  x: 0.7, y: 3.55, w: 10.6, h: 0.6, fontFace: BODY, fontSize: 18, color: MIST });
s.addText([
  { text: "Estimating whether — and where — de-energization prevents human-caused ignitions,", options: { breakLine: true } },
  { text: "and whether it changes the odds a fire escapes to > 400 ha.", options: {} },
], { x: 0.7, y: 4.7, w: 11, h: 0.9, fontFace: BODY, fontSize: 14, color: "C7D0DE", lineSpacingMultiple: 1.1 });
s.addText([
  { text: "Arav Bhanushali", options: { bold: true, color: WHITE } },
  { text: "    ·    prepared for M. Reza Alizadeh", options: { color: MIST } },
], { x: 0.7, y: 6.5, w: 11, h: 0.4, fontFace: BODY, fontSize: 14 });

/* ---------------- Slide 2 — The question & the trap ---------------- */
s = p.addSlide(); s.background = { color: WHITE };
kicker(s, "THE PROBLEM", RED);
s.addText("The question — and why it's hard", {
  x: 0.6, y: 0.78, w: 12, h: 0.7, fontFace: HEAD, fontSize: 30, bold: true, color: INK });
s.addText([
  { text: "The identification challenge:  ", options: { bold: true, color: RED } },
  { text: "utilities cut power ", options: {} },
  { text: "because", options: { italic: true, bold: true } },
  { text: " conditions are extreme. PSPS days are the worst fire-weather days — so a naive PSPS-vs-normal comparison confounds the shutoff with the weather that triggered it.", options: {} },
], { x: 0.6, y: 1.55, w: 12.1, h: 0.95, fontFace: BODY, fontSize: 15, color: "33384A", lineSpacingMultiple: 1.08 });
fitImg(s, FIG("fig1_confounding.png"), 2.694, 0.7, 2.7, 11.9, 4.0);
s.addText("Synthetic demonstration: even causes PSPS cannot touch (lightning) look hugely different in a naive comparison — that gap is pure confounding. A fixed-effects design removes it.",
  { x: 0.7, y: 6.85, w: 11.9, h: 0.5, fontFace: BODY, fontSize: 11, italic: true, color: GREY });

/* ---------------- Slide 3 — What's built ---------------- */
s = p.addSlide(); s.background = { color: WHITE };
kicker(s, "CURRENT STATUS", NAVY);
s.addText("What's built: data, pipeline, and where it stands", {
  x: 0.6, y: 0.78, w: 12.3, h: 0.7, fontFace: HEAD, fontSize: 28, bold: true, color: INK });

const cards = [
  ["FOD-Attributes", "Wildfire ignitions, cause-coded, 1992–2020 (Zenodo). Filtered to powerline / other-human / lightning.", NAVY],
  ["CPUC + utility PSPS", "De-energization polygons & windows, 2018–present. Maps to grid cells × days.", RED],
  ["gridMET weather", "Wind, RH, ERC, temperature → the fire-weather drivers and treatment confounders.", GOLD],
];
cards.forEach((c, i) => {
  const x = 0.6 + i * 4.12;
  s.addShape(p.shapes.RECTANGLE, { x, y: 1.7, w: 3.85, h: 2.0, fill: { color: SOFT }, line: { color: "D9E0EC", width: 1 }, shadow: sh() });
  s.addShape(p.shapes.RECTANGLE, { x, y: 1.7, w: 0.12, h: 2.0, fill: { color: c[2] } });
  s.addText(c[0], { x: x + 0.3, y: 1.85, w: 3.4, h: 0.45, fontFace: BODY, fontSize: 16, bold: true, color: INK });
  s.addText(c[1], { x: x + 0.3, y: 2.32, w: 3.4, h: 1.3, fontFace: BODY, fontSize: 12.5, color: "474D5E", lineSpacingMultiple: 1.05 });
});
s.addText("Unit of analysis:  10 km grid cell  ×  fire-season day", {
  x: 0.6, y: 3.95, w: 12, h: 0.4, fontFace: BODY, fontSize: 14, bold: true, color: NAVY });

// pipeline + status
s.addText("Pipeline (Python package):", { x: 0.6, y: 4.55, w: 6, h: 0.35, fontFace: BODY, fontSize: 14, bold: true, color: INK });
s.addText([
  { text: "simulate", options: { bold: true } }, { text: "  ground-truth data generator", options: { color: "474D5E" }, },
].concat([
  { text: "\nestimators", options: { bold: true, breakLine: false } }, { text: "  DiD · event study · RD · escape", options: { color: "474D5E" } },
  { text: "\nheterogeneity", options: { bold: true } }, { text: "  causal forest + averted map", options: { color: "474D5E" } },
  { text: "\nfigures · run", options: { bold: true } }, { text: "  one-command reproducible run", options: { color: "474D5E" } },
]), { x: 0.7, y: 4.9, w: 6.4, h: 2.0, fontFace: "Consolas", fontSize: 12.5, color: INK, lineSpacingMultiple: 1.25 });

const badges = [["BUILT", GREEN], ["VALIDATED", NAVY], ["REAL-DATA MERGE — NEXT", RED]];
badges.forEach((b, i) => {
  const y = 4.95 + i * 0.62;
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 7.6, y, w: 5.1, h: 0.5, rectRadius: 0.08, fill: { color: b[1] } });
  s.addText(b[0], { x: 7.6, y, w: 5.1, h: 0.5, align: "center", valign: "middle", fontFace: BODY, fontSize: 13, bold: true, color: WHITE, margin: 0 });
});
s.addText("Validated end-to-end on synthetic data calibrated to these sources, with a known effect baked in. Swapping in the real merge is the immediate next step.",
  { x: 7.6, y: 6.85, w: 5.1, h: 0.5, fontFace: BODY, fontSize: 10.5, italic: true, color: GREY, lineSpacingMultiple: 1.0 });

/* ---------------- Slide 4 — Methodology + validation ---------------- */
s = p.addSlide(); s.background = { color: WHITE };
kicker(s, "METHODOLOGY", NAVY);
s.addText("Four designs — validated against known truth", {
  x: 0.6, y: 0.78, w: 12, h: 0.7, fontFace: HEAD, fontSize: 28, bold: true, color: INK });
s.addText([
  { text: "Naive comparison", options: { bold: true, bullet: true, breakLine: true } },
  { text: "the confounded baseline (shown only to motivate)", options: { color: "474D5E", breakLine: true } },
  { text: "Two-way FE difference-in-differences", options: { bold: true, bullet: true, breakLine: true } },
  { text: "cell + day fixed effects, clustered SEs", options: { color: "474D5E", breakLine: true } },
  { text: "Event study", options: { bold: true, bullet: true, breakLine: true } },
  { text: "dynamic effects; tests pre-trends & displacement", options: { color: "474D5E", breakLine: true } },
  { text: "Fuzzy boundary RD", options: { bold: true, bullet: true, breakLine: true } },
  { text: "cells just inside vs outside the cut — weather-balanced", options: { color: "474D5E", breakLine: true } },
  { text: "Escape model", options: { bold: true, bullet: true, breakLine: true } },
  { text: "handles selection on a post-treatment variable", options: { color: "474D5E" } },
], { x: 0.6, y: 1.7, w: 4.7, h: 4.8, fontFace: BODY, fontSize: 13.5, color: INK, paraSpaceAfter: 5, lineSpacingMultiple: 0.98 });
fitImg(s, FIG("fig3_validation.png"), 2.097, 5.4, 1.6, 7.5, 4.6);
s.addText("Blue = estimate (95% CI)   ·   red ◆ = true effect baked into the simulation.  Every design lands on its truth — including placebo causes at ~0.",
  { x: 5.5, y: 6.5, w: 7.3, h: 0.7, fontFace: BODY, fontSize: 11.5, italic: true, color: GREY, align: "center", lineSpacingMultiple: 1.0 });

/* ---------------- Slide 5 — Demonstration: event study ---------------- */
s = p.addSlide(); s.background = { color: WHITE };
kicker(s, "WHAT IT SHOWS", RED);
s.addText("Ignitions collapse exactly at de-energization", {
  x: 0.6, y: 0.78, w: 12, h: 0.7, fontFace: HEAD, fontSize: 28, bold: true, color: INK });
fitImg(s, FIG("fig2_event_study.png"), 1.9, 0.5, 1.7, 8.1, 4.9);
const stats = [
  ["−97.5%", "DiD effect on powerline ignitions (t = −32)", RED],
  ["flat", "pre-trend → no anticipation, design is clean", GREEN],
  ["+ rebound", "re-energization bump → real displacement risk", GOLD],
];
stats.forEach((st, i) => {
  const y = 1.85 + i * 1.6;
  s.addShape(p.shapes.RECTANGLE, { x: 9.0, y, w: 3.7, h: 1.4, fill: { color: SOFT }, line: { color: "D9E0EC", width: 1 }, shadow: sh() });
  s.addShape(p.shapes.RECTANGLE, { x: 9.0, y, w: 0.12, h: 1.4, fill: { color: st[2] } });
  s.addText(st[0], { x: 9.2, y: y + 0.12, w: 3.4, h: 0.6, fontFace: HEAD, fontSize: 26, bold: true, color: st[2], margin: 0 });
  s.addText(st[1], { x: 9.22, y: y + 0.74, w: 3.35, h: 0.6, fontFace: BODY, fontSize: 12, color: "474D5E", margin: 0, lineSpacingMultiple: 1.0 });
});

/* ---------------- Slide 6 — Escape trap ---------------- */
s = p.addSlide(); s.background = { color: WHITE };
kicker(s, "AN INSIGHT THAT ADDS VALUE", RED);
s.addText("Measuring \u201Cescape\u201D the naive way misleads", {
  x: 0.6, y: 0.78, w: 12, h: 0.7, fontFace: HEAD, fontSize: 28, bold: true, color: INK });
fitImg(s, FIG("fig5_escape.png"), 2.703, 0.7, 1.7, 11.9, 3.9);
s.addText([
  { text: "Why:  ", options: { bold: true, color: RED } },
  { text: "escape is defined only ", options: {} },
  { text: "given an ignition", options: { italic: true } },
  { text: " — a post-treatment variable. De-energization removes powerline ignitions, so the surviving PSPS-day fires are a different cause/weather mix (mostly lightning). The right target is escapes ", options: {} },
  { text: "averted", options: { bold: true } },
  { text: " = prevented ignitions × their conditional escape risk.", options: {} },
], { x: 0.7, y: 5.75, w: 11.9, h: 1.4, fontFace: BODY, fontSize: 14, color: "33384A", lineSpacingMultiple: 1.1 });

/* ---------------- Slide 7 — Where I add value ---------------- */
s = p.addSlide(); s.background = { color: DARK };
kicker(s, "WHERE I ADD VALUE  ·  BEYOND THE EXISTING IMPLEMENTATION", GOLD);
s.addText("Three directions with real leverage", {
  x: 0.6, y: 0.82, w: 12, h: 0.7, fontFace: HEAD, fontSize: 28, bold: true, color: WHITE });
const dirs = [
  ["01", "Right outcome + displacement", "Estimate effects on powerline-specific ignitions (not all-human, which dilutes toward zero), and quantify the re-energization rebound — the policy-relevant tradeoff utilities actually face.", RED],
  ["02", "Escape, done correctly", "Avoid the collider: estimate escapes averted via prevented ignitions, and use the boundary RD for the cleanest weather-balanced contrast on the escape margin.", GOLD],
  ["03", "Heterogeneity → targeting", "Causal forest to map where shutoffs avert the most ignitions, and extend coverage to 2021–2022 (CAL FIRE) to fix the FOD/PSPS temporal mismatch.", "4F9D69"],
];
dirs.forEach((d, i) => {
  const x = 0.6 + i * 4.12;
  s.addShape(p.shapes.RECTANGLE, { x, y: 1.75, w: 3.85, h: 4.05, fill: { color: "1E2A4A" }, line: { color: "2C3A60", width: 1 }, shadow: sh() });
  s.addShape(p.shapes.RECTANGLE, { x, y: 1.75, w: 3.85, h: 0.14, fill: { color: d[3] } });
  s.addText(d[0], { x: x + 0.28, y: 2.0, w: 1.5, h: 0.8, fontFace: HEAD, fontSize: 34, bold: true, color: d[3], margin: 0 });
  s.addText(d[1], { x: x + 0.28, y: 2.85, w: 3.35, h: 0.8, fontFace: BODY, fontSize: 16, bold: true, color: WHITE, margin: 0, lineSpacingMultiple: 0.95 });
  s.addText(d[2], { x: x + 0.28, y: 3.66, w: 3.35, h: 2.0, fontFace: BODY, fontSize: 12.5, color: "C7D0DE", margin: 0, lineSpacingMultiple: 1.08 });
});
s.addText("Each is methodological, not just \u201Crun more data\u201D — it sharpens what the estimate means.", {
  x: 0.6, y: 6.05, w: 12, h: 0.5, fontFace: BODY, fontSize: 13, italic: true, color: MIST });

/* ---------------- Slide 8 — Next steps & discussion ---------------- */
s = p.addSlide(); s.background = { color: DARK };
kicker(s, "PATH FORWARD", GOLD);
s.addText("Immediate next steps", {
  x: 0.6, y: 0.82, w: 12, h: 0.7, fontFace: HEAD, fontSize: 30, bold: true, color: WHITE });
const steps = [
  ["Wire the real merge", "Connect FOD + CPUC PSPS polygons + gridMET to the existing interfaces (the pipeline already expects this schema)."],
  ["Re-run + stress-test", "All four designs on real data, plus robustness: RD bandwidths, placebo causes, pre-trend checks, alternative clustering."],
  ["Quantify & map", "Report ignitions averted with CIs, the escape-averted accounting, and the prioritization map of where PSPS helps most."],
];
steps.forEach((st, i) => {
  const y = 1.85 + i * 1.15;
  s.addShape(p.shapes.OVAL, { x: 0.7, y, w: 0.7, h: 0.7, fill: { color: GOLD } });
  s.addText(String(i + 1), { x: 0.7, y, w: 0.7, h: 0.7, align: "center", valign: "middle", fontFace: HEAD, fontSize: 22, bold: true, color: DARK, margin: 0 });
  s.addText(st[0], { x: 1.7, y: y - 0.02, w: 10.8, h: 0.45, fontFace: BODY, fontSize: 17, bold: true, color: WHITE, margin: 0 });
  s.addText(st[1], { x: 1.7, y: y + 0.42, w: 10.8, h: 0.6, fontFace: BODY, fontSize: 13, color: "C7D0DE", margin: 0, lineSpacingMultiple: 1.05 });
});
s.addShape(p.shapes.RECTANGLE, { x: 0.7, y: 5.65, w: 12, h: 1.2, fill: { color: "1E2A4A" }, line: { color: "2C3A60", width: 1 } });
s.addShape(p.shapes.RECTANGLE, { x: 0.7, y: 5.65, w: 0.12, h: 1.2, fill: { color: RED } });
s.addText([
  { text: "For discussion:  ", options: { bold: true, color: GOLD } },
  { text: "Which extension is the best fit for the project's goals, how should scope split with the existing implementation, and what's the data-access path for 2021–2022 coverage?", options: { color: "E6EAF2" } },
], { x: 1.0, y: 5.78, w: 11.5, h: 1.0, fontFace: BODY, fontSize: 14, valign: "middle", lineSpacingMultiple: 1.08 });

p.writeFile({ fileName: path.resolve(__dirname, "PSPS_Research_Progress.pptx") })
  .then(f => console.log("wrote", f));
