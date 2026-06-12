"""
Synthetic data generator for the PSPS -> wildfire ignition study.

WHY SYNTHETIC DATA?
-------------------
The real pipeline ingests FPA FOD-Attributes (ignitions, 1992-2020), CPUC/utility
PSPS shapefiles (2018-present), and gridMET weather. Those sources live behind
portals we are not yet wired into. Before spending effort on the messy real merge,
we validate the *estimators* on data whose true causal effect we control. If a
design cannot recover a known effect on clean data, it will not recover it on dirty
data either. This module is therefore both a stand-in dataset AND a test harness.

GROUND TRUTH BAKED IN (this is what the estimators must recover)
----------------------------------------------------------------
Unit of analysis: 10x10 km grid cell x day, California fire season (Jun-Dec), 2019-2020.

Treatment D_it = 1 if cell i is de-energized by a PSPS on day t.
  - Only HFTD (High Fire Threat District) tier >= 2 cells are PSPS-ELIGIBLE.
  - On a "regional wind event" day, eligible cells whose fire-weather index exceeds
    a threshold are de-energized. => Treatment is correlated with (a) bad weather and
    (b) intrinsic cell risk. This is the exact confounding the brief warns about.

Three ignition causes, each with its own data-generating process:
  1. POWERLINE ignitions:  rate ~ exp(.. + b_wind*wind + b_erc*ERC + cell_risk)
        * multiplied by (1 - D_it): a de-energized line CANNOT spark  -> true ATT ~ -100%
        * plus a re-energization fault bump on the FIRST day power returns (displacement)
  2. OTHER-HUMAN ignitions: rate driven by population / road access. NOT a function of D.
        -> true effect of PSPS on this cause = 0  (campfires, arson, vehicles, debris burns)
  3. LIGHTNING ignitions:  rate driven by weather only. NOT a function of D. true effect = 0.

Counts are Poisson and RARE (most cell-days are zero) -- matching real ignition data.

Escape outcome (per ignition): P(escape into >400 ha fire) is logistic in wind, fuel,
SDI, suppression difficulty. PSPS does NOT change escape prob *given* an ignition of a
given cause+weather. But because de-energization removes powerline ignitions (which
cluster on high-wind = high-escape days), the OBSERVED escape rate among PSPS-day
ignitions is a selected sample. That selection is the trap the escape model must avoid.
"""

import numpy as np
import pandas as pd

# ----------------------------- ground-truth constants -----------------------------
# Exposed so the validation step can compare estimates against these.
TRUE_EFFECTS = {
    "powerline_log_rate_multiplier_when_deenergized": 0.02,  # ~ -98% on powerline cause
    "reenergization_bump_multiplier": 1.8,                   # +80% on the restore day
    "other_human_effect": 0.0,                               # PSPS cannot touch this
    "lightning_effect": 0.0,                                 # PSPS cannot touch this
    "psps_direct_effect_on_escape_given_ignition": 0.0,      # no direct escape effect
}
PSPS_CUTOFF = 1.30  # standardized risk-score threshold used for treatment & the RD


