"""Size of the numbers in each question of the second pair (exploratory). No question text is saved.
Usage: python3 python/pair2_sizes.py -> data/runs/pair2/sizes.csv: id, gold, largest number in the question"""
import csv, pair2_run as pr
with open("data/runs/pair2/sizes.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "gold", "largest"])
    for i, q, g in pr.problems():
        w.writerow([i, g, max([abs(pr.value(x)) for x in pr.NUM.findall(q)] + [1])])
