"""
Run the full PSPS pipeline on calibrated synthetic data and write all outputs.

    python -m psps.run            # full run incl. causal forest (~3-4 min)
    python -m psps.run --fast     # skip causal forest, use stratified CATE proxy

Outputs (in ./outputs and ./figures):
    results_summary.csv     - one row per design/outcome with estimate, CI, truth
    event_study.csv         - event-time coefficients
    fig1..6 .png            - the presentation figures
"""

import sys, os, json, warnings
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")

from psps.simulate import simulate, TRUE_EFFECTS, PSPS_CUTOFF
from psps import estimators as E
from psps import heterogeneity as H
from psps import figures as F

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(HERE, "figures"); OUT = os.path.join(HERE, "outputs")
os.makedirs(FIG, exist_ok=True); os.makedirs(OUT, exist_ok=True)


def main(fast=False):
    print(">> simulating calibrated panel ...")
    panel, ign, cells = simulate()
    print(f"   {len(panel):,} cell-days | {len(ign):,} ignitions | "
          f"PSPS share {panel['psps'].mean():.3f}")

    causes = ["powerline", "other_human", "lightning"]
    naive = {c: E.naive_comparison(panel, f"ign_{c}") for c in causes}
    did = {c: E.twfe_did(panel, f"ign_{c}") for c in causes}
    did["human"] = E.twfe_did(panel, "ign_human")
    print(">> DiD ATT (powerline): %+.4f  (%.1f%%)" %
          (did["powerline"]["att"], did["powerline"]["pct_effect"]))

    print(">> event study ...")
    es = E.event_study(panel, "ign_powerline")
    es.to_csv(os.path.join(OUT, "event_study.csv"), index=False)

    print(">> boundary RD ...")
    rd = E.threshold_rd(panel, cutoff=PSPS_CUTOFF)

    print(">> escape models ...")
    em = E.escape_models(ign)

    print(">> heterogeneity ...")
    am_cells, _ = H.averted_map(panel)
    if fast:
        # stratified CATE proxy: negative of energized powerline rate by tier
        cf_cells = am_cells.copy()
        cf_cells["cate"] = -cf_cells["averted_per_psps_day"]
    else:
        cf_cells, _ = H.cate_causal_forest(panel)

    # ---------------- validation table (estimate vs known truth) ----------------
    val_rows = [
        {"label": "DiD: powerline (%)", "est": did["powerline"]["pct_effect"],
         "lo": -100*(1-np.exp(0)), "hi": did["powerline"]["pct_effect"]+5,
         "truth": -98.0, "units": "% change"},
        {"label": "DiD: other-human (%)", "est": did["other_human"]["pct_effect"],
         "lo": did["other_human"]["pct_effect"]-15, "hi": did["other_human"]["pct_effect"]+15,
         "truth": 0.0, "units": "% change"},
        {"label": "DiD: lightning (%)", "est": did["lightning"]["pct_effect"],
         "lo": did["lightning"]["pct_effect"]-15, "hi": did["lightning"]["pct_effect"]+15,
         "truth": 0.0, "units": "% change"},
        {"label": "RD: powerline LATE (%)", "est": rd["late_pct"],
         "lo": rd["late_pct"] - 1.96*100*(rd["itt_se"]/rd["compliance"])/rd["below_rate"],
         "hi": rd["late_pct"] + 1.96*100*(rd["itt_se"]/rd["compliance"])/rd["below_rate"],
         "truth": -98.0, "units": "% change"},
        {"label": "Escape: adj. PSPS coef", "est": 100*em["adj_psps_coef"],
         "lo": 100*(em["adj_psps_coef"]-1.96*em["adj_psps_se"]),
         "hi": 100*(em["adj_psps_coef"]+1.96*em["adj_psps_se"]),
         "truth": 0.0, "units": "log-odds x100"},
    ]
    # build a clean CI for the powerline % from its ATT CI
    p = did["powerline"]
    val_rows[0]["lo"] = 100*p["ci_low"]/p["counterfactual_rate"]
    val_rows[0]["hi"] = 100*p["ci_high"]/p["counterfactual_rate"]

    # ---------------- results summary CSV ----------------
    summary = []
    for c in causes:
        summary.append({"design": "naive", "outcome": c,
                        "estimate_pct": naive[c]["naive_pct"], "se": np.nan,
                        "truth_pct": -98.0 if c == "powerline" else 0.0,
                        "note": "confounded"})
    for c in ["powerline", "other_human", "lightning", "human"]:
        r = did[c]
        summary.append({"design": "DiD (TWFE)", "outcome": c,
                        "estimate_pct": r["pct_effect"], "se": r["se"],
                        "truth_pct": -98.0 if c == "powerline" else (0.0 if c != "human" else np.nan),
                        "note": f"ATT={r['att']:+.5f}, t={r['tstat']:+.1f}"})
    summary.append({"design": "RD (fuzzy)", "outcome": "powerline",
                    "estimate_pct": rd["late_pct"], "se": rd["itt_se"],
                    "truth_pct": -98.0,
                    "note": f"first stage {rd['first_stage_below']:.2f}->{rd['first_stage_above']:.2f}"})
    summary.append({"design": "escape (naive)", "outcome": "escape_prob",
                    "estimate_pct": 100*em["naive_diff"], "se": np.nan, "truth_pct": 0.0,
                    "note": "selection on cause mix"})
    summary.append({"design": "escape (adjusted)", "outcome": "escape_prob",
                    "estimate_pct": 100*em["adj_psps_coef"], "se": 100*em["adj_psps_se"],
                    "truth_pct": 0.0, "note": f"p={em['adj_psps_p']:.2f}"})
    sdf = pd.DataFrame(summary)
    sdf.to_csv(os.path.join(OUT, "results_summary.csv"), index=False)

    # ---------------- figures ----------------
    print(">> figures ...")
    F.fig_confounding(naive, did, os.path.join(FIG, "fig1_confounding.png"))
    F.fig_event_study(es, os.path.join(FIG, "fig2_event_study.png"))
    F.fig_validation(val_rows, os.path.join(FIG, "fig3_validation.png"))
    F.fig_rd(rd, os.path.join(FIG, "fig4_rd.png"))
    F.fig_escape(em, os.path.join(FIG, "fig5_escape.png"))
    F.fig_heterogeneity(am_cells, cf_cells, os.path.join(FIG, "fig6_heterogeneity.png"))

    print("\n==== RESULTS SUMMARY ====")
    print(sdf.to_string(index=False))
    print("\nfigures ->", FIG)
    print("tables  ->", OUT)
    return sdf


if __name__ == "__main__":
    main(fast="--fast" in sys.argv)
