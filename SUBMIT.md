# Submit

Bounty: https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08
Prize: $20, winner takes all (1 paid place). Deadline: 2026-12-06 22:00 CST.

## 1. Push the repo to GitHub

Repo: `wx123ai/vibration-trend-classifier` (create it on GitHub first if
needed). Push exactly these files from `repo/`:

- `main.py`
- `README.md`
- `TEST.md`
- `SUBMIT.md`
- `LICENSE`

Do **not** push the `kit/` directory or any test/scratch files. Total repo
size must stay ≤ 1 MiB (currently ~25 KiB).

## 2. Set the GitHub About box (branding — required, or the submission is rejected)

- **Website**: `https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08`
- **Topics**: exactly `makefun` (GitHub autocomplete suggests
  `makefun-bounty` — delete the `-bounty` suffix).

The README already shows the three live badges (bounty, rank, reward) plus
the bounty link at the top.

## 3. Verify before submitting

```sh
# local re-check against the kit dev set (see TEST.md)
MAKEFUN_INPUT_DIR=../kit/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08-kit/examples/input \
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
# expect 8/8 checker passes, 100/100 points
```

## 4. Submit on make.fun

- Open the bounty page, submit the repo
  `https://github.com/wx123ai/vibration-trend-classifier`.
- A transcript (recorded session) is required with the submission. The
  program was built in a recorded session; bundle it with the kit CLI
  (`makefun bundle`) from the session logs — do **not** hand-write or
  upload a raw `.jsonl` log.
- This bounty is a **program** task (Python 3.13, stdlib only, 1.2 s per
  case, 1 CPU / 1024 MB, no network). No sealed recording is needed for
  this one (unlike the Roblox radar task); the transcript bundle is the
  requirement.
- Record the submission ID and claim code. Scoring: 10 hidden tests,
  10 points each; at least 1 must pass to win. Ties go to the smaller
  compressed repo size, then earlier receipt.

## Notes

- The program is deterministic (no randomness, no wall-clock use), so
  repeated runs on the same input are byte-identical.
- Do not submit from a subagent session; the parent agent submits.
