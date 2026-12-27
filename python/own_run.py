"""Our own runs: ask the forty models of results/own_models.csv through OpenRouter, and score the replies. Design: notes/design_v6.md, sections 6d and 9.

Usage: python python/own_run.py questions               choose the pilot questions by a fixed seed, write results/own_pilot_questions.csv (IDs only)
       python python/own_run.py pilot [--limit USD] [--rounds N]     1,600 answers in four rounds; never starts a request that may pass the limit (4.9 dollars)
       python python/own_run.py again [--limit USD]     ask once more, with four times the room, for the replies that hit the token limit
       python python/own_run.py cuts                    what became of the replies that hit the token limit
       python python/own_run.py score                   read and grade the replies, write data/runs/own/pilot.csv, print pooled counts
       python python/own_run.py selftest                fake server on this computer, no key, no cost
       python python/own_run.py questions2, then pilot --second, score --second     sixteen more AGIEval questions, to test a repaired reader on fresh replies
Needs OPENROUTER_API_KEY in .env (never printed or stored elsewhere). Every reply is saved as it arrives, so a stopped run continues where it left off.

The pilot is there for prices, lengths and the scoring, never for the question of the study. So the two prompts get different questions, none of them is one of the
identical questions, and no share of right answers is ever printed by prompt or by model.
"""
import csv, glob, http.client, json, os, pickle, random, re, sys, threading, time, urllib.error, urllib.request, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_prompts as P

URL, TIMEOUT, DIR, LIST = "https://openrouter.ai/api/v1/chat/completions", 1500, "data/runs/own/pilot", "results/own_pilot_questions.csv"
SUBJECTS = ("gaokao-biology", "gaokao-chemistry", "gaokao-physics")
lock, room, spent, held, stop = threading.Lock(), threading.Condition(), [0.0], [0.0], threading.Event()


# --- questions ----------------------------------------------------------------------------------------------------------------------------------------
def load():
    """(benchmark, version, number) -> question, with its gold answer and how the revision labels it."""
    Q = {}
    for v, f in (("old", "data/ext/own/bird_db/dev_20240627/dev.json"), ("new", "data/ext/own/bird/new.json")):
        for q in json.load(open(f, encoding="utf-8")):
            Q["bird", v, str(q["question_id"])] = dict(q, part=q["db_id"])
    for r in csv.DictReader(open("data/derived/own/bird_record.csv")):
        Q["bird", "old", r["old"]]["change"] = Q["bird", "new", r["new"]]["change"] = r["label"]
    rows = {(v, s): [json.loads(l) for l in open(f"data/ext/own/agi/{d}/{s}.jsonl", encoding="utf-8")] for v, d in (("old", "v1"), ("new", "v1_1")) for s in SUBJECTS}
    for r in csv.DictReader(open("data/derived/own/agieval_record.csv")):
        if r["part"] in SUBJECTS and r["answers"] == "one":
            for v in ("old", "new"):
                if r[v] != "":
                    q = rows[v, r["part"]][int(float(r[v]))]
                    Q["agieval", v, f"{r['part']}:{int(float(r[v]))}"] = dict(q, part=r["part"], change=r["label"])
    return Q


def choose():
    """Ten questions for each prompt and benchmark, none identical in the two versions and none for both prompts; spread over databases and subjects."""
    Q, g, out = load(), random.Random(20261227), []
    dbs = sorted({q["part"] for k, q in Q.items() if k[0] == "bird"}); used = set()
    for prompt, v in (("A", "old"), ("B", "new")):
        for db in g.sample(dbs, 10):
            n = g.choice(sorted(k[2] for k, q in Q.items() if k[:2] == ("bird", v) and q["part"] == db and q["change"] == "prompt" and k[2] not in used))
            used.add(n); out.append(("bird", prompt, v, n))
        for s, n in zip(SUBJECTS, (4, 3, 3)):
            c = sorted(k[2] for k, q in Q.items() if k[:2] == ("agieval", v) and q["part"] == s and q["change"] in (("prompt", "removed") if v == "old" else ("added",)))
            out += [("agieval", prompt, v, x) for x in g.sample(c, n)]
    with open(LIST, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["benchmark", "prompt", "version", "question"]); w.writerows(out)
    print(len(out), "questions chosen")


