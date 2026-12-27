# Record of changes of the Berkeley function-calling leaderboard: compares the question files of two code versions entry by entry. Files only, no results.
#   .venv/bin/python -I python/bfcl_record.py data/ext/bfcl/files VERSION VERSION ...
import sys, os, json, re, glob, collections
W = re.compile(r"\s+")
def flat(x): return W.sub(" ", json.dumps(x, sort_keys=True, ensure_ascii=False))
def rows(f):                                                                        # one JSON object per line, or objects written over several lines
    t = open(f, encoding="utf-8").read(); D = json.JSONDecoder(); i = 0; out = []
    while True:
        while i < len(t) and t[i].isspace(): i += 1
        if i >= len(t): return out
        x, i = D.raw_decode(t, i); out += x if isinstance(x, list) else [x]
def load(d):                                                                        # id -> (what the model sees, accepted answer), category. The answers of the JavaScript entries had a doubled underscore in their names from August to September 2025
    q, a, doc = {}, {}, {}
    for f in glob.glob(d + "/**/multi_turn_func_doc/*.json", recursive=True) + glob.glob(d + "/**/*func_doc*/*.json", recursive=True):
        L = rows(f); doc[os.path.basename(f)[:-5]] = {x.get("name"): x for x in L}
    for f in sorted(glob.glob(d + "/**/*.json", recursive=True)):
        n = os.path.basename(f)
        if "func_doc" in f or "unused" in f or "chatable" in n or "sql" in n or "composite" in n or "prereq" in f or not re.match(r"(BFCL|gorilla)", n): continue
        for x in rows(f):
            i = str(x.get("id")).replace("script__", "script_"); (a if "possible_answer" in f else q)[(i)] = (x, re.sub(r"^(BFCL_v\d_|gorilla_openfunctions_v1_test_)|\.json$", "", n))
    return q, a, doc
MAP = {"GorillaFileSystem": "gorilla_file_system", "MathAPI": "math_api", "MessageAPI": "message_api", "TwitterAPI": "posting_api", "PostingAPI": "posting_api", "TicketAPI": "ticket_api", "TradingBot": "trading_bot", "TravelAPI": "travel_booking", "VehicleControlAPI": "vehicle_control"}
def seen(x, doc):                                                                   # question, tools, start state, and the shared tool descriptions the question uses
    k = {j: v for j, v in x.items() if j not in ("id", "ground_truth", "path", "execution_result_type")}
    cl = x.get("involved_classes") or []; ex = set(x.get("excluded_function") or []); k["_doc"] = [{n: d for n, d in doc.get(MAP.get(c, c), {}).items() if n not in ex} for c in cl]
    return flat(k)
def key(x, a): return flat([x.get("ground_truth"), (a or ({},))[0].get("ground_truth")])
norm = lambda s: re.sub(r"^simple_(java|javascript)_", r"\1_", re.sub(r"^simple_(?=\d)", "simple_python_", s))   # version 4 renamed these entries
def compare(old, new):
    qo, ao, do = old; qn, an, dn = new; N = {norm(i): i for i in qn}; out = []
    for i, (x, c) in qo.items():
        j = N.get(norm(i)); 
        if j is None: out.append((i, c, "removed")); continue
        y = qn[j][0]; s = seen(x, do) != seen(y, dn); k = key(x, ao.get(i)) != key(y, an.get(j)); out.append((i, c, "prompt" if s else "key" if k else "identical"))
    O = {norm(i) for i in qo}; out += [(i, c, "added") for i, (x, c) in qn.items() if norm(i) not in O]; return out
if __name__ == "__main__":
    root, V = sys.argv[1], sys.argv[2:]; D = {v: load(os.path.join(root, v)) for v in V}
    for v in V: print(v, len(D[v][0]), "questions", len(D[v][1]), "answers", len(D[v][2]), "shared descriptions")
    for a, b in zip(V, V[1:]):
        r = compare(D[a], D[b]); n = collections.Counter(l for _, _, l in r); kept = n["prompt"] + n["key"] + n["identical"]; print(a, "->", b, dict(n), "touched share of kept %.2f" % ((n["prompt"] + n["key"]) / max(kept, 1)))
        t = collections.defaultdict(collections.Counter)
        for _, c, l in r: t[c][l] += 1
        print("    ", "; ".join("%s %s" % (c, dict(v)) for c, v in sorted(t.items()) if set(v) != {"identical"}))