def simulate(n_cells=1600, seed=7):
    """Return a tidy cell-day panel DataFrame plus an ignition-level DataFrame."""
    rng = np.random.default_rng(seed)

    # ---------------- static cell attributes (the cross-section) ----------------
    # Spread cells across a CA-like bounding box.
    lat = rng.uniform(32.7, 42.0, n_cells)
    lon = rng.uniform(-124.2, -114.5, n_cells)

    # HFTD tier: 0 (none) .. 3 (extreme). Higher tiers concentrated inland/foothill.
    tier_p = np.array([0.45, 0.20, 0.20, 0.15])
    hftd_tier = rng.choice([0, 1, 2, 3], size=n_cells, p=tier_p)

    wui = rng.beta(1.5, 4, n_cells)                       # wildland-urban interface share
    pop_density = rng.lognormal(2.0, 1.3, n_cells)        # people / km^2
    road_access = rng.beta(2, 2, n_cells)                 # 0..1 ease of human access
    slope = rng.gamma(2.0, 4.0, n_cells)                  # degrees
    fuel_load = rng.beta(2, 2, n_cells) + 0.2 * (hftd_tier / 3.0)  # vegetation density
    sdi = rng.normal(0, 1, n_cells) + 0.4 * (hftd_tier - 1.5)      # suppression difficulty idx

    # Intrinsic per-cell powerline-ignition risk: rises steeply with HFTD tier.
    cell_pl_risk = -3.0 + 0.9 * hftd_tier + 0.6 * fuel_load + rng.normal(0, 0.3, n_cells)

    cells = pd.DataFrame({
        "cell_id": np.arange(n_cells), "lat": lat, "lon": lon,
        "hftd_tier": hftd_tier, "wui": wui, "pop_density": pop_density,
        "road_access": road_access, "slope": slope, "fuel_load": fuel_load,
        "sdi": sdi, "cell_pl_risk": cell_pl_risk,
        "psps_eligible": (hftd_tier >= 2).astype(int),
    })

    # ---------------- time index ----------------
    days = pd.concat([
        pd.Series(pd.date_range("2019-06-01", "2019-12-15")),
        pd.Series(pd.date_range("2020-06-01", "2020-12-15")),
    ], ignore_index=True)
    n_days = len(days)
    day_idx = np.arange(n_days)

    # Regional daily wind shock (common across cells) -> drives PSPS events.
    # A handful of sharp "Diablo/Santa Ana"-style spikes per season.
    base_wind = 6 + 3 * np.sin(2 * np.pi * day_idx / 60.0)
    spikes = rng.random(n_days) < 0.06           # ~6% of days are regional wind events
    regional_wind = base_wind + spikes * rng.uniform(12, 22, n_days)

    # ---------------- build the cell x day panel ----------------
    cid = np.repeat(cells["cell_id"].values, n_days)
    didx = np.tile(day_idx, n_cells)
    date = np.tile(days.values, n_cells)
    N = len(cid)

    c = cells.set_index("cell_id").loc[cid].reset_index()

    # Weather at cell-day: regional wind + local noise; RH inversely related to wind.
    wind = regional_wind[didx] + rng.normal(0, 2.0, N)
    wind = np.clip(wind, 0, None)
    rh = np.clip(70 - 1.8 * wind + rng.normal(0, 8, N), 3, 100)        # relative humidity %
    temp = 24 + 0.5 * wind - 0.15 * rh + rng.normal(0, 3, N)          # deg C
    erc = np.clip(40 + 1.5 * wind - 0.4 * rh + rng.normal(0, 6, N), 0, None)  # energy release comp

    # Fire-weather index used both for the PSPS trigger and ignition rates.
    fwi = 0.05 * wind + 0.03 * erc - 0.02 * rh
    fwi = (fwi - fwi.mean()) / fwi.std()

    # ---------------- TREATMENT ASSIGNMENT (the confounded part) ----------------
    # Utilities de-energize when an operational fire-risk SCORE crosses a threshold.
    # The score rises with wind/ERC/tier and falls with humidity -> treatment is
    # confounded with both weather and intrinsic risk. The independent operational
    # noise term makes the rule FUZZY at the cutoff: that fuzziness is what provides
    # identifying variation for the DiD and the running variable for the RD.
    regional_event = spikes[didx]
    score_raw = (0.10 * wind + 0.020 * erc - 0.015 * rh
                 + 0.50 * c["hftd_tier"].values
                 + rng.normal(0, 1.2, N))               # operational judgment / readiness
    psps_score = (score_raw - score_raw.mean()) / score_raw.std()
    CUTOFF = PSPS_CUTOFF                                 # threshold on the standardized score
    candidate = c["psps_eligible"].values == 1          # only HFTD tier>=2 can be shut off
    above = psps_score > CUTOFF
    u = rng.random(N)
    # ~12% of above-cutoff cells stay energized (no-shows); ~4% below get a precautionary cut
    D = (candidate & ((above & (u > 0.12)) | (~above & (u < 0.04)))).astype(int)

    panel = pd.DataFrame({
        "cell_id": cid, "day_idx": didx, "date": pd.to_datetime(date),
        "lat": c["lat"].values, "lon": c["lon"].values,
        "hftd_tier": c["hftd_tier"].values, "psps_eligible": c["psps_eligible"].values,
        "wui": c["wui"].values, "pop_density": c["pop_density"].values,
        "road_access": c["road_access"].values, "slope": c["slope"].values,
        "fuel_load": c["fuel_load"].values, "sdi": c["sdi"].values,
        "cell_pl_risk": c["cell_pl_risk"].values,
        "wind": wind, "rh": rh, "temp": temp, "erc": erc, "fwi": fwi,
        "psps_score": psps_score, "regional_event": regional_event, "psps": D,
    })

    # ---------------- re-energization (displacement) flag ----------------
    panel = panel.sort_values(["cell_id", "day_idx"]).reset_index(drop=True)
    prev_psps = panel.groupby("cell_id")["psps"].shift(1).fillna(0)
    panel["reenergize_day"] = ((panel["psps"] == 0) & (prev_psps == 1)).astype(int)

    # ---------------- OUTCOMES: ignition counts by cause ----------------
    # Powerline: high baseline sensitivity to wind/ERC; zeroed out when de-energized;
    # bumped on the re-energization day.
    log_pl = (panel["cell_pl_risk"].values
              + 0.10 * panel["wind"].values
              + 0.015 * panel["erc"].values
              - 5.6)  # intercept tuned so events are rare
    mult = np.where(panel["psps"].values == 1,
                    TRUE_EFFECTS["powerline_log_rate_multiplier_when_deenergized"], 1.0)
    mult = np.where(panel["reenergize_day"].values == 1,
                    TRUE_EFFECTS["reenergization_bump_multiplier"], mult)
    lam_pl = np.exp(log_pl) * mult
    panel["ign_powerline"] = rng.poisson(lam_pl)

    # Other-human: driven by people + road access, NOT by PSPS.
    lam_oh = np.exp(-5.8 + 0.012 * panel["pop_density"].values
                    + 1.1 * panel["road_access"].values
                    + 0.02 * panel["temp"].values)
    panel["ign_other_human"] = rng.poisson(lam_oh)

    # Lightning: weather-driven, NOT by PSPS.
    lam_lt = np.exp(-6.0 + 0.04 * panel["erc"].values + 0.03 * panel["wind"].values)
    panel["ign_lightning"] = rng.poisson(lam_lt)

    panel["ign_human"] = panel["ign_powerline"] + panel["ign_other_human"]
    panel["ign_total"] = panel["ign_human"] + panel["ign_lightning"]

    # ---------------- escape outcome at the ignition level ----------------
    ign_rows = []
    for cause in ["powerline", "other_human", "lightning"]:
        col = f"ign_{cause}"
        rep = panel.loc[panel.index.repeat(panel[col].values)]
        if len(rep) == 0:
            continue
        n = len(rep)
        logit = (-2.0
                 + 0.07 * rep["wind"].values
                 + 1.3 * rep["fuel_load"].values
                 + 0.5 * rep["sdi"].values
                 - 0.6 * rep["road_access"].values        # easier access -> faster suppression
                 + rng.normal(0, 0.5, n))
        p_escape = 1 / (1 + np.exp(-logit))
        escape = (rng.random(n) < p_escape).astype(int)
        ign_rows.append(pd.DataFrame({
            "cell_id": rep["cell_id"].values, "day_idx": rep["day_idx"].values,
            "date": rep["date"].values, "cause": cause, "psps": rep["psps"].values,
            "wind": rep["wind"].values, "fuel_load": rep["fuel_load"].values,
            "sdi": rep["sdi"].values, "road_access": rep["road_access"].values,
            "hftd_tier": rep["hftd_tier"].values, "wui": rep["wui"].values,
            "escape": escape,
        }))
    ignitions = (pd.concat(ign_rows, ignore_index=True)
                 if ign_rows else pd.DataFrame())

    return panel, ignitions, cells


if __name__ == "__main__":
    panel, ign, cells = simulate()
    print("panel rows:", len(panel))
    print("ignitions:", len(ign))
    print(panel[["ign_powerline", "ign_other_human", "ign_lightning"]].sum())
    print("PSPS cell-days:", int(panel["psps"].sum()),
          "| treated share: %.4f" % panel["psps"].mean())
