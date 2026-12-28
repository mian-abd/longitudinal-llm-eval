# Right or wrong for every reply to the 26 prompts, by four readings, for the test in notes/rules_format_frozen.md. Prints agreement with the maintainers' verdicts and nothing about the scores.
#   .venv/bin/python python/fmt_store.py models          identifiers, families, missing replies -> results/fmt_models.csv (no verdict is read)
#   .venv/bin/python python/fmt_store.py dev             26 August 2025, the nine models with working replies that are in no later run -> data/store/fmt_dev.csv
#   .venv/bin/python python/fmt_store.py dry             shape of 3 November 2025, verdicts drawn at random -> data/store/fmt_dry.csv
#   .venv/bin/python python/fmt_store.py guard           only the checks: rules frozen since an earlier day, files unchanged, reader passed. R/fmt_test.R asks this too
#   .venv/bin/python python/fmt_store.py real            3 November and 16 December 2025; only if the rules are frozen since an earlier day, the files listed there are unchanged and the blind check of this very reader has passed. Checksums of the two stores: results/fmt_stores.csv
# read = 0 where the maintainers' reader finds no call in a reply that is there (it stops, or its list of calls is empty).  Readings: official (the maintainers' own); unread (as official, but where theirs reads nothing, reader A decides); A (types as the reply writes them); B (A, and the tool's description where the reply writes no type)
import sys, os, csv, json, random, hashlib, datetime, subprocess, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fmt_read import official, lenient, grade; import fmt_check as k
RUNS = {"2025-08-26": "58f57e9", "2025-11-03": "86d0374", "2025-12-16": "f7cf735"}; RULES = "notes/rules_format_frozen.md"; PART = lambda p: p == "format_sensitivity"
FAMILY = {"claude-opus-4-5-20251101": "anthropic", "gemini-2.5-flash-lite": "gemini", "gemini-3-pro-preview": "gemini", "gpt-5.2-2025-12-11": "openai", "phronetic-ai_RZN-T": "rzn", "qwen3-0.6b": "qwen", "qwen3-14b": "qwen", "qwen3-235b-a22b-instruct-2507": "qwen", "qwen3-30b-a3b-instruct-2507": "qwen"}
def missing(x): return not isinstance(x, str) or not x.strip() or x.startswith("Error during inference")
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def passed():
    L = json.load(open("results/fmt_reader_check.json")); assert L["passed"] is True, "the blind check of the reader has not passed"; assert L["reader_sha256"] == sha("python/fmt_read.py"), "another version of the reader passed the blind check"
def guard():                                                                               # stops unless the rules are frozen, older than today and the files listed in them are the frozen ones, byte for byte
    git = lambda *a: subprocess.run(["git", *a, "--", RULES], capture_output=True, text=True).stdout.strip()
    assert os.path.exists(RULES), "the rules must be frozen first"; assert git("log", "-1", "--format=%cs") and not git("status", "--porcelain"), "the frozen rules have changes that are not committed"
    assert git("log", "-1", "--format=%cs") < datetime.date.today().isoformat(), "the rules were last touched today: open on a later day"
    L = [l.split("`") for l in open(RULES, encoding="utf-8") if l.startswith("| `") and len(l.split("`")) == 5 and len(l.split("`")[3]) == 64]; assert len(L) >= 7, "the rules must list the files"
    for x in L: assert sha(x[1]) == x[3], x[1] + " differs from the frozen one"
def models():
    fam = {r["model"]: r["family"] for r in csv.DictReader(open("results/bfcl_models.csv"))}; seen = {d: k.tree(d, PART) for d in RUNS}; aug = {m for m, _ in seen["2025-08-26"]}; out = []
    import fmt_sample as s
    for d in ("2025-11-03", "2025-12-16"):
        for m, R in s.replies(d):
            c = collections.Counter(r["id"].split(":")[1] for r in R); w = collections.Counter(r["id"].split(":")[1] for r in R if missing(r["result"])); worst = max(w.values(), default=0); assert len(c) == 26 and set(c.values()) == {200}, m
            why = "no published verdicts" if (m, "format_sensitivity") not in seen[d] else "more than 10 of 200 replies missing under one prompt" if worst > 10 else ""
            out.append({"run": d, "model": m, "family": FAMILY.get(m) or fam.get(m) or fam[m + "-FC"], "answered_in_august": m in aug, "missing": sum(w.values()), "missing_worst_prompt": worst, "enters": not why, "why_not": why})
    with open("results/fmt_models.csv", "w", newline="") as f: w = csv.DictWriter(f, out[0]); w.writeheader(); w.writerows(out)
    for d in RUNS: E = [x for x in out if x["run"] == d and x["enters"]]; n = collections.Counter(x["family"] for x in E); E and print(d, len(E), "models enter;", len([x for x in out if x["run"] == d]) - len(E), "do not; families", dict(n), "effective %.1f" % (len(E) ** 2 / sum(v * v for v in n.values())), "; new since August", sum(not x["answered_in_august"] for x in E))
