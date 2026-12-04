"""Vibration trend classification and onset estimation.

Reads irregularly sampled vibration series and classifies the trend as one of
sustained_rise, step_stable, spike_recovery, no_change, or insufficient_data,
estimating the onset time of the change when there is one.

Method (all in log10 amplitude space, so multiplicative changes are additive):
  1. Detect and drop inactive "floor" readings (gap-split peeling, a local
     per-side test, and a run test) so they cannot masquerade as a level.
  2. Smooth the active series with a trailing 5-reading median (S) and a
     trailing 7-reading median (S7).
  3. Scan for the first sustained departure: S above a trailing 20-day
     baseline or the global early baseline by DELTA (0.065 dex ~ 16%),
     confirmed by the median of S over the next 10 days.
  4. Refine the onset by walking back on S7 while it stays above the
     firing threshold.
  5. Classify from the pre/post levels: a spike recovers toward baseline
     (single elevated episode at a high threshold), a rise keeps climbing
     (early vs late post-onset level), otherwise a stable step. The
     confirmation rules ( >= 6 pre readings spanning >= 10 days,
     >= 7 post readings spanning >= 14 days) and the tail rule C are
     enforced; rule A (< 15 active readings) and rule B (active span
     < 14 days) give insufficient_data.

Standard library only. Reads *.in files from MAKEFUN_INPUT_DIR (default
/input) and writes the matching *.out file to MAKEFUN_OUTPUT_DIR (default
/output) as one strict JSON line: {"label": ..., "onset_time": ...}.
"""
import json, math, os
from bisect import bisect_left, bisect_right

DELTA = 0.065
SIG = 0.08
LOG = math.log10


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return 0.0
    m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def pct(xs, q):
    s = sorted(xs)
    if not s:
        return 0.0
    return s[min(len(s) - 1, max(0, int(q * len(s))))]


