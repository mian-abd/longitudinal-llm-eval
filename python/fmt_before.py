# The reader as it was before its repair of 29 December 2026 (python/fmt_read_before.py), as a safeguard for the test in notes/rules_format_frozen.md: would the result be another one without the repair?
#   .venv/bin/python python/fmt_before.py check RUN ROUND       after fmt_sample.py close: how many of the replies read blind get another verdict from the reader before the repair, and how many errors are among them. nov writes results/fmt_reader_before.json
#   .venv/bin/python python/fmt_before.py store dev|nov         verdicts of all replies with that reader -> data/store/fmt_NAME_before.csv, for R/fmt_before.R. nov only after the verdicts of the test are saved
import sys, os, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fmt_store as st, fmt_sample as s, fmt_check as k, fmt_read as now, fmt_read_before as old
FIRST = "ca278822a4e1117f585f2f9d04727b63c2fb5974020927e150cd0c5f64964b1d"
def one(a): st.lenient = old.lenient; return st.one(a)                                      # the same program, with the other reader
def check(run, no):
    day, version = s.DAY[run]; Q = k.questions(version); d = f"data/derived/fmt/read_{run}_{no}"; key = s.load(d + "/key.json"); bad = {x["no"] for x in s.load(d + "/errors.json")}; X = {(m, r["id"]): r["result"] for m, R in s.replies(day, {x["model"] for x in key}) for r in R}; n = collections.Counter(); e = collections.Counter()
    for x in key:
        f, ans, kind = Q[x["id"].split(":")[2]]; t = X[x["model"], x["id"]]; form, tag = k.setup(x["id"].split(":")[1]); o = bool(now.grade(now.official(t, form, tag, x["model"]), f, ans, kind)); a, b = [bool(now.grade(L, f, ans, kind)) if L else o for L in (old.lenient(t, f), now.lenient(t, f))]; n[x["kind"]] += a != b; e[x["kind"]] += a != b and x["no"] in bad
    out = {"run": run, "round": int(no), "other_verdict_before_the_repair": dict(n), "errors_among_them": dict(e)}; print(out); run == "nov" and s.save(out, "results/fmt_reader_before.json")
def store(name):
    assert name in ("dev", "nov")
    if name == "nov": st.guard(); st.passed(); assert os.path.exists("results/fmt_verdicts.csv"), "only after the verdicts of the test are saved"
    import csv; day = s.DAY[name][0]; T = k.tree(day, st.PART); fam = {r["model"]: r["family"] for r in csv.DictReader(open(f"data/store/fmt_{name}.csv"))}
    with cf.ProcessPoolExecutor(10) as E: R = list(E.map(one, [(day, m, T[m, "format_sensitivity"]) for m in sorted(fam)]))
    st.write(name + "_before", [x for _, _, o in R for x in o], day, fam)
if __name__ == "__main__": assert st.sha("python/fmt_read_before.py") == FIRST, "not the reader of the first check"; {"check": check, "store": store}[sys.argv[1]](*sys.argv[2:4])