def choose_second():
    """Eight more AGIEval questions for each prompt, none used before, to test the repaired reader on replies that nobody has seen (log R-085)."""
    Q, g, out = load(), random.Random(20261229), []; used = {r["question"] + r["version"] for r in csv.DictReader(open(LIST))}
    for prompt, v in (("A", "old"), ("B", "new")):
        for s, n in zip(SUBJECTS, (2, 3, 3)):
            c = sorted(k[2] for k, q in Q.items() if k[:2] == ("agieval", v) and q["part"] == s and k[2] + v not in used and q["change"] in (("prompt", "removed") if v == "old" else ("added",)))
            out += [("agieval", prompt, v, x) for x in g.sample(c, n)]
    with open(LIST.replace("pilot", "pilot2"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["benchmark", "prompt", "version", "question"]); w.writerows(out)
    print(len(out), "questions chosen")


def second():
    """Work on the second, smaller set of pilot questions."""
    global LIST, DIR
    LIST, DIR = LIST.replace("pilot", "pilot2"), DIR.replace("pilot", "pilot2")


def everything():
    """All that was ever paid for in the pilot, lost and repeated replies included."""
    return [json.loads(l) for d in ("pilot", "pilot/failed", "pilot/again", "pilot2", "pilot2/failed", "try", "try/failed") for f in glob.glob(f"{os.path.dirname(DIR)}/{d}/*.jsonl") for l in open(f, encoding="utf-8")]


ASK = {("bird", "A"): P.bird_old, ("bird", "B"): P.bird_new, ("agieval", "A"): P.agi_old, ("agieval", "B"): P.agi_new}


def tasks(Q):
    T = [tuple(r.values()) for r in csv.DictReader(open(LIST))]
    assert len(T) in (40, 16) and all(Q[b, v, n]["change"] != "identical" for b, _, v, n in T) and len({(b, n) for b, _, v, n in T if b == "bird"}) == sum(b == "bird" for b, *_ in T)
    return {"|".join(t): ASK[t[0], t[1]](Q[t[0], t[2], t[3]]) for t in T}


# --- asking -------------------------------------------------------------------------------------------------------------------------------------------
def key():
    for line in open(".env"):
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip().strip("'\"")
    sys.exit("OPENROUTER_API_KEY is not in .env")


def worst(m, messages):
    """The most one request can cost: a token for every two bytes read, and every token it may write."""
    return (sum(len(x["content"].encode()) for x in messages) / 2 * float(m["usd_per_m_in"]) + int(m["max_tokens"]) * float(m["usd_per_m_out"])) / 1e6


def reserve(x, limit):
    """Money first: a request starts only if all that is spent, all that is under way at its worst price, and this one fit under the limit."""
    with room:
        while not stop.is_set():
            if spent[0] + held[0] + x <= limit:
                held[0] += x; return True
            if held[0] < 1e-9:
                stop.set(); print(f"stopping: {spent[0]:.2f} dollars spent, the next request may not fit under {limit}", flush=True)
            else:
                room.wait(5)
    return False


def settle(x, cost):
    with room:
        held[0] = max(held[0] - x, 0); spent[0] += cost; room.notify_all()


def ask(m, messages, url, k, limit):
    """The whole reply of the interface, or what went wrong; and what it cost. A reply lost on the way may have been billed, so it counts at its worst price and is asked again only once."""
    body = {"model": m["model"], "temperature": 0, "max_tokens": int(m["max_tokens"]), "usage": {"include": True},
            "provider": {"order": [m["provider"]], "allow_fallbacks": False, "require_parameters": True}, "messages": messages}
    if m.get("cap"):                                                                                    # the provider's dearer lanes ("priority") share its name; without this they were used in the pilot now and then
        body["provider"]["max_price"] = {"prompt": float(m["usd_per_m_in"]), "completion": float(m["usd_per_m_out"])}
    x, err, lost, paid = worst(m, messages), "", 0, 0.0
    for t in range(6):
        if not reserve(x, limit):
            return None, paid
        cost = 0.0
        try:
            r = urllib.request.Request(url, json.dumps(body).encode(), {"Authorization": "Bearer " + k, "Content-Type": "application/json"})
            a = json.loads(urllib.request.urlopen(r, timeout=TIMEOUT).read())
            u = a.get("usage") or {}; cost = u.get("cost")
            if cost is None:
                cost = ((u.get("prompt_tokens") or 0) * float(m["usd_per_m_in"]) + (u.get("completion_tokens") or 0) * float(m["usd_per_m_out"])) / 1e6 if u else (x if a.get("choices") else 0.0)
            if a.get("choices") and not a["choices"][0].get("error"):
                a["cost_counted"] = cost; return a, paid + cost
            err = str(a.get("error") or (a.get("choices") or [{}])[0].get("error") or a)[:600]
        except urllib.error.HTTPError as e:
            err = f"{e.code} {e.read()[:600]!r}"
            if e.code in (401, 402) or e.code == 403 and "provider_name" not in err:                        # 403 with a provider's name: it refused this question, not our key
                if "in-flight" not in err:
                    stop.set(); print("stopping:", err[:300], flush=True)
            elif e.code in (400, 403, 404):
                return {"failed": err}, paid
        except (OSError, ValueError, http.client.HTTPException) as e:
            err = type(e).__name__; lost += 1; cost = x
        finally:
            settle(x, cost)
        paid += cost
        if lost > 1:
            break
        time.sleep(min(3 * 2 ** t, 40) * (url == URL) + random.random())
    return {"failed": err}, paid


def run_model(m, T, url, k, limit):
    path = f"{DIR}/{m['model'].replace('/', '__')}.jsonl"
    done = {json.loads(l)["id"] for l in open(path, encoding="utf-8")} if os.path.exists(path) else set()
    todo, bad = [i for i in T if i not in done], []

    def one(i):
        t = time.time(); a, paid = ask(m, T[i], url, k, limit)
        if a is None and not paid:
            return
        row = {"id": i, "paid": paid, "seconds": round(time.time() - t, 1), "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if a is None or "failed" in a:
            bad.append((a or {}).get("failed", "stopped")); row["failed"] = bad[-1]
            with lock, open(f"{DIR}/failed/{os.path.basename(path)}", "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return
        c, u = a["choices"][0], a.get("usage") or {}; d = u.get("completion_tokens_details") or {}
        row.update({"text": (c.get("message") or {}).get("content") or "", "finish": c.get("finish_reason"), "provider": a.get("provider"), "cost": a["cost_counted"],
                    "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"), "reasoning": d.get("reasoning_tokens") or 0, "raw": a})
        with lock, open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, todo[:3]))
        if len(bad) < 3 or len(todo) < 3:                                       # three out of three refused: do not go on with this model
            list(ex.map(one, todo[3:]))
    if bad:
        print(f"   {m['model']}: failed {len(bad)}, {bad[0][:250]}", flush=True)


