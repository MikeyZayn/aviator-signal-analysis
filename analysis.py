"""Test streak claims with independent synthetic crash multipliers."""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from math import sqrt
from pathlib import Path


MODEL_RETURN = 0.97
STREAK_THRESHOLD = 2.0
ACCURACY_THRESHOLD = 5.0
MAX_STREAK = 12
MIN_DISCOVERY_SAMPLE = 50


@dataclass(frozen=True)
class Rate:
    hits: int
    count: int

    @property
    def value(self) -> float | None:
        return self.hits / self.count if self.count else None

    def summary(self) -> dict:
        if self.count == 0:
            return {"hits": 0, "count": 0, "rate": None, "wilson_95": None}
        z = 1.96
        p = self.hits / self.count
        denominator = 1 + z**2 / self.count
        center = (p + z**2 / (2 * self.count)) / denominator
        half_width = z * sqrt(p * (1 - p) / self.count + z**2 / (4 * self.count**2)) / denominator
        return {
            "hits": self.hits,
            "count": self.count,
            "rate": p,
            "wilson_95": [max(0.0, center - half_width), min(1.0, center + half_width)],
        }


def draw_multiplier(rng: random.Random) -> float:
    return max(1.0, MODEL_RETURN / (1.0 - rng.random()))


def run_phase(rng: random.Random, blocks: int) -> tuple[Rate, Rate, list[Rate]]:
    """Each independent block uses 12 history rounds and one evaluation round."""
    total_reached_two = 0
    total_below_five = 0
    streak_counts = [0] * MAX_STREAK
    streak_hits = [0] * MAX_STREAK

    for _ in range(blocks):
        consecutive_low = 0
        for _ in range(MAX_STREAK):
            if draw_multiplier(rng) < STREAK_THRESHOLD:
                consecutive_low += 1
            else:
                consecutive_low = 0

        target = draw_multiplier(rng)
        reached_two = target >= STREAK_THRESHOLD
        total_reached_two += reached_two
        total_below_five += target < ACCURACY_THRESHOLD
        for index in range(consecutive_low):
            streak_counts[index] += 1
            streak_hits[index] += reached_two

    streaks = [Rate(hits, count) for hits, count in zip(streak_hits, streak_counts)]
    return Rate(total_reached_two, blocks), Rate(total_below_five, blocks), streaks


def experiment(seed: int, blocks: int) -> dict:
    rng = random.Random(seed)
    discovery_all, _, discovery_streaks = run_phase(rng, blocks)
    eligible = [
        (length, rate.hits / rate.count)
        for length, rate in enumerate(discovery_streaks, start=1)
        if rate.count >= MIN_DISCOVERY_SAMPLE
    ]
    # Freeze the winner before drawing the holdout sample. Ties favor shorter streaks.
    winning_length = max(eligible, key=lambda candidate: (candidate[1], -candidate[0]))[0] if eligible else None
    holdout_all, below_five, holdout_streaks = run_phase(rng, blocks)

    return {
        "seed": seed,
        "blocks_per_phase": blocks,
        "rounds_per_block": MAX_STREAK + 1,
        "minimum_discovery_sample": MIN_DISCOVERY_SAMPLE,
        "model": {
            "return_parameter": MODEL_RETURN,
            "reaches_two": MODEL_RETURN / STREAK_THRESHOLD,
            "always_below_five_accuracy": 1 - MODEL_RETURN / ACCURACY_THRESHOLD,
        },
        "reaches_two_all": {"discovery": discovery_all.summary(), "holdout": holdout_all.summary()},
        "selected_streak": winning_length,
        "streak_trials": [
            {"low_rounds": length, "discovery": discovery.summary(), "holdout": holdout.summary()}
            for length, (discovery, holdout) in enumerate(zip(discovery_streaks, holdout_streaks), start=1)
        ],
        "always_below_five_holdout": below_five.summary(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--blocks", type=int, default=50_000, help="Independent blocks per phase")
    parser.add_argument("--output", type=Path, default=Path("results.json"))
    args = parser.parse_args()
    if args.blocks < 1:
        parser.error("--blocks must be at least 1")

    result = experiment(args.seed, args.blocks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
