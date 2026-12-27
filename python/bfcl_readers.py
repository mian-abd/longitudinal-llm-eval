# Case B4: how many replies do the June 2025 and the August 2025 reader read differently? Version 4 (58f57e9) stopped removing square brackets from both ends of a reply, and Claude and Mistral moved from their own reader to the shared one.
# Reads raw replies through git, parses them with ast.parse (nothing is run), prints and writes shares by model only, never a score.      .venv/bin/python -I python/bfcl_readers.py data/ext/bfcl/results_repo data/derived/bfcl
import sys, re, ast, json, subprocess, collections, warnings, concurrent.futures as cf
warnings.simplefilter("ignore"); repo, out = sys.argv[1:3]; DAYS = ["2025-06-14", "2025-08-26"]
# Models whose replies are text read by the shared reader; the others return calls as data, or have a reader of their own that did not change (Nova: a reply without a call is empty in June and an error in August, which the grader treats alike).
TEXT = re.compile(r"^(BitAgent_BitAgent-8B|Team-ACE_ToolACE-2|claude(?!.*-FC$)|google_gemma|(gpt|o\d)(?!.*-FC$)|gemini(?!.*-FC$)|meta-llama_(?!.*3\.1.*-FC$)|microsoft_phi-4$|open-mistral(?!.*-FC$)|mistral(?!ai_)(?!.*-FC$)|openbmb_MiniCPM3-4B$|speakleash|uiuc|watt)")
close = lambda t: (t if t.startswith("[") else "[" + t) + ("" if t.endswith("]") else "]")
def before(m, t):                                                                    # what each reader hands to the parser
    if m.startswith("claude"): return close(t[1:] if t[:1] == " " else t)
    if "mistral" in m: return close(t.replace("\\_", "_"))
    return close(t.strip("`\n "))
def phi(m, t):
    if not m.startswith("microsoft_phi"): return t
    t = t.strip(); t = t[7:] if t.startswith("```json") else t; return t[9:] if t.startswith("```python") else t
def calls(t):                                                                        # the calls as text, or None if it cannot be read
    try: b = ast.parse(t, mode="eval").body
    except Exception: return None
    L = [b] if isinstance(b, ast.Call) else getattr(b, "elts", None); return [ast.dump(x) for x in L] if L is not None and all(isinstance(x, ast.Call) for x in L) else None
def differs(m, cat, t):
    if not isinstance(t, str): return 0
    t = phi(m, t); a, b = before(m, t), close(t.strip("`\n "))
    if "java" in cat: return int(a[1:-1] != b[1:-1])
    x, y = calls(a.strip("[]'")), calls(b.strip().strip("'")); return int((x or None) != (y or None))      # nothing read and no call count alike
def blobs(shas):
    r = subprocess.run(["git", "-C", repo, "cat-file", "--batch"], input="\n".join(shas).encode(), capture_output=True, check=True).stdout; i = 0; o = []
    for _ in shas: j = r.index(b"\n", i); n = int(r[i:j].split()[2]); o.append(r[j + 1:j + 1 + n]); i = j + n + 2
    return o
def one(a):
    day, m, F = a; n = k = bad = 0
    for cat, b in zip([c for c, _ in F], blobs([s for _, s in F])):
        for l in b.decode("utf-8", "replace").split("\n"):
            if l.strip(): x = json.loads(l).get("result"); n += 1; bad += not isinstance(x, str); k += differs(m, cat, x)
    return day, m, n, k, bad
if __name__ == "__main__":
    J = collections.defaultdict(list)
    for day in DAYS:
        for l in subprocess.run(["git", "-C", repo, "ls-tree", "-r", "HEAD", day + "/"], capture_output=True, text=True, check=True).stdout.splitlines():
            h, p = l.split("\t"); q = p.strip('"').split("/")
            if q[1] == "result" and p.endswith(".json") and TEXT.match(q[2]) and not re.search(r"agentic|format_sensitivity|memory|web_search|multi_turn|exec_|rest|live_relevance|prereq", p): J[(day, q[2])].append((q[-1], h.split()[2]))
    both = {m for d, m in J if d == DAYS[0]} & {m for d, m in J if d == DAYS[1]}
    with cf.ProcessPoolExecutor(6) as E: R = list(E.map(one, [(d, m, F) for (d, m), F in J.items() if m in both]))
    T = collections.defaultdict(dict)
    for d, m, n, k, bad in R: T[m][d] = (n, k, bad)
    with open(f"{out}/B4_readers.csv", "w") as f:
        f.write("model,replies_june,differ_june,replies_august,differ_august,share\n")
        for m, t in sorted(T.items(), key=lambda z: -sum(z[1][d][1] for d in DAYS)): a, b = (t[d] for d in DAYS); s = (a[1] + b[1]) / (a[0] + b[0]); f.write(f"{m},{a[0]},{a[1]},{b[0]},{b[1]},{s:.5f}\n"); print(f"{m:56s} June {a[1]:5d} of {a[0]}  August {b[1]:5d} of {b[0]}  share {s:.4f}  not text {a[2]} {b[2]}")
