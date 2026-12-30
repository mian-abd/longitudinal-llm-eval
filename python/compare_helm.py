"""Two programs, one table: the numbers of R/helm_kinds.R against those of python/second_helm.py.

    .venv/bin/python -I python/compare_helm.py FIRST.csv SECOND.csv OUT.csv

K must agree to 0.005 points, except in the two rows made by chance. The limits of the interval may
differ a little: the first program takes one noise per kind, the second one per kind and draw.
"""
import csv
import sys

CHANCE = ("kinds dealt anew among questions of like level", "kinds dealt anew freely")


def key(w):
    w = w.replace(" (checks the noise)", "")
    return w.lower().replace(" ", "") if w.startswith("without ") and "kind" not in w else w


def main(first, second, out):
    a, b = ({key(r["what"]): r for r in csv.DictReader(open(f))} for f in (first, second))
    print("rows only in one program:", sorted(set(a) ^ set(b)) or "none")
    val = lambda x: None if x in ("", "NA") else float(x)
    rows, bad = [], []
    for k in a:
        if k not in b:
            continue
        d = {c: None if val(a[k][c]) is None or val(b[k][c]) is None else abs(val(a[k][c]) - val(b[k][c]))
             for c in ("K", "low", "high")}
        word = lambda r: "" if val(r["low"]) is None else "above 2" if val(r["low"]) > 2 else "below 2" if val(r["high"]) < 2 else "neither"
        rows.append((a[k]["what"], a[k]["K"], b[k]["K"], d["K"], d["low"], d["high"], word(a[k]), word(b[k])))
        if k not in CHANCE and d["K"] > .005 or word(a[k]) != word(b[k]):
            bad.append(rows[-1])
    fixed = [r for r in rows if key(r[0]) not in CHANCE]
    print("%d rows; largest difference in K %.4f, in a limit %.3f; by chance: %s" % (
        len(rows), max(r[3] for r in fixed), max(max(r[4] or 0, r[5] or 0) for r in fixed),
        ["%.2f and %.2f" % (float(r[1]), float(r[2])) for r in rows if key(r[0]) in CHANCE]))
    print("rows that do not agree:", bad or "none")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("what K_first K_second diff_K diff_low diff_high interval_first interval_second".split())
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:4]) if len(sys.argv) == 4 else sys.exit(__doc__)