def detect_floor(t, lv):
    n = len(lv)
    floor = [False] * n
    # ---- gap-split peeling ----
    for _ in range(3):
        idx = [i for i in range(n) if not floor[i]]
        if len(idx) < 4:
            break
        vals = sorted((lv[i], i) for i in idx)
        best = None
        lim = int(len(vals) * 0.6)
        for s in range(1, max(2, lim)):
            g = vals[s][0] - vals[s - 1][0]
            if best is None or g > best[0]:
                best = (g, s)
        if best is None or best[0] < 0.25:
            break
        g, s = best
        low_idx = [vals[q][1] for q in range(s)]
        low_vals = [lv[i] for i in low_idx]
        if pct(low_vals, 0.75) - pct(low_vals, 0.25) >= 0.45:
            break
        low_sorted = sorted(low_idx)
        blocks = []
        cur = [low_sorted[0]]
        for i in low_sorted[1:]:
            if i == cur[-1] + 1:
                cur.append(i)
            else:
                blocks.append(cur)
                cur = [i]
        blocks.append(cur)
        flag = False
        if len(blocks) >= 2:
            flag = True
        else:
            b = blocks[0]
            post = [i for i in range(b[-1] + 1, n) if not floor[i]]
            post_span = (t[post[-1]] - t[b[-1]]) if post else 0.0
            if post_span < 14.0:
                flag = True
            else:
                bcnt = len(b)
                bspan = max(t[b[-1]] - t[b[0]], 0.01)
                d_run = bcnt / bspan
                d_adj = None
                for side in (range(max(0, b[0] - 8), b[0]),
                             range(b[-1] + 1, min(n, b[-1] + 9))):
                    tt = [t[i] for i in side if not floor[i]]
                    if len(tt) >= 2:
                        sp = max(tt) - min(tt)
                        if sp > 0:
                            dd = len(tt) / sp
                            d_adj = dd if d_adj is None else max(d_adj, dd)
                if g >= 0.75 and d_adj is not None and d_run / d_adj < 0.8:
                    flag = True
        if not flag:
            break
        for i in low_idx:
            floor[i] = True
    # ---- local test: per-side 75th pct ----
    for _ in range(3):
        changed = False
        for i in range(n):
            if floor[i]:
                continue
            before = [lv[j] for j in range(max(0, i - 8), i) if not floor[j]]
            after = [lv[j] for j in range(i + 1, min(n, i + 9)) if not floor[j]]
            if len(before) >= 2 and len(after) >= 2:
                if lv[i] < pct(before, 0.75) - 0.42 and lv[i] < pct(after, 0.75) - 0.42:
                    floor[i] = True
                    changed = True
            elif len(before) >= 2 or len(after) >= 2:
                # boundary reading: one-sided test with a stricter margin
                side = before if len(before) >= 2 else after
                if lv[i] < pct(side, 0.75) - 0.55:
                    floor[i] = True
                    changed = True
        if not changed:
            break
    # ---- run test ----
    unflag = [lv[i] for i in range(n) if not floor[i]]
    if unflag:
        lhi = pct(unflag, 0.75)
        cand = [lv[i] < lhi - 0.65 for i in range(n)]
        i = 0
        while i < n:
            if not cand[i] or floor[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and cand[j + 1] and not floor[j + 1]:
                j += 1
            r_med = median([lv[k] for k in range(i, j + 1)])
            adj = []
            for side in (range(max(0, i - 8), i), range(j + 1, min(n, j + 9))):
                adj += [lv[k] for k in side if not floor[k] and not cand[k]]
            if adj:
                a_med = median(adj)
                d_run = (j - i + 1) / max(t[j] - t[i], 0.01)
                d_adj = None
                for side in (range(max(0, i - 8), i), range(j + 1, min(n, j + 9))):
                    tt = [t[k] for k in side if not floor[k] and not cand[k]]
                    if len(tt) >= 2:
                        sp = max(tt) - min(tt)
                        if sp > 0:
                            dd = len(tt) / sp
                            d_adj = dd if d_adj is None else max(d_adj, dd)
                ok = r_med < a_med - 0.75
                if ok and d_run is not None and d_adj is not None:
                    ok = (d_run / d_adj < 0.8) or (r_med < a_med - 1.0)
                if ok:
                    for k in range(i, j + 1):
                        floor[k] = True
            i = j + 1
    return floor


def smooth_trail(la, w=5):
    m = len(la)
    out = []
    for i in range(m):
        lo = max(0, i - w + 1)
        out.append(median(la[lo:i + 1]))
    return out


def solve(t, v):
    n = len(t)
    lv = [LOG(x) for x in v]
    floor = detect_floor(t, lv)
    act = [i for i in range(n) if not floor[i]]
    m = len(act)
    if m < 15:
        return "insufficient_data", None
    ta = [t[i] for i in act]
    la = [lv[i] for i in act]
    if ta[-1] - ta[0] < 14:
        return "insufficient_data", None
    S = smooth_trail(la, 5)
    S7 = smooth_trail(la, 7)
    L0g = pct(S[:min(25, m)], 0.75)

    def trail_base(k):
        """Median of S over the 20 days before k; None when too few readings."""
        tk = ta[k]
        start = bisect_left(ta, tk - 20.0, 0, k)
        vals = S[start:k]
        if len(vals) < 10:
            return None
        return median(vals)

    def sustained(j, ref):
        tj = ta[j]
        end = bisect_right(ta, tj + 10.0, j, m)
        vals = S[j:end]
        if len(vals) < 2:
            vals = S[j:j + 3]
        return len(vals) >= 2 and median(vals) > ref + DELTA

    def refine_onset(j, thr):
        """Walk back on S7 while it stays above the firing threshold."""
        k = j
        while k > 0 and S7[k] > thr and ta[j] - ta[k] <= 30.0:
            k -= 1
        if k >= j:
            return ta[j] if j == 0 else 0.5 * (ta[j - 1] + ta[j])
        if S7[k] > thr:
            return ta[0]
        return 0.5 * (ta[k] + ta[k + 1])

    def classify(onset):
        pre = [k for k in range(m) if ta[k] < onset - 1e-9]
        post = [k for k in range(m) if ta[k] >= onset - 1e-9]
        if len(pre) < 6 or (len(pre) >= 2 and ta[pre[-1]] - ta[pre[0]] < 10.0 - 1e-9):
            return None
        if len(post) < 7 or (ta[post[-1]] - ta[post[0]]) < 14.0 - 1e-9:
            return "unconfirmed"
        L0 = median([S[k] for k in pre])
        spost = [S[k] for k in post]
        Lpeak = pct(spost, 0.90)
        q = max(1, len(spost) // 4)
        L2 = median(spost[-q:])
        # time-windowed early vs late level (skips the step ramp):
        # a step is already at its plateau by onset+5d; a rise keeps climbing
        def win_level(t0, t1, fallback):
            vals = [S[k] for k in post if t0 <= ta[k] - onset < t1]
            if len(vals) >= 2:
                return median(vals)
            return fallback
        slope = 0.0
        if len(spost) >= 9:
            e = win_level(2.0, 5.0, median(spost[2:5]) if len(spost) > 4 else spost[0])
            l = win_level(12.0, 20.0, median(spost[-3:]))
            slope = l - e
        dpeak = Lpeak - L0
        d2 = L2 - L0
        if dpeak < SIG:
            return None
        if dpeak - d2 >= 0.08 and d2 < 0.5 * dpeak:
            # count elevated episodes at a high threshold so that noise on
            # the recovered level cannot split one spike into many;
            # an episode BEFORE the candidate onset means a recurring level
            hi = L0 + 0.75 * dpeak

            def count_eps(lo_idx, hi_idx):
                c = 0
                kk = lo_idx
                while kk <= hi_idx:
                    if S[kk] > hi:
                        e0 = kk
                        while kk <= hi_idx and S[kk] > hi:
                            kk += 1
                        if ta[kk - 1] - ta[e0] >= 2.0 and (kk - e0) >= 3:
                            c += 1
                    else:
                        kk += 1
                return c

            pre_eps = count_eps(0, post[0] - 1) if post[0] > 0 else 0
            post_eps = count_eps(post[0], post[-1])
            if pre_eps == 0 and post_eps == 1:
                return ("spike_recovery", onset)
            return None
        if slope >= 0.05:
            return ("sustained_rise", onset)
        return ("step_stable", onset)

    j = 0
    while j < m:
        lb = trail_base(j)
        ref = None
        if lb is not None and S[j] > lb + DELTA:
            ref = lb
        elif S[j] > L0g + DELTA:
            ref = L0g
        if ref is not None and sustained(j, ref):
            onset = refine_onset(j, ref + DELTA)
            res = classify(onset)
            if isinstance(res, tuple):
                return res[0], res[1]
            if res == "unconfirmed":
                break
            # rejected: skip past this whole elevated run (allowing up to
            # 2 stray below-threshold readings as noise) so the scan does
            # not re-fire classify() on every reading of the same episode
            thr = ref + DELTA
            k = j + 1
            below = 0
            while k < m:
                if S[k] <= thr:
                    below += 1
                    if below >= 3:
                        break
                else:
                    below = 0
                k += 1
            j = k
            continue
        j += 1
    return check_tail(ta, la, S)


def check_tail(ta, la, S):
    m = len(ta)
    S3 = smooth_trail(la, 3)
    base = S[:max(1, m - 5)]
    L0 = median(base)
    cnt = 0
    k = m - 1
    while k >= 0 and S3[k] > L0 + DELTA:
        cnt += 1
        k -= 1
    if 2 <= cnt <= 5 and k >= 0:
        mid = 0.5 * (ta[k] + ta[k + 1])
        if ta[-1] - mid < 7.0:
            tail_vals = la[k + 1:]
            if tail_vals[-1] < tail_vals[0] - 0.08:
                return "no_change", None
            early = S[:max(1, int(m * 0.66))]
            if early and abs(median(tail_vals) - pct(early, 0.9)) < 0.05:
                return "no_change", None
            return "insufficient_data", None
    return "no_change", None


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    for f in files:
        stem = f[:-3]
        try:
            with open(os.path.join(in_dir, f), "r", encoding="utf-8") as fh:
                d = json.load(fh)
            label, onset = solve(d["timestamps"], d["values"])
        except Exception:
            # one malformed file must not kill the whole batch
            label, onset = "insufficient_data", None
        with open(os.path.join(out_dir, stem + ".out"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"label": label, "onset_time": onset}) + "\n")


if __name__ == "__main__":
    main()
