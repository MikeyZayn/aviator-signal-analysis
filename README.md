# Gambling Mathematics Made Easy · Do Aviator Signals Predict the Next Crash?

This project accompanies a two-part Instagram Reel on why crash games can feel predictable and how to test a signal claim. It uses an offline, synthetic model inspired by SPRIBE's Aviator. Every simulated round is independent, so any apparent streak advantage in this experiment comes from sampling noise and the choice of which results to highlight.

![Three plots comparing the fixed streak, the discovery winner, and the always-below-five accuracy baseline](signal-check.png)

## Run the experiment

The analysis uses Python 3.10 or later and the standard library.

```sh
python analysis.py
```

The default run uses seed `42` and writes `results.json`. To try a different sample, use `python analysis.py --seed 123 --blocks 100000 --output another-run.json`. To run the repeated experiment and regenerate both figures, install the plotting and simulation dependencies.

```sh
python -m pip install matplotlib==3.10.8 numpy==2.2.4
python robustness.py
python plot_results.py
```

`results.json` includes each count, rate, and 95% Wilson interval. `robustness.json` stores the rates from the repeated experiments. Both can drive a Manim scene.

## How the trial works

1. **Generate synthetic multipliers.** Draw `U` uniformly from `[0, 1)` and set `M = max(1, 0.97 / (1 − U))`. For a threshold `x > 1`, this gives `P(M ≥ x) = 0.97 / x`. SPRIBE lists 97% theoretical return to player. The crash distribution here is an illustrative assumption. The simulation uses no production algorithm, live rounds, or money.
2. **Split discovery and holdout.** Generate 50,000 independent blocks per phase. Each block has 12 history rounds and one evaluation round, for 1.3 million total draws. Separate blocks keep evaluation outcomes out of the history used to select those same outcomes. All reported counts refer to evaluation rounds.
3. **Try streak lengths from one to twelve.** For each length, look at blocks whose history ends with at least that many consecutive crashes below 2×. Check how often the evaluation round reaches 2×. Pick the largest observed discovery rate among rules with at least 50 qualifying blocks. Ties go to the shorter streak. Freeze that choice before generating the holdout.
4. **Use a baseline.** Compare the fixed three-low rule and the discovery winner against the model's 48.5% rate. For a separate accuracy example, score the claim “below 5×” on every holdout round. It gets 80.6% accuracy in theory because below 5× is the more common outcome.

## What happened with seed 42

| Comparison | Discovery | Holdout | Theory |
| --- | ---: | ---: | ---: |
| Reached 2× across all evaluation rounds | 48.68% (24,342 / 50,000) | 48.72% (24,358 / 50,000) | 48.50% |
| Reached 2× after at least three lows | 49.12% (3,305 / 6,729) | 49.29% (3,356 / 6,809) | 48.50% |
| Reached 2× after at least ten lows, the discovery winner | 51.85% (28 / 54) | 49.21% (31 / 63) | 48.50% |
| Accuracy of always saying “below 5×” | — | 80.72% (40,359 / 50,000) | 80.60% |

The ten-low streak looked best in discovery on just 54 qualifying rounds. Its holdout interval is wide, about 37.3% to 61.2%, and includes the model's 48.5% base rate. The displayed intervals describe each rate individually. The streak groups overlap because a block with ten lows also qualifies for the three-low group, and the discovery winner was chosen after comparing multiple rules.

In the first figure, read the dots as observed rates and the bars as uncertainty. Panel one compares the prespecified three-low rule with the full holdout. Panel two shows how selecting the strongest discovery result can highlight a very small group. Panel three shows the accuracy available from the default guess alone.

## Could the experiment detect a real effect?

![Histograms comparing discovery with fresh holdout and the independent model with a planted signal](signal-repeats.png)

**Repeat the search.** Across 500 independent experiments, 183 discovery winners (36.6%) looked at least as strong as the 51.85% winner from seed 42. The median winning rate was 50.8% in discovery and 48.5% in fresh holdout. The top histogram shows how searching across rules moves the discovery estimates higher, while the fresh results center on the base rate. The repeats sample exact counts from the model's joint probabilities for history length and next-round outcome.

**Plant a signal deliberately.** In a separate positive-control model, the next round reaches 2× with probability 65% after three or more lows. The bottom histogram shows the fixed three-low rule separating the two models. The lower end of its 95% Wilson interval cleared the 48.5% baseline in 500 of 500 planted-effect runs, versus 13 of 500 independent holdout runs. This checks sensitivity to the particular effect we planted.

The high accuracy of the constant guess comes from the frequency of the outcome. A real predictive claim needs a forecast made before each round, a complete record including misses, and better performance than an appropriate baseline on fresh data. This experiment shows how patterns can appear under a known independent model. Establishing how a live implementation behaves would require separate evidence.

## Two-part Reel

- **Part 1 · Why Aviator makes you want one more round.** Start with an illustrative 1.98× crash just before a 2× marker. Show the fast reset and big-win feed, then animate the difference between 100 units wagered and 97 units returned on average.
- **Part 2 · Why Aviator signals look convincing.** Show how a seed can be committed before a round and checked afterward. Cut to the three-low holdout comparison, reveal how the discovery winner changes on fresh data, and close with the 80.6% accuracy baseline.

## Sources

- Published theoretical return. [SPRIBE's Aviator page](https://www.spribe.co/games/aviator)
- Round-generation timing, live bets, and big-win announcements. [Aviator game rules](https://cdn-sp.kertn.net/assets/cms/App_Data/20e8c524-e223-48de-9382-7401c87cd065/PDFs/GameRules/Spribe/GamerulesEN/Aviator.pdf)
- Seed commitments and round checks. [SPRIBE's fairness documentation](https://www.spribe.co/provably-fair)
- Near misses and the desire to keep playing in a lab slot-machine task. [Clark et al., *Neuron*](https://motivation.site.wesleyan.edu/files/2016/06/Clark-2009-Neuron1.pdf)
