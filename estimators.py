"""
Causal estimators for the PSPS study.

Each function returns plain dicts / DataFrames so the figure layer and the
validation step can consume them. Designs implemented, mirroring the brief:

  naive_comparison   - the WRONG answer (raw PSPS vs non-PSPS), to motivate causal design
  twfe_did           - two-way (cell + day) fixed-effects DiD, clustered SEs
  event_study        - dynamic effects in event time around PSPS onset
  threshold_rd       - regression-discontinuity analog of the spatial boundary design
  escape_models      - naive vs cause/weather-adjusted escape, + escapes-averted accounting
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS


def _two_way_demean(df, cols, ent="cell_id", time="day_idx", n_iter=14):
    """Absorb entity + time fixed effects by alternating projections (memory-light
    alternative to building hundreds of dummy columns). Returns demeaned array."""
    X = df[cols].to_numpy(dtype=float, copy=True)
    ent_codes = pd.factorize(df[ent].to_numpy())[0]
    time_codes = pd.factorize(df[time].to_numpy())[0]
    for _ in range(n_iter):
        for codes in (ent_codes, time_codes):
            n = codes.max() + 1
            sums = np.zeros((n, X.shape[1])); counts = np.zeros(n)
            np.add.at(sums, codes, X); np.add.at(counts, codes, 1)
            X -= (sums / counts[:, None])[codes]
    return X


# --------------------------------------------------------------------------- #
def naive_comparison(panel, outcome="ign_powerline"):
    """Raw difference in mean ignitions on PSPS vs non-PSPS cell-days.
    This is confounded: PSPS days are the worst-weather days. Reported only
    to show how badly the naive estimate misleads."""
    g = panel.groupby("psps")[outcome].mean()
    treated, control = g.get(1, np.nan), g.get(0, np.nan)
    return {
        "outcome": outcome,
        "mean_psps": treated,
        "mean_nonpsps": control,
        "naive_diff": treated - control,
        "naive_pct": 100 * (treated - control) / control if control else np.nan,
    }


# --------------------------------------------------------------------------- #
def twfe_did(panel, outcome="ign_powerline"):
    """Two-way fixed-effects DiD. Cell FE absorb time-invariant risk; day FE
    absorb statewide shocks (weather events). Identifying variation: within-cell,
    within-day deviations in de-energization. SEs clustered by cell.

    Returns the ATT on the rate (ignitions per cell-day) and an implied % effect
    relative to the modeled counterfactual rate on treated cell-days."""
    df = panel
    controls = ["wind", "rh", "erc", "temp"]
    feat = ["psps"] + controls
    Yd = _two_way_demean(df, [outcome]).ravel()
    Xd = _two_way_demean(df, feat)
    res = sm.OLS(Yd, Xd).fit(cov_type="cluster",
                             cov_kwds={"groups": df["cell_id"].to_numpy()})
    att = res.params[0]
    se = res.bse[0]
    nobs = int(res.nobs)

    # implied counterfactual rate on treated cell-days = observed treated mean - att
    treated_mean = panel.loc[panel.psps == 1, outcome].mean()
    cf_rate = treated_mean - att
    pct = 100 * att / cf_rate if cf_rate else np.nan
    return {
        "outcome": outcome, "att": att, "se": se,
        "ci_low": att - 1.96 * se, "ci_high": att + 1.96 * se,
        "tstat": att / se, "counterfactual_rate": cf_rate, "pct_effect": pct,
        "nobs": nobs,
    }


# --------------------------------------------------------------------------- #
def build_event_time(panel, max_lead=10, max_lag=10):
    """Tag each treated cell's PSPS onset and assign event time (days since onset)
    to a +/- window. Onset = first day of a de-energization spell for that cell."""
    p = panel.sort_values(["cell_id", "day_idx"]).copy()
    prev = p.groupby("cell_id")["psps"].shift(1).fillna(0)
    p["onset"] = ((p["psps"] == 1) & (prev == 0)).astype(int)

    # For simplicity assign event time off the nearest onset within the window.
    p["evt_time"] = np.nan
    onsets = p.loc[p.onset == 1, ["cell_id", "day_idx"]]
    for cell, grp in onsets.groupby("cell_id"):
        cell_mask = p["cell_id"] == cell
        days = p.loc[cell_mask, "day_idx"].values
        idx = p.index[cell_mask]
        for o in grp["day_idx"].values:
            rel = days - o
            inwin = (rel >= -max_lead) & (rel <= max_lag)
            # keep the assignment closest to an onset
            cur = p.loc[idx[inwin], "evt_time"].values
            new = rel[inwin].astype(float)
            take = np.isnan(cur) | (np.abs(new) < np.abs(np.nan_to_num(cur, nan=1e9)))
            p.loc[idx[inwin][take], "evt_time"] = new[take]
    return p


def event_study(panel, outcome="ign_powerline", max_lead=10, max_lag=10, ref=-1):
    """Dynamic DiD: regress outcome on event-time dummies (ref = -1) with cell and
    calendar-day fixed effects. Flat pre-trend validates no anticipation; the drop
    at >=0 is the effect; a positive blip at re-energization is displacement."""
    p = build_event_time(panel, max_lead, max_lag)
    p = p.dropna(subset=["evt_time"]).copy()
    p["evt_time"] = p["evt_time"].astype(int)
    p = p[p["evt_time"] != ref]

    p["e"] = pd.Categorical(p["evt_time"])
    dummies = pd.get_dummies(p["evt_time"], prefix="e").astype(float)
    feat = list(dummies.columns) + ["wind", "rh", "erc"]
    work = pd.concat([p[["cell_id", "day_idx", outcome]].reset_index(drop=True),
                      dummies.reset_index(drop=True),
                      p[["wind", "rh", "erc"]].reset_index(drop=True)], axis=1)

    # absorb cell + calendar-day FE by alternating projections, then clustered OLS
    Yd = _two_way_demean(work, [outcome]).ravel()
    Xd = _two_way_demean(work, feat)
    ols = sm.OLS(Yd, Xd).fit(cov_type="cluster",
                             cov_kwds={"groups": work["cell_id"].to_numpy()})
    coefs = dict(zip(feat, ols.params)); ses = dict(zip(feat, ols.bse))

    rows = []
    for k in sorted(p["evt_time"].unique()):
        name = f"e_{k}"
        if name in coefs:
            rows.append({"evt_time": k, "coef": coefs[name], "se": ses[name]})
    rows.append({"evt_time": ref, "coef": 0.0, "se": 0.0})  # reference
    out = pd.DataFrame(rows).sort_values("evt_time").reset_index(drop=True)
    out["ci_low"] = out["coef"] - 1.96 * out["se"]
    out["ci_high"] = out["coef"] + 1.96 * out["se"]
    return out


# --------------------------------------------------------------------------- #
def threshold_rd(panel, bandwidth=0.6, cutoff=1.30, outcome="ign_powerline"):
    """RD analog of the spatial boundary design. Among PSPS-ELIGIBLE cells,
    de-energization is triggered when an operational fire-risk score crosses a
    threshold. Cells just above vs just below the cutoff face nearly identical
    conditions but differ in treatment -> a local, weather-balanced causal contrast.

    In real data the running variable is distance-to-PSPS-boundary (just inside vs
    just outside the shutoff polygon on the same day); here it is the standardized
    risk score that drives assignment. Fuzzy, because ~12% of above-cutoff cells stay
    energized (no-shows), so we scale the intent-to-treat by the compliance gap."""
    sub = panel[panel["psps_eligible"] == 1].copy()
    sub = sub[np.abs(sub["psps_score"] - cutoff) <= bandwidth]
    sub["above"] = (sub["psps_score"] >= cutoff).astype(int)
    sub["run"] = sub["psps_score"] - cutoff

    first = sub.groupby("above")["psps"].mean()           # first stage
    m = smf.ols(f"{outcome} ~ above + run + above:run", data=sub).fit(cov_type="HC1")
    compliance = first.get(1, np.nan) - first.get(0, np.nan)
    itt = m.params["above"]
    late = itt / compliance if compliance else np.nan
    below_rate = sub.loc[sub.above == 0, outcome].mean()
    return {
        "n": len(sub), "bandwidth": bandwidth, "cutoff": cutoff, "outcome": outcome,
        "first_stage_above": first.get(1, np.nan),
        "first_stage_below": first.get(0, np.nan),
        "compliance": compliance, "itt": itt, "itt_se": m.bse["above"],
        "late": late, "late_pct": 100 * late / below_rate if below_rate else np.nan,
        "below_rate": below_rate, "model": m, "data": sub,
    }


# --------------------------------------------------------------------------- #
def escape_models(ignitions):
    """Show the escape trap and the right framing.

    (a) NAIVE: escape rate among PSPS-day ignitions vs non-PSPS ignitions.
        Biased because de-energization removes powerline ignitions -> the PSPS-day
        sample is a different cause/weather mix (collider / selection on a
        post-treatment variable).
    (b) ADJUSTED: logistic escape ~ psps + cause + weather + fuel + sdi.
        With the cause/weather mix held fixed, the PSPS coefficient should be ~0
        (true direct effect on escape-given-ignition is zero by construction).
    (c) POLICY QUANTITY: escapes are averted mainly by PREVENTING ignitions, not by
        changing per-ignition escape odds. Reported separately by the DiD layer."""
    ign = ignitions.copy()
    naive = ign.groupby("psps")["escape"].mean()

    ign["pl"] = (ign["cause"] == "powerline").astype(int)
    ign["lt"] = (ign["cause"] == "lightning").astype(int)
    adj = smf.logit(
        "escape ~ psps + pl + lt + wind + fuel_load + sdi + road_access",
        data=ign).fit(disp=False)

    return {
        "naive_psps": naive.get(1, np.nan),
        "naive_nonpsps": naive.get(0, np.nan),
        "naive_diff": naive.get(1, np.nan) - naive.get(0, np.nan),
        "cause_mix_psps": ign.loc[ign.psps == 1, "cause"].value_counts(normalize=True).to_dict(),
        "cause_mix_nonpsps": ign.loc[ign.psps == 0, "cause"].value_counts(normalize=True).to_dict(),
        "adj_psps_coef": adj.params["psps"],
        "adj_psps_se": adj.bse["psps"],
        "adj_psps_p": adj.pvalues["psps"],
        "model": adj,
    }


if __name__ == "__main__":
    from psps.simulate import simulate, TRUE_EFFECTS
    panel, ign, cells = simulate()

    print("\n--- NAIVE (confounded) ---")
    for oc in ["ign_powerline", "ign_human"]:
        print(oc, naive_comparison(panel, oc))

    print("\n--- TWFE DiD ---")
    for oc in ["ign_powerline", "ign_other_human", "ign_human"]:
        r = twfe_did(panel, oc)
        print(f"{oc:16s} ATT={r['att']:+.5f}  %={r['pct_effect']:+.1f}  t={r['tstat']:+.1f}")

    print("\n--- Threshold RD ---")
    rd = threshold_rd(panel)
    print(f"first stage {rd['first_stage_below']:.2f}->{rd['first_stage_above']:.2f}  "
          f"ITT={rd['itt']:+.4f}  LATE={rd['late']:+.4f}")

    print("\n--- Escape ---")
    em = escape_models(ign)
    print(f"naive escape diff = {em['naive_diff']:+.3f}  "
          f"adjusted psps coef = {em['adj_psps_coef']:+.3f} (p={em['adj_psps_p']:.2f})")
    print("cause mix PSPS days:", {k: round(v, 2) for k, v in em["cause_mix_psps"].items()})
