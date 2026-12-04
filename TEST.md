# Tests

## Method

1. **Official dev set** (the kit's 8 public examples, `kit/examples/`):
   run `main.py` over the 8 `.in` files, then score each `.out` with the
   kit's own checker (`examples/reference/checker/main.ts`, Node 22):
   `node checker/main.ts <input> <expected> <output>` — exit 0 accepts.
   Points per case come from `examples/reference/manifest.json`
   (dev-1…dev-4: 13 points each, dev-5…dev-8: 12 points each; total 100).
2. **Synthetic stress set** (20 hand-built cases in `/tmp`, not part of the
   submission): slow linear rise, big step, spike, rule-C tail, rule-A
   (< 15 readings), rule-B (span < 14 days), step across a floor gap,
   restart transient, drift, rise with interleaved floor readings and
   glitches, two-stage rise, step with a 3-day ramp, partial-recovery spike,
   recurring two-level pattern, small +20% step, convex (accelerating) rise,
   30000-reading step, 4-reading input, step *down*, rise-then-plateau.
   Scored with the same label + onset-tolerance rule (onset within 4 days
   of the bracket formed by the adjacent active readings).
3. **Timing**: the largest input (30000 readings) and three 30000-reading
   worst cases (flat `no_change`, recurring levels, slow rise) timed with
   `time`, limit 1.2 s per case.

## Results

### Official dev set — 100 / 100

| case | expected | got | points |
|------|----------|-----|--------|
| dev-1 | sustained_rise, 42.0869 | sustained_rise, 39.085 | 13 |
| dev-2 | no_change | no_change | 13 |
| dev-3 | insufficient_data | insufficient_data | 13 |
| dev-4 | step_stable, 74.088 | step_stable, 74.84 | 13 |
| dev-5 | no_change | no_change | 12 |
| dev-6 | step_stable, 50.9925 | step_stable, 50.9925 | 12 |
| dev-7 | spike_recovery, 38.9931 | spike_recovery, 39.01 | 12 |
| dev-8 | no_change | no_change | 12 |

All 8 cases pass the official checker. Largest onset error is dev-1
(−3.0 days, tolerance ±4 days).

### Synthetic stress set — 15 / 20

Passes: big step, spike, rule-C tail, rule-A, rule-B, step with ramp,
partial-recovery spike, recurring levels (correctly `no_change`), small step,
30000-reading step (onset error +0.19 d), tiny input, step down
(`no_change`), restart transient, drift, two-stage rise (label correct).

Fails (all onset-latency on slow/gradual rises, labels correct except s1):
- s1 slow linear rise (+60% over 45 d): onset +22.6 d late, labelled step.
- s10 rise with floor readings + glitches: onset +9.0 d late.
- s16 convex rise: onset +5.6 d late.
- s20 rise-then-plateau: onset +6.8 d late.
- s7 step across a 20-day floor gap: onset +23 d late *under a bracket
  computed from raw readings including floor values*; under the checker's
  active-reading bracket ([last pre-gap, first post-gap] = 22 days wide)
  the answer 58.04 lies inside the ±4-day tolerance, so it would pass.

### Timing

- 30000-reading step: 0.44 s.
- Three 30000-reading worst cases (flat, recurring, slow rise): 1.87 s
  total (~0.62 s each). Limit is 1.2 s per case.
- 8 dev cases: ~0.05 s total.

## Reproduce

```sh
# dev set (needs the kit at ../kit/...-kit and node)
MAKEFUN_INPUT_DIR=../kit/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08-kit/examples/input \
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
for k in 1 2 3 4 5 6 7 8; do
  node ../kit/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08-kit/examples/reference/checker/main.ts \
    ../kit/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08-kit/examples/input/dev-$k.in \
    ../kit/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08-kit/examples/reference/dev-$k.out \
    /tmp/out/dev-$k.out
done
```
