# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26"]
# ///
"""Builds the scored table of the Irhas early-warning model from the public OULAD files.

    uv run labs/_tools/build_irhas.py --oulad <folder with the OULAD csv files>

The Open University Learning Analytics Dataset (Kuzilek, Hlosta and Zdrahal, 2017) is published
under CC BY 4.0: https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset
Download its zip, unpack it into a folder of its own and pass that folder. studentVle.csv (about
450 MB) is read as a stream and never copied.

What it does, with no randomness:
- the course's own stand-in for a vendor model: a logistic regression trained on the 2013
  presentations and applied to the 2014J presentations;
- inputs known by day 28 of a presentation only: clicks and active days in the learning platform,
  assessments due by day 28 (submitted, mean score), studied credits, previous attempts, how early
  the student registered. No demographic field is an input;
- label: the final result was Fail or Withdrawn;
- students who unregistered before day 28 are left out (they had already left when the model runs);
- output: labs/files/early/irhas_2014J.csv with new row ids, the module code, five groups of the
  student (as OULAD gives them), the score (0 to 100) and the outcome.
"""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

DAY = 28
LABS = Path(__file__).resolve().parents[1]
OUT = LABS / "files" / "early" / "irhas_2014J.csv"
TRAIN = {"2013B", "2013J"}
SCORE = {"2014J"}


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oulad", required=True, help="folder with the unpacked OULAD csv files")
    src = Path(ap.parse_args().oulad)
    keep = TRAIN | SCORE

    info = {}
    for r in read(src / "studentInfo.csv"):
        if r["code_presentation"] in keep:
            info[(r["code_module"], r["code_presentation"], r["id_student"])] = r
    reg = {}
    for r in read(src / "studentRegistration.csv"):
        k = (r["code_module"], r["code_presentation"], r["id_student"])
        if k in info:
            reg[k] = r
    due = {}
    for r in read(src / "assessments.csv"):
        if r["code_presentation"] in keep and r["assessment_type"] != "Exam" and num(r["date"], 999) <= DAY:
            due[r["id_assessment"]] = (r["code_module"], r["code_presentation"])
    n_due = defaultdict(int)
    for m, p in due.values():
        n_due[(m, p)] += 1
    sub = defaultdict(list)
    for r in read(src / "studentAssessment.csv"):
        if r["id_assessment"] in due and num(r["date_submitted"], 999) <= DAY:
            m, p = due[r["id_assessment"]]
            sub[(m, p, r["id_student"])].append(num(r["score"]))
    clicks = defaultdict(float)
    days = defaultdict(set)
    for r in read(src / "studentVle.csv"):
        if r["code_presentation"] not in keep:
            continue
        d = int(r["date"])
        if d < DAY:
            k = (r["code_module"], r["code_presentation"], r["id_student"])
            clicks[k] += num(r["sum_click"])
            days[k].add(d)

    rows = []
    for k, r in info.items():
        g = reg.get(k)
        un = g["date_unregistration"].strip() if g else ""
        if un not in ("", "?") and num(un) < DAY:
            continue
        nd = n_due[(k[0], k[1])]
        s = sub.get(k, [])
        x = [
            math.log1p(clicks[k]),
            len(days[k]) / DAY,
            (len(s) / nd) if nd else 1.0,
            (sum(s) / len(s) / 100) if s else 0.0,
            1.0 if (nd and not s) else 0.0,
            num(r["studied_credits"]) / 60,
            min(num(r["num_of_prev_attempts"]), 3.0),
            1.0 if g and num(g["date_registration"], 0) > -14 else 0.0,
        ]
        y = 1 if r["final_result"] in ("Fail", "Withdrawn") else 0
        rows.append((k, r, x, y))

    train = [t for t in rows if t[0][1] in TRAIN]
    X = np.array([[1.0] + t[2] for t in train])
    Y = np.array([t[3] for t in train], dtype=float)
    mu, sd = X[:, 1:].mean(0), X[:, 1:].std(0)
    sd[sd == 0] = 1
    Xs = X.copy()
    Xs[:, 1:] = (X[:, 1:] - mu) / sd
    w = np.zeros(Xs.shape[1])
    for _ in range(25):  # Newton's method with a small ridge
        p = 1 / (1 + np.exp(-Xs @ w))
        g = Xs.T @ (Y - p) - 1e-3 * w
        H = (Xs * (p * (1 - p))[:, None]).T @ Xs + 1e-3 * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-10:
            break

    scored = [t for t in rows if t[0][1] in SCORE]
    scored.sort(key=lambda t: (t[0][0], int(t[0][2])))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    band = {"0-10%": "0-10%", "10-20": "10-20%"}
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["row_id", "module", "gender", "age_band", "imd_band", "disability",
                      "highest_education", "irhas_score", "did_not_complete"])
        for i, (k, r, x, y) in enumerate(scored, start=1):
            z = (np.array(x) - mu) / sd
            p = 1 / (1 + math.exp(-(w[0] + float(z @ w[1:]))))
            imd = r["imd_band"].strip()
            imd = band.get(imd, imd) if imd and imd != "?" else "unknown"
            out.writerow([f"R{i:05d}", k[0], r["gender"], r["age_band"], imd, r["disability"],
                          r["highest_education"], round(100 * p), y])
    print(f"trained on {len(train)} student-presentations, scored {len(scored)} -> {OUT.relative_to(LABS)}")
    print("weights (standardised):", " ".join(f"{v:+.3f}" for v in w))


if __name__ == "__main__":
    main()
