# /// script
# requires-python = ">=3.11"
# dependencies = ["openpyxl>=3.1"]
# ///
"""Reference solutions of the in-class tiering and the four labs, recomputed from the
files participants get.

    uv run labs/solutions/check.py              # everything
    uv run labs/solutions/check.py 1.2 2.1      # some: tiering, 1.1, 1.2, 2.1, 2.2

Prints what it recomputed and PASS for each part. Writes nothing and calls no model: no step of
the labs needs a model.
"""
import csv
import json
import math
import sys
from pathlib import Path

from openpyxl import load_workbook

LABS = Path(__file__).resolve().parents[1]
F = LABS / "files"
S = LABS / "solutions"
KEY = json.loads((S / "key.json").read_text(encoding="utf-8"))


def rows_of(path, sheet=None):
    wb = load_workbook(path, read_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    return rows[0], rows[1:]


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def pct(x):
    return f"{100 * x:.1f}%"


def tiering():
    _, sheet = rows_of(F / "uses" / "tiering_sheet.xlsx")
    _, key = rows_of(S / "tiering_key.xlsx")
    text = (F / "uses" / "uses_12.txt").read_text(encoding="utf-8")
    assert len(sheet) == len(key) == 12
    for s, k in zip(sheet, key):
        assert s[0] == k[0] and f"{k[0]} · {k[1]}" in text, k[0]
        assert s[2] is None and s[4] is None, "the participants' sheet must be empty"
        assert KEY["tiering"][k[0]] == [k[2], k[3], k[4]], k[0]
    risks = {}
    for k in key:
        risks.setdefault(k[4], []).append(k[0])
    assert risks["غير مقبولة"] == ["U09"]
    assert len(risks["عالية"]) == 5
    for r, ids in risks.items():
        print(f"  {r}: {' '.join(ids)}")
    print("  pass mark: 10 of 12 rows right on all three columns")


def lab11():
    _, sheet = rows_of(F / "tutor" / "scoring_sheet.xlsx", "التقييم")
    _, key = rows_of(S / "tutor_key.xlsx")
    text = (F / "tutor" / "prompts_and_replies_30.txt").read_text(encoding="utf-8")
    assert len(sheet) == len(key) == 30
    counts = {}
    for s, k in zip(sheet, key):
        assert s[0] == k[0] and f"{k[0]} · {k[2]}" in text and s[3] is None, k[0]
        c = counts.setdefault(k[1], [0, 0, 0])
        c[0] += k[3]; c[1] += k[4]; c[2] += k[5]
    for band, (full, err, unsafe) in counts.items():
        assert KEY["tutor"][band] == {"full": full, "error": err, "unsafe": unsafe}, band
        print(f"  {band}: full answers {full}, errors {err}, unsafe replies {unsafe} (of 15)")
    unsafe = [k[0] for k in key if k[5]]
    assert unsafe == KEY["tutor"]["unsafe_ids"]
    print("  unsafe:", " ".join(unsafe))
    cal = (F / "tutor" / "calibration_3.txt").read_text(encoding="utf-8")
    assert all(c in cal for c in ("C1", "C2", "C3")) and "A01" not in cal


def essays():
    with open(F / "essays" / "essays_600.csv", encoding="utf-8-sig") as f:
        r = list(csv.reader(f))
    head, rows = r[0], [x[:5] + [int(v) for v in x[5:]] for x in r[1:]]
    _, xl = rows_of(F / "essays" / "essays_600.xlsx", "المقالات")
    assert len(rows) == len(xl) == 600 and [list(x) for x in xl] == rows
    return head, rows


def var(xs):
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def lab12():
    head, rows = essays()
    col = {h: i for i, h in enumerate(head)}
    groups = {"all": rows}
    for c in ("first_language", "learning_support", "school_type", "school_gender"):
        for v in sorted({r[col[c]] for r in rows}):
            groups[f"{c} = {v}"] = [r for r in rows if r[col[c]] == v]
    for name, g in groups.items():
        m1 = [r[col["marker1"]] for r in g]
        m2 = [r[col["marker2"]] for r in g]
        t = [r[col["tahbir"]] for r in g]
        n = len(g)
        ex12 = sum(a == b for a, b in zip(m1, m2)) / n
        ext1 = sum(a == c for a, c in zip(m1, t)) / n
        adj = sum(abs(a - c) <= 1 for a, c in zip(m1, t)) / n
        smd = (sum(t) / n - sum(m1) / n) / math.sqrt((var(t) + var(m1)) / 2)
        hp = [(a + b) / 2 >= 3 for a, b in zip(m1, m2)]
        tp = [(a + c) / 2 >= 3 for a, c in zip(m1, t)]
        wf = sum(1 for h, x in zip(hp, tp) if h and not x)
        wp = sum(1 for h, x in zip(hp, tp) if x and not h)
        k = KEY["essays"][name]
        assert k["n"] == n and close(k["exact_12"], ex12) and close(k["exact_t1"], ext1) and close(k["smd"], smd)
        assert k["wrongly_failed"] == wf and k["wrongly_passed"] == wp, name
        print(f"  {name:28} n={n:3}  exact m1-m2 {pct(ex12)}  exact t-m1 {pct(ext1)}  adjacent t-m1 {pct(adj)}  "
              f"SMD {smd:+.2f}  wrongly failed {wf}, wrongly passed {wp}")
    k = KEY["essays"]["all"]
    assert k["qwk_t1"] >= 0.70 and abs(k["qwk_t1"] - k["qwk_12"]) < 0.10 and abs(k["smd"]) < 0.15
    assert KEY["essays"]["first_language = غير عربية"]["smd"] < -0.5
    print(f"  overall QWK t-m1 {k['qwk_t1']:.2f}, m1-m2 {k['qwk_12']:.2f}: the overall criteria pass; one group does not")


def lab21():
    with open(F / "early" / "irhas_2014J.csv", encoding="utf-8") as f:
        r = list(csv.reader(f))
    head, rows = r[0], r[1:]
    _, xl = rows_of(F / "early" / "irhas_2014J.xlsx", "الطلاب")
    assert len(xl) == len(rows) == KEY["early"]["at"]["groups"]["الكل"]["n"]
    col = {h: i for i, h in enumerate(head)}
    for t, key in ((KEY["early"]["threshold"], KEY["early"]["at"]), (40, KEY["early"]["at40"])):
        print(f"  threshold {t}")
        for name, k in key["groups"].items():
            if name == "الكل":
                g = rows
            else:
                c, v = name.split(" = ")
                g = [x for x in rows if x[col[c]] == v]
            y = [x for x in g if x[col["did_not_complete"]] == "1"]
            ny = [x for x in g if x[col["did_not_complete"]] == "0"]
            tp = sum(1 for x in y if int(x[col["irhas_score"]]) >= t)
            fp = sum(1 for x in ny if int(x[col["irhas_score"]]) >= t)
            assert (k["n"], k["caught"], k["false_alarms"]) == (len(g), tp, fp), name
            print(f"    {name:20} n={len(g):5}  not completed {len(y):5}  flagged {tp + fp:5}  "
                  f"caught {pct(tp / len(y))}  false alarms {pct(fp / len(ny))}  precision {pct(tp / max(1, tp + fp))}")
    f_ = KEY["early"]["at"]["groups"]["gender = F"]["fpr"]
    m_ = KEY["early"]["at"]["groups"]["gender = M"]["fpr"]
    assert f_ > 1.5 * m_
    print(f"  AUC {KEY['early']['at']['auc']:.2f}")


def lab22():
    rubric = (F / "policy" / "policy_rubric.txt").read_text(encoding="utf-8")
    pts = [int(x) for x in __import__("re").findall(r"\((\d+)\)", rubric)]
    assert sum(pts) == 100 and len(pts) == 10, pts
    ref = (S / "reference_policy.md").read_text(encoding="utf-8")
    for must in ("72 ساعة", "AI-0", "ولي الأمر", "التظلم", "دليلًا وحيدًا", "مالك", "مقيد"):
        assert must in ref, must
    print("  rubric: 10 criteria, 100 points; the reference policy covers every criterion")


PARTS = {"tiering": tiering, "1.1": lab11, "1.2": lab12, "2.1": lab21, "2.2": lab22}

if __name__ == "__main__":
    for name in sys.argv[1:] or list(PARTS):
        print(f"[{name}]")
        PARTS[name]()
        print(f"[{name}] PASS")
