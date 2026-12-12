"""H1 decision and charts for the held-out test results. Not a frozen file.

    .\\.venv\\Scripts\\python.exe evaluation/analyze.py
"""

import csv
import json
import pathlib
from fractions import Fraction

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "results" / "test"
NAMES = {"baseline": "Regex baseline", "gitleaks": "Gitleaks"}
COLOURS = {"baseline": "#257de0", "gitleaks": "#f47230"}   # blue, orange


def exact_f1(counts):
    """F1 = 2TP / (2TP + FP + FN) as an exact fraction (no rounding)."""
    wrong = counts["FP_lookalike"] + counts["FP_other"] + counts["FN"]
    return Fraction(2 * counts["TP"], 2 * counts["TP"] + wrong) if counts["TP"] or wrong else None


def decide_h1(results):
    """Methodology section 1: higher pooled F1 AND higher F1 in at least 4 of 5 repositories."""
    gitleaks, baseline = results["gitleaks"], results["baseline"]
    repos = sorted(baseline["per_repository"])
    wins = [r for r in repos if exact_f1(gitleaks["per_repository"][r])
            > exact_f1(baseline["per_repository"][r])]
    pooled_higher = exact_f1(gitleaks["pooled"]) > exact_f1(baseline["pooled"])
    return {"pooled_f1": {d: float(exact_f1(results[d]["pooled"])) for d in NAMES},
            "per_repository_f1": {r: {d: float(exact_f1(results[d]["per_repository"][r]))
                                      for d in NAMES} for r in repos},
            "pooled_higher": pooled_higher, "repositories_won": len(wins),
            "repositories": len(repos),
            "h1_supported": pooled_higher and len(wins) >= 4 and len(repos) == 5}


def grouped_bars(path, title, groups, series, ylabel, top, labels):
    """Two bars per group, each labelled with its value."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    for offset, detector in zip((-0.19, 0.19), NAMES):
        positions = [i + offset for i in range(len(groups))]
        bars = ax.bar(positions, series[detector], width=0.34, color=COLOURS[detector],
                      label=NAMES[detector])
        ax.bar_label(bars, labels=labels[detector], padding=2, fontsize=7.5, color="#333333")
    ax.set_xticks(range(len(groups)), groups, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_ylim(0, top)
    ax.set_title(title, fontsize=10, loc="left", pad=28)
    ax.legend(frameon=False, fontsize=8, ncols=2, loc="lower left", bbox_to_anchor=(0, 1.0))
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def share_chart(filename, title, results, key, field, names, ylabel):
    groups = list(results["baseline"][key])
    series, labels = {}, {}
    for detector in NAMES:
        cells = [results[detector][key][g] for g in groups]
        series[detector] = [100 * c[field] / c["total"] for c in cells]
        labels[detector] = [f"{c[field]}/{c['total']}" for c in cells]
    grouped_bars(OUTPUT / filename, title, [names.get(g, g) for g in groups], series,
                 ylabel, 112, labels)


def main():
    results = json.loads((OUTPUT / "metrics.json").read_text(encoding="utf-8"))["results"]
    decision = decide_h1(results)
    (OUTPUT / "h1_decision.json").write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")

    note = " (synthetic held-out test set)"
    share_chart("chart_recall_category.png", "Recall per secret category" + note, results,
                "recall_per_category", "detected",
                {"P1": "P1\nAWS ID", "P2": "P2\nGitHub", "P3": "P3\nSlack", "P4": "P4\nStripe",
                 "P5": "P5\nPrivate key", "P6": "P6\nDB string", "P7": "P7\nPassword",
                 "P8": "P8\nAPI key"}, "Recall (%)")
    share_chart("chart_lookalike_fpr.png", "False-positive rate per lookalike class" + note,
                results, "fpr_per_category", "reported",
                {"N1": "N1\nPlaceholder", "N2": "N2\nEnv reference", "N3": "N3\nHash/UUID",
                 "N4": "N4\nDoc example", "N5": "N5\nTest dummy"}, "Reported (%)")
    share_chart("chart_recall_location.png", "Recall by location" + note, results,
                "recall_per_location", "detected",
                {"head": "Current files (HEAD)", "history_only": "History only"}, "Recall (%)")

    with open(OUTPUT / "timing_summary.csv", newline="", encoding="utf-8") as handle:
        times = {(r["repo_id"], r["detector"]): float(r["median_seconds"])
                 for r in csv.DictReader(handle)}
    repos = list(dict.fromkeys(repo for repo, _ in times))
    series = {d: [times[r, d] for r in repos] for d in NAMES}
    grouped_bars(OUTPUT / "chart_runtime.png", "Median scan time of 5 runs, seconds",
                 ["timing_01\n(1,000 commits)" if r == "timing_01" else r for r in repos], series,
                 "Seconds", 1.18 * max(max(v) for v in series.values()),
                 {d: [f"{v:.2f}" for v in series[d]] for d in NAMES})
    print(json.dumps(decision, indent=2))


if __name__ == "__main__":
    main()
