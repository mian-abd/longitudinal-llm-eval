"""Planning evidence for plan v4: can the text of a question tell how much harder it became? Changed (4 to 10 options) MMLU questions, 134 open models.
Ridge regression on simple features and word counts, 10-fold cross-validation. Exploratory. Usage: python/plan_text.py SHIFTS.csv   Output: results/plan_text.csv"""
import collections, json, math, re, sys
import numpy as np, pandas as pd

S = pd.read_csv(sys.argv[1]); S = S[S.group == "O"].reset_index(drop=True)
old = [json.loads(l) for l in open("data/items/mmlu_test.jsonl")]; new = [json.loads(l) for l in open("data/items/mmlu_pro_test.jsonl")]
rows = [(old[a - 1], new[b - 1]) for a, b in zip(S.mmlu_row, S.pro_row)]
q = lambda d: str(d.get("question", "")); op = lambda d: [str(x) for x in (d.get("choices") or d.get("options") or [])]
assert np.mean([q(a)[:40].strip() == q(b)[:40].strip() for a, b in rows]) > .9
num = lambda s: bool(re.fullmatch(r"[\s$%.,\d()/*^x+-]+", s))
def simple(a, b):
    A, B = op(a), op(b); added = [x for x in B if x not in A]; t = q(a).lower()
    return [math.log(1 + len(t)), len(B) - len(A), np.mean([num(x) for x in A]), np.mean([math.log(1 + len(x)) for x in A]), np.mean([math.log(1 + len(x)) for x in added]) if added else 0,
            float(any(w in t for w in (" not ", " except", " least"))), float("of the above" in " ".join(A).lower()), float("_" in t), float("?" in t)]
X = np.array([simple(a, b) for a, b in rows]); cat = pd.get_dummies(S.category).to_numpy(float); bo = np.c_[S.b_old, S.b_old ** 2]
docs = [collections.Counter(re.findall(r"[a-z]{3,}", (q(a) + " " + " ".join(op(b))).lower())) for a, b in rows]
df = collections.Counter(w for d in docs for w in d); vocab = {w: i for i, (w, c) in enumerate(df.most_common(3000)) if c >= 5}
T = np.zeros((len(docs), len(vocab)))
for i, d in enumerate(docs):
    for w, c in d.items():
        if w in vocab: T[i, vocab[w]] = (1 + math.log(c)) * math.log(len(docs) / df[w])
T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
fold = np.random.default_rng(1).permutation(len(S)) % 10; y = S["shift"].to_numpy()
def cv(X, lam):
    p = np.zeros(len(y))
    for f in range(10):
        a, b = fold != f, fold == f; m, s = X[a].mean(0), X[a].std(0) + 1e-9; Z, V = (X[a] - m) / s, (X[b] - m) / s; mu = y[a].mean()
        w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y[a] - mu)) if Z.shape[1] < a.sum() else Z.T @ np.linalg.solve(Z @ Z.T + lam * np.eye(a.sum()), y[a] - mu)
        p[b] = V @ w + mu
    return np.corrcoef(p, y)[0, 1], 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)
r = np.corrcoef(S.s1, S.s2)[0, 1]; rel = 2 * r / (1 + r); out = [("highest possible, given noise", math.sqrt(rel), rel)]
for n, X_, lam in (("subject area", cat, 10), ("simple text features", X, 10), ("old difficulty", bo, 1), ("simple + subject + old difficulty", np.c_[X, cat, bo], 10), ("words (3,000)", T, 20000), ("everything", np.c_[X, cat, bo, T], 20000)):
    out.append((n, *cv(X_, lam)))
Z = pd.DataFrame(out, columns=["predictor", "correlation", "share_explained"]).round(3); Z["questions"] = len(S); Z.to_csv("results/plan_text.csv", index=False); print(Z.to_string()); print("spread of the change (sd, logits):", round(y.std(), 2))
