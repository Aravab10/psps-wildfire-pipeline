# PSPS → Wildfire Ignitions — Causal Pipeline

A complete, validated causal-inference pipeline for estimating the effect of Public
Safety Power Shutoffs (PSPS) on wildfire ignitions and escape.

**Status:** built + validated on synthetic data calibrated to FOD / CPUC PSPS / gridMET,
with a known ground-truth effect baked in so the estimators can be checked. Running on
the real data merge is the immediate next step. All numbers in figures/outputs are
SYNTHETIC — they validate the method, they are not real wildfire findings.

## Run it
```bash
pip install numpy pandas statsmodels linearmodels econml scikit-learn matplotlib
python -m psps.run          # full run incl. causal forest (~3-4 min)
python -m psps.run --fast   # skip causal forest (seconds)
```

## Layout
- `psps/simulate.py` — ground-truth data generator
- `psps/estimators.py` — naive, two-way FE DiD, event study, fuzzy boundary RD, escape models
- `psps/heterogeneity.py` — causal-forest CATE + interpretable averted-ignition map
- `psps/figures.py`, `psps/run.py` — figures + orchestration
- `figures/` — fig1–fig6 PNGs
- `outputs/` — results_summary.csv, event_study.csv, cached CATE/averted cells
- `deck/PSPS_Research_Progress.pptx` — the meeting deck
- `MEETING_BRIEF.md` — talk track, the four insights, anticipated Q&A
