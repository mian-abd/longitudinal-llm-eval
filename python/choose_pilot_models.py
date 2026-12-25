"""Choose the 40 pilot models by a fixed, seeded rule (plan task 2.4).

The 194 usable models are sorted by published MMLU score and cut into 8 equal
bands. Five are drawn from each band in seeded random order, skipping a model if
its organisation already has 2, or its architecture-and-size group already has 4.
The caps keep near-copies of one base model from filling the pilot. Models without an MMLU run
that reproduces the published score (results/shared_models_mmlu_runs.csv) are skipped;
the bands and random order were fixed before that check, so it only fills gaps. Only published
total scores are used, never question-level results.
Output: results/pilot_models.csv
"""
import csv, random
from collections import Counter

SEED, BANDS, PER_BAND, MAX_ORG, MAX_GROUP = 20261225, 8, 5, 2, 4

info = {r["model"]: r for r in csv.DictReader(open("results/shared_models_weights.csv"))}
runs = [r for r in csv.DictReader(open("results/shared_models_runs.csv")) if r["chat_template"] == "False"]
usable = {r["model"] for r in csv.DictReader(open("results/shared_models_mmlu_runs.csv"))
          if r["state"] == "match"}
pool = sorted((info[r["model"]] for r in runs), key=lambda r: (float(r["mmlu"]), r["model"]))
run = {r["model"]: r for r in runs}
rng, org, group, out = random.Random(SEED), Counter(), Counter(), []
for b in range(BANDS):
    band = pool[b * len(pool) // BANDS:(b + 1) * len(pool) // BANDS]
    rng.shuffle(band)
    n = 0
    for r in band:
        g = f"{r['architecture'].replace('ForCausalLM', '')}-{round(float(r['params_b']))}B"
        if r["model"] not in usable or n == PER_BAND or org[r["org"]] == MAX_ORG or group[g] == MAX_GROUP:
            continue
        n += 1
        org[r["org"]] += 1
        group[g] += 1
        out.append(dict(model=r["model"], band=b + 1, group=g, mmlu=r["mmlu"], mmlu_pro=r["mmlu_pro"],
                        release=run[r["model"]]["release"], mb=run[r["model"]]["mb"]))
    print(f"band {b + 1}: {band and min(float(r['mmlu']) for r in band):.1f} to "
          f"{max(float(r['mmlu']) for r in band):.1f}, {n} chosen")
with open("results/pilot_models.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys())
    w.writeheader()
    w.writerows(out)
print(len(out), "models,", len(org), "organisations,", len(group), "groups,",
      f"{sum(int(r['mb']) for r in out) / 1000:.1f} GB of MMLU-Pro")
