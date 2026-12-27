# Berkeley function-calling leaderboard: right or wrong per model and entry for one dated snapshot of the public answer store. Reads the store through git, prints counts only, never a score.
#   .venv/bin/python -I python/prep_bfcl.py data/ext/bfcl/results_repo data/derived/bfcl 2024-10-04 [single: leave out the multi-turn and executable parts]
#   Output: DATE.csv.gz with model, category, id, ok, reply (hash of the raw reply), tokens (length of the prompt the model met), consistent (failures listed = failures counted), failed_call,
#   reread (the shared reader of 21 October 2024, which also strips backticks, cleans this reply differently from the one before it)
import sys, os, re, json, hashlib, subprocess, collections
import pandas as pd
repo, out, day = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
SKIP = re.compile(r"agentic|format_sensitivity|memory|web_search" + (r"|multi_turn|exec_|rest_" if len(sys.argv) > 4 else ""))
cat_name = lambda f: re.sub(r"^BFCL_v\d_|^gorilla_openfunctions_v1_test_|(_result|_score)?\.json$", "", f)
tree = [l.split("\t") for l in subprocess.run(["git", "-C", repo, "ls-tree", "-r", "HEAD", day + "/"], capture_output=True, text=True, check=True).stdout.splitlines()]
F = collections.defaultdict(dict)
for m, p in tree:
    p = p.strip('"'); q = p.split("/")
    if len(q) < 4 or not p.endswith(".json") or SKIP.search("/".join(q[3:])): continue
    F[(q[2], cat_name(q[-1]))][q[1]] = m.split()[2]
P = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def blob(sha):
    P.stdin.write((sha + "\n").encode()); P.stdin.flush(); n = int(P.stdout.readline().split()[2]); b = P.stdout.read(n); P.stdout.read(1)
    return [json.loads(l) for l in b.decode("utf-8", "replace").split("\n") if l.strip()]
num = lambda v: sum(num(x) for x in v) if isinstance(v, list) else v if isinstance(v, (int, float)) else 0
close = lambda t: (t if t.startswith("[") else "[" + t) + ("" if t.endswith("]") else "]")
def reread(m, t):
    if not isinstance(t, str): return 0
    if m.startswith("gemini"): t = t.replace("```tool_code\n", "").replace("\n```", "")                       # done by that model's own code first
    return int(close(t.strip()) != close(t.strip("`\n ")))
R, bad = [], collections.Counter()
for (model, cat), f in sorted(F.items()):
    if set(f) != {"result", "score"}: bad["only one of answers and scores"] += 1; continue
    a, s = blob(f["result"]), blob(f["score"])
    if not a or not s or "total_count" not in s[0]: bad["no header"] += 1; continue
    ids = [str(x.get("id", x.get("idx"))) for x in a]; wrong = set(); un = 0
    for x in s[1:]:
        i = (x.get("prompt") or {}).get("id") if isinstance(x.get("prompt"), dict) else None
        if i is None: i = x["id"] if isinstance(x["id"], str) else ids[x["id"] - 1] if 0 < x["id"] <= len(ids) else None
        if i is None or str(i) not in set(ids): un += 1
        else: wrong.add(str(i))
    if un: bad["entries scored but not answered"] += un
    if s[0]["total_count"] != len(ids): bad["files with another number of answers than scored"] += 1
    if s[0]["total_count"] - s[0]["correct_count"] != len(wrong): bad["files whose list of failures does not match the count"] += 1; full = 0
    else: full = 1
    if len(set(ids)) != len(ids): bad["files with an entry twice"] += 1
    R += [(model, cat, i, 0 if i in wrong else 1, hashlib.md5(json.dumps(x.get("result"), sort_keys=True).encode()).hexdigest()[:12], num(x.get("input_token_count", 0)), full, int("Error during inference" in str(x.get("result"))[:200]), reread(model, x.get("result"))) for i, x in zip(ids, a)]
D = pd.DataFrame(R, columns=["model", "category", "id", "ok", "reply", "tokens", "consistent", "failed_call", "reread"]).drop_duplicates(["model", "category", "id"]); D.to_csv(f"{out}/{day}.csv.gz", index=False)
print(day, D.model.nunique(), "models", D.category.nunique(), "categories", D.groupby("category").id.nunique().sum(), "entries", len(D), "answers; problems:", dict(bad))
