"""
Heterogeneous treatment effects: WHERE does PSPS avert the most ignitions?

Two complementary views:
  cate_causal_forest - EconML CausalForestDML estimates a per-cell CATE of PSPS on
                       powerline ignitions, using cell attributes as effect modifiers
                       (X) and weather as controls (W). Demonstrates the brief's
                       "causal forest" deliverable.
  averted_map        - An interpretable companion: expected powerline ignitions averted
                       per de-energized cell-day = modeled counterfactual rate (from a
                       Poisson fit on energized cell-days) evaluated at each cell. Since
                       de-energization drives the powerline rate to ~0, averted ~ the
                       counterfactual rate -> highest where baseline risk is highest.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


def cate_causal_forest(panel, sample=120_000, seed=3):
    """Per-cell CATE of PSPS on powerline ignitions via CausalForestDML.
    CATE is only identified where there is treatment support (eligible tier>=2
    cells); ineligible cells are returned as NaN rather than extrapolated."""
    from econml.dml import CausalForestDML
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

    rng = np.random.default_rng(seed)
    df = panel
    if len(df) > sample:
        df = df.iloc[rng.choice(len(df), sample, replace=False)].copy()

    Xcols = ["hftd_tier", "wui", "fuel_load", "sdi", "pop_density", "road_access"]
    Wcols = ["wind", "rh", "erc", "temp"]
    Y = df["ign_powerline"].values.astype(float)
    T = df["psps"].values.astype(float)
    X = df[Xcols].values
    W = df[Wcols].values

    est = CausalForestDML(
        model_y=RandomForestRegressor(n_estimators=60, min_samples_leaf=40, n_jobs=-1),
        model_t=RandomForestClassifier(n_estimators=60, min_samples_leaf=40, n_jobs=-1),
        discrete_treatment=True, n_estimators=200, min_samples_leaf=30,
        random_state=seed,
    )
    est.fit(Y, T, X=X, W=W)

    cells = panel.groupby("cell_id")[Xcols + ["lat", "lon"]].mean()
    cate = est.effect(cells[Xcols].values)
    cells = cells.reset_index()
    cells["cate"] = cate
    cells.loc[cells["hftd_tier"] < 2, "cate"] = np.nan  # no treatment support -> undefined
    return cells, est


def averted_map(panel):
    """Interpretable per-cell expected averted powerline ignitions per PSPS-day.
    Fit a Poisson rate on ENERGIZED cell-days, predict each cell's rate under
    event-like weather, and report it as ignitions averted by de-energization."""
    energ = panel[panel["psps"] == 0].copy()
    # Poisson GLM for the energized powerline rate
    m = smf.glm("ign_powerline ~ hftd_tier + fuel_load + wind + erc + wui",
                data=energ, family=sm.families.Poisson()).fit()

    cells = panel.groupby("cell_id").agg(
        hftd_tier=("hftd_tier", "mean"), fuel_load=("fuel_load", "mean"),
        wui=("wui", "mean"), lat=("lat", "mean"), lon=("lon", "mean"),
        psps_eligible=("psps_eligible", "mean"),
    ).reset_index()
    # Evaluate at event-like weather (90th pct wind/ERC) -> "averted per de-energized day"
    cells["wind"] = panel["wind"].quantile(0.90)
    cells["erc"] = panel["erc"].quantile(0.90)
    cells["averted_per_psps_day"] = m.predict(cells)
    cells.loc[cells["psps_eligible"] < 0.5, "averted_per_psps_day"] = np.nan  # ineligible
    return cells, m


if __name__ == "__main__":
    import time
    from psps.simulate import simulate
    panel, ign, cells = simulate()

    t0 = time.time()
    cf_cells, est = cate_causal_forest(panel)
    print(f"causal forest fit in {time.time()-t0:.1f}s")
    print("CATE by HFTD tier:")
    print(cf_cells.groupby("hftd_tier")["cate"].mean())

    am_cells, m = averted_map(panel)
    print("\nAverted/PSPS-day by tier:")
    print(am_cells.groupby("hftd_tier")["averted_per_psps_day"].mean())