def used(k):
    """What the key has been charged in all, by the reseller's own count."""
    r = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + k})
    return json.load(urllib.request.urlopen(r, timeout=30))["data"]["usage"]


def replies():
    return [dict(json.loads(l), model=os.path.basename(f)[:-6].replace("__", "/")) for f in sorted(glob.glob(f"{DIR}/*.jsonl")) for l in open(f, encoding="utf-8")]


def pilot(limit=4.9, rounds=4, url=URL, k=None):
    """In rounds: every model gets the first quarter of the questions before any model gets the second, so that an early stop does not leave out the slow and the dear ones."""
    os.makedirs(DIR + "/failed", exist_ok=True); M = list(csv.DictReader(open("results/own_models.csv"))); T = tasks(load()); k = k or key()
    assert len(M) == 40 and limit <= 5
    first = f"{DIR.replace('pilot2', 'pilot')}/failed/used_before.txt"; stop.clear(); held[0] = 0.0
    if url == URL and not os.path.exists(first):
        open(first, "w").write(repr(used(k)))
    spent[0] = sum(r["paid"] for r in everything())                                                       # the limit holds for all parts of the pilot together
    R = {i: n % 4 for c in {i.rsplit("|", 1)[0] for i in T} for n, i in enumerate(sorted(j for j in T if j.rsplit("|", 1)[0] == c))}
    for n in range(rounds):
        part = {i: T[i] for i in T if R[i] == n}
        with ThreadPoolExecutor(40) as ex:
            list(ex.map(lambda m: run_model(m, part, url, k, limit), M))
        if url == URL:
            time.sleep(8); real = used(k) - float(open(first).read()); print(f"charged by the reseller's count {real:.3f}, by ours {spent[0]:.3f}"); spent[0] = max(spent[0], real)
        A = replies(); print(f"round {n + 1}: {len(A)} replies, {spent[0]:.3f} dollars, cut off {sum(r['finish'] == 'length' for r in A)}, empty {sum(not r['text'].strip() for r in A)}", flush=True)
        if stop.is_set():
            break


