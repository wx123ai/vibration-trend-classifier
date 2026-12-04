![bounty](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08.svg)
![rank](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/wx123ai/vibration-trend-classifier/rank.svg)
![reward](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/wx123ai/vibration-trend-classifier/reward.svg)

# Vibration Trend Classification and Onset Estimation

Bounty: [Vibration Trend Classification and Onset Estimation](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)

A Python 3.13 standard-library-only program that reads irregularly sampled
vibration series and classifies the trend, estimating the onset time of the
change when there is one.

## Input / output

- Input: one JSON line per case in `MAKEFUN_INPUT_DIR` (default `/input`),
  file `<name>.in`, with keys `timestamps` (strictly increasing elapsed days
  in [0, 3650]) and `values` (finite positive amplitudes ≤ 1,000,000),
  equal-length arrays of 4–30000 elements.
- Output: one JSON line per case in `MAKEFUN_OUTPUT_DIR` (default `/output`),
  file `<name>.out`, with exactly the keys `label` and `onset_time`:
  - `label`: one of `sustained_rise`, `step_stable`, `spike_recovery`,
    `no_change`, `insufficient_data`.
  - `onset_time`: a finite number within the input time range for a change,
    otherwise `null`.

## Method

All analysis is done in log10 amplitude space, so multiplicative changes
become additive and a 16% level shift is a fixed 0.065 dex step.

1. **Floor removal** (`detect_floor`). Inactive periods log a distinct low
   "floor" level. Three layers remove it: gap-split peeling on the sorted
   log values, a local test (a reading far below the 75th percentile of its
   8 neighbours on each side, one-sided with a stricter margin at the
   series boundaries), and a run test for low runs. Glitches are *not*
   removed — they stay active for counting, as the rules require.
2. **Smoothing**. Trailing 5-reading median `S` for detection, trailing
   7-reading median `S7` for onset walk-back.
3. **Departure scan**. The first sustained departure: `S` above a trailing
   20-day median baseline (needs ≥ 10 readings in the window) or the global
   early baseline (75th percentile of the first 25 `S` values) by DELTA
   (0.065 dex ≈ 16%), confirmed by the median of `S` over the next 10 days.
4. **Onset refinement**. Walk back on `S7` while it stays above the firing
   threshold (the firing baseline + DELTA); the onset is the midpoint
   between the last below-threshold and first above-threshold reading.
5. **Classification** (`classify`). Enforces the confirmation rules
   (≥ 6 pre-onset readings spanning ≥ 10 days, ≥ 7 post-onset readings
   spanning ≥ 14 days) and the significance floor (peak − baseline ≥ 0.08
   dex ≈ 20%):
   - `spike_recovery`: the level peaks then returns toward baseline, with
     exactly one elevated episode at a high threshold (`L0 + 0.75 × dpeak`)
     and no episode before the candidate onset (a recurring operating level
     is not a spike).
   - `sustained_rise`: the level keeps climbing — the median level in the
     window onset+12…20 days is at least 0.05 dex above the level in the
     window onset+2…5 days (time-windowed, so a step ramp does not count).
   - `step_stable`: otherwise — a persistent higher plateau.
   - A candidate that fails the confirmation rules returns `unconfirmed`
     (the scan stops) or `None` (the scan skips past the whole elevated
     run and keeps looking).
6. **Rules A / B / C**.
   - A: fewer than 15 active readings → `insufficient_data`.
   - B: active span < 14 days → `insufficient_data`.
   - C (tail rule, `check_tail`): if the scan finds nothing but the last
     2–5 readings are elevated (counted with a fast trailing-3 median) and
     the last active time is < 7 days after the midpoint between the last
     pre-departure and first elevated tail reading — and it is neither a
     decaying transient nor a return to an earlier high regime — then
     `insufficient_data`; otherwise `no_change`.

## Known limitations

- **Very slow rises.** A rise that gains less than ~4% per day takes many
  days to cross the 16% departure threshold, so the estimated onset can lag
  the true onset by more than the 4-day tolerance. Fast, accelerating, and
  two-stage rises (the dev-set shapes) are located within tolerance.
- **Onset across a long inactive gap.** If the change happens during a long
  floor gap, the onset is placed at the first resumed high reading; the
  checker tolerance is measured against the bracketing *active* readings,
  so a gap of up to ~8 days still passes.
- **Small steps near the noise floor.** A step of ~15% or less is close to
  the ±8–15% measurement noise and the 16% departure threshold, so it may
  be missed or judged `no_change`.

## Performance

All window lookups use binary search (`bisect`); a rejected candidate skips
the whole elevated run instead of re-testing every reading. Worst case
measured locally: 30000 readings in ~0.6 s (limit 1.2 s per case), 8 dev
cases in ~0.05 s.

## Files

- `main.py` — the program (stdlib only, Python 3.13).
- `TEST.md` — test method and results.
- `SUBMIT.md` — submission steps.
- `LICENSE` — MIT.

## Run locally

```sh
MAKEFUN_INPUT_DIR=/path/to/inputs MAKEFUN_OUTPUT_DIR=/path/to/outputs python3 main.py
```
