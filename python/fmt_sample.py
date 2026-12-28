# Blind second reading of replies to the 26 prompts (notes/rules_format_frozen.md, section 5). Readers see the tools of the question and the raw reply; not the model, the prompt, the question, our reading or any verdict.
#   .venv/bin/python python/fmt_sample.py draw  RUN ROUND       RUN = dev or nov. Draws the replies and writes sheets sheet_K.json of 50 to data/derived/fmt/read_RUN_ROUND/; key.json stays closed until the check
#   .venv/bin/python python/fmt_sample.py check RUN ROUND       compares the verdicts that follow from the readers' calls (answers_K.json) with ours and writes second.json: the replies where they differ, mixed with as many where they agree, for one more blind reader
#   .venv/bin/python python/fmt_sample.py close RUN ROUND       with answers_second.json: an error of our reader is a reply where both readers' calls lead to the same verdict and ours to the other. Prints counts and whether the reader passes; nov also writes results/fmt_reader_check.json
# Draw, by what readings lead to: 600 "changed" (reader B's verdict differs from the official one), spread evenly over the cells model x form; 300 "wrong" (wrong by both, found calls or not); 100 "right" (right by both), these two evenly over the models.
# Passes: at most 6 of the 600 are errors, no cell with two, and at most 9 of the 300, no model with three. Nothing about scores is printed. The number read of each kind is printed; if a kind has fewer replies than wanted, the limits apply as 1% and 3%.
import sys, os, json, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fmt_read import official, lenient, grade; import fmt_check as k
WANT = {"changed": 600, "wrong": 300, "right": 100}; LIMIT = {"changed": .01, "wrong": .03}; DAY = {"dev": ("2025-08-26", "58f57e9"), "nov": ("2025-11-03", "86d0374")}
def replies(day, only=None):
    for l in __import__("subprocess").run(["git", "-C", k.REPO, "ls-tree", "-r", "HEAD", day + "/result/"], capture_output=True, text=True, check=True).stdout.splitlines():
        h, p = l.split("\t"); m = p.strip('"').split("/")[2]
        if "format_sensitivity_result" in p and (only is None or m in only): yield m, k.blobs([h.split()[2]])[0]
def types(d):                                                                               # "integer", "array of float", {"name": "string"}
    t = d.get("type"); return f"{t} of {types(d['items']) if isinstance(types(d['items']), str) else json.dumps(types(d['items']))}" if t in ("array", "tuple") and isinstance(d.get("items"), dict) and d["items"].get("type") else {k: types(v) for k, v in d["properties"].items()} if t == "dict" and d.get("properties") else t
def names(run):
    import csv; return sorted({r["model"] for r in csv.DictReader(open("data/store/fmt_dev.csv"))} if run == "dev" else {r["model"] for r in csv.DictReader(open("results/fmt_models.csv")) if r["run"] == DAY[run][0] and r["enters"] == "True"})