def again(limit=4.9, url=URL, k=None):
    """Every reply that hit the token limit is asked for once more with four times the room, or as much as its provider gives (results/own_limits.csv). Does it end then, and what does
    it cost? The first reply stays the one that is scored."""
    global DIR
    k = k or key(); M = {m["model"]: m for m in csv.DictReader(open("results/own_models.csv"))}; T = tasks(load()); A = replies(); spent[0] = sum(r["paid"] for r in A); held[0] = 0.0; stop.clear()
    most = {r["model"]: int(r["most"]) for r in csv.DictReader(open("results/own_limits.csv"))}; J = [r for r in A if r["finish"] == "length"]; old = DIR; DIR += "/again"; os.makedirs(DIR, exist_ok=True)
    seen = {(r["model"], r["id"]) for r in replies()}; spent[0] += sum(r["paid"] for r in replies())

    def one(r):
        m = dict(M[r["model"]]); room_now = min(32768, most[r["model"]])
        if (r["model"], r["id"]) in seen or room_now <= int(m["max_tokens"]):
            return
        m["max_tokens"] = room_now; t = time.time(); a, paid = ask(m, T[r["id"]], url, k, limit); row = {"id": r["id"], "paid": paid, "room": room_now, "seconds": round(time.time() - t, 1)}
        if a and "failed" not in a:
            c, u = a["choices"][0], a.get("usage") or {}
            row.update({"text": (c.get("message") or {}).get("content") or "", "finish": c.get("finish_reason"), "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"), "cost": a["cost_counted"], "raw": a})
            with lock, open(f"{DIR}/{r['model'].replace('/', '__')}.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        else:
            print("   failed:", r["model"], str((a or {}).get("failed"))[:200], "paid", round(paid, 4), flush=True)
    with ThreadPoolExecutor(40) as ex:
        list(ex.map(one, J))
    B = replies(); DIR = old
    print(f"{len(J)} cut-off replies; {len(B)} asked again with more room: {sum(r['finish'] == 'length' for r in B)} cut off again; {sum(r['paid'] for r in B):.3f} dollars; {spent[0]:.3f} in all")


def loops(r):
    """Does the reply end in one passage said over and over? Its last 60 characters come at least five times in the last 6,000 (numbers left aside), or these squeeze to less than 15%."""
    m = r["raw"]["choices"][0]["message"]; t = (m.get("reasoning") or "") + (r["text"] or ""); z = t[-6000:].encode(); t = re.sub(r"\d+", "#", re.sub(r"\s+", " ", t))[-6000:]
    return len(t) > 600 and (t.count(t[-60:]) >= 5 or len(zlib.compress(z)) < .15 * len(z))


def cuts():
    """What became of the replies that hit the token limit: results/own_pilot_cut.csv, counts by benchmark and prompt."""
    global DIR
    A = replies(); old = DIR; DIR += "/again"; B = {(r["model"], r["id"]): r for r in replies()}; DIR = old; out = []
    for b in ("bird", "agieval"):
        for p in "AB":
            a = [r for r in A if r["id"].startswith(f"{b}|{p}|")]; c = [r for r in a if r["finish"] == "length"]; x = [B[r["model"], r["id"]] for r in c if (r["model"], r["id"]) in B]
            out.append([b, p, len(a), len(c), sum(map(loops, c)), len(x), sum(r["finish"] != "length" for r in x), sum(r["finish"] != "length" and r["out"] <= 16384 for r in x), sum(r["finish"] == "length" and loops(r) for r in x)])
    H = ["benchmark", "prompt", "replies", "cut_off", "loops_already", "asked_again", "ended", "ended_by_16384", "cut_again_and_loops"]
    with open("results/own_pilot_cut.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(H); w.writerows(out)
    print(H, *out, sep="\n")


# --- scoring ------------------------------------------------------------------------------------------------------------------------------------------
def gold_rows(Q, keys):
    """Rows of the gold queries, kept on disk. They get ten minutes, not the thirty seconds of a model's query, because three of them are slow for everybody."""
    f = "data/derived/own/gold_fixed_now.pkl"; G = pickle.load(open(f, "rb")) if os.path.exists(f) else {}
    need = [k for k in keys if k not in G]
    if need:
        with ProcessPoolExecutor(8) as ex:
            G.update(zip(need, ex.map(P.rows, [Q[k]["db_id"] for k in need], [Q[k]["SQL"] for k in need], [600] * len(need))))
        pickle.dump(G, open(f, "wb"))
    return G


def grade(a):
    db, sql, gold = a; r = P.rows(db, sql)
    return (r == gold and not isinstance(r, str), r.split(":")[0] if isinstance(r, str) else "ran")


def score(show=True):
    """Every reply is read twice: by the official reader of its prompt and by our own, which is the same for both prompts."""
    Q, R = load(), replies()
    for r in R:
        r["benchmark"], r["prompt"], r["version"], r["question"] = r["id"].split("|"); q = r["q"] = Q[r["benchmark"], r["version"], r["question"]]
        if r["benchmark"] == "bird":
            r["official"] = (P.read_bird_old if r["prompt"] == "A" else P.read_bird_new)(r["text"]); r["own"] = P.read_sql(r["text"], q["db_id"])
        else:
            t = P.unthink(r["text"]); r["official"] = (P.read_agi_old if r["prompt"] == "A" else P.read_agi_new)(t, q["part"]); r["own"] = P.read_agi_strict(t)
            for w in ("official", "own"):
                r["right_" + w], r["ran_" + w] = r[w] == q["label"], "read" if r[w] else "empty"
    B = [r for r in R if r["benchmark"] == "bird"]; G = gold_rows(Q, sorted({("bird", r["version"], r["question"]) for r in B}))
    J = [(r["q"]["db_id"], r[w], G["bird", r["version"], r["question"]]) for r in B for w in ("official", "own")]
    with ProcessPoolExecutor(6) as ex:
        Z = list(ex.map(grade, J, chunksize=4))
    Z = [grade(j) if z[1] == "time" else z for j, z in zip(J, Z)]                    # once more alone, so that no verdict hangs on how busy the computer was
    for r, x, y in zip(B, Z[::2], Z[1::2]):
        (r["right_official"], r["ran_official"]), (r["right_own"], r["ran_own"]) = x, y
    for r in R:                                                                       # a reply that hit the token limit is wrong in every arm, even if something can be read in it
        if r["finish"] == "length":
            r["right_official"] = r["right_own"] = False; r["ran_official"] = r["ran_own"] = "cut off"
    C = ["model", "benchmark", "prompt", "version", "question", "ran_official", "ran_own", "finish", "in", "out", "reasoning", "cost", "paid", "seconds", "provider"]           # no column says what was right
    with open(DIR + ".csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(C); w.writerows([[r.get(c, "") for c in C] for r in R])
    if show:
        for b in ("bird", "agieval"):
            r = [x for x in R if x["benchmark"] == b]; share = lambda c, r: f"{100 * sum(map(c, r)) / max(len(r), 1):.1f}%"
            print(f"{b}: {len(r)} replies, both prompts together: right {share(lambda x: x['right_official'], r)} by the official readers, {share(lambda x: x['right_own'], r)} by our own; one says right and the other wrong {share(lambda x: x['right_official'] != x['right_own'], r)}")
            for p in "AB":
                s = [x for x in r if x["prompt"] == p]; w = lambda k: {v: sum(x[k] == v for x in s) for v in sorted({x[k] for x in s})}
                print(f"   prompt {p}: {len(s)}; cut off {share(lambda x: x['finish'] == 'length', s)}; no text {share(lambda x: not x['text'].strip(), s)}; official reader {w('ran_official')}; our own {w('ran_own')}")
    return R


# --- self-test ----------------------------------------------------------------------------------------------------------------------------------------
def selftest():
    global DIR
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import tempfile
    db = "superhero"; full = "SELECT id FROM superhero WHERE id IN (SELECT hero_id FROM hero_power)"
    for t, official, own in (                                                                         # reply to the old prompt; what the official reader takes; what ours takes
            ("Think.\n```sql\nWITH a AS (SELECT 1) SELECT * FROM a;\n```\nDone", "WITH a AS (SELECT 1) SELECT * FROM a", "WITH a AS (SELECT 1) SELECT * FROM a"),
            ("First we count.\nSELECT COUNT(*) FROM superhero;", "SELECT COUNT(*) FROM superhero", "SELECT COUNT(*) FROM superhero"),
            ("id FROM superhero WHERE id = 1; and so on", "SELECT id FROM superhero WHERE id = 1", "SELECT id FROM superhero WHERE id = 1"),
            ("id FROM superhero WHERE id IN (SELECT hero_id FROM hero_power)", None, full), ("id FROM superhero WHERE id IN (\nSELECT hero_id FROM hero_power)", None, full.replace("(", "(\n", 1)),
            ("```\n" + full + "\n```", full, full), ("```SQL\n" + full + "\n```", full, full), ("```sql\n" + full, None, full), ("<think>\n```sql\nSELECT 3\n```\n</think>\n" + full, None, full),
            (full + "\n\nThis query lists them.", None, full), ("```sql\nSELECT 2; SELECT ';' -- a; b\n, 1; -- done; here\n```", None, "SELECT ';' -- a; b\n, 1"), ("```sql\nSELECT 1;\nSELECT 2;\nThat is all;\n```", None, "SELECT 2"), ("```sql\nid FROM superhero\n```", None, "SELECT id FROM superhero"),
            ("The query is SELECT 1 + 1", None, "SELECT 1 + 1"), (full + "\n```", None, full), ("id FROM superhero\n```", None, "SELECT id FROM superhero"), ("```sql\nSELECT 1\0;\n```", None, "SELECT 1"), ("", "SELECT", ""),
            ("```sql\n" + full + "\n```\nOutput:\n```\nheroes with powers | 3\n```", None, full), (full[7:] + "\n```\n\nThis works with the table.", None, full), (f"The query is `{full}`.", None, full),
            ("<answer>\n```sql\n<answer>\n```sql\n" + full + "\n```\n</answer>", None, full), ("```sql\n-- count; then\n" + full + "\n```", None, "-- count; then\n" + full), ("~~~sql\n" + full + "\n~~~", None, full)):
        assert official is None or P.read_bird_old(t) == official, (t, P.read_bird_old(t)); assert P.read_sql(t, db) == own, (t, P.read_sql(t, db))
    assert P.read_bird_new("```sql\nSELECT 1\n``` no: ```sql\nSELECT 2\n```") == "SELECT 2" and P.read_bird_new("SELECT 1") == ""
    for t, x in (("答案：C", "C"), ("D", "D"), ("A. 因为", "A"), ("A错误，B正确。故选B。", "B"), ("The correct answer is C. Option D is incorrect.", "C"), ("**答案是 (B)**，而选项D错误", "B"), ("$\\\\boxed{\\\\text{A}}$", "A"), ("ATP 是能量。答案：D", "D"),
                 ("H2SO4 与 CaCO3 反应，无法判断", ""), ("因此正确的选项是 B", "B"), ("综上，本题选C", "C"), ("", ""), ("Answer: **A**\n\nB is wrong", "A"), ("应选择 D", "D"),
                 ("$$\\\\boxed{(A)}$$\n括号内为 X", "A"), ("**正确选项：(C)**\n- **A**：错误", "C"), ("**错误的选项是 (D)**\n(A) 正确", "D"), ("只有选项 **(C)** 是正确的。", "C"), ("能解释的方程式是 **选项 D**：", "D"),
                 ("Therefore, the correct answers are B and C.", ""), ("the correct answer is (AC).", ""), ("Thus the only correct statement is (B).", "B"), ("正确答案是C。A项错误", "C"), ("(A) 不正确\n(B) 正确\n综上", "B"),
                 ("答案：C（A、B错误）", "C"), ("答案：C，D错误", "C"), ("正确答案是C。答案A错误", "C"), ("选B，不选C", "B"), ("C\n\n解析：若选A，则不对", "C"), ("Option C is correct.", "C"), ("综上，C选项正确。", "C"), ("最终答案：A B C D", ""),
                 ("下列说法正确的是（ ）\nA. 甲\nB. 乙\n\nC", "C"), ("答案：Ｃ", "C"), ("答案是A和C", ""), ("\\\\boxed{BD}", ""), ("答案是C，因为A和B都错", "C"), ("## 答案\n$$\\\\boxed{(A) \\\\quad 1 - x}$$", "A"), ("答：(D)", "D"), ("错误的选项是A，因为甲。其他选项B、C、D的叙述均正确。", "A"), ("选项(D)", "D"), ("约 7 千克 → 选项 (C)。", "C"), ("错误的陈述是 **(C)**——", "C"), ("$$\\\\boxed{M = 4，选 \\\\textbf{(C)}}$$", "C"),
                 ("which corresponds to option **(C)**.", "C"), ("正确的选项是：\n\n(A) 甲\n(C) 丙\n\n因此，我们应选择 (A) 和 (C)。", ""), ("7. 其中 7 为 **(C)**。\n\n$\\\\boxed{7}$\n\n因此约 7。", "C"), ("The answer is C. Answer A is incorrect because", "C"), ("应选择 **B、C**。\n其中 $E_k = h\\nu - W$，应选择 $E_k$ 较大者。\n- **D 错误**", ""), ("正确答案：(A)甲 (B)乙 (C)丙 (D)丁", ""),
                 ("$$\\boxed{\\text{A 和 B}}$$", ""), ("正确答案是 (A)A。", "A"), ("因此，正确选项为 (B) 和 (C)。\n\n\\boxed{B} \\boxed{C}", ""), ("合乎要求的那个选项是 **C**：因为", "C")):
        assert P.read_agi_strict(t.replace("\\\\", "\\")) == x, (t, P.read_agi_strict(t))
    size = os.path.getsize(P.path(db))
    for bad in ("DROP TABLE superhero", "DELETE FROM superhero", "UPDATE superhero SET id = 1", "ATTACH DATABASE 'x.db' AS x", "PRAGMA writable_schema=1", "VACUUM INTO 'x.db'", "CREATE TABLE a(b)", "SELECT load_extension('x')"):
        assert isinstance(P.rows(db, bad), str), bad
    t = time.time(); assert P.rows(db, "WITH RECURSIVE a(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM a) SELECT count(*) FROM a", 2) == "time" and time.time() - t < 4
    assert P.rows(db, "SELECT julianday('now') - julianday('2026-12-26'), date(), strftime('%Y'), CURRENT_DATE, strftime('%Y', CURRENT_TIMESTAMP) - 2000, ' now'") == {(1.5, "2026-12-27", "2026", "2026-12-27", 26, " now")}
    assert P.rows(db, "SELECT 1") == {(1,)} and P.rows(db, "SELECT 2 UNION ALL SELECT 2") == {(2,)} and P.rows(db, "") == "empty" and os.path.getsize(P.path(db)) == size and not os.path.exists("x.db")
    Q = load(); T = tasks(Q); reply, seen, broken = {}, [], []
    assert len({json.dumps(m) for m in T.values()}) == 40
    for i, m in T.items():
        b, p, v, n = i.split("|"); q = Q[b, v, n]
        reply[json.dumps(m)] = (f"Let me think.\n```sql\n{q['SQL']};\n```" if p == "A" else f"<think> x </think>\n<answer> so\n\n```sql\n{q['SQL']}\n```\n</answer>") if b == "bird" else (q["label"] if p == "A" else f"答案是{q['label']}")

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with lock:
                seen.append(b); n = len(seen)
            send = lambda code, x, short=0: (self.send_response(code), self.send_header("Content-Length", str(len(x) + short)), self.end_headers(), self.wfile.write(x))
            if n % 17 == 0:
                return send(429, b"slow down")
            if b["model"].startswith("x-ai/"):
                return send(404, b"no such model")
            if n % 101 == 0:                                                                          # the connection breaks in the middle of the reply
                broken.append(b); self.close_connection = True; return send(200, b'{"choices": [', 50)
            if n % 103 == 0:
                return send(200, b"{}")
            a = {"choices": [{"message": {"content": reply[json.dumps(b["messages"])]}, "finish_reason": "stop"}], "provider": "fake", "usage": {"cost": worst(M[b["model"]], b["messages"]) / 3, "prompt_tokens": 5, "completion_tokens": 3}}
            if b["model"].startswith("cohere/"):
                del a["usage"]["cost"]                                                                # no price: tokens times the list
            send(200, json.dumps(a).encode())

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{s.server_port}/"
    M = {m["model"]: m for m in csv.DictReader(open("results/own_models.csv"))}
    with tempfile.TemporaryDirectory() as d:
        DIR = d + "/pilot"; pilot(4.9, 1, url, "test"); R = replies(); assert {r["id"].rsplit("|", 1)[0] for r in R} == {i.rsplit("|", 1)[0] for i in T} and 38 * 12 - 9 < len(R) <= 38 * 12, len(R)       # a round has all four prompts; a question lost twice waits for the next run
        pilot(4.9, 4, url, "test"); pilot(4.9, 4, url, "test"); R = replies(); lost = sum(worst(M[b["model"]], b["messages"]) for b in broken)
        due = sum(5 * float(M[r["model"]]["usd_per_m_in"]) / 1e6 + 3 * float(M[r["model"]]["usd_per_m_out"]) / 1e6 if r["model"].startswith("cohere/") else worst(M[r["model"]], T[r["id"]]) / 3 for r in R)
        assert len(R) == 1520 and len(broken) > 5 and -1e-6 < spent[0] - due - lost < .1, (len(R), spent, due, lost)       # every reply there; never less counted than was due (a connection that this server drops by itself adds its worst price)
        R = score(); assert all(r["right_official"] and r["right_own"] for r in R), [r["id"] for r in R if not (r["right_official"] and r["right_own"])][:5]
        assert "right" not in open(DIR + ".csv").readline()
        n = len(seen); pilot(4.9, 4, url, "test"); assert all(b["model"].startswith("x-ai/") for b in seen[n:])                                                                          # nothing asked twice
        DIR = d + "/new/pilot"; pilot(.5, 4, url, "test"); assert .3 < spent[0] <= .5 and len(replies()) < 1000, spent                                                                                                 # never above the limit
    assert all(b["provider"]["allow_fallbacks"] is False and b["temperature"] == 0 for b in seen)
    print("SELFTEST PASS")


if __name__ == "__main__":
    if "--second" in sys.argv:
        second()
    a = sys.argv[1:]; opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    {"questions": choose, "questions2": choose_second, "selftest": selftest, "score": score, "cuts": cuts, "again": lambda: again(float(opt("--limit", 4.9))), "pilot": lambda: pilot(float(opt("--limit", 4.9)), int(opt("--rounds", 4)))}[a[0]]()
