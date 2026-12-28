# Our numbers (R/fmt_test.R) beside those of the second program (python/second_format.py), for notes/rules_format_frozen.md: they must agree to 0.01 points and give the same verdicts.
#   .venv/bin/python python/compare_format.py dev|dry|nov|dec      nov and dec write results/fmt_second_NAME.csv
import sys, pandas as pd
name = sys.argv[1]; real = name in ("nov", "dec"); ours = pd.read_csv("results/fmt_tests.csv" if real else f"data/derived/fmt/{name}_tests.csv"); ours = ours[ours.run == name]; second = pd.read_csv(f"data/derived/fmt/second/{name}.csv")
key = ["models", "scope", "reader", "what"]; x = ours[key + ["estimate", "low", "high"]].drop_duplicates(key).merge(second, on=key, suffixes=("", "_second"), how="left"); gone = x.estimate_second.isna()
x["largest_difference"] = pd.concat([(x[c] - x[c + "_second"]).abs() for c in ("estimate", "low", "high")], axis=1).max(axis=1); assert not gone.any(), f"the second program lacks {x[gone][key].drop_duplicates().to_string()}"
print(f"{name}: {len(x)} numbers with their intervals, largest difference {x.largest_difference.max():.6f} points", "- they agree" if x.largest_difference.max() < .01 else "- THEY DIFFER")
if name != "dec":                                                                          # the second program judges every test by itself; the order of the rules is applied here
    a = pd.read_csv("results/fmt_verdicts.csv" if real else f"data/derived/fmt/{name}_verdicts.csv"); b = pd.read_csv(f"data/derived/fmt/second/{name}_verdicts.csv"); b = b.set_index("test").loc[a.test].reset_index(); v = []; open_ = True
    for w in b.verdict: v.append(w if open_ or not real else "not judged"); open_ = open_ and w == "pass"
    a["second"] = v; a["same"] = a.verdict.str.strip("()") == a.second; print(a.to_string(index=False)); assert a.same.all(), "verdicts differ"
if real: x.to_csv(f"results/fmt_second_{name}.csv", index=False)