def load(f): return json.load(open(f, encoding="utf-8"))
def save(x, f): json.dump(x, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
def draw(run, no):
    from fmt_store import guard, missing; run == "nov" and guard(); day, version = DAY[run]; Q = k.questions(version); out = f"data/derived/fmt/read_{run}_{no}"; os.makedirs(out, exist_ok=True); assert not os.path.exists(out + "/key.json"), "already drawn"
    rnd = random.Random(2900 + int(no)); past = {(x["model"], x["id"]) for j in range(1, int(no)) for x in load(f"data/derived/fmt/read_{run}_{j}/key.json")}; S = collections.defaultdict(lambda: collections.defaultdict(list))
    if run == "dev": past |= {(x["model"], x["id"]) for d in ("blind_dev", "blind_dev2") for x in load(f"data/derived/fmt/{d}/key.json")}
    for m, R in replies(day, names(run)):
        for r in R:
            if missing(r["result"]) or (m, r["id"]) in past: continue
            c, q = r["id"].split(":")[1:]; f, ans, kind = Q[q]; form, tag = k.setup(c); C = official(r["result"], form, tag, m); a = grade(C, f, ans, kind); L = lenient(r["result"], f); b = grade(L, f, ans, kind) if L else a
            S["changed" if a != b else "right" if a else "wrong"][(m, form) if a != b else m].append((m, form, r["id"], r["result"]))
    pick = []
    for s, n in WANT.items():
        cells = sorted(S[s]); [rnd.shuffle(S[s][c]) for c in cells]; got = 0
        while got < n and any(S[s].values()):                                              # one reply from every cell in turn; a cell without replies left is passed over
            rnd.shuffle(cells)
            for c in cells:
                if got < n and S[s][c]: pick.append((s, *S[s][c].pop())); got += 1
    rnd.shuffle(pick); save([{"no": i, "kind": s, "model": m, "form": f, "id": r} for i, (s, m, f, r, _) in enumerate(pick)], out + "/key.json"); n = (len(pick) + 49) // 50
    sheet = lambda i, r, x: {"no": i, "tools": [{"name": f["name"], "parameters": {a: types(d) for a, d in f["parameters"]["properties"].items()}} for f in Q[r.split(":")[2]][0]], "reply": x}
    for p in range(n): save([sheet(i, r, x) for i, (_, _, _, r, x) in enumerate(pick) if i % n == p], f"{out}/sheet_{p}.json")
    print("drawn;", n, "sheets in", out)
def verdicts(run, no, answers):
    day, version = DAY[run]; Q = k.questions(version); out = f"data/derived/fmt/read_{run}_{no}"; key = {x["no"]: x for x in load(out + "/key.json")}; X = {(m, r["id"]): r["result"] for m, R in replies(day, names(run)) for r in R}; A = {}
    for f in answers(out): A.update({x["no"]: x["calls"] for x in load(f)})
    V = {}
    for i, c in A.items():
        x = key[i]; f, ans, kind = Q[x["id"].split(":")[2]]; t = X[x["model"], x["id"]]; form, tag = k.setup(x["id"].split(":")[1]); L = lenient(t, f); o = grade(official(t, form, tag, x["model"]), f, ans, kind)
        c = [(y["name"], y["arguments"]) for y in c]; V[i] = (x, grade(c, f, ans, kind) if c else o, grade(L, f, ans, kind) if L else o, c == L, L)      # nothing found: the official verdict stays, for the readers as for the program
    return out, key, V
def check(run, no):
    out, key, V = verdicts(run, no, lambda d: [f"{d}/{f}" for f in sorted(os.listdir(d)) if f.startswith("answers_") and f != "answers_second.json"]); assert set(V) == set(key) or run == "dev", f"{len(set(key) - set(V))} replies not answered"
    N = collections.Counter()
    for x, a, b, same, _ in V.values(): N[x["kind"], "read"] += 1; N[x["kind"], "same calls"] += same; N[x["kind"], "same verdict"] += a == b
    for s in WANT: print(s, {w: N[s, w] for w in ("read", "same calls", "same verdict")})
    D = [i for i, v in V.items() if v[1] != v[2]]; rnd = random.Random(int(no)); E = rnd.sample([i for i in V if i not in D], min(len(V) - len(D), max(10, len(D)))); T = {x["no"]: x for f in os.listdir(out) if f.startswith("sheet_") for x in load(f"{out}/{f}")}; two = D + E; rnd.shuffle(two); save([T[i] for i in two], out + "/second.json"); print(len(D), "verdicts differ;", len(two), "replies in second.json")
def close(run, no):
    out, key, V = verdicts(run, no, lambda d: [f"{d}/{f}" for f in sorted(os.listdir(d)) if f.startswith("answers_") and f != "answers_second.json"]); W = verdicts(run, no, lambda d: [d + "/answers_second.json"])[2]
    D = [i for i, v in V.items() if v[1] != v[2]]; assert all(i in W for i in D), "second reading not complete"; bad = [i for i in D if W[i][1] == V[i][1]]; n = collections.Counter(key[i]["kind"] for i in V); e = collections.Counter(key[i]["kind"] for i in bad); cell = collections.Counter((key[i]["model"], key[i]["form"]) for i in bad if key[i]["kind"] == "changed")
    ok = all(e[s] <= LIMIT[s] * n[s] for s in LIMIT) and max(cell.values(), default=0) < 2 and max(collections.Counter(key[i]["model"] for i in bad if key[i]["kind"] == "wrong").values(), default=0) < 3; save([{"no": i, "kind": key[i]["kind"], "id": key[i]["id"], "model": key[i]["model"], "reader": V[i][1], "ours": V[i][2], "our calls": V[i][4]} for i in bad], out + "/errors.json")
    x = {"run": run, "round": int(no), "reader_sha256": __import__("hashlib").sha256(open("python/fmt_read.py", "rb").read()).hexdigest(), "replies": sum(n.values()), "errors_changed": e["changed"], "of_changed": n["changed"], "errors_wrong": e["wrong"], "of_wrong": n["wrong"], "errors_right": e["right"], "of_right": n["right"], "most_errors_in_one_cell": max(cell.values(), default=0), "passed": bool(ok)}
    print(x); run == "nov" and save(x, "results/fmt_reader_check.json")
if __name__ == "__main__": {"draw": draw, "check": check, "close": close}[sys.argv[1]](*sys.argv[2:4])
