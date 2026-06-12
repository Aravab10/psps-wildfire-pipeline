"""Publication-style figures for the PSPS study. Each function takes already-computed
results and writes a PNG. Kept deliberately clean for a research presentation."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "figure.dpi": 130, "savefig.dpi": 150, "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 12, "axes.titleweight": "bold", "figure.autolayout": True,
})
NAVY, RED, GREY, GREEN = "#1f3b73", "#c0392b", "#9aa0a6", "#1e8449"


def fig_confounding(naive_by_cause, did_by_cause, path):
    """Left: naive %-differences by cause (all spuriously nonzero = confounding).
    Right: DiD ATT by cause (placebo causes ~0; only powerline moves)."""
    causes = ["powerline", "other_human", "lightning"]
    labels = ["Powerline\n(PSPS can affect)", "Other-human\n(placebo)", "Lightning\n(placebo)"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))

    nv = [naive_by_cause[c]["naive_pct"] for c in causes]
    ax[0].bar(labels, nv, color=[RED, GREY, GREY])
    ax[0].axhline(0, color="k", lw=0.8)
    ax[0].set_title("NAIVE comparison (PSPS vs non-PSPS days)")
    ax[0].set_ylabel("% difference in ignitions")
    for i, v in enumerate(nv):
        ax[0].text(i, v + (2 if v >= 0 else -6), f"{v:+.0f}%", ha="center", fontsize=10)
    ax[0].text(0.5, -0.32, "Even causes PSPS CANNOT touch look different\n"
               "→ the gap is confounding (PSPS days = worst weather)",
               transform=ax[0].transAxes, ha="center", fontsize=9, color=RED)

    att = [did_by_cause[c]["att"] for c in causes]
    lo = [did_by_cause[c]["ci_low"] for c in causes]
    hi = [did_by_cause[c]["ci_high"] for c in causes]
    err = [[a - l for a, l in zip(att, lo)], [h - a for a, h in zip(att, hi)]]
    ax[1].bar(labels, att, color=[RED, GREY, GREY], yerr=err, capsize=5)
    ax[1].axhline(0, color="k", lw=0.8)
    ax[1].set_title("DiD with cell + day fixed effects")
    ax[1].set_ylabel("ATT (ignitions per cell-day)")
    ax[1].text(0.5, -0.32, "Placebo causes collapse to ~0 (design works);\n"
               "only the powerline channel shows a real effect",
               transform=ax[1].transAxes, ha="center", fontsize=9, color=NAVY)
    fig.suptitle("Why causal inference: naive estimates are confounded by fire weather",
                 fontsize=13, fontweight="bold")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_event_study(es, path):
    """Dynamic effect in event time around PSPS onset."""
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.axhline(0, color="k", lw=0.8)
    ax.axvline(-0.5, color=NAVY, ls="--", lw=1)
    ax.fill_between(es["evt_time"], es["ci_low"], es["ci_high"], color=NAVY, alpha=0.15)
    ax.plot(es["evt_time"], es["coef"], "o-", color=NAVY, ms=5)
    pre = es[es["evt_time"] < 0]["coef"]
    ax.annotate("flat pre-trend\n(no anticipation)", xy=(-7, 0.0007),
                fontsize=9, color=GREEN, ha="center")
    ax.annotate("de-energized:\npowerline ignitions drop", xy=(1, es["coef"].min()),
                xytext=(4.5, es["coef"].min()*0.8), fontsize=9, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED))
    ax.set_xlabel("days since PSPS onset"); ax.set_ylabel("effect on powerline ignitions / cell-day")
    ax.set_title("Event study: ignitions fall exactly at de-energization")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_validation(rows, path):
    """Estimate (with CI) vs known ground truth — the credibility centerpiece."""
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    y = np.arange(len(rows))[::-1]
    for i, r in zip(y, rows):
        ax.errorbar(r["est"], i, xerr=[[r["est"]-r["lo"]], [r["hi"]-r["est"]]],
                    fmt="o", color=NAVY, capsize=4, ms=6)
        ax.plot(r["truth"], i, marker="D", color=RED, ms=9, ls="none")
    ax.set_yticks(y); ax.set_yticklabels([r["label"] for r in rows])
    ax.axvline(0, color="k", lw=0.6, ls=":")
    ax.set_xlabel("effect (units noted per row)")
    ax.set_title("Validation: estimators recover the known ground truth")
    ax.plot([], [], "o", color=NAVY, label="estimate (95% CI)")
    ax.plot([], [], "D", color=RED, label="true effect")
    ax.legend(loc="lower right", frameon=False)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_rd(rd, path):
    """Binned RD plot at the de-energization threshold + first stage inset."""
    d = rd["data"].copy()
    d["bin"] = pd.cut(d["run"], np.linspace(-rd["bandwidth"], rd["bandwidth"], 17))
    g = d.groupby("bin", observed=True).agg(run=("run", "mean"),
                                            y=("ign_powerline", "mean"),
                                            t=("psps", "mean")).dropna()
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    left, right = g[g["run"] < 0], g[g["run"] >= 0]
    ax.scatter(left["run"], left["y"], color=GREEN, s=30, label="energized (below cutoff)")
    ax.scatter(right["run"], right["y"], color=RED, s=30, label="de-energized (above cutoff)")
    for seg, col in [(left, GREEN), (right, RED)]:
        if len(seg) > 1:
            b = np.polyfit(seg["run"], seg["y"], 1)
            xs = np.linspace(seg["run"].min(), seg["run"].max(), 20)
            ax.plot(xs, np.polyval(b, xs), color=col, lw=2)
    ax.axvline(0, color="k", ls="--", lw=1)
    ax.set_xlabel("operational risk score − cutoff  (running variable)")
    ax.set_ylabel("powerline ignitions / cell-day")
    ax.set_title(f"Boundary RD: discontinuity at the de-energization threshold\n"
                 f"LATE = {rd['late']:+.4f} ign/cell-day ({rd['late_pct']:+.0f}%)")
    ax.legend(frameon=False, fontsize=9, loc="center left", bbox_to_anchor=(0.02, 0.42))
    ins = ax.inset_axes([0.62, 0.55, 0.34, 0.36])
    ins.scatter(g["run"], g["t"], color=NAVY, s=14)
    ins.axvline(0, color="k", ls="--", lw=0.8)
    ins.set_title("first stage: P(de-energized)", fontsize=8)
    ins.tick_params(labelsize=7)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_escape(em, path):
    """The escape selection trap: naive gap vs adjusted ~0, with the cause-mix shift."""
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    ax[0].bar(["non-PSPS\nignitions", "PSPS-day\nignitions"],
              [em["naive_nonpsps"], em["naive_psps"]], color=[GREY, RED])
    ax[0].set_ylabel("share that escape to >400 ha")
    ax[0].set_title(f"NAIVE escape rate (+{em['naive_diff']*100:.0f} pp)\nlooks like PSPS days are MORE dangerous")
    ax[0].text(0.5, -0.30, "…but this conditions on ignition, a post-treatment\n"
               "variable → selection on a different cause mix",
               transform=ax[0].transAxes, ha="center", fontsize=9, color=RED)

    mixes = ["powerline", "other_human", "lightning"]
    non = [em["cause_mix_nonpsps"].get(m, 0) for m in mixes]
    psp = [em["cause_mix_psps"].get(m, 0) for m in mixes]
    x = np.arange(2); bottom_non = np.zeros(1); bottom_psp = np.zeros(1)
    cols = {"powerline": RED, "other_human": NAVY, "lightning": "#e1b12c"}
    bn, bp = 0, 0
    for m in mixes:
        ax[1].bar(0, non[mixes.index(m)], bottom=bn, color=cols[m], label=m)
        ax[1].bar(1, psp[mixes.index(m)], bottom=bp, color=cols[m])
        bn += non[mixes.index(m)]; bp += psp[mixes.index(m)]
    ax[1].set_xticks([0, 1]); ax[1].set_xticklabels(["non-PSPS", "PSPS-day"])
    ax[1].set_ylabel("share of ignitions by cause")
    ax[1].set_title("Cause mix shifts under PSPS\n(powerline vanishes → not like-for-like)")
    ax[1].legend(frameon=False, fontsize=8, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.12))
    fig.suptitle(f"Escape: adjusted PSPS effect = {em['adj_psps_coef']:+.3f} "
                 f"(p={em['adj_psps_p']:.2f}, ~0) once cause+weather are held fixed",
                 fontsize=12, fontweight="bold")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_heterogeneity(am_cells, cf_cells, path):
    """Map of expected averted powerline ignitions per de-energized cell-day,
    plus causal-forest CATE by HFTD tier."""
    fig = plt.figure(figsize=(12, 5))
    axm = fig.add_axes([0.05, 0.12, 0.46, 0.78])
    cax = fig.add_axes([0.525, 0.12, 0.013, 0.78])
    axb = fig.add_axes([0.73, 0.18, 0.23, 0.62])

    elig = am_cells.dropna(subset=["averted_per_psps_day"])
    inel = am_cells[am_cells["averted_per_psps_day"].isna()]
    axm.scatter(inel["lon"], inel["lat"], s=6, color="#e8e8e8", label="not PSPS-eligible")
    sc = axm.scatter(elig["lon"], elig["lat"], c=elig["averted_per_psps_day"],
                     s=18, cmap="YlOrRd")
    axm.set_title("Where PSPS averts the most ignitions")
    axm.set_xlabel("lon"); axm.set_ylabel("lat")
    axm.legend(frameon=False, fontsize=8, loc="lower left")
    cb = fig.colorbar(sc, cax=cax)
    cb.set_label("averted powerline ign. / de-energized day", fontsize=8)
    cb.ax.tick_params(labelsize=7)

    cf = cf_cells.dropna(subset=["cate"])
    by_tier = cf.groupby("hftd_tier")["cate"].mean()
    axb.bar([f"tier {int(t)}" for t in by_tier.index], by_tier.values, color=NAVY)
    axb.axhline(0, color="k", lw=0.8)
    axb.set_title("Causal-forest CATE\nby HFTD tier", fontsize=10)
    axb.set_ylabel("CATE (powerline ign./cell-day)", fontsize=9)
    axb.tick_params(labelsize=9)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)
