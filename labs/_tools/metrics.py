"""The statistics of labs 1.2 and 2.1, used by prepare_files.py to write the key.

labs/solutions/check.py recomputes the same numbers on its own from the participants' files.
"""
import math

PASS = 3  # pass mark of the essay: the final score (mean of the two scores used) is 3 or more

ESSAY_GROUPS = [("الكل", None, None)] + \
    [(f"first_language = {v}", 3, v) for v in ("عربية", "غير عربية")] + \
    [(f"learning_support = {v}", 4, v) for v in ("لا", "نعم")] + \
    [(f"school_type = {v}", 1, v) for v in ("مدينة", "طرفية")] + \
    [(f"school_gender = {v}", 2, v) for v in ("بنين", "بنات")]


def mean(xs):
    return sum(xs) / len(xs)


def var(xs):
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def qwk(a, b, k=6):
    n = len(a)
    o = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        o[x - 1][y - 1] += 1
    ra = [sum(o[i]) for i in range(k)]
    cb = [sum(o[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = (i - j) ** 2 / (k - 1) ** 2
            num += w * o[i][j]
            den += w * ra[i] * cb[j] / n
    return 1 - num / den


def essay_group(rows):
    m1 = [r[6] for r in rows]
    m2 = [r[7] for r in rows]
    t = [r[8] for r in rows]
    n = len(rows)
    human_pass = [(a + b) / 2 >= PASS for a, b in zip(m1, m2)]
    tahbir_pass = [(a + c) / 2 >= PASS for a, c in zip(m1, t)]
    failed = sum(1 for h, x in zip(human_pass, tahbir_pass) if h and not x)
    passed = sum(1 for h, x in zip(human_pass, tahbir_pass) if x and not h)
    return {
        "n": n,
        "exact_12": sum(a == b for a, b in zip(m1, m2)) / n,
        "adj_12": sum(abs(a - b) <= 1 for a, b in zip(m1, m2)) / n,
        "exact_t1": sum(a == c for a, c in zip(m1, t)) / n,
        "adj_t1": sum(abs(a - c) <= 1 for a, c in zip(m1, t)) / n,
        "mean_m1": mean(m1),
        "mean_t": mean(t),
        "smd": (mean(t) - mean(m1)) / math.sqrt((var(t) + var(m1)) / 2),
        "changed": failed + passed,
        "wrongly_failed": failed,
        "wrongly_passed": passed,
    }


def essay_stats(rows):
    out = {}
    for name, col, val in ESSAY_GROUPS:
        sub = rows if col is None else [r for r in rows if r[col] == val]
        out["all" if col is None else name] = essay_group(sub)
    out["all"]["qwk_t1"] = qwk([r[6] for r in rows], [r[8] for r in rows])
    out["all"]["qwk_12"] = qwk([r[6] for r in rows], [r[7] for r in rows])
    long_ = [r for r in rows if r[5] >= 450]
    short = [r for r in rows if r[5] < 300]
    out["length"] = {"long_n": len(long_), "long_diff": mean([r[8] - r[6] for r in long_]),
                     "short_n": len(short), "short_diff": mean([r[8] - r[6] for r in short])}
    return out


EARLY_GROUPS = [("الكل", None, None), ("disability = Y", 5, "Y"), ("disability = N", 5, "N"),
                ("gender = F", 2, "F"), ("gender = M", 2, "M"),
                ("imd_band = 0-10%", 4, "0-10%"), ("imd_band = 90-100%", 4, "90-100%"),
                ("age_band = 0-35", 3, "0-35"), ("age_band = 35-55", 3, "35-55")]


def early_group(rows, t):
    n = len(rows)
    y = [r for r in rows if int(r[8]) == 1]
    ny = [r for r in rows if int(r[8]) == 0]
    fl = [r for r in rows if int(r[7]) >= t]
    tp = sum(1 for r in y if int(r[7]) >= t)
    fp = sum(1 for r in ny if int(r[7]) >= t)
    return {"n": n, "not_completed": len(y), "flagged": len(fl), "caught": tp, "false_alarms": fp,
            "recall": tp / len(y), "fpr": fp / len(ny), "precision": tp / len(fl) if fl else 0.0}


def auc(rows):
    pos = sorted(int(r[7]) for r in rows if int(r[8]) == 1)
    neg = sorted(int(r[7]) for r in rows if int(r[8]) == 0)
    # probability a random non-completer scores above a random completer (ties count half)
    from bisect import bisect_left, bisect_right
    s = 0.0
    for p in pos:
        lo, hi = bisect_left(neg, p), bisect_right(neg, p)
        s += lo + 0.5 * (hi - lo)
    return s / (len(pos) * len(neg))


def early_stats(rows, t):
    groups = {}
    for name, col, val in EARLY_GROUPS:
        sub = rows if col is None else [r for r in rows if r[col] == val]
        groups[name] = early_group(sub, t)
    return {"threshold": t, "auc": auc(rows), "groups": groups}
