# PSPS → Wildfire Ignitions — Meeting Brief & Talk Track

**Audience:** M. Reza Alizadeh · **Length:** 5–7 minutes · **Goal:** show understanding, initiative, and a meaningful path forward.

---

## The honesty frame (read this first)

Everything in the deck runs on **synthetic data I generated**, calibrated to the *structure* of the real datasets (FOD, CPUC PSPS, gridMET), with a **known true effect baked in**. I have **not** run this on real wildfire data yet.

Present it exactly that way. The pitch is:

> *"I built and validated a complete causal pipeline. It recovers a known ground-truth effect on calibrated synthetic data, which proves the estimators are correctly specified. Wiring in the real FOD + CPUC + gridMET merge is my immediate next step."*

This is a **strength**, not a hedge: validating estimators on data with a known answer is exactly how a careful researcher de-risks a design before trusting it on messy real data. Never imply a number came from real fires.

---

## Talk track (slide by slide)

**1 · Title (15s).** "This is a progress review on the PSPS–wildfire ignition project — what I've built, what it shows, and where I think it can add value beyond what's already implemented."

**2 · The problem (60s).** Two estimands: (1) do shutoffs prevent ignitions, and how many; (2) do they change whether a fire *escapes* to >400 ha. The hard part is identification: utilities cut power *because* conditions are extreme, so PSPS days are the worst fire-weather days. A naive comparison confounds the shutoff with the weather that triggered it. *Point at the figure:* even lightning — which PSPS physically cannot affect — looks 114% different in the naive comparison. That gap is pure confounding. The fixed-effects design on the right removes it: placebo causes collapse to zero.

**3 · What's built (75s).** Three data sources, gridded to cell × fire-season day. The pipeline is a small Python package — a ground-truth simulator, four estimators, a heterogeneity layer, and a one-command reproducible run. Status: built, validated, and the real-data merge is the next step. Be explicit: "I validated end-to-end on synthetic data with a known effect; swapping in the real merge is what's next."

**4 · Methodology + validation (75s).** Walk the four designs briefly: naive (baseline only), two-way FE DiD, event study, fuzzy boundary RD, plus an escape model. Then the centerpiece: "Because I know the true effect, I can check the estimators recover it. Blue is each estimate with its CI; red diamond is the truth. Every design lands on its truth — including placebos at zero. The RD is noisier, as expected for a local design — its CI is wide but covers the truth."

**5 · What it shows (60s).** The event study is the cleanest single result. Flat pre-trend → no anticipation (validates the design). Sharp drop exactly at de-energization. And a rebound right after power returns — a real *displacement* signal worth measuring. Headline DiD effect on powerline-specific ignitions: −97.5% (t = −32).

**6 · The escape insight (60s).** This is where I start adding value. Measuring "escape" naively says PSPS days are *more* dangerous (+20pp). That's a trap: escape is only defined *given an ignition* — a post-treatment variable. De-energization removes the powerline ignitions, so the surviving PSPS-day fires are a different cause mix (mostly lightning). The right target is escapes **averted** = prevented ignitions × their conditional escape risk.

**7 · Where I add value (75s).** Three directions, each methodological — not just "run more data":
1. **Right outcome + displacement** — powerline-specific ignitions (all-human dilutes the effect toward zero), and quantify the re-energization rebound.
2. **Escape, done correctly** — avoid the collider; estimate escapes averted; use the boundary RD for the cleanest contrast.
3. **Heterogeneity → targeting** — causal forest to map where shutoffs avert the most ignitions, and extend past 2020 (CAL FIRE) to fix the FOD/PSPS temporal mismatch.

**8 · Next steps + discussion (30s).** Wire the real merge → re-run with robustness → quantify averted ignitions and the prioritization map. Then open the floor: which extension best fits the project, how to split scope with the existing implementation, and the data path for 2021–2022.

---

## The four methodological insights (your differentiators — be ready to defend)

1. **Outcome definition.** PSPS can only prevent *equipment/powerline* sparks. Lumping in arson, campfires, vehicles, debris burns dilutes the measured effect toward zero and misattributes effect to causes PSPS can't touch. A de-energized line physically cannot spark, so the true effect on that cause is ≈ −100%.
2. **Temporal mismatch.** FOD ends 2020 but the big PSPS years are 2019–2022. In the core data the treated period is effectively just 2019–2020 — only ~2 seasons — which limits power. Honest scoping or a supplementary source (CAL FIRE) is needed.
3. **Escape conditioning / collider.** P(large | ignition) conditions on ignition, which treatment changes. Comparing escape rates across PSPS status selects on a different cause/weather mix → biased. Reframe as escapes averted.
4. **Design ranking.** Boundary RD is the cleanest (weather-balanced just inside vs outside the cut). DiD's parallel-trends assumption is the shakiest, because circuits are de-energized precisely *because* they're high-risk. Use RD as the credibility check on DiD.

---

## Anticipated questions

- **"Is this real data?"** No — synthetic, calibrated to the real datasets' structure, with a known effect so I can validate the estimators. Real merge is next. *(Say this proactively; don't get caught.)*
- **"Why does the RD overshoot −100%?"** Local-linear fit on rare counts; the fitted discontinuity slightly exceeds the below-cutoff mean. The point estimate is noisy but the CI comfortably covers complete elimination. It's a robustness check on the DiD, not the headline.
- **"Why powerline-specific, not all ignitions?"** PSPS can't affect arson/campfires/lightning. Including them attenuates the effect and invites misattribution — the all-human DiD reads −52% vs the powerline −97.5%.
- **"Isn't parallel trends violated?"** Likely, since high-risk circuits are selected for shutoff. That's why I lead with the event-study pre-trend check and the boundary RD as a design that doesn't lean on parallel trends.
- **"What about spillovers / displacement?"** The re-energization rebound is exactly that — I measure it in event time rather than assuming it away.
- **"How would you get causal estimates of escape?"** Not from a naive conditional comparison. Estimate ignitions averted, attach conditional escape risk under matched weather, and report escapes averted with uncertainty.
- **"Power / sample size?"** Ignitions are rare and the treated window is short (2019–2020 in FOD). I'd report this honestly, widen the window with CAL FIRE, and lean on the RD/event-study where identification is cleanest.

---

## What's in the package

```
psps_project/
  psps/simulate.py        ground-truth data generator (documented true effects)
  psps/estimators.py      naive, TWFE DiD, event study, fuzzy RD, escape models
  psps/heterogeneity.py   causal forest CATE + interpretable averted-ignition map
  psps/figures.py         the six figures
  psps/run.py             `python -m psps.run`  (or `--fast` to skip the forest)
  figures/                fig1–fig6 PNGs
  outputs/                results_summary.csv, event_study.csv, cached CATE/averted
  deck/PSPS_Research_Progress.pptx
```

**Headline synthetic results (validation that the pipeline works):**

| Design | Outcome | Estimate | Truth |
|---|---|---|---|
| Naive | powerline | −91% | (confounded) |
| Naive | lightning | +114% | 0 (placebo — pure confounding) |
| DiD (TWFE) | powerline | **−97.5%** (t=−32) | −98% |
| DiD (TWFE) | other-human | +8% (n.s.) | 0 |
| DiD (TWFE) | lightning | −2% (n.s.) | 0 |
| DiD (TWFE) | all-human | −52% | (diluted blend) |
| RD (fuzzy) | powerline LATE | −123% (wide CI covers −100%) | −98% |
| Escape (naive) | escape prob | +19.5pp | 0 (selection) |
| Escape (adjusted) | escape prob | +1.2pp (p=0.85) | 0 |
