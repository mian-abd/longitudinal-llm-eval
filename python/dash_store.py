# Grades published with Dash (2026), "Prompt-robustness tests mostly measure format compliance" (Zenodo 23780599, CC BY 4.0), as one table for R/describe_dash.R. What is computed and said: notes/describe_dash.md
#   .venv/bin/python python/dash_store.py dry    random grades in the shape of the real ones; no column with a grade is read
#   .venv/bin/python python/dash_store.py real   the published grades; refuses before the test on the leaderboard has been reported
import sys, os, io, zipfile, hashlib, numpy as np, pandas as pd
ZIP = "data/ext/dash2026/ESWA_preprint_v3_2026-10-30_522f28a90d72.zip"; SHA = "9e5c884dbb5f38ef3e63b6e185b0b1db6ab2913192d112ba988d5c030e1a9855"
MAKER = {"openai": "OpenAI", "qwen": "Alibaba", "meta-llama": "Meta", "deepseek": "DeepSeek", "anthropic": "Anthropic", "mistralai": "Mistral", "google": "Google"}
how = sys.argv[1]; assert how in ("dry", "real")
if how == "real": assert os.path.exists("notes/results_format.md"), "the test on the leaderboard is not reported yet (notes/results_format.md)"
assert hashlib.sha256(open(ZIP, "rb").read()).hexdigest() == SHA, "not the file we downloaded"
z = zipfile.ZipFile(ZIP); part = lambda f, cols: pd.read_csv(z.open("ESWA/data/" + f), usecols=cols, dtype=str, keep_default_na=False)
key = ["slot", "cell_id", "question_id", "benchmark", "condition", "state"]; g = part("P2_scored_grid.csv", key + (["parsed", "success"] if how == "real" else []))
r = part("P2_REGISTRY.csv", ["slot", "family", "model_id"]).set_index("slot"); g["model"] = g.slot.map(r.family); g["family"] = g.slot.map(lambda s: MAKER.get(r.model_id[s].split("/")[0], "Google" if r.model_id[s].startswith("gemini") else None))
assert len(g) == 48000 and g.cell_id.is_unique and g.model.nunique() == 12 and g.family.nunique() == 7 and g.question_id.nunique() == 800 and (g.groupby(["model", "condition"]).size() == 800).all()
if how == "dry":                                                                                      # no movement on purpose: a model's chance to be right and to be read does not depend on the prompt
    d = np.random.default_rng(2912); p = dict(zip(sorted(g.model.unique()), d.uniform(.6, .95, 12))); u = dict(zip(sorted(g.model.unique()), d.uniform(0, .5, 12)))
    right = d.random(len(g)) < g.model.map(p); unread = d.random(len(g)) < g.model.map(u); g["strict"] = (right & ~unread).astype(int); g["lenient"] = (right & (~unread | (d.random(len(g)) < .8))).astype(int)
else:
    l = part("P2_L0_lenient_cells.csv", ["cell_id", "rule", "lenient_correct"]).set_index("cell_id"); assert l.index.is_unique and len(l) == 7492
    bit = {"0": 0, "1": 1, "0.0": 0, "1.0": 1, "False": 0, "True": 1}; g["parsed"] = g.parsed.map(bit); g["strict"] = g.success.map(bit).astype(int); hit = g.cell_id.isin(l.index[l.rule != "none"]); assert set(l.index) == set(g.cell_id[(g.state == "COMPLETE") & (g.parsed == 0)]) and (g.strict[hit] == 0).all()
    g["lenient"] = g.strict; g.loc[hit, "lenient"] = g.cell_id[hit].map(l.lenient_correct).astype(int)
g = g.sort_values(["model", "condition", "question_id"])
if how == "real":                                                                                     # the author's own changes against baseline, strict and lenient, for all 48 pairs
    a = g.groupby(["model", "condition"])[["strict", "lenient"]].mean().mul(100); d = (a - a.xs("baseline", level="condition").reindex(a.index, level="model")).drop("baseline", level="condition")
    t = pd.read_csv(z.open("ESWA/tables/L3_paired_strict_vs_lenient.csv"), usecols=["model", "condition", "delta_strict", "delta_lenient"]).set_index(["model", "condition"]).mul(100).reindex(d.index); off = (t.values - d.values); assert len(d) == 48 and not np.isnan(off).any()
    print("largest difference from the author's 48 changes, in points: strict %.3f, lenient %.3f" % tuple(abs(off).max(0))); assert abs(off).max() < .05, "our grades are not the author's: find the reason first"
g[["model", "family", "condition", "benchmark", "question_id", "strict", "lenient"]].to_csv(f"data/store/dash_{how}.csv", index=False)      # only after the check, so that nothing can be computed from grades that are not the author's
print("written: data/store/dash_%s.csv" % how, len(g), "rows")
