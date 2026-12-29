"""Check the published aggregate tables using only Python's standard library."""
import csv
import math
import statistics
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
N = 18850


def table(name):
    with (BASE / (name + ".tsv")).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def check(condition, label):
    if not condition:
        raise ValueError(label)


def same(a, b):
    check(math.isclose(float(a), float(b), abs_tol=1e-11), f"{a} differs from {b}")


def main():
    summary = table("heldout_summary")
    rows = {r["model"]: r for r in summary}
    check(len(rows) == len(summary) == 8, "model count")
    support = table("class_support")
    labels = {r["target_label"]: int(r["test"]) for r in support}
    observed = {k for k, v in labels.items() if v > 0}
    check(len(labels) == 17 and len(observed) == 12, "class support")
    for col, expected in (("train", 107822), ("validation", 18970), ("test", N)):
        check(sum(int(r[col]) for r in support) == expected, col)
    last = 1.0
    for rank, row in enumerate(summary, 1):
        m = row["model"]
        check(int(row["rank"]) == rank and float(row["macro_f1"]) <= last, "rank order")
        last = float(row["macro_f1"])
        check(row["source"] == "ScPCA" and int(row["common"]) == N, m)
        check(int(row["patients"]) == 13 and int(row["bootstrap_replicates"]) == 5000, m)
        cells = Counter()
        for c in table("confusion"):
            if c["model"] == m:
                cells[c["target_label"], c["predicted_label"]] += int(c["n"])
        check(sum(cells.values()) == N and all(t in observed and p in labels for t, p in cells), m)
        per = [p for p in table("per_class") if p["model"] == m]
        check(len(per) == 12 and {p["label"] for p in per} == observed, m)
        f1 = []
        for p in per:
            k = p["label"]
            tp = cells[k, k]
            n = sum(cells[k, x] for x in labels)
            calls = sum(cells[x, k] for x in labels)
            check(n == labels[k] == int(p["n"]) and calls == int(p["calls"]) and tp == int(p["tp"]), k)
            same(p["precision"], tp / calls if calls else 0)
            same(p["recall"], tp / n)
            f1.append(2 * tp / (n + calls))
            same(p["f1"], f1[-1])
        same(statistics.mean(f1), row["macro_f1"])
        same(sum(cells[k, k] for k in labels) / N, row["accuracy"])
        cov, = [r for r in table("coverage") if r["model"] == m]
        accepted = int(cov["accepted"])
        check(accepted + int(cov["rejected"]) == N, m)
        same(row["coverage"], accepted / N)
        same(row["accepted_accuracy"], int(cov["correct_accepted"]) / accepted)
        seeds = [r for r in table("validation_seeds") if r["model"] == m]
        check(sorted(int(s["seed"]) for s in seeds) == [2026, 2027, 2028], m)
        val, = [r for r in table("validation_summary") if r["model"] == m]
        same(val["mean_seed_macro_f1"], statistics.mean(float(s["cell_macro_f1"]) for s in seeds))
    gain = table("finetuning_gain")
    check(len(gain) == 8, "paired summary length")
    for r in gain:
        base = rows[r["model_frozen"]][r["metric"]]
        ft = rows[r["model_ft"]][r["metric"]]
        same(base, r["frozen"])
        same(ft, r["fine_tuned"])
        same(float(ft) - float(base), r["delta"])
        same(100 * float(r["delta"]), r["delta_pp"])
    print("PASS | 8 classifiers | 18,850 common cells | 24 validation scores | 8 paired estimates")


if __name__ == "__main__":
    main()
