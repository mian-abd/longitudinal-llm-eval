"""Study D of plan v3: today's models on the 4-option and 10-option form of the same questions.

Rules: notes/analysis_rules_v3.md section 5. Same models and providers as the second pair.
Usage: python3 python/modern_run.py draw             choose the questions, saves IDs only
       python3 python/modern_run.py pilot|full [--limit USD]
       python3 python/modern_run.py selftest         fake server on this Mac, no key, no cost
Needs OPENROUTER_API_KEY in .env (never printed). Replies: data/runs/modern/MODEL.jsonl, saved as they
arrive, so a stopped run continues. Stops when this study has cost the limit (default 20 dollars).
Outputs: results/modern_questions.csv (IDs), data/runs/modern.csv (IDs, letter, correctness, cost; no text)
"""
import collections, csv, glob, json, os, random, re, sys, threading

import pair2_run as P
from concurrent.futures import ThreadPoolExecutor

DIR, DRAW, L = "data/runs/modern", "results/modern_questions.csv", "ABCDEFGHIJ"
P.TOKENS["letters"] = 1500
P.ASK["letters"] = "Reason step by step. End with a line of the form 'Answer: <letter>'."


def draw(hard=False):
    """400 O questions, spread over subjects in proportion, and 200 U questions. hard: dev models under 60%."""
    fixed = {r["pro_id"] for r in csv.DictReader(open("results/mmlu_pro_item_map.csv")) if r["answer_fixed"] == "True"}
    M = [r for r in csv.DictReader(open("data/derived/pair_map.csv")) if r["pro_id"] not in fixed]
    rng, by = random.Random(20261226), collections.defaultdict(list)
    for r in M:
        if r["group"] == "O" and (not hard or float(r["dev_correct"]) < .6):
            by[r["category"]].append(r)
    n = sum(map(len, by.values()))
    share = {c: 400 * len(v) / n for c, v in by.items()}                   # largest remainders make it exactly 400
    take = {c: int(s) for c, s in share.items()}
    for c in sorted(share, key=lambda c: take[c] - share[c])[:400 - sum(take.values())]:
        take[c] += 1
    O = [r for c in sorted(by) for r in rng.sample(by[c], take[c])]
    rng.shuffle(O)
    U = rng.sample([r for r in M if r["group"] == "U"], 200)
    with open(DRAW, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pro_id", "mmlu_row", "group", "category", "pilot"])
        w.writerows([r["pro_id"], r["mmlu_row"], r["group"], r["category"], int(i < 100)] for i, r in enumerate(O))
        w.writerows([r["pro_id"], r["mmlu_row"], r["group"], r["category"], 0] for r in U)
    print(len(O), "O of", n, "and", len(U), "U questions;", take)


def items(pilot):
    import pyarrow.parquet as pq
    pro = {str(r["question_id"]): r for r in pq.read_table(glob.glob("data/items/mmlu_pro_versions/241199e1/data/test*.parquet")[0]).to_pylist()}
    old = [json.loads(l) for l in open("data/items/mmlu_test.jsonl")]
    show = lambda q, o: q.strip() + "\n\n" + "\n".join(f"{l}. {str(x).strip()}" for l, x in zip(L, o))
    out = []
    for r in csv.DictReader(open(DRAW)):
        a, b = old[int(r["mmlu_row"])], pro[r["pro_id"]]
        if not pilot or r["pilot"] == "1":
            out.append((r["pro_id"] + ":old", show(a["question"], a["choices"]), L[a["answer"]], len(a["choices"])))
        if not pilot:
            out.append((r["pro_id"] + ":new", show(b["question"], b["options"]), b["answer"], len(b["options"])))
    random.Random(1).shuffle(out)
    return out
WORKERS = 6                                                                    # questions asked at once, per model


def letter(text, n):
    """The option a reply ends on: after the last 'answer:' or 'answer is', else a boxed letter, else a last line
    that is only a letter. None if there is none, or if it is not one of the n options."""
    t = re.sub(r"[*_`$]|\\text|\\mathrm|\\textbf|\\mathbf", "", text or "").replace("\\(", "").replace("\\boxed{", "\\boxed ").replace("{", "").replace("}", "")
    c = re.findall(r"(?i:answer\s*(?:is)?\s*:?\s*(?:is\s*)?(?:option\s*)?)(?:\\boxed\s*)?[(\[<]?\s*([A-J](?![A-Za-z'’])|[a-j](?=[)\].>]|\s*$))", t, re.M)
    c = c or re.findall(r"\\boxed\s*\(?([A-J])(?![A-Za-z])", t)
    if not c:
        z = (t.strip().splitlines() or [""])[-1].strip()
        c = re.findall(r"^[(\[]?([A-J])[)\].]?(?:\s|$)", z)
    v = c[-1].upper() if c else None
    return v if v and L.index(v) < n else None


def run_model(m, todo_all, url, k, limit):
    path = f"{DIR}/{m['model'].replace('/', '__')}.jsonl"
    done = {json.loads(x)["id"] for x in open(path) if json.loads(x)["finish"] != "error"} if os.path.exists(path) else set()
    bad = []

    def one(it):
        a = P.ask(m, "letters", it, url, k)
        if a is None:
            return
        if "failed" in a:
            bad.append(a["failed"]); return
        c, u = a["choices"][0], a.get("usage") or {}
        text = c["message"].get("content") or ""
        v = letter(text, it[3])
        row = dict(id=it[0], text=text, letter=v, correct=int(v == it[2]), finish=c.get("finish_reason"), provider=a.get("provider"),
                   cost=u.get("cost") or 0, out=u.get("completion_tokens"))
        with P.lock:
            P.spent[0] += row["cost"]
            if P.spent[0] >= limit and not P.stop.is_set():
                P.stop.set(); print(f"stopping: {P.spent[0]:.2f} dollars reached the limit")
            open(path, "a").write(json.dumps(row) + "\n")
    todo = [i for i in todo_all if i[0] not in done]
    if done:
        random.shuffle(todo)                                     # else the three tried first are the ones refused last time
    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo[:3]))                              # a model no longer offered fails here, cheaply
        if len(bad) < 3:
            list(ex.map(one, todo[3:]))
    R = [json.loads(x) for x in open(path)] if os.path.exists(path) else []
    # Only counts that do not compare the two forms are printed.
    print(f"{m['model']}: {len(R)}/{len(todo_all)} replies, no letter {sum(r['letter'] is None for r in R)}, "
          f"cut off {sum(r['finish'] == 'length' for r in R)}, failed {len(bad)} {bad[:1]}", flush=True)


