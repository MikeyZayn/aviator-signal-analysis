"""Repeat the discovery search and verify it can detect a planted signal."""

import argparse
import json
from pathlib import Path

import numpy as np

from analysis import MAX_STREAK, MIN_DISCOVERY_SAMPLE, MODEL_RETURN, STREAK_THRESHOLD, Rate


def repeat_experiments(seed, repeats, blocks):
    rng = np.random.default_rng(seed)
    base = MODEL_RETURN / STREAK_THRESHOLD
    low = 1 - base
    planted = 0.65
    # Exact suffix lengths 0 through 11 end at a preceding high. Length 12 fills the block.
    suffix = np.array([base * low**length for length in range(MAX_STREAK)] + [low**MAX_STREAK])

    def phase(chance):
        # Joint categories pair each exact history length with a hit or miss in the next round.
        outcomes = rng.multinomial(blocks, np.concatenate((suffix * chance, suffix * (1 - chance))), size=repeats)
        hits, misses = np.split(outcomes, 2, axis=1)
        hits = np.cumsum(hits[:, ::-1], axis=1)[:, ::-1][:, 1:]
        misses = np.cumsum(misses[:, ::-1], axis=1)[:, ::-1][:, 1:]
        return hits, hits + misses

    discovery_hits, discovery_count = phase(np.full(MAX_STREAK + 1, base))
    holdout_hits, holdout_count = phase(np.full(MAX_STREAK + 1, base))
    rates = np.divide(discovery_hits, discovery_count, out=np.zeros_like(discovery_hits, dtype=float), where=discovery_count > 0)
    rates[discovery_count < MIN_DISCOVERY_SAMPLE] = -1
    winner = np.argmax(rates, axis=1)
    rows = np.arange(repeats)
    discovered = rates[rows, winner] >= 0
    observed = discovered & (holdout_count[rows, winner] > 0)
    selected_discovery = rates[rows[discovered], winner[discovered]]
    selected_holdout = holdout_hits[rows[observed], winner[observed]] / holdout_count[rows[observed], winner[observed]]

    control_chances = np.full(MAX_STREAK + 1, base)
    control_chances[3:] = planted
    control_hits, control_count = phase(control_chances)
    fixed_null = [Rate(int(h), int(n)).summary() for h, n in zip(holdout_hits[:, 2], holdout_count[:, 2])]
    fixed_control = [Rate(int(h), int(n)).summary() for h, n in zip(control_hits[:, 2], control_count[:, 2])]
    benchmark = 28 / 54  # The default discovery winner in results.json.
    return {
        "seed": seed, "repeats": repeats, "blocks_per_phase": blocks,
        "qualifying_discoveries": len(selected_discovery), "observed_holdouts": len(selected_holdout),
        "null_probability": base, "planted_probability": planted,
        "discovery_benchmark": benchmark,
        "discovery_at_least_benchmark": float(np.mean(selected_discovery >= benchmark)),
        "selected_rule_median_discovery": float(np.median(selected_discovery)),
        "selected_rule_median_holdout": float(np.median(selected_holdout)),
        "fixed_null_above_baseline_interval": sum(row["wilson_95"][0] > base for row in fixed_null),
        "fixed_control_above_baseline_interval": sum(row["wilson_95"][0] > base for row in fixed_control),
        "selected_discovery_rates": selected_discovery.tolist(),
        "selected_holdout_rates": selected_holdout.tolist(),
        "fixed_null_rates": [row["rate"] for row in fixed_null],
        "fixed_control_rates": [row["rate"] for row in fixed_control],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=810)
    parser.add_argument("--repeats", type=int, default=500)
    parser.add_argument("--output", type=Path, default=Path("robustness.json"))
    args = parser.parse_args()
    if args.repeats < 1 or args.seed < 0:
        parser.error("Use a positive repeat count and a nonnegative seed")
    result = repeat_experiments(args.seed, args.repeats, blocks=50_000)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
