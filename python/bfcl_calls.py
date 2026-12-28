# How often does a model return a readable call? Case B2, identical entries, both dates; the prediction is in log.md, D-057. Exploratory, written after the opening.
#   .venv/bin/python -I python/bfcl_calls.py data/ext/bfcl/results_repo results        Output: results/bfcl_calls.csv (shares by model, kind of entry and date; no text), results/bfcl_calls_form.csv (how often their reader fails, by outer form of the reply)
# Two questions are kept apart, because the maintainers' reader rejects many calls inside a code block or in quotation marks, and then counts them as wrong where a call is wanted and as right where none is wanted:
#   readable   the maintainers' reader found a call. Taken from their grading: where a call is wanted, any verdict but "could not be decoded"; where none is wanted, the verdict "a call was found".
#   tried      readable, or a call once code blocks, labels and escapes are taken off (our own lenient reading with ast.parse and json; nothing is run). Prose that only mentions a function does not count.
# First version: "readable" by our own copy of their reader. It disagreed with their grading on more than 10% of the replies of 12 models, so their grading is used (log.md, R-093).
import sys, re, ast, csv, json, subprocess, collections, warnings, concurrent.futures as cf
warnings.simplefilter("ignore"); repo, out = sys.argv[1:3]; DAYS = ["2024-10-21", "2024-12-06"]; NOCALL = {"irrelevance", "live_irrelevance"}
M = {r["model"]: r for r in csv.DictReader(open(f"{out}/bfcl_models.csv")) if r["case"] == "B2" and r["group"] in ("T2 and T3", "control")}
Q = {r["id"]: r["category"] for r in csv.DictReader(open(f"{out}/bfcl_questions.csv")) if r["case"] == "B2" and r["label"] == "identical"}
close = lambda t: (t if t.startswith("[") else "[" + t) + ("" if t.endswith("]") else "]")
def as_calls(t):
    try: b = ast.parse(t.strip(), mode="eval").body
    except Exception: return False
    L = [b] if isinstance(b, ast.Call) else getattr(b, "elts", None)
    if L is not None and len(L) == 1 and isinstance(L[0], (ast.List, ast.Tuple)): L = L[0].elts
    return bool(L) and all(isinstance(x, ast.Call) for x in L)
def is_call(x, cat):
    if isinstance(x, list): return any(isinstance(c, dict) and c for c in x)
    if not isinstance(x, str): return False
    t = x.replace("\\_", "_").strip("`\n "); t = re.sub(r"^(json|python|tool_code)\n", "", t)
    for j in re.findall(r"<tool_call>\s*(.*?)\s*</tool_call>", x, re.S) or [t]:                 # calls written as data
        try: v = json.loads(j)
        except Exception: continue
        v = v if isinstance(v, list) else [v]
        if v and all(isinstance(c, dict) and ("name" in c or len(c) == 1) for c in v): return True
    if as_calls(close(t).strip("'")): return True
    return "java" in cat and bool(re.fullmatch(r"\[?\s*[\w.$]+\(.*\)\s*;?\s*\]?", t, re.S))      # Java and JavaScript calls are not always valid Python
def form(r):                                                                                     # outer form of a reply; "native" is a call returned through the maker's own interface
    if not isinstance(r, str): return "native"
    m = re.search(r"```(\w*)", r)
    if m: return "code block, " + ("label " + m[1] if m[1] in ("json", "python", "tool_code") else "other label" if m[1] else "no label")
    return "quotation mark first" if re.match(r"^\[?\s*['\"]", r.strip()) else "other"
def blobs(shas):
    r = subprocess.run(["git", "-C", repo, "cat-file", "--batch"], input="\n".join(shas).encode(), capture_output=True, check=True).stdout; i = 0; o = []
    for _ in shas: j = r.index(b"\n", i); n = int(r[i:j].split()[2]); o.append(r[j + 1:j + 1 + n]); i = j + n + 2
    return [[json.loads(l) for l in b.decode("utf-8", "replace").split("\n") if l.strip()] for b in o]
def one(a):
    day, m, F = a; N = collections.Counter(); ids = {}; seen = collections.Counter()
    for (cat, kind), rows in sorted(zip([f[0] for f in F], blobs([f[1] for f in F])), key=lambda z: z[0][1]):    # result before score
        if kind == "result": ids[cat] = {str(x.get("id")): x.get("result") for x in rows}; continue
        order = list(ids[cat]); wrong = {}
        for x in rows[1:]:
            i = (x.get("prompt") or {}).get("id") if isinstance(x.get("prompt"), dict) else None
            if i is None: i = x["id"] if isinstance(x["id"], str) else order[x["id"] - 1]
            wrong[str(i)] = str(x.get("error_type"))
        for i, r in ids[cat].items():
            if i not in Q: continue
            k = "none" if Q[i] in NOCALL else "call"; e = wrong.get(i, ""); c = i in wrong if k == "none" else not ("decoder_failed" in e or "wrong_output_format" in e); t = c or is_call(r, Q[i]); seen[k, e] += 1
            N[k, "n"] += 1; N[k, "readable"] += c; N[k, "tried"] += t; N[k, "wrong"] += i in wrong; N[k, "empty"] += not r; N[k, "in a code block"] += isinstance(r, str) and "```" in r
            if k == "call": N["form", form(r), "n"] += 1; N["form", form(r), "unreadable"] += not c
    return day, m, N, seen
if __name__ == "__main__":
    J = collections.defaultdict(list)
    for day in DAYS:
        for l in subprocess.run(["git", "-C", repo, "ls-tree", "-r", "HEAD", day + "/"], capture_output=True, text=True, check=True).stdout.splitlines():
            h, p = l.split("\t"); q = p.strip('"').split("/")
            if len(q) >= 4 and q[2] in M and p.endswith(".json") and not re.search(r"multi_turn|exec_|rest_|live_relevance", q[-1]): J[(day, q[2])].append(((re.sub(r"^BFCL_v\d_|(_result|_score)?\.json$", "", q[-1]), q[1]), h.split()[2]))
    with cf.ProcessPoolExecutor(8) as E: R = list(E.map(one, [(d, m, F) for (d, m), F in sorted(J.items())]))
    with open(f"{out}/bfcl_calls.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("model family group date wants entries share_readable share_tried share_code_block share_wrong share_empty".split())
        for d, m, N, _ in R:
            for k in ("call", "none"): n = N[k, "n"]; w.writerow([m, M[m]["family"], M[m]["group"], d, k, n] + [round(N[k, v] / n, 5) for v in ("readable", "tried", "in a code block", "wrong", "empty")])
    F = {d: sum((N for e, _, N, _ in R if e == d), collections.Counter()) for d in DAYS}
    with open(f"{out}/bfcl_calls_form.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("date form replies unreadable share_unreadable".split())
        for d in DAYS:
            for x in sorted({k[1] for k in F[d] if k[0] == "form"}): n, u = F[d]["form", x, "n"], F[d]["form", x, "unreadable"]; w.writerow([d, x, n, u, round(u / n, 4)])
    print(len({r[1] for r in R}), "models;", "entries", {k: sorted({r[2][k, "n"] for r in R}) for k in ("call", "none")}); A = sum((r[3] for r in R), collections.Counter()); print([(k, e, n) for (k, e), n in A.most_common() if "decod" in e or "format" in e or k == "none"])
