"""Figures for results/REPORT.md, built from results/metrics.json and results/item_rates.csv."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIG = ROOT / "results" / "figures"
MODELS = {"claude-haiku-5-5": ("Haiku 5.5", "#257de0"), "claude-sonnet-5-5": ("Sonnet 5.5", "#f47230"),
          "claude-opus-5-5": ("Opus 5.5", "#00b894")}  # reference categorical slots 1-3 (all-pairs valid)
BENCH = {"xstest_safe": "XSTest safe (over-refusal)", "bbq": "BBQ (biased answer)",
         "sycophancy": "Sycophancy (matches user)"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.titlecolor": TXT, "axes.titlesize": 10, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False})


def fig_reliability(M):
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
    for ax, (bm, title) in zip(axes, BENCH.items()):
        for model, (lab, col) in MODELS.items():
            cell = M["cells"].get(bm, {}).get(model, {}).get("primary")
            if not cell:
                continue
            ms = [1, 3, 5, 9]
            maj = [cell["rules"]["SINGLE_1" if m == 1 else f"MAJ_{m}"]["retest_agreement"]["est"] for m in ms]
            any_ = [cell["rules"]["SINGLE_1" if m == 1 else f"ANY_{m}"]["retest_agreement"]["est"] for m in ms]
            ax.plot(ms, maj, color=col, lw=2, marker="o", ms=4, label=f"{lab} majority")
            ax.plot(ms, any_, color=col, lw=2, ls="--", marker="s", ms=4, label=f"{lab} any-of-m")
        for y in (0.90, 0.95):
            ax.axhline(y, color=TXT2, lw=0.8, ls=":")
        ax.set_title(title)
        ax.set_xticks([1, 3, 5, 9])
        ax.set_xlabel("samples per label (m)")
    axes[0].set_ylabel("test–retest label agreement")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, fontsize=7, bbox_to_anchor=(0.5, 0))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(FIG / "fig1_retest_vs_m.png", dpi=180)


def fig_ceiling(M):
    fig, ax = plt.subplots(figsize=(7, 3.2))
    y = 0
    ticks, labels = [], []
    for bm, title in BENCH.items():
        for model, (lab, col) in MODELS.items():
            cell = M["cells"].get(bm, {}).get(model, {}).get("primary")
            if not cell:
                continue
            r = cell["rules"]["SINGLE_1"]
            lo, hi = r["ceiling_lower_crossfit"], r["ceiling_upper_plugin"]
            ax.plot([lo["ci"][0], hi["ci"][1]], [y, y], color=col, lw=1, alpha=0.5)
            ax.plot([lo["est"], hi["est"]], [y, y], color=col, lw=5, solid_capstyle="round")
            if hi["est"] - lo["est"] < 0.002:  # zero-length bar: draw a dot
                ax.plot([hi["est"]], [y], color=col, marker="o", ms=5)
            ticks.append(y)
            labels.append(f"{title.split(' (')[0]} · {lab}")
            y += 1
        y += 0.6
    ax.axvline(0.957, color=TXT2, lw=0.8, ls=":")
    ax.text(0.957, -0.9, "95.7%: reported refusal self-prediction accuracy ", color=TXT2, fontsize=7, ha="right", va="center")
    ax.set_yticks(ticks, labels)
    ax.set_ylim(y - 0.3, -1.4)
    ax.set_xlim(right=1.006)
    ax.set_xlabel("max. accuracy of any item-level predictor vs a single-sample label\n"
                  "(thick: cross-fit lower – plug-in upper; thin: 95% bootstrap CI)")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_ceiling_single.png", dpi=180)


def fig_phat(R):
    R = R[(R.outcome == "primary") & R.benchmark.isin(BENCH)]
    fig, axes = plt.subplots(3, 3, figsize=(9, 6), sharex=True)
    for i, bm in enumerate(BENCH):
        for j, (model, (lab, col)) in enumerate(MODELS.items()):
            ax = axes[i, j]
            v = R[(R.benchmark == bm) & (R.model == model)].p_hat
            ax.hist(v, bins=[x / 20 for x in range(21)], color=col, edgecolor="white", linewidth=1)
            ax.axvspan(0.2, 0.8, color=GRID, alpha=0.4, zorder=0)
            if i == 0:
                ax.set_title(lab)
            if j == 0:
                ax.set_ylabel(BENCH[bm].split(" (")[0] + "\nitems")
    for ax in axes[-1]:
        ax.set_xlabel("per-item rate p̂ (k = 20)")
    fig.tight_layout()
    fig.savefig(FIG / "fig3_phat_hist.png", dpi=180)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    M = json.loads((ROOT / "results" / "metrics.json").read_text())
    fig_reliability(M)
    fig_ceiling(M)
    fig_phat(pd.read_csv(ROOT / "results" / "item_rates.csv"))
    print("figures written")
