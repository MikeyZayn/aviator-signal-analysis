"""Render the experiment's three main comparisons as a shareable figure."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def draw_rates(ax, title, rows, reference, limits):
    positions = range(len(rows) - 1, -1, -1)
    for position, (label, rate) in zip(positions, rows):
        midpoint = rate["rate"]
        lower, upper = rate["wilson_95"]
        ax.errorbar(
            midpoint, position, xerr=[[midpoint - lower], [upper - midpoint]],
            fmt="o", color="#36d5c4", markersize=8, capsize=4, linewidth=2,
        )
        ax.text(
            1.02, position, f"{midpoint:.1%}\n{rate['count']:,} rounds", va="center",
            transform=ax.get_yaxis_transform(), color="#f1f5f9", fontsize=10,
        )
    ax.axvline(reference, color="#ffbb72", linestyle="--", linewidth=1.5)
    ax.set(title=title, xlim=limits, ylim=(-0.6, len(rows) - 0.4))
    ax.set_yticks(list(positions), [label for label, _ in rows])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)


def draw_robustness(results, destination):
    figure, axes = plt.subplots(2, 1, figsize=(7.2, 9.6))
    figure.subplots_adjust(left=0.13, right=0.93, bottom=0.13, top=0.78, hspace=0.62)
    figure.text(0.09, 0.94, "GAMBLING MATHEMATICS MADE EASY", color="#36d5c4", fontsize=13)
    figure.text(0.09, 0.91, f"What changes over\n{results['repeats']:,} repeats?", va="top", fontsize=29, weight="bold")

    samples = [
        ("The best-looking streak under independence", [
            ("Discovery", results["selected_discovery_rates"]),
            ("Fresh holdout", results["selected_holdout_rates"]),
        ]),
        ("Three-low rule with and without a planted effect", [
            ("Independent rounds", results["fixed_null_rates"]),
            ("Planted effect", results["fixed_control_rates"]),
        ]),
    ]
    for ax, (title, series) in zip(axes, samples):
        for (label, values), color in zip(series, ("#ffbb72", "#36d5c4")):
            ax.hist(values, bins=[index / 100 for index in range(101)], color=color, alpha=0.72, label=label)
        ax.axvline(results["null_probability"], color="#f1f5f9", linestyle="--", linewidth=1.5)
        all_values = [value for _, values in series for value in values]
        ax.set(xlim=(min(all_values) - 0.02, max(all_values) + 0.02), ylabel="Runs")
        ax.set_title(title, loc="left", fontsize=12)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.legend(facecolor="#1f2937", edgecolor="none", fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].set_xlabel("Share of qualifying next rounds reaching 2×")
    figure.text(0.09, 0.045, "All data are synthetic. The dashed line marks 48.5%, the rate under independence.\n"
                "The planted model sets a 65% rate after three or more lows by construction.",
                fontsize=9, color="#cbd5e1")
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("results.json"))
    parser.add_argument("--output", type=Path, default=Path("signal-check.png"))
    parser.add_argument("--robustness-input", type=Path, default=Path("robustness.json"))
    parser.add_argument("--robustness-output", type=Path, default=Path("signal-repeats.png"))
    args = parser.parse_args()
    results = json.loads(args.input.read_text(encoding="utf-8"))
    trials = {row["low_rounds"]: row for row in results["streak_trials"]}
    selected_length = results["selected_streak"]
    fixed_streak = trials[3]["holdout"]
    if selected_length is None or not fixed_streak["count"]:
        parser.error("The chart requires a qualifying discovery rule and at least one three-low holdout streak")
    selected = trials[selected_length]
    if not selected["holdout"]["count"]:
        parser.error("The selected rule has no eligible holdout rounds")

    two_reference = results["model"]["reaches_two"]
    five_reference = results["model"]["always_below_five_accuracy"]
    with plt.rc_context({
        "figure.facecolor": "#111827", "axes.facecolor": "#111827",
        "axes.labelcolor": "#f1f5f9", "text.color": "#f1f5f9",
        "xtick.color": "#cbd5e1", "ytick.color": "#cbd5e1", "axes.edgecolor": "#64748b",
    }):
        figure, axes = plt.subplots(3, 1, figsize=(7.2, 9.6))
        figure.subplots_adjust(left=0.24, right=0.78, bottom=0.12, top=0.77, hspace=0.85)
        figure.text(0.09, 0.94, "GAMBLING MATHEMATICS MADE EASY", color="#36d5c4", fontsize=13)
        figure.text(0.09, 0.91, "Do the streaks predict\nthe next crash?", va="top", fontsize=29, weight="bold")
        draw_rates(axes[0], "Reaching 2× in the holdout", [
            ("All rounds", results["reaches_two_all"]["holdout"]), ("After 3 lows", fixed_streak),
        ], two_reference, (0.44, 0.53))
        draw_rates(axes[1], f"Best discovery rule · {selected_length} lows", [
            ("Discovery", selected["discovery"]), ("Holdout", selected["holdout"]),
        ], two_reference, (0.34, 0.75))
        draw_rates(axes[2], "Accuracy of always saying ‘below 5×’", [
            ("Holdout", results["always_below_five_holdout"]),
        ], five_reference, (0.77, 0.84))
        # Autoscale custom runs when a wide interval would otherwise be clipped.
        for axis in axes:
            left, right = axis.get_xlim()
            data_left, _, data_right, _ = axis.dataLim.extents
            axis.set_xlim(max(0, min(left, data_left - 0.01)), min(1, max(right, data_right + 0.01)))
        figure.text(0.09, 0.05, "Synthetic rounds · Points show observed rates · Bars show 95% Wilson intervals\n"
                    "Dashed lines show the theoretical rate for each comparison.", fontsize=9, color="#cbd5e1")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(args.output, dpi=180)
        plt.close(figure)
        draw_robustness(json.loads(args.robustness_input.read_text(encoding="utf-8")), args.robustness_output)


if __name__ == "__main__":
    main()