def one(a):
    day, m, F = a; Q = k.questions(RUNS[day]); R, S = k.blobs([F["result"], F["score"]]); bad = {str(x["id"]) for x in S[1:]}; out = []; agree = 0
    for r in R:
        c, q = r["id"].split(":")[1:]; f, ans, kind = Q[q]; x = r["result"]; form, tag = k.setup(c); lost = missing(x); C = None if lost else official(x, form, tag, m); o = bool(C is not None and grade(C, f, ans, kind))
        u = o if not lost and C is not None else None
        if day == "2025-08-26": agree += (bool(C is not None and len(C) == 1 and grade(C, f[:1], ans[:1], "simple")) if kind not in ("simple_python", "live_simple") else o) == (r["id"] not in bad)      # their fault of August 2025
        else: agree += o == (r["id"] not in bad)
        V = []
        for w in ("A", "B"):
            L = [] if lost else lenient(x, f, w); V.append(bool(grade(L, f, ans, kind)) if L else o)
        out.append((m, c, q, int(lost or bool(C)), int(o), int(V[0] if not lost and not C else o), int(V[0]), int(V[1])))
    return m, agree / len(R), out
def write(name, rows, day, fam):
    Q = k.questions(RUNS[day]); g = {q: "|".join(sorted(f["name"] for f in Q[q][0])) for q in {r[2] for r in rows}}; no = {x: i + 1 for i, x in enumerate(sorted(set(g.values())))}; os.makedirs("data/store", exist_ok=True)
    with open(f"data/store/fmt_{name}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow("model family prompt form question tools read official unread A B".split())
        for m, c, q, *v in rows: w.writerow([m, fam[m], c.replace("&", ";"), k.setup(c)[0], q, no[g[q]], *v])
    print(name, len({r[0] for r in rows}), "models", len({r[1] for r in rows}), "prompts", len(g), "questions", len(no), "sets of tools; written to", f"data/store/fmt_{name}.csv")
def main():
    how = sys.argv[1]; import fmt_sample as s
    if how == "models": return models()
    if how in ("real", "guard"): guard(); passed()
    if how == "guard": return print("the rules allow it")
    agree = []
    for name, day in {"dev": [("dev", "2025-08-26")], "dry": [("dry", "2025-11-03")], "real": [("nov", "2025-11-03"), ("dec", "2025-12-16")]}[how]:
        T = k.tree(day, PART); fam = {"BitAgent_BitAgent-8B": "llama", "DeepSeek-R1-0528": "deepseek", "ZJared_Haha-7B": "haha", "claude-3-5-haiku-20241022": "anthropic", "claude-sonnet-4-20250514": "anthropic", "kimi-k2-0711-preview": "moonshot", "meta-llama_Llama-3.1-70B-Instruct": "llama", "watt-ai_watt-tool-70B": "llama", "watt-ai_watt-tool-8B": "llama"} if how == "dev" else {r["model"]: r["family"] for r in csv.DictReader(open("results/fmt_models.csv")) if r["run"] == day and r["enters"] == "True"}
        if how == "dry":
            rnd = random.Random(1); m0 = next(iter(fam)); ids = [r["id"].split(":")[1:] for r in k.blobs([T[m0, "format_sensitivity"]["result"]])[0]]; rows = []
            for m in fam:
                a = rnd.uniform(.3, .9); p = {c: min(.98, max(.02, a + rnd.gauss(0, .1))) for c in sorted({c for c, _ in ids})}
                for c, q in ids: o = rnd.random() < p[c]; u = o or rnd.random() < .3; A = u or rnd.random() < .3; rows.append((m, c, q, int(o == u), int(o), int(u), int(A), int(A or rnd.random() < .5)))
            write(name, rows, day, fam); continue
        with cf.ProcessPoolExecutor(10) as E: R = list(E.map(one, [(day, m, T[m, "format_sensitivity"]) for m in sorted(fam)]))
        low = [(m, round(100 * a, 3)) for m, a, _ in R if a < .999]; print(day, "verdicts as the maintainers', lowest model %.3f%%" % (100 * min(a for _, a, _ in R)), "; leave the test (under 99.9%):", low or "none"); agree += [(day, m, len(o), round(100 * a, 4), a >= .999) for m, a, o in R]
        if how == "real":
            with open("results/fmt_agreement.csv", "w", newline="") as f: w = csv.writer(f); w.writerow("run model replies percent_same_verdict stays".split()); w.writerows(agree)
        assert len(low) <= {"nov": 2, "dec": 99, "dev": 0}[name], f"more than two models on which our reading and theirs differ: {name} is not used"
        write(name, [x for _, a, o in R if a >= .999 for x in o], day, fam)
    if how == "real":
        with open("results/fmt_stores.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["file", "sha256"]); [w.writerow([x, sha(x)]) for x in ("data/store/fmt_nov.csv", "data/store/fmt_dec.csv")]
if __name__ == "__main__": main()