def main(what, limit=20.0, url=P.URL, k=None):
    models, its = list(csv.DictReader(open("results/pair2_models.csv"))), items(what == "pilot")
    if what == "pilot":
        models = [m for m in models if m["model"] in P.PILOT]; assert len(models) == 5
    os.makedirs(DIR, exist_ok=True)
    P.spent[0] = sum(json.loads(l)["cost"] for f in glob.glob(f"{DIR}/*.jsonl") for l in open(f))
    k = k or P.key()
    with ThreadPoolExecutor(20) as ex:
        list(ex.map(lambda m: run_model(m, its, url, k, limit), models))
    with open(DIR + ".csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "id", "correct", "letter", "finish", "provider", "cost", "out"])
        for p in sorted(glob.glob(f"{DIR}/*.jsonl")):
            last = {}                                              # a reply that ended in an error is asked again: keep the newest
            for r in map(json.loads, open(p)):
                last[r["id"]] = r
            for r in last.values():
                w.writerow([os.path.basename(p)[:-6].replace("__", "/")] + [r[c] for c in ("id", "correct", "letter", "finish", "provider", "cost", "out")])
    if what == "pilot":
        R = [json.loads(l) for p in glob.glob(f"{DIR}/*.jsonl") for l in open(p)]
        s = 100 * sum(r["correct"] for r in R) / len(R)
        print(f"pilot: {len(R)} replies, {s:.1f}% correct, {P.spent[0]:.3f} dollars; full run about "
              f"{P.spent[0] / len(R) * 54000:.2f} dollars at this price;", "G12", "PASS" if s <= 90 else "REDRAW HARDER QUESTIONS")
    print(f"spent on this study: {P.spent[0]:.3f} dollars")


def selftest():
    global DIR
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import tempfile
    for t, n, v in (("...\nAnswer: C", 4, "C"), ("**Answer: (D)**", 4, "D"), ("Answer: G", 4, None), ("Answer: G", 10, "G"), ("The correct answer is B.", 4, "B"),
                    ("The answer is a matter of taste", 4, None), ("so $\\boxed{E}$", 10, "E"), ("Answer: A is wrong.\nAnswer: B", 4, "B"), ("I think\n\nC", 4, "C"),
                    ("Answer: **J. all**", 10, "J"), ("", 4, None), ("Answer: $\\boxed{\\text{F}}$", 10, "F"), ("Answer: <B>", 4, "B"), ("Answer:\nD", 4, "D"),
                    ("cut off in the middle of A", 4, None), ("Answer: Because", 4, None), ("answer: c", 4, "C"), ("Answer: (b) x", 4, "B")):
        assert letter(t, n) == v, (t, letter(t, n))
    its = items(False); assert len(its) == 1200 and len({i[0] for i in its}) == 1200 and len(items(True)) == 100
    q = {i[0]: i for i in its}
    for i in its:
        assert i[1].count(f"\n{i[2]}. ") >= 1 and L.index(i[2]) < i[3]
    sq, U, O = lambda s: "".join(s.split()), 0, 0
    for r in csv.DictReader(open(DRAW)):
        a, b = q[r["pro_id"] + ":old"], q[r["pro_id"] + ":new"]
        text = lambda i: re.search(rf"\n{i[2]}\. (.*)", i[1]).group(1)
        assert sq(text(a)) == sq(text(b)), (r, text(a), text(b))                           # same right answer in both forms
        if r["group"] == "U":
            assert a[2:] == b[2:]; U += 1
        else:
            assert a[3] == 4 and b[3] > 4; O += b[3] == 10
    print("U pairs", U, "| O pairs with 10 options", O)
    gold, seen, refuse = {i[1]: i[2] for i in its}, [], ""

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); seen.append(b)
            if len(seen) % 17 == 0:
                self.send_response(429); self.end_headers(); return
            if refuse and b["messages"][0]["content"].startswith(refuse):
                self.send_response(403); self.end_headers(); self.wfile.write(b'{"error":{"message":"Upstream error","code":403,"metadata":{"provider_name":"x"}}}'); return
            a = {"choices": [{"message": {"content": "Answer: " + gold[b["messages"][0]["content"].rsplit("\n\n", 1)[0]]}, "finish_reason": "stop"}], "provider": "fake", "usage": {"cost": 0.001, "completion_tokens": 3}}
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(a).encode())

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}/"
    with tempfile.TemporaryDirectory() as d:
        DIR = d + "/m"
        main("pilot", 9, url, "test"); n = len(seen); r = list(csv.DictReader(open(DIR + ".csv")))
        assert len(r) == 500 and all(x["correct"] == "1" for x in r)
        main("pilot", 9, url, "test"); assert len(seen) == n                               # nothing asked twice
        refuse = items(True)[0][1]; DIR = d + "/refused"; main("pilot", 9, url, "test"); assert not P.stop.is_set()   # one refused question stops nothing
        assert len(list(csv.DictReader(open(DIR + ".csv")))) == 495; refuse = ""; DIR = d + "/m"
        main("full", 1.5, url, "test"); assert 1.5 <= P.spent[0] < 1.7                     # stops at the limit
    assert all(b["provider"]["allow_fallbacks"] is False and b["temperature"] == 0 and b["max_tokens"] == 1500 for b in seen)
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "draw":
        draw("--hard" in a)
    elif a[0] == "selftest":
        selftest()
    else:
        main(a[0], float(a[a.index("--limit") + 1]) if "--limit" in a else 20.0)
