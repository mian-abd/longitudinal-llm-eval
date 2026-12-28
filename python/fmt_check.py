# Does our copy of the maintainers' reader and grader (python/fmt_read.py) give their verdicts? Prints agreement only, never a share of right answers.
#   .venv/bin/python python/fmt_check.py main 2025-11-03 86d0374      ordinary questions of an opened date (Python form, no tag), models whose replies are text
#   .venv/bin/python python/fmt_check.py format 2025-08-26 58f57e9    the 26 prompts of August 2025, which are not used for any test: their grader took one rule for all questions, and so does this check. Refuses the later runs before the rules allow them
import sys, re, os, json, subprocess, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fmt_read import official, lenient, grade
REPO, FILES = "data/ext/bfcl/results_repo", "data/ext/bfcl/files"
def rows(t):
    D = json.JSONDecoder(); i = 0; out = []
    while True:
        while i < len(t) and t[i].isspace(): i += 1
        if i >= len(t): return out
        x, i = D.raw_decode(t, i); out += x if isinstance(x, list) else [x]
def questions(version):                                                                    # id -> (tools offered, accepted calls, part)
    d = f"{FILES}/{version}/berkeley-function-call-leaderboard/bfcl_eval/data"; Q = {}
    for part in "simple_python multiple parallel parallel_multiple live_simple live_multiple live_parallel live_parallel_multiple".split():
        A = {x["id"]: x["ground_truth"] for x in rows(open(f"{d}/possible_answer/BFCL_v4_{part}.json", encoding="utf-8").read())}
        for x in rows(open(f"{d}/BFCL_v4_{part}.json", encoding="utf-8").read()): Q[x["id"]] = (x["function"], A[x["id"]], part)
    return Q
def blobs(shas):
    r = subprocess.run(["git", "-C", REPO, "cat-file", "--batch"], input="\n".join(shas).encode(), capture_output=True, check=True).stdout; i = 0; o = []
    for _ in shas: j = r.index(b"\n", i); n = int(r[i:j].split()[2]); o.append(r[j + 1:j + 1 + n]); i = j + n + 2
    return [[json.loads(l) for l in b.decode("utf-8", "replace").split("\n") if l.strip()] for b in o]
def tree(day, want):
    J = collections.defaultdict(dict)
    for l in subprocess.run(["git", "-C", REPO, "ls-tree", "-r", "HEAD", day + "/"], capture_output=True, text=True, check=True).stdout.splitlines():
        h, p = l.split("\t"); q = p.strip('"').split("/")
        if len(q) < 4 or not p.strip('"').endswith(".json"): continue
        part = re.sub(r"^BFCL_v4_|_(result|score)\.json$", "", q[-1])
        if want(part): J[q[2], part][q[1]] = h.split()[2]
    return {k: v for k, v in J.items() if len(v) == 2}
def setup(c): v = dict(x.split("=") for x in c.split("&")); return v["ret_fmt"], v["tool_call_tag"] == "True"
def one(a):
    (m, part), F, version, how = a; Q = questions(version); R, S = blobs([F["result"], F["score"]]); W = {str(x["id"]): x for x in S[1:]}; N = collections.Counter(); show = []
    if not R or not isinstance(next((r["result"] for r in R if r["result"]), None), str): return m, part, N, show
    for r in R:
        i = r["id"]; form, tag, q = ("python", False, i) if how == "main" else (*setup(i.split(":")[1]), i.split(":")[2])
        if q not in Q or not isinstance(r["result"], str): N["left out"] += 1; continue
        f, ans, kind = Q[q]; e = str(W[i].get("error_type")) if i in W else ""; theirs = not ("decoder_failed" in e or "wrong_output" in e); C = official(r["result"], form, tag, m)
        N["replies"] += 1; N["reading agrees"] += theirs == (C is not None)
        if how != "main" and kind != "simple_python" and kind != "live_simple": ok = grade(C, f[:1], ans[:1], "simple") if C is not None and len(C) == 1 else False
        else: ok = grade(C, f, ans, kind)
        same = ok == (i not in W); N["verdict agrees"] += same; N["both", form, tag] += same; N["n", form, tag] += 1
        if not same or theirs != (C is not None): show.append((m, i, e, theirs, C is not None, ok))
        L = lenient(r["result"], f)
        if C: N["read by theirs"] += 1; N["lenient finds the same calls"] += L == C; N["lenient verdict the same"] += grade(L, f, ans, kind) == grade(C, f, ans, kind)
        elif theirs is False: N["not read by theirs"] += 1; N["lenient finds a call"] += bool(L)
    return m, part, N, show
if __name__ == "__main__":
    how, day, version = sys.argv[1:4]
    if how != "main" and day != "2025-08-26": from fmt_store import guard, passed; guard(); passed()             # the runs of the test stay closed until the rules allow it
    P = set("simple_python multiple parallel parallel_multiple live_simple live_multiple live_parallel live_parallel_multiple".split())
    T = tree(day, (lambda p: p in P) if how == "main" else (lambda p: p == "format_sensitivity"))
    asked = {k[0] for d in ("2025-08-26", "2025-11-03", "2025-12-16") for k in tree(d, lambda p: p == "format_sensitivity")}; T = {k: v for k, v in T.items() if k[0] in asked}      # models met through their maker's own interface have other readers
    with cf.ProcessPoolExecutor(10) as E: R = list(E.map(one, [(k, v, version, how) for k, v in sorted(T.items())], chunksize=2))
    A = sum((r[2] for r in R), collections.Counter()); n = A["replies"]; print(day, how, len({r[0] for r in R if r[2]["replies"]}), "models with text replies,", n, "replies")
    for k in ("reading agrees", "verdict agrees"): print(f"  {k}: {A[k]} of {n} ({100 * A[k] / n:.3f}%)")
    if how != "main":
        for k in sorted(x for x in A if isinstance(x, tuple) and x[0] == "n"): print("  verdict agrees,", k[1], "tag" if k[2] else "no tag", f"{100 * A['both', k[1], k[2]] / A[k]:.3f}%")
    print(f"  lenient reader on replies theirs reads: same calls {100 * A['lenient finds the same calls'] / A['read by theirs']:.3f}%, same verdict {100 * A['lenient verdict the same'] / A['read by theirs']:.3f}%")
    D = [s for r in R for s in r[3]]; C = collections.Counter(d[0] for d in D); print("  disagreements by model:", C.most_common(8)); json.dump(D[:4000], open(f"{sys.argv[4]}/fmt_{how}_{day}.json", "w")) if len(sys.argv) > 4 else None
