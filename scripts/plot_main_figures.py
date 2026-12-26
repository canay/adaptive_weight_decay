"""Draw the three result figures of the main experiment from the files in results/main_experiment/.

  python scripts/plot_main_figures.py [--out reproduced/figures]

  paths.png         interaction of every data set on each path, with the mean and its 95% bootstrap interval
  noise.png         accuracy of rules A and B minus that of the four published rules at four rates of symmetric label noise
  coefficients.png  mean applied coefficient of rules A and B over the training, beside the simple and the fixed ramps

The figures hold the values of the paper. Fonts and layout are the defaults of matplotlib, so they are not the same images. Needs matplotlib.
"""
import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "results/main_experiment"
DARK, MIDDLE, LIGHT, MUTED = "#0e3d7e", "#519ced", "#9dc8f7", "#666666"
PATHS = (("preset", "published", "Preset settings"), ("joint_search", "joint", "Joint search"), ("target_level_1", "level1", "Target level 1"), ("target_level_3", "level3", "Target level 3"),
         ("amount_matched_constant", "matched", "Amount-matched constants"), ("frozen_constant", "frozen", "Frozen constants"), ("gce_preset", "gce", "Preset settings with GCE"))


def rows(name):
    with open(MAIN / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def paths(out):
    tests = json.loads((MAIN / "results.json").read_text(encoding="utf-8"))["main"]["tests"]
    data = rows("figure_data/interaction_by_data_set.csv")
    fig, ax = plt.subplots(figsize=(6.5, 4.2), layout="constrained")
    for i, (path, key, label) in enumerate(PATHS):
        values = sorted(float(r["interaction_points"]) for r in data if r["path"] == path)
        ax.scatter(values, [i + .18 + .09 * (k % 3 - 1) for k in range(len(values))], s=11, color=LIGHT, edgecolors=MIDDLE, linewidths=.4, label="one data set" if i == 0 else None)
        low, high = tests[key]["interval"]
        ax.errorbar(tests[key]["mean"], i - .2, xerr=[[tests[key]["mean"] - low], [high - tests[key]["mean"]]], color=DARK, marker="D", markersize=4.5, label="mean and 95% interval" if i == 0 else None)
    ax.axvline(0, color=MUTED, linewidth=.9)
    ax.set_yticks(range(len(PATHS)), [p[2] for p in PATHS])
    ax.invert_yaxis()
    ax.set_xlabel("Interaction, noise minus clean (accuracy points)")
    ax.legend(loc="lower right", frameon=False)
    fig.savefig(out / "paths.png", dpi=300)
    plt.close(fig)


def noise(out):
    data = [r for r in rows("s22_noise_rates.csv") if r["quantity"] == "A and B minus baselines"]
    fig, axes = plt.subplots(1, 4, figsize=(6.5, 2.6), sharey=True, layout="constrained")
    for ax, (key, label) in zip(axes, (("published", "Preset settings"), ("joint", "Joint search"), ("target1", "Target level 1"), ("target3", "Target level 3"))):
        points = sorted((int(r["noise_percent"]), float(r["mean"]), float(r["interval_low"]), float(r["interval_high"])) for r in data if r["path"] == key)
        x, mean, low, high = zip(*points)
        ax.errorbar(x, mean, yerr=[[m - v for m, v in zip(mean, low)], [v - m for m, v in zip(mean, high)]], color=DARK, marker="D", markersize=4, linewidth=1)
        ax.axhline(0, color=MUTED, linewidth=.9)
        ax.set_title(label, fontsize=9)
        ax.set_xticks(x)
        ax.set_xlabel("Noise rate (%)")
    axes[0].set_ylabel("A and B minus published\nrules (accuracy points)")
    fig.savefig(out / "noise.png", dpi=300)
    plt.close(fig)


def coefficients(out):
    data = rows("figure_data/coefficients.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3), layout="constrained")
    for ax, rule in zip(axes, "AB"):
        for labels, color, name in (("clean", DARK, "clean labels"), ("symmetric_20", MIDDLE, "20% noise")):
            part = [r for r in data if r["rule"] == rule and r["labels"] == labels]
            x, col = [int(r["window"]) for r in part], lambda c: [float(r[c]) for r in part]
            ax.fill_between(x, col("quartile_25"), col("quartile_75"), color=color, alpha=.15, linewidth=0)
            ax.plot(x, col("mean"), color=color, linewidth=1.8, label="rule, " + name)
            ax.plot(x, col("simple_ramps_mean"), color=color, linewidth=1.1, linestyle="--", label="simple ramps, " + name)
        ax.plot(x, col("fixed_ramp"), color=MUTED, linewidth=1.2, linestyle=":", label="fixed ramp")
        ax.set_title("Rule " + rule, fontsize=9)
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Training window")
    axes[0].set_ylabel("Applied coefficient")
    axes[1].legend(fontsize=7, frameon=False)
    fig.savefig(out / "coefficients.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", type=Path, default=ROOT / "reproduced/figures")
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for draw in (paths, noise, coefficients):
        draw(a.out)
        print(a.out / (draw.__name__ + ".png"))
